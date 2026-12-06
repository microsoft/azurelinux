# libnbd 1.20.3 upgrade

Baseline: 1.18.3-3.azl3, checkout `3786d2425`.
Official source:
<https://libguestfs.org/download/libnbd/1.20-stable/libnbd-1.20.3.tar.gz>.
SHA-256: `1b1d3ee680c496d7ce79875a2b136b8c2dcc62bc5dada3ee61cb4729d2879c77`.
Exact baseline and target archives were compared.

Hypothesis: the exact source and matching Fedora history permit a minimal
version/source update while preserving Azure Linux bindings, tools and tests.

| Area | Target-source and packaging evidence | Action |
| --- | --- | --- |
| Version/source | Official 1.20-stable release | Set 1.20.3-1; update signatures and component registration |
| Features/options | Existing flags remain supported by target configure; ublk defaults to optional detection | Preserve Python, OCaml, FUSE, TLS and bash completions; keep Go/Rust/static disabled; explicitly disable Azure Linux's unsupported ublk |
| Build dependencies | `configure.ac` requires GnuTLS >= 3.5.18 | Encode the minimum to preserve TLS; otherwise retain dependencies |
| Runtime/package contract | Same tools, ABI soname and bindings | Keep packages, requirements and scriptlet policy |
| Installed files | New release notes fit existing glob; Rust man page is conditional on disabled Rust bindings | Preserve file lists; verify actual RPM output |
| Tests | Existing `%check` runs recursive make check with FUSE/IPv6/old structured-read exclusions | Preserve exclusions and request tests in focused build |
| Patch | CVE-2024-7383 behavior is upstream | Remove obsolete aggregate patch |

## References and patch proof

Read `docs/libnbd-release-notes-1.20.pod` in the exact target. Reviewed official
Fedora dist-git <https://src.fedoraproject.org/rpms/libnbd.git>, including the
1.18/1.19 transition and Fedora 40 stable bumps through exact 1.20.3:
`26205aa` (1.20.0), `5aa2053` (1.20.1), `945d069` (1.20.2 TLS fixes),
and `e4f8396` (1.20.3). Fedora's 1.20.3 source SHA-512 agrees with the archive.

The removed CVE-2024-7383 aggregate contains upstream commits
`5ff09cdbbd19226dd2d5015d76134f88dee9321e`,
`87ef41b69929d5d293390ec36b1c10aba2c9a57a`, and
`6ed47a27d14f6f11946bb096d94e5bf21d97083d`.
Target `configure.ac` has the GnuTLS minimum and no optional
`gnutls_session_set_verify_cert` probe. Target `lib/crypto.c` calls
`gnutls_session_set_verify_cert(session, h->hostname, 0)` whenever
`h->tls_verify_peer`, after both custom and system-CA paths, including a NULL
hostname for Unix sockets. Thus all security behavior is preserved.
Reverse application of the aggregate is not an exact proof because later
upstream changes restored conditional `gnutls/socket.h` inclusion for
GnuTLS 3.7.9/Windows compatibility; source inspection establishes supersession.

Rejected Fedora-only changes: architecture/ELN macros, unconditional autoreconf,
signature-keyring policy, bash-completion macro renaming and test dependency
expansion. The official archive ships generated configure files, and no
remaining patch modifies them. Azure Linux package boundaries remain unchanged.

## Validation

PASS: JSON, source SHA-256, independent Fedora SHA-512, x86_64/aarch64 SPEC
parsing and normalized package/runtime-contract comparison. No patches remain;
the real SRPM prep succeeded against the exact release archive.

The focused x86_64 LKG build and existing `%check` succeeded:
142 tests total, 63 passed, 79 skipped, zero failures/errors.
Existing FUSE/IPv6/structured-read exclusions remain, and upstream prerequisite
checks skip tests needing unavailable optional tools such as nbdkit. No test
was newly disabled for this upgrade.

Commands from `toolkit/`, reusing the successfully prepared downloaded toolchain:

```sh
sudo -A make clean-input-srpms DAILY_BUILD_ID=lkg REBUILD_TOOLS=y
sudo -A make build-packages DAILY_BUILD_ID=lkg REBUILD_TOOLS=y \
  SRPM_PACK_LIST=libnbd PACKAGE_REBUILD_LIST=libnbd \
  RUN_CHECK=y SRPM_FILE_SIGNATURE_HANDLING=enforce
```

Resolved LKG: `3-0-20261202`, manifest commit
`54534305b8b59e03ddd6ad1396bf213a24a295d1`.
Configure confirmed TLS, FUSE, OCaml 5.1.1 and Python 3.12 enabled; ublk disabled.
Produced seven payload packages plus debuginfo under `out/RPMS/{x86_64,noarch}/`
and `out/SRPMS/libnbd-1.20.3-1.azl3.src.rpm`. Metadata and payload audit confirmed
expected versions, nonempty packages, correct root ownership, no duplicate
non-directory owners, and no ublk payload. Existing soname compatibility is
preserved.

Logs: `build/logs/libnbd-upgrade-1.20.3/` and
`build/logs/pkggen/rpmbuilding/libnbd-1.20.3-1.azl3.src.rpm{,.test}.log`.
Source hashing was enforced using the local ignored archive; no Microsoft
source-store upload or clean source-store availability validation was performed.
`git diff --check` passed. The existing SPEC linter remains unavailable because
its `pyrpm` prerequisite is missing.

The optional missing-libev warning follows unchanged baseline configure logic;
that library is not a baseline BuildRequires. Libtool relinking/install notices
and temporary-hostname warnings are nonfatal build-environment diagnostics.
No other package upgrade/build/test ran concurrently.
