#!/usr/bin/env python3
"""Preflight or run R1–R4 on four separate KEMTLS edits and one baseline."""
import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COMMIT = "627744491482c497f853f69681dc67135ffa5e30"
TOOL_HASH = "bbeb61a82a274d42933339a477cdd54a507ac496b1685a510933e40a95532c21"
REFERENCE_HASH = "5587a522780c209e8a4d12518c071b52a735afb81c1bb8dbf6d59fa18886ea1d"
# Digest of sorted '<hex SHA-256>  <path>\n' rows for the 48 auditable files.
# Inputs were derived from the archived P2-K baseline and the four fixed Day 3
# patches. No expected post-patch audit decision is encoded in these digests.
MANIFESTS = {
    "baseline": "e4e576d7308249630412d811e009959a24e2059242267d6787ef3a0cb085cac9",
    "client_flat": "e4c2b7aa49393cab4d56bb28b831f655741aecd9433ffda68449840025751617",
    "client_structured": "20682dcae2564343b14ff6106ce4c4813265e4cce41d5020160abf2c038ee43a",
    "server_flat": "7b6acb7faa678bec13fb5ddb26ebe453b8aee2eae288ad3ed5c1501894636ffe",
    "server_structured": "cccb2189144b62e9f7430a362c8351db761a023972b3570836afa5778f8774c7",
}
RULES = ("R1", "R2", "R3", "R4")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def snapshot(base, name):
    src = base / name / "src" / "kemtls"
    if not src.is_dir() or any(p.is_symlink() for p in (base / name, src.parent, src)):
        raise ValueError(f"{name}: require a regular source directory at {src}")
    data = {}
    for path in src.rglob("*"):
        if path.is_symlink():
            raise ValueError(f"{name}: symbolic link in source tree {path}")
        if path.name.endswith((".m4", ".m4i", ".spthy")) and path.is_file():
            data[path.relative_to(src).as_posix()] = path.read_bytes()
    manifest = "".join(f"{sha(data[p])}  {p}\n" for p in sorted(data)).encode()
    if len(data) != 48 or sha(manifest) != MANIFESTS[name]:
        raise ValueError(f"{name}: found {len(data)} sources, digest {sha(manifest)}. "
                         "Restore the exact tree, avoiding generated inputs and line-ending changes.")
    return data, manifest


def differences(reference, candidate):
    if set(reference) != set(candidate):
        raise ValueError("The two file lists differ")
    return [(path, rule, int(reference[path][rule]), int(candidate[path][rule]))
            for path in sorted(reference) for rule in RULES
            if reference[path][rule] != candidate[path][rule]]


def validate_report(report, paths):
    rows = report["files"]
    by_path = {r["path"]: r for r in rows}
    if (report["n_files"] != 48 or len(rows) != 48 or set(by_path) != set(paths)
            or report["tool_sha256"] != TOOL_HASH or report["excluded_dirs"]):
        raise ValueError("Unexpected file list or classifier")
    for row in rows:
        if any(type(row[r]) is not bool for r in (*RULES, "any")):
            raise ValueError("Non-Boolean decision")
        if row["any"] != any(row[r] for r in RULES):
            raise ValueError("Inconsistent any mark")
    if report["totals"] != {r: sum(x[r] for x in rows) for r in (*RULES, "any")}:
        raise ValueError("Reported counts differ from per-file decisions")
    return by_path


def run(snapshots, tool_bytes, reference_bytes, dest):
    summary = ["variant\tfiles\tR1\tR2\tR3\tR4\tany\tdecisions\tchanged_decisions_vs_baseline"]
    delta = ["variant\tpath\trule\tbaseline\tvariant_mark"]
    report = {"baseline_commit": COMMIT, "tool_sha256": sha(tool_bytes),
              "reference_tsv_sha256": sha(reference_bytes),
              "driver_sha256": sha(Path(__file__).read_bytes()), "trees": {}}
    with tempfile.TemporaryDirectory() as working:
        tmp = Path(working)
        tool = tmp / "audit_tool.py"
        tool.write_bytes(tool_bytes)
        results = tmp / "outputs"
        results.mkdir()
        reference = None
        for name, (data, manifest) in snapshots.items():
            src = tmp / name / "src" / "kemtls"
            for rel, contents in data.items():
                p = src / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(contents)
            (results / (name + ".sha256")).write_bytes(manifest)
            js = results / (name + ".json")
            tsv = results / (name + ".tsv")
            subprocess.run([sys.executable, "-I", "-B", str(tool), str(src),
                            "--json", str(js), "--tsv", str(tsv)],
                           check=True, stdout=subprocess.DEVNULL)
            output = json.loads(js.read_text(encoding="utf-8"))
            rows = validate_report(output, data)
            if name == "baseline":
                if tsv.read_bytes() != reference_bytes:
                    raise ValueError("Recomputed baseline differs from the archived baseline TSV")
                reference = rows
            if reference is None:
                raise ValueError("Baseline must be audited first")
            changes = differences(reference, rows)
            for row in changes:
                delta.append("\t".join(map(str, (name, *row))))
            counts = [output["totals"][r] for r in (*RULES, "any")]
            summary.append("\t".join(map(str, (name, len(rows), *counts,
                                                 len(rows)*len(RULES), len(changes)))))
            report["trees"][name] = {"source_manifest_sha256": sha(manifest),
                                    "audit_json_sha256": sha(js.read_bytes()),
                                    "audit_tsv_sha256": sha(tsv.read_bytes()),
                                    "changes_vs_baseline": len(changes)}
        report["comparisons"] = 4 * 48 * 4
        report["changed_decisions"] = len(delta) - 1
        (results / "summary.tsv").write_text("\n".join(summary)+"\n", encoding="utf-8")
        (results / "changes.tsv").write_text("\n".join(delta)+"\n", encoding="utf-8")
        (results / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True)
                                             + "\n", encoding="utf-8")
        files = sorted(results.iterdir())
        dest.mkdir(parents=True, exist_ok=False)
        for file in files:
            (dest / file.name).write_bytes(file.read_bytes())
        with (dest / "SHA256SUMS").open("x", encoding="utf-8") as sums:
            for file in files:
                sums.write(f"{sha(file.read_bytes())}  {file.name}\n")
    print("\n".join(summary))
    print(f"Changed decisions across four comparisons: {len(delta)-1} / 768")
    print("Inspect changes.tsv and report.json in", dest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="Repository root")
    parser.add_argument("--variants", type=Path, help="Default ROOT/work/variants")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--preflight", action="store_true", help="Check inputs only")
    action.add_argument("--out", type=Path, help="Run audits and create a new result directory")
    args = parser.parse_args()
    try:
        base = args.variants or args.root / "work" / "variants"
        if args.out and (args.out.exists() or args.out.is_symlink()):
            raise ValueError(f"{args.out} already exists. Choose a new directory.")
        tool = (args.root / "scripts" / "audit_tool.py").read_bytes()
        ref = (args.root / "measurements" / "audit" / "kemtls_r1r4.tsv").read_bytes()
        if sha(tool) != TOOL_HASH or sha(ref) != REFERENCE_HASH:
            raise ValueError("Expected the frozen audit_tool.py and baseline TSV")
        snapshots = {name: snapshot(base, name) for name in MANIFESTS}
        if args.preflight:
            print("Preflight complete. Validated five inputs of 48 sources each. No audit run.")
            return
        run(snapshots, tool, ref, args.out)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
