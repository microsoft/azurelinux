#!/bin/bash
# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.
#
# Vendors gosu's Go dependencies into a `vendor/` directory for azldev to archive.
#
# NOTE: This custom-source generator is invoked by azldev, never during rpmbuild.
# Run it through azldev's custom-source workflow; do not invoke it directly on the host.
# azldev provides the source archive and `/azldev-gen/output`, then packages the generated
# `vendor/` directory as `%{archivename}-vendor.tar.gz`.

set -euo pipefail

readonly PKG_NAME="gosu"
readonly PKG_VERSION="1.20"
readonly SRC_TARBALL_NAME="gosu-${PKG_VERSION}.tar.gz"
readonly SRC_TARBALL_SHA512="67ddb50520165f258ab27bfa1ab17a635f6aece42c68ef031739b0cd67757c1649e4a090a65e6a550befb4e95267f16c5d266aebc4a2b84ab6f58a7916a501fc"
readonly OUT_FOLDER="/azldev-gen/output"

usage() {
    echo "This generator is invoked by azldev's custom-source workflow." >&2
    echo "Do not run ${0##*/} directly on the host." >&2
    echo >&2
    echo "azldev provides ${SRC_TARBALL_NAME} and archives ${OUT_FOLDER}/vendor as" >&2
    echo "${PKG_NAME}-${PKG_VERSION}-vendor.tar.gz." >&2
}

if [ "$#" -gt 0 ]; then
    case "${1}" in
        -h|--help) usage; exit 0 ;;
        *) echo "Error: unexpected argument '${1}'" >&2; usage; exit 1 ;;
    esac
fi

WORKDIR=$(mktemp -d)
cleanup() {
    rm -rf "${WORKDIR}"
}
trap cleanup EXIT

SRC_TARBALL="${PWD}/${SRC_TARBALL_NAME}"
if [ ! -f "${SRC_TARBALL}" ]; then
    echo "Error: source tarball not found: ${SRC_TARBALL}" >&2
    exit 1
fi

ACTUAL_SRC_SHA512="$(sha512sum "${SRC_TARBALL}" | awk '{print $1}')"
if [ "${ACTUAL_SRC_SHA512}" != "${SRC_TARBALL_SHA512}" ]; then
    echo "Error: input tarball SHA512 does not match the hard-coded value." >&2
    echo "  expected: ${SRC_TARBALL_SHA512}" >&2
    echo "  actual:   ${ACTUAL_SRC_SHA512}" >&2
    exit 1
fi

echo "Toolchain:"
echo "  go -> $(go version 2>/dev/null || echo 'NOT FOUND')"

pushd "${WORKDIR}" > /dev/null
tar -xf "${SRC_TARBALL}"
cd "${PKG_NAME}-${PKG_VERSION}"
go mod vendor
mkdir -p "${OUT_FOLDER}"
mv vendor "${OUT_FOLDER}/"
popd > /dev/null
