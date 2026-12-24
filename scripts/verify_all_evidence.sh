#!/usr/bin/env bash
# Checks that need neither Tamarin nor the external repositories.
#   1. the self tests of the static tools,
#   2. the digests of SHA256SUMS,
#   3. the list of record directories that are still empty.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=${PYTHON:-python3}

echo "== [1/3] self tests"
$PY tests/test_tools.py | tail -1

echo "== [2/3] digests"
if command -v sha256sum >/dev/null 2>&1; then
  sha256sum --quiet -c SHA256SUMS && echo "all digests match"
else
  shasum -a 256 --quiet -c SHA256SUMS && echo "all digests match"
fi

echo "== [3/3] record directories"
$PY scripts/release_check.py || true
