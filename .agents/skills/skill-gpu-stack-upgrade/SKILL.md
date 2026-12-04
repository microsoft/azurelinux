---
name: skill-gpu-stack-upgrade
description: "[Skill] Upgrade the NVIDIA GPU driver stack and the NVIDIA DOCA/MLNX OFED stack together as one coordinated change — kernel kmods (kmod-nvidia-open, mlnx-ofa_kernel, iser/isert/srp/nfsrdma/mft, gdrcopy) and their user-space components. Use when bumping the NVIDIA driver version, the DOCA/MLNX_OFED bundle, or both. Triggers: upgrade nvidia driver, bump cuda driver, upgrade doca, upgrade ofed, MLNX_OFED bump, gpu stack upgrade, nvidia private drop."
---

# NVIDIA GPU + DOCA OFED Stack Upgrade

The NVIDIA driver and the DOCA/MLNX OFED stack are pinned in several components that
must move **together**. A partial bump produces RPMs that build but fail at runtime
(`Driver/library version mismatch`, `nvidia-peermem` symbol errors, Fabric Manager
refusing to start). This skill updates every pin in one coordinated change, builds the
stack in dependency order, and verifies version consistency before anything is committed.

Use the azldev skills for the mechanics:
[`azldev-comp-toml`](../azldev-comp-toml/SKILL.md),
[`azldev-build-component`](../azldev-build-component/SKILL.md),
[`azldev-mock`](../azldev-mock/SKILL.md), and
[`azldev-update-component`](../azldev-update-component/SKILL.md).

## Golden rules

- **One driver version everywhere.** `kmod-nvidia-open`, `nvidia-driver`,
  `nvidia-kmod-common`, `nvidia-modprobe`, `nvidia-persistenced`, `nvidia-open`, and
  `nvidia-fabric-manager` (when present) must all carry the same driver version.
- **One OFED bundle everywhere.** Every component that consumes `MLNX_OFED_SRC-*.tgz`
  must reference the same filename and SHA-512.
- **Kernel modules do not `Requires:` user-space packages, with one exception.** Kmods may
  require the kernel and other kmods (`kmod-nvidia-open`, `mlnx-ofa_kernel-modules`). User
  space may depend on kernel-side virtual provides, never the other way round. The exception
  is `kmod-gdrcopy`, which keeps `Requires: nvidia-kmod-common = <driver version>` so that
  installing it always brings in the matching GSP firmware. Never remove that line during an
  upgrade; only its version follows the driver.
- **Pass license terms through accurately, for every stack component.** This covers the
  NVIDIA user-space components, `kmod-nvidia-open` and its peermem subpackage, every
  `*-ofed` component and its `mlnx-*`/OFED kmod subpackages in the `kernel` includes,
  `gdrcopy`/`kmod-gdrcopy`, `kernel-mft`, and `xpmem`. Each binary package has its own
  `License:` tag and its own `%license` file, so audit each subpackage and not just the
  main package. The tag must be the SPDX form of the upstream project's license, taken
  from the upstream spec or the license files in the source, never from a copied
  spec-file header comment (which can list licenses the software does not use). Convert
  legacy short names such as `GPLv2+` to SPDX. Ship every upstream license file with
  `%license` (for example `LICENSE` and `COPYING`). Re-check both on every version bump,
  because upstream can change a project's license or relicense a component (for example,
  GDRCopy relicensed `gdrdrv` to dual MIT/GPL in 2.4).
- **Never downgrade** a pinned version, and never take a **major** driver-branch jump
  (for example 610 → 620) or a DOCA major/minor jump without explicit user approval.
- **Private (unreleased) drops stay local.** This repository is public. Do not commit,
  push, or open a PR that pins an unreleased version or includes drop artifacts.
- **Never commit or push without explicit user approval.**

## Inputs

Collect these with the `ask_user` tool before changing anything:

| Input | Example | Notes |
| --- | --- | --- |
| Target NVIDIA driver version | `610.57.04` | Leave unchanged to bump only OFED |
| Target DOCA release | `3.4.0` | Maps to an `MLNX_OFED_SRC-<ver>-<rel>.tgz` bundle; leave unchanged to bump only the driver |
| Source type | public / private drop | Private drops use different tarball names (see below) |
| Architectures | `x86_64 aarch64` | Both are supported by every component in the stack |

