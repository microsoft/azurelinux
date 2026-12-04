# KubeVirt 1.9.1 upgrade

Baseline: 1.8.4-5.azl3, checkout `cd62714ae2c86aef713953439fd2f5003a01eebc`,
branch `user/guptaharshit/kubevirt-upgrade-azl-2612`.
Pre-existing changes to both x86_64 LKG manifests and the untracked top-level
libvirt upgrade record are preserved and excluded from this package commit.

## Evidence and decisions

Hypothesis checked before editing: exact target sources and transition history
identify the minimum packaging changes needed while preserving Azure Linux
package policy.

Official source:
<https://github.com/kubevirt/kubevirt/archive/refs/tags/v1.9.1.tar.gz>.
SHA-256: `24b1010a959586a980795ab2c3cb7cb45f64758363b491fd247b27a2b968ba85`.
The release identifies the signed Git tree as its primary source artifact:
<https://github.com/kubevirt/kubevirt/releases/tag/v1.9.1>.
Both exact 1.8.4 and 1.9.1 archives were extracted for comparison.
The official Fedora dist-git URL
`https://src.fedoraproject.org/rpms/kubevirt.git` has no repository, so no
Fedora-version comparison or Fedora policy changes were imported.

| Area | Baseline / target evidence | Action |
| --- | --- | --- |
| Version and sources | Target tag v1.9.1; vendor source generated locally | Set 1.9.1-1, update both hashes and component registration |
| Build options | `hack/build-go.sh` and `hack/build-manifests.sh` unchanged | Keep PIE, all binaries, manifests, architecture conditions and package boundaries |
| Build dependencies | Target `go.mod` and `go.work` require Go 1.26.0 | Raise BuildRequires from Go 1.25 to 1.26 |
| Runtime dependencies | No spec contract change required | Preserve existing requirements and guestfs-tools conflict |
| Installed files | All source configuration and script inputs still exist | Preserve installation and file lists; verify against built RPMs |
| Tests | Existing SPEC has no `%check`; build compiles functional tests | Preserve policy; do not claim Kubernetes/runtime tests ran |
| Vendor security policy | Existing generator pins grpc 1.83.2 and swag 0.27.1 | Regenerate vendor-v1 and refresh the two corresponding metadata patches |

The existing unmodified generator was run with `--pkgVersion 1.9.1
--vendorVersion 1`. Its deterministic vendor archive has SHA-256
`d58b64eeae0e23793e70292b0b65dfb3a96662d8062e92ce1ec60c17f49f9ee6`.
The host Go command automatically obtained upstream Go 1.26.0 for source
generation. The RPM build must independently satisfy its Go BuildRequires.
Downloaded/generated archives remain ignored, not committed.

## Patch disposition

| Patch | Decision and evidence |
| --- | --- |
| CVE-2025-11065 | Retain unchanged: mapstructure error-message hardening applies to regenerated vendor |
| CVE-2026-84445 | Refresh grpc module metadata against target go.mod/go.sum; retain grpc 1.83.2 and CVE-2026-84304 protection; retain target Go 1.26 directive |
| CVE-2026-56855 | Retain unchanged: established SSH channel message validation applies |
| CVE-2026-78662 | Retain unchanged: undecided SSH channel traffic rejection applies |
| CVE-2026-93450 | Refresh swag module metadata to 0.27.1 against target, after grpc metadata patch |
| CVE-2026-107324 | Retain unchanged: BSON integer-length overflow protection applies |
| CVE-2026-107325 | Retain unchanged: BSON minimum-length checks apply |
| CVE-2026-61801 | Remove as obsolete: target removes runc/libcontainer, including vulnerable user parser; absent from go.mod/go.sum, regenerated vendor/modules.txt and source imports. Target uses standalone opencontainers/cgroups instead |
| CVE-2026-78659 | Retain unchanged: HTTP/2 trailer limits apply |
| CVE-2026-78660 | Retain unchanged: malformed HTTP/2 framing header removal applies |
| CVE-2026-78663 | Retain unchanged: HTTP/2 double-refund protection applies |
| CVE-2026-78669 | Retain unchanged: HTTP/2 initial-window work limits apply |
| CVE-2026-97032 | Retain unchanged: HPACK encoder race fix applies |
| CVE-2026-13201 | Remove as upstreamed: exact reverse-application check passes against pristine target safepath implementation and tests |
| CVE-2026-13622 | Remove as upstreamed: exact reverse-application check passes for all target migration-proxy changes |
| CVE-2026-78661 | Retain unchanged: HTML text coalescing complexity fix applies |
| CVE-2026-97045 | Retain unchanged: HTML ancestor namespace rendering checks apply |

Keep stable patch numbering. The final patch sequence must pass from pristine
source after replacing vendor, using `%autopatch -p1` semantics.

## Validation

PASS: JSON/version/hash checks, x86_64 and aarch64 SPEC parsing, unchanged
expanded package/runtime contracts, and the complete 14-patch sequence against
clean target sources with regenerated vendor. `go list -mod=vendor` for virtctl
and safepath also passed on the final prepared tree.

The focused x86_64 build succeeded with LKG `3-0-20261202`, toolchain manifest
commit `54534305b8b59e03ddd6ad1396bf213a24a295d1`. Commands, from `toolkit/`:

```sh
sudo -A make toolchain -j"$(nproc)" REBUILD_TOOLCHAIN=n REBUILD_TOOLS=y DAILY_BUILD_ID=lkg
sudo -A make clean-input-srpms DAILY_BUILD_ID=lkg REBUILD_TOOLS=y
sudo -A make build-packages DAILY_BUILD_ID=lkg REBUILD_TOOLS=y \
  SRPM_PACK_LIST=kubevirt PACKAGE_REBUILD_LIST=kubevirt \
  RUN_CHECK=y SRPM_FILE_SIGNATURE_HANDLING=enforce
```

The build used Go 1.27.4, libvirt 11.10.0 and libnbd 1.18.3 from available Azure
Linux RPMs. It produced 12 nonempty binary RPMs under `out/RPMS/x86_64/` and
`out/SRPMS/kubevirt-1.9.1-1.azl3.src.rpm`. All report the expected version,
release, architecture and source RPM. Payload audit confirmed root ownership,
licenses, expected binaries/configuration, and no multiply owned non-directory
files. The base SPEC has no base `%files` section and intentionally produces
only the existing 12 subpackages. Runtime library requirements correspond to
available glibc, libnbd and libvirt packages.

`RUN_CHECK=y` requested the existing test policy, but this SPEC has no `%check`.
The build compiled Go code, ran its existing `go vet` steps, and compiled and
packaged `/usr/bin/virt-tests`; Kubernetes/end-to-end tests were not executed.
No other package upgrade or test ran concurrently.

Logs are under `build/logs/kubevirt-upgrade-1.9.1/`; the detailed build log is
`build/logs/pkggen/rpmbuilding/kubevirt-1.9.1-1.azl3.src.rpm.log`.
Source hydration used the local ignored archives with hash enforcement, not a
source-store upload or a clean source-store availability test.

Nonpatch whitespace checks passed. Refreshed unified diffs were checked with
patch-context whitespace allowances (`core.whitespace=-blank-at-eol,-space-before-tab`);
their context prefixes are not source-code whitespace changes. The existing
SPEC linter could not run because its `pyrpm` Python prerequisite is missing.
Build warnings about the hostname and an absent `tss` account concern the
temporary build environment. The duplicate virt-launcher directory declaration
is present in the baseline SPEC; the resulting RPM has a single directory entry.
