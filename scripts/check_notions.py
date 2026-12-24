#!/usr/bin/env python3
"""Recalculate Table 19 from archived observations. No external services or prover."""
import argparse, csv, difflib, hashlib, io, json, re, statistics as st, sys, zipfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "measurements/notions"
DOC = ROOT / "docs"
N = ("ow_cpa", "ind_cpa", "ind_cca", "int_ctxt", "euf_cma")
C = ("raw", "state_only", "oracle_only", "full_tamf")
CELLS = {(n,c) for n in N for c in C}
def must(test, note):
    if not test:
        raise ValueError(str(note))
def sha(b):
    return hashlib.sha256(b).hexdigest()
def load(p):
    return json.loads((D/p).read_bytes())
def tab(p, sep="\t"):
    return list(csv.DictReader(p.read_text(encoding="utf8").splitlines(), delimiter=sep))
def index(items, keys=("benchmark","condition"), expected=CELLS):
    result = {tuple(x[k] for k in keys): x for x in items}
    must(set(result)==expected and len(result)==len(items), "wrong identifiers or repeated rows")
    return result
def five(items, key="benchmark"):
    return {k[0]:v for k,v in index(items,(key,),{(n,) for n in N}).items()}
def one(expr, s):
    vals = re.findall(expr,s,re.M)
    must(len(vals)==1, "not one match for "+expr)
    return vals[0]
