#!/usr/bin/env bash
# Write SHA256SUMS for every tracked file of this repository except SHA256SUMS itself.
set -euo pipefail
cd "$(dirname "$0")/.."
HASH=sha256sum; command -v sha256sum >/dev/null 2>&1 || HASH="shasum -a 256"
find . -type f \
     -not -path './.git/*' -not -path './external/*/*' -not -path '*/__pycache__/*' \
     -not -name 'SHA256SUMS' -not -name '.gitkeep' \
  | sed 's|^\./||' | LC_ALL=C sort | xargs $HASH > SHA256SUMS
echo "wrote SHA256SUMS ($(wc -l < SHA256SUMS) entries)"
