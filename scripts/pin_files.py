"""List distributed files only. Exclude local runs, virtual environments and upstream clones."""
from pathlib import Path
import hashlib,os
R=Path(__file__).resolve().parents[1]
def files():
    for root,dirs,names in os.walk(R):
        path=Path(root)
        if path==R/'external':dirs.clear()
        dirs[:]=[d for d in dirs if d not in {'.git','__pycache__','.pytest_cache','.venv'} and not (path==R and d in ('work','runs','private'))]
        for name in names:
            p=path/name
            if p==R/'SHA256SUMS' or name.endswith('.pyc') or name in ('.DS_Store','.gitkeep'):continue
            if p.is_symlink() or any(x in name for x in ('\n','\r','\\')):raise ValueError(str(p))
            yield p
if __name__=='__main__':
    paths=sorted(files())
    if len({str(p).casefold() for p in paths})!=len(paths):raise SystemExit('Case collision')
    content=''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(p.relative_to(R))+'\n' for p in paths)
    (R/'SHA256SUMS').write_text(content)
    print('Pinned',len(paths),'files. Review the list before committing.')
