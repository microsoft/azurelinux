// Copyright (c) Microsoft Corporation.
// Licensed under the MIT License.

package rpmrepocloner

import (
	"fmt"
	"io/fs"
	"os"
	"path/filepath"
	"runtime"
	"strings"

	"github.com/microsoft/azurelinux/toolkit/tools/internal/logger"
	"github.com/microsoft/azurelinux/toolkit/tools/internal/packagerepo/repomanager/rpmrepomanager"
	"github.com/microsoft/azurelinux/toolkit/tools/internal/rpm"
	"github.com/microsoft/azurelinux/toolkit/tools/internal/shell"
	"github.com/microsoft/azurelinux/toolkit/tools/internal/tdnf"
	"gopkg.in/ini.v1"
)

const (
	imageRepoFile      = "/etc/yum.repos.d/allrepos.repo"
	imageReleaseRepoID = "image-release-repo"
	imageReleaseDir    = "image-release-rpms"
)

type imageCandidate struct {
	path string
	key  string
	evr  string
}

// SetImageSources separates image inputs from the toolchain used to provision the worker.
// All modifications happen inside the cloner's disposable overlay.
func (r *RpmRepoCloner) SetImageSources(reposFlags uint64) error {
	if reposFlags&RepoFlagUpstream == 0 || reposFlags&RepoFlagDistroDefaults == 0 {
		return fmt.Errorf("fresh image sources require upstream and default PMC repositories")
	}
	if r.repoSnapshotTime != "" {
		if _, err := tdnf.GetRepoSnapshotCliArg(r.repoSnapshotTime); err != nil {
			return err
		}
	}
	var args []string
	err := r.chroot.Run(func() error {
		releasever, err := tdnf.GetReleaseverCliArg()
		if err != nil {
			return err
		}
		args, err = prepareImageSources(imageRepoFile, "/localrpms", reposFlags, r.repoSnapshotArgs, []string{releasever})
		if err != nil {
			return err
		}
		if err := rpmrepomanager.CreateRepo("/localrpms"); err != nil {
			return err
		}
		if err := rpmrepomanager.CreateRepo("/" + imageReleaseDir); err != nil {
			return err
		}
		return refreshImageBuildMetadata([]string{releasever})
	})
	if err != nil {
		return fmt.Errorf("failed to prepare fresh image sources: %w", err)
	}
	r.reposFlags = reposFlags &^ (RepoFlagToolchain | RepoFlagDownloadedCache)
	r.reposArgsList = [][]string{args}
	r.imageSources = true
	if r.repoSnapshotTime != "" {
		r.SetRepoEpochTimeLimitArgs(r.repoSnapshotTime)
	}
	logger.Log.Infof("Fresh image sources: %v; toolchain and download-cache repositories excluded", args)
	return nil
}

func refreshImageBuildMetadata(baseArgs []string) error {
	args := append([]string{"--refresh", "--disablerepo=*", "--enablerepo=" + repoIDBuilt, "--enablerepo=" + imageReleaseRepoID}, baseArgs...)
	args = append(args, "makecache")
	stdout, stderr, err := shell.Execute("tdnf", args...)
	if err != nil || imageMetadataError(stdout+"\n"+stderr) {
		return fmt.Errorf("failed to refresh curated image build metadata: %v\n%s\n%s", err, stdout, stderr)
	}
	return nil
}

