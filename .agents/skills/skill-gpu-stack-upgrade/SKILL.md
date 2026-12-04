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
git grep -nF -e "$OLD_NV" -e "$OLD_BUNDLE" -- base/comps ':!*/kernel.spec'
git grep -lF "$OLD_BUNDLE" -- base/comps locks
```

Known pin points (verify against the grep output):

| Component | Pin point(s) |
| --- | --- |
| `kernel` | `kernel.spec`: `nvidia_open_version`, `ofa_version`, `ofa_bundle_version`, `ofa_vendor_release`, `ofa_srpm_release`, `azl_pkgrelease` (manual release) and `%changelog`; `kernel.comp.toml` `source-files` entries; checked-in `base/comps/kernel/sources` manifest |
| `kmod-*.inc` (in `kernel`) | Each extracts `SRPMS/<name>-*.src.rpm` from the OFED bundle and then `<name>-%{ofa_version}.tgz` (or its own version macro, such as `mft_version`) |
| `nvidia-driver` | `nvidia-driver.spec` `Version:`; both `.run` entries in `nvidia-driver.comp.toml`; `VERSION` default in `nvidia-generate-tarballs.sh` |
| `nvidia-kmod-common` | `Version:`; both `.run` entries in `nvidia-kmod-common.comp.toml` |
| `nvidia-modprobe`, `nvidia-persistenced` | `Version:`; source tarball filename and hash in the `.comp.toml` |
| `nvidia-open` | `Version:` (meta package) |
| `nvidia-fabric-manager` (if present) | `Version:` and both redist archive hashes |
| `mlnx-tools-ofed`, `rdma-core-ofed`, other `*-ofed` components | The bundle filename and hash in the `.comp.toml`; hard-coded `Source*:` bundle names in the `.spec`; the inner SRPM version the spec extracts |
| `libnvidia-container`, `nvidia-container-toolkit` | Independent release cadence; bump only if the user asks |

## Step 2: Check compatibility before editing

- **Driver ↔ kernel:** confirm the NVIDIA open kernel modules release supports the
  Azure Linux kernel version (`grep -E '^%define specrpmversion|kextraversion' base/comps/kernel/kernel.spec`).
  Release list: <https://github.com/NVIDIA/open-gpu-kernel-modules/releases>.
- **OFED ↔ kernel:** the DOCA release notes list supported kernels. A newer kernel than
  the OFED release supports is the most common cause of `mlnx-ofa_kernel` build failures.
- **CUDA ↔ driver:** if `gdrcopy` or CUDA build dependencies are pinned, check the
  minimum driver for that CUDA release in the
  [CUDA toolkit release notes](https://docs.nvidia.com/cuda/cuda-toolkit-release-notes/index.html).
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
- Fabric Manager redist archives under
  <https://developer.download.nvidia.com/compute/cuda/redist/fabricmanager/>.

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
`mlnx-ofa_kernel-...-OFED.26.04.0.8.5.1`), which is why `ofa_srpm_release` is separate
from `ofa_vendor_release`:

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
4. User-space NVIDIA components: update `Version:` and all source hashes.
5. OFED user-space components: update the bundle filename/hash in every `.comp.toml` and
   any hard-coded bundle name or inner version in the `.spec`.
6. Confirm nothing still references the old versions:

   ```bash
   git grep -nF -e "$OLD_NV" -e "$OLD_BUNDLE" -- base/comps locks ':!*/kernel.spec'
   ```

   Only historical `%changelog` lines in `kernel.spec` may still mention old versions.

## Step 5: Locks and render

Run `azldev comp update -p <name>` and `azldev comp render -p <name>` for every
component you touched. Check that `specs/k/kernel/sources` contains the new hashes.

## Step 6: Build in dependency order

Allocate a fresh workspace for every run and use its identifier for both the Mock root and the local
repository. A fixed root name makes concurrent runs contend for one Mock root, and a fixed repository
lets a later run reuse the previous upgrade's RPMs, which masks missing prerequisites (see the
isolated latest-only builds rule in [AGENTS.md](../../../AGENTS.md)).

```bash
RUN_ID="$(date -u +%Y%m%dT%H%M%SZ)-$$"
OPT="--mock-config-opt root=azl-4.0-preview-$(uname -m)-gpu-stack-$RUN_ID --preserve-buildenv on-failure"
OUT="base/build/work/scratch/gpu-stack-upgrade/$RUN_ID/repo"
mkdir -p "$OUT"

# 1. Kernel: builds kmod-nvidia-open, mlnx-ofa_kernel, and the other kmods together
azldev comp build -p kernel $OPT --local-repo-with-publish "$OUT"

# 2. NVIDIA user space
azldev comp build $OPT --local-repo-with-publish "$OUT" \
    -p nvidia-kmod-common -p nvidia-modprobe -p nvidia-persistenced \
    -p nvidia-driver -p nvidia-open

# 3. OFED user space (add every *-ofed component found in step 1)
azldev comp build $OPT --local-repo-with-publish "$OUT" -p mlnx-tools-ofed
```

The kernel build takes roughly 45 minutes. Use the
[`azl-diagnose`](../../../.github/agents/azl-diagnose.agent.md) agent or the
[`azldev-build-component`](../azldev-build-component/SKILL.md) skill for failures.

## Step 7: Verify

1. **Version consistency:**

   ```bash
   for f in base/out/rpms/*/*nvidia*.rpm; do rpm -qp --qf '%{NAME} %{VERSION}\n' "$f"; done | sort -u
   for f in base/out/rpms/*/*ofa_kernel*.rpm base/out/rpms/*/{iser,isert,srp,mlnx-nfsrdma}-*.rpm; do
       rpm -qp --qf '%{NAME} %{VERSION}-%{RELEASE}\n' "$f"
   done | sort -u
   ```

   Every NVIDIA package must show the target driver version. Every OFED kmod must show
   the target `ofa_version` and `ofa_release`.

2. **Dependency direction:** `rpm -qpR` on every `kmod-*`, `iser*`, `srp`,
   `mlnx-nfsrdma`, and `mlnx-ofa_kernel-modules` RPM must list only kernel-side
   requirements (`kernel-core-uname-r`, other kmods, `kmod`, `/bin/sh`). The one allowed
   user-space requirement is `nvidia-kmod-common = <driver version>` on `kmod-gdrcopy`;
   confirm it is still present and matches the driver version.

3. **Module ABI:** for `gdrdrv`, `nvidia-peermem`, and the OFED ULP modules, confirm the
   modversion CRCs they import match the providing modules (`modprobe --dump-modversions`
   against the provider's `__crc_*` symbols) and that `depmod` resolves the intended
   override (`modprobe -d <root> -S <kver> --show-depends <module>`).

4. **Mock smoke test:** install `kernel-core`, `kernel-modules-core`, `kmod-nvidia-open`,
   `mlnx-ofa_kernel-modules`, and the user-space RPMs together in a fresh Mock chroot
   (see [`azldev-mock`](../azldev-mock/SKILL.md)); check `modinfo -F version nvidia`
   and that `nv-fabricmanager --version` (if built) reports the target version.

5. **Hardware validation** (cannot be done in Mock): driver load, CUDA samples,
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
