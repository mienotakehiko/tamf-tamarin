#!/usr/bin/env python3
"""FAC B3. Print the 22 planned repeats unless an action is explicitly selected."""
import argparse
import csv
import datetime
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shlex
import shutil
import signal
import statistics
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
HASHES = {
    "baseline": "3df69c018ed1abd16f17f0a89489ad3a6e41414acaf4f4d5bd3cbd1e345e0cff",
    "structured": "686a379c93a14356c5110f090135965450fd9c2516426fd8a6950c21ab1888ec",
    "tls_baseline": "af501962709deeabea2c563ac9726f6c0eaeaa1fc98c7c17cd5f043db9376b25",
    "tls_structured": "c4dcf7b1d6d6410420d8a74e3ec19c1f03755c4c75ccdf7a5a33517268bf1f2e",
    "A_raw": "36df99c9f789af730b61b2d3ae4c9b12cf3a918fd808454dd7a5767040df515a",
    "C_state_carrier": "2cd6fb98e5cb9d3508ee4e4fd6d91432bbae6a1f662327ecfc214233d14f36b4",
}
REF = HERE / "rep1_reference.tsv"
REF_SHA = "061c0154c8221a963f82086985b438855b462c87efb97ba217b6728ac06713fe"
ENV = {k: v for k, v in os.environ.items() if k not in ("GHCRTS", "M4PATH")}
ENV["LC_ALL"] = "C"
METRICS = ("wall_s", "peak_rss_gib", "max_observed_live_gib", "max_oldest_gen_live_gib",
           "captured_gc_elapsed_pct")
WARNINGS = ("derivcheck_timeout_message", "wellformedness_warning", "open_chain_warning")
MEASURES = ("outcome", "rc", *METRICS, "gc_events", "oldest_generation", *WARNINGS)
TIME = "/usr/bin/time"
DIFF = "Observational_equivalence"


