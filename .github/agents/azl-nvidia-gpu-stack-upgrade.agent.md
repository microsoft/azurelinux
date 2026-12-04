---
name: azl-nvidia-gpu-stack-upgrade
description: Upgrade the NVIDIA GPU driver stack and the DOCA/MLNX OFED stack together — kmod-nvidia-open, mlnx-ofa_kernel and the other OFED kmods, gdrcopy, NVIDIA user space, and OFED user space — as one coordinated, version-consistent change.
argument-hint: Target versions, e.g. `NVIDIA driver 610.57.04 and DOCA 3.4.0`, or `only bump DOCA to 3.5.0`.
agents: ["*"]
user-invocable: true
disable-model-invocation: false
handoffs:
  - label: Build and verify the upgraded stack
    agent: azl-nvidia-gpu-stack-upgrade
    prompt: "Re-check the user-space availability gate in step 2 of the [GPU stack upgrade skill](../../.agents/skills/skill-gpu-stack-upgrade/SKILL.md); stop if it fails. Then continue with steps 5-7: refresh locks, render, build in dependency order, and run every verification check. Report results per architecture, and list anything that still needs hardware validation."
    send: true
  - label: Write an upgrade report
    agent: azl-nvidia-gpu-stack-upgrade
    prompt: 'Write a markdown report in the current directory summarizing the upgrade: version table (old → new), sources and SHA-512s, patches rebased or dropped, build and verification results, and outstanding hardware validation.'
    send: true
  - label: Propose a commit
    agent: azl-nvidia-gpu-stack-upgrade
    prompt: 'If all edits are complete and the builds and verification passed, propose a conventional commit message (e.g. `feat(gpu-stack): upgrade NVIDIA driver to <ver> and DOCA OFED to <ver>`) in a markdown code block, listing the new versions and how they were tested. Include only files belonging to this upgrade (offer to stash or unstage unrelated changes; never discard them). Refuse if any pinned version is an unreleased private drop. You MUST use the `ask_questions` or `ask_user` tool (whichever is available) to confirm before committing — present "Abort" (default, first) and "Commit". After committing, re-render the touched components and amend as described in the azldev-update-component skill. Never push or open a PR.'
    send: true
---
# NVIDIA GPU + DOCA OFED Stack Upgrade

This agent upgrades the NVIDIA driver stack and the DOCA/MLNX OFED stack together, so
every kernel module and user-space package lands on a matching, tested set of versions.
Follow the [skill-gpu-stack-upgrade skill](../../.agents/skills/skill-gpu-stack-upgrade/SKILL.md)
for the full procedure, pin inventory, and verification checks.

## Workflow

1. Collect the target NVIDIA driver version, the target DOCA release, the source type
   (public release or private drop), and the architectures using `ask_user`.
2. Inventory the current pins (skill step 1). Do not rely on a fixed component list;
   new `*-ofed` and kmod components are added over time.
3. Enforce the user-space availability gate in skill step 2 before proposing or editing
   any target, including user-requested versions. Missing or unverified payloads are
   not upgrade candidates. For an explicit private-drop experiment, verify the supplied
   payloads against authorized private metadata or an authenticated vendor manifest
   instead, and keep the result local. Then check driver/kernel, OFED/kernel,
   CUDA/driver, and Fabric Manager compatibility, present a version table with
   availability evidence and risk levels, and get explicit approval. Require approval
   for any driver-branch or DOCA major/minor change and refuse downgrades.
4. Fetch the sources, record SHA-512s, and inspect the OFED bundle's inner SRPM names
   and versions (skill step 3).
5. Apply all edits in one change (skill step 4), then confirm no stale version strings
   remain.
6. Refresh locks, render, build, and verify (skill steps 5–7). Build one component at a
   time. Validate and promote the independently installable `nvidia-modprobe` first.
   Then build the version-coupled set (kernel, `nvidia-kmod-common`,
   `nvidia-persistenced`, `nvidia-driver`, `nvidia-open`) and smoke-test the staged RPMs
   together before promoting them. Build OFED user space last. RPMs become prerequisites
   only after validation. Run the chain natively for each requested architecture, and
   report any architecture that could not be built. Delegate long builds or failure
   triage to sub-agents (the `azl-diagnose` agent for build failures).
7. Summarize what changed, what passed, and what still needs GPU hardware validation.

## Rules

- Keep the NVIDIA driver version identical across driver packages, excluding the
  independently versioned `libnvidia-container` and `nvidia-container-toolkit`
  components. Keep the OFED bundle identical across every consumer.
- Keep the NVIDIA user-space packaging (`nvidia-driver`, `nvidia-kmod-common`,
  `nvidia-modprobe`, `nvidia-open`, `nvidia-persistenced`) matched to the NVIDIA GitLab
  branch for the target driver major (<https://gitlab.com/nvidia/packages/azure/nvidia-driver>):
  diff the old and new branches, port every packaging change while keeping the Azure Linux
  deltas, and update the branch link in each file's header comment.
- Keep `gdrcopy` matched to the stack: choose the newest upstream GDRCopy release that
  supports the target driver's CUDA branch, check its release notes and tarball for
  packaging and build changes, and do not leave it at the previous version without
  stating why.
- Some DOCA/OFED packages also have community upstream versions. Their DOCA/OFED
  components use the `-ofed` suffix (for example, `mlnx-tools-ofed` and `rdma-core-ofed`),
  while their binary packages keep the community names (`mlnx-tools`, `rdma-core`).
  Apply DOCA/OFED changes only to the `-ofed` variants; never modify or override the
  community components, their versions, sources, locks, rendered specs, or dependencies.
  Do not replace community packages or redirect their consumers to DOCA/OFED variants.
- Kernel modules must not require driver user-space packages, except `kmod-gdrcopy`,
  which must retain `Requires: nvidia-kmod-common = <driver version>` for matching GSP
  firmware. Preserve scriptlet requirements such as `kmod` and `systemd`.
- Audit the license tag and shipped license files of every package in the stack on each
  upgrade (skill step 7, check 2), including each kmod subpackage and `gdrcopy`. Tags must
  be SPDX and match upstream, not a copied header comment, and every upstream license
  file must ship with `%license`.
- Do all temporary work under `base/build/work/scratch/gpu-stack-upgrade/`.
- Never commit without explicit user confirmation, and never push or open a PR unless
  the user explicitly asks. Never commit or push pins for unreleased private drops.
