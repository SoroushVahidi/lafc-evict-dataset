"""Synthetic checks contain no observed requests, fitted weights or archived answers."""
import csv,json,tempfile
from pathlib import Path
import numpy as np
from windows import WINDOWS,sha,project
from score import evaluate,logistic_vs_recency,coefficients
from hgb import select_model
from replay import census,run,HS,KS,CONTRASTS,J
from array_replay import validate
from aggregate import evaluate as summarize,FIELDS
from test_replay import tests

def rejects(fn):
    try:fn()
    except (ValueError,FileNotFoundError):return
    raise AssertionError("Invalid input accepted")

def main():
    tests()
    seq=np.random.default_rng(52).integers(0,13,180,dtype=np.int32)
    x=np.random.default_rng(12).random((20,4,7))
    label=np.floor(4*x[:,:,1])
    crit,model=select_model([(x,label)],[(x,label)])
    assert crit[2] in (7,15)
    t,out=evaluate(seq,4,{h:np.arange(7.) for h in HS},{h:model for h in HS},8,40,130)
    assert len(t)==8
    for idx,pos in enumerate(t):
        ids=list(dict.fromkeys(reversed(seq[:pos])))[:4][::-1]
        for victim,old in enumerate(ids):
            for h in HS:
                state=ids.copy();state.remove(old);state.append(seq[pos]);loss=0
                for key in seq[pos+1:pos+1+h]:
                    if key in state:state.remove(key)
                    else:state.pop(0);loss+=1
                    state.append(key)
                assert out[h]["y"][idx,victim]==loss
    for h,z in out.items():np.testing.assert_array_equal(logistic_vs_recency(z["y"],z["l"]),census(z["y"],z["l"],z["g"],h)[0])
    with tempfile.TemporaryDirectory() as workspace:
        d=Path(workspace);index=[]
        for w,spec in WINDOWS.items():
            for k in KS:
                path=d/w/str(k);path.mkdir(parents=True)
                np.save(path/"t.npy",np.array([40000]))
                for h in HS:
                    y=np.zeros((1,k),dtype=np.uint8)
                    if spec["family"]!="wiki2018":y[0,-1]=1
                    rank=np.arange(1,k+1,dtype=np.uint16)[None,:]
                    np.savez_compressed(path/f"H{h}.npz",y=y,l=rank,g=rank[:,::-1])
                index.append(dict(window=w,family=spec["family"],capacity=k,files={f.name:sha(f) for f in path.iterdir()}))
        idx=d/"index.json";idx.write_text(json.dumps(dict(cells=index)))
        validate(d,sha(idx));rejects(lambda:validate(d,"0"*64))
        run(d,d/"out")
        assert len(list(csv.DictReader((d/"out/exact.csv").open())))==240
        assert len(list(csv.DictReader((d/"out/laws.csv").open())))==120
        tamper=next(d.glob("*/32/H4.npz"));tamper.write_bytes(b"bad");rejects(lambda:validate(d,sha(idx)))
        rejects(lambda:coefficients(idx,sha(idx)));rejects(lambda:project(next(iter(WINDOWS)),idx,d/"never"))
        tiny=d/"tiny.csv";roster=[dict(window="a",family="demo")]
        lines=[["a","demo",c,1,3,3,1,0,0,0,1,0] for c in CONTRASTS]
        def write(data):
            with tiny.open("w",newline="") as f:
                w=csv.writer(f);w.writerow(FIELDS);w.writerows(data)
        write(lines);laws,weight=summarize(tiny,roster);assert len(laws)==24 and all(v["pooled_pp"]=="50" for v in weight.values())
        for invalid in (lines[:-1],lines+[lines[0]],[[*lines[0][:-1],-1]]+lines[1:]):
            write(invalid);rejects(lambda:summarize(tiny,roster))
    print("SYNTHETIC_PASS literal LRU, model selection, exact counts, array schema and digests, 20-cell fixture, probability laws and weighting")
if __name__=="__main__":main()