def encoded(rows):
    out=io.StringIO()
    w=csv.DictWriter(out,fieldnames=list(rows[0]),delimiter="\t",lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return out.getvalue().encode("utf8")
def provenance(archives):
    rows=tab(DOC/"notions_sources.tsv")
    sources={x["archive"]:x for x in tab(DOC/"source_archives.tsv")}
    names={x["archive"] for x in rows}
    members={(x["archive"],x["member"]) for x in rows}
    must(len(rows)==len(members)==233 and len(names)==5,"notion source inventory")
    primary={x["file"]:x for x in rows if x["member"]!="-"}
    must(len(primary)==230,"expected 230 selected source members")
    for name in sorted(names):
        must(name==Path(name).name and name in sources,name)
        if archives:
            p=archives/name
            must(p.is_file() and not p.is_symlink() and sha(p.read_bytes())==sources[name]["sha256"],name)
        for row in [x for x in rows if x["archive"]==name]:
            f=D/row["file"]
            must(D in f.resolve().parents and not f.is_symlink(),f)
            data=f.read_bytes()
            must(sha(data)==row["public_sha256"],f)
            if row["member"]=="-":
                must(row["source_sha256"]==primary[row["file"]]["source_sha256"]==sha(data),"duplicate JSON "+name)
            if archives:
                if row["member"]=="-": original=p.read_bytes()
                else:
                    with zipfile.ZipFile(p) as z: original=z.read(row["member"])
                must(sha(original)==row["source_sha256"],row["file"])
                public=original.replace(b"/mnt/user-data/outputs/tamf_eval_package/",b"./")
                public=public.replace(b"/mnt/user-data/outputs",b"RESULT_ROOT").replace(b"/home/user/",b"LOCAL_HOME/")
                must(public==data,"normalization "+row["file"])
    if archives: print("5 original inputs, 230 source members and 3 duplicate JSON copies matched.")
def proof_summary(s, names):
    parts=s.split("summary of summaries:")
    must(len(parts)==2 and "All wellformedness checks were successful" in parts[0],"summary or wellformedness")
    got=re.findall(r"^\s*(\w+) \(all-traces\): verified \(\d+ steps?\)\s*$",parts[1],re.M)
    must(got==names and len(got)==3 and len(set(got))==3,"three named verified results required")
    must("falsified" not in parts[1] and "incomplete" not in parts[1],"unexpected outcome")
def initial(paper):
    manifest=index(tab(D/"manifests/benchmarks_review_round2.csv",","))
    parsed={k:index(load("parsed/review_round2_"+k+"_results.json")) for k in ("notion","parse")}
    metrics=five(load("reports/rev025_metrics/notion_metrics.json"))
    jobs=[]; calls=Counter(); times={}; memory={}
    for n in N:
        for c in C:
            k=n,c
            m=manifest[k]
            model=f"review_round2/{n}/{c}/model_fixed.spthy"
            ll=f"review_round2/{n}/{c}/lemmas.txt"
            must(m["spthy_path"]==model and m["lemma_list_path"]==ll and m["suite"]=="notion",k)
            names=(D/ll).read_text().splitlines()
            text=(D/model).read_text()
            theory=one(r"^theory (\w+)",text)
            must(sorted(names)==sorted(re.findall(r"^lemma (\w+)",text,re.M)),k)
            oracle=f"oracles/{n}/myoracle.py" if c in C[2:] else ""
            must(m["oracle_path"]==oracle,k)
            if oracle:
                must((D/"oracles/common_oracle.py").stat().st_size and f'main("{n}")' in (D/oracle).read_text(),k)
            for mode,base in [("parse","logs/parse_checks/notion"),("notion","logs/notion")]:
                prefix=f"{base}/{n}/{c}/"
                j=load(prefix+"meta.json")
                must(parsed[mode][k]==j and (j["benchmark"],j["condition"])==k,prefix)
                o=(D/(prefix+"stdout.log")).read_text()
                err=(D/(prefix+"stderr.log")).read_bytes()
                must((D/(prefix+"time.log")).read_bytes()==err,"aliased timing "+prefix)
                e=err.decode("utf8")
                for name in ("stdout","stderr","time"):
                    must(j[name+"_log"]=="./"+prefix+name+".log",prefix)
                must(j["spthy_path"]=="./"+model and "./"+model in o and one(r"^theory (\w+)",o)==theory,prefix)
                must("Tamarin version 1.12.0" in o and "Maude version 3.4" in o and
                    "82780bbaf3328a45f624ddb41e51bf75425f851c (with uncommited changes)" in o,prefix)
                command=f"timeout 3600s tamarin-prover ./{model}"
                if mode=="notion":
                    if oracle: command+=" --heuristic=O --oraclename="+oracle
                    command+="".join(" --prove="+name for name in names)
                must(j["command"]=="/usr/bin/time -v "+command and one(r'Command being timed: "(.*)"',e)==command,prefix)
                must(j["returncode"]==0 and one(r"Exit status: (\d+)",e)=="0" and
                     j["timeout_sec"]==int(m["timeout_sec"])==3600,prefix)
                must(one(r"Elapsed \(wall clock\) time .*?\):\s*([0-9:.]+)",e)=="0:"+j["wall_clock"],prefix)
                kib=int(one(r"Maximum resident set size \(kbytes\):\s*(\d+)",e))
                must(round(kib/1024,2)==j["peak_memory_mb"],prefix)
                if mode=="parse":
                    must(j["status"]=="parsed",prefix)
                    continue
                proof_summary(o,names)
                must(j["status"]=="verified" and j["lemma_list_path"]=="./"+ll and (j["oracle_path"] or "")==oracle,k)
                must(j["lemma_results"]==[dict(lemma=x,status="verified") for x in names],k)
                q=metrics[n]["conditions"][c]
                t=float(j["wall_clock"]); times[k]=t; memory[k]=j["peak_memory_mb"]
                must(q["wall_clock_sec"]==t==float(paper[n][c+"_s"]) and t>0 and q["peak_memory_mb"]==memory[k],k)
                count=e.count("END Oracle call")
                must(q["oracle_calls"]==count==e.count("START INPUT")==e.count("START OUTPUT") and bool(count)==bool(oracle),k)
                must(q["lemma_count"]==3 and q["status"]=="verified" and q["stdout_lines"]==len(o.splitlines())
                     and q["stderr_lines"]==len(e.splitlines()) and q["saturating_steps"]==e.count("[Saturating Sources] Step"),k)
                calls[c]+=count
                r=dict(notion=n.upper().replace("_","-"),condition="full" if c=="full_tamf" else c,
                       rep=1,outcome="VERIFIED",rc=j["returncode"],wall_s=f"{t:.2f}")
                for name,rel in (("model",model),("stdout",prefix+"stdout.log"),("stderr",prefix+"stderr.log"),("timing",prefix+"time.log")):
                    r[name]=rel; r[name+"_sha256"]=sha((D/rel).read_bytes())
                r.update(oracle=oracle,source_condition=c,lemma_list=ll,metadata=prefix+"meta.json",peak_rss_kib=kib,
                         timeout_s=j["timeout_sec"],oracle_calls=count,verified_lemmas=len(names))
                jobs.append(r)
    must([calls[c] for c in C]==[0,0,52,51],"oracle totals")
    return jobs,times,memory
def structure(paper,times):
    diffs=five(load("reports/rev036_notion_direct_deltas.json"))
    loc=five(load("parsed/review_round2_structural_metrics_precise.json"))
    table=[]
    for n in N:
        data={c:(D/f"review_round2/{n}/{c}/model_fixed.spthy").read_text().splitlines() for c in C}
        counted={c:[s.strip() for s in lines if s.strip() and not s.strip().startswith("//")] for c,lines in data.items()}
        for left,right in (("raw","oracle_only"),("state_only","full_tamf")):
            must(counted[left][1:]==counted[right][1:],"oracle-pair body "+n)
        a,b=map(lambda c:len(counted[c]), C[:2]); pct=round((a-b)*100/a,2)
        must((a,b,pct)==(loc[n]["raw_loc"],loc[n]["state_only_loc"],loc[n]["loc_reduction_percent"]),n)
        lines=list(difflib.unified_diff(data["raw"],data["state_only"],n=3))[2:]
        add,rem,hunks=[sum(l.startswith(tag) for l in lines) for tag in ("+","-","@@")]
        must(diffs[n]==dict(benchmark=n,files_touched=1,diff_hunks=hunks,added_lines=add,removed_lines=rem,changed_lines=add+rem),n)
        must(pct==float(paper[n]["loc_reduction_pct"]) and add+rem==int(paper[n]["changed_lines"]),n)
        row={"notion":n,**{c+"_s":f"{times[n,c]:.2f}" for c in C}}
        row.update(raw_loc=a,state_only_loc=b,loc_reduction_pct=pct,added=add,removed=rem,changed_lines=add+rem,hunks=hunks,
                   oracle_over_raw=f"{times[n,C[2]]/times[n,C[0]]:.2f}",full_over_state=f"{times[n,C[3]]/times[n,C[1]]:.2f}")
        table.append(row)
    return table
def repeats(memory):
    def get(s): return load("reports/rev033_extra_experiments/notion_repeats_"+s+".json")
    timing=index(get("timing_2x")); mem=index(get("3x"))
    ts,ms=get("timing_summary"),get("summary")
    paper={r["condition"]:r for r in tab(DOC/"history/paper_repeat_summary.tsv")}
    for s in (ts,ms):
        must(s["rows"]==s["consistent_rows"]==20 and set(s["by_condition"])==set(C),"repeat counts")
    rows=[]; summary=[]
    for c in C:
        means=[];cvs=[]
        for n in sorted(N):
            k=n,c
            a,b=timing[k],mem[k]
            vals=a["wall_clock_s"]; rss=b["repeat_peak_memory_mb"]
            must(len(vals)==2 and len(rss)==3 and all(x>0 for x in vals+rss),k)
            for m,num in [(a,2),(b,3)]:
                must(m["statuses"]==["verified"]*num and m["status_consistent"] is True,k)
            avg=round(st.mean(vals),3); sd=round(st.pstdev(vals),3)
            cv=round(100*(st.pstdev(vals)/st.mean(vals)),2)
            must((avg,sd,cv)==(a["mean_s"],a["stdev_s"],a["cv_pct"]),k)
            must(b["original_peak_memory_mb"]==memory[k] and round(st.mean(rss),2)==b["repeat_peak_memory_mean_mb"]
                 and round(st.pstdev(rss),2)==b["repeat_peak_memory_stdev_mb"],k)
            must(b["original_wall_clock_s"] is None and b["repeat_wall_clock_s"]==[] and
                 b["repeat_wall_clock_mean_s"] is None and b["repeat_wall_clock_stdev_s"]==0,k)
            means.append(avg); cvs.append(cv)
            for series,xs,m in (("timing",vals,a),("memory_status",rss,b)):
                for i,x in enumerate(xs):
                    rows.append(dict(notion=n,condition=c,series=series,rep=i+1,
                                 elapsed_s=x if series=="timing" else "",peak_rss_mib=x if series=="memory_status" else "",
                                 recorded_status=m["statuses"][i],basis="json_only"))
        mean=round(st.mean(means),3); cv=round(st.mean(cvs),2)
        must(ts["by_condition"][c]==dict(n=5,means=means,cvs=cvs,avg_mean_s=mean,avg_cv_pct=cv),c)
        must(ms["by_condition"][c]==dict(n=5,mean_wall_clock_mean_s=[],mean_wall_clock_cv_pct=[],
                                          avg_row_mean_s=None,avg_row_cv_pct=None),c)
        must(f"{mean:.2f}"==paper[c]["mean_s"] and cv==float(paper[c]["avg_row_cv_pct"]),c)
        summary.append(dict(condition=c,notions=5,timing_observations=10,mean_of_means_s=f"{mean:.3f}",
                            avg_row_cv_pct=f"{cv:.2f}",rss_observations=15))
    return rows,summary

def derive():
    paper=five(tab(DOC/"history/paper_targets.tsv"),"notion")
    jobs,times,mem=initial(paper)
    table=structure(paper,times)
    rep,summary=repeats(mem)
    return {f:encoded(rows) for f,rows in [("runs.tsv",jobs),("table19.tsv",table),
            ("repeats.tsv",rep),("repeat_summary.tsv",summary)]}
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--archive-dir",type=Path,help="Optional author-only archives directory")
    ap.add_argument("--export",type=Path,help="Also write the recalculated tables to a new directory")
    a=ap.parse_args()
    provenance(a.archive_dir)
    files=derive()
    for f,b in files.items():must((D/f).read_bytes()==b, "ledger mismatch: "+f)
    if a.export:
        a.export.mkdir(exist_ok=False,parents=True)
        for f,b in files.items(): (a.export/f).write_bytes(b)
    print("Table 19: 20 initial runs, 60 named verified results, 20 separate parse checks.")
    print("20 times, 5 LOC reductions, 5 deltas and 103 recorded oracle calls agree.")
    print("Supplementary JSON: 40 timings and 60 RSS/status observations. No per-repeat streams.")
if __name__=="__main__":
    try: main()
    except (OSError,ValueError,KeyError,IndexError,TypeError,zipfile.BadZipFile) as exc:
        sys.exit("Notion check failed: "+str(exc))