func prepareImageSources(repoFile, localDir string, flags uint64, snapshotArgs, baseArgs []string) ([]string, error) {
	config, err := ini.Load(repoFile)
	if err != nil {
		return nil, err
	}
	upstream := []string{"--disablerepo=*"}
	repoIDs := map[string]bool{}
	localFound := false
	for _, section := range config.Sections() {
		id := section.Name()
		if id == ini.DefaultSection {
			continue
		}
		if id == repoIDToolchain || id == repoIDCacheRegular || id == repoIDCacheContainer {
			section.Key("enabled").SetValue("0")
			continue
		}
		section.Key("priority").SetValue("99")
		// Once refreshed below, use precisely this metadata for curation and every download attempt.
		section.Key("metadata_expire").SetValue("-1")
		section.Key("skip_if_unavailable").SetValue("0")
		if id == repoIDBuilt {
			section.Key("enabled").SetValue("1")
			localFound = true
			continue
		}
		enabled, err := section.Key("enabled").Bool()
		if err != nil {
			return nil, fmt.Errorf("repository %s needs an explicit enabled setting: %w", id, err)
		}
		if id == repoIDPreview || id == "azurelinux-preview" {
			enabled = flags&RepoFlagPreview != 0
		}
		if !enabled {
			continue
		}
		section.Key("enabled").SetValue("1")
		upstream = append(upstream, "--enablerepo="+id)
		repoIDs[id] = true
	}
	if !localFound || len(repoIDs) == 0 {
		return nil, fmt.Errorf("fresh image sources require local-repo and at least one enabled upstream repository")
	}
	candidates, err := readImageCandidates(localDir)
	if err != nil {
		return nil, err
	}
	releaseDir := filepath.Join(filepath.Dir(localDir), imageReleaseDir)
	if err := copyImageReleaseInputs(candidates, releaseDir); err != nil {
		return nil, err
	}
	// tdnf 3.5.8 ignores per-repo excludes. A separate, high-priority release-only
	// repository preserves build identity without raising priority for other build RPMs.
	releaseRepo := config.Section(imageReleaseRepoID)
	releaseRepo.Key("name").SetValue("Image build release identity")
	releaseRepo.Key("baseurl").SetValue("file://" + releaseDir)
	releaseRepo.Key("enabled").SetValue("1")
	releaseRepo.Key("priority").SetValue("1")
	releaseRepo.Key("gpgcheck").SetValue(config.Section(repoIDBuilt).Key("gpgcheck").String())
	releaseRepo.Key("metadata_expire").SetValue("-1")
	releaseRepo.Key("skip_if_unavailable").SetValue("0")
	if err := config.SaveTo(repoFile); err != nil {
		return nil, err
	}

	queryArgs := append([]string{"--quiet", "--refresh"}, baseArgs...)
	queryArgs = append(queryArgs, upstream...)
	queryArgs = append(queryArgs, snapshotArgs...)
	queryArgs = append(queryArgs, "list", "available")
	stdout, stderr, err := shell.Execute("tdnf", queryArgs...)
	if err != nil || imageMetadataError(stdout+"\n"+stderr) {
		return nil, fmt.Errorf("failed to enumerate image source metadata: %v\n%s\n%s", err, stdout, stderr)
	}
	versions, err := imageSourceVersions(stdout, repoIDs)
	if err != nil {
		return nil, err
	}
	remove, err := publishedImageCandidates(candidates, versions)
	if err != nil {
		return nil, err
	}
	for i, candidate := range candidates {
		if remove[i] {
			logger.Log.Infof("Image source: upstream replaces %s (%s)", candidate.path, candidate.evr)
			if err := os.Remove(candidate.path); err != nil {
				return nil, err
			}
		} else {
			logger.Log.Infof("Image source: retain build input %s (%s)", candidate.path, candidate.evr)
		}
	}
	args := append([]string{"--disablerepo=*", "--enablerepo=" + repoIDBuilt}, upstream[1:]...)
	args = append(args, "--enablerepo="+imageReleaseRepoID)
	args = append(args, "--disablerepo="+repoIDToolchain, "--disablerepo="+repoIDCacheRegular, "--disablerepo="+repoIDCacheContainer)
	return args, nil
}

func copyImageReleaseInputs(candidates []imageCandidate, directory string) error {
	if err := os.MkdirAll(directory, 0755); err != nil {
		return err
	}
	found := false
	for _, candidate := range candidates {
		if !strings.HasPrefix(candidate.key, "azurelinux-release.") && !strings.HasPrefix(candidate.key, "mariner-release.") {
			continue
		}
		found = true
		data, err := os.ReadFile(candidate.path)
		if err != nil {
			return err
		}
		target, err := os.OpenFile(filepath.Join(directory, filepath.Base(candidate.path)), os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0644)
		if err != nil {
			return err
		}
		_, writeErr := target.Write(data)
		closeErr := target.Close()
		if writeErr != nil {
			return writeErr
		}
		if closeErr != nil {
			return closeErr
		}
	}
	if !found {
		return fmt.Errorf("fresh image sources require a build-provided azurelinux-release or mariner-release RPM")
	}
	return nil
}

func imageMetadataError(output string) bool {
	for _, line := range strings.Split(output, "\n") {
		line = strings.TrimSpace(line)
		if strings.HasPrefix(strings.ToLower(line), "error") || strings.HasPrefix(strings.ToLower(line), "failed") {
			return true
		}
	}
	return false
}

