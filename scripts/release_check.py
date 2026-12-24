#!/usr/bin/env python3
"""Checks before a release.

The paper names, for every experiment, the directory that holds its records.
This script lists the directories that are still empty, checks that the
external sources carry full commit hashes, and checks that SHA256SUMS exists.
It exits with status 1 as long as a record directory is empty.

Usage:
    python3 scripts/release_check.py
"""
from __future__ import annotations

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
RECORDS = {
    "measurements/ablation": "state ablation over four time limits (48 runs) and correspondence check",
    "measurements/robustness-battery": "heuristic experiment (30 runs)",
    "measurements/audit": "audit rules and rule name detector",
    "measurements/inventory": "lemma inventory",
    "measurements/adaptation": "distance between draft 21 and KEMTLS",
    "measurements/labels": "manual classification of the 48 KEMTLS files",
    "measurements/notions": "five easy notions under four conditions",
    "patches": "flat and structured patches",
    "evidence/PL-1": "helper lemma regression (90 runs)",
    "evidence/P2-G": "trace of the garbage collector (9 runs)",
    "evidence/P2-K": "KEMTLS security lemmas (16 runs)",
    "evidence/P2-T": "draft 21 security lemmas (8 runs)",
    "evidence/matched-config": "M-A1 and M-A2 (8 runs)",
}
ONLY_DOCS = {".gitkeep", "README.md"}
RUN_FILES = {"measurements/ablation": "runs.tsv"}


def main() -> int:
    missing = []
    for rel, what in RECORDS.items():
        directory = ROOT / rel
        files = [p for p in directory.rglob("*") if p.is_file() and p.name not in ONLY_DOCS] \
            if directory.is_dir() else []
        needed = RUN_FILES.get(rel)
        if not files or (needed and not (directory / needed).exists()):
            missing.append((rel, what))
    pins = (ROOT / "external" / "frozen-commits.txt").read_text()
    rows = [line.split() for line in pins.splitlines() if line and not line.startswith("#")]
    bad_pins = [row[0] for row in rows if not re.fullmatch(r"[0-9a-f]{40}", row[2])]
    problems = 0
    if missing:
        problems += 1
        print("Record directories without records:")
        for rel, what in missing:
            print(f"  {rel:34s} {what}")
    if bad_pins:
        problems += 1
        print("External sources without a full commit hash:", ", ".join(bad_pins))
    if not (ROOT / "SHA256SUMS").exists():
        problems += 1
        print("SHA256SUMS is missing. Run scripts/pin_digests.sh.")
    if problems == 0:
        print("release check passed")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
