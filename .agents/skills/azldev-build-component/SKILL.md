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

For components with TMT tests, `azldev component test <name> --image-path <qcow2>
--rpm <candidate.rpm> --plan /plans/smoke -O json` retains
logs and available native JUnit reports. JSON rows give the test, TMT exit code,
artifact directory, and relative JUnit paths. Keep the command's nonzero exit
status; early failures may have logs but no JUnit. `--work-dir` is host-only; when
omitted, retained artifacts use `<project-work-dir>/tmt`, falling back to the
current directory if the project has no work directory. Artifacts persist until
removed.
Virtual and connect runs use automatic short, private `/var/tmp/azldev-tmt-*`
host scratch roots, then always copy native artifacts back on success or failure.
`--keep-run-dir` preserves only that host scratch for debugging; it does not
replace the retained copy or affect local provisioning.
Virtual tests preserve a plan's non-root SSH user, defaulting to `azureuser` when
the plan omits it or selects root. Override with `--user <non-root-user>`; the
account needs passwordless sudo after provisioning. Cloud-init can create it.
Do not enable root SSH.
For an existing disposable SSH guest, use `--provision connect --guest <host>
--port 22 --user <user> --key <private-key>` instead of `--image-path`.
Guest, user, and key are required; port defaults to 22. Relative key paths use
the project directory. Use a non-root user with passwordless sudo; tests modify
the guest. `--rpm` is optional only for connect. The plan's preparation and
the same JSON/JUnit reporting still run. Caller `TMT_PLUGINS` and `TMT_SSH_*`
settings are inherited; enforce verified host keys with
`TMT_SSH_STRICT_HOST_KEY_CHECKING=yes` and
`TMT_SSH_USER_KNOWN_HOSTS_FILE=/absolute/path/to/known_hosts`.
For a rendered component fmf tree, pass
`--source-dir specs/a/azurelinux-repos` (for the Azure Linux 4.0
`azurelinux-repos` example). For Fedora dist-git, first run
`azldev comp prepare-sources -p which -o DIR`, then test `which` with
`--source-dir DIR`.
`--source-dir` bypasses only azldev's catalog clone; a plan's own `discover`
URLs still apply.
Do not use
`--provision local` on a development host: it installs packages and executes
tests on that machine; use a disposable Azure Linux 4 test container instead.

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
