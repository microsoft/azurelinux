#!/bin/bash
# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

# Quit on failure
set -eo pipefail

PKG_VERSION=""
VENDOR_VERSION=""
SRC_TARBALL=""
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
OUT_FOLDER="$SCRIPT_DIR"

# parameters:
#
# --srcTarball  : src tarball file
#                 this file contains the 'initial' source code of the component
#                 and should be replaced with the new/modified src code
# --outFolder   : folder where to copy the new tarball(s)
# --pkgVersion  : package version
# --vendorVersion : vendor archive version (for example, 1 for vendor-v1)
#
PARAMS=""
while (( "$#" )); do
    case "$1" in
        --srcTarball)
        if [ -n "$2" ] && [ ${2:0:1} != "-" ]; then
            SRC_TARBALL=$2
            shift 2
        else
            echo "Error: Argument for $1 is missing" >&2
            exit 1
        fi
        ;;
        --outFolder)
        if [ -n "$2" ] && [ ${2:0:1} != "-" ]; then
            OUT_FOLDER=$2
            shift 2
        else
            echo "Error: Argument for $1 is missing" >&2
            exit 1
        fi
        ;;
        --vendorVersion)
        if [ -n "$2" ] && [ ${2:0:1} != "-" ]; then
            VENDOR_VERSION=$2
            shift 2
        else
            echo "Error: Argument for $1 is missing" >&2
            exit 1
        fi
        ;;
        --pkgVersion)
        if [ -n "$2" ] && [ ${2:0:1} != "-" ]; then
            PKG_VERSION=$2
            shift 2
        else
            echo "Error: Argument for $1 is missing" >&2
            exit 1
        fi
        ;;
        -*|--*=) # unsupported flags
        echo "Error: Unsupported flag $1" >&2
        exit 1
        ;;
        *) # preserve positional arguments
        PARAMS="$PARAMS $1"
        shift
        ;;
  esac
done

echo "--srcTarball   -> $SRC_TARBALL"
echo "--outFolder    -> $OUT_FOLDER"
echo "--pkgVersion   -> $PKG_VERSION"
echo "--vendorVersion -> $VENDOR_VERSION"

if [ -z "$PKG_VERSION" ]; then
    echo "--pkgVersion parameter cannot be empty"
    exit 1
fi

if [[ ! "$VENDOR_VERSION" =~ ^[0-9]+$ ]]; then
    echo "--vendorVersion parameter must be a non-empty numeric version" >&2
    exit 1
fi

if [ ! -f "$SRC_TARBALL" ]; then
    echo "--srcTarball file '$SRC_TARBALL' does not exist" >&2
    exit 1
fi

SRC_TARBALL=$(realpath "$SRC_TARBALL")
mkdir -p "$OUT_FOLDER"
OUT_FOLDER=$(realpath "$OUT_FOLDER")

echo "-- create temp folder"
tmpdir=$(mktemp -d)
function cleanup {
    echo "+++ cleanup -> remove $tmpdir"
    rm -rf $tmpdir
}
trap cleanup EXIT

pushd $tmpdir > /dev/null

NAME_VER="moby-$PKG_VERSION"
VENDOR_TARBALL="$OUT_FOLDER/moby-engine-$PKG_VERSION-vendor-v${VENDOR_VERSION}.tar.gz"

echo "Unpacking source tarball..."
tar -xf $SRC_TARBALL

cd "$NAME_VER"
# CVE-2026-128086.patch updates vendor.mod/vendor.sum to the fixed module versions.
# otelgrpc-stats-handler.patch drops the go-grpc-middleware imports that are no
# longer resolvable with the updated otelgrpc module.
for patch in CVE-2026-128086.patch otelgrpc-stats-handler.patch; do
    echo "Applying $patch"
    patch -p1 --fuzz=0 --no-backup-if-mismatch -s < "$SCRIPT_DIR/$patch"
done

echo "Get vendored modules"
./hack/with-go-mod.sh go mod vendor -modfile=vendor.mod

# Match upstream moby, whose .gitignore keeps these files out of vendor/.
find vendor \( -name .editorconfig -o -name .envrc \) -delete

echo "Tar vendored modules"
tar  --sort=name \
     --mtime="2021-04-26 00:00Z" \
     --owner=0 --group=0 --numeric-owner \
     --pax-option=exthdr.name=%d/PaxHeaders/%f,delete=atime,delete=ctime \
     -cf - vendor | gzip -9n > "$VENDOR_TARBALL"

popd > /dev/null
echo "moby-engine vendored modules are available at $VENDOR_TARBALL"
