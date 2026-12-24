"""Reader entry point for the five-family LAFC-Evict release."""
import argparse
import csv
import hashlib
import importlib.metadata
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
COMP = ROOT / "examples/guarded-comparison"
COV = ROOT / "examples/guarded-coverage"
sys.path[:0] = [str(COMP), str(ROOT / "reader_support")]
from release import PIN, MANIFEST, AWS, digest
KEY = "data/candidate_rows/split=test/trace_family=cloudphysics/capacity=32/horizon=4/candidate_rows.parquet"
HUB = "https://huggingface.co/datasets/SoroushVahidi/lafc-evict/resolve/" + PIN + "/"
SCORER = "76b8b86c70edcc12ccc7e94a0a0e77300a6250e2b3760d3e8daacb30f71f3841"

def check(test, reason):
    if not test:
        raise ValueError(reason)

def call(*args, env=None):
    subprocess.run([sys.executable, *map(str, args)], check=True, env=env)

def save(path, value):
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as tmp:
        json.dump(value, tmp, indent=2, allow_nan=False)
        tmp.write("\n")
    Path(tmp.name).replace(path)

def object_file(path, expected, url, offline):
    if not path.exists():
        check(not offline, "missing pinned input: " + str(path))
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
            tmp = Path(f.name)
        try:
            with urlopen(url, timeout=90) as response, tmp.open("wb") as f:
                while data := response.read(1024 * 1024):
                    f.write(data)
            check(digest(tmp) == expected, "download digest mismatch: " + path.name)
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)
    check(path.is_file() and digest(path) == expected, "invalid pinned file: " + str(path))
    return path

def inputs(cache, example, offline):
    mf = object_file(cache/"checksums.sha256", MANIFEST, HUB+"metadata/checksums.sha256", offline)
    records = {}
    for line in mf.read_text().splitlines():
        h, name = line.split(None, 1)
        key = name.removeprefix("./")
        check(key not in records, "duplicate manifest key")
        records[key] = h
    data = [k for k in records if k.startswith("data/")]
    keys = [k for k in data if k.startswith("data/candidate_rows/")]
    check(len(data) == 170 and len(keys) == 168 and KEY in keys, "unexpected v1.0 inventory")
    for k in ([KEY] if example else keys):
        object_file(cache/k, records[k], (HUB if example else AWS)+k, offline)

def example(cache, out):
    import duckdb
    sys.path.insert(0, str(ROOT/"examples"))
    from release_example import replay
    with duckdb.connect(config={"threads": 1}) as db:
        db.read_parquet(str(cache/KEY), hive_partitioning=False).create_view("part")
        # All required endpoints are inside the same historical 4096-request chunk.
        db.execute("create temp table states as select distinct decision_t,trace_family,capacity,horizon from part where decision_t between 16448 and 16453")
        rows = db.execute("select candidate_page_id,candidate_recency_rank,y_loss from part where decision_t=16448 order by candidate_recency_rank").fetchall()
        ids = tuple(str(r[0]) for r in rows)
        losses = [int(r[2]) for r in rows]
        check(len(set(ids)) == 32 and [r[1] for r in rows] == list(range(32)), "resident identities/ranks")
        ans = replay(db, "part", "states", 16448, 32, 4, ids, losses)
    check(ans.get("matched") and ans["regenerated"] == losses and len(ans["suffix"]) == 4, "unresolved label replay")
    pairs = [[i,j] for i,j in itertools.combinations(range(32), 2) if losses[i] != losses[j]]
    minimizers = [ids[i] for i,v in enumerate(losses) if v == min(losses)]
    check(len(minimizers) == len(pairs) == 31, "unexpected strict-pair or minimizer count")
    result = dict(t=16448, ordered_residents=ids, stored_losses=losses, strict_index_pairs=pairs, **ans)
    save(out/"real-example.json", result)
    print("rank\tresident\tstored\treplayed")
    for i,p in enumerate(ids):
        print(i,p,losses[i],ans["regenerated"][i],sep="\t")
    print("incoming",ans["incoming"],"suffix",*ans["suffix"],"minimizers",len(minimizers),"strict pairs",len(pairs))

