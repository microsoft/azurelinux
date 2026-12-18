---
name: azldev-overlays
description: "Read this before adding, changing, or diagnosing any overlay; never edit a spec or rendered file from memory. Explains how to modify a component's RPM spec or loose source files with azldev overlays (semantic patches applied at render time) instead of forking the spec, covering overlay types, the render-and-inspect loop, common failures, pitfalls, and metadata. Triggers include overlay, overlay failed, no match, spec-add-tag, spec-remove-tag, patch-add, fix spec, backport, disable test, prune subpackage, edit spec."
---

# Working with overlays

Overlays are **semantic patches** applied to a component's RPM spec and loose
source files at render time. They let you make targeted changes to an upstream
spec without forking it. Prefer an overlay over hand-editing a rendered spec:
overlays are re-applied on every render, so a manual edit to a rendered spec is
overwritten.

## The inner loop

Overlays live in the component's TOML config — inline `[[components.<name>.overlays]]`
entries, or per-file overlay documents referenced by the component's `overlay-files`
glob. They apply **in order** and are **non-atomic**: if one fails part-way, the
overlays before it stay applied.

Before adding a component-level `overlay-files` setting, inspect the component and
its applicable project, distro, and component-group `default-component-config`.
If it already inherits `overlay-files = ["overlays/*.overlay.toml"]`, add new
matching files under the component's `overlays/` directory without changing its
`.comp.toml`. An existing directory alone does not enable discovery; a matching
pattern must be configured or inherited. Relative inherited patterns resolve from
the concrete component config's directory, or the matched spec's directory for
spec-discovered components. An explicit list replaces inherited patterns rather
than extending them; `overlay-files = []` disables them. Set a component-level
list only when no applicable pattern exists or a different list is needed.

1. Add or edit the overlay file (preferred for new work), or an inline overlay in
   the component config.
2. Re-render and inspect the result:

   ```sh
   # Locked component:
   azldev comp render -p <name>
   # Lockless component (listed in lockless-components.txt):
   azldev comp render -p <name> --commit-message "Describe the overlay changes"
   ```

   Read the rendered spec (under `specs/`) to confirm the change
   landed where you intended, and iterate until it is correct.
3. For a locked component, finalize the lock and changelog with the normal
   end-of-work refresh (see the `azldev-update-component` skill): update the lock,
   commit, then re-render and amend.
   For a lockless component, stage and commit the overlay inputs and rendered
   output together. Do not update its lock file or re-render after committing;
   see the `azldev-refresh-upstream-commit` skill. Refresh the upstream commit
   only when source resolution changes, not for overlay-only edits.

Config errors reference the offending overlay by its `description`, so give every
overlay a short, specific `description`.

## Spec editor selection

The structural editor is the default. It preserves conditional and section structure
more reliably than the line-oriented editor. The `legacy` editor is deprecated and
emits a warning when selected with `--spec-editor legacy`; it will be removed in a
future release. The former `experimental` value is no longer accepted.

## Diagnose common failures

Start with `azldev comp diff-sources -p <name>` to see the exact overlay effect.
Use separate pre/post `prep-sources` directories only when you need persistent trees
for deeper inspection.

| Symptom | Likely cause and fix |
| --- | --- |
| `spec-add-tag`: tag already exists | Upstream already has the tag. Use `spec-set-tag`, or `spec-update-tag` when its prior existence is an invariant. |
| `spec-search-replace`: no match | Inspect the current upstream line, check TOML regex quoting, and narrow the expression to the actual section/package. |
| Section or file not found | Inspect the upstream spec/source names; upstream may have renamed or removed the target. |
| Overlay applies but output/build is wrong | Inspect `diff-sources` for an over-broad match, malformed replacement, or a dependency/file change the overlay omitted. |

## Choosing an overlay type

Match the change to the narrowest overlay type. Required fields are enforced when
the config loads, so a missing field fails fast rather than at apply time.

### Spec overlays (structured `.spec` edits)

