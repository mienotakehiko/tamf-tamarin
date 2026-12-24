#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""
TAMF audit tool, version 1.

The tool reads Tamarin source files (.spthy, .m4, .m4i) and marks each file
against four syntactic rules. It never starts Tamarin and it never changes a
file. The seven regular expressions below are the complete classifier. They
are the expressions printed in the paper.

Rule definitions, exactly as implemented:

  R1  attacker vocabulary
      The file contains one of the whole words Reveal, Corrupt, Compromise,
      Leak, or an identifier that starts with Attacker_, and the file contains
      no text of the form State_{...}.

  R2  placement of proof support lemmas
      The file lies outside lemmas/includes/ and declares a lemma whose
      annotation is exactly [reuse] or exactly [use_induction].

  R3  lemma annotation
      The file lies outside lemmas/includes/ and has a line of the form
      "lemma NAME:" with no annotation bracket on that line.

  R4  provenance
      The file declares at least one rule, has no line that starts with
      "// Origin:", "// Derived-from:" or "// Ported-from:" (or the same with
      "--"), and has no line that starts with "include(".

Known limits, also stated in the paper:

  * R1 looks at words, not at semantics. A model that names its attacker
    rules differently (for example reveal_Ltk_Sym) is not marked. The
    companion script audit_tool_v2.py adds a detector for rule names.
  * The exception clause of R1 (State_{...}) matched no file in the three
    audited populations.
  * R2 does not match combined annotations such as [reuse, use_induction]
    or [heuristic={x}, reuse].
  * R3 reads one line at a time. It does not see a lemma whose name an m4
    macro generates (for example "lemma exists_$1:").

Usage:
    python3 scripts/audit_tool.py ROOT [--exclude-dir NAME ...]
                                  [--json OUT.json] [--tsv OUT.tsv]

Exit status 0 means that the scan finished. Status 2 means a usage error.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from dataclasses import asdict, dataclass, field
from typing import Dict, Iterable, List

TOOL_VERSION = "1.1.0"

# --------------------------------------------------------------------------
# Classification core. These expressions are printed verbatim in the paper.
# --------------------------------------------------------------------------
R1_ATT = re.compile(r'\b(Reveal|Corrupt|Compromise|Leak|Attacker_\w+)\b')
R1_CARRIER = re.compile(r'\bState_\{[^}]*\}')
R2_GUIDE_LEMMA = re.compile(r'lemma\s+\w+\s*\[(reuse|use_induction)\]')
R3_BARE_LEMMA = re.compile(r'^\s*lemma\s+\w+\s*:')
R4_RULE_DECL = re.compile(r'^\s*rule\s+\w+\s*:', re.MULTILINE)
R4_PROV_HDR = re.compile(r'^(//|--)\s*(Origin|Derived-from|Ported-from):')
R4_SHARED_INC = re.compile(r'^\s*include\(')

AUDITABLE_EXT = (".spthy", ".m4", ".m4i")
SHARED_LEMMA_DIR = "lemmas/includes"
SUBSYSTEM_TOKENS = ("model", "lemmas", "attack", "tests")


@dataclass
class FileVerdict:
    path: str
    subsystem: str
    R1: bool = False
    R2: bool = False
    R3: bool = False
    R4: bool = False
    any: bool = False


@dataclass
class AuditReport:
    tool_version: str
    tool_sha256: str
    root: str
    excluded_dirs: List[str]
    n_files: int = 0
    totals: Dict[str, int] = field(
        default_factory=lambda: {"R1": 0, "R2": 0, "R3": 0, "R4": 0, "any": 0})
    by_subsystem: Dict[str, Dict[str, int]] = field(default_factory=dict)
    files: List[FileVerdict] = field(default_factory=list)


def subsystem_of(rel_path: str) -> str:
    """Name the subsystem from the directory names in the relative path."""
    rel = rel_path.replace("\\", "/")
    if SHARED_LEMMA_DIR in rel:
        return "lemmas_includes"
    parts = rel.split("/")
    for token in SUBSYSTEM_TOKENS:
        if token in parts:
            return token
    return "other"