## Step 1: Inventory the current pins

The stack evolves. Discover the pins instead of assuming the list below is complete:

```bash
# Current driver and OFED versions
grep -nE '^%define (nvidia_open_version|ofa_|gdrcopy_version|mft_version)' base/comps/kernel/kernel.spec

# Every place the current versions appear (substitute the real values)
OLD_NV=610.43.02
OLD_BUNDLE=MLNX_OFED_SRC-26.04-0.8.5.0
OLD_BRANCH=610   # NVIDIA GitLab packaging branch (the driver major version)
git grep -nF -e "$OLD_NV" -e "$OLD_BUNDLE" -- base/comps ':!*/kernel.spec'
git grep -lF "$OLD_BUNDLE" -- base/comps locks
git grep -nE "nvidia-driver/-/(tree|blob)/$OLD_BRANCH" -- base/comps
```

Known pin points (verify against the grep output):

| Component | Pin point(s) |
| --- | --- |
| `kernel` | `kernel.spec`: `nvidia_open_version`, `gdrcopy_version`, `ofa_bundle_dir`, `ofa_version`, `ofa_bundle_version`, `ofa_srpm_release`, `azl_pkgrelease` (manual release) and `%changelog`; `kernel.comp.toml` `source-files` entries; checked-in `base/comps/kernel/sources` manifest |
| `kmod-*.inc` (in `kernel`) | Each extracts `<name>-<ver>-<rel>.src.rpm` from the OFED bundle and then the inner `<name>-%{ofa_version}.tar.gz` (`kernel-mft` uses a `.tgz`, and `kernel-mft` and `xpmem` have their own version and release macros) |
| `gdrcopy` / `kmod-gdrcopy` (in `kernel`) | `kernel.spec` `gdrcopy_version`; the `gdrcopy-<ver>.tar.gz` entry (filename, URI, SHA-512) in `kernel.comp.toml`; the install layout and `make` variables in `gdrcopy.inc` |
| `nvidia-driver` | `nvidia-driver.spec` `Version:`; both `.run` entries in `nvidia-driver.comp.toml`; `VERSION` default in `nvidia-generate-tarballs.sh` |
| `nvidia-kmod-common` | `Version:`; both `.run` entries in `nvidia-kmod-common.comp.toml` |
| `nvidia-modprobe`, `nvidia-persistenced` | `Version:`; source tarball filename and hash in the `.comp.toml` |
| `nvidia-open` | `Version:` (meta package) |
| All NVIDIA user-space packaging above | The `# https://gitlab.com/nvidia/packages/azure/nvidia-driver/-/tree/620?ref_type=heads` header (the branch number is the driver major; `blob/620/...` in `nvidia-cleanup-driver-files.sh`) in every packaging file, and the packaging content itself, which must follow that branch (see step 3 and step 4) |
| `nvidia-fabric-manager` (if present) | `Version:` and both redist archive hashes |
| `mlnx-tools-ofed`, `rdma-core-ofed`, other `*-ofed` components | The bundle filename and hash in the `.comp.toml`; hard-coded `Source*:` bundle names in the `.spec`; the inner SRPM version the spec extracts |
| `libnvidia-container`, `nvidia-container-toolkit` | Independent release cadence; bump only if the user asks |

## Step 2: Check compatibility before editing

- **Driver ↔ kernel:** confirm the NVIDIA open kernel modules release supports the
  Azure Linux kernel version (`grep -E '^%define specrpmversion|kextraversion' base/comps/kernel/kernel.spec`).
  Release list: <https://github.com/NVIDIA/open-gpu-kernel-modules/releases>.
- **OFED ↔ kernel:** the DOCA release notes list supported kernels. A newer kernel than
  the OFED release supports is the most common cause of `mlnx-ofa_kernel` build failures.
