"""Read a separately authorized, independently pinned array directory and produce exact tables."""
import argparse,json,sys
from pathlib import Path
from windows import WINDOWS,sha
from replay import grid,run,HS

def validate(path,expected):
    if not __debug__:raise ValueError("Use ordinary Python with assertions enabled")
    idx=path/"index.json"
    if idx.is_symlink() or sha(idx)!=expected:raise ValueError("Wrong index digest")
    cs=json.loads(idx.read_text())["cells"];grid(cs)
    for c in cs:
        window,cap=c["window"],c["capacity"]
        if window not in WINDOWS or WINDOWS[window]["family"]!=c["family"]:raise ValueError("Unregistered window or family")
        root=path/window/str(cap)
        if set(c["files"])!={"t.npy",*(f"H{h}.npz" for h in HS)}:raise ValueError("Invalid members")
        for name,value in c["files"].items():
            p=root/name
            if path.resolve() not in p.resolve().parents or p.is_symlink() or sha(p)!=value:raise ValueError("Wrong cell member")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input",type=Path);p.add_argument("index_sha256");p.add_argument("out",type=Path)
    a=p.parse_args();validate(a.input,a.index_sha256)
    if a.out.exists():raise FileExistsError(a.out)
    run(a.input,a.out)

