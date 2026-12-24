#!/usr/bin/env python3
"""Check earlier audit decisions and manuscript lineage. These checks do not run a prover."""
import csv, hashlib, json, re, sys, zipfile, tarfile, argparse
from pathlib import Path
from statistics import median
from decimal import Decimal
from collections import Counter
R=Path(__file__).resolve().parents[1]
D=R/'docs/history'
def rows(p):
    with p.open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f,delimiter='\t'))
def sha(b):return hashlib.sha256(b).hexdigest()
def must(x,m):
    if not x:raise ValueError(m)
def load(p):return json.loads(p.read_bytes())
def parse_tex(data):
    text=data.decode('utf-8-sig',errors='replace').replace('\\_','_')
    def block(label):
        tag='label{tab:'+label+'}'
        if tag not in text:return ''
        return text.split(tag,1)[1].split('\\end{tabular',1)[0]
    tag=r'(ow_cpa|ind_cpa|ind_cca|int_ctxt|euf_cma)\}?\s*&'
    overall=block('overall-results')
    names=re.findall(tag,overall)
    seconds=[format(Decimal(x),'.2f') for x in re.findall(r'verified\s*/\s*(\d+\.\d+)\s*s\s*/',overall)]
    loc=dict(re.findall(tag+r'\s*([.\d]+)',block('modeling-results')))
    delta=dict(re.findall(tag+r'\s*1\s*&\s*\d\s*&\s*(\d+)',block('direct-delta-results')))
    reps=re.findall(r'(raw|state_only|oracle_only|full_tamf)\}?\s*&\s*5\s*&\s*5/5\s*&\s*([.\d]+)\s*&\s*([.\d]+)',block('notion-repeat-stability'))
    must(len(names)==len(set(names))==5 and len(seconds)==20 and len(loc)==5,'incomplete historical paper table')
    must(len(delta) in (0,5) and len(reps) in (0,4),'partial optional paper table')
    return {n:seconds[4*i:4*i+4]+[loc[n],delta.get(n,'')] for i,n in enumerate(names)},reps
def tex_check(data):
    got,reps=parse_tex(data)
    truth={x['notion']:[x[k] for k in ('raw_s','state_only_s','oracle_only_s','full_tamf_s','loc_reduction_pct','changed_lines')] for x in rows(D/'paper_targets.tsv')}
    for n,t in got.items():
        must(t[:5]==truth[n][:5] and (not t[5] or t[5]==truth[n][5]),'paper transcription '+n)
    if reps:
        must(reps==[(x['condition'],x['mean_s'],x['avg_row_cv_pct']) for x in rows(D/'paper_repeat_summary.tsv')],'rerun summary')
    return 20,5,len(reps),sum(int(bool(t[5])) for t in got.values())
def marks(rows):
    return {x['path']:tuple(int(x[k]) for k in ('R1','R2','R3','R4')) for x in rows}
def public():
    data=rows(D/'audit_map.tsv')
    must(len(data)==204,'expected 149 + 48 + 7 archived paths')
    count=0
    for target,num in [('kemtls',48),('tls13tamarin',101),('5g_aka',7)]:
        ref=marks(load(R/'measurements/audit'/(target+'_r1r4.json'))['files'])
        group=[x for x in data if x['corpus']==target and x['duplicate']=='0']
        must(len(group)==len(ref)==num and marks(group)==ref,'old audit '+target)
        count+=4*len(group)
        if target=='kemtls':
            duplicate=[x for x in data if x['duplicate']=='1']
            must(len(duplicate)==48 and marks(duplicate)==ref,'overlapping KEMTLS records')
    checks=load(R/'patches/checks.json')['checks']
    edits=load(R/'patches/edits.json')['kemtls']['variants']
    for side in ('client','server'):
        x=load(D/('fidelity_'+side+'.json'))
        must(x['overall']=='PASS' and x['hotspot']==side and
             x['L2_flat_fact_threading']['kdfcontext_fact_occurrences']==checks[side]['L2_flat_lines_with_fact'] and
             all(v['pass'] for k,v in x.items() if k.startswith(('L1_','L2_','L3_'))),'earlier checks '+side)
        for enc in ('structured','flat'):
            must(x[enc+'_patch_sha256']==edits[side+'_'+enc]['source_sha256'],'patch '+side+enc)
    history=rows(D/'paper_history.tsv')
    must(len(history)==62 and all(x['time_cells']=='20' and x['loc_rows']=='5' for x in history),'draft inventory')
    must(sum(x['repeat_rows']=='4' for x in history)==41 and sum(x['changed_rows']=='5' for x in history)==40,'draft coverage')
    print(f'Historical audit: {count} decisions agree on 156 distinct paths. Four patch hashes match.')
    print('Manuscript history: 62 TeX files. Document comparisons add zero measured runs.')