func imageSourceVersions(output string, repoIDs map[string]bool) (map[string][]string, error) {
	versions := map[string][]string{}
	for _, line := range strings.Split(output, "\n") {
		fields := strings.Fields(line)
		if len(fields) != 3 || !repoIDs[fields[2]] {
			continue
		}
		if !strings.Contains(fields[0], ".") || !strings.Contains(fields[1], "-") {
			return nil, fmt.Errorf("invalid tdnf available-package row: %s", line)
		}
		versions[fields[0]] = append(versions[fields[0]], fields[1])
	}
	if len(versions) == 0 {
		return nil, fmt.Errorf("no upstream package metadata returned; refusing a build-only image fallback")
	}
	return versions, nil
}

func readImageCandidates(directory string) ([]imageCandidate, error) {
	var paths []string
	err := filepath.WalkDir(directory, func(path string, entry fs.DirEntry, err error) error {
		if err != nil {
			return err
		}
		if !entry.IsDir() && strings.HasSuffix(path, ".rpm") {
			if !entry.Type().IsRegular() {
				return fmt.Errorf("image input must be a regular RPM file: %s", path)
			}
			paths = append(paths, path)
		}
		return nil
	})
	if err != nil {
		return nil, err
	}
	var candidates []imageCandidate
	for start := 0; start < len(paths); start += 256 {
		end := min(start+256, len(paths))
		args := append([]string{"-qp", "--qf", "%{NAME}.%{ARCH}|%{EPOCHNUM}:%{VERSION}-%{RELEASE}\\n"}, paths[start:end]...)
		stdout, stderr, err := shell.Execute("rpm", args...)
		if err != nil {
			return nil, fmt.Errorf("failed to read image RPM headers: %w\n%s", err, stderr)
		}
		rows := strings.Split(strings.TrimSpace(stdout), "\n")
		if len(rows) != end-start {
			return nil, fmt.Errorf("RPM header query returned %d rows for %d image inputs", len(rows), end-start)
		}
		for i, row := range rows {
			fields := strings.Split(row, "|")
			if len(fields) != 2 || len(strings.Fields(fields[1])) != 1 {
				return nil, fmt.Errorf("invalid image RPM header: %s", row)
			}
			candidates = append(candidates, imageCandidate{paths[start+i], fields[0], fields[1]})
		}
	}
	return candidates, nil
}

func publishedImageCandidates(candidates []imageCandidate, versions map[string][]string) ([]bool, error) {
	if len(candidates) == 0 {
		return nil, nil
	}
	var input strings.Builder
	nativeArch, err := rpm.GetRpmArch(runtime.GOARCH)
	if err != nil {
		return nil, err
	}
	for _, candidate := range candidates {
		input.WriteString(candidate.evr)
		separator := strings.LastIndex(candidate.key, ".")
		name, arch := candidate.key[:separator], candidate.key[separator+1:]
		if name != "azurelinux-release" && name != "mariner-release" {
			keys := []string{candidate.key}
			if arch == nativeArch {
				keys = append(keys, name+".noarch")
			} else if arch == "noarch" {
				keys = append(keys, name+"."+nativeArch)
			}
			for _, key := range keys {
				for _, evr := range versions[key] {
					input.WriteString("\t" + evr)
				}
			}
		}
		input.WriteString("\n")
	}
	// rpm.ver uses librpm's Epoch:Version-Release comparison, including tilde/caret semantics.
	const compare = `%{lua: for line in io.lines() do local remove = false; local candidate; for evr in line:gmatch("[^%s]+") do local version = assert(rpm.ver(evr)); if candidate == nil then candidate = version elseif candidate <= version then remove = true end end; print((remove and "1" or "0") .. "\n") end }`
	stdout, stderr, err := shell.ExecuteWithStdin(input.String(), "rpm", "--eval", compare)
	if err != nil {
		return nil, fmt.Errorf("native image RPM EVR comparison failed: %w\n%s", err, stderr)
	}
	rows := strings.Split(strings.TrimSpace(stdout), "\n")
	if len(rows) != len(candidates) {
		return nil, fmt.Errorf("native RPM comparison returned %d rows for %d candidates", len(rows), len(candidates))
	}
	remove := make([]bool, len(rows))
	for i, row := range rows {
		if row != "0" && row != "1" {
			return nil, fmt.Errorf("invalid native RPM comparison result: %s", row)
		}
		remove[i] = row == "1"
	}
	return remove, nil
}

func imagePackageVersionArg(pkgVerName, condition, version string) string {
	if condition == "" {
		return pkgVerName
	}
	return fmt.Sprintf("%s %s %s", pkgVerName, condition, version)
}