def audit_text(text: str, rel_path: str) -> FileVerdict:
    """Classify one file from its text and its path relative to the root."""
    verdict = FileVerdict(path=rel_path.replace("\\", "/"),
                          subsystem=subsystem_of(rel_path))
    lines = text.splitlines()
    in_shared_lemma_dir = verdict.subsystem == "lemmas_includes"

    verdict.R1 = bool(R1_ATT.search(text)) and not R1_CARRIER.search(text)

    verdict.R2 = (not in_shared_lemma_dir) and bool(R2_GUIDE_LEMMA.search(text))

    verdict.R3 = (not in_shared_lemma_dir) and any(
        R3_BARE_LEMMA.match(line) and "[" not in line for line in lines)

    if R4_RULE_DECL.search(text):
        has_header = any(R4_PROV_HDR.match(line) for line in lines)
        has_include = any(R4_SHARED_INC.match(line) for line in lines)
        verdict.R4 = not has_header and not has_include

    verdict.any = verdict.R1 or verdict.R2 or verdict.R3 or verdict.R4
    return verdict


def collect_files(root: str, exclude_dirs: Iterable[str] = ()) -> List[str]:
    """Return every auditable file under root in a fixed order."""
    excluded = set(exclude_dirs) | {".git"}
    found = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in excluded)
        for name in sorted(filenames):
            if name.endswith(AUDITABLE_EXT):
                found.append(os.path.join(dirpath, name))
    return sorted(found)


def self_sha256() -> str:
    with open(os.path.abspath(__file__), "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def run_audit(root: str, exclude_dirs: Iterable[str] = ()) -> AuditReport:
    exclude_dirs = sorted(set(exclude_dirs))
    report = AuditReport(tool_version=TOOL_VERSION, tool_sha256=self_sha256(),
                         root=os.path.basename(os.path.normpath(root)),
                         excluded_dirs=exclude_dirs)
    for path in collect_files(root, exclude_dirs):
        rel = os.path.relpath(path, root)
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            verdict = audit_text(handle.read(), rel)
        report.files.append(verdict)
        row = report.by_subsystem.setdefault(
            verdict.subsystem,
            {"files": 0, "R1": 0, "R2": 0, "R3": 0, "R4": 0, "any": 0})
        row["files"] += 1
        for rule in ("R1", "R2", "R3", "R4", "any"):
            if getattr(verdict, rule):
                report.totals[rule] += 1
                row[rule] += 1
    report.n_files = len(report.files)
    report.by_subsystem = dict(sorted(report.by_subsystem.items()))
    return report


def to_tsv(report: AuditReport) -> str:
    rows = ["path\tsubsystem\tR1\tR2\tR3\tR4\tany"]
    for v in report.files:
        flags = ("1" if getattr(v, r) else "0" for r in ("R1", "R2", "R3", "R4", "any"))
        rows.append("\t".join([v.path, v.subsystem, *flags]))
    return "\n".join(rows) + "\n"


def main(argv: List[str]) -> int:
    parser = argparse.ArgumentParser(description="TAMF audit tool, version 1.")
    parser.add_argument("root", help="Directory that holds the Tamarin sources.")
    parser.add_argument("--exclude-dir", action="append", default=[],
                        metavar="NAME",
                        help="Directory name to skip. Repeat the option for more names.")
    parser.add_argument("--json", default="", help="Write the full report to this file.")
    parser.add_argument("--tsv", default="", help="Write one line per file to this file.")
    args = parser.parse_args(argv)

    if not os.path.isdir(args.root):
        print(f"error: directory not found: {args.root}", file=sys.stderr)
        return 2

    report = run_audit(args.root, args.exclude_dir)
    if args.json:
        with open(args.json, "w", encoding="utf-8") as handle:
            json.dump(asdict(report), handle, indent=2, sort_keys=True)
            handle.write("\n")
    if args.tsv:
        with open(args.tsv, "w", encoding="utf-8") as handle:
            handle.write(to_tsv(report))

    print(json.dumps({
        "root": report.root,
        "n_files": report.n_files,
        "totals": report.totals,
        "by_subsystem": report.by_subsystem,
        "tool_version": report.tool_version,
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
