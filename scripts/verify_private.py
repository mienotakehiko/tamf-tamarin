#!/usr/bin/env python3
"""Compare original archives and referenced members. Never extract or execute them."""
import argparse,csv,hashlib,tarfile,zipfile
from collections import defaultdict
from pathlib import Path
D=Path(__file__).resolve().parents[1]/'docs'
def rows(name):return csv.DictReader((D/(name+'.tsv')).read_text().splitlines(),delimiter='\t')
def sha(stream):
    h=hashlib.sha256()
    while True:
        chunk=stream.read(1048576)
        if not chunk:return h.hexdigest()
        h.update(chunk)
def clean(n):
    while n.startswith('./'):n=n[2:]
    return n
def verify(root):
    targets=defaultdict(dict)
    for name,m,h in [('imports','member','source_sha256'),('benchmark_sources','archive_member','original_sha256')]:
        for r in rows(name): targets[r['archive']][clean(r[m])]=r[h]
    count=n=0
    for r in rows('source_archives'):
        filename=r['archive'];p=root/filename
        if p.name!=filename or not p.is_file() or p.is_symlink():raise SystemExit('Missing archive: '+filename)
        with p.open('rb') as f:
            if p.stat().st_size!=int(r['bytes']) or sha(f)!=r['sha256']:raise SystemExit('Archive mismatch: '+filename)
        n+=1
        if filename not in targets:continue
        want=targets.pop(filename)
        iszip=p.suffix=='.zip'
        with (zipfile.ZipFile(p) if iszip else tarfile.open(p,mode='r|gz')) as z:
            for item in (z.infolist() if iszip else z):
                name=clean(item.filename if iszip else item.name)
                if name not in want:continue
                with (z.open(item) if iszip else z.extractfile(item)) as stream:
                    if sha(stream)!=want.pop(name):raise SystemExit('Member mismatch: '+name)
                count+=1
        if want:raise SystemExit('Missing members in '+filename+': '+str(list(want)[:3]))
    if targets:raise SystemExit('Unlisted archive')
    print('Matched',n,'source files and',count,'referenced archive members.')
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--archive-dir',required=True,type=Path)
    verify(ap.parse_args().archive_dir)
