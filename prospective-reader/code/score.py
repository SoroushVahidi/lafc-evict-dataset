"""Generate prospective state losses and ranks from registered request windows."""
import argparse
import csv
import hashlib
import json
import os
import tempfile
from pathlib import Path
import joblib
import numpy as np
from scipy.stats import rankdata
from windows import WINDOWS, sha
from states import states
from kernel import costs
from hgb import features, train
from replay import census

H=(4,8,16)
K=(32,64,128,256)
def coefficients(path,expected):
    if sha(path)!=expected:
        raise ValueError("Model digest mismatch")
    obj=json.loads(path.read_text())
    if set(obj)!={"4","8","16"}:
        raise ValueError("Incomplete horizons")
    coef={}
    for h in H:
        fit=obj[str(h)]
        if "grid" in fit:
            grid=fit["grid"]
            if [r["C"] for r in grid]!=[0.1,1.] or any(not np.isfinite(r["validation_loss"]) for r in grid) or fit["selected"]!=min(grid,key=lambda r:(r["validation_loss"],r["C"])):
                raise ValueError("Invalid public refit selection")
            fit=fit["selected"]
        else:
            raise ValueError("Expected newly fitted public logistic grid")
        v=np.asarray(fit["coef"],dtype=float)
        if v.shape!=(7,) or not np.all(np.isfinite(v)):
            raise ValueError("Invalid logistic vector")
        coef[h]=v
    return coef

def evaluate(seq,k,coef,boosters,limit=None,lo=40000,hi=49984,with_state=False):
    t,ids,_,rates=states(seq,k,"LRU",lo,hi)
    if limit is not None:
        t,ids,rates=t[:limit],ids[:limit],rates[:limit]
    yy=np.empty((len(t),k,3),dtype=np.uint8)
    for i,pos in enumerate(t):
        yy[i]=costs(ids[i],np.arange(k),seq[pos],seq[pos+1:pos+17],True)
    result={}
    for j,h in enumerate(H):
        ls=np.empty((len(t),k),dtype=np.uint16)
        gs=np.empty_like(ls) if boosters else None
        for i in range(0,len(t),128):
            x=features(rates[i:i+128])
            ls[i:i+128]=rankdata(x@coef[h],method="dense",axis=1)
            if boosters:
                predicted=boosters[h].predict(x.reshape(-1,7)).reshape(x.shape[:-1])
                gs[i:i+128]=rankdata(-np.round(predicted,9),method="dense",axis=1)
        result[h]={"y":yy[:,:,j],"l":ls}
        if gs is not None:result[h]["g"]=gs
    return (t,result,ids) if with_state else (t,result)

def logistic_vs_recency(losses,ranks):
    bins=np.zeros(9,dtype=np.int64)
    for cost,rank in zip(losses,ranks,strict=True):
        if cost.min()==cost.max():
            continue
        a,b=np.where(cost[:,None]<cost)
        logistic=(rank[a]>rank[b]).astype(np.int8)+(rank[a]>=rank[b])
        recency=2*(a<b)
        bins+=np.bincount(3*logistic+recency,minlength=9)
    return bins

