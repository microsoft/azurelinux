#!/bin/bash
# Build node-v24.24.0-stripped.tar.gz the way Fedora's packaging/make-nodejs-tarball.sh does:
# take the official release tarball, verify it and drop the bundled OpenSSL (the spec builds
# with --shared-openssl).
set -euo pipefail

# azldev preserves permission bits when repacking; do not inherit mock's umask.
umask 022

readonly version='24.24.0'
readonly tarball="node-v${version}.tar.gz"

work=$(mktemp -d)
trap 'rm -f -- "$work/$tarball"; rmdir -- "$work"' EXIT

curl --disable --fail --silent --show-error --location \
    "https://nodejs.org/dist/v${version}/${tarball}" \
    --output "$work/$tarball"
# SHA-256 from the release's signed SHASUMS256.txt; SHA-512 of the same file.
printf '%s  %s\n' \
    'df65a3fd8b2fb1a1b17f6d5dcc20c17345f702794784f41f1ca531273c893180' \
    "$work/$tarball" | sha256sum --check
printf '%s  %s\n' \
    '01fe3aa617595a8f97e6e03c114d423d594b24754a4c0a0716095896eb4a5c9b34738ab197b289a9517c0ded09707626b5ccc6d6d9e73e2095b58b3d0eb04360' \
    "$work/$tarball" | sha512sum --check

cd /azldev-gen/output
tar --extract --gzip --file "$work/$tarball" --no-same-permissions --no-same-owner
rm -rf -- "node-v${version}/deps/openssl"

# Clear setgid inherited from the output mount; umask does not mask it.
find . -mindepth 1 -type d -exec chmod 00755 {} +
