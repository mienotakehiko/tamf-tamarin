#!/usr/bin/env bash
# Fetch the three public repositories at the commits of external/frozen-commits.txt.
# The script only clones and checks out. It builds and runs nothing.
set -euo pipefail
cd "$(dirname "$0")/.."

fetch() {
  local name="$1" url="$2" commit="$3"
  echo "== ${name} at ${commit}"
  if [[ ! -d "external/${name}/.git" ]]; then
    git clone --quiet --no-checkout --filter=blob:none "${url}" "external/${name}"
  fi
  git -C "external/${name}" fetch --quiet origin "${commit}" 2>/dev/null \
    || git -C "external/${name}" fetch --quiet --tags origin
  git -C "external/${name}" checkout --quiet "${commit}"
  local head
  head="$(git -C "external/${name}" rev-parse HEAD)"
  [[ "${head}" == "${commit}" ]] || { echo "commit mismatch for ${name}: ${head}" >&2; exit 1; }
}

grep -v '^#' external/frozen-commits.txt | while read -r name url commit _path; do
  [[ -n "${name}" ]] && fetch "${name}" "${url}" "${commit}"
done
echo "All three repositories are at their pinned commits."
