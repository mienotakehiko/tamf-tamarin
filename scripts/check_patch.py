#!/usr/bin/env python3
"""Static check of a flat and a structured patch (properties L1 to L3).

The script reads two patch files in unified diff format and reports

  L1  whether both patches add the same context tuple,
  L2  the number of added lines that mention the threaded fact in the flat
      patch, and which of the five clauses the structured patch contains,
  L3  the net number of network, key and freshness facts that each patch
      adds. The script counts the facts In, Out, !Ltk and Fr on added lines
      and subtracts the same facts on removed lines, so a rewritten line
      does not count as a new fact.

The check reads patch text. It does not execute a model, and it does not
show that two patched models have the same traces.

Usage:
    python3 scripts/check_patch.py --flat FLAT.patch --structured STRUCTURED.patch \
        [--only client_basic.m4i --only state.m4i]
        [--tuple "<'kdf_context', ess, nc, ns>"] [--fact KdfContext] [--field kdf_ctx]
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

INTERFACE_FACTS = ("In", "Out", "!Ltk", "Fr")


def split(patch: str, only: tuple[str, ...] = ()) -> tuple[list[str], list[str]]:
    """Added and removed lines, optionally of the files whose path contains a word of `only`."""
    added, removed = [], []
    keep = not only
    for line in patch.splitlines():
        if line.startswith("+++"):
            keep = not only or any(word in line for word in only)
            continue
        if line.startswith("---") or line.startswith("diff "):
            continue
        if not keep:
            continue
        if line.startswith("+"):
            added.append(line[1:])
        elif line.startswith("-"):
            removed.append(line[1:])
    return added, removed


def count_facts(lines: list[str]) -> dict[str, int]:
    text = "\n".join(lines)
    return {name: len(re.findall(rf"(?<![\w!]){re.escape(name)}\s*\(", text))
            for name in INTERFACE_FACTS}


def squeeze(text: str) -> str:
    return re.sub(r"\s+", "", text)


def check(flat: str, structured: str, tuple_text: str, fact: str, field: str,
          only: tuple[str, ...] = ()) -> dict:
    flat_add, flat_rem = split(flat, only)
    str_add, str_rem = split(structured, only)
    wanted = squeeze(tuple_text)
    clauses = {
        "field_in_state": rf"^\s*{field}\s*,",
        "initial_value": rf"^\s*{field}\s*=\s*'0'",
        "previous_field": rf"^\s*prev_{field}\s*,",
        "copy_from_previous": rf"^\s*{field}\s*=\s*prev_{field}\b",
        "tuple_written": rf"^\s*{field}\s*=\s*<",
    }
    found = {name: any(re.search(rx, line) for line in str_add) for name, rx in clauses.items()}

    def net(added, removed):
        a, r = count_facts(added), count_facts(removed)
        return {name: a[name] - r[name] for name in INTERFACE_FACTS}

    return {
        "L1_same_tuple": wanted in squeeze("\n".join(flat_add)) and wanted in squeeze("\n".join(str_add)),
        "L2_flat_lines_with_fact": sum(1 for line in flat_add if f"{fact}(" in line),
        "L2_structured_clauses": found,
        "L2_structured_clauses_found": sum(found.values()),
        "L3_net_new_interface_facts": {"flat": net(flat_add, flat_rem), "structured": net(str_add, str_rem)},
        "changed_lines": {"flat": len(flat_add) + len(flat_rem), "structured": len(str_add) + len(str_rem)},
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--flat", type=pathlib.Path, required=True)
    ap.add_argument("--structured", type=pathlib.Path, required=True)
    ap.add_argument("--tuple", default="<'kdf_context', ess, nc, ns>")
    ap.add_argument("--fact", default="KdfContext")
    ap.add_argument("--field", default="kdf_ctx")
    ap.add_argument("--only", action="append", default=[],
                    help="count only files whose path contains this text, repeatable")
    ap.add_argument("--json", type=pathlib.Path)
    args = ap.parse_args()
    report = check(args.flat.read_text(), args.structured.read_text(), args.tuple, args.fact,
                   args.field, tuple(args.only))
    out = json.dumps(report, indent=2, sort_keys=True)
    if args.json:
        args.json.write_text(out + "\n")
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
