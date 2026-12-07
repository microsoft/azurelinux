---
applyTo: "**"
excludeAgent: "cloud-agent"
---

# Maintainer approval checkpoints

## Shared reporting contract

- These checkpoints request maintainer sign-off before merging, even when the
  change is intentional. An approval requirement alone is not a correctness
  error: do not describe the change as broken or recommend reverting it solely
  because it triggers a checkpoint.
- Start each finding's title and opening sentence with "Maintainer approval
  required:" followed by the affected component or group and the change.
  Do not shorten this to "Approve ..."; identify the maintainer as the required
  approver. Keep the prefix in the comment body even if GitHub generates a
  different display heading.
- State that maintainer sign-off is required before merging. Use the severity
  and evidence specified by the checkpoint.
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
- **Severity:** severity for approval-only findings.
- **Finding:** required evidence, placement, and any consolidation rules.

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

- A change to a new **major version** (for example, `1.9.4` to `2.0.0`) requires
  a **high-severity** review comment stating that maintainer approval is required
  before merging.
- A change to a new **minor version** within the same major version (for example,
  `1.9.4` to `1.10.0`) requires a **medium-severity** review comment stating that
  maintainer approval is required before merging.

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

Low severity is appropriate for approval-only findings; it does not make
maintainer approval optional.

### Finding

Identify the affected component or group and routing change in the title.
Include the affected components and channels in the comment body, identifying
both the old and new channels for a reassignment.
