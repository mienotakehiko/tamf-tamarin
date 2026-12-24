#!/usr/bin/env python3
"""
Normalize the TLS13Tamarin rev21 client-state supported-group field.

The captured rev21 model stores a pair such as <g1,g2> directly in the ninth
argument of every F_State_C* fact, while rules consume the same position via a
plain variable. Tamarin 1.10/1.12 can abort during source saturation with:

    shapeTerm: the term (...) does not have enough pairs

This transformation applies the bijective representation map

    sg  <->  ClientSgState(sg)

to the ninth argument of every client-state fact in both premises and
conclusions. No rule action, network message, equation, restriction, or lemma
is changed. The transformation is applied identically to baseline and
state-carrier models.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import re
from pathlib import Path


FACT_RE = re.compile(r"\b(F_State_C[A-Za-z0-9_]*)\s*\(")
FUNCTION_RE = re.compile(r"(?m)^functions:[^\n]*$")
WRAPPER_DECL_RE = re.compile(
    r"(?m)^functions:.*\bClientSgState/1\b"
)


def code_mask(text: str) -> list[bool]:
    """Mark source-code characters, excluding comments and quoted constants."""
    mask = [True] * len(text)
    index = 0
    state = "code"

    while index < len(text):
        if state == "code":
            if text.startswith("//", index):
                mask[index:index + 2] = [False, False]
                index += 2
                state = "line-comment"
            elif text.startswith("/*", index):
                mask[index:index + 2] = [False, False]
                index += 2
                state = "block-comment"
            elif text[index] == "'":
                mask[index] = False
                index += 1
                state = "quoted"
            else:
                index += 1
        elif state == "line-comment":
            mask[index] = False
            if text[index] == "\n":
                state = "code"
            index += 1
        elif state == "block-comment":
            mask[index] = False
            if text.startswith("*/", index):
                if index + 1 < len(text):
                    mask[index + 1] = False
                index += 2
                state = "code"
            else:
                index += 1
        elif state == "quoted":
            mask[index] = False
            if text[index] == "'":
                state = "code"
            index += 1

    return mask


def argument_ranges(
    text: str,
    start: int,
    end: int,
) -> list[tuple[int, int]]:
    """Return top-level comma-separated argument ranges."""
    ranges: list[tuple[int, int]] = []
    arg_start = start
    paren = angle = brace = square = 0
    quoted = False
    index = start

    while index < end:
        char = text[index]
        if char == "'":
            quoted = not quoted
        elif not quoted:
            if char == "(":
                paren += 1
            elif char == ")":
                paren -= 1
            elif char == "<":
                angle += 1
            elif char == ">":
                angle -= 1
            elif char == "{":
                brace += 1
            elif char == "}":
                brace -= 1
            elif char == "[":
                square += 1
            elif char == "]":
                square -= 1
            elif (
                char == ","
                and paren == angle == brace == square == 0
            ):
                ranges.append((arg_start, index))
                arg_start = index + 1
        index += 1

    ranges.append((arg_start, end))
    return ranges


def closing_parenthesis(text: str, opening: int) -> int:
    depth = 1
    quoted = False
    index = opening + 1

    while index < len(text):
        char = text[index]
        if char == "'":
            quoted = not quoted
        elif not quoted:
            if char == "(":
                depth += 1
            elif char == ")":
                depth -= 1
                if depth == 0:
                    return index
        index += 1

    raise ValueError(f"unclosed fact call at offset {opening}")


def inspect_client_facts(text: str) -> tuple[int, dict[str, int], list[str]]:
    mask = code_mask(text)
    count = 0
    by_name: collections.Counter[str] = collections.Counter()
    invalid: list[str] = []

    for match in FACT_RE.finditer(text):
        if not mask[match.start()]:
            continue

        opening = text.find("(", match.start(), match.end() + 1)
        closing = closing_parenthesis(text, opening)
        ranges = argument_ranges(text, opening + 1, closing)

        if len(ranges) < 9:
            invalid.append(
                f"{match.group(1)} has only {len(ranges)} arguments"
            )
            continue

        arg_start, arg_end = ranges[8]
        argument = text[arg_start:arg_end].strip()
        if not (
            argument.startswith("ClientSgState(")
            and argument.endswith(")")
        ):
            invalid.append(
                f"{match.group(1)} ninth argument is not wrapped: "
                f"{argument[:120]}"
            )

        count += 1
        by_name[match.group(1)] += 1

    return count, dict(sorted(by_name.items())), invalid


def normalize(text: str) -> tuple[str, dict[str, object]]:
    original_sha = hashlib.sha256(text.encode()).hexdigest()

    if not WRAPPER_DECL_RE.search(text):
        declaration = FUNCTION_RE.search(text)
        if declaration is None:
            raise ValueError("functions declaration not found")

        replacement = declaration.group(0).rstrip() + ", ClientSgState/1"
        text = (
            text[:declaration.start()]
            + replacement
            + text[declaration.end():]
        )
        declaration_added = True
    else:
        declaration_added = False

    mask = code_mask(text)
    replacements: list[tuple[int, int, str]] = []
    by_name: collections.Counter[str] = collections.Counter()

    for match in FACT_RE.finditer(text):
        if not mask[match.start()]:
            continue

        opening = text.find("(", match.start(), match.end() + 1)
        closing = closing_parenthesis(text, opening)
        ranges = argument_ranges(text, opening + 1, closing)

        if len(ranges) < 9:
            raise ValueError(
                f"{match.group(1)} has only {len(ranges)} arguments"
            )

        arg_start, arg_end = ranges[8]
        raw = text[arg_start:arg_end]
        argument = raw.strip()

        if argument.startswith("ClientSgState("):
            continue

        leading = raw[:len(raw) - len(raw.lstrip())]
        trailing = raw[len(raw.rstrip()):]
        wrapped = (
            leading
            + "ClientSgState("
            + argument
            + ")"
            + trailing
        )
        replacements.append((arg_start, arg_end, wrapped))
        by_name[match.group(1)] += 1

    for start, end, replacement in sorted(
        replacements,
        reverse=True,
    ):
        text = text[:start] + replacement + text[end:]

    total, final_by_name, invalid = inspect_client_facts(text)
    if invalid:
        raise ValueError("; ".join(invalid))

    if total != 26:
        raise ValueError(
            f"expected 26 client-state fact occurrences; found {total}"
        )

    if text.count("ClientSgState/1") != 1:
        raise ValueError("wrapper function declaration count is not one")

    report: dict[str, object] = {
        "normalization": "PASS",
        "representation_map": "sg <-> ClientSgState(sg)",
        "function_declaration_added": declaration_added,
        "transformed_occurrences": len(replacements),
        "transformed_by_fact": dict(sorted(by_name.items())),
        "final_occurrences": total,
        "final_by_fact": final_by_name,
        "input_sha256": original_sha,
        "output_sha256": hashlib.sha256(text.encode()).hexdigest(),
    }
    return text, report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--audit", required=True)
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)
    audit_path = Path(args.audit)

    normalized, report = normalize(
        input_path.read_text(encoding="utf-8")
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(normalized, encoding="utf-8")
    audit_path.write_text(
        json.dumps(report, indent=2) + "\n",
        encoding="utf-8",
    )

    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
