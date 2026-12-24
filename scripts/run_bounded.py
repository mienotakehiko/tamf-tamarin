#!/usr/bin/env python3
"""Bounded runs on single lemmas (experiments P2-K, P2-T, M-A1 and M-A2).

Every run selects one lemma with --prove and declares two limits: a time
limit for the whole run and a heap limit for the GHC runtime of Tamarin.

    tamarin-prover --prove=LEMMA --heuristic=s --derivcheck-timeout=30 \
        THEORY +RTS -N1 -M40G -c20 -RTS

A run ends in one of four outcome classes.

    VERIFIED    the summary reports the selected lemma as verified
    FALSIFIED   the summary reports the selected lemma as falsified
    HEAP_LIMIT  the GHC runtime stops the process at the heap limit
    TIMEOUT     the time limit ends the run

Anything else counts as ERROR and needs a look at the log.

Tamarin proves the selected lemma under the assumption of every earlier
lemma with the annotation `reuse` that the selected lemma does not hide.
The run does not prove these earlier lemmas. scripts/lemma_inventory.py
counts them, and a report should state the count next to the outcome.

Heap limit detection relies on the behaviour of the GHC runtime, which
prints "Heap exhausted" and exits with status 251. Check this against a
recorded log before you rely on the class.

Usage:
    python3 scripts/run_bounded.py --label P2-K --variant baseline \
        --theory external/kemtls-tls13tamarin/src/kemtls/lemmas/all.spthy \
        --lemma secret_session_keys --lemma mutual_entity_authentication \
        --time-limit-h 4 --heap-gib 40 --reps 3 --out-dir work/new-P2-K
    python3 scripts/run_bounded.py ... --dry-run
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import shutil
import subprocess
import sys
import time

GHC_HEAP_EXIT = 251


def command(tamarin: str, theory: str, lemma: str, heap_gib: int, heuristic: str) -> list[str]:
    return [tamarin, f"--prove={lemma}", f"--heuristic={heuristic}",
            "--stop-on-trace=dfs", "--derivcheck-timeout=30", theory,
            "+RTS", "-N1", f"-M{heap_gib}G", "-c20", "-s", "-RTS"]


def classify(lemma: str, stdout: str, stderr: str, returncode: int, timed_out: bool) -> dict:
    """Outcome class of one run, read from the summary line of the selected lemma."""
    if timed_out:
        return {"outcome": "TIMEOUT"}
    heap = re.search(r"heap exhausted|heap overflow", stderr, re.I)
    if returncode == GHC_HEAP_EXIT and heap:
        return {"outcome": "HEAP_LIMIT"}
    if returncode or heap:
        return {"outcome": "ERROR"}
    line = re.search(
        rf"^\s*{re.escape(lemma)} \((all-traces|exists-trace)\):\s*"
        r"(verified|falsified|analysis incomplete)(?:[^(\n]*)\((\d+) steps\)",
        stdout, re.MULTILINE)
    if line and line.group(2) == "verified":
        return {"outcome": "VERIFIED", "steps": int(line.group(3))}
    if line and line.group(2) == "falsified":
        return {"outcome": "FALSIFIED", "steps": int(line.group(3))}
    return {"outcome": "ERROR"}


def peak_rss_gib(time_report: str) -> float | None:
    m = re.search(r"Maximum resident set size \(kbytes\):\s*(\d+)", time_report)
    return round(int(m.group(1)) / 1024 / 1024, 2) if m else None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--label", required=True, help="name of the experiment, for the records")
    ap.add_argument("--variant", required=True, help="name of the model variant, for the records")
    ap.add_argument("--theory", required=True, help="expanded theory file (.spthy)")
    ap.add_argument("--lemma", action="append", required=True)
    ap.add_argument("--time-limit-h", type=float, required=True)
    ap.add_argument("--heap-gib", type=int, default=40)
    ap.add_argument("--heuristic", default="s")
    ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--tamarin", default="tamarin-prover")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    limit_s = int(args.time_limit_h * 3600)
    out_dir = pathlib.Path(args.out_dir)
    if limit_s < 1 or args.reps < 1 or args.heap_gib < 1:
        sys.exit("Positive limits and repetitions required.")
    if args.dry_run:
        for lemma in args.lemma:
            print(" ".join(command(args.tamarin, args.theory, lemma, args.heap_gib, args.heuristic)),
                  f"  # time limit {limit_s} s, {args.reps} repetition(s)")
        return 0
    if shutil.which(args.tamarin) is None:
        sys.exit(f"{args.tamarin} is not on the PATH. Use --dry-run to print the commands.")
    use_time = pathlib.Path("/usr/bin/time").exists()
    if not all(re.fullmatch(r"[a-zA-Z0-9_.-]+", s) for s in [args.variant,*args.lemma]) or len(set(args.lemma))!=len(args.lemma):
        sys.exit("Use unique simple lemma identifiers and a simple variant name.")
    out_dir.mkdir(parents=True, exist_ok=False)

    records = []
    for lemma in args.lemma:
        for rep in range(1, args.reps + 1):
            stem = out_dir / f"{args.variant}__{lemma}__rep{rep}"
            cmd = command(args.tamarin, args.theory, lemma, args.heap_gib, args.heuristic)

            start = time.time()
            timed_out = False
            launch = ["timeout", "--kill-after=30s", str(limit_s)+"s", *cmd]
            full = (["/usr/bin/time","-v","-o",f"{stem}.time"] if use_time else [])+launch
            done = subprocess.run(full, capture_output=True, text=True)
            stdout, stderr, code = done.stdout, done.stderr, done.returncode
            timed_out = code==124
            wall = round(time.time() - start, 2)
            pathlib.Path(f"{stem}.stdout").write_text(stdout)
            pathlib.Path(f"{stem}.stderr").write_text(stderr)
            record = {
                "label": args.label, "variant": args.variant, "theory": args.theory,
                "lemma": lemma, "repetition": rep, "wall_s": wall, "returncode": code,
                "command": " ".join(full), "derivation_timeout": "Derivation checks timed out." in stdout,
                "configuration": {
                    "heuristic": args.heuristic, "derivcheck_timeout_s": 30,
                    "time_limit_s": limit_s, "heap_limit_gib": args.heap_gib,
                    "runtime_options": f"-N1 -M{args.heap_gib}G -c20 -s",
                },
            }
            record.update(classify(lemma, stdout, stderr, code, timed_out))
            time_file = pathlib.Path(f"{stem}.time")
            if time_file.exists():
                record["peak_rss_gib"] = peak_rss_gib(time_file.read_text())
            records.append(record)
            print(lemma, rep, record["outcome"], wall, flush=True)
    report = out_dir / f"{args.variant}__report.json"
    report.write_text(json.dumps(records, indent=2, sort_keys=True) + "\n")
    print(f"wrote {report}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
