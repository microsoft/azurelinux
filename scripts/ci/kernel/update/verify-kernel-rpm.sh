#!/usr/bin/env bash
set -euo pipefail

expected="$1 $2 $3"
shopt -s globstar nullglob
for package in base/out/rpms/**/*.rpm; do
  metadata="$(rpm -qp --queryformat '%{NAME} %{VERSION} %{ARCH}' -- "$package")"
  if [[ "$metadata" == "$expected" ]]; then
    printf 'Verified RPM: %s\n' "$expected"
    exit 0
  fi
done
printf 'No RPM with the expected name, version and architecture: %s\n' "$expected" >&2
exit 1
