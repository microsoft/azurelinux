---
applyTo: "**"
excludeAgent: "cloud-agent"
---

# Code review guidance

## Component version changes

- Compare each affected component's effective upstream version before and after
  the PR, including changes caused indirectly by upstream pins, lock files,
  overlays, or shared defaults. Use rendered specs and component configuration
  as evidence; do not rely solely on the PR title or a literal version edit.
- A change to a new **major version** (for example, `1.9.4` to `2.0.0`) requires
  a **high-severity** review comment stating that maintainer approval is required
  before merging.
- A change to a new **minor version** within the same major version (for example,
  `1.9.4` to `1.10.0`) requires a **medium-severity** review comment stating that
  maintainer approval is required before merging.
- Start the finding's title with "Maintainer approval required:" and identify
  the component and old/new versions. Report only the major-version finding
  when both major and minor numbers change.
- Report each version-change approval requirement as an inline review comment
  on the changed line responsible for the update, not solely in the review
  summary. Include the component and old/new versions.
- Apply these checkpoints even when the version change is intentional. They
  request maintainer sign-off, not a revert or a claim that the update is broken.
  Report independently demonstrated defects separately.
- Patch-only updates (for example, `1.9.4` to `1.9.5`) and RPM release-only
  changes do not trigger this rule. Follow the upstream project's versioning
  scheme; do not invent major/minor classifications for ambiguous versions.

## Upstream end of life

- Check components newly introduced by the PR and components whose effective
  upstream version changes, including patch updates and indirect changes
  through pins, locks, overlays, or shared defaults. For version changes,
  look up both the old and new versions; for new components, check the
  introduced version only. Do not flag unchanged versions, RPM release-only
  changes, removals, or unrelated existing components.
- Look up current lifecycle data using the
  [endoflife.date v1 API](https://endoflife.date/docs/api/v1/).
  Query `https://endoflife.date/api/v1/products/{product}` and inspect
  `result.releases`. Use `/api/v1/products` to discover product names and
  aliases when needed. Follow redirects; do not guess a product or release
  cycle solely from a package name or assume every project uses major.minor
  cycles. Match the actual upstream product and its documented version scheme.
- Require maintainer approval when the resulting version's matched release
  cycle has `isEol: true` or its known `eolFrom` date is on or before six
  calendar months after the current UTC review date, inclusive. Use the review
  date, not the PR creation date. If the target month lacks that day, use its
  last day. The old version being EOL or near EOL alone does not trigger this
  checkpoint.
- Also require maintainer approval when both versions have verified
  `eolFrom` dates and the new version's date is earlier than the old version's,
  even if both dates are more than six months away. This catches support
  runway reductions such as an LTS-to-non-LTS upgrade. Compare actual dates,
  not version ordering or LTS labels alone. Equal or later EOL dates do not
  trigger this comparison rule.
- Independently require maintainer approval for an LTS-to-non-LTS move when
  the old version's matched cycle has `isLts: true` and the new version's
  matched cycle has `isLts: false`, even if EOL dates are unknown, equal, or
  later for the new version. Use the explicit API values, not release labels
  or version ordering; missing or ambiguous LTS data is not `false`.
  `ltsFrom` provides LTS-phase timing context but may be null; do not treat
  a null date as non-LTS. Do not claim this transition shortens support unless
  verified EOL dates establish that separately.
- Use `isEol` and `eolFrom` for the EOL checkpoints, not end of active support
  (`eoasFrom`), the latest available version, or extended-support expiry
  (`eoesFrom`). `isMaintained: true` or paid extended support does not by itself
  cancel the checkpoint; mention relevant extended support as context.
- Report a **medium-severity** inline comment on the changed line responsible
  for the addition or version update. Start its title with
  "Maintainer approval required:" and identify the component and the reason:
  upstream EOL, EOL within six months, an earlier EOL than the old version,
  or an LTS-to-non-LTS move.
  Include the resulting version, matched product/cycle, review date, EOL date
  (or explicitly "date unknown" when unavailable), and a clickable source
  link. For an earlier-EOL finding, include both versions,
  their matched cycles, and both EOL dates with source links. For an
  LTS-to-non-LTS finding, include both versions, matched cycles, and `isLts`
  values with source links. Combine lifecycle reasons for the same component
  into one finding. State that maintainer sign-off is required before merging,
  even when the change is intentional.
  Keep this distinct from major/minor approval.
- These lifecycle rules are support-planning checkpoints, not proof of a
  vulnerability or the end of Azure Linux support/backports. Do not call the
  package broken or require a revert solely on this basis.
- Never infer lifecycle status from model memory, missing data, a failed
  request, or an ambiguous product/cycle match. If live lookup is unavailable,
  data conflicts, or the match cannot be verified, state the lookup limitation
  in the review summary rather than inventing an EOL approval finding or
  claiming the component is supported. A null `eolFrom` alone proves neither
  EOL nor six-month proximity and cannot establish an earlier-EOL comparison.
  Missing old-version data does not suppress a verified finding about the
  resulting version's EOL or six-month proximity.

## Publication channels

- Flag any addition or removal of publication channels as requiring maintainer
  approval. This includes changes to channel definitions, component channel
  assignments, and effective assignments through defaults or group membership
  (for example, adding or removing entries in `base-packages` in
  `base/comps/components-publish-channels.toml`).
- Treat a channel reassignment as both a removal from the old channel and an
  addition to the new channel. Identify the affected components and channels
  in the finding, even when the change appears intentional.
- A channel change alone is a maintainer sign-off checkpoint, not a correctness
  error. Start each approval-only finding's title with "Maintainer approval
  required:" followed by the affected component or group and routing change.
  Do not shorten this to "Approve ..."; the title must identify the maintainer
  as the required approver.
- Low severity is appropriate for approval-only findings; it does not make
  maintainer approval optional. State that maintainer sign-off is required
  before merging the routing change.
- Do not describe the change as broken or recommend reverting it solely
  because it changes publication channels.
- Report independently demonstrated defects (such as broken dependency closure
  or a missing required rebuild) separately, with their own evidence and
  defect-focused titles. Do not conflate those defects with the sign-off request.
