"""Reconstruct the seven-feature training panel from pinned public v1.0 candidate rows."""
import hashlib
from pathlib import Path
import duckdb
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor

FAMILIES=("cloudphysics","metacdn","metakv","twemcache","wiki2018")
CAPS=(32,64,128,256)
MANIFEST="d0270be00b9230400f17770f75d6f2d5fb1db6c17804f969803db7c59fbd2491"

def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def features(rates):
    k=rates.shape[1]
    rank=np.arange(k)
    age=rank/(k-1)
    recency=1.-age
    q,b=rates.transpose(2,0,1)
    return np.stack(np.broadcast_arrays(rank,age,recency,rank==0,recency-1.,q,b),axis=-1)

def inventory(cache):
    mf=cache/"checksums.sha256"
    if digest(mf)!=MANIFEST:
        raise ValueError("Wrong public data manifest")
    items={}
    for row in mf.read_text().splitlines():
        sha,name=row.split(None,1)
        name=name.removeprefix("./")
        if name.startswith("data/candidate_rows/"):
            if name in items or ".." in Path(name).parts or digest(cache/name)!=sha:
                raise ValueError("Invalid candidate partition")
            items[name]=cache/name
    if len(items)!=168:
        raise ValueError("Expected 168 candidate partitions")
    return items

def panel(db,items,f,k,h,rng):
    def files(horizon):
        return [str(path) for n,path in sorted(items.items()) if f"/trace_family={f}/capacity={k}/horizon={horizon}/" in n]
    # E1 takes rates from H4, labels from H, and visits all splits in chronological order.
    db.read_parquet(files(4),hive_partitioning=False).create_view("rates",replace=True)
    db.read_parquet(files(h),hive_partitioning=False).create_view("labels",replace=True)
    t=db.sql("select distinct decision_t from rates order by decision_t").fetchnumpy()["decision_t"]
    result=[]
    for lo,hi,cap in [(0,30000,320),(30000,40000,128)]:
        choices=np.flatnonzero((t>=lo)&(t+16<hi))
        wanted=t[np.sort(rng.choice(choices,min(len(choices),cap),replace=False))]
        if not len(wanted):
            result.append(None)
            continue
        query="""select r.decision_t,r.candidate_recency_rank,r.recent_candidate_request_rate,
                 r.recent_candidate_hit_rate,l.y_loss from rates r join labels l using(decision_t,candidate_recency_rank,candidate_page_id)
                 where r.decision_t in (select unnest(?)) order by r.decision_t,r.candidate_recency_rank"""
        a=db.execute(query,[wanted.tolist()]).fetchnumpy()
        times,ranks,q,b,y=(v.reshape(-1,k) for v in a.values())
        if not np.all(times==wanted[:,None]) or not np.all(ranks==np.arange(k)) or not np.isfinite(q).all() or not np.isfinite(b).all() or not np.all((y>=0)&(y<=h)&(y==np.floor(y))):
            raise ValueError("Missing, nonfinite or misordered training groups")
        result.append((features(np.stack([q,b],axis=-1)),y.astype(float),wanted))
    return result

def select_model(training,validation):
    x=np.concatenate([a.reshape(-1,7) for a,_ in training])
    y=np.concatenate([b.ravel() for _,b in training])
    trials=[]
    for leaves in (7,15):
        model=HistGradientBoostingRegressor(max_leaf_nodes=leaves,max_iter=80,early_stopping=False,random_state=7).fit(x,y)
        regrets=[];cell_errors=[]
        for a,b in validation:
            pred=model.predict(a.reshape(-1,7)).reshape(b.shape)
            winner=np.argmin(np.round(pred,9),axis=1)
            regrets.extend(b[np.arange(len(b)),winner]-b.min(axis=1))
            cell_errors.append(np.mean(abs(pred-b)))
        trials.append(((float(np.mean(regrets)),float(np.mean(cell_errors)),leaves),model))
    return min(trials,key=lambda trial:trial[0])

def train(cache):
    items=inventory(cache);models={};choices={}
    with duckdb.connect(config={"threads":1}) as db:
        for h in (4,8,16):
            rng=np.random.default_rng(20261222);training=[];validation=[]
            for f in FAMILIES:
                for k in CAPS:
                    tr,va=panel(db,items,f,k,h,rng)
                    if f==FAMILIES[0] and k==32:print("PUBLIC_CELL_TICKETS",h,f,k,len(tr[2]),len(va[2]),flush=True)
                    if tr:training.append(tr[:2])
                    if va:validation.append(va[:2])
            print("PUBLIC_TRAINING_PANEL",h,len(training),len(validation),flush=True)
            choices[h],models[h]=select_model(training,validation)
            print("PUBLIC_BOOSTER_SELECTED",h,choices[h],flush=True)
    return models,choices
