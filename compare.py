"""Compare a clean result directory and a freshly generated LaTeX include."""
from pathlib import Path
from hashlib import sha256
import sys

root=Path(__file__).resolve().parent
def digest(p):
    return sha256(p.read_bytes()).hexdigest()
def verify(new,tables):
    expected={p.name:digest(p) for p in (root/'results').iterdir() if p.is_file()}
    found={p.name:digest(p) for p in new.iterdir() if p.is_file()}
    changed=[f for f in sorted(set(expected)|set(found)) if expected.get(f)!=found.get(f)]
    if changed:raise RuntimeError('Results differ in '+', '.join(changed))
    if digest(tables)!=digest(root/'exhibits.tex'): raise RuntimeError('Exhibits differ')
    print(len(expected),'result files and the LaTeX exhibits match byte for byte.')
if __name__=='__main__':verify(Path(sys.argv[1]),Path(sys.argv[2]))
