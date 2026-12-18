---
name: azldev-comp-toml
description: "Read this before authoring, editing, or reviewing a *.comp.toml file; do not work from memory. Explains the azldev component definition format and review workflow, covering component structure, spec sources, build config, release calculation, render options, file organization, overlay hygiene, stale files, disabled tests, and testing verification. Triggers include comp.toml, component config, review component, component hygiene, spec source, upstream-distro, build defines, release calculation, includes."
---

# Component definition files (`*.comp.toml`)

A component definition tells azldev where a package's spec comes from and how to
customize it for your distro. Every component lives under `[components.<name>]`.

Get the authoritative, always-current field list from the schema:

```sh
azldev config generate-schema
```

## Structure

A bare entry inherits everything from your distro's defaults — most upstream packages
need nothing more:

```toml
[components.curl]
```

Add sub-tables only for what you change. The fields you will reach for most:

| Field | Purpose |
| --- | --- |
| `spec` | where the spec comes from (see below) |
| `overlays` / `overlay-files` | targeted spec/source edits (see the `azldev-overlays` skill) |
| `build.defines` / `build.with` / `build.without` | RPM macro and bcond build tweaks |
| `release.calculation` | how the `Release` tag is managed |
| `render.skip-file-filter` | locked-rendering edge-case escape hatch |

Do not repeat `overlay-files = ["overlays/*.overlay.toml"]` in a component that
already inherits that pattern from `default-component-config`. Add matching files
to its `overlays/` directory instead. Check the applicable defaults first: the
directory alone does not enable discovery, and an explicit component list replaces
inherited patterns (see the `azldev-overlays` skill).

## Test mapping

Component test metadata allows at most one TMT mapping per package, either
dist-git or external. Inline declarations and catalog references count together
after group expansion and inheritance. Other test frameworks are unaffected.
For developer runs, no mapping is required: clone an FMF tree and use
`azldev component test <package> --source-dir <tree> --plan <plan>` with the
appropriate image and candidate RPM options.

## Spec source

The `spec` field selects where the spec is fetched from. When omitted, the component
inherits the distro default (normally an upstream import).

```toml
# Upstream import (the usual case) — inherits the distro's upstream version
[components.curl]

# Upstream, but pinned to a specific upstream distro/version
[components.curl]
spec = { type = "upstream", upstream-distro = { name = "fedora", version = "rawhide" } }

# Upstream package whose name differs from the component name
[components.mydistro-rpm-config]
spec = { type = "upstream", upstream-name = "redhat-rpm-config" }

# Local spec that lives in your repo (not imported from an upstream distro)
[components.mydistro-release]
spec = { type = "local", path = "mydistro-release.spec" }
```

## Build configuration

```toml
[components.mypackage.build]
defines = { rhel = "11" }      # override RPM macros
with = ["feature_x"]            # enable %bcond_with conditionals
without = ["plugin_rhsm"]       # disable %bcond_with conditionals
```

## Release calculation

`release.calculation` controls the `Release:` tag. There are four modes:

- `auto` (default) — leave `%autorelease` unchanged; otherwise bump a static
  integer Release once for each fingerprint-derived synthetic change.
- `autorelease` — force `%autorelease` handling (use when auto-detection misreads a
  spec that wraps `%autorelease` in a conditional).
- `static` — require a non-`%autorelease` static release. The default legacy
  calculation supports only an integer, `integer%{?dist}`, or `integer%{dist}`;
  other forms require `manual` or an overlay.
- `manual` — you own the `Release:` value. Use this only when render fails with a
  "non-standard Release tag" error. **A `manual` component is not bumped by the
  render/commit/amend cycle, so increment its release yourself in the same change**
  (see the `azldev-update-component` skill).

```toml
[components.mypackage.release]
calculation = "manual"
```