- **CUDA ↔ driver:** if CUDA build dependencies are pinned, check the minimum driver for
  that CUDA release in the
  [CUDA toolkit release notes](https://docs.nvidia.com/cuda/cuda-toolkit-release-notes/index.html).
  The same page maps each CUDA release to its driver branch (for example CUDA 13.5 ↔ R620).
- **GDRCopy ↔ driver:** `gdrcopy` is part of the stack and is upgraded with it; do not
  leave it at the previous pin without saying why. GDRCopy publishes no per-driver
  matrix, only minimums (see the README's Requirements and DMA-BUF sections), so match
  it this way: take the newest stable release at
  <https://github.com/NVIDIA/gdrcopy/releases> whose notes support the CUDA release of
  the target driver branch, read its release notes for packaging, architecture, and
  Makefile changes, and then prove it by building `gdrdrv` against the target open
  kernel module source and the Azure Linux kernel. Treat a GDRCopy minor bump as
  medium risk.
- **User-space packaging ↔ NVIDIA GitLab branch:** the user-space packages are adapted from
  <https://gitlab.com/nvidia/packages/azure/nvidia-driver>, which has one branch per driver
  major (`610`, `615`, `620`, ...). Always use the branch that matches the target driver
  major, and confirm it exists with
  `git ls-remote --heads https://gitlab.com/nvidia/packages/azure/nvidia-driver`. Record
  the `Version:` the branch's specs carry; if it differs from the target version, say so
  in the summary table.
- **Fabric Manager** must exactly match the driver version.

Present a summary table (component, old version, new version, risk) and get explicit
approval before continuing. Treat a driver branch change or a DOCA minor change as high risk.

## Step 3: Fetch and verify sources

Work in `base/build/work/scratch/gpu-stack-upgrade/` (never `/tmp`).

**NVIDIA (public release):**

- Kernel modules: `https://github.com/NVIDIA/open-gpu-kernel-modules/archive/refs/tags/<ver>.tar.gz`,
  saved as `open-gpu-kernel-modules-<ver>.tar.gz`.
- Driver runfiles: `https://download.nvidia.com/XFree86/Linux-x86_64/<ver>/NVIDIA-Linux-x86_64-<ver>.run`
  and the matching `Linux-aarch64` runfile.
- `nvidia-modprobe` and `nvidia-persistenced` tarballs under
  <https://download.nvidia.com/XFree86/nvidia-modprobe/> and
  <https://download.nvidia.com/XFree86/nvidia-persistenced/>.
- **Packaging branch:** fetch the old and new GitLab branches and diff them. Files such as
  specs, udev rules, `modprobe.d`/dracut snippets, systemd units, sysusers files, and
  `nvidia-boot-update` change between branches, not only the version.

  ```bash
  NEW_BRANCH=620   # the target driver major
  W=base/build/work/scratch/gpu-stack-upgrade/gitlab
  mkdir -p "$W" && git clone -q --filter=blob:none --no-checkout \
      https://gitlab.com/nvidia/packages/azure/nvidia-driver "$W/repo"
  git -C "$W/repo" fetch -q origin "$OLD_BRANCH" "$NEW_BRANCH"
  git -C "$W/repo" diff --stat "origin/$OLD_BRANCH" "origin/$NEW_BRANCH"
  # Full tree of each branch for side-by-side comparison with base/comps/<name>/
  for b in "$OLD_BRANCH" "$NEW_BRANCH"; do
      mkdir -p "$W/t$b" && git -C "$W/repo" --work-tree="$PWD/$W/t$b" checkout -q "origin/$b" -- .
  done
  ```

  Only `nvidia-driver`, `nvidia-kmod-common`, `nvidia-modprobe`, `nvidia-open`, and
  `nvidia-persistenced` are packaged here; ignore `cuda-compat` and the DKMS spec.
- Fabric Manager redist archives under
  <https://developer.download.nvidia.com/compute/cuda/redist/fabricmanager/>.
- GDRCopy: `https://github.com/NVIDIA/gdrcopy/archive/refs/tags/v<ver>.tar.gz`, saved as
  `gdrcopy-<ver>.tar.gz`. Extract the old and new tarballs side by side and diff
  `packages/`, `Makefile`, `src/gdrdrv/Makefile`, and `scripts/`: every file `gdrcopy.inc`
  installs, and every `make` variable it passes, must still exist (GDRCopy 2.7, for
  example, dropped `packages/rhel/` and added `modules-load.d`, udev, and `modprobe.d`
  files).

**NVIDIA (private drop):** the kernel source is `NVIDIA-kernel-module-source-<ver>.tar.xz`
with a different top-level directory. Update `Source6000` in `kernel.spec` and every
build-directory path in `kmod-nvidia-open.inc` and `gdrcopy.inc` to match, copy the
tarball next to `kernel.spec`, and replace the GitHub `source-files` entry with a
`sources` manifest line. Keep the change local.

**DOCA OFED:** browse <https://linux.mellanox.com/public/repo/doca/> for
`<doca-ver>/SOURCES/mlnx_ofed/MLNX_OFED_SRC-<ofed-ver>-<rel>.tgz`.

For every artifact:

```bash
sha512sum <file>
tar -tf <file> | head -1        # confirm the top-level directory the spec expects
```

For the OFED bundle, read the **inner** SRPM versions. NVIDIA sometimes respins an inner
SRPM without renaming the bundle (for example, bundle `0.8.5.0` containing
`mlnx-ofa_kernel-...-OFED.26.04.0.8.5.1`), which is why `ofa_srpm_release` is tracked
separately from the bundle name in `ofa_bundle_dir`:

```bash
tar -tzf MLNX_OFED_SRC-<ver>-<rel>.tgz | grep 'SRPMS/.*\.src\.rpm$' | sed 's#.*/##' | sort
```

Confirm that every SRPM the kmod includes and OFED user-space specs extract still exists
under the same name. Report any that were renamed, added, or removed.

## Step 4: Apply the edits

1. `kernel.spec`: update `nvidia_open_version` and the `ofa_*` defines, bump
   `azl_pkgrelease` (or reset it when the kernel version also changes), and add a
   `%changelog` entry listing both stacks' new versions.
2. `kernel.comp.toml` and `base/comps/kernel/sources`: replace filenames, URIs, and
   SHA-512s. A stale line in `sources` survives rendering and breaks the build.
3. Dry-run every Azure Linux patch against the new sources, for example:

   ```bash
   patch --dry-run -p1 -d <extracted-nvidia-src> \
       < base/comps/kernel/nvidia-conftest-allow-mlnx-ofed-kernel-dir.patch
   ```

   Rebase patches that no longer apply. Drop patches that upstream has absorbed.
4. User-space NVIDIA components: update `Version:` and all source hashes, then make the
   packaging match the target GitLab branch (step 3). Port each upstream old-to-new branch
   change instead of only bumping versions:

   - Normalize the old version string in the old-branch copy of each spec, then apply
     `diff -u t$OLD_BRANCH/<f> t$NEW_BRANCH/<f> | patch` to `base/comps/<name>/<f>` and
     review every hunk. Copy added files, delete removed ones, and add or remove
     `Source:` and `%files` entries to match.
   - Keep the intentional Azure Linux deltas: `%autorelease`/`%autochangelog`, SPDX
     `License:`, sources taken from the `.run` installers, and the `%{_sbindir}`
     install path for `nvidia-boot-update`.
   - Keep `nvidia-cleanup-driver-files.sh` and `%files` consistent: every payload the new
     branch ships in a subpackage must not be stripped, and every stripped payload must
     not be listed in `%files`.
   - Update the `# https://gitlab.com/nvidia/packages/azure/nvidia-driver/-/tree/620?ref_type=heads`
     header (and the `blob/620/...` link) in every packaging file so the number is the new
     branch.
5. GDRCopy: update `gdrcopy_version` in `kernel.spec`, the source entry in
   `kernel.comp.toml`, and `gdrcopy.inc` for any packaging or build changes found in
   step 3. Keep `Requires: nvidia-kmod-common = %{nvidia_open_version}` on `kmod-gdrcopy`.
6. OFED user-space components: update the bundle filename/hash in every `.comp.toml` and
   any hard-coded bundle name or inner version in the `.spec`.
7. Confirm nothing still references the old versions:

   ```bash
   git grep -nF -e "$OLD_NV" -e "$OLD_BUNDLE" -- base/comps locks ':!*/kernel.spec'
   git grep -nE "nvidia-driver/-/(tree|blob)/$OLD_BRANCH" -- base/comps
   ```

   Only historical `%changelog` lines in `kernel.spec` may still mention old versions, and
   no GitLab link may still point at the old branch.

## Step 5: Locks and render

Run `azldev comp update -p <name>` and `azldev comp render -p <name>` for every
component you touched. Check that `specs/k/kernel/sources` contains the new hashes.

## Step 6: Build in dependency order

Allocate a fresh workspace for every run and use its identifier for both the Mock root and the local
repository. A fixed root name makes concurrent runs contend for one Mock root, and a fixed repository
lets a later run reuse the previous upgrade's RPMs, which masks missing prerequisites (see the
isolated latest-only builds rule in [AGENTS.md](../../../AGENTS.md)).

A fresh root and an empty repository are not enough: the Mock config still enables the
production and preview repositories, which keep historical versions, and `best=1` alone does not
hide them. `prep_latest_only` therefore computes, across every enabled repository and this run's
local repository, the newest `epoch:version-release` per package name and architecture. It then
excludes every older build through a per-run copy of the Mock config. Run it before each build
command, because each build adds RPMs to the local repository and can make a remote package stale.

```bash
RUN_ID="$(date -u +%Y%m%dT%H%M%SZ)-$$"
ARCH="$(uname -m)"
WS="base/build/work/scratch/gpu-stack-upgrade/$RUN_ID"
OUT="$WS/repo"
mkdir -p "$OUT"

# The override file replaces the whole version entry, so keep every field of the original.
cat > "$WS/run.toml" <<EOF
[distros.azurelinux.versions.'4.0-preview']
description = "Azure Linux 4.0 (prod + preview)"
release-ver = "4.0"
mock-config-x86_64 = "$PWD/$WS/mock/azurelinux-4.0-preview-x86_64.cfg"
mock-config-aarch64 = "$PWD/$WS/mock/azurelinux-4.0-preview-aarch64.cfg"
kiwi-config-override = "kiwi/azl4/azurelinux-4.0-kiwi-override.yml"

[distros.azurelinux.versions.'4.0-preview'.default-component-config]
spec = { type = "upstream", upstream-distro = { name = "fedora", version = "43", snapshot = "2026-10-01T00:00:00+00:00" } }
EOF

OPT="--config-file $PWD/$WS/run.toml --mock-config-opt root=azl-4.0-preview-$ARCH-gpu-stack-$RUN_ID --preserve-buildenv on-failure"

# The subshell body keeps `set -e`/pipefail out of your shell. A failed query must abort the build,
# otherwise an empty exclusion list silently lets historical RPMs back in.
prep_latest_only() (
    set -euo pipefail
    createrepo_c -q "$OUT" || exit 1
    qf='%{name}-%{evr}.%{arch}\n'
    args=(--refresh --disablerepo='*' --available --forcearch "$ARCH" --repofrompath="local,$PWD/$OUT")
    # Keep each repository's excludepkgs so the latest-version query sees what Mock sees.
    repos="$(awk 'FNR==1||/^\[/{ if (u) print u "\t" x; u=""; x="" }
        /^baseurl=/{u=substr($0,9)} /^excludepkgs=/{x=substr($0,13)}
        END{ if (u) print u "\t" x }' distro/mock/azl4/azurelinux-4.0*.tpl | sort -u)" || exit 1
    [ -n "$repos" ] || exit 1
    i=0
    while IFS=$'\t' read -r url excl; do
        args+=(--repofrompath="remote$i,${url//\$basearch/$ARCH}")
        if [ -n "$excl" ]; then args+=(--setopt="remote$i.excludepkgs=$excl"); fi
        i=$((i+1))
    done <<< "$repos"
    dnf repoquery "${args[@]}" --qf "$qf" | sort -u > "$WS/all.txt" || exit 1
    dnf repoquery "${args[@]}" --latest-limit=1 --qf "$qf" | sort -u > "$WS/latest.txt" || exit 1
    [ -s "$WS/all.txt" ] || exit 1
    [ -s "$WS/latest.txt" ] || exit 1
    comm -23 "$WS/all.txt" "$WS/latest.txt" > "$WS/stale.txt" || exit 1
    rm -rf "$WS/mock" || exit 1
    cp -r distro/mock/azl4 "$WS/mock" || exit 1
    cat >> "$WS/mock/azurelinux-4.0-preview-$ARCH.cfg" <<EOF
config_opts['dnf.conf'] = config_opts['dnf.conf'].replace('[main]\n', '[main]\nexcludepkgs=' + open('$PWD/$WS/stale.txt').read().replace('\n', ',').rstrip(',') + '\n', 1)
EOF
)

# 1. Kernel: builds kmod-nvidia-open, mlnx-ofa_kernel, and the other kmods together
prep_latest_only &&
azldev comp build -p kernel $OPT --local-repo-with-publish "$OUT"

# 2. NVIDIA user space
prep_latest_only &&
azldev comp build $OPT --local-repo-with-publish "$OUT" \
    -p nvidia-kmod-common -p nvidia-modprobe -p nvidia-persistenced \
    -p nvidia-driver -p nvidia-open

# 3. OFED user space (add every *-ofed component found in step 1)
prep_latest_only &&
azldev comp build $OPT --local-repo-with-publish "$OUT" -p mlnx-tools-ofed
```

Run the steps one at a time and stop if one fails. Check that the build log lists the per-run `mock/` config path.
If `distro/mock/azl4` changes the version entry or adds repositories, update the override file to match.

The kernel build takes roughly 45 minutes. Use the
[`azl-diagnose`](../../../.github/agents/azl-diagnose.agent.md) agent or the
[`azldev-build-component`](../azldev-build-component/SKILL.md) skill for failures.

## Step 7: Verify

1. **Version consistency:** check only this run's artifacts (`$OUT`, not shared
   `base/out`), and compare each package with its own pin.

   ```bash
   # Driver-coupled packages only; nvidia-container-toolkit and libnvidia-container are
   # versioned independently and must not be compared with the driver version.
   find "$OUT" -name '*.rpm' ! -name '*.src.rpm' \
       \( -name 'kmod-nvidia-open-*' -o -name 'nvidia-driver*' -o -name 'nvidia-kmod-common-*' \
          -o -name 'nvidia-modprobe-*' -o -name 'nvidia-persistenced-*' -o -name 'nvidia-open-*' \) \
       -exec rpm -qp --qf '%{NAME} %{VERSION}\n' {} + | sort -u
   # OFED kmods carry the kernel suffix in %{RELEASE}; kernel-mft and xpmem have their own versions.
   find "$OUT" -name '*.rpm' ! -name '*.src.rpm' \
       \( -name '*ofa_kernel*' -o -name 'iser-*' -o -name 'isert-*' -o -name 'srp-*' -o -name 'mlnx-nfsrdma-*' \) \
       -exec rpm -qp --qf '%{NAME} %{VERSION}-%{RELEASE}\n' {} + | sort -u
   find "$OUT" -name '*.rpm' ! -name '*.src.rpm' \( -name '*mft*' -o -name '*xpmem*' \) \
       -exec rpm -qp --qf '%{NAME} %{VERSION}-%{RELEASE}\n' {} + | sort -u
   ```

   Every driver-coupled package must show the target driver version. Every OFED kmod must
   show the target `ofa_version` and the release built from the kernel's OFED release
   macros plus the kernel suffix. `kernel-mft` must match `mft_version`, and `xpmem` its
   own pin.

