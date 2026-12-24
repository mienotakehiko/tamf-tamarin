#!/usr/bin/env python3
"""Inventory of the rules and lemmas of a Tamarin theory.

The script reads a theory text (.spthy) and reports

  * the number of rules and lemmas,
  * the number of lemmas per annotation (sources, reuse, use_induction),
  * for every lemma named with --lemma: its position, the lemmas with the
    annotation `reuse` that precede it, and how many of them the lemma
    hides with `hide_lemma=`.

Tamarin uses a `reuse` lemma in the proof of every later lemma, whether or
not the same run proves it. A run that selects one lemma with `--prove=NAME`
therefore proves that lemma relative to the earlier `reuse` lemmas that are
in effect. This inventory states how many such lemmas there are.

The script never starts Tamarin. It can expand an m4 source first:

    python3 scripts/lemma_inventory.py --m4 lemmas/all.m4 \
        --m4-flag=-DPDK --m4-flag=-DBASIC -I .. -I ../model -I . \
        --lemma secret_session_keys --json out.json

m4 can run shell commands through `syscmd` and `esyscmd`. The script refuses
to expand a source tree that mentions these macros.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import subprocess
import sys

VERSION = "1.0.0"
UNSAFE_M4 = re.compile(r"\b(e?syscmd|mkstemp|maketemp|debugfile)\b")
LEMMA = re.compile(r"\blemma\s+(\w+)\s*(\[[^\]]*\])?\s*:")
RULE = re.compile(r"^\s*rule\s+(\w+)", re.MULTILINE)


def strip_comments(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)
    return re.sub(r"//[^\n]*", "", text)


def expand_m4(source: pathlib.Path, flags: list[str], includes: list[str]) -> str:
    cwd = source.parent
    roots = {cwd.resolve()} | {(cwd / inc).resolve() for inc in includes}
    for root in roots:
        for path in root.rglob("*.m4*"):
            if path.is_file() and UNSAFE_M4.search(path.read_text(errors="replace")):
                sys.exit(f"refused: {path} mentions a macro that can run commands")
    cmd = ["m4", "-E", "-Q", *flags]
    for inc in includes:
        cmd += ["-I", inc]
    cmd.append(source.name)
    done = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=False)
    if done.returncode != 0:
        sys.exit(f"m4 failed with status {done.returncode}: {done.stderr[:300]}")
    return done.stdout


def inventory(text: str, selected: list[str]) -> dict:
    body = strip_comments(text)
    lemmas = [(m.group(1), m.group(2) or "") for m in LEMMA.finditer(body)]
    names = [name for name, _ in lemmas]

    def has(attrs: str, word: str) -> bool:
        return re.search(rf"\b{word}\b", attrs) is not None

    report = {
        "tool": "lemma_inventory",
        "version": VERSION,
        "rules": len(RULE.findall(body)),
        "lemmas": len(lemmas),
        "annotation_counts": {
            word: sum(1 for _, attrs in lemmas if has(attrs, word))
            for word in ("sources", "reuse", "use_induction")
        },
        "selected": {},
    }
    for name in selected:
        if name not in names:
            report["selected"][name] = {"present": False}
            continue
        index = names.index(name)
        attrs = lemmas[index][1]
        hidden = set(re.findall(r"hide_lemma=(\w+)", attrs))
        reuse_before = [n for n, a in lemmas[:index] if has(a, "reuse")]
        report["selected"][name] = {
            "present": True,
            "position": index + 1,
            "own_annotations": sorted(
                w for w in ("sources", "reuse", "use_induction") if has(attrs, w)
            ),
            "own_heuristic": (re.search(r"heuristic=(\w+)", attrs) or [None, None])[1],
            "reuse_lemmas_before": len(reuse_before),
            "hidden_by_hide_lemma": len(hidden & set(reuse_before)),
            "reuse_lemmas_in_effect": len([n for n in reuse_before if n not in hidden]),
            "sources_lemmas_before": sum(
                1 for _, a in lemmas[:index] if has(a, "sources")
            ),
        }
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--theory", type=pathlib.Path, help="expanded theory (.spthy)")
    src.add_argument("--m4", type=pathlib.Path, help="m4 source to expand first")
    ap.add_argument("--m4-flag", action="append", default=[], help="flag for m4, repeatable")
    ap.add_argument("-I", dest="includes", action="append", default=[],
                    help="include directory for m4, relative to the source")
    ap.add_argument("--lemma", action="append", default=[], help="lemma to report, repeatable")
    ap.add_argument("--json", type=pathlib.Path, help="write the report to this file")
    args = ap.parse_args()

    if args.theory:
        text = args.theory.read_text(errors="replace")
        origin = {"theory": args.theory.name}
    else:
        text = expand_m4(args.m4, args.m4_flag, args.includes)
        origin = {"m4_source": args.m4.name, "m4_flags": args.m4_flag}
    report = inventory(text, args.lemma)
    report["input"] = origin
    out = json.dumps(report, indent=2, sort_keys=True)
    if args.json:
        args.json.write_text(out + "\n")
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