def archive_map(p):
    out={}
    with (zipfile.ZipFile(p) if p.suffix=='.zip' else tarfile.open(p,'r|gz')) as z:
        iszip=p.suffix=='.zip'
        for member in z.infolist() if iszip else z:
            if (member.is_dir() if iszip else not member.isfile()):continue
            n=(member.filename if iszip else member.name).removeprefix('./')
            must(n not in out,'ambiguous name '+n)
            h=hashlib.sha256()
            with (z.open(member) if iszip else z.extractfile(member)) as f:
                for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
            out[n]=h.hexdigest()
    return out
def private(root):
    files=rows(D/'received.tsv')
    must(len(files)==6,'six archive sources')
    for row in files:
        p=root/row['file']
        must(p.is_file() and not p.is_symlink() and p.parent==root and sha(p.read_bytes())==row['sha256'],'source '+p.name)
    for rev in ['rev078-artifact-kit','rev082-evidence-kit']:
        a=archive_map(root/(rev+'.zip'))
        must(a==archive_map(root/(rev+' (1).tar.gz')),'archive mismatch '+rev)
    idx={x['sha256']:x for x in rows(D/'paper_history.tsv')}
    with zipfile.ZipFile(root/'STTI2026-rev077-and-earlier.zip') as z:
        count=0
        for n in z.namelist():
            if not n.endswith('.tex'):continue
            b=z.read(n)
            x=idx[sha(b)]
            must(tex_check(b)==tuple(int(x[k]) for k in ['time_cells','loc_rows','repeat_rows','changed_rows']),n)
            count+=1
        must(count==62,'TeX count')
    with zipfile.ZipFile(root/'rev082-evidence-kit.zip') as z:
        def get(n):return z.read('rev082-evidence-kit/'+n)
        for n in ['audit_kemtls.json','audit_tls13.json','audit_5gaka.json']:
            old=json.loads(get('audit-validation/'+n))['files']
            wanted=[dict(x,path=x['old_path']) for x in rows(D/'audit_map.tsv') if x['archive_file']==n]
            must(len(old)==len(wanted) and marks(wanted)==marks(old),n)
        for side in ('client','server'):
            a=json.loads(get('measurements/fidelity_'+side+'_v2.json'))
            for tag in ('flat','structured'):
                name=Path(a.pop(tag+'_patch')).name
                a[tag+'_patch_sha256']=sha(get('patches/'+name))
            must(a==load(D/('fidelity_'+side+'.json')),'source fidelity '+side)
        base='measurements/timeout-curve/'
        other=archive_map(root/'p2a-results.tar.gz')
        match={k:h for k,h in other.items() if k.startswith(base)}
        must(len(match)==245 and all(sha(get(k))==h for k,h in match.items()),'P2-a inputs')
        for f in (R/'measurements/ablation/historical_models').glob('*.spthy'):
            must(get('models/'+f.name)==f.read_bytes(),f.name)
        must(sha(get('audit-validation/p3a-final-labels-v2.tar.gz'))==sha((root/'p3a-final-labels-v2.tar.gz').read_bytes()),'labels')
    p=root/'day6-artifact-inputs.tar.gz'
    day6=archive_map(p)
    name='measurements/day5-oom-fallback/precompute-raw.stderr'
    for tag,num in [('day3-hotspot-results',30),('day4-pl1-measurement-results',275),('day45-derivcheck-results',32),('day5-trace-results-final',49),('day55-ablation-results',83)]:
        items=archive_map(root/(tag+'.tar.gz'))
        must(len(items)==num and all(day6.get(k)==v for k,v in items.items() if k!=name),tag)
    theories=load(R/'patches/edits.json')['generated']
    for k,h in theories.items():
        if k.startswith('pl1_'):must(day6['measurements/pl1-variants/'+k[4:]]==h,k)
    a,b=rows(D/'diagnostic_copies.tsv')
    with tarfile.open(p,'r:gz') as t:
        m=next(x for x in t if x.name.removeprefix('./')==name)
        with t.extractfile(m) as f:
            must(sha(f.read(int(a['bytes'])))==a['sha256'] and m.size==int(b['bytes']) and day6[name]==b['sha256'],'diagnostic boundary')
    print('Six later sources checked. Paired archives match. Parsed 62 drafts. Verified 245 P2-a files and both diagnostic snapshots.')
if __name__=='__main__':
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('--archive-dir',type=Path)
    opts=arg.parse_args()
    try:
        public()
        if opts.archive_dir:private(opts.archive_dir)
    except (OSError,ValueError,KeyError,IndexError,tarfile.TarError,zipfile.BadZipFile) as e:
        sys.exit('History check failed: '+str(e))
