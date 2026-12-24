#!/usr/bin/env python3
"""Offline check of the pilot and the A2, A3 and B3 command plans. No job execution."""
import csv
from collections import Counter
from pathlib import Path
import hashlib
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"next23"),str(ROOT/"next3")]
import a23
import b3

def ensure(ok, why):
    if not ok:
        raise ValueError(why)

def read(path):
    with path.open(newline="",encoding="utf-8") as f:
        return list(csv.DictReader(f,delimiter="\t"))

def check():
    src=ROOT/"measurements/reachability/pilot.tsv"
    ensure(hashlib.sha256(src.read_bytes()).hexdigest()=="79ff7ba371ec8d848d8d35ec29d526d59f0523eee063312cd588979da74bf667","pilot digest")
    data=read(src)
    plan=read(ROOT/"next23/targets.tsv")
    ensure(len(data)==4 and len(plan)==412,"input counts")
    for x,r in zip(data,plan):
        ensure(all(r[k]==x[k] for k in ("id","group","variant","sha256","quantifier","heuristic_cli","lemma")),x["id"])
        ensure(x["outcome"]=="VERIFIED" and x["returncode"]=="0" and x["review"]=="derivcheck_timeout",x["id"])
    ensure(a23.PIN["plan_sha256"]=="1c6b03d9b8a062b986f82afaf34a490cf8183bfd1ca66f0d40d5a947ac37029c","old plan")
    for n,r in enumerate(plan,1):
        first=n<=282
        ensure(r["group"]==("A2" if first else "sources" if n<=300 else "reuse") and r["id"]==f"J{n:04d}",r["id"])
        src=Path(r["theory"])
        cmd=a23.command("tamarin-prover",src,r)
        opts=[s for s in cmd if s.startswith("--heuristic")]
        ensure(opts==(["--heuristic=S"] if first else []) and r["heuristic_cli"]==("S" if first else "none"),r["id"])
        ensure(cmd[cmd.index("+RTS")-1]==str(src) and "--derivcheck-timeout=30" in cmd,r["id"])
        if not first:ensure(r["variant"]=="structured",r["id"])
    altered=Counter(r["group"] for r in plan[282:] if r["annotation_heuristic"] not in ("","s"))
    ensure(altered=={"sources":2,"reuse":86},"unexpected non-default ranking distribution")
    oracle=[r["id"] for r in plan[282:] if r["annotation_heuristic"] in ("o","O")]
    ensure(oracle==["J0371","J0384","J0408","J0410"],"oracle annotations")
    jobs=b3.plan()
    ensure(len(jobs)==22 and sum(j["budget_s"] for j in jobs)==289800,"B3 budgets")
    for j in jobs:
        cmd=b3.command(j,Path("theory"),Path("temp"),"tamarin-prover")
        rank="C" if j["cell"]=="P2G_C_capital_C" else "s"
        ensure([a for a in cmd if a.startswith("--heuristic")]==["--heuristic="+rank],j["job"])
    print("A2 pilot: 4 summary rows, 4 derivation timeouts, 0 warning-free results.")
    print("Plan: 282 A2 commands with S, 130 A3 commands without CLI ranking, 22 B3 repetitions unchanged.")

if __name__=="__main__":
    try: check()
    except (ValueError,KeyError,OSError,IndexError) as e: sys.exit("Follow-up check failed: "+str(e))
