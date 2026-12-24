#!/usr/bin/env python3
"""Verify this candidate offline. Use --integrity-only to check the recovered subset."""
from pathlib import Path
import argparse,csv,hashlib,itertools,re,subprocess,sys
from check_records import check,historical,require,rows
R=Path(__file__).resolve().parents[1]
def safe(path,base):
    p=(base/path).resolve()
    require(base in p.parents and p.is_file() and not (base/path).is_symlink(),path)
    return p
def manifest():
    listed=set()
    for line in (R/'SHA256SUMS').read_text().splitlines():
        h,n=line.split('  ',1)
        require(n not in listed and re.fullmatch('[a-f0-9]{64}',h),n)
        listed.add(n)
        require(hashlib.sha256(safe(n,R).read_bytes()).hexdigest()==h,'bad digest '+n)
    from pin_files import files
    actual={str(p.relative_to(R)) for p in files()}
    require(actual==listed,'manifest coverage '+repr(sorted(actual^listed)[:10]))
    pins=[x.split() for x in (R/'external/frozen-commits.txt').read_text().splitlines() if x.strip() and not x.startswith('#')]
    require([p[2] for p in pins]==['627744491482c497f853f69681dc67135ffa5e30','67262370672b2cbcc461179e9d3e87eddcfcb999','82780bbaf3328a45f624ddb41e51bf75425f851c'],'unexpected external pins')
    print(len(listed),'file digests and three source pins matched.',flush=True)
def notions():
    d=R/'measurements/notions'
    if not (d/'runs.tsv').is_file():return False
    records=rows(d/'runs.tsv')
    need=set(itertools.product(['OW-CPA','IND-CPA','IND-CCA','INT-CTXT','EUF-CMA'],['raw','state_only','oracle_only','full']))
    seen=set();logs=set()
    for x in records:
        key=x['notion'],x['condition']
        require(key in need and x['rep'].isdigit() and int(x['rep'])>0 and (key,x['rep']) not in seen,'notion key')
        seen.add((key,x['rep']))
        require(x['outcome']=='VERIFIED' and float(x['wall_s'])>0 and x['rc']=='0','review Table 19 outcome')
        for n in ('model','stdout','stderr','timing'):
            f=safe(x[n],d)
            require(hashlib.sha256(f.read_bytes()).hexdigest()==x[n+'_sha256'],str(f))
            if n!='stderr':require(f.stat().st_size>0,str(f))
            if n=='stdout':
                require(f not in logs and re.search(r'\bverified\s*\(',f.read_text(errors='replace')),str(f))
                logs.add(f)
        if key[1] in ('oracle_only','full'):
            require(safe(x['oracle'],d).stat().st_size>0,'missing oracle')
    require({k for k,rep in seen}==need,'20 easy-notion cells required')
    return True
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--integrity-only',action='store_true')
    a=ap.parse_args()
    manifest()
    for script in ['tests/test_tools.py','scripts/check_records.py','scripts/check_history.py','scripts/check_followup.py'] + (['scripts/check_benchmark.py'] if a.integrity_only else []):
        subprocess.run([sys.executable,'-B',script],cwd=R,check=True)
    gaps=[]
    if not (R/'measurements/ablation/runs.tsv').is_file():
        gaps.append('Table 6: measurements/ablation/runs.tsv (48 original trials)')
    if not notions():
        gaps.append('Table 19: measurements/notions (20 model/log cells and runs.tsv)')
    else:
        subprocess.run([sys.executable,'-B','scripts/check_notions.py'],cwd=R,check=True)
    if not a.integrity_only:
        subprocess.run([sys.executable,'-B','scripts/check_benchmark.py','--strict'],cwd=R,check=True,
                       stdout=subprocess.DEVNULL)
    if a.integrity_only:
        print('Recovered subset integrity passed. This does not certify a release.')
        return 0
    if gaps:
        for g in gaps:print('MISSING',g)
        print('Release blocked. See docs/coverage.md for follow-up and additional record gaps.')
        return 1
    print('release check passed')
    print('Review provenance, actual publication permissions, warnings and manuscript scope separately.')
    return 0
if __name__=='__main__':
    try:sys.exit(main())
    except (OSError,ValueError,IndexError,KeyError,TypeError,subprocess.CalledProcessError) as e:
        print('Integrity check failed:',e,file=sys.stderr);sys.exit(2)