| Type | Use for | Required |
| --- | --- | --- |
| `spec-add-tag` | add a tag; fails if it already exists | `tag`, `value` |
| `spec-insert-tag` | add a tag next to its family (e.g. after the last `Source*`) | `tag`, `value` |
| `spec-set-tag` | set a tag, replacing it if present or adding it if not | `tag`, `value` |
| `spec-update-tag` | change an existing tag; fails if it is missing | `tag`, `value` |
| `spec-remove-tag` | delete tag instances; without `value`, deletes every instance | `tag` |
| `spec-prepend-lines` | insert lines at the top of a section (or the whole file) | `lines` |
| `spec-append-lines` | insert lines at the end of a section (or the whole file) | `lines` |
| `spec-search-replace` | regex replace within a section (or the whole spec) | `regex` |
| `spec-remove-section` | delete a whole section | `section` |
| `spec-remove-subpackage` | delete every section of a sub-package | `package` |
| `patch-add` | add a `.patch` file and register it in the spec | `source` |
| `patch-remove` | remove a patch and its spec references | `file` |

### File overlays (loose non-spec files; never `.spec`)

| Type | Use for | Required |
| --- | --- | --- |
| `file-prepend-lines` | prepend lines to a file | `file`, `lines` |
| `file-search-replace` | regex replace in a file | `file`, `regex` |
| `file-add` | copy in a new file; fails if it already exists | `file`, `source` |
| `file-remove` | delete a file | `file` |
| `file-rename` | rename a file in place | `file`, `replacement` |

## Rules that trip people up

- **`spec-remove-tag` without `value` removes every instance** of the named tag.
  To remove one dependency, set both `tag` and the exact `value` to match:

  ```toml
  [[components.mypackage.overlays]]
  description = "Remove an unavailable build dependency"
  type = "spec-remove-tag"
  tag = "BuildRequires"
  value = "unwanted-package"
  ```
- **`section` is optional only** for `spec-prepend-lines`, `spec-append-lines`, and
  `spec-search-replace` (omit it to target the whole spec). It is **required** for
  `spec-remove-section`.
- **`package` needs `section`** on the whole-file-capable overlays — a sub-package is
  a sub-qualifier of a section. `spec-remove-subpackage` is the exception: it takes
  `package` and rejects `section`.
- **`replacement` is literal** — `$1`-style capture-group references are not expanded;
  omit it to delete matched text.
- **Quote `regex` as a TOML literal string** — write `regex = '\.so$'`, not
  `regex = "\.so$"`. A basic (double-quoted) TOML string interprets backslash escapes, so
  `\s`, `\.`, `\d` and friends are mangled before the regex engine ever sees them; single
  quotes keep the pattern verbatim.
- **Anchor regex overlays to whole lines, and prefer macro toggles.** When
  `spec-search-replace` is unavoidable, anchor the full line (for example,
  `regex = '^%setup -q$'`) instead of matching a fragment, and combine several
  near-identical patterns into one rather than stacking brittle overlays. If the
  upstream spec already exposes a conditional such as `%if 0%{?rhel}` /
  `%if 0%{?fedora}` or a definable macro, set that macro instead of rewriting the
  line with regex; the explicit toggle survives upstream changes more reliably.
- **`spec-search-replace` matches one line at a time** — the pattern is applied to each
  spec line independently, so it can never span a newline and `(?s)`/DOTALL does nothing.
  For a multi-line change use a structured spec overlay (`spec-remove-section`,
  `spec-prepend-lines`/`spec-append-lines`, etc.). `file-search-replace` is different: it
  matches against the whole file, so multi-line patterns (and `(?s)`) work there.
- **`file` is a glob** (`**` supported) for the multi-file file overlays; for `file-add`
  and `file-rename` it is a single name, and `file-rename`'s `replacement` is a
  filename only (not a path).
- **`source` paths are relative** to the config that declares the overlay — the overlay
  file when loaded via `overlay-files`, otherwise the component config.
- **`file-add` lands beside the spec**, in the dist-git sources root — not inside the
  extracted upstream tree. Adding a file there does not make the build use it; wire it in
  with a `SourceN` tag plus `%prep`/`%install` steps, or use `patch-add` to change tracked
  sources.
- **Don't rename the `Name:` tag** with `spec-update-tag`/`spec-set-tag`. `%{name}` feeds
  `Source*` URLs, `%setup -n`, and `%files` paths, so renaming it silently breaks those
  references. Keep the spec `Name` aligned with the component instead.
- To add a real `.patch` file (rather than an inline edit), use `patch-add`; it copies
  the `source` into the component sources and registers a `PatchN` tag or `%patchlist`
  entry.

## Patch overlays: registration is not application

