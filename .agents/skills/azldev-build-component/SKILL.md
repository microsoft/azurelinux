---
name: azldev-build-component
description: "Read this before building a component or diagnosing a build failure; do not guess build flags or the inner loop. Explains how to build, iterate on, and debug an azldev component, covering comp build flags (local-repo, preserve-buildenv), the render/build/test inner loop, diff-sources, and disabling a failing %check via check.skip. Triggers include build component, build failed, build error, inner loop, preserve buildenv, local repo, disable check."
---

# Build and debug a component

**Never install built RPMs on your host** — they target the distro, not your dev
machine. Test them in a chroot with the `azldev-mock` skill. Building and testing are separate
steps: `azldev comp build` produces RPMs; it does not test them.

## Build

```sh
azldev comp build -p <name>                                     # one component
azldev comp build -p <a> -p <b> --local-repo-with-publish <dir> # chain deps via a local repo
azldev comp build -p <name> --local-repo <dir>                  # rebuild against a populated repo
```

Build foundational packages before their dependents. RPMs land in the project's
configured output directory (`out` by default). `-q` quiets output but hides build
progress — use it only for inner-loop builds you expect to succeed.

Use the global `--unique-mockroot` flag to isolate mock roots from other azldev
operations. Extensions contain abbreviated action/component labels and a random
suffix, use at most 24 characters total (up to 12 for the component label), and
remain stable through each root's cleanup.
azldev also passes `--disable-plugin yum_cache` for unique-root commands.
To inspect a preserved unique root, use
`mock -r <mock-config> --uniqueext <extension> --shell` with the extension from
the verbose command log; a new azldev shell invocation creates a different root.

## The inner loop

For lockless components, build uses committed rendered dist-git history extracted
with git-filter-repo; render and commit first. It fetches configured sources through
the source manager (including download/custom origins), then remaining lookaside payloads, and
builds the SRPM with Mock's rpmautospec plugin (Mock 5.3+), then builds binary RPMs.
Build macros are inline `%define` entries in the committed spec, not passed again
as Mock command-line overrides. Lockless rendering adds no macros file, load
directive, or `Source9999` entry. Locked components retain their macros file.
Render and commit macro changes before building.
Uncommitted rendered edits are ignored. `--without-git` and `--rpmdev-bumpspec`
are rejected for lockless builds; `--no-check` is forwarded normally.
Lockless `comp prepare-sources` writes directly to `--output-dir` and downloads/generates
sources before inline macro setup, then applies archive overlays before spec and
loose-file overlays. History comes from `project.rendered-specs-dir`, not
`--output-dir`; no synthetic history is generated. `--without-git` removes `.git`
after successful preparation, preserving it on failure.
It supports `--skip-overlays`, `--skip-sources`, and `--allow-no-hashes`.
Nonempty output requires `--force`; failures can leave partial output. Use `comp dist-git-repo`
for committed history extraction.
Locked builds retain their existing source preparation and flag behavior.

investigate → modify → render → build → test → inspect

| Step | Command |
| --- | --- |
| Investigate | read the rendered spec under `specs/`, or `azldev comp diff-sources -p <name>` |
| Modify | edit the component's `.comp.toml` (see the `azldev-overlays` and `azldev-comp-toml` skills) |
| Verify | `azldev comp render -p <name>` (fast — skips source tarballs) |
| Build | `azldev comp build -p <name>` |
| Test | `azldev adv mock shell --add-package <rpm>` (see the `azldev-mock` skill) |
| Inspect | `azldev comp build -p <name> --preserve-buildenv always`, then a mock shell |

Prefer `comp render` for quick overlay verification; use `comp diff-sources` to see the
exact overlay effect (it fetches sources once, applies overlays to a copy, and diffs the
two trees). Builds can be slow — set generous timeouts.

For lockless components, `comp render` uses uncommitted inputs as-is and never
commits; the render baseline and the history used by builds come from committed
files only, so commit rendered output before building. See the `azldev-refresh-upstream-commit` skill.

For locked components, finalize with `azldev comp update -p <name>` before opening a PR (see the
`azldev-update-component` skill).

## Debugging build failures

1. **Render error mentioning a non-standard `Release` tag** — a release-calculation
   issue; see the `azldev-comp-toml` skill.
2. **Preview error mentioning `rpmdev-bumpspec`, `rpmdev-packager`, `rpm`, `rpmspec`,
   `python3`, or the Python RPM module** — this applies only when you explicitly use
   the temporary `--rpmdev-bumpspec` preview. Provision the named prerequisite for
   that opt-in path. Without the flag, azldev keeps the legacy static Release calculation.
3. **Overlay did not apply as expected** — `azldev comp diff-sources -p <name>` shows
   what the overlays actually change.
4. **Inspect the build environment** — `azldev comp build -p <name> --preserve-buildenv
   on-failure` (values `on-failure`, `always`, `never`), then enter a mock shell.
5. **Failing `%check`** — fix the tests first (root cause, upstream patches, targeted
   fixes). Only as a last resort, disable with `build.check.skip = true` and a required
   `build.check.skip_reason` explaining what fails, why it cannot be fixed, and whether it
   is temporary. A transient `--no-check` build flag exists for one-off local builds.

Per-component build tweaks (`build.defines`, `build.without`) live in the `.comp.toml` —
see the `azldev-comp-toml` skill.

Generated by `azldev docs agent`; do not hand-edit.