2. **License terms:** audit every package of the stack, not only the ones whose version
   changed.

   ```bash
   # Source side: every License tag and %license entry for the components found in step 1.
   grep -nE '^(Name|License):|^%license|^%package' \
       base/comps/nvidia-*/*.spec base/comps/*-ofed/*.spec base/comps/kernel/*.inc
   # Built side: the tag and license files of each RPM from this run.
   find "$OUT" -name '*.rpm' ! -name '*.src.rpm' \
       -exec rpm -qp --qf '%{NAME} %{LICENSE}\n' {} + | sort -u
   find "$OUT" -name '*.rpm' ! -name '*.src.rpm' \
       -exec sh -c 'for r; do echo "== $r"; rpm -qLp "$r"; done' _ {} +
   ```

   Compare each result with its source of truth:
   - OFED components and kmods: the `License:` tag of the matching spec inside the bundle's
     SRPM (`rpm2cpio <srpm> | cpio -idm '*.spec'`) and the `COPYING`/`LICENSE` files in
     the project tarball.
   - `kmod-nvidia-open`: `COPYING` in `open-gpu-kernel-modules-<driver version>`.
   - `nvidia-modprobe`, `nvidia-persistenced`: the license files in the matching NVIDIA
     source tarball.
   - `nvidia-driver`, `nvidia-kmod-common`, `nvidia-open`: the license text shipped with
     the driver. If it changed from the previous version, stop and ask the user before
     changing the tag.
   - `gdrcopy`: `LICENSE` in the release tarball and the release notes. The userspace
     library and `gdrdrv` can carry different licenses, so tag each subpackage on its own.

   Confirm that each tag is the SPDX equivalent, that `rpm -qLp` lists every upstream
   license file, and that no subpackage ships without its `%license` file. Report any
   mismatch before changing a tag.

