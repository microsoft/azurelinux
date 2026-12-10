#!/bin/bash
# Build firefox-langpacks-161.0.1-20261207.tar.xz the way Fedora's moz-grab-langpacks does:
# every linux-x86_64 langpack xpi of the release except en-US, in a firefox-langpacks/ directory.
# Each xpi is checked against the release SHA512SUMS, whose own hash is pinned below
# (the file was verified against SHA512SUMS.asc with the Mozilla release signing key).
set -euo pipefail

# azldev preserves permission bits when repacking; do not inherit mock's umask.
umask 022

version=161.0.1
base="https://archive.mozilla.org/pub/firefox/releases/${version}"
sums_sha512=b50abfa4c190b7303e1d01015760711cea6aa984830bd6a662554d1ebee9b053c925e2bc8d3010fc45478e470e29d25e43b5fb6051f827a2814cbe0b80505169

work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT

fetch() {
    curl --disable --fail --silent --show-error --location --retry 3 "$1" --output "$2"
}

fetch "${base}/SHA512SUMS" "$work/SHA512SUMS"
printf '%s  %s\n' "$sums_sha512" "$work/SHA512SUMS" | sha512sum --check --quiet

out=/azldev-gen/output/firefox-langpacks
mkdir -p "$out"
grep -E '^[0-9a-f]{128}  linux-x86_64/xpi/[A-Za-z0-9-]+\.xpi$' "$work/SHA512SUMS" \
    | grep -v ' linux-x86_64/xpi/en-US\.xpi$' > "$work/xpis"
[ -s "$work/xpis" ]

while read -r hash path; do
    xpi=${path##*/}
    fetch "${base}/${path}" "$out/$xpi"
    printf '%s  %s\n' "$hash" "$out/$xpi" | sha512sum --check --quiet
done < "$work/xpis"

{
    printf 'Generated from %s/linux-x86_64/xpi/ (en-US excluded, as moz-grab-langpacks does)\n\n' "$base"
    for f in $(cd "$out" && ls -1 *.xpi | LC_ALL=C sort); do
        printf '%s ACCEPTED\n' "$f"
    done
} > "$out/README"

chmod 0644 "$out"/*
# Clear setgid inherited from the output mount; umask does not mask it.
find /azldev-gen/output -mindepth 1 -type d -exec chmod 00755 {} +