def require(ok, error):
    if not ok:
        raise ValueError(error)


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def save_json(path, obj):
    with path.open("x", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
        f.write("\n")


def write_tsv(path, rows, keys):
    with path.open("x", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys, delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def plan():
    jobs = []
    for rep in (2, 3):
        def add(group, cell, experiment, model, lemma, heuristic, budget):
            jobs.append(dict(job=f"{cell}_r{rep}", cell=cell, group=group, rep=rep,
                             experiment=experiment, model=model, model_sha256=HASHES[model],
                             lemma=lemma, heuristic=heuristic, budget_s=budget))
        for cell, model, ranking in [("A_small_s", "A_raw", "s"),
                                     ("C_small_s", "C_state_carrier", "s"),
                                     ("C_capital_C", "C_state_carrier", "C")]:
            add("P2-G", "P2G_" + cell, "P2-G", model, DIFF, ranking, 300)
        for group, exp, lemma, budget in [
                ("IMEA", "P2-K", "injective_mutual_entity_authentication", 14400),
                ("SKA", "P2-K", "session_key_agreement", 14400),
                ("P2-T", "P2-T", "mutual_entity_authentication", 21600),
                ("M-A1", "M-A1", "mutual_entity_authentication", 21600)]:
            order = ("baseline", "structured") if rep == 2 else ("structured", "baseline")
            for variant in order:
                model = ("tls_" if group == "P2-T" else "") + variant
                add(group, group + "_" + variant, exp, model, lemma, "s", budget)
    return jobs


def model_path(root, job):
    folder = ("measurements/ablation/historical_models" if job["group"] == "P2-G"
              else "work/variants/generated")
    return root / folder / (job["model"] + ".spthy")


def command(job, theory, folder, tamarin):
    gc = job["group"] == "P2-G"
    prefix = [TIME, "-v", "-o", str(folder / "time.txt"), "timeout"]
    if not gc:
        prefix.append("--verbose")
    prefix += ["--foreground", "--kill-after=30s", str(job["budget_s"]) + "s", tamarin]
    prove = ["--diff", "--prove"] if gc else ["--prove=" + job["lemma"]]
    opts = ["--heuristic=" + job["heuristic"], "--stop-on-trace=dfs",
            "--derivcheck-timeout=30", str(theory), "+RTS"]
    rts = ["-N2", "-S" + str(folder / "gc.log")] if gc else ["-N1", "-M40G", "-c20", "-s"]
    return prefix + prove + opts + rts + ["-RTS"]


def classify(job, rc, text, stderr):
    heap = re.search(r"\bHeap exhausted\b", stderr, re.I)
    if rc == 124 and not heap:
        return "TIMEOUT"
    if rc == 251 and heap and job["group"] != "P2-G":
        return "HEAP_LIMIT"
    if rc != 0 or heap or "summary of summaries:" not in text:
        return "ERROR"
    summary = text.rsplit("summary of summaries:", 1)[1]
    target = (r"DiffLemma:\s+Observational_equivalence\s*:" if job["group"] == "P2-G"
              else re.escape(job["lemma"]) + r"\s+\(all-traces\):")
    hits = re.findall(r"^[ \t]*" + target +
                      r"[ \t]*(verified|falsified)\b[^\n]*?\(\d+ steps?\)[ \t]*$", summary, re.M)
    return hits[0].upper() if len(hits) == 1 else "ERROR"


def gc_metrics(path):
    count, largest, gc, total, gens = 0, 0, 0.0, 0.0, {}
    with path.open(errors="replace") as f:
        for line in f:
            match = re.match(r"^\s*[\d,]+\s+[\d,]+\s+([\d,]+)\s+[\d.]+\s+([\d.]+)\s+[\d.]+\s+([\d.]+)", line)
            if not match:
                continue
            count += 1
            live = int(match[1].replace(",", ""))
            largest = max(largest, live)
            gc += float(match[2])
            total = max(total, float(match[3]))
            gen = re.search(r"\(Gen:\s*(\d+)\)", line)
            if gen:
                g = int(gen[1])
                gens[g] = max(gens.get(g, 0), live)
    require(count > 0 and total > 0 and gens, f"Missing usable GC events in {path}")
    oldest = max(gens)
    return dict(gc_events=count, oldest_generation=oldest, max_observed_live_gib=round(largest / 2**30, 4),
                max_oldest_gen_live_gib=round(gens[oldest] / 2**30, 4),
                captured_gc_elapsed_pct=round(100 * gc / total, 2))


def metrics(job, rc, stdout, stderr, timing, gc_log):
    so, se = stdout.read_text(errors="replace"), stderr.read_text(errors="replace")
    out = classify(job, rc, so, se)
    text = timing.read_text(errors="replace")
    elapsed = re.search(r"Elapsed \(wall clock\) time.*?\):\s*([0-9:.]+)", text)
    rss = re.search(r"Maximum resident set size \(kbytes\):\s*(\d+)", text)
    exitcode = re.search(r"Exit status:\s*(\d+)", text)
    require(elapsed and rss and exitcode and int(exitcode[1]) == rc, f"Invalid timing data: {timing}")
    parts = [float(v) for v in elapsed[1].split(":")]
    require(len(parts) in (2, 3) and int(rss[1]) > 0, f"Invalid time/RSS: {timing}")
    wall = round(sum(v * 60**i for i, v in enumerate(reversed(parts))), 2)
    values = dict.fromkeys(MEASURES, "")
    values.update(outcome=out, rc=rc, wall_s=wall, peak_rss_gib=int(rss[1]) / 2**20,
                  derivcheck_timeout_message=int("Derivation checks timed out." in so or
                                                "Derivation checks timed out." in se),
                  wellformedness_warning=int(bool(re.search(r"wellformedness checks? failed", so + se, re.I))),
                  open_chain_warning=int("Too many chain constraints" in se or "Too many chain constraints" in so))
    if job["group"] == "P2-G":
        values.update(gc_metrics(gc_log))
    return values


def info(cmd):
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                       timeout=30, env=ENV, errors="replace")
    require(p.returncode == 0, f"Command failed: {cmd}")
    return p.stdout


def memory(job):
    fields = {k: int(v) for k, v in re.findall(r"^(MemAvailable|MemTotal|SwapTotal|SwapFree):\s+(\d+)",
              Path("/proc/meminfo").read_text(), re.M)}
    total, available = (0, 26) if job["group"] == "P2-G" else (48, 46)
    require(fields.get("MemTotal", 0) >= total * 2**20 and fields.get("MemAvailable", 0) >= available * 2**20,
            f"{job['job']}: original memory check failed, need {available} GiB available, {total} GiB total")
    return fields


def environment(tamarin):
    exe = shutil.which(tamarin)
    require(exe and shutil.which(TIME) and shutil.which("timeout") and shutil.which("maude"),
            "Check PATH for Tamarin, Maude, GNU timeout and /usr/bin/time")
    exe = os.path.abspath(exe)
    version = info([exe, "-V"])
    maude = info(["maude", "--version"])
    require(re.search(r"(?:Tamarin version|tamarin-prover)\s+1\.12\.0\b", version)
            and re.search(r"\b3\.5\.1\b", maude),
            f"Tamarin 1.12.0 and Maude 3.5.1 required to reproduce this configuration. Detected {version} / {maude}")
    cpu = re.search(r"^model name\s*:\s*(.+)$", Path("/proc/cpuinfo").read_text(), re.M)
    return dict(tamarin=exe, version=version, maude_version=maude, tamarin_sha256=sha(Path(exe)),
                maude_sha256=sha(Path(shutil.which("maude"))), kernel=platform.release(),
                cpu=cpu[1] if cpu else platform.machine(), logical_cpus=os.cpu_count(),
                os_release=Path("/etc/os-release").read_text(), python=sys.version,
                timeout_version=info(["timeout", "--version"]).splitlines()[0],
                time_version=info([TIME, "--version"]).splitlines()[0])


def files_for(job):
    return ["stdout", "stderr", "time.txt"] + (["gc.log"] if job["group"] == "P2-G" else [])


def read_metrics(folder, job, code):
    return metrics(job, code, folder / "stdout", folder / "stderr", folder / "time.txt", folder / "gc.log")


def interrupt(signum, frame):
    raise KeyboardInterrupt(f"Interrupted by signal {signum}")


def run_one(root, folder, job, env):
    theory = model_path(root, job)
    require(sha(theory) == job["model_sha256"], f"Changed theory: {theory}")
    mem = memory(job)
    cmd = command(job, theory, folder, env["tamarin"])
    folder.mkdir(parents=True, exist_ok=False)
    save_json(folder / "command.json", dict(job=job, argv=cmd, environment=env, memory_kib=mem,
              started_utc=utc(), script_sha256=sha(Path(__file__)), LC_ALL="C", GHCRTS="unset"))
    t0 = time.monotonic()
    with (folder / "stdout").open("xb") as out, (folder / "stderr").open("xb") as err:
        proc = subprocess.Popen(cmd, stdout=out, stderr=err, env=ENV, start_new_session=True)
        try:
            code = proc.wait(timeout=job["budget_s"]+90)
        finally:
            # GNU timeout --foreground signals only its direct child.
            try:
                os.killpg(proc.pid, signal.SIGTERM)
                time.sleep(0.5)
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait()
    done = utc()
    runtime = round(time.monotonic()-t0, 3)
    values = read_metrics(folder, job, code)
    sums = {n: sha(folder / n) for n in ["command.json", *files_for(job)]}
    save_json(folder / "result.json", dict(job=job, result=values, finished_utc=done,
                                           monotonic_s=runtime, sha256=sums))
    with (folder / "SHA256SUMS").open("x") as f:
        for name, h in sorted({**sums, "result.json": sha(folder / "result.json")}.items()):
            f.write(f"{h}  {name}\n")
    print(job["job"], values["outcome"], values["wall_s"], "s", flush=True)
    require(values["outcome"] != "ERROR", f"Review incomplete or conflicting output in {folder}")


def validated(folder, job):
    result = json.loads((folder / "result.json").read_text())
    cmd = json.loads((folder / "command.json").read_text())
    require(cmd["job"] == result["job"] == job, f"Job mismatch in {folder}")
    sums = {n: sha(folder / n) for n in ["command.json", *files_for(job)]}
    require(sums == result["sha256"], f"Digest mismatch in {folder}")
    sums["result.json"] = sha(folder / "result.json")
    expected = "".join(f"{h}  {n}\n" for n, h in sorted(sums.items()))
    require((folder / "SHA256SUMS").read_text() == expected, f"Missing or changed checksum list in {folder}")
    values = read_metrics(folder, job, result["result"]["rc"])
    require(values == result["result"] and values["outcome"] != "ERROR", f"Review {folder}")
    return values, cmd["environment"]["tamarin_sha256"]


def summarize(base):
    require(sha(REF) == REF_SHA, "Reference rows changed")
    with REF.open() as f:
        refs = {r["cell"]: r for r in csv.DictReader(f, delimiter="\t")}
    require(set(refs) == {j["cell"] for j in plan()}, "Unexpected historical cells")
    rows, pending, triples = [], [], []
    groups = {k: [] for k in refs}
    for job in plan():
        folder = base / "runs" / job["job"]
        try:
            values, binary_hash = validated(folder, job)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            pending.append(dict(job=job["job"], reason=str(exc) if folder.exists() else "not run"))
            continue
        record = dict(**job, **values, tamarin_sha256=binary_hash)
        rows.append(record)
        groups[job["cell"]].append(record)
    for cell, new in groups.items():
        if len(new) < 2:
            continue
        old = refs[cell]
        sample = [old] + new
        states = [r["outcome"] for r in sample]
        row = dict(cell=cell, historical_r1=states[0], new_r2=states[1], new_r3=states[2],
                   status=states[0] if len(set(states)) == 1 else "MIXED",
                   same_binary_new_runs=len({r["tamarin_sha256"] for r in new}) == 1)
        for warning in WARNINGS:
            row[warning + "_count"] = sum(int(r[warning]) for r in sample)
        for m in METRICS:
            vals = [r[m] for r in sample]
            row["median_" + m] = (statistics.median(map(float, vals))
                                  if all(v != "" for v in vals) and row["status"] != "MIXED" else "")
        triples.append(row)
    out = base / "reports" / datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    out.mkdir(parents=True, exist_ok=False)
    write_tsv(out / "new_runs.tsv", rows, [*plan()[0].keys(), *MEASURES, "tamarin_sha256"])
    write_tsv(out / "pending.tsv", pending, ["job", "reason"])
    write_tsv(out / "three_run_candidates.tsv", triples,
              ["cell", "historical_r1", "new_r2", "new_r3", "status", "same_binary_new_runs",
               *(w + "_count" for w in WARNINGS), *("median_" + m for m in METRICS)])
    print(f"{len(rows)}/22 valid repeats. {len(triples)}/11 candidate triples. {out}")
    return 1 if pending else 0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=ROOT)
    p.add_argument("--out", type=Path, help="Dedicated B3 folder (default ROOT/work/B3)")
    p.add_argument("--tamarin", default="tamarin-prover")
    p.add_argument("--group", choices=("all", "P2-G", "IMEA", "SKA", "P2-T", "M-A1"), default="all")
    p.add_argument("--rep", type=int, choices=(2,3))
    action = p.add_mutually_exclusive_group()
    action.add_argument("--preflight", action="store_true", help="Check inputs, versions and resources")
    action.add_argument("--execute", action="store_true", help="Run the selected repeats serially")
    action.add_argument("--summarize", action="store_true", help="Validate all new records and compare with rep1")
    action.add_argument("--dry-run", action="store_true", help="Print only (default)")
    p.add_argument("--resume", action="store_true", help="Skip completed, validated jobs with --execute")
    args = p.parse_args()
    root = args.root.resolve()
    base = (args.out or root / "work" / "B3").resolve()
    try:
        if args.summarize:
            require(not args.resume and not args.rep and args.group == "all", "Summaries cover all 22 jobs")
            return summarize(base)
        require(not args.resume or args.execute, "Use --resume only with --execute")
        selected = [j for j in plan() if (args.group == "all" or args.group == j["group"])
                    and (args.rep is None or j["rep"] == args.rep)]
        print(f"{len(selected)} planned runs. Sum of command time limits: {sum(j['budget_s'] for j in selected)/3600:g} h")
        if not args.execute and not args.preflight:
            for job in selected:
                print(job["job"], shlex.join(command(job, model_path(root, job), base / "runs" / job["job"], args.tamarin)))
            return 0
        require(sha(REF) == REF_SHA, "Reference table changed")
        for job in selected:
            path = model_path(root, job)
            require(sha(path) == job["model_sha256"], f"Model digest mismatch: {path}")
        print("Source digests validated.", flush=True)
        env = environment(args.tamarin)
        print(env["version"], env["tamarin_sha256"])
        for job in selected:
            memory(job)
        if args.preflight:
            print("Preflight complete. No proof started.")
            return 0
        import fcntl
        signal.signal(signal.SIGTERM, interrupt)
        signal.signal(signal.SIGHUP, interrupt)
        base.mkdir(parents=True, exist_ok=True)
        with (base / ".lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            todo = []
            for job in selected:
                folder = base / "runs" / job["job"]
                if folder.exists():
                    require(args.resume, f"Will not overwrite {folder}. Review or use --resume.")
                    validated(folder, job)
                    print("Validated, skipping", job["job"])
                else:
                    todo.append((folder, job))
            for idx, (folder, job) in enumerate(todo, 1):
                print(f"[{idx}/{len(todo)}] {utc()} {job['job']}", flush=True)
                run_one(root, folder, job, env)
        return 0
    except (OSError, ValueError, subprocess.SubprocessError, KeyError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
