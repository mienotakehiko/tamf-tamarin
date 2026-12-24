#!/usr/bin/env bash
# Run within a fresh candidate. Only "run" launches proof jobs.
set -euo pipefail
cd "$(dirname "$0")/.."
export LC_ALL=C.UTF-8
unset M4PATH GHCRTS
W="$PWD/work/a2-pilot"
P="$W/plan"
F="$W/a2-first"
if [ "$#" != 1 ]; then echo 'Usage: bash next23/pilot.sh prepare|check|run|pack' >&2; exit 2; fi
fail() { printf 'STOP %s\n' "$*" >&2; exit 1; }
environment() {
    if [ -z "${TAM:-}" ]; then
        TAM="$HOME/.local/bin/tamarin-prover-1.12.0"
        if [ ! -x "$TAM" ]; then TAM="$(command -v tamarin-prover || true)"; fi
    fi
    [ -n "$TAM" ] && [ -x "$TAM" ] || fail 'Set TAM to the absolute path of Tamarin Prover 1.12.0.'
    command -v maude >/dev/null || fail 'maude executable missing from PATH'
    [ -x /usr/bin/time ] || fail 'Install GNU time'
    python3 -B - "$TAM" <<'PY'
from pathlib import Path
import sys
sys.path.insert(0,str(Path("next23").resolve()))
from a23 import host
try:
    h=host(sys.argv[1])
    for k in ("tamarin","maude","time"):
        print(k,h[k].splitlines()[0])
except Exception as exc:
    sys.exit("STOP "+str(exc))
PY
    free -h
    df -h "$HOME"
}
valid_plan() {
    cmp next23/targets.tsv "$P/plan.tsv"
    python3 -B next23/a23.py run --plan "$P" --group A2 --pair core --count 4 --seconds 600 --dry-run
}
case "$1" in
prepare)
    python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3,10) else "Python 3.10+ required")'
    [ ! -e "$W" ] || fail 'Existing work/a2-pilot retained. Use check or pack, or start in a fresh candidate.'
    python3 -B scripts/release_check.py
    bash scripts/reproduce_static.sh
    sha256sum --quiet -c SHA256SUMS
    if [ ! -e work/variants ]; then python3 -B scripts/materialize_variants.py; fi
    python3 -B next14/B4/compare_audits.py --variants work/variants --preflight
    python3 -B next23/test_a23.py
    mkdir "$W"
    python3 -B next23/a23.py prepare --variants work/variants --out "$P"
    valid_plan
    echo 'PREPARED (no proof jobs started)'
    ;;
check)
    valid_plan
    environment
    echo 'VERSIONS OK. Check available memory and disk before run.'
    ;;
run)
    [ ! -e "$F" ] || fail 'Existing a2-first preserved. Review or pack the existing results.'
    python3 -B scripts/release_check.py
    valid_plan
    environment
    python3 -B next23/a23.py run --plan "$P" --group A2 --pair core --count 4 --seconds 600 --tamarin "$TAM" --out "$F" --execute
    cat "$F/summary.tsv"
    echo 'Read review and outcome columns before proceeding. Use pack to export the two summaries.'
    ;;
pack)
    cmp next23/targets.tsv "$P/plan.tsv"
    [ -s "$F/summary.tsv" ] || fail 'No pilot summary. Keep the original diagnostics.'
    out="$(mktemp -d "$W/share-XXXXXXXX")"
    python3 -B next23/a23.py collect --plan "$P" --runs "$F" --out "$out/pilot-coverage.tsv"
    python3 -B - "$F" "$out" <<'PY'
import csv,io,pathlib,sys,zipfile,re
src,out=map(pathlib.Path,sys.argv[1:])
def read(p):
    return list(csv.DictReader(p.read_text().splitlines(),delimiter="\t"))
rows=read(src/"summary.tsv")
coverage=read(out/"pilot-coverage.tsv")
observed=[r for r in coverage if r["outcome"]!="NO_RECORD"]
if not (1<=len(rows)<=4 and len(coverage)==412 and len(observed)==len(rows)):
    sys.exit("STOP: partial file or conflicting row count")
for i,(a,b) in enumerate(zip(rows,observed),1):
    if a["id"]!=f"J{i:04d}" or a["record"]!=a["id"] or b["timeout_s"]!="600" or any(a[k]!=v for k,v in b.items() if k not in ("record","timeout_s")):
        sys.exit("STOP: summary and verified records disagree")
# Only release fields from the checked plan and fixed result columns.
def formatted(entries,cols):
    f=io.StringIO()
    w=csv.DictWriter(f,cols,delimiter="\t",lineterminator="\n",extrasaction="ignore")
    w.writeheader()
    for row in entries:
        if any(re.search(r'[/\\\t\r\n]',row[k]) for k in cols):
            sys.exit("STOP: unexpected path or control character")
        w.writerow(row)
    return f.getvalue().encode("utf8")
fields="id group variant lemma quantifier heuristic_cli sha256 outcome review seconds returncode rss_kib".split()
target=out/"TAMF_A2_pilot_share.zip"
with zipfile.ZipFile(target,"x",zipfile.ZIP_DEFLATED) as z:
    z.writestr("summary.tsv",formatted(rows,fields))
    z.writestr("pilot-coverage.tsv",formatted(coverage,fields+["timeout_s"]))
print(len(rows),"record(s),",412-len(rows),"NO_RECORD")
print("Share only:",target)
PY
    printf 'Windows: '
    if command -v wslpath >/dev/null; then wslpath -w "$out/TAMF_A2_pilot_share.zip"; else echo "$out/TAMF_A2_pilot_share.zip"; fi
    ;;
*) fail 'Choose prepare, check, run or pack.' ;;
esac
