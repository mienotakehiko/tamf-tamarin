#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""
TAMF audit tool, detector R1_v2.

Version 1 of rule R1 matches the whole words Reveal, Corrupt, Compromise and
Leak. For a regular expression an identifier such as Reveal_Ltk is one word,
so version 1 matches a comment that describes a reveal rule and it misses the
rule itself. It marks no file in the 5G-AKA models, whose attacker rules are
named reveal_Ltk_Sym, reveal_Ltk_Sqn and so on.

R1_v2 reads rule names instead. It marks a file when the file declares at
least one rule such that

  * the rule name matches a pattern of the vocabulary registry, and
  * the conclusions of the rule hold an output fact (a fact whose name ends
    in Out) or a fact whose name starts with State_.

The vocabulary is data. A new protocol family adds a registry file under
registry/ and leaves this script unchanged. R1_v2 does not replace the
version 1 counts. The paper reports both.

Like version 1, the detector reads text. By default it does not remove
comments, so a rule inside a block comment counts. The option
--strip-comments removes comments first.

Usage:
    python3 scripts/audit_tool_v2.py ROOT --registry registry/tls_family.json
                                     [--registry registry/5g_aka_family.json]
                                     [--exclude-dir NAME ...]
                                     [--json OUT.json] [--tsv OUT.tsv]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from typing import Dict, Iterable, List, Tuple

TOOL_VERSION = "2.1.0"
AUDITABLE_EXT = (".spthy", ".m4", ".m4i")

RE_COMMENT = re.compile(r'//[^\n]*|/\*.*?\*/', re.DOTALL)
RE_RULE_BLOCK = re.compile(
    r'^\s*rule\s+(?P<name>\w+)\s*:(?P<body>.*?)(?=^\s*rule\s+\w+\s*:|\Z)',
    re.DOTALL | re.MULTILINE)
RE_OUTPUT_FACT = re.compile(r'\b\w*Out\s*\(')
RE_STATE_FACT = re.compile(r'\bState_\w+\s*\(')


def load_patterns(paths: Iterable[str]) -> List[re.Pattern]:
    """Read every registry file and return the union of their patterns."""
    patterns: List[str] = []
    for path in paths:
        with open(path, "r", encoding="utf-8") as handle:
            found = json.load(handle).get("ATTACKER_RULE_PATTERNS", [])
        if not found:
            raise ValueError(f"{path}: ATTACKER_RULE_PATTERNS is empty")
        patterns.extend(p for p in found if p not in patterns)
    return [re.compile(p) for p in patterns]


def matching_rules(text: str, patterns: List[re.Pattern],
                   strip_comments: bool = False) -> List[str]:
    """Return the names of the rules that satisfy both conditions."""
    hits = []
    if strip_comments:
        text = RE_COMMENT.sub("", text)
    for match in RE_RULE_BLOCK.finditer(text):
        name, body = match.group("name"), match.group("body")
        if not any(p.search(name) for p in patterns):
            continue
        conclusions = body.split("]->", 1)[1] if "]->" in body else ""
        if RE_OUTPUT_FACT.search(conclusions) or RE_STATE_FACT.search(conclusions):
            hits.append(name)
    return hits


def collect_files(root: str, exclude_dirs: Iterable[str] = ()) -> List[str]:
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


def run(root: str, registries: List[str], exclude_dirs: Iterable[str] = (),
        strip_comments: bool = False) -> Dict:
    patterns = load_patterns(registries)
    per_file: List[Dict] = []
    for path in collect_files(root, exclude_dirs):
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            hits = matching_rules(handle.read(), patterns, strip_comments)
        per_file.append({"path": os.path.relpath(path, root).replace("\\", "/"),
                         "R1_v2": bool(hits), "matched_rules": hits})
    return {
        "tool_version": TOOL_VERSION,
        "tool_sha256": self_sha256(),
        "root": os.path.basename(os.path.normpath(root)),
        "registries": [os.path.basename(r) for r in registries],
        "patterns": [p.pattern for p in patterns],
        "excluded_dirs": sorted(set(exclude_dirs)),
        "strip_comments": strip_comments,
        "n_files": len(per_file),
        "R1_v2_files": sum(1 for row in per_file if row["R1_v2"]),
        "files": per_file,
    }


def main(argv: List[str]) -> int:
    parser = argparse.ArgumentParser(description="TAMF detector R1_v2.")
    parser.add_argument("root")
    parser.add_argument("--registry", action="append", required=True,
                        help="JSON file with the key ATTACKER_RULE_PATTERNS. "
                             "Repeat the option to use the union of several files.")
    parser.add_argument("--exclude-dir", action="append", default=[], metavar="NAME")
    parser.add_argument("--strip-comments", action="store_true",
                        help="Remove comments before the search. The counts in the "
                             "paper use the default, which keeps comments.")
    parser.add_argument("--json", default="")
    parser.add_argument("--tsv", default="")
    args = parser.parse_args(argv)

    if not os.path.isdir(args.root):
        print(f"error: directory not found: {args.root}", file=sys.stderr)
        return 2
    for registry in args.registry:
        if not os.path.isfile(registry):
            print(f"error: registry not found: {registry}", file=sys.stderr)
            return 2

    report = run(args.root, args.registry, args.exclude_dir, args.strip_comments)
    if args.json:
        with open(args.json, "w", encoding="utf-8") as handle:
            json.dump(report, handle, indent=2, sort_keys=True)
            handle.write("\n")
    if args.tsv:
        with open(args.tsv, "w", encoding="utf-8") as handle:
            handle.write("path\tR1_v2\tmatched_rules\n")
            for row in report["files"]:
                handle.write(f'{row["path"]}\t{int(row["R1_v2"])}\t'
                             f'{" ".join(row["matched_rules"])}\n')
    print(json.dumps({key: report[key] for key in
                      ("root", "registries", "n_files", "R1_v2_files", "tool_version")},
                     indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
