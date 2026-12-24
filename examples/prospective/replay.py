import csv,hashlib,itertools,json,math,re,sys
from fractions import Fraction
from pathlib import Path
import numpy as np
from scipy.fft import rfft,irfft,next_fast_len
KS=(32,64,128,256)
HS=(4,8,16)
CONTRASTS=('logistic-recency','HGB-recency','logistic-HGB','recency-bucket8')
J=[f'j{i}{j}' for i in range(3) for j in range(3)]
def sha(p):
    with p.open('rb') as handle:return hashlib.file_digest(handle,'sha256').hexdigest()
def save(p,obj):
    q=p.with_suffix('.part');q.write_text(json.dumps(obj,indent=2,allow_nan=False)+'\n');q.replace(p)
def table(p,rows):
    q=p.with_suffix('.part')
    with q.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    q.replace(p)
def checked(p,digest):
    if sha(p)!=digest:raise ValueError('input checksum '+p.name)
def grid(cells):
    keys=[(c['window'],c['capacity']) for c in cells]
    windows={w for w,k in keys}
    if len(keys)!=20 or len(windows)!=5 or set(keys)!=set(itertools.product(windows,KS)):raise ValueError('incomplete or duplicate key')
    for w in windows:
        if not re.fullmatch('[A-Za-z0-9_-]+',w) or len({c['family'] for c in cells if c['window']==w})!=1:raise ValueError('window identity')
