#!/usr/bin/env python3
"""TAMF FAC A2/A3. Prepare pinned theories, inspect, then run serially on Linux."""
from __future__ import annotations
import argparse
import csv
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
PIN = json.loads((HERE / "pins.json").read_text())
PAIRS = {"core": ["baseline", "structured"], "flat": ["client_flat", "server_flat"],
         "single": ["client_structured", "server_structured"]}
PAPER = {"secret_session_keys": 108, "mutual_entity_authentication": 103,
         "injective_mutual_entity_authentication": 110, "session_key_agreement": 97}
ENV = {k: v for k, v in os.environ.items() if k not in ("M4PATH", "GHCRTS")}
ENV["LC_ALL"] = "C.UTF-8"
RESULTS = ["outcome", "review", "seconds", "returncode", "rss_kib", "record"]

def require(ok, why):
    if not ok:
        raise ValueError(why)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def digest(file):
    h = hashlib.sha256()
    with file.open("rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()

def dump(path, data):
    with path.open("x", encoding="utf8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")

def tsv(path, rows):
    with path.open("x", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, rows[0].keys(), dialect="excel-tab", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

def read_lemmas(text):
    # The grammar below is restricted to the pinned m4 expansions.
    body = re.sub(r"/\*.*?\*/|//[^\n]*", " ", text, flags=re.S)
    names = []
    deps = []
    for m in re.finditer(r"^\s*lemma\s+(\w+)\s*(?:\[([^\]]*)\])?\s*:\s*(exists-trace|all-traces)?", body, re.M):
        name, attr, quant = m.groups()
        attr = attr or ""
        flags = {s.strip() for s in attr.split(",")}
        require(name not in names, f"duplicate lemma {name}")
        names.append(name)
        hidden = set(re.findall(r"\bhide_lemma\s*=\s*(\w+)", attr))
        settings = re.search(r"\bheuristic\s*=\s*(\w+)", attr)
        sources, reuse = "sources" in flags, "reuse" in flags
        require(not (sources and reuse), f"unexpected overlapping annotations: {name}")
        yield {"position": len(names), "lemma": name, "quantifier": quant or "all-traces",
               "annotation_heuristic": settings[1] if settings else "",
               "sources": sources, "reuse": reuse,
               "earlier_reuse": [] if sources else [d for d in deps if d not in hidden]}
        if reuse:
            deps.append(name)

def expand(root, section, name, flags):
    cmd = ["m4", "-E", "-Q", *flags, "-I", "../", "-I../model", "-I", ".", name]
    p = subprocess.run(cmd, cwd=root / section, env=ENV, capture_output=True, timeout=30)
    require(not p.returncode and not p.stderr, f"{cmd}: {p.stderr[:600]!r}")
    data = re.sub(rb"\n{3,}", b"\n\n", p.stdout)
    if section == "lemmas":
        data = data.replace(b"prev_", b"p_")
    return data, cmd

def stage(src, dst, variant):
    # Only these inspected, hash-pinned m4 inputs reach the preprocessor.
    for rel, wanted in {**PIN["m4_sha256"], **PIN["changed"][variant]}.items():
        data = (src / variant / "src/kemtls" / rel).read_bytes()
        require(sha(data) == wanted, f"m4 hash mismatch: {variant}/{rel}")
        out = dst / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)

def theory(plan, rel, data, cmd, meta):
    path = plan / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as f:
        f.write(data)
    meta[rel] = {"sha256": sha(data), "command": cmd}
    return list(read_lemmas(data.decode("utf8")))

def mkjob(group, variant, rel, h, lemma):
    return {"group": group, "variant": variant, "theory": rel, "sha256": h,
            "lemma": lemma["lemma"], "quantifier": lemma["quantifier"],
            "position": lemma["position"], "annotation_heuristic": lemma["annotation_heuristic"],
            "prior_reuse_count": len(lemma["earlier_reuse"]), "heuristic_cli": "S" if group == "A2" else "none"}

def build(plan, variants):
    plan.mkdir(parents=True, exist_ok=False)
    meta, tests, inv = {}, {}, {}
    for variant in PIN["changed"]:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            stage(variants, root, variant)
            tests[variant] = {}
            for target in PIN["rules"] + ["sanity-check"]:
                flags = ["-DBASIC", "-DPDK"]
                if target == "sanity-check":
                    name, expected = "sanity-check.m4", PIN["sanity"]
                else:
                    name, expected = "reachability.m4", ["exists_" + target]
                    flags += ["-D", "RULE=" + target]
                rel = f"theories/{variant}/{target}.spthy"
                data, cmd = expand(root, "tests", name, flags)
                lemmas = theory(plan, rel, data, cmd, meta)
                require([l["lemma"] for l in lemmas] == expected and
                        all(l["quantifier"] == "exists-trace" for l in lemmas), rel)
                for l in lemmas:
                    tests[variant][l["lemma"]] = mkjob("A2", variant, rel, sha(data), l)
            if variant in PIN["security_sha256"]:
                data, cmd = expand(root, "lemmas", "all.m4", ["-DPDK", "-DBASIC"])
                require(sha(data) == PIN["security_sha256"][variant],
                        f"all.m4 expansion differs from M-A1: {variant} {sha(data)}")
                rel = f"theories/{variant}/all.spthy"
                inv[variant] = theory(plan, rel, data, cmd, meta)
    require(inv["baseline"] == inv["structured"], "different lemma headers")
    # Four annotations refer to three scripts, relative to all.spthy.
    oracles = plan / "theories/structured/oracles"
    oracles.mkdir()
    for name, h in PIN["oracle_sha256"].items():
        b = (variants / "structured/src/kemtls/lemmas/oracles" / name).read_bytes()
        require(sha(b) == h, f"unexpected oracle {name}")
        (oracles / name).write_bytes(b)
        (oracles / name).chmod(0o700)
    require(all(len(t) == 47 for t in tests.values()), "unexpected reachability count")
    ordered = ["exists_C3b", "exists_S3fin", "exists_C3_cert"]
    ordered += [x for x in tests["baseline"] if x not in ordered]
    jobs = [tests[v][n] for pair in PAIRS.values() for n in ordered for v in pair]
    targets = inv["structured"]
    require(len(targets) == 145 and sum(l["sources"] for l in targets) == 18 and
            sum(l["reuse"] for l in targets) == 112, "unexpected A3 counts")
    require({l["lemma"]: len(l["earlier_reuse"]) for l in targets if l["lemma"] in PAPER}
            == PAPER, "unexpected dependencies")
    for group in ("sources", "reuse"):
        jobs.extend(mkjob(group, "structured", "theories/structured/all.spthy",
                          PIN["security_sha256"]["structured"], l) for l in targets if l[group])
    for i, row in enumerate(jobs, 1):
        row["id"] = f"J{i:04d}"
    dump(plan / "theories.json", meta)
    dump(plan / "inventory.json", targets)
    dump(plan / "plan.json", jobs)
    tsv(plan / "plan.tsv", jobs)
    fp = digest(plan / "plan.json")
    require(fp == PIN["plan_sha256"], "unexpected plan hash")
    print(f"A2 = 282 (6 × 47), sources = 18, reuse = 112. No proof started.\nplan SHA-256 {fp}")

def load(plan):
    require(digest(plan / "plan.json") == PIN["plan_sha256"], "plan.json has changed")
    return json.loads((plan / "plan.json").read_text())

def subset(jobs, args):
    require(args.group == "A2" or args.pair == "core", "A3 uses structured only")
    variants = PAIRS[args.pair]
    rows = [j for j in jobs if j["group"] == args.group and j["variant"] in variants]
    a, b = args.start - 1, args.start - 1 + args.count if args.count is not None else len(rows)
    require(0 <= a < b <= len(rows), f"invalid range, {len(rows)} rows available")
    return rows[a:b]

def command(tamarin, src, row):
    # In Tamarin 1.12.0 a command-line --heuristic overrides every lemma annotation.
    # A3 passes none, so each lemma keeps its own ranking and oracle, as upstream does.
    ranking = [] if row["heuristic_cli"] == "none" else ["--heuristic=" + row["heuristic_cli"]]
    return [tamarin, "--prove=" + row["lemma"], *ranking,
            "--derivcheck-timeout=30", str(src), "+RTS", "-N1", "-M40G", "-c20", "-RTS"]

def classify(row, stdout, stderr, code, expired):
    if expired:
        return "TIMEOUT", "outer_timeout"
    if code == 251 and re.search(r"heap (?:exhausted|overflow)", stderr, re.I):
        return "HEAP_LIMIT", "heap"
    if code != 0:
        return "ERROR", "nonzero_exit"
    parts = stdout.split("summary of summaries:")
    if len(parts) != 2:
        return "ERROR", "missing_or_duplicate_summary"
    pattern = (r"^\s*" + re.escape(row["lemma"]) + r"\s+\(" + re.escape(row["quantifier"])
               + r"\):\s*(verified|falsified|analysis incomplete)\b[^\n]*\(\d+ steps?\)\s*$")
    matches = re.findall(pattern, parts[-1], re.M)
    if len(matches) != 1 or matches[0] == "analysis incomplete":
        return "ERROR", "missing_duplicate_or_incomplete"
    review = ""
    if re.search(r"wellformedness checks? failed", stdout, re.I):
        review = "wellformedness"
        if ("Derivation checks timed out." in stdout and
                "1 wellformedness check failed!" in parts[-1]):
            review = "derivcheck_timeout"
    return matches[0].upper(), review

def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()

def host(tamarin):
    out = {"started_utc": now(), "system": platform.platform(), "cpu_count": os.cpu_count(),
           "tamarin_path": tamarin, "tamarin_sha256": digest(Path(tamarin))}
    for file, field in [("/proc/cpuinfo", "model name"), ("/proc/meminfo", "MemTotal"),
                        ("/etc/os-release", "PRETTY_NAME")]:
        out[field] = next((s for s in Path(file).read_text().splitlines() if s.startswith(field)), "")
    for name, exe in (("tamarin", tamarin), ("maude", "maude"), ("time", "/usr/bin/time")):
        r = subprocess.run([exe, "-V" if name=="tamarin" else "--version"], capture_output=True, text=True, env=ENV, timeout=40)
        require(not r.returncode, f"{name} --version failed")
        out[name] = (r.stdout + r.stderr).strip()
    require(re.search(r"\b1\.12\.0\b", out["tamarin"]), "expected Tamarin 1.12.0")
    require(re.search(r"\b3\.5\.1\b", out["maude"]), "expected Maude 3.5.1")
    return out

def stop(p):
    try:
        os.killpg(p.pid, signal.SIGTERM)
        time.sleep(1)
        os.killpg(p.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    p.wait()

def run_job(d, row, cmd, timeout):
    d.mkdir()
    full = ["/usr/bin/time", "-v", "-o", str(d / "time.txt"), *cmd]
    cwd = Path(cmd[cmd.index("+RTS") - 1]).parent
    if row["group"] != "A2":
        for name, h in PIN["oracle_sha256"].items():
            path = cwd / "oracles" / name
            require(not path.is_symlink() and digest(path) == h and os.access(path, os.X_OK),
                    f"oracle missing, changed or not executable: {name}")
    stamp = dict(row, command=full, cwd=str(cwd), timeout_s=timeout, start_utc=now())
    dump(d / "command.json", stamp)
    t0 = time.monotonic()
    expired = False
    with (d / "stdout").open("xb") as o, (d / "stderr").open("xb") as e:
        p = subprocess.Popen(full, env=ENV, stdout=o, stderr=e, start_new_session=True, cwd=cwd)
        try:
            p.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            expired = True
            stop(p)
        except BaseException:
            stop(p)
            raise
    elapsed = round(time.monotonic()-t0, 3)
    out = (d / "stdout").read_text(errors="replace")
    err = (d / "stderr").read_text(errors="replace")
    outcome, review = classify(row, out, err, p.returncode, expired)
    if outcome in ("VERIFIED", "FALSIFIED"):
        if "Tamarin version 1.12.0" not in out or "Maude version 3.5.1" not in out:
            review = "version_mismatch"
    tm = (d / "time.txt").read_text(errors="replace") if (d / "time.txt").exists() else ""
    rss = re.search(r"Maximum resident set size \(kbytes\):\s*(\d+)", tm)
    if not rss and not expired:
        review = "missing_time"
    result = dict(row, outcome=outcome, review=review, seconds=elapsed,
                  returncode=p.returncode, rss_kib=rss[1] if rss else "", record=d.name)
    dump(d / "record.json", {"result": result, "end_utc": now(), "evidence":
                            {f.name: digest(f) for f in d.iterdir() if f.is_file()}})
    return result

def launch(args):
    plan = args.plan.resolve()
    rows = subset(load(plan), args)
    require(args.seconds > 0, "positive time limit required")
    executable = args.tamarin
    if args.execute:
        executable = shutil.which(executable)
        require(executable, "Tamarin executable not found")
        executable = str(Path(executable).absolute())
    todo = []
    for r in rows:
        src = plan / r["theory"]
        require(digest(src) == r["sha256"], f"changed theory {src}")
        cmd = command(executable, src, r)
        todo.append((r, cmd))
        if not args.execute:
            print(r["id"], shlex.join(cmd))
    print(f"{len(rows)} jobs, {args.seconds} s per job, 40 GiB heap. "
          f"Upper budget {len(rows)*args.seconds/3600:.2f} h, plus overhead.", flush=True)
    if not args.execute:
        print("Dry run. No process started.")
        return 0
    require(args.out, "--out is required for --execute")
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    dump(out / "host.json", host(executable))
    tsv(out / "selected.tsv", rows)
    signal.signal(signal.SIGTERM, lambda *unused: sys.exit(143))
    with (out / "summary.tsv").open("x", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, [*rows[0], *RESULTS], dialect="excel-tab", lineterminator="\n")
        writer.writeheader()
        for idx, (r, cmd) in enumerate(todo, 1):
            require(digest(plan / r["theory"]) == r["sha256"], "theory changed during run")
            print(f"{idx}/{len(rows)}", r["id"], r["variant"], r["lemma"], flush=True)
            result = run_job(out / r["id"], r, cmd, args.seconds)
            writer.writerow(result)
            f.flush()
            print(result["outcome"], result["review"], result["seconds"], flush=True)
            if result["outcome"] == "ERROR" or result["review"] in (
                "wellformedness", "version_mismatch", "missing_time"):
                print("Review the diagnostic before continuing.", file=sys.stderr)
                return 2
    return 0

def collect(args):
    jobs = load(args.plan)
    seen, by_id = {}, {j["id"]: j for j in jobs}
    for root in args.runs:
        records = sorted(root.glob("J*/record.json"))
        require(records, f"no completed record in {root}")
        for path in records:
            data = json.loads(path.read_text())
            result = data["result"]
            jid = result["id"]
            require(jid in by_id and jid == path.parent.name, f"unknown row {jid}")
            require(jid not in seen, f"{jid} occurs more than once. Keep retries separate.")
            require(all(result[k] == v for k, v in by_id[jid].items()), f"row mismatch {jid}")
            require({"command.json", "stdout", "stderr"} <= set(data["evidence"]), "missing evidence")
            for name, h in data["evidence"].items():
                require(name in ("command.json", "stdout", "stderr", "time.txt"), "unknown log file")
                require(digest(path.parent / name) == h, f"changed evidence {path.parent/name}")
            seen[jid] = {k: result[k] for k in RESULTS}
            seen[jid]["record"] = str(root.name + "/" + jid)
            seen[jid]["timeout_s"] = json.loads((path.parent/"command.json").read_text())["timeout_s"]
    output = []
    for row in jobs:
        blank = {k: "" for k in RESULTS + ["timeout_s"]}
        blank["outcome"] = "NO_RECORD"
        output.append({**row, **seen.get(row["id"], blank)})
    tsv(args.out, output)
    from collections import Counter
    for group in ("A2", "sources", "reuse"):
        print(group, dict(Counter(r["outcome"] for r in output if r["group"] == group)))
    print("Rows requiring interpretation:", sum(bool(r["review"]) for r in output))
    # Syntactic references are not proof-dependency traces. Require the entire
    # transitive prefix, not just the immediate names, before marking it covered.
    theory_path = args.plan / "theories/structured/all.spthy"
    require(digest(theory_path) == PIN["security_sha256"]["structured"], "changed theory")
    theory = list(read_lemmas(theory_path.read_text()))
    confirmed = {r["lemma"] for r in output if r["group"] != "A2" and
                 r["outcome"] == "VERIFIED" and not r["review"]}
    prefix = set()
    for l in theory:
        deps = set(l["earlier_reuse"])
        if l["lemma"] in PAPER:
            print(l["lemma"], "direct prior reuse", len(deps),
                  "with a verified, warning-free prefix", len(deps & prefix))
        if l["reuse"] and l["lemma"] in confirmed and deps <= prefix:
            prefix.add(l["lemma"])
    print("Warning-free sources:", sum(l["sources"] and l["lemma"] in confirmed for l in theory),
          "of 18. Review every warning separately.")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sp = parser.add_subparsers(dest="action", required=True)
    prep = sp.add_parser("prepare")
    prep.add_argument("--variants", type=Path, required=True)
    prep.add_argument("--out", type=Path, required=True)
    run = sp.add_parser("run")
    run.add_argument("--plan", type=Path, required=True)
    run.add_argument("--group", required=True, choices=["A2", "sources", "reuse"])
    run.add_argument("--pair", default="core", choices=list(PAIRS))
    run.add_argument("--start", type=int, default=1)
    run.add_argument("--count", type=int)
    run.add_argument("--seconds", type=int, default=600)
    run.add_argument("--tamarin", default="tamarin-prover")
    run.add_argument("--out", type=Path)
    mode = run.add_mutually_exclusive_group()
    mode.add_argument("--execute", action="store_true")
    mode.add_argument("--dry-run", action="store_true")
    res = sp.add_parser("collect")
    res.add_argument("--plan", type=Path, required=True)
    res.add_argument("--runs", type=Path, nargs="+", required=True)
    res.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.action == "prepare":
        build(args.out, args.variants)
    elif args.action == "collect":
        collect(args)
    else:
        return launch(args)
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, KeyError, subprocess.SubprocessError) as exc:
        sys.exit(f"STOP: {exc}")
