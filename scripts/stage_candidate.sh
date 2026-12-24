#!/usr/bin/env bash
# Use only a fresh no-checkout clone. Never push, commit or touch an existing checkout.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 scripts/release_check.py
parent="$(mktemp -d "$HOME/fac-stage-XXXXXXXX")"
candidate="$parent/tamf-tamarin"
echo "New local staging area: $candidate"
git clone --no-checkout https://github.com/mienotakehiko/tamf-tamarin.git "$candidate"
actual="$(git -C "$candidate" rev-parse HEAD)"
if [[ "$actual" != 2f7f3385b1c90392174fef7530f5dd86f24750e0 ]]; then
  echo "Remote revision has changed. Inspect the new commit first." >&2
  exit 1
fi
git -C "$candidate" branch -m fac-a1-review
python3 - "$candidate" <<'PY'
import sys,pathlib,shutil
sys.path.insert(0,'scripts')
from pin_files import files,R
out=pathlib.Path(sys.argv[1])
for p in [*files(),R/'SHA256SUMS']:
    t=out/p.relative_to(R)
    t.parent.mkdir(exist_ok=True,parents=True)
    with t.open('xb') as dst:dst.write(p.read_bytes())
    shutil.copymode(p,t)
PY
cd "$candidate"
git add -A
git diff --cached --stat
python3 scripts/release_check.py
git status --short