def census(y,l,g,h):
    n,k=y.shape
    if l.shape!=y.shape or g.shape!=y.shape or any(a.dtype.kind not in 'ui' for a in (l,g,y)):raise ValueError('array schema')
    if (y>h).any() or (y<0).any() or any(((a<1)|(a>k)).any() for a in (l,g)):raise ValueError('loss or rank range')
    counts=np.zeros((4,9),dtype=np.int64); strict=0
    for row in np.flatnonzero(y.max(axis=1)!=y.min(axis=1)):
        cost=y[row];lr=l[row];hr=g[row]
        levels,freq=np.unique(cost,return_counts=True)
        strict+=k*(k-1)//2-int(np.sum(freq*(freq-1)//2))
        for v in levels[:-1]:
            lo=np.flatnonzero(cost==v)[:,None];hi=np.flatnonzero(cost>v)[None,:]
            def credit(a,b):return (a>b).astype('int8')+(a>=b)
            a=credit(lr[lo],lr[hi]);b=2*(lo<hi);c=credit(hr[lo],hr[hi]);d=credit(-(lo//8),-(hi//8))
            for j,(s,t) in enumerate(((a,b),(c,b),(a,c),(b,d))):
                counts[j]+=np.bincount((3*s+t).ravel(),minlength=9)
    if not np.all(counts.sum(axis=1)==strict):raise ValueError('strict marginal mismatch')
    return counts
def signed(z):
    return [sum(int(z[3*i+j]) for i,j in itertools.product(range(3),repeat=2) if i-j==v) for v in range(-2,3)]
def gap(z):
    strict=sum(z)
    return Fraction(sum(i*c for i,c in zip(range(-2,3),signed(z))),2*strict) if strict else None
def law(z,total,design,B):
    strict=sum(z);g=gap(z);direction=(int(g>0)-int(g<0)) if g is not None else None
    out=dict(status='no_strict_target' if g is None else ('true_tie' if direction==0 else 'defined'),direction=direction,positive=None,negative=None,estimated_tie=None,abstain=None,correct=None,reversed=None)
    if strict==0:
        if total and design=='S1':out.update(positive=0.,negative=0.,estimated_tie=0.,abstain=1.)
        return out
    weights=np.array(signed(z),dtype=np.longdouble)
    if design=='S1':weights[2]+=total-strict
    elif design!='S6':raise ValueError(design)
    empty=math.exp(B*math.log1p(-strict/total)) if design=='S1' and strict<total else 0.
    length=next_fast_len(4*B+1)
    coeff=irfft(rfft(weights/weights.sum(),length)**B,length)[:4*B+1]
    if abs(coeff.sum()-1)>3e-8 or coeff.min() < -3e-8:raise ValueError('Fourier normalization')
    neg,pos,tie=map(float,(coeff[:2*B].sum(),coeff[2*B+1:].sum(),coeff[2*B]-empty))
    if min(neg,pos,tie)<-3e-8:raise ValueError('negative event probability')
    neg,pos,tie=[min(1.,max(0.,x)) for x in (neg,pos,tie)]
    assert abs(neg+pos+tie+empty-1)<3e-8
    out.update(negative=neg,positive=pos,estimated_tie=tie,abstain=empty,correct=pos if direction==1 else neg if direction==-1 else None,reversed=neg if direction==1 else pos if direction==-1 else None)
    return out
def run(inp,out):
    out.mkdir(exist_ok=True,parents=True)
    index=json.loads((inp/'index.json').read_text());cells=index['cells'];grid(cells)
    version=sha(Path(__file__));rows=[]
    for c in cells:
        w,f,k=c['window'],c['family'],c['capacity'];base=inp/w/str(k);files=c['files']
        assert set(files)=={'t.npy',*(f'H{h}.npz' for h in HS)}
        for name,digest in files.items():checked(base/name,digest)
        target=out/f'{w}-{k}.json';seal=target.with_suffix('.sha256')
        if seal.exists():
            checked(target,seal.read_text().strip());r=json.loads(target.read_text());assert r['input']==c and r['code']==version
        else:
            t=np.load(base/'t.npy',allow_pickle=False)
            assert t.ndim==1 and t.dtype.kind in 'ui' and np.all(np.diff(t.astype('int64'))>0) and np.all((t>=40000)&(t<49984))
            new=[]
            for h in HS:
                with np.load(base/f'H{h}.npz',allow_pickle=False) as raw:
                    assert set(raw.files)=={'y','l','g'};y=raw['y'];assert y.shape==(len(t),k)
                    z=census(y,raw['l'],raw['g'],h)
                for contrast,v in zip(CONTRASTS,z):
                    bins=list(map(int,v));value=gap(bins)
                    new.append(dict(window=w,family=f,capacity=k,horizon=h,contrast=contrast,groups=len(t),pairs=len(t)*k*(k-1)//2,strict=sum(bins),**dict(zip(J,bins)),gap_fraction=str(value) if value is not None else None))
            r=dict(input=c,code=version,rows=new);save(target,r);s=seal.with_suffix('.tmp');s.write_text(sha(target));s.replace(seal)
        rows.extend(r['rows']);print('CELL_VERIFIED',w,k,len(r['rows']),flush=True)
    table(out/'exact.csv',rows);laws=[];window_gaps=[]
    for w,contrast in itertools.product(sorted({r['window'] for r in rows}),CONTRASTS):
        part=[r for r in rows if r['window']==w and r['contrast']==contrast]
        assert len(part)==12
        z=[sum(r[j] for r in part) for j in J];total=sum(r['pairs'] for r in part);f=part[0]['family']
        if contrast==CONTRASTS[0] and gap(z) is not None:window_gaps.append((f,w,gap(z),sum(z)))
        for design,B in itertools.product(('S1','S6'),(1000,10000,100000)):
            laws.append(dict(window=w,family=f,contrast=contrast,design=design,budget=B,physical=sum(r['groups'] for r in part if r['horizon']==4),groups=sum(r['groups'] for r in part),strict=sum(z),pairs=total,**law(z,total,design,B)))
    table(out/'laws.csv',laws)
    chrono=[v for v in window_gaps if v[0]!='wiki2018']
    families=sorted({v[0] for v in chrono});den=sum(v[3] for v in chrono)
    means={f:sum(v[2] for v in chrono if v[0]==f)/sum(v[0]==f for v in chrono) for f in families}
    pooled=sum(v[2]*v[3] for v in chrono)/den if den else None;equal=sum(means.values())/len(means) if means else None
    save(out/'gaps.json',dict(windows=[dict(family=f,window=w,gap=str(g),strict=u) for f,w,g,u in window_gaps],family_gaps={f:str(v) for f,v in means.items()},pooled_pp=str(100*pooled) if den else None,equal_family_pp=str(100*equal) if means else None))
    save(out/'reader-seal.json',dict(code=version,input=sha(inp/'index.json'),files={n:sha(out/n) for n in ['exact.csv','laws.csv','gaps.json']},cell_receipts={p.name:sha(p) for p in sorted(out.glob('*.sha256'))}))
if __name__=='__main__':
    from test_replay import tests
    tests();run(Path(sys.argv[1]),Path(sys.argv[2]))

