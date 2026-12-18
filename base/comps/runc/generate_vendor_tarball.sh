#!/bin/bash
# Builds the runc vendor archive (Source1) for azldev's custom-source workflow.
#
# Fedora creates %{archivename}-vendor.tar.bz2 with go-vendor-tools
# (go_vendor_archive create). runc commits its vendor/ tree, so that archive
# holds exactly the tag's vendor/, go.mod and go.sum; this was checked against
# Fedora's runc-1.5.3-vendor.tar.bz2. This script copies the same files out of
# the upstream tag archive, so no module downloads are involved.
#
# azldev stages runc-1.5.4.tar.gz next to this script, runs it in a mock
# chroot and archives /azldev-gen/output as runc-1.5.4-vendor.tar.gz.
# Do not run it on the host.
#
# Bumping runc: update PKG_VERSION and SRC_TARBALL_SHA512, then the
# filenames and hashes in runc.comp.toml.

set -euo pipefail
umask 022

readonly PKG_NAME="runc"
readonly PKG_VERSION="1.5.4"
readonly SRC_TARBALL_NAME="${PKG_NAME}-${PKG_VERSION}.tar.gz"
readonly SRC_TARBALL_SHA512="9799ec33e892b6647b2dba0343279cff18fbd385d7371d906fee00193faa2fa891a6242a2b20749a58acf60ae7ed0d174e18c22143e698be3be9fa22f424b040"
readonly OUT_FOLDER="/azldev-gen/output"

SRC_TARBALL="${PWD}/${SRC_TARBALL_NAME}"
if [ ! -f "${SRC_TARBALL}" ]; then
    echo "Error: ${SRC_TARBALL_NAME} not found in ${PWD}" >&2
    exit 1
fi

# Not a security check: it stops us from vendoring the wrong input by accident.
ACTUAL_SRC_SHA512="$(sha512sum "${SRC_TARBALL}" | awk '{print $1}')"
if [ "${ACTUAL_SRC_SHA512}" != "${SRC_TARBALL_SHA512}" ]; then
    echo "Error: ${SRC_TARBALL_NAME} SHA512 mismatch" >&2
    echo "  expected: ${SRC_TARBALL_SHA512}" >&2
    echo "  actual:   ${ACTUAL_SRC_SHA512}" >&2
    exit 1
fi

WORKDIR="${PWD}/unpacked"
rm -rf "${WORKDIR}"
mkdir -p "${WORKDIR}"
trap 'rm -rf "${WORKDIR}"' EXIT

tar -xzf "${SRC_TARBALL}" -C "${WORKDIR}" --no-same-owner --no-same-permissions
SRC_DIR="${WORKDIR}/${PKG_NAME}-${PKG_VERSION}"

mkdir -p "${OUT_FOLDER}"
cp -a "${SRC_DIR}/vendor" "${SRC_DIR}/go.mod" "${SRC_DIR}/go.sum" "${OUT_FOLDER}/"
find "${OUT_FOLDER}" -type d -exec chmod 0755 {} +
find "${OUT_FOLDER}" -type f -exec chmod 0644 {} +

echo "Vendor files are in ${OUT_FOLDER}: $(find "${OUT_FOLDER}" -type f | wc -l) files."