def arithmetic(cells, dest, certificates):
    from recipe import FAMILIES, summary, recovery
    sys.path.insert(0, str(COV))
    from derive import reconstruct
    with cells.open(newline="") as f:
        rows = list(csv.DictReader(f))
    check(len(rows)==60 and {r["family"] for r in rows}==set(FAMILIES), "invalid cell frame")
    marks = reconstruct(rows)
    joint = [sum(int(r[f"joint_{a}{b}"]) for r in rows) for a,b in itertools.product(range(3), repeat=2)]
    margins = summary(joint, sum(int(r["total"]) for r in rows))
    out = dict(groups=marks["G"],strict=marks["N"],net=marks["numerator"],
               S1=recovery(margins,margins["total"]),S6=recovery(margins,margins["strict"]))
    save(dest/"arithmetic.json", out)
    exact = dest/"exact-inputs.json"
    save(exact, marks)
    if certificates:
        for name in ("test_exact","test_law","extension","certificates","checker"):
            d=dest/name
            d.mkdir()
            extra=[exact,dest/"certificates/certificate-states.csv",dest/"certificates/certificates.json",d/"bisection.json"] if name=="checker" else []
            call(COV/(name+".py"),*extra,env=dict(os.environ,COVERAGE_INPUT=str(exact),COVERAGE_OUTPUT=str(d)))
    print(json.dumps(out),flush=True)

def refit(cache, out):
    from refit_adapter import score
    check("GUARDED_MODELS" not in os.environ and not Path("/models.json").exists(), "guarded-refit needs a clean environment")
    run=out/"fit-run"
    call(ROOT/"reproduce.py","refit","--revision",PIN,"--cache",cache,"--out",run)
    seal=json.loads((run/"reader-output.json").read_text())
    check(set(seal)=={str(p.relative_to(run)) for p in run.rglob("*") if p.is_file() and not p.is_symlink() and p.name!="reader-output.json"}, "incomplete fit seal")
    for name,h in seal.items():
        check(digest(run/name)==h, "changed fit output: "+name)
    prov=json.loads((run/"refit/release-objects.json").read_text())
    check(prov["pin"]==PIN and prov["manifest"]==MANIFEST and len(prov["objects"])==168,"wrong training inputs")
    scored=out/"refitted"
    score(run/"refit/fits.json", seal["refit/fits.json"], COMP/"compare.py", SCORER, scored, cache)
    arithmetic(scored/"replay/joint-cells.csv",scored,True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode",choices=("smoke","example","guarded-refit","arithmetic"))
    ap.add_argument("--cache",type=Path,default=Path("public-cache"))
    ap.add_argument("--out",type=Path,default=Path("reader-results"))
    ap.add_argument("--offline",action="store_true")
    ap.add_argument("--cells",type=Path,help="joint-cells.csv produced by guarded-refit, or an explicitly supplied count table")
    ap.add_argument("--certificates",action="store_true",help="also run the S2 and S3 certificate kernels in arithmetic mode")
    a=ap.parse_args()
    if a.mode=="arithmetic" and (a.cells is None or not a.cells.is_file()):
        ap.error("arithmetic needs --cells FILE; run guarded-refit first and use its refitted/replay/joint-cells.csv")
    check(not sys.flags.optimize,"run without Python optimization")
    if a.mode=="smoke":
        call(ROOT/"reproduce.py","smoke")
        return
    check(sys.version_info[:2]==(3,11), "use the documented Python 3.11 environment")
    for line in (COMP/"requirements.txt").read_text().splitlines():
        pkg,ver=line.split("==")
        check(importlib.metadata.version(pkg)==ver,"wrong dependency: "+pkg)
    for key in ("OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","OMP_NUM_THREADS","NUMEXPR_NUM_THREADS"):
        os.environ[key]="1"
    os.environ["PYTHONDONTWRITEBYTECODE"]="1"
    out=a.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    check(not any(out.iterdir()),"choose an empty output directory")
    marker=out/".incomplete"
    marker.touch(exist_ok=False)
    if a.mode=="arithmetic":
        arithmetic(a.cells,out,a.certificates)
    else:
        cache=a.cache.resolve()
        inputs(cache,a.mode=="example",a.offline)
        if a.mode=="example":
            example(cache,out)
        else:
            refit(cache,out)
    files={str(p.relative_to(out)):digest(p) for p in sorted(out.rglob("*")) if p.is_file() and not p.is_symlink() and p!=marker}
    save(out/"seal.json",files)
    marker.unlink()
if __name__=="__main__":
    main()
