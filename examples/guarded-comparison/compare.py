import csv,hashlib,json,sys
from pathlib import Path
import duckdb
import numpy as np
import pyarrow as pa
from sklearn.linear_model import LogisticRegression
from release import catalog,acquire,digest,save,MANIFEST
from recipe import FAMILIES,guard,hist_role,selection,features,joint,summary,recovery
HERE=Path(__file__).resolve().parent
def ah(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
def write_rows(path,rows):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def process(db,files,f,k,h,mod,coef,cell_dir):
    db.execute('create or replace view src as select * from read_parquet('+str([str(p) for p in files])+',hive_partitioning=false)')
    meta=db.execute('select distinct trace_name,dataset_source,trace_family,capacity,horizon from src').fetchall()
    if len(meta)!=1 or tuple(meta[0][2:])!=(f,k,h):raise ValueError('unexpected stream keys')
    g=db.execute('select decision_t, min(split) split_name, count(*) n, count(distinct split) ns,count(distinct decision_id) ni from src group by 1 order by 1').fetchnumpy()
    t=g['decision_t'].astype('int64')
    if not ((g['n']==k)&(g['ns']==1)&(g['ni']==1)).all() or t.min()<0 or t.max()>=50000:raise ValueError('incomplete decision')
    roles=np.asarray([('train','val','test').index(s) for s in g['split_name']])
    if not np.array_equal(roles,hist_role(meta[0][0],t)):raise ValueError('historical role mismatch')
    draws=selection(t,roles,k,f) if mod=='refit' else {}
    if mod=='refit':pos=np.sort(np.concatenate([d[0] for d in draws.values()])) if draws else np.array([],dtype=int)
    else:pos=np.flatnonzero(guard(t)==2)
    selected=t[pos]
    tab=pa.table({'wanted_t':selected});db.register('wanted',tab)
    q=db.execute('select decision_t,candidate_page_id,candidate_recency_rank,recent_candidate_request_rate,recent_candidate_hit_rate,y_loss from src join wanted on decision_t=wanted_t order by decision_t,candidate_page_id')
    batches=q.fetch_record_batch(k*256)
    j=np.zeros(9,dtype=np.int64);jexample=None;count=0; samples={i:[[],[]] for i in draws}
    for batch in batches:
        v=[col.to_numpy(zero_copy_only=False).reshape(-1,k) for col in batch.columns]
        times,ids,rank,rate,hit,loss=v
        if not (np.all(times==selected[count:count+len(times),None]) and np.all(ids[:,1:]>ids[:,:-1]) and np.all(np.sort(rank,axis=1)==np.arange(k)) and np.all((loss==np.floor(loss))&(loss>=0)&(loss<=h))):raise ValueError('candidate order, ranks or labels invalid')
        x=features(rank,rate,hit,k)
        if mod=='replay':
            scores=x@coef;rr=-x[:,:,0]
            for i in np.flatnonzero(loss.min(axis=1)!=loss.max(axis=1)):
                vj=joint(loss[i],scores[i],rr[i]);j+=vj
                if jexample is None and (f,k,h)==('cloudphysics',32,8):
                    jexample=dict(trace=meta[0][0],source=meta[0][1],family=f,K=k,H=h,t=int(times[i,0]),losses=loss[i].astype(int).tolist(),minimizers=int(sum(loss[i]==loss[i].min())),**summary(vj,k*(k-1)//2))
        else:
            for role,(pick,a,b) in draws.items():
                subset=np.flatnonzero(roles[pos[count:count+len(times)]]==role)
                if not len(subset):continue
                idx=np.searchsorted(pick,pos[count+subset])
                aa=a[idx];bb=b[idx];ix=subset[:,None]
                keep=loss[ix,aa]!=loss[ix,bb]
                dif=x[ix,aa]-x[ix,bb];labels=loss[ix,aa]<loss[ix,bb]
                samples[role][0].append(dif[keep]);samples[role][1].append(labels[keep])
        count+=len(times)
    if count!=len(pos):raise ValueError('selected group count changed')
    result=dict(family=f,capacity=k,horizon=h,mask_sha256=ah(np.column_stack([t,roles,guard(t)]).astype('<i8')))
    if mod=='replay':result.update(groups=count,example=jexample,**summary(j,count*k*(k-1)//2))
    else:
        result['roles']={};arrays={}
        for role,(pick,a,b) in draws.items():
            x,y=[np.concatenate(parts) for parts in samples[role]]
            arrays['x'+str(role)]=x;arrays['y'+str(role)]=y
            result['roles'][str(role)]=dict(groups=len(pick),attempts=a.size,strict=len(y),pick=ah(pick.astype('<i8')),left=ah(a.astype('uint8')),right=ah(b.astype('uint8')),diff=ah(x),labels=ah(y))
        np.savez(cell_dir/'samples.npz',**arrays)
    db.unregister('wanted')
    return result
def fit(records):
    models={}
    for h in (4,8,16):
        stacks=[[] for _ in range(4)]
        for d,row in records:
            if row['horizon']!=h:continue
            with np.load(d/'samples.npz') as z:
                for role in (0,1):
                    if 'x'+str(role) in z:
                        stacks[2*role].append(z['x'+str(role)]);stacks[2*role+1].append(z['y'+str(role)])
        x,y,v,z=map(np.concatenate,stacks);sd=x.std(axis=0);sd[sd<1e-12]=1
        grid=[]
        for C in (.1,1.):
            lr=LogisticRegression(C=C,fit_intercept=False,max_iter=1000).fit(x/sd,y)
            if max(lr.n_iter_)>=1000:raise ValueError('nonconverged refit')
            coef=lr.coef_[0]/sd;s=v@coef
            grid.append(dict(C=C,coef=coef.tolist(),validation_loss=float(np.mean(np.logaddexp(0,s)-z*s)),iterations=int(max(lr.n_iter_))))
        models[str(h)]=dict(scale=sd.tolist(),training=len(y),validation=len(z),selected=min(grid,key=lambda m:(m['validation_loss'],m['C'])),grid=grid)
    return models
def main(mod,root):
    if mod not in ('replay','refit'):raise ValueError(mod)
    cache=root/'public-cache';manifest=catalog(cache);dst=root/mod;dst.mkdir(exist_ok=True)
    db=duckdb.connect(config={'threads':2,'memory_limit':'2GB','temp_directory':str(root/'spill')})
    model=json.loads(Path(__import__('os').environ['GUARDED_MODELS']).read_text()) if mod=='replay' else {}
    code={p.name:digest(p) for p in HERE.iterdir() if p.is_file()};rows=[]; records=[]; example=None
    for f in FAMILIES:
        for k in (32,64,128,256):
            for h in (4,8,16):
                keys=sorted(key for key in manifest if key.endswith(f'/trace_family={f}/capacity={k}/horizon={h}/candidate_rows.parquet'))
                if not keys:raise ValueError('no published partitions '+str((f,k,h)))
                d=dst/f'{f}-{k}-{h}';d.mkdir(exist_ok=True);mark=d/'checkpoint.json'
                deps=dict(source=code,mode=mod,manifest=MANIFEST,objects={key:manifest[key] for key in keys})
                if mark.exists():
                    cp=json.loads(mark.read_text())
                    if cp['dependencies']!=deps or any(digest(d/n)!=s for n,s in cp['outputs'].items()):raise ValueError('checkpoint integrity failure '+str(d))
                    row=json.loads((d/'cell.json').read_text())
                else:
                    files=[acquire(key,manifest[key],cache) for key in keys]
                    coef=np.asarray(model[str(h)]['coef']) if model else None
                    row=process(db,files,f,k,h,mod,coef,d);save(d/'cell.json',row)
                    outputs=[d/'cell.json']+([d/'samples.npz'] if mod=='refit' else [])
                    save(mark,dict(dependencies=deps,outputs={p.name:digest(p) for p in outputs}))
                records.append((d,row))
                if mod=='replay':
                    if row['example']:example=row['example']
                    rows.append({key:val for key,val in row.items() if key!='example'})
                print(mod,f,k,h,flush=True)
    if mod=='replay':
        write_rows(dst/'joint-cells.csv',rows)
        def combine(rs):
            j=[sum(row[f'joint_{a}{b}'] for row in rs) for a in range(3) for b in range(3)]
            v=summary(j,sum(row['total'] for row in rs));v['groups']=sum(row['groups'] for row in rs)
            return v
        totals=combine(rows)
        totals.update(S1=recovery(totals,totals['total']),S6=recovery(totals,totals['strict']))
        save(dst/'overall.json',totals);save(dst/'alibaba-example.json',example)
        write_rows(dst/'capacity-horizon.csv',[dict(capacity=k,horizon=h,**combine([r for r in rows if r['capacity']==k and r['horizon']==h])) for k in (32,64,128,256) for h in (4,8,16)])
    else:
        save(dst/'fits.json',fit(records));save(dst/'sampling.json',[r for _,r in records])
    save(dst/'release-objects.json',dict(pin='37173bc96de2a615455bf9713bb90d846156af29',manifest=MANIFEST,objects=manifest))
if __name__=='__main__':main(sys.argv[1],Path(sys.argv[2]).resolve())

