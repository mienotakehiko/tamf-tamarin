#!/usr/bin/env python3
"""Verify the recovered benchmark material for FAC Tables 6, 7 and 8.

This offline check never runs Tamarin and never writes into the repository.
--tsv emits recalculated cells to stdout. --strict also fails on coverage gaps.
"""
import argparse
import csv
import gzip
import hashlib
import json
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
M = ROOT / "measurements"
A = M / "ablation"
H = M / "robustness-battery"
G = ROOT / "evidence/P2-G"
L = M / "ghc-summary-20260723"
HIST = A / "historical_models"
GIB = 2 ** 30
KIB_IN_GIB = 2 ** 20
MODEL = dict(zip("ABCD", ("A_raw", "B_raw_priority", "C_state_carrier", "D_state_priority")))


def require(ok, why):
    if not ok:
        raise ValueError(why)


def text(path):
    return path.read_text(encoding="utf-8")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def table(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def exact(records, fields, expected, desc):
    keys = [tuple(row[f] for f in fields) for row in records]
    require(len(keys) == len(set(keys)) and set(keys) == expected, desc + " coverage")


def record_set():
    rows = table(ROOT / "docs/benchmark_sources.tsv")
    require(len(rows) >= 613, "benchmark source count")
    paths = set()
    for r in rows:
        rel = r["repository_path"]
        require(rel.casefold() not in paths, "duplicate path " + rel)
        paths.add(rel.casefold())
        src = (ROOT / rel).resolve()
        require(ROOT in src.parents, "unexpected path " + rel)
        require(digest(src) == r["repository_sha256"], "digest mismatch " + rel)
        require(all(re.fullmatch("[a-f0-9]{64}", r[k]) for k in ("archive_sha256", "original_sha256")), rel)
        if r["conversion"] in ("unchanged", "gzip"):
            raw = gzip.decompress(src.read_bytes()) if r["conversion"] == "gzip" else src.read_bytes()
            require(hashlib.sha256(raw).hexdigest() == r["original_sha256"], rel + " source mismatch")
    for v, stem in MODEL.items():
        name = stem + ".spthy"
        old = HIST / name
        new = ROOT / "models" / name
        require(old.read_bytes().splitlines(True)[1:] == new.read_bytes().splitlines(True)[1:], name + " model body")
        for p in [H / "recovered"] + ([G, L] if v in "AC" else []):
            require(any(s.startswith(digest(old) + " ") and s.endswith("/" + name)
                        for s in text(p / "run-manifest.txt").splitlines()), name + " input digest")


def status(stem, rc, outcome, heuristic, report_ext=".time.txt", budget="300"):
    rep = text(Path(str(stem) + report_ext))
    require("Exit status: " + rc in rep and "--heuristic=" + heuristic + " " in rep, str(stem))
    for flag in ("--diff", "--prove", "--derivcheck-timeout=30", "--stop-on-trace=dfs", "-N2", budget + "s"):
        require(flag in rep, str(stem) + " command " + flag)
    rss = re.search(r"Maximum resident set size \(kbytes\):\s*(\d+)", rep)
    require(rss, "RSS " + str(stem))
    stdout = gzip.decompress(Path(str(stem) + ".stdout.gz").read_bytes())
    stderr = gzip.decompress(Path(str(stem) + ".stderr.gz").read_bytes())
    require(b"checking version: 3.5.1. OK." in stderr, str(stem) + " Maude")
    proof = re.search(rb"DiffLemma:\s*Observational_equivalence\s*:\s*verified\s*\((\d+) steps\)", stdout)
    expected = {"0": "VERIFIED", "124": "TIMEOUT", "1": "ERROR"}
    require(expected.get(rc) == outcome and bool(proof) == (rc == "0"), str(stem) + " outcome")
    if rc == "1":
        require(heuristic == "p" and b"Unknown proof method ranking 'p'" in stderr, str(stem) + " ranking")
    return int(rss[1]), (proof[1].decode() if proof else "")


def emit(series, v, h, limit, group, timing, memory, live="", oldest="", pct=""):
    return [series, v, h, limit, len(group), sum(r["outcome"] == "VERIFIED" for r in group),
            sum(r["outcome"] == "TIMEOUT" for r in group), sum(r["outcome"] == "ERROR" for r in group),
            timing, memory, live, oldest, pct]


def mid(vals, places=2):
    return f"{statistics.median(vals):.{places}f}"


def day55():
    d = A / "day55_300s"
    rows = table(d / "runs.tsv")
    exact(rows, ("variant", "limit_s", "repetition"), {(v, "300", r) for v in "ABCD" for r in "123"}, "Day 5.5")
    for r in rows:
        stem = d / r["stem"]
        j = json.loads(text(stem.with_suffix(".json")))
        require(j["condition"] == MODEL[r["variant"]] and j["repeat"] == int(r["repetition"]) and
                j["position"] == int(r["position"]) and j["wall_clock_s"] == float(r["wall_s"]) and
                j["proof_result"].upper() == r["outcome"] and j["exit_code"] == int(r["rc"]), "Day 5.5 JSON")
        rss, steps = status(stem, r["rc"], r["outcome"], "s")
        require(steps == r["steps"] and rss == int(r["rss_kib"]) == j["maximum_rss_kib"], str(stem))
    for v in "ABCD":
        group = [r for r in rows if r["variant"] == v]
        vals = [float(r["wall_s"]) for r in group if r["outcome"] == "VERIFIED"]
        yield emit("Day55_separate", v, "s", 300, group, mid(vals) if vals else "",
                   mid(int(r["rss_kib"]) / KIB_IN_GIB for r in group))


def diagnostic():
    p = A / "limited_precomputation"
    for key, v, rc, wall in [("raw", "A", 124, 615.6), ("state_only", "D", 0, 172.2)]:
        stem = "precompute-" + key
        cmd = text(p / (stem + ".command.txt"))
        require(all(a in cmd for a in ["--kill-after=15s 600s", "--diff --precompute-only", "--open-chains=1",
                                        "--saturation=1", "--derivcheck-timeout=0", "+RTS -N1 -RTS"]), stem)
        j = json.loads(text(p / (stem + ".meta.json")))
        name = "ind_cca2_adaptive_" + key + ".spthy"
        require(j["model"].endswith("/" + name) and j["exit_code"] == rc and round(j["wall_clock_s"], 1) == wall, stem)
        require(digest(p / "models" / name) == digest(HIST / (MODEL[v] + ".spthy")), stem + " model")
    print("Section 5.3 diagnostic confirmed: A timed out at 615.6 s. D completed limited precomputation at 172.2 s.", file=sys.stderr)


def battery(gaps):
    p = H / "recovered"
    rows = table(H / "runs/summary.tsv")
    cov = table(p / "coverage.tsv")
    labels = ("variant", "heuristic", "rep")
    expected = {(v, h, n) for v in "AC" for h in "sScCp" for n in "123"}
    for data in (rows, cov):
        exact(data, labels, expected, "battery")
    log = text(p / "battery.log")
    coverage = {tuple(r[k] for k in labels):r for r in cov}
    phase = table(H / "runs/phase_evidence_v3.tsv")
    exact(phase, labels, expected, "Table 7 phase records")
    annotations = {tuple(r[k] for k in labels):r for r in phase}
    recovered = checks = output_count = 0
    for r in rows:
        v, h, n = key = tuple(r[k] for k in labels)
        check = (f"{v}_h{h}_r{n}: {r['outcome']} wall={r['wall_s']}s rss={r['rss_kb']}kB rc={r['rc']} ")
        require(check in log, "battery console " + str(key))
        name = coverage[key]["file_stem"]
        if not name:
            require(name, "missing archived stream set " + str(key))
        if name:
            recovered += 1
            rss, steps = status(p / name, r["rc"], r["outcome"], h, ".meta")
            require(rss == int(r["rss_kb"]), name + " memory")
            require("Battery wall_s: " + r["wall_s"] in text(p / (name + ".meta")), name + " wall clock")
            meta = text(p / (name + ".meta"))
            require("Battery tag: " + v + "_h" + h + "_r" + n in meta and
                    "Battery return_code: " + r["rc"] in meta, name + " identity")
            if h != "p":
                e = gzip.decompress((p / (name + ".stderr.gz")).read_bytes())
                o = gzip.decompress((p / (name + ".stdout.gz")).read_bytes())
                start, end = (e.find(b"Derivation checks " + x) for x in (b"started",b"ended"))
                require(0 <= start < end, name + " derivation markers")
                a = annotations[key]
                require(a["derivcheck_started"] == a["derivcheck_ended"] == "yes" and
                        a["outcome"] == r["outcome"] and a["total_s"] == r["wall_s"], name + " phase fields")
                checks += 1
                block = bool(re.search(rb"^\s*diffLemma\b",o,re.M))
                require(block == (a["proof_search_started"] == "yes") == (steps == "1081") ==
                        (h=="s" and v=="C"), name + " output marker")
                output_count += block
    require((checks,output_count)==(24,3), "Table 7 markers")
    print("Valid Table 7 runs: 24 derivation check start/end pairs, three diffLemma output blocks.",file=sys.stderr)
    print(f"Table 7: 30/30 summary and console entries, {recovered}/30 original stream sets.", file=sys.stderr)
    if recovered < 30:
        gaps.append(f"Table 7 gap: {30-recovered} original stream sets missing.")
    for v in "AC":
        for h in "sScCp":
            group = [r for r in rows if r["variant"] == v and r["heuristic"] == h]
            valid = h != "p"
            yield emit("Table7" if valid else "excluded_p", v, h, 300, group,
                       mid(float(r["wall_s"]) for r in group) if valid else "",
                       mid(int(r["rss_kb"]) / KIB_IN_GIB for r in group) if valid else "")


def gc_metrics(path):
    peak = defaultdict(int)
    elapsed = 0.0
    total = 0.0
    count = 0
    with gzip.open(path, "rb") as stream:
        for line in stream:
            if b"(Gen:" not in line:
                continue
            f = line.split()
            gen = int(f[-1].rstrip(b")"))
            peak[gen] = max(peak[gen], int(f[2].replace(b",", b"")))
            elapsed += float(f[4])
            total = max(total, float(f[6]))
            count += 1
    require(total > 0 and peak, str(path) + " no GC rows")
    return {"gc_events": count, "oldest_generation": max(peak),
            "max_observed_live_gib": round(max(peak.values()) / GIB, 4),
            "max_oldest_gen_live_gib": round(peak[max(peak)] / GIB, 4),
            "captured_gc_elapsed_s": round(elapsed, 3), "captured_total_elapsed_s": round(total, 3),
            "captured_gc_elapsed_pct": round(100 * elapsed / total, 2)}


def gc():
    config = {("A", "s"): 1, ("C", "s"): 1, ("C", "S"): 3, ("C", "c"): 3, ("C", "C"): 1}
    for d in (L, G):
        rows = table(d / "runs.tsv")
        cells = config if d == G else {(v, h): 3 for v in "AC" for h in "sScC"}
        exact(rows, ("variant", "heuristic", "rep"),
              {(MODEL[v], h, str(rep)) for (v, h), n in cells.items() for rep in range(1, n+1)}, str(d))
        for r in rows:
            s = d / r["file_stem"]
            rss, _ = status(s, r["rc"], r["outcome"], r["heuristic"])
            meta = dict(line.split("=", 1) for line in text(s.with_suffix(".meta")).splitlines() if "=" in line)
            require(all(meta[k] == r[k] for k in ("variant", "heuristic", "rep", "rc", "outcome")), str(s))
            require(round(rss / KIB_IN_GIB, 4) == float(r["peak_rss_gib" if d == G else "rss_peak_gib"]), str(s))
            rep = text(s.with_suffix(".time.txt"))
            require(("-N2 -S" if d == G else "-N2 -s ") in rep, str(s) + " RTS")
            if d == G:
                for k, val in gc_metrics(s.with_suffix(".gc.log.gz")).items():
                    require(float(r[k]) == val, str(s) + " " + k)
    for v, h in config:
        group = [r for r in rows if r["variant"] == MODEL[v] and r["heuristic"] == h]
        def med(name, digits=2):
            return mid((float(r[name]) for r in group), digits)
        yield emit("Table8", v, h, 300, group, "", med("peak_rss_gib"), med("max_observed_live_gib"),
                   med("max_oldest_gen_live_gib"), med("captured_gc_elapsed_pct", 1))


def ablation(gaps):
    """Read the 48 recorded P2-a trials independently of the earlier Day 5.5 series."""
    path = A / "runs.tsv"
    if not path.is_file():
        gaps.append("Table 6 gap: no matching 48-run series. Day 5.5 is a separate 12-run session.")
        return
    rows = table(path)
    limits = ("60", "120", "300", "600")
    exact(rows, ("variant", "limit_s", "repetition"),
          {(v, lim, rep) for v in "ABCD" for lim in limits for rep in "123"}, "Table 6")
    d = A / "timeout-curve"
    inputs = {name.removeprefix("./"):h for h,name in
              (line.split() for line in text(d / "input.sha256").splitlines())}
    require(inputs == {x.name:digest(x) for x in HIST.glob("*.spthy")}, "Table 6 input hashes")
    console = text(d / "p2a-timeout-curve-console.log")
    order = [(v, lim, str(rep)) for lim in limits for rep,vs in enumerate(("ABCD","DCBA","CADB"),1) for v in vs]
    for i,(row,key) in enumerate(zip(rows,order),1):
        v,lim,rep = key
        ident = MODEL[v] + "-" + lim + "s-rep" + rep
        require(tuple(row[k] for k in ("variant","limit_s","repetition")) == key and
                row["stem"]=="timeout-curve/"+ident and int(row["position"]) == i and
                f"[{i}/48 run ] {ident}\n" in console, "Table 6 schedule "+ident)
        stem = A / row["stem"]
        j = json.loads(text(stem.with_suffix(".json")))
        require(j["variant"] == MODEL[v] and j["budget_s"] == int(lim) and j["rep"] == int(rep)
                and j["elapsed_s"]==float(row["wall_s"]) and j["exit_code"]==int(row["rc"])
                and j["status"].upper()==row["outcome"] and not j["falsified"]
                and j["verified"]==(row["outcome"]=="VERIFIED"), ident+" JSON")
        cmd=text(stem.with_suffix(".command.txt")).strip()
        proc="timeout --kill-after=5s "+lim+"s tamarin-prover --diff --prove --heuristic=s --stop-on-trace=dfs --derivcheck-timeout=30 "+j["spthy"]+" +RTS -N2 -RTS"
        require(j["spthy"].endswith("/"+MODEL[v]+".spthy") and
                cmd=="/usr/bin/time -v -o "+j["time_file"]+" "+proc and
                '"'+proc+'"' in text(stem.with_suffix(".time.txt")), ident+" command")
        kb,steps = status(stem,row["rc"],row["outcome"],"s",budget=lim)
        require(kb==int(row["rss_kib"])==j["maxrss_kib"] and kb/KIB_IN_GIB==float(row["peak_rss_gib"]), ident+" memory")
        require(steps==row["steps"]==str(j["proof_steps"] or "") and
                steps==({"C":"1081","D":"1129"}[v] if j["verified"] else ""), ident+" steps")
    summary=json.loads(text(d/"summary.json"))
    require(summary==json.loads(text(d/"summary-detailed.json"))["summary"] and len(summary)==16,"Table 6 archived summary")
    original={(a["variant"],a["budget_s"]):a for a in summary}
    # The 22 Dec manuscript prints 2.19 for B at 120 s. Round once from 2,291,120 KiB.
    rss = {"A": ("1.72", "2.11", "3.33", "5.92"), "B": ("1.85", "2.18", "3.49", "5.74"),
           "C": ("1.36", "1.09", "1.27", "1.18"), "D": ("1.09", "1.15", "1.19", "1.29")}
    times = {"C": ("", "70.71", "71.68", "72.26"), "D": ("", "75.35", "75.61", "77.07")}
    for v in "ABCD":
        for i, lim in enumerate(limits):
            group = [r for r in rows if r["variant"] == v and r["limit_s"] == lim]
            t = times[v][i] if v in "CD" else ""
            mem = mid(float(r["peak_rss_gib"]) for r in group)
            require(mem == rss[v][i], f"Table 6 RSS {v} {lim}")
            require(all(r["outcome"] == ("VERIFIED" if t else "TIMEOUT") for r in group), f"Table 6 outcomes {v} {lim}")
            if t:
                require(mid(float(r["wall_s"]) for r in group) == t, f"Table 6 timing {v} {lim}")
            a=original[(MODEL[v],int(lim))]
            require(a["elapsed_median"]==statistics.median(float(r["wall_s"]) for r in group) and
                    a["maxrss_median_kib"]==statistics.median(int(r["rss_kib"]) for r in group) and
                    a["verified_count"]==(3 if t else 0) and a["timeout_count"]==(0 if t else 3), "Table 6 original summary")
            yield emit("Table6", v, "s", int(lim), group, t, mem)
    print("Table 6: 48 trials. B / 120 s peak RSS rounds to 2.18 GiB (paper: 2.19).", file=sys.stderr)


def extra_records():
    folder=ROOT/"evidence/PL-1/derivcheck180"
    generated=json.loads(text(ROOT/"patches/edits.json"))["generated"]
    rows=list(csv.DictReader(text(folder/"day45-derivcheck-summary.csv").splitlines()))
    variants={"baseline","client_flat","client_structured","server_flat","server_structured"}
    exact(rows,("variant",),{(v,) for v in variants},"Section 7.5")
    for row in rows:
        v=row["variant"]
        def read(ext):return text(folder/("derivcheck-"+v+"."+ext))
        j=json.loads(read("meta.json"))
        hv=generated["pl1_"+v+".spthy"]
        require(hv+"  measurements/pl1-variants/"+v+".spthy" in text(folder/"SHA256SUMS-Day45.txt") and
                hv+"  "+j["model"] in text(folder/"environment.txt"),v+" input")
        require(read("command.txt").strip()=="timeout --foreground 300s tamarin-prover +RTS -N4 -RTS --derivcheck-timeout=180 "+j["model"] and
                j["variant"]==v and j["exit_code"]==0 and row["exit_code"]=="0" and
                round(j["wall_clock_s"],6)==float(row["wall_clock_s"]),v+" diagnostic")
        require(all(t in read("stdout.txt") for t in ("Derivation checks timed out.","Tamarin version 1.12.0","Maude version 3.5.1","wellformedness checks failed")) and
                "Derivation checks ended" in read("stderr") and row["derivation_timeout"]=="1",v+" warning")
    print("Section 7.5: five separate 180 s diagnostics, all with derivation timeouts, outer status 0.",file=sys.stderr)
    s=json.loads(text(ROOT/"patches/day3-hotspots.json"))
    edits=json.loads(text(ROOT/"patches/edits.json"))["kemtls"]["variants"]
    require(len(s["variants"])==4 and s["baseline_commit"] in text(M/"inventory/p2b-kemtls-inventory.txt"),"Day 3 input")
    for j in s["variants"]:
        v=j["hotspot"]+"_"+j["encoding"]
        require(j["patch_sha256"]==edits[v]["source_sha256"] and j["changed_lines"]=={"server_flat":65,"client_flat":57}.get(v,5),v+" edit")



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strict", action="store_true", help="fail on historical coverage gaps")
    parser.add_argument("--tsv", action="store_true", help="write a TSV of recalculated cells to stdout")
    opts = parser.parse_args()
    record_set()
    diagnostic()
    gaps = []
    extra_records()
    rows = list(ablation(gaps)) + list(day55()) + list(battery(gaps)) + list(gc())
    cols = ["series", "variant", "heuristic", "limit_s", "n", "verified", "timeout", "invalid",
            "median_wall_s", "median_peak_rss_gib", "median_max_live_gib", "median_oldest_live_gib", "median_gc_pct"]
    if opts.tsv:
        csv.writer(sys.stdout, delimiter="\t", lineterminator="\n").writerows([cols] + rows)
    else:
        frozen = table(ROOT / "docs/benchmark_recalculated.tsv")
        require(frozen == [dict(zip(cols, map(str, row))) for row in rows], "reference cell mismatch")
    print("Checked recovered benchmark records. This does not certify release readiness.", file=sys.stderr)
    for issue in gaps:
        print(issue, file=sys.stderr)
    print("Table 8: nine -S traces. Seven trials have additional live and GC readings omitted in the manuscript.", file=sys.stderr)
    print("The 24 runs on July 23 with -s are a separate series.", file=sys.stderr)
    return 1 if opts.strict and gaps else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, IndexError) as exc:
        sys.exit("Benchmark check failed: " + str(exc))