3. **Dependency direction:** `rpm -qpR` on every `kmod-*`, `iser*`, `srp`,
   `mlnx-nfsrdma`, and `mlnx-ofa_kernel-modules` RPM must not introduce driver user-space
   dependencies, except for the firmware dependency below. Allow kernel and kmod
   requirements, scriptlet tools such as `kmod`, `systemd`, and `/bin/sh`, and
   RPM-generated requirements. Retain `nvidia-kmod-common = <driver version>` on
   `kmod-gdrcopy` and confirm it matches the driver version.

4. **Module ABI:** for `gdrdrv`, `nvidia-peermem`, and the OFED ULP modules, confirm the
   modversion CRCs they import match the providing modules (`modprobe --dump-modversions`
   against the provider's `__crc_*` symbols) and that `depmod` resolves the intended
   override (`modprobe -d <root> -S <kver> --show-depends <module>`). Also run
   `rpm -qlp` on `kmod-gdrcopy` and `gdrcopy`: the `gdrdrv` module and every load, udev,
   and device-node file of the upstream layout must be packaged, and no file from the
   previous layout (for example a `gdrcopy.service`) may remain.

5. **Mock smoke test:** install `kernel-core`, `kernel-modules-core`, `kmod-nvidia-open`,
   `mlnx-ofa_kernel-modules`, and the user-space RPMs together in a fresh Mock chroot
   (see [`azldev-mock`](../azldev-mock/SKILL.md)). Mock shares the host's running kernel,
   so `modinfo` without `-k` inspects the host kernel's modules. Inside the chroot, set
   `KVERREL` to the newly installed kernel's full release (its directory name under
   `/lib/modules`), then check `modinfo -k "$KVERREL" -F version nvidia` and verify that
   `nv-fabricmanager --version` (if built) reports the target version.

6. **Hardware validation** (cannot be done in Mock): driver load, CUDA samples,
   NCCL over NVLink and InfiniBand with GPUDirect RDMA, and a stress run on a GPU VM.
   State clearly in the report that this is still outstanding.

## Step 8: Report and finalize

Produce a summary: version table, sources and hashes, patches rebased or dropped,
build results per architecture, verification results, and outstanding hardware tests.

Finalization (only after the user approves each step):

1. Propose a conventional commit message, for example
   `feat(gpu-stack): upgrade NVIDIA driver to <ver> and DOCA OFED to <ver>`.
2. Commit, re-render the touched components, and amend so the rendered specs match the
   committed state (see [`azldev-update-component`](../azldev-update-component/SKILL.md)).
3. Do not push or open a PR unless the user explicitly asks. Never push private-drop pins.