The temporary `--rpmdev-bumpspec` flag on `comp build`, `comp render`, and
`comp prepare-sources` opts into transactional host handling for locked components while Azure Linux
migrates. Only that path requires `rpmdev-bumpspec`, `rpmdev-packager`, `rpm`,
`rpmspec`, and Python with its RPM module. It preserves the fixed team
identity/comment/datestamp and strict source-EVR transaction checks; locks and
synthetic history still determine the number and order of bumps. Without the
flag, no bumpspec runtime discovery occurs and the legacy static calculation is
used for locked components. Lockless builds reject this flag and use Mock's
rpmautospec plugin with committed dist-git history; lockless `comp prepare-sources`
writes directly to `--output-dir` and downloads/generates sources before inline macro
setup, then applies archive overlays before spec/loose-file overlays. Lockless specs
use `%define` entries without a macros file, load directive, or generated `Source9999`.
Locked specs retain their separate macros file. Nonempty output
requires `--force`; failures can leave partial output. It does not commit changes.
It reads history from `project.rendered-specs-dir`, not
`--output-dir`, without generating synthetic history. `--without-git` removes `.git`
after successful preparation, preserving it on failure.
It supports `--skip-overlays`, `--skip-sources`, and `--allow-no-hashes`.
The lockless upstream render workflow always runs
host `rpmdev-bumpspec --legacy-datestamp -c` only for non-autorelease specs, with the
`--commit-message` text (default: detected from project commits) followed by one
`- `-prefixed line per upstream change.
It never prompts and never stages or commits; commit the rendered output yourself.
Uncommitted inputs are used as-is, but the previous render baseline is read from
committed files only.
Lockless rendering skips synthetic history and its legacy release adjustment.

## Render configuration

Local lockless components skip upstream carryover; Release and changelog remain unchanged.
They exclude the TOML defining the local spec path, retain other TOML sidecars,
and participate in unchanged-render checks.

azldev reads `lockless-components.txt` beside the top-level `azldev.toml`.
Listed component names use the lockless workflow for every command;
all others use lock files. A missing or empty list means all components use
locks. List every component to use a fully lockless workflow.
Use `comp refresh-upstream-commit` for listed components and `comp update`
for unlisted components; each command skips the other mode.

`render.skip-file-filter = true` keeps all source and patch files during locked render.
Locked rendering normally prunes files not referenced by the rendered spec; set this only for
the rare spec whose `Source`/`Patch` filenames use macros the filter cannot expand.
Lockless rendering always retains all prepared dist-git files except `.git`,
without file filtering or `spectool` queries; this setting has no effect on it.

## File organization

- **Inline** — put simple, customization-free components directly in a shared config
  file (e.g. `[components.jq]`).
- **Dedicated** — give a component its own `<name>/<name>.comp.toml` once it needs
  overlays, build config, or a local spec. Rule of thumb: anything more than
  `[components.<name>]` earns a dedicated file.
- A parent config picks up dedicated files through an `includes` glob, for example
  `includes = ["**/*.comp.toml"]`.

## Review checklist

Start with `azldev comp list -p <name> -q -O json`, then use
`azldev comp query -p <name> -q -O json` when the review needs parsed spec details.
For a change review, focus on the diff while checking enough surrounding context to
ensure it fits the component and repository conventions.

- **Organization:** The component follows the repository's inline-versus-dedicated-file
  convention; its name matches upstream or sets `spec.upstream-name`; no stale or
  orphaned component files remain.
- **Spec source:** The default upstream source is preferred. Pins explain why they are
  needed, and local specs are used only when overlays cannot express the change.
- **Overlays:** Every overlay explains why it exists. Prefer structured overlay types
  over regex; scope unavoidable `spec-search-replace` expressions by section and, when
  applicable, package, and use TOML literal strings. `spec-search-replace` cannot span
  lines. Remove overlays that upstream has made unnecessary. See the `azldev-overlays` skill.
- **Build config:** Defines and bcond overrides are necessary and correspond to the
  spec. If `build.check.skip = true`, require a specific `build.check.skip_reason` and
  verify that fixing the tests is impractical; skipped `%check` is a last resort.
- **Release mode:** `auto` is the default. Force `autorelease` or `static` only when
  auto-detection is wrong. Use `manual` only for a non-standard release tag, and verify
  the component increments its release itself.
- **Generated state:** The lock matches the final component inputs, and rendered output
  contains the intended changes without unrelated drift.
- **Testing:** Changes that can affect RPM output were built and smoke-tested in a mock
  chroot. Organization, comment, or documentation-only metadata edits do not require a
  rebuild when the resolved component inputs are unchanged.

Report findings by severity: errors for correctness or required-policy violations,
warnings for maintainability risks, and info for optional improvements. Prefer small,
actionable fixes over unrelated cleanup.

## Documenting changes

Add a TOML comment explaining *why* a non-obvious field is set (a version pin, a
workaround), and link the upstream commit or bug when the change is based on one. For
overlays, use the overlay `metadata` table instead (see the `azldev-overlays` skill).

Generated by `azldev docs agent`; do not hand-edit.
