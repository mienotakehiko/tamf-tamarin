#!/usr/bin/env python3
"""Rebuild the six changes from line edits on verified inputs, without editing the clones."""
from pathlib import Path
import argparse, json, hashlib, re, subprocess, shutil, tempfile, os
from check_patch import check
from normalize_tls13_client_state import normalize
from lemma_inventory import inventory
ROOT=Path(__file__).resolve().parents[1]
def sha(b): return hashlib.sha256(b).hexdigest()
def guard(test,item):
    if not test: raise ValueError(str(item))
def build(src,variant,files,edits):
    for name,h in files.items():
        p=src/name
        guard(p.is_file() and not p.is_symlink() and sha(p.read_bytes())==h, f'input mismatch: {p}')
        t=variant/name
        t.parent.mkdir(exist_ok=True,parents=True)
        if name not in edits:
            shutil.copyfile(p,t)
            continue
        lines=p.read_text().splitlines(True)
        for n,action,extra in reversed(edits[name]['edits']):
            i=n-1
            if action=='insert': lines[i:i]=extra
            elif action in ('comma','split'):
                remove=3 if action=='split' else 1
                guard(lines[i].endswith(' ]\n' if remove==3 else '\n'),name)
                lines[i:i+1]=[lines[i][:-remove]+',\n']+extra
            else:raise ValueError(action)
        t.write_text(''.join(lines))
        guard(sha(t.read_bytes())==edits[name]['target_sha256'],t)
def difference(a,b,n):
    p=subprocess.run(['git','-c','diff.algorithm=myers','diff','--no-index','--no-ext-diff','--no-textconv',f'-U{n}',str(a),str(b)],capture_output=True)
    guard(p.returncode==1,p.stderr)
    return p.stdout.decode().replace(str(a).lstrip('/'),'src/'+a.name).replace(str(b).lstrip('/'),'src/'+b.name).replace('a//src/', 'a/src/').replace('b//src/', 'b/src/')
def theory(d,kind):
    args=['m4','-E','-Q']+(['-DCOMPACT_LABELS'] if kind=='lemma' else ['-DPDK','-DBASIC'])
    out=subprocess.check_output(args+['-I','../','-I','../model','-I','.',kind+'.m4'],cwd=d/'lemmas',env={k:v for k,v in os.environ.items() if k!='M4PATH'}).decode()
    out=re.sub(r'\n{3,}','\n\n',out).replace('prev_','p_')
    if kind=='lemma': out=normalize(out)[0]
    return out
def materialize(ex,out):
    rec=json.loads((ROOT/'patches/edits.json').read_text())
    gen=out/'generated'
    gen.mkdir(parents=True)
    report={'patches':{},'theories':{},'checks':{}}
    for tag in ('kemtls','draft21'):
        conf=rec[tag]
        sub=conf['subtree']
        base='baseline' if tag=='kemtls' else 'tls_baseline'
        for v,entry in [(base,dict(files={})),*conf['variants'].items()]:
            dest=out/v/sub
            build(ex/conf['upstream']/sub,dest,conf['inputs'],entry['files'])
            if v!=base:
                stats={'files':len(entry['files'])}
                for n in (0,3):
                    diff=difference(out/base/sub,dest,n)
                    stats['U'+str(n)]=len(re.findall(r'^@@ ',diff,re.M))
                    stats['added']=len(re.findall(r'^\+(?!\+\+)',diff,re.M))
                    stats['removed']=len(re.findall(r'^-(?!--)',diff,re.M))
                    stats['changed']=stats['added']+stats['removed']
                    if n==3:(out/(v+'.patch')).write_text(diff)
                report['patches'][v]=stats
            builds=[]
            if tag=='kemtls' and v!='structured':builds.append(('pl1_'+v,'sources'))
            if v in ('baseline','structured'):builds.append((v,'all'))
            if tag=='draft21':builds.append((v,'lemma'))
            for stem,kind in builds:
                name=stem+'.spthy'
                text=theory(dest,kind)
                guard(sha(text.encode())==rec['generated'][name],name+' differs from the archived model digest')
                (gen/name).write_text(text)
                report['theories'][name]={'sha256':sha(text.encode()),'inventory':inventory(text,[])}
    for side in ['client','server']:
        patch=lambda t:(out/(side+'_'+t+'.patch')).read_text()
        r=check(patch('flat'),patch('structured'),"<'kdf_context', ess, nc, ns>",'KdfContext','kdf_ctx')
        guard(r['L1_same_tuple'] and r['L2_flat_lines_with_fact']=={'client':19,'server':21}[side] and r['L2_structured_clauses_found']==5 and not any(x for v in r['L3_net_new_interface_facts'].values() for x in v.values()),side)
        report['checks'][side]=r
    def source(v,name):return (out/v/'src/kemtls/model'/(name+'.m4i')).read_text()
    def fields(v):
        txt=source(v,'state').split('define(<!TLSState!>',1)[1].split('!>)',1)[0]
        return len(re.findall(r'^[a-zA-Z_]\w*,?\s+dnl',txt,re.M))
    def action(t):return [x.strip() for x in t.splitlines() if 'SessionKey(' in x]
    a,b=[source(v,'client_basic') for v in ('baseline','structured')]
    same=action(a)==action(b) and len(action(a))==1
    report['client_walkthrough']={'state_fields':[fields('baseline'),fields('structured')],'client_rules':len(re.findall(r'^rule ',b,re.M)),'same_SessionKey_line':same,'writer':re.findall(r'^rule (\w+):',b.split('kdf_ctx = <')[0],re.M)[-1]}
    guard(same and [fields('baseline'),fields('structured')]==[32,33],'walkthrough')
    guard(set(p.name for p in gen.glob('*.spthy'))==set(rec['generated']),'model set')
    return report
def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--external',type=Path,default=ROOT/'external')
    a.add_argument('--out',type=Path,default=ROOT/'work/variants')
    args=a.parse_args()
    target=args.out.resolve()
    if target.exists():raise SystemExit('Output exists. Keep it and pass a fresh --out path.')
    target.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        out=Path(tmp)/'variants'
        report=materialize(args.external.resolve(),out)
        b=(json.dumps(report,indent=2,sort_keys=True)+'\n').encode()
        guard(b==(ROOT/'patches/checks.json').read_bytes(),'patch report mismatch')
        (out/'checks.json').write_bytes(b)
        out.rename(target)
    print('Verified six edits and nine theory hashes:',target)
if __name__=='__main__':main()
