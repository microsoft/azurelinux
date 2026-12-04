# nbdkit 1.38.5 upgrade

Baseline: 1.35.3-8.azl3, checkout `defe0ec50`.
Official release archive:
<https://libguestfs.org/download/nbdkit/1.38-stable/nbdkit-1.38.5.tar.gz>.
SHA-256: `ccadeab158f155b1f167319e61c6d7dd3ffaef14b48b5046e86b8228188e0abe`.
Compared exact baseline and target archives and read target release notes for
1.36 and 1.38.

Hypothesis: source and matching distro history identify the minimum update
while preserving Azure Linux's existing plugin/filter and package policy.

| Area | Target-source and packaging-history evidence | Azure Linux action |
| --- | --- | --- |
| Version/source | Official 1.38-stable release | Set 1.38.5-1, use HTTPS and update source/component metadata |
| Existing configure flags | All remain supported, including linuxdisk (its configure block moved, not removed) | Preserve feature switches and architecture policy |
| New optional features | zlib-ng autodetection; GCS script and qcow2dec/readonly filters build without individual switches | Disable zlib-ng; remove new unselected payloads using existing cleanup policy, preserving installed features/dependencies |
| Build dependencies | Explicit bash-completion configure request now fails without pkgconfig metadata | Add bash-completion-devel |
| Prep | Retained security patches modify tests/Makefile.am | Set existing autotools macro to 1, enabling autoreconf and its existing conditional dependencies |
| Runtime/packages | Existing server/metapackage, plugin/filter package set remains applicable | Preserve package boundaries, Provides, Requires, Obsoletes, licenses and scriptlets |
| File lists | Shell examples moved to plugins/sh/examples; new release notes fit existing glob | Update the shell example documentation glob and verify all built payloads |
| Tests | Upstream fixes OCaml 5 runtime handling and file-plugin double-free | Restore those five tests; retain environment/TLS/captive exclusions |

## Fedora interval and rejected changes

Reviewed official Fedora dist-git
<https://src.fedoraproject.org/rpms/nbdkit.git> from `fd4ae28` (1.35.3),
through 1.36/1.37 and `a673158` (1.38.0), then Fedora 40 stable bumps
`63f662a`, `6da8d05`, `e4f4e86`, `f1a3fca` and `0af8554` (1.38.5).
The exact target archive agrees with Fedora's source SHA-512.

Retained Azure Linux policy rather than importing Fedora's new GCS package,
qcow2dec/readonly payload additions, zlib-ng dependency, MinGW outputs, SELinux
policy subpackage, RPM dependency generator, architecture macros, signature
keyring or unrelated distribution changes. New GCS storage support would require
an additional Python cloud dependency; new filters are not silently enabled.
Native out-of-tree building is unnecessary without Fedora's Windows builds.

## Patches and obsolete workarounds

Both security fixes remain required, in SPEC order:

| Patch | Evidence |
| --- | --- |
| CVE-2025-47711 | Target still has `pos > offset + count`; retain the upstream `>=` boundary fix and complete the backport with its missing upstream test and both Makefile.am registrations |
| CVE-2025-47712 | Target still rounds 32-bit count before widening; retain the uint64_t widening and complete blocksize overflow regression test |

Neither 2025 fix exists in this September 2024 target release. No patch was
deleted or weakened. Enabling autoreconf makes the patched test list effective.
The first check attempt exposed an incomplete existing CVE-2025-47711 backport:
its test-list edit referenced an absent `tests/test-eval-extents.sh`.
Restored that exact test from upstream commit
`c3c1950867ea8d9c2108ff066ed9e78dde3cfc3f`, and registered it for execution and
distribution with unambiguous target context. The security code change is
unchanged. CVE-2025-47712 remains unchanged.

Target `plugins/ocaml/plugin.c` registers OCaml 5 worker threads and releases/
acquires the runtime around callbacks; configure links threads.cmxa for OCaml 5.
Target `plugins/file/file.c` removes the premature `free(h)` on open failure;
1.36 release notes explicitly identify the double-free fix. Consequently remove
the three OCaml exclusions (including XFAIL) and two file-directory exclusions
introduced for 1.35.3. Upstream notes warn that OCaml zero-copy API changes require
recompiling/adapting external OCaml plugins; existing packages are retained.

## Validation

PASS: JSON, source SHA-256, independent Fedora SHA-512, x86_64/aarch64 parsing,
and optional-feature parsing with OCaml/libguestfs and all existing bconds
enabled. Normalized package/runtime contracts remain unchanged.
The complete final patch sequence passed with `--fuzz=0`, matching RPM's strict
prep semantics. The restored eval regression test is byte-identical to upstream.

The first build reached RPM file processing and identified the moved shell
example documentation path. Updated `%doc` to `plugins/sh/examples/*.sh`,
matching exact target contents and Fedora's target spec. Compilation and install
had otherwise succeeded. Subsequent prep attempts rejected the manually
refreshed test-list context; corrected it and verified zero-fuzz application
before the final successful build. Failed-attempt logs are retained separately.

The final focused x86_64 LKG build and `%check` succeeded: 357 tests total,
310 passed, 47 skipped, zero failures/errors/expected failures. Both
`test-eval-extents.sh` and `test-blocksize-extents-overflow.sh` passed, as did
all five restored OCaml/file tests. Existing environment/TLS/captive exclusions
and upstream optional-prerequisite skips remain; no new tests were disabled.

Commands from `toolkit/`, using the previously prepared downloaded toolchain:

```sh
sudo -A make clean-input-srpms DAILY_BUILD_ID=lkg REBUILD_TOOLS=y
sudo -A make build-packages DAILY_BUILD_ID=lkg REBUILD_TOOLS=y \
  SRPM_PACK_LIST=nbdkit PACKAGE_REBUILD_LIST=nbdkit TEST_RERUN_LIST=nbdkit \
  RUN_CHECK=y SRPM_FILE_SIGNATURE_HANDLING=enforce
```

Resolved LKG: `3-0-20261202`, manifest commit
`54534305b8b59e03ddd6ad1396bf213a24a295d1`.
Build dependencies included the newly built libnbd 1.20.3 and libvirt 11.10.0.
Produced 27 existing payload/metapackages plus debuginfo under
`out/RPMS/{x86_64,noarch}/` and
`out/SRPMS/nbdkit-1.38.5-1.azl3.src.rpm`.
All metadata report the expected version/source. Payload audit confirmed correct
root ownership, no duplicate non-directory owners, meaningful contents except
the intentional base metapackage, resolvable same-build package requirements,
and absence of newly excluded components. Shell examples are packaged from
their new directory. No unexpected installed files remain.

Logs: `build/logs/nbdkit-upgrade-1.38.5/` and
`build/logs/pkggen/rpmbuilding/nbdkit-1.38.5-1.azl3.src.rpm{,.test}.log`.
Source hashing was enforced using the local ignored archive; no Microsoft
source-store upload or clean source-store availability validation was performed.
Nonpatch whitespace checks passed; the refreshed patch was checked allowing
unified-diff context prefixes. The existing SPEC linter remains unavailable
because its `pyrpm` prerequisite is missing.

Libtool installation notices, disabled ccache and temporary-hostname diagnostics
are build-environment warnings, not disabled features. No other package
upgrade/build/test ran concurrently. Pre-existing LKG manifest changes and the
top-level libvirt upgrade record remain excluded from this package commit.
