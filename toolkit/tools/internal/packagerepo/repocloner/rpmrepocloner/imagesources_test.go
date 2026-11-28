// Copyright (c) Microsoft Corporation.
// Licensed under the MIT License.

package rpmrepocloner

import (
	"encoding/json"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"

	"github.com/microsoft/azurelinux/toolkit/tools/internal/logger"
	"github.com/microsoft/azurelinux/toolkit/tools/internal/pkgjson"
	"github.com/microsoft/azurelinux/toolkit/tools/internal/shell"
)

func TestMain(m *testing.M) {
	logger.InitStderrLog()
	os.Exit(m.Run())
}

func TestPublishedImageCandidatesNativeEVR(t *testing.T) {
	if _, err := exec.LookPath("rpm"); err != nil {
		t.Skip("native RPM executable required")
	}
	candidates := []imageCandidate{
		{key: "pkg.noarch", evr: "0:1-1"},
		{key: "pkg.noarch", evr: "0:2-1"},
		{key: "pkg.noarch", evr: "1:1-1"},
		{key: "pkg.noarch", evr: "0:2~rc1-1"},
		{key: "pkg.noarch", evr: "0:2^git1-1"},
		{key: "pkg.aarch64", evr: "0:1-1"},
		{key: "unpublished.noarch", evr: "0:1-1"},
		{key: "azurelinux-release.noarch", evr: "0:1-1"},
	}
	got, err := publishedImageCandidates(candidates, map[string][]string{
		"pkg.noarch":                {"2-1"},
		"azurelinux-release.noarch": {"2-1"},
	})
	if err != nil {
		t.Fatal(err)
	}
	want := []bool{true, true, false, true, false, false, false, false}
	for i := range want {
		if got[i] != want[i] {
			t.Errorf("candidate %v: remove=%v, want %v", candidates[i], got[i], want[i])
		}
	}
}

func TestImageSourcesPreserveConstraintsAndLegacyPolicy(t *testing.T) {
	pkg := &pkgjson.PackageVer{Name: "pkg", Condition: ">=", Version: "2-1"}
	legacy := &RpmRepoCloner{repoIDCache: repoIDCacheRegular}
	fresh := &RpmRepoCloner{imageSources: true}
	if got := legacy.packageVersionToTdnfArg(pkg); got != "pkg" {
		t.Fatalf("legacy behavior changed: %s", got)
	}
	if got := fresh.packageVersionToTdnfArg(pkg); got != "pkg >= 2-1" {
		t.Fatalf("fresh image version constraint lost: %s", got)
	}
	legacy.SetEnabledRepos(RepoFlagAll)
	if len(legacy.reposArgsList) != 4 || legacy.reposArgsList[0][1] != "--enablerepo=toolchain-repo" {
		t.Fatalf("legacy staged repository attempts changed: %v", legacy.reposArgsList)
	}
}

func TestImageSourcesRejectEmptyOrFailedMetadata(t *testing.T) {
	if _, err := imageSourceVersions("No matching packages", map[string]bool{"pmc": true}); err == nil {
		t.Fatal("empty upstream metadata must not become build-only fallback")
	}
	if !imageMetadataError("Error(1661): failed to load metadata") {
		t.Fatal("tdnf success-shaped metadata failure was ignored")
	}
	if err := copyImageReleaseInputs(nil, t.TempDir()); err == nil {
		t.Fatal("missing build identity must not silently fall back to PMC release")
	}
	if err := (&RpmRepoCloner{}).SetImageSources(RepoFlagLocalBuilds); err == nil {
		t.Fatal("fresh sources require PMC, not a local-only transaction")
	}
}