**Inspect first, choose a minimal solution second, validate third.** After registering
the patch, use `rpmspec --parse <rendered-spec>` in the target build environment, with
the build's RPM version, distro macros, architecture, macro definitions, and build
conditions. Make the referenced sources and patches available at the configured paths.
Inspect the expanded `%prep` commands and patch references, not just literal `%patch`
or `%autopatch` lines: macros can expand into shell commands, and helpers, loops, or
runtime conditions may require further inspection.

If application is missing or incorrect, make the smallest suitable overlay change.
The patterns below are examples and pitfalls, not an exhaustive list of permitted
solutions; choose another approach when the inspected workflow requires it.

If parsing fails because dependencies, macros, or referenced files are missing, report
the limitation; do not conclude that application is absent. Successful parsing does not
execute preparation or prove that a patch applies successfully or exactly once.
Re-parse after editing and validate source preparation in the target environment when
feasible, reporting any remaining uncertainty.

- **Registration is not application.** `patch-add` registers the patch; it does not
  edit application commands.
- **Check the expanded workflow.** Verify patch selection, application count, options,
  backend, directory, ordering, and conditional scope before adding commands. Account
  for automatic application, explicit commands, ranges, positional lists, and helpers
  such as `%forgeautosetup`, `%goprep`, or declarative `BuildSystem:` preparation.
- **Prefer `%patch -P N` for new explicit commands**, where supported by the target
  RPM. Use the actual assigned number and the patch's required options; do not assume
  `-p1` or infer the number from the filename. The structural editor logs assigned
  `PatchN` numbers, but not for `%patchlist` or the legacy editor. Unnumbered,
  conditional, and generated declarations require additional inspection.
- **Mixed strip levels:** Leave existing patch application commands and strip levels
  unchanged unless a change is necessary. If you split automatic patch application
  by adding `-N` to `%autosetup`, preserve its other options. Explicitly pass the
  original strip level to the newly introduced `%autopatch` command for existing
  patches: a strip level on `%autosetup -N` is not inherited by a later `%autopatch`.
  Use the new patch's required strip level. For example,
  existing patches through Patch10 require `-p2`, while Patch11 requires `-p1`:

  ```spec
  # Before
  %autosetup -p2

  # After
  %autosetup -N -p2
  %autopatch -p2 -M 10
  %autopatch -p1 11
  ```

  Verify the assigned numbers and revisit these selections when adding patches:
  this example excludes Patch12 and higher.
- **Place commands deliberately.** Respect extraction order, directory changes,
  conditionals, and multiple source trees. Use `spec-append-lines` only when the end
  of `%prep` is correct; otherwise use a narrowly anchored `spec-search-replace`.
- **Do not broaden patch selection as a shortcut.** Converting `%setup` to `%autosetup`
  or appending unbounded `%autopatch` can apply previously excluded patches. For a
  required fixed number, use `file-add` plus `spec-insert-tag`, checking collisions
  and ranges.
- **`patch-remove` leaves application commands unchanged.** Clean up individual
  `%patch` commands, positional `%autopatch` lists, and custom references. Adjust
  `-m`/`-M` bounds only if needed, not automatically.

## Document intent with `metadata`

Give non-trivial overlays a `metadata` table. It is documentation only — excluded from
the component fingerprint, so editing it never invalidates the build cache — but it
records *why* the overlay exists and *when* it can be dropped. Every metadata block
requires `category`; pick the narrowest of:

`upstream-backport`, `azl-pruning`, `azl-compatibility`, `azl-temp-workaround`,
`azl-branding-policy`, `azl-disable-flaky-tests`, `azl-disable-unsupported-tests`,
`azl-security-compliance`, `azl-release-management`, `azl-platform-adaptation`.

It also requires `upstream-status`: `upstreamed`, `upstreamable`,
`needs-upstream-hook`, `inapplicable`, or `unknown`. Add `commits` and `bugs` as
`{ url = "https://..." }` entries where they apply. `commits` is required for
`upstream-backport`, whose status must be `upstreamed` or `upstreamable`. When several
overlays share one provenance, put them in a per-file overlay document (`overlay-files`)
with a single file-level `[metadata]`.

For how to choose the right `category` and `upstream-status`, disambiguation tips, and
the TOML forms, read the `azldev-overlay-metadata` skill.

## Full reference

The tables above are the working subset. For the exhaustive field rules, metadata
constraints, and the per-file overlay format, generate the machine-readable schema
with `azldev config generate-schema` (see the `ComponentOverlay` definition), or read
azldev's overlays configuration reference.

Generated by `azldev docs agent`; do not hand-edit.
