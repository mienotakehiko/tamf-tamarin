#!/usr/bin/env python3
"""State representation ablation over four time limits.

Runs the four benchmark variants of models/ (A raw, B raw with priority,
C carrier, D carrier with priority) under the heuristic s for the time limits
60, 120, 300 and 600 seconds, three repetitions per cell. The order of the
variants alternates between repetitions.

Each run uses the command line of the paper:

    tamarin-prover --diff --prove --heuristic=s --stop-on-trace=dfs \
        --derivcheck-timeout=30 MODEL +RTS -N2 -RTS

The script writes one line per run with the outcome, the wall clock time and,
when GNU time is available, the peak resident set size. An outcome is VERIFIED
only when the summary of Tamarin reports no unfinished and no falsified lemma.

Usage:
    python3 scripts/run_ablation.py --out measurements/ablation/runs.tsv
    python3 scripts/run_ablation.py --dry-run
"""
from __future__ import annotations

import argparse
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import time

VARIANTS = {
    "A": "models/A_raw.spthy",
    "B": "models/B_raw_priority.spthy",
    "C": "models/C_state_carrier.spthy",
    "D": "models/D_state_priority.spthy",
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


def run_once(cmd: list[str], limit_s: int) -> tuple[str, float, str]:
    gnu_time = shutil.which("time") and pathlib.Path("/usr/bin/time").exists()
    rss = ""
    with tempfile.NamedTemporaryFile("r", suffix=".time") as tf:
        full = (["/usr/bin/time", "-v", "-o", tf.name] if gnu_time else []) + cmd
        start = time.time()
        try:
            done = subprocess.run(full, capture_output=True, text=True, timeout=limit_s)
            outcome = classify(done.stdout)
        except subprocess.TimeoutExpired:
            outcome = "TIMEOUT"
        wall = round(time.time() - start, 2)
        if gnu_time:
            m = re.search(r"Maximum resident set size \(kbytes\):\s*(\d+)", tf.read())
            if m:
                rss = f"{int(m.group(1)) / 1024 / 1024:.2f}"
    return outcome, wall, rss


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--tamarin", default="tamarin-prover")
    ap.add_argument("--limits", type=int, nargs="+", default=[60, 120, 300, 600])
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--heuristic", default="s")
    ap.add_argument("--out", default="measurements/ablation/runs.tsv")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if not args.dry_run and shutil.which(args.tamarin) is None:
        sys.exit(f"{args.tamarin} is not on the PATH. Use --dry-run to print the commands.")

    rows = []
    for limit in args.limits:
        for rep in range(1, args.reps + 1):
            order = list(VARIANTS) if rep % 2 else list(reversed(VARIANTS))
            for variant in order:
                cmd = command(args.tamarin, VARIANTS[variant], args.heuristic)
                if args.dry_run:
                    print(" ".join(cmd), f"  # limit {limit} s, repetition {rep}")
                    continue
                outcome, wall, rss = run_once(cmd, limit)
                rows.append((variant, limit, rep, outcome, wall, rss))
                print(variant, limit, rep, outcome, wall, rss, flush=True)
    if args.dry_run:
        return 0
    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as fh:
        fh.write("variant\tlimit_s\trepetition\toutcome\twall_s\tpeak_rss_gib\n")
        for row in rows:
            fh.write("\t".join(str(x) for x in row) + "\n")
    print(f"wrote {out} ({len(rows)} runs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
