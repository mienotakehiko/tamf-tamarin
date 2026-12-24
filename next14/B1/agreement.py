#!/usr/bin/env python3
"""Validate a frozen KEMTLS label sheet and compare it with two earlier sources."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
from fractions import Fraction

RULES = ("R1", "R2", "R3", "R4")
CENSUS = "cc91ba516f8bc0dcd6b6a8baad252f5aa1c4b7b40c7b734209113ec0fea57851"
COMMIT = "627744491482c497f853f69681dc67135ffa5e30"
HEADERS = {
    "reviewer": ["path", *RULES],
    "historical": ["path", *(r + "_human" for r in RULES)],
    "audit": ["path", "subsystem", *RULES, "any"],
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_table(data, kind):
    reader = csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""),
                        delimiter="," if kind == "historical" else "\t", strict=True)
    if next(reader, None) != HEADERS[kind]:
        raise ValueError(f"{kind}: expected columns {HEADERS[kind]}")
    table = {}
    encoding = {"Yes": 1, "No": 0} if kind == "historical" else {"1": 1, "0": 0}
    for row in reader:
        if len(row) != len(HEADERS[kind]):
            raise ValueError(f"{kind}: wrong field count at line {reader.line_num}")
        name = row[0]
        if name in table:
            raise ValueError(f"{kind}: duplicate path {name}")
        labels = row[2:6] if kind == "audit" else row[1:]
        for rule, value in zip(RULES, labels):
            if value not in encoding:
                raise ValueError(f"{kind}: missing or invalid {rule} for {name}")
        table[name] = tuple(encoding[v] for v in labels)
        if kind == "audit" and row[6] != str(int(any(table[name]))):
            raise ValueError(f"{kind}: inconsistent any mark for {name}")
    paths = ("\n".join(sorted(table)) + "\n").encode()
    if len(table) != 48 or digest(paths) != CENSUS:
        raise ValueError(f"{kind}: 48 unique paths from the frozen census are required")
    return table


def compare(a, b):
    if set(a) != set(b) or len(a) != 48:
        raise ValueError("Both tables must contain the same 48 files")
    details, disagreements, kappas = {}, [], []
    for i, rule in enumerate(RULES):
        cells = {"00": 0, "01": 0, "10": 0, "11": 0}
        for path in sorted(a):
            x, y = a[path][i], b[path][i]
            cells[f"{x}{y}"] += 1
            if x != y:
                disagreements.append({"path": path, "rule": rule, "left": x, "right": y})
        n = sum(cells.values())
        agree = cells["00"] + cells["11"]
        left_one, right_one = cells["10"] + cells["11"], cells["01"] + cells["11"]
        expected = left_one * right_one + (n - left_one) * (n - right_one)
        denominator = n * n - expected
        k = Fraction(n * agree - expected, denominator) if denominator else None
        if k is not None:
            kappas.append(k)
        details[rule] = {"pairs": n, "counts_left_right": cells, "agreed": agree,
                         "agreement": agree / n, "kappa": None if k is None else float(k)}
    total = sum(v["pairs"] for v in details.values())
    agreed = total - len(disagreements)
    return {"decisions": total, "agreed": agreed, "agreement": agreed / total,
            "per_rule": details, "disagreements": disagreements,
            "macro_kappa": float(sum(kappas) / 4) if len(kappas) == 4 else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reviewer", required=True, type=Path, help="Filled reviewer.tsv")
    parser.add_argument("--historical", type=Path, help="Historical v2 labels.csv")
    parser.add_argument("--audit", type=Path, help="Restored kemtls_r1r4.tsv")
    parser.add_argument("--out", type=Path, required=True, help="New JSON file, never overwritten")
    args = parser.parse_args()
    if (args.historical is None) != (args.audit is None):
        parser.error("Supply both --historical and --audit, or omit both for validation only")
    names = ["reviewer"] if args.audit is None else ["reviewer", "historical", "audit"]
    try:
        inputs = {k: getattr(args, k) for k in names}
        if len({p.resolve() for p in inputs.values()}) != len(names):
            raise ValueError("Each source must be a separate file")
        data = {k: p.read_bytes() for k, p in inputs.items()}
        tables = {k: read_table(d, k) for k, d in data.items()}
        report = {"commit": COMMIT, "files": 48, "decisions_per_input": 192,
                  "mode": "compare" if args.audit else "validate_only",
                  "input_sha256": {k: digest(d) for k, d in data.items()},
                  "script_sha256": digest(Path(__file__).read_bytes()),
                  "notes": ["The historical labels were source-assisted.",
                            "An undefined kappa or macro kappa is reported as null.",
                            "Agreement alone cannot establish independence."],
                  "comparisons": {}}
        for i, left in enumerate(names):
            for right in names[i+1:]:
                report["comparisons"][left + "_vs_" + right] = compare(tables[left], tables[right])
        with args.out.open("x", encoding="utf-8") as stream:
            json.dump(report, stream, indent=2, sort_keys=True, allow_nan=False)
            stream.write("\n")
        print("Validated 48 files and 192 decisions per source.", args.out)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
