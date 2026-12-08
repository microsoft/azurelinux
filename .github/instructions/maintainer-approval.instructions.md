---
applyTo: "**"
excludeAgent: "cloud-agent"
---

# Maintainer approval checkpoints

## Shared reporting contract

- These checkpoints request maintainer sign-off before merging, even when the
  change is intentional. An approval requirement alone is not a correctness
  error: do not describe the change as broken or recommend reverting it solely
  because it triggers a checkpoint. The frozen components checkpoint is an
  exception: it requires recommending rejection and closure of the PR for
  the affected component's listed freeze reason.
- Start each finding's title and opening sentence with "Maintainer approval
  required:" followed by the affected component or group and the change.
  Do not shorten this to "Approve ..."; identify the maintainer as the required
  approver. Keep the prefix in the comment body even if GitHub generates a
  different display heading.
- State that maintainer sign-off is required before merging and provide the
  evidence specified by the checkpoint.
- Assign each review comment the severity level specified by its checkpoint.
  Writing a severity label in the comment body does not satisfy this requirement.
- Evaluate each checkpoint independently. Follow its finding-placement and
  consolidation rules; do not assume one finding per component across all
  checkpoints.
- Report independently demonstrated defects (such as broken dependency closure
  or a missing required rebuild) separately, with their own evidence and
  defect-focused titles. Do not conflate defects with the sign-off request.

## How to read each checkpoint

Each checkpoint uses the following fields in addition to the shared contract:

- **Inspect:** inputs and effective changes to examine, including indirect
  changes.
- **Requires approval when:** conditions that trigger the checkpoint.
- **Does not trigger when:** exclusions and ambiguity handling.
- **Severity:** severity level to assign to approval-only review comments.
- **Finding:** required evidence, placement, and any consolidation rules.

## Frozen components

### Inspect

The following components must not be updated for the listed reasons:

| Component | Freeze reason |
| --- | --- |
| `SymCrypt` | Changes affect FIPS certification |
| `openssl-fips-provider` | Changes affect FIPS certification |

Inspect all direct and indirect changes that could alter their shipped
binaries, not just upstream version changes. Examine component definitions,
local specs, sources, patches, overlays, pins, lock files, release/rebuild
changes, and effective build settings, including shared defaults, toolchains,
and build dependencies. Use component configuration and rendered specs to
trace indirect changes to the affected frozen component.

### Requires approval when

Any change could alter a listed frozen component's shipped binaries, including
patch-only updates, downstream patches, build-setting changes, and rebuilds
without an upstream version change. Apply this checkpoint even when the
change is intentional, described as a security fix, or passes build and
runtime tests. Do not require proof of changed binary bytes before reporting
an input change that could alter them.

These are frozen components, not routine updates awaiting sign-off. Warn
maintainers of the affected component's listed freeze reason and recommend
rejecting and closing the PR rather than approving it as a normal update.

### Does not trigger when

The change only affects documentation, comments, or organization and cannot
alter the frozen components' shipped binaries or cause their rebuild. Do not
flag unrelated changes merely because they mention a freeze reason or depend
on a frozen component. `SymCrypt-OpenSSL` and `openssl` are not themselves on this frozen
list; changes to them trigger this checkpoint only if they could also alter
a listed component's shipped binaries.

### Severity

Assign the review comment a **severity level of High**, regardless of whether
the change is a major, minor, patch-only, or release-only update.

### Finding

Report an inline review comment on the changed line responsible for the
change, with one frozen-component finding per affected component. Start the
title and opening sentence with "Maintainer approval required:" and identify
the frozen component and change. Explain the direct or indirect effect on
its shipped binaries, include old/new versions when applicable, and explain
the affected component's listed freeze reason. Explicitly recommend that
maintainers **reject and close the PR**; passing tests or ordinary maintainer sign-off
does not remove this freeze.

## Component version changes

### Inspect

Compare each affected component's effective upstream version before and after
the PR, including changes caused indirectly by upstream pins, lock files,
overlays, or shared defaults. Use rendered specs and component configuration
as evidence; do not rely solely on the PR title or a literal version edit.
Follow the upstream project's versioning scheme.

### Requires approval when

- The component changes to a new **major version**, such as `1.9.4` to `2.0.0`.
- The component changes to a new **minor version** within the same major version,
  such as `1.9.4` to `1.10.0`.

### Does not trigger when

Patch-only updates (such as `1.9.4` to `1.9.5`) and RPM release-only changes do
not trigger this checkpoint. Do not invent major/minor classifications for
ambiguous versions.

### Severity

- For a **major-version change**, assign the review comment a **severity level
  of High**.
- For a **minor-version change**, assign the review comment a **severity level
  of Medium**.

### Finding

Identify the component and old/new versions in the title and comment body.
Report each approval requirement as an inline review comment on the changed
line responsible for the update, not solely in the review summary. Report only
the major-version finding when both major and minor numbers change.

## Publication channels

### Inspect

Examine channel definitions, component channel assignments, and effective
assignments through defaults or group membership. This includes adding or
removing entries in `base-packages` in
`base/comps/components-publish-channels.toml`.

### Requires approval when

Any publication channel is added or removed, including through changes to
definitions or effective assignments. Treat a channel reassignment as both a
removal from the old channel and an addition to the new channel.

### Does not trigger when

No channel definition or effective channel assignment is added or removed.

### Severity

Assign approval-only review comments a **severity level of Low**. Maintainer
approval is still required before merging.

### Finding

Identify the affected component or group and routing change in the title.
Include the affected components and channels in the comment body, identifying
both the old and new channels for a reassignment.
