#!/usr/bin/env bash
# Re-vendor the OpenShell skills from an upstream tag and reapply local patches.
#
# usage: third_party/openshell/update.sh <openshell-checkout> <tag>
#
# Overwrites the vendored skill directories and LICENSE with the tag's copies,
# stages them, then applies patches/*.patch in order with a three-way merge.
# A conflict stops the script; resolve it, then regenerate the patch (see
# README.md).
set -euo pipefail

[ "$#" -eq 2 ] || { echo "usage: $0 <openshell-checkout> <tag>" >&2; exit 2; }
checkout="$1"
tag="$2"

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo="$(cd "$here/../.." && pwd)"
skills=(debug-inference debug-openshell-cluster generate-sandbox-policy openshell-cli)

scratch="$(mktemp -d)"
trap 'rm -rf "$scratch"' EXIT

git -C "$checkout" archive "$tag" skills LICENSE | tar -x -C "$scratch"

for skill in "${skills[@]}"; do
    [ -f "$scratch/skills/$skill/SKILL.md" ] || {
        echo "$tag has no skills/$skill; reconcile the vendored set by hand" >&2
        exit 1
    }
    rm -rf "${repo:?}/$skill"
    cp -r "$scratch/skills/$skill" "$repo/$skill"
done
cp "$scratch/LICENSE" "$here/LICENSE"

extra="$(comm -13 <(printf '%s\n' "${skills[@]}" | sort) <(find "$scratch/skills" -mindepth 1 -maxdepth 1 -type d -printf '%f\n' | sort))"
[ -z "$extra" ] || echo "note: $tag also ships skills not vendored here: $extra"

# A three-way apply needs the index to match the fresh copies: stage them.
git -C "$repo" add -A -- "${skills[@]}" third_party/openshell/LICENSE

for patch in "$here"/patches/*.patch; do
    [ -e "$patch" ] || continue
    echo "applying $(basename "$patch")"
    git -C "$repo" apply --3way --whitespace=nowarn "$patch"
done

echo "vendored $tag ($(git -C "$checkout" rev-parse "$tag^{commit}")); update README.md's tag and commit"
