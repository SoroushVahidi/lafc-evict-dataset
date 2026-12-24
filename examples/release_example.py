"""Reconstruct one identifiable real suffix from public ordered LRU endpoints."""
import sys,hashlib,json,collections,itertools
from pathlib import Path
import numpy as np
import duckdb
sys.path.insert(0,str(Path(__file__).resolve().parent/"guarded-comparison"))
from recipe import selection,guard,hist_role
from release import catalog
def replay(c,cur,decision,t0,k,h,ids,loss):
    # All released full-miss times determine which intervening requests must be hits.
    # Fit no request identities to released labels. Search only legal LRU transitions.
    future=c.execute(f'SELECT decision_t FROM {decision} WHERE trace_family=? and capacity=? and horizon=? and decision_t>? ORDER BY decision_t',['cloudphysics',k,h,t0]).fetchnumpy()['decision_t']
    end=t0+h;nextpos=np.searchsorted(future,end,side='right')
    if nextpos>=len(future):return dict(status='partial',reason='no full-miss state past horizon')
    times=[t0]+list(map(int,future[:nextpos+1]));recovered={};nodes=0
    for a,b in zip(times,times[1:]):
        sts=[]
        for t in [a,b]:
            rs=c.execute(f'SELECT candidate_page_id FROM {cur} WHERE decision_t=? ORDER BY candidate_recency_rank',[t]).fetchall()
            if len(rs)!=k:return dict(status='partial',reason='next required public state outside selected partition',t=t)
            sts.append(tuple(str(x[0]) for x in rs))
        before,after=sts;new=set(after)-set(before)
        if len(new)!=1 or set(before)-set(after)!={before[0]}:return dict(status='partial',reason='no unique admission transition')
        req=new.pop();recovered[a]=req;start=before[1:]+(req,);steps=b-a-1
        if steps>12:return dict(status='partial',reason='unobserved hit sequence exceeds bounded search',steps=steps)
        solutions=[]
        def visit(state,left,path):
            nonlocal nodes
            nodes+=1
            if nodes>150000:raise OverflowError
            # At least K minus the longest prefix of target that is a subsequence of state must move.
            j=0
            for x in state:
                if j<k and x==after[j]:j+=1
            if k-j>left:return
            if not left:
                if state==after:solutions.append(path)
                return
            for x in state:
                if len(solutions)>1:return
                visit(tuple(z for z in state if z!=x)+(x,),left-1,path+(x,))
        try:visit(start,steps,())
        except OverflowError:return dict(status='partial',reason='state reconstruction search cap',nodes=nodes)
        if len(solutions)!=1:return dict(status='partial',reason='endpoint orders admit multiple hit sequences or no verified unique solution',solutions_observed=len(solutions),between=[a,b],nodes=nodes)
        recovered.update({a+i+1:x for i,x in enumerate(solutions[0])})
    suffix=[recovered[i] for i in range(t0+1,end+1)];found=[]
    for victim in ids:
        stack=[z for z in ids if z!=victim]+[recovered[t0]];miss=0
        for x in suffix:
            if x in stack:stack.remove(x)
            else:stack.pop(0);miss+=1
            stack.append(x)
        found.append(miss)
    return dict(status='compared',matched=found==loss,victims=len(ids),regenerated=found,incoming=recovered[t0],suffix=suffix,endpoint_times=times,nodes=nodes)
def write(out,name,data):
    (out/name).write_text(json.dumps(data,indent=2)+'\n')
def arrhash(a,dtype):
    return hashlib.sha256(np.asarray(a,dtype=dtype).tobytes(order='C')).hexdigest()
def run(cache,out,mode):
    cat=catalog(cache)
    with duckdb.connect(config={'threads':2,'memory_limit':'1400MB'}) as db:
        return census(db,cat,cache,out,mode)

