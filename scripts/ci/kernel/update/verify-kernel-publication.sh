#!/usr/bin/env bash
set -euo pipefail

base="$1"
expected="$2"
transport="$3"

fail() {
  printf 'Refusing kernel draft: %s\n' "$1" >&2
  exit 1
}

[[ "$base" =~ ^[0-9a-f]{40}$ && "$expected" =~ ^[0-9a-f]{40}$ ]] ||
  fail 'missing or malformed baseline or final tree'
shopt -s nullglob
patches=("$transport"/aw-*.patch)
bundles=("$transport"/aw-*.bundle)
(( ${#patches[@]} == 1 && ${#bundles[@]} <= 1 )) ||
  fail 'expected one publication patch and at most one bundle'
patch="${patches[0]}"
[[ -f "$patch" && ! -L "$patch" ]] || fail 'invalid patch artifact'
recorded_base="$(awk '/^\r?$/{exit} /^X-GH-AW-Base-Commit:/{sub(/\r$/, ""); print $2}' "$patch")"
[[ "$recorded_base" == "$base" ]] || fail 'patch baseline differs from the workflow checkout'

mkdir -p base/build/work/scratch
scratch="$(mktemp -d "$PWD/base/build/work/scratch/publication.XXXXXX")"
trap 'git worktree remove --force "$scratch/checkout"; rmdir "$scratch"' EXIT
git -c core.hooksPath=/dev/null worktree add --quiet --detach "$scratch/checkout" "$base"
verify_commit() {
  local commit="$1"
  [[ "$(git -C "$scratch/checkout" rev-list --parents -n1 "$commit")" == "$commit $base" &&
     "$(git -C "$scratch/checkout" rev-parse "$commit^{tree}")" == "$expected" ]] ||
    fail 'publication commit does not reproduce the finalized tree from the workflow baseline'
}

git -C "$scratch/checkout" -c core.hooksPath=/dev/null -c commit.gpgsign=false \
  -c user.name='Azure Linux Automation' -c user.email='41898282+github-actions[bot]@users.noreply.github.com' \
  am --quiet --3way "$patch"
verify_commit "$(git -C "$scratch/checkout" rev-parse HEAD)"

# The publisher prefers the bundle when it is present, so verify it too.
if (( ${#bundles[@]} )); then
  bundle="${bundles[0]}"
  [[ "$bundle" == "${patch%.patch}.bundle" && -f "$bundle" && ! -L "$bundle" ]] ||
    fail 'invalid bundle artifact'
  head="$(git bundle list-heads "$bundle")"
  [[ "$head" =~ ^([0-9a-f]{40})[[:blank:]]refs/heads/[^[:space:]]+$ ]] ||
    fail 'expected a bundle with exactly one branch'
  commit="${BASH_REMATCH[1]}"
  git -C "$scratch/checkout" bundle unbundle "$bundle" >/dev/null
  verify_commit "$commit"
fi
printf 'Verified publication tree: %s\n' "$expected"
