#!/usr/bin/env python3
"""TAMF oracle: search guidance outside the theory, with a log of its calls.

Tamarin starts an oracle once per proof state. It passes the name of the
lemma as the first argument and the open constraints on standard input, one
per line and each with a leading number. The oracle prints the numbers in
the order in which Tamarin should try the constraints.

Usage:
    tamarin-prover --prove --heuristic=O --oraclename=oracle/tamf_oracle.py THEORY

Policy: constraints on the state carrier come first, constraints on fresh
values and on attacker knowledge of fresh values come last, and all other
constraints keep their position in between.

Log: when the environment variable TAMF_ORACLE_LOG names a file, the oracle
appends one JSON line per call with the lemma name, the number of constraints
and the returned order. A reviewer can read from this file what steered a
proof. Without the variable the oracle writes no log.

The paper reports that this oracle slows down every easy proof of its test
suite and changes no outcome. It is a design element and not a recommendation.
"""
import json
import os
import re
import sys

FIRST = [re.compile(r"State_Progress"), re.compile(r"State_\w+\(")]
LAST = [re.compile(r"^\s*Fr\("), re.compile(r"!KU\(\s*~")]


def rank(constraint: str) -> int:
    if any(p.search(constraint) for p in FIRST):
        return 0
    if any(p.search(constraint) for p in LAST):
        return 2
    return 1


def order(lines):
    """Return the constraint numbers in ranked order."""
    numbered = []
    for line in lines:
        m = re.match(r"\s*(\d+)\s*:\s*(.*)", line)
        if m:
            numbered.append((int(m.group(1)), m.group(2)))
    numbered.sort(key=lambda item: (rank(item[1]), item[0]))
    return [number for number, _ in numbered]


def main() -> int:
    lines = [line.rstrip("\n") for line in sys.stdin if line.strip()]
    result = order(lines)
    for number in result:
        print(number)
    log = os.environ.get("TAMF_ORACLE_LOG")
    if log:
        entry = {"lemma": sys.argv[1] if len(sys.argv) > 1 else None,
                 "constraints": len(lines), "order": result}
        with open(log, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