def census(db,cat,cache,out,mode):
    files=sorted(str(cache/k) for k in cat if '/trace_family=cloudphysics/capacity=32/horizon=4/' in k)
    db.read_parquet(files,hive_partitioning=False).create_view('source')
    db.execute('create temp table times as select distinct decision_t, trace_family,capacity,horizon,split from source')
    t0=db.execute("select min(t) from (select decision_t t from source where split='test' group by 1 having min(y_loss)<max(y_loss))").fetchone()[0]
    resident=db.execute('select cast(candidate_page_id as varchar),y_loss from source where decision_t=? order by candidate_recency_rank',[t0]).fetchall()
    ids,ys=zip(*resident);ys=list(map(int,ys));assert len(set(ids))==len(ids)==32
    result=replay(db,'source','times',t0,32,4,ids,ys)
    assert result['status']=='compared' and result['matched']
    strict=[[a,b] for a,b in itertools.combinations(range(32),2) if ys[a]!=ys[b]]
    write(out,'real-example.json',dict(t=t0,ordered_residents=ids,stored_losses=ys,strict_index_pairs=strict,**result))
    info=db.execute('select decision_t,split from times order by 1').fetchall()
    t=np.array([v[0] for v in info]);roles=np.array([('train','val','test').index(v[1]) for v in info])
    pick,a,b=selection(t,roles,32,'cloudphysics')[0]
    eligible=np.flatnonzero((roles==0)&(t+16<30000))
    rng=np.random.Generator(np.random.PCG64(1053));p=np.sort(rng.choice(eligible,512,replace=False))
    state=rng.bit_generator.state
    raw=rng.integers(32,size=32768).tolist();offset=rng.integers(1,32,size=32768).tolist()
    ab=np.array([sorted([i,(i+j)%32]) for i,j in zip(raw,offset)]).reshape(512,64,2)
    assert np.array_equal(p,pick) and np.array_equal(a,ab[:,:,0]) and np.array_equal(b,ab[:,:,1])
    rng.bit_generator.state=state;tri=np.array(list(itertools.combinations(range(32),2)))[rng.integers(496,size=(512,64))]
    v=db.execute('select y_loss from source where decision_t in (select unnest(?)) order by decision_t,candidate_page_id',[t[p].tolist()]).fetchnumpy()['y_loss'].reshape(512,32)
    ix=np.arange(512)[:,None]
    write(out,'tickets.json',dict(groups=len(p),attempts=a.size,pick=arrhash(p,'<i8'),left=arrhash(a,'u1'),right=arrhash(b,'u1'),strict=int(np.sum(v[ix,a]!=v[ix,b])),triangular_strict=int(np.sum(v[ix,tri[:,:,0]]!=v[ix,tri[:,:,1]])),changed=int(np.any(ab!=tri,axis=2).sum())))
    if mode=='example':return
    ledger=[];seen=set()
    for key in sorted(cat):
        db.read_parquet(str(cache/key),hive_partitioning=False).create_view('part',replace=True)
        r=db.execute('select distinct trace_name,dataset_source,trace_family,capacity,horizon,split from part').fetchall()
        if len(r)!=1 or r[0] in seen:raise ValueError('duplicate or ambiguous partition keys')
        seen.add(r[0]);k=r[0][3]
        ct,unique=db.execute('select count(*),count(distinct (decision_t,candidate_page_id)) from part').fetchone()
        if ct!=unique:raise ValueError('duplicate candidate key')
        n,small,big,strict=db.execute('with hist as (select decision_t,y_loss,count(*) n from part group by 1,2), g as (select decision_t,sum(n) k,(sum(n)*sum(n)-sum(n*n))//2 u from hist group by 1) select count(*),min(k),max(k),sum(u) from g').fetchone()
        assert small==big==k and n*k==ct
        ledger.append(dict(key=key,rows=ct,strict=int(strict),groups=n))
    manifest=(cache/'checksums.sha256').read_text().splitlines()
    objects=sum(line.split(None,1)[1].removeprefix('./').startswith('data/') for line in manifest)
    write(out,'census.json',dict(data_objects=objects,candidate_partitions=len(cat),rows=sum(v['rows'] for v in ledger),strict=sum(v['strict'] for v in ledger),partitions=ledger))
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
