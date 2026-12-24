#!/usr/bin/env python3
"""Recompute FAC Table 10, 17 and 18 cells from the recovered records."""
from pathlib import Path
from statistics import median
from collections import defaultdict
from itertools import product
import hashlib,csv,io,sys,re,json
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'next14/B1'))
from agreement import read_table,compare
H=['client_finished_running','server_finished_running','unique_running_nonces_source','cert_req_origin']
V=['baseline','client_flat','client_structured','server_flat','server_structured']
S=['secret_session_keys','mutual_entity_authentication','injective_mutual_entity_authentication','session_key_agreement']
def require(ok,what):
    if not ok: raise ValueError(what)
def rows(f):return list(csv.DictReader(f.read_text().splitlines(),delimiter='\t'))
def filehash(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def props(p):return dict(x.split('=',1) for x in p.read_text().splitlines() if '=' in x)
def historical():
    l=ROOT/'measurements/labels'
    a=read_table((l/'labels.csv').read_bytes(),'historical')
    b=read_table((ROOT/'measurements/audit/kemtls_r1r4.tsv').read_bytes(),'audit')
    c=compare(a,b)
    require(c['agreed']==191 and c['decisions']==192 and round(c['macro_kappa'],3)==0.962 and
            [(i['path'],i['rule']) for i in c['disagreements']]==[('tests/reachability.m4','R3')], 'label mismatch')
    trace=list(csv.DictReader((l/'decision_trace.csv').read_text().splitlines()))
    require(len(trace)==48 and {x['path'] for x in trace}==set(a),'trace paths')
    hist=json.loads((l/'kappa_report.json').read_text())
    for k,v in c['per_rule'].items():
        require(abs(hist['per_rule'][k]['cohen_kappa']-v['kappa'])<1e-8,k)
    return c
def check():
    rec=json.loads((ROOT/'patches/edits.json').read_text())
    imports=rows(ROOT/'docs/imports.tsv')
    imported=set()
    for i in imports:
        f=(ROOT/i['output']).resolve()
        require(ROOT in f.parents and f.is_file() and filehash(f)==i['output_sha256'],i['output'])
        key=(i['archive'],i['member'])
        require(key not in imported and re.fullmatch('[0-9a-f]{64}',i['source_sha256']),i['member'])
        imported.add(key)
    expected_edits={v['source_sha256'] for k in ('kemtls','draft21') for v in rec[k]['variants'].values()}
    require(len(expected_edits)==6 and expected_edits=={i['source_sha256'] for i in imports if i['operation']=='edit_recipe'},'edit provenance')
    expected={('PL-1',t,v,l,str(n)) for t in ('1.12.0','1.10.0') for v in V for l in (H if t=='1.12.0' else H[:2]) for n in range(1,4)}
    specs={'P2-K':(14400,[3,3,1,1]),'P2-T':(21600,[3,1,0,0]),'M-A1':(21600,[0,1,0,0]),'M-A2':(14400,[3,0,0,0])}
    for tag,(_,ns) in specs.items():
        expected.update((tag,'1.12.0',v,l,str(n)) for v in ['baseline','state_carrier'] for l,lim in zip(S,ns) for n in range(1,lim+1))
    cells=defaultdict(list)
    for tag in ('PL-1','P2-K','P2-T','matched-config'):
        folder=ROOT/'evidence'/tag
        for row in rows(folder/'runs.tsv'):
            rid=row['run_id']; v=row['variant']; l=row['lemma']; rep=row['rep']; t=row['release']
            group=tag if tag!='matched-config' else {'MA1':'M-A1','MA2':'M-A2'}[rid.split('_')[0]]
            key=(group,t,v,l,rep)
            require(key in expected and re.fullmatch(r'[a-zA-Z0-9_-]+',rid),rid)
            expected.remove(key)
            p=folder/'logs'
            se=(p/(rid+'.stderr')).read_text(); so=(p/(rid+'.summary.txt')).read_text()
            rc=int(row['rc']); wall=float(row['wall_s']); outcome=row['outcome']
            require(row['maude']=='3.5.1' and '3.5.1' in se and wall>0,rid)
            if outcome=='VERIFIED':
                hits=re.findall(r'^ +'+re.escape(l)+r' \(all-traces\): verified \((\d+) steps?\)',so,re.M)
                require(rc==0 and 'Tamarin version '+t in so and hits==[row['steps']] and
                        'Derivation checks timed out.' in so and '1 wellformedness check failed!' in so and
                        row['derivcheck_timeout_message']=='1',rid)
            else:
                require(outcome=='HEAP_LIMIT' and rc==251 and 'Heap exhausted' in se and '42949672960 bytes' in se and not so and row['derivcheck_timeout_message']=='0',rid)
            if tag=='PL-1':
                d=json.loads((p/(rid+'.json')).read_text())
                require((d['release'],d['row'],d['lemma'],str(d['repeat']),d['wall_clock_s'],d['return_code'],d['status'].upper())==(t,v,l,rep,wall,rc,outcome),rid)
                require(d['command'][1:]==['--prove='+l,'--derivcheck-timeout=30',d['model'],'+RTS','-N2','-RTS'] and d['timeout_s']==180 and row['budget_s']=='180' and row['cli_heuristic']=='unset',rid)
                theory='pl1_'+v+'.spthy'
                require((folder/'build'/(v+'.sha256')).read_text().split()[0]==rec['generated'][theory],v)
                if t=='1.10.0': require('unsupported' in se and 'unsupported' in so,rid)
            else:
                d=props(p/(rid+'.meta')); tm=(p/(rid+'.time.txt')).read_text()
                require(all(d[k]==row[k] for k in ['variant','lemma','rep','rc','outcome','heap_gib']) and d['complete']=='yes',rid)
                require(d['budget']==row['budget_s']==str(specs[group][0]) and d['heap_gib']=='40' and d['heuristic']==row['cli_heuristic']=='s',rid)
                theory=('tls_' if group in ('P2-T','M-A2') else '')+('structured' if v=='state_carrier' else 'baseline')+'.spthy'
                if tag=='matched-config':require(d['model_sha256']==rec['generated'][theory],rid)
                secs=re.search(r'Elapsed .*?: ([\d.:]+)',tm)[1].split(':')
                mem=int(re.search(r'Maximum resident set size \(kbytes\): (\d+)',tm)[1])/1048576
                require(abs(sum(60**i*float(x) for i,x in enumerate(secs[::-1]))-wall)<0.011 and abs(mem-float(row['peak_rss_gib']))<1e-6,rid)
                require(all(k in tm for k in ('--prove='+l+' ','--heuristic=s ','--stop-on-trace=dfs ','--derivcheck-timeout=30 ',v+'_security.spthy','-N1 -M40G -c20 -s',d['budget']+'s ', 'Exit status: '+str(rc))),rid)
            require(row['theory_key']==theory,rid)
            cells[group,t,v,l].append(row)
    require(not expected,expected)
    out=io.StringIO()
    wr=csv.writer(out,delimiter='\t',lineterminator='\n')
    wr.writerow(['series','version','variant','lemma','n','verified','heap_limit','derivcheck_timeout_messages','median_wall_s','median_peak_rss_gib'])
    for k,items in sorted(cells.items()):
        def mid(col):return format(median(float(x[col]) for x in items),'.2f') if items[0][col] else ''
        wr.writerow([*k,len(items),sum(r['outcome']=='VERIFIED' for r in items),sum(r['outcome']=='HEAP_LIMIT' for r in items),sum(int(r['derivcheck_timeout_message']) for r in items),mid('wall_s'),mid('peak_rss_gib')])
    return out.getvalue()
if __name__=='__main__':
    try:
        c=historical()
        result=check()
        if '--tsv' in sys.argv:sys.stdout.write(result)
        else:
            require(result==(ROOT/'docs/lemma_medians.tsv').read_text(),'median mismatch')
            print('PL-1: 90 verified. Table 18: 28 verified, 4 heap limits. Derivation warnings on all 118 verified runs.')
            print('Assisted labels: {agreed}/{decisions}, macro kappa {macro_kappa:.6f}'.format(**c))
    except (ValueError,OSError,KeyError,TypeError) as e:
        raise SystemExit(f'INCONSISTENT: {e}')
