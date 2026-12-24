#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""
Measure how far the KEMTLS model departs from the TLS 1.3 draft 21 model.

The KEMTLS-TLS13Tamarin repository keeps the draft 21 model (src/rev21) next
to the KEMTLS model (src/kemtls). For each of the layers model, lemmas, tests
and attack this script reports

  * the number of files in each tree,
  * the number of shared files (same relative path) and how many of them
    differ,
  * the number of files that exist only in the KEMTLS tree,
  * the changed lines over the shared files. A changed line is an added or a
    removed line in the output of
        git diff --no-index --numstat -w OLD NEW
    The option -w ignores white space.

The script also lists the shared model files in descending order of changed
lines. The two files at the top of that list are the hotspots of the paper.

Usage:
    python3 scripts/adaptation_surface.py external/kemtls-tls13tamarin/src \
        [--json OUT.json]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Dict, List

LAYERS = ["model", "lemmas", "tests", "attack"]
BINARY_SUFFIXES = (".zst", ".gz", ".zip", ".png", ".pdf")


def files_under(root: Path) -> List[str]:
    if not root.is_dir():
        return []
    return sorted(str(p.relative_to(root)).replace("\\", "/")
                  for p in root.rglob("*")
                  if p.is_file() and not p.name.endswith(BINARY_SUFFIXES))


def changed_lines(old: Path, new: Path) -> int:
    out = subprocess.run(
        ["git", "diff", "--no-index", "--numstat", "-w", str(old), str(new)],
        capture_output=True, text=True, check=False).stdout.strip()
    if not out:
        return 0
    added, removed = out.split()[:2]
    return (0 if added == "-" else int(added)) + (0 if removed == "-" else int(removed))


def measure(src: Path, old_name: str = "rev21", new_name: str = "kemtls") -> Dict:
    report: Dict = {"old": old_name, "new": new_name, "layers": {}, "model_files": []}
    for layer in LAYERS:
        old_root, new_root = src / old_name / layer, src / new_name / layer
        old_files, new_files = files_under(old_root), files_under(new_root)
        shared = sorted(set(old_files) & set(new_files))
        per_file = {rel: changed_lines(old_root / rel, new_root / rel) for rel in shared}
        report["layers"][layer] = {
            "files_old": len(old_files),
            "files_new": len(new_files),
            "shared": len(shared),
            "shared_changed": sum(1 for n in per_file.values() if n > 0),
            "only_in_new": len(set(new_files) - set(old_files)),
            "only_in_old": len(set(old_files) - set(new_files)),
            "changed_lines": sum(per_file.values()),
        }
        if layer == "model":
            report["model_files"] = sorted(
                ({"file": rel, "changed_lines": n} for rel, n in per_file.items() if n > 0),
                key=lambda row: (-row["changed_lines"], row["file"]))
    return report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("src", type=Path, help="The src directory of KEMTLS-TLS13Tamarin.")
    parser.add_argument("--json", type=Path, default=None)
    args = parser.parse_args(argv)
    if not (args.src / "kemtls").is_dir() or not (args.src / "rev21").is_dir():
        print(f"error: {args.src} must hold the directories kemtls and rev21", file=sys.stderr)
        return 2
    report = measure(args.src)
    text = json.dumps(report, indent=2) + "\n"
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(text, encoding="utf-8")
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
