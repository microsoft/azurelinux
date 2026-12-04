#!/usr/bin/env bash
set -euo pipefail

if (( $# != 2 )) || [[ ! "$1" =~ ^[[:alnum:]_][[:alnum:]_.+-]*$ || -z "$2" ]]; then
  echo "Usage: $0 <component-name> <azurelinux-checkout>" >&2
  exit 2
fi

checkout="$2"
if [[ ! -f "$checkout/azldev.toml" ]]; then
  printf 'No azldev.toml in checkout: %s\n' "$checkout" >&2
  exit 2
fi

exec azldev -C "$checkout" comp build -p "$1"