// The pipeline's offline fixture suite supplies real RPM repositories to this
// test. It exercises the production curation function, not a second policy implementation.
func TestFreshImageSourcesNative(t *testing.T) {
	manifest := os.Getenv("IMAGE_SOURCE_CASES")
	if manifest == "" {
		t.Skip("set IMAGE_SOURCE_CASES using test_image_repo_solver.py and IMAGE_TOOLKIT_TOOLS")
	}
	var cases []struct {
		Name          string
		RepoFile      string
		LocalDir      string
		BaseArgs      []string
		MetadataTool  string
		DownloadDir   string
		Package       string
		WantEVR       string
		WantSource    string
		WantFailure   bool
		MetadataFails bool
		WantPackages  map[string]string
	}
	data, err := os.ReadFile(manifest)
	if err != nil {
		t.Fatal(err)
	}
	if err := json.Unmarshal(data, &cases); err != nil {
		t.Fatal(err)
	}
	for _, tc := range cases {
		t.Run(tc.Name, func(t *testing.T) {
			primeArgs := append([]string{"--disablerepo=*", "--enablerepo=" + repoIDBuilt}, tc.BaseArgs...)
			if stdout, stderr, err := shell.Execute("tdnf", append(primeArgs, "makecache")...); err != nil {
				t.Fatalf("could not prime pre-curation local metadata: %v\n%s\n%s", err, stdout, stderr)
			}
			args, err := prepareImageSources(tc.RepoFile, tc.LocalDir, RepoFlagAll&^RepoFlagPreview, nil, tc.BaseArgs)
			if tc.MetadataFails {
				if err == nil {
					t.Fatal("failed upstream metadata accepted")
				}
				return
			}
			if err != nil {
				t.Fatal(err)
			}
			for _, dir := range []string{tc.LocalDir, filepath.Join(filepath.Dir(tc.LocalDir), imageReleaseDir)} {
				if output, err := exec.Command("python3", tc.MetadataTool, "--metadata", dir).CombinedOutput(); err != nil {
					t.Fatalf("fixture metadata generation failed: %v\n%s", err, output)
				}
			}
			if err := refreshImageBuildMetadata(tc.BaseArgs); err != nil {
				t.Fatal(err)
			}
			downloadArgs := append([]string{"-y", "--nogpgcheck", "--downloadonly", "--alldeps", "--downloaddir=" + tc.DownloadDir}, tc.BaseArgs...)
			downloadArgs = append(downloadArgs, args...)
			downloadArgs = append(downloadArgs, "install", tc.Package)
			stdout, stderr, downloadErr := shell.Execute("tdnf", downloadArgs...)
			if tc.WantFailure {
				paths, _ := filepath.Glob(filepath.Join(tc.DownloadDir, "*.rpm"))
				if len(paths) != 0 {
					t.Fatalf("unapproved toolchain/package fallback: %s\n%s", stdout, stderr)
				}
				if downloadErr == nil && !strings.Contains(stdout+stderr, "No package") {
					t.Fatalf("expected explicit resolution failure: %s\n%s", stdout, stderr)
				}
				return
			}
			if downloadErr != nil {
				t.Fatalf("native resolution failed: %v\n%s\n%s", downloadErr, stdout, stderr)
			}
			paths, err := filepath.Glob(filepath.Join(tc.DownloadDir, "*.rpm"))
			wantCount := 1
			if len(tc.WantPackages) > 0 {
				wantCount = len(tc.WantPackages)
			}
			if err != nil || len(paths) != wantCount {
				t.Fatalf("expected %d resolved RPMs: %v %v\n%s\n%s", wantCount, paths, err, stdout, stderr)
			}
			resolved := map[string]string{}
			for _, path := range paths {
				header, _, err := shell.Execute("rpm", "-qp", "--qf", "%{NAME}|%{EPOCHNUM}:%{VERSION}-%{RELEASE}", path)
				if err != nil {
					t.Fatal(err)
				}
				fields := strings.Split(header, "|")
				resolved[fields[0]] = fields[1]
			}
			evr := resolved[strings.Split(tc.Package, " ")[0]]
			if evr != tc.WantEVR {
				t.Fatalf("got %s, want %s", evr, tc.WantEVR)
			}
			for name, want := range tc.WantPackages {
				if resolved[name] != want {
					t.Fatalf("dependency %s: got %s, want %s", name, resolved[name], want)
				}
			}
			source := ""
			for _, line := range strings.Split(stdout, "\n") {
				fields := strings.Fields(line)
				if len(fields) >= 4 && fields[0] == strings.Split(tc.Package, " ")[0] {
					source = fields[3]
				}
			}
			if source != tc.WantSource {
				t.Fatalf("got source %s, want %s:\n%s", source, tc.WantSource, stdout)
			}
			t.Logf("%s from %s", evr, source)
		})
	}
}
