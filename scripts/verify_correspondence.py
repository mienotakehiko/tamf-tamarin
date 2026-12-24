#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""
Rule by rule correspondence check between a raw model and a carrier model.

The raw models (A_raw, B_raw_priority) keep the challenger state in eight
linear facts. The carrier models (C_state_carrier, D_state_priority) keep the
same state in one State_Progress fact. This script checks, without Tamarin,
that the two encodings differ only in that packaging.

For every rule the script

  1. parses the let block, the premises, the action facts and the conclusions,
  2. removes the priority annotations [+] and [-],
  3. applies the projection alpha to the raw rule. Alpha replaces the eight
     facts RawPhase, RawHistA, RawHistB, RawEpochA, RawEpochB, RawMarkA,
     RawMarkB and RawBudget by one fact
         State_Progress(kid, phase, histA, histB, epochA, epochB,
                        markA, markB, budget),
  4. compares premises, actions and conclusions of the projected raw rule
     with the carrier rule as multisets, and compares the let blocks.

The script also checks the invariant that makes alpha well defined: every
side of a rule holds either all eight raw facts with the same first argument
or none of them.

The check is syntactic. It does not model the effect of the priority
annotations and it is not a mechanized bisimulation proof.

Usage:
    python3 scripts/verify_correspondence.py --raw models/A_raw.spthy \
        --carrier models/C_state_carrier.spthy [--output report.json]

Exit status 0 means that every rule corresponds. Status 1 means a difference.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional, Tuple

RAW_FACTS = ["RawPhase", "RawHistA", "RawHistB", "RawEpochA", "RawEpochB",
             "RawMarkA", "RawMarkB", "RawBudget"]
CARRIER_FACT = "State_Progress"

RE_RULE_HEAD = re.compile(r'^\s*rule\s+(\w+)\s*:', re.MULTILINE)
RE_COMMENT = re.compile(r'//[^\n]*|/\*.*?\*/', re.DOTALL)
RE_ANNOTATION = re.compile(r'\)\s*\[\s*[+-]\s*\]')


def split_top_level(text: str) -> List[str]:
    """Split at commas that are outside parentheses and angle brackets."""
    parts, depth, current = [], 0, []
    for char in text:
        if char in "(<":
            depth += 1
        elif char in ")>":
            depth -= 1
        if char == "," and depth == 0:
            parts.append("".join(current))
            current = []
        else:
            current.append(char)
    parts.append("".join(current))
    return [re.sub(r"\s+", "", part) for part in parts if part.strip()]


def fact_name(fact: str) -> str:
    return fact.split("(", 1)[0]


def fact_args(fact: str) -> List[str]:
    inner = fact[fact.index("(") + 1: fact.rindex(")")]
    return split_top_level(inner)


def parse_rules(path: Path) -> Dict[str, Dict[str, object]]:
    text = RE_COMMENT.sub("", path.read_text(encoding="utf-8"))
    text = RE_ANNOTATION.sub(")", text)
    heads = list(RE_RULE_HEAD.finditer(text))
    rules: Dict[str, Dict[str, object]] = {}
    for index, head in enumerate(heads):
        end = heads[index + 1].start() if index + 1 < len(heads) else len(text)
        body = text[head.end():end]
        let_block = ""
        match_let = re.search(r'\blet\b(.*?)\bin\b', body, re.DOTALL)
        if match_let:
            let_block = re.sub(r"\s+", "", match_let.group(1))
            body = body[match_let.end():]
        match_rule = re.search(r'\[(.*?)\]\s*--\[(.*?)\]->\s*\[(.*?)\]', body, re.DOTALL)
        if not match_rule:
            raise ValueError(f"{path.name}: cannot parse rule {head.group(1)}")
        rules[head.group(1)] = {
            "let": let_block,
            "premises": split_top_level(match_rule.group(1)),
            "actions": split_top_level(match_rule.group(2)),
            "conclusions": split_top_level(match_rule.group(3)),
        }
    return rules


def project(facts: List[str]) -> Tuple[List[str], Optional[str]]:
    """Apply alpha to one side of a raw rule. Return the facts and an error."""
    raw = {fact_name(f): fact_args(f) for f in facts if fact_name(f) in RAW_FACTS}
    others = [f for f in facts if fact_name(f) not in RAW_FACTS]
    if not raw:
        return others, None
    missing = [name for name in RAW_FACTS if name not in raw]
    if missing:
        return others, "missing raw facts: " + " ".join(missing)
    if any(len(args) != 2 for args in raw.values()):
        return others, "a raw fact does not have two arguments"
    keys = {args[0] for args in raw.values()}
    if len(keys) != 1:
        return others, "raw facts do not share the first argument"
    packed = [keys.pop()] + [raw[name][1] for name in RAW_FACTS]
    return others + [CARRIER_FACT + "(" + ",".join(packed) + ")"], None


def compare(raw_path: Path, carrier_path: Path) -> Dict[str, object]:
    raw_rules = parse_rules(raw_path)
    carrier_rules = parse_rules(carrier_path)
    per_rule = []
    only_raw = sorted(set(raw_rules) - set(carrier_rules))
    only_carrier = sorted(set(carrier_rules) - set(raw_rules))
    for name in sorted(set(raw_rules) & set(carrier_rules)):
        raw_rule, carrier_rule = raw_rules[name], carrier_rules[name]
        row = {"rule": name, "differences": []}
        if raw_rule["let"] != carrier_rule["let"]:
            row["differences"].append("let block")
        for side in ("premises", "actions", "conclusions"):
            projected, error = project(raw_rule[side])
            if error:
                row["differences"].append(f"{side}: {error}")
            if Counter(projected) != Counter(carrier_rule[side]):
                row["differences"].append(side)
        row["status"] = "PASS" if not row["differences"] else "FAIL"
        per_rule.append(row)
    ok = not only_raw and not only_carrier and all(r["status"] == "PASS" for r in per_rule)
    return {
        "raw": raw_path.name,
        "carrier": carrier_path.name,
        "rules_compared": len(per_rule),
        "rules_only_in_raw": only_raw,
        "rules_only_in_carrier": only_carrier,
        "overall": "PASS" if ok else "FAIL",
        "per_rule": per_rule,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--carrier", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args(argv)

    report = compare(args.raw, args.carrier)
    text = json.dumps(report, indent=2) + "\n"
    if args.output is None:
        sys.stdout.write(text)
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8")
        print(f"{report['raw']} vs {report['carrier']}: {report['overall']} "
              f"({report['rules_compared']} rules)")
    return 0 if report["overall"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
