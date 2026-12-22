#!/bin/bash
# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

# Quit on failure
set -e

PKG_VERSION=""
SRC_TARBALL=""
OUT_FOLDER="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
VENDOR_VERSION="2"

# parameters:
#
# --srcTarball    : src tarball file
#                   this file contains the 'initial' source code of the component
#                   and should be replaced with the new/modified src code
# --outFolder     : folder where to copy the new tarball(s)
# --pkgVersion    : package version
# --vendorVersion : vendor tarball version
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
        --pkgVersion)
        if [ -n "$2" ] && [ ${2:0:1} != "-" ]; then
            PKG_VERSION=$2
            shift 2
        else
            echo "Error: Argument for $1 is missing" >&2
            exit 1
        fi
        ;;
        --vendorVersion)
        if [[ -n "$2" && ${2:0:1} != "-" ]]; then
            VENDOR_VERSION=$2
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

echo "--srcTarball      -> $SRC_TARBALL"
echo "--outFolder       -> $OUT_FOLDER"
echo "--pkgVersion      -> $PKG_VERSION"
echo "--vendorVersion   -> $VENDOR_VERSION"

if [ -z "$PKG_VERSION" ]; then
    echo "--pkgVersion parameter cannot be empty"
    exit 1
fi

if [[ -n "$SRC_TARBALL" ]]; then
    SRC_TARBALL="$(realpath "$SRC_TARBALL")"
fi
mkdir -p "$OUT_FOLDER"
OUT_FOLDER="$(realpath "$OUT_FOLDER")"

echo "-- create temp folder"
tmpdir=$(mktemp -d)
function cleanup {
    echo "+++ cleanup -> remove $tmpdir"
    rm -rf "$tmpdir"
}
trap cleanup EXIT

pushd "$tmpdir" > /dev/null

PKG_NAME="azure-linux-image-tools"
NAME_VER="$PKG_NAME-$PKG_VERSION"
VENDOR_PKG_NAME="azurelinux-image-tools"
VENDOR_NAME_VER="$VENDOR_PKG_NAME-$PKG_VERSION"
VENDOR_TARBALL="$OUT_FOLDER/$VENDOR_NAME_VER-vendor-v$VENDOR_VERSION.tar.gz"

# If source tarball is provided, use it; otherwise download it
if [ -n "$SRC_TARBALL" ]; then
    echo "Using provided source tarball: $SRC_TARBALL"
    cp "$SRC_TARBALL" .
    SOURCE_FILE=$(basename "$SRC_TARBALL")
else
    echo "Downloading source tarball..."
    SOURCE_FILE="$NAME_VER.tar.gz"
    wget https://github.com/microsoft/azure-linux-image-tools/archive/refs/tags/v$PKG_VERSION.tar.gz -O "$SOURCE_FILE"
fi

echo "Unpacking source tarball..."
tar -xf "$SOURCE_FILE"
cd "$NAME_VER"

echo "Generate vendored modules tarball"
go get go.opentelemetry.io/otel@v1.47.0
go get go.opentelemetry.io/otel/sdk@v1.47.0
go get go.opentelemetry.io/otel/sdk/log@v1.47.0
go get golang.org/x/net@v0.65.0
go get golang.org/x/text@v0.45.0
go mod tidy
go mod vendor

echo "Tar vendored modules"
tar  --sort=name \
     --mtime="2025-07-18 00:00Z" \
     --owner=0 --group=0 --numeric-owner \
     --pax-option=exthdr.name=%d/PaxHeaders/%f,delete=atime,delete=ctime \
     -czf "$VENDOR_TARBALL" vendor

popd > /dev/null
echo "$VENDOR_PKG_NAME vendored modules are available at $VENDOR_TARBALL"
echo "SHA256: $(sha256sum "$VENDOR_TARBALL")"
