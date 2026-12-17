#!/bin/bash
set -euo pipefail

# azldev preserves permission bits when repacking; do not inherit mock's umask.
umask 022

work=$(mktemp -d)
trap 'rm -f -- "$work/asm.tar.gz"; rmdir -- "$work"' EXIT

curl --disable --fail --silent --show-error --location \
    'https://gitlab.ow2.org/asm/asm/-/archive/ASM_9_11_1/asm-ASM_9_11_1.tar.gz' \
    --output "$work/asm.tar.gz"
printf '%s  %s\n' \
    'c3beec48018735409bff295c177f4debaab972be3a08ef14557c3d2f8da0cfa2c01dc61d8b52d9ad051e9bff59c5bf9348a4e159c2d82dd0dc66ef9498470609' \
    "$work/asm.tar.gz" | sha512sum --check

# The spec uses %autosetup -C, so emit the source tree without a wrapper directory.
cd /azldev-gen/output
tar --extract --gzip --file "$work/asm.tar.gz" --strip-components=1 --no-same-permissions
find . -name '*.jar' -delete
find asm asm-analysis asm-commons -name '*.class' -delete
find gradle -depth -delete

# Clear setgid inherited from the output mount; umask does not mask it.
find . -mindepth 1 -type d -exec chmod 00755 {} +
