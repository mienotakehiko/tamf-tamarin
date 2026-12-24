#!/usr/bin/env python3
"""State representation ablation over four time limits.

Runs the four historical benchmark variants (A raw, B raw with priority,
C carrier, D carrier with priority) under the heuristic s for the time limits
60, 120, 300 and 600 seconds, three repetitions per cell. The order of the
variants repeats ABCD, DCBA and CADB. This runner uses a monotonic clock for new runs.
The July driver used two system clock readings. Never pool the two series.

Each run uses the command line of the paper:

    tamarin-prover --diff --prove --heuristic=s --stop-on-trace=dfs \
        --derivcheck-timeout=30 MODEL +RTS -N2 -RTS

The script writes one line per run with the outcome, the wall clock time and,
when GNU time is available, the peak resident set size. An outcome is VERIFIED
only when the summary of Tamarin reports no unfinished and no falsified lemma.

Usage:
    python3 scripts/run_ablation.py --out work/new-ablation/runs.tsv
    python3 scripts/run_ablation.py --dry-run
"""
from __future__ import annotations

import argparse
import pathlib
import re
import shutil
import subprocess
import sys
import hashlib, json, os
import time

VARIANTS = {
    "A": "measurements/ablation/historical_models/A_raw.spthy",
    "B": "measurements/ablation/historical_models/B_raw_priority.spthy",
    "C": "measurements/ablation/historical_models/C_state_carrier.spthy",
    "D": "measurements/ablation/historical_models/D_state_priority.spthy",
}
SUMMARY_LINE = re.compile(r"\((all-traces|exists-trace)\):\s*(verified|falsified|analysis incomplete)")
DIFF_LINE = re.compile(r"DiffLemma:\s*\w+\s*:\s*(verified|falsified|analysis incomplete)")


def command(tamarin: str, model: str, heuristic: str) -> list[str]:
    return [tamarin, "--diff", "--prove", f"--heuristic={heuristic}",
            "--stop-on-trace=dfs", "--derivcheck-timeout=30", model,
            "+RTS", "-N2", "-RTS"]


def classify(stdout: str) -> str:
    """Outcome of a finished run, read from the summary of Tamarin."""
    states = [m.group(2) for m in SUMMARY_LINE.finditer(stdout)]
    states += [m.group(1) for m in DIFF_LINE.finditer(stdout)]
    if not states:
        return "ERROR"
    if "falsified" in states:
        return "FALSIFIED"
    if "analysis incomplete" in states:
        return "INCOMPLETE"
    return "VERIFIED"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--tamarin", default="tamarin-prover")
    ap.add_argument("--limits", type=int, nargs="+", default=[60, 120, 300, 600])
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--heuristic", default="s")
    ap.add_argument("--out", default="work/new-ablation/runs.tsv")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if not args.dry_run and shutil.which(args.tamarin) is None:
        sys.exit(f"{args.tamarin} is not on the PATH. Use --dry-run to print the commands.")

    if args.reps<1 or any(i<=0 for i in args.limits) or len(set(args.limits))!=len(args.limits):
        sys.exit("Require distinct positive limits and positive repetitions")
    out = pathlib.Path(args.out)
    if not args.dry_run:
        if out.exists():sys.exit("Keep old runs. Select a fresh --out.")
        if not pathlib.Path('/usr/bin/time').is_file() or not shutil.which('timeout'):sys.exit("Install GNU time and timeout first.")
        logs=out.parent/(out.stem+"_logs")
        logs.mkdir(exist_ok=False,parents=True)
    rows = []
    for limit in args.limits:
        for rep in range(1, args.reps + 1):
            order = ("ABCD", "DCBA", "CADB")[(rep-1)%3]
            for variant in order:
                cmd = command(args.tamarin, VARIANTS[variant], args.heuristic)
                if args.dry_run:
                    print(" ".join(cmd), f"  # limit {limit} s, repetition {rep}")
                    continue
                stem=logs/f"{variant}_{limit}_{rep}"
                full=["/usr/bin/time","-v","-o",str(stem)+".time","timeout","--kill-after=5s",str(limit)+"s",*cmd]
                start=time.monotonic()
                done=subprocess.run(full,capture_output=True,env=dict(os.environ,LC_ALL='C'))
                wall=round(time.monotonic()-start,2)
                for suffix,raw in ((".stderr",done.stderr),(".stdout",done.stdout)):
                    pathlib.Path(str(stem)+suffix).write_bytes(raw)
                pathlib.Path(str(stem)+".json").write_text(json.dumps(dict(command=full,rc=done.returncode,wall_s=wall,model_sha256=hashlib.sha256(pathlib.Path(VARIANTS[variant]).read_bytes()).hexdigest()),indent=2))
                outcome="TIMEOUT" if done.returncode==124 else "ERROR" if done.returncode else classify(done.stdout.decode(errors='replace'))
                m=re.search(r"Maximum resident set size \(kbytes\):\s*(\d+)",pathlib.Path(str(stem)+".time").read_text())
                rss=str(int(m[1])/1048576) if m else ""
                rows.append((variant, limit, rep, outcome, wall, rss))
                print(variant, limit, rep, outcome, wall, rss, flush=True)
    if args.dry_run:
        return 0
    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("x", encoding="utf-8") as fh:
        fh.write("variant\tlimit_s\trepetition\toutcome\twall_s\tpeak_rss_gib\n")
        for row in rows:
            fh.write("\t".join(str(x) for x in row) + "\n")
    print(f"wrote {out} ({len(rows)} runs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
