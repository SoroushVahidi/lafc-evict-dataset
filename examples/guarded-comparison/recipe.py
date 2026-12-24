import hashlib,math
import numpy as np
from scipy.stats import binom
FAMILIES=('cloudphysics','metacdn','metakv','twemcache','wiki2018')
def guard(t):
    role=np.searchsorted([30000,40000],t,side='right')
    return np.where(t+16<np.array([30000,40000,50000])[role],role,-1)
def hist_role(trace,t):
    roles=[]
    for c in range(13):
        n=int(hashlib.sha256(f'7|trace={trace}|chunk={c}'.encode()).hexdigest()[:8],16)%100
        roles.append(0 if n<70 else 1 if n<85 else 2)
    return np.asarray(roles)[t//4096]
def selection(t,roles,k,f):
    rng=np.random.Generator(np.random.PCG64(1021+800*FAMILIES.index(f)+k))
    out={}
    for role,cap in [(0,512),(1,256)]:
        eligible=np.flatnonzero((guard(t)==role)&(roles==role))
        if not len(eligible):continue
        pick=np.sort(rng.choice(eligible,min(len(eligible),cap),replace=False))
        a=rng.integers(k,size=len(pick)*64)
        b=(a+rng.integers(1,k,size=len(a)))%k
        out[role]=(pick,np.minimum(a,b).reshape(-1,64),np.maximum(a,b).reshape(-1,64))
    return out
def validate_group(ids,r):
    if len(ids)!=len(r) or any(a>=b for a,b in zip(ids,ids[1:])) or not np.array_equal(np.sort(r),np.arange(len(r))):raise ValueError('ordered public IDs or recency ranks invalid')
def features(rank,q,b,k):
    r=np.asarray(rank,dtype='float64');age=r/(k-1);lr=1-age
    x=np.stack([r,age,lr,r==0,lr-1,q,b],axis=-1)
    if not np.isfinite(x).all():raise ValueError('nonfinite features')
    return x
def joint(loss,logit,recency):
    # Iterate unequal cost levels. Each pair has one orientation, cheaper resident first.
    bins=np.zeros(9,dtype=np.int64)
    for level in np.unique(loss)[:-1]:
        better=np.flatnonzero(loss==level);worse=np.flatnonzero(loss>level)
        def twice(s):
            a=s[better,None];b=s[worse];return 2*(a>b).astype(np.int8)+(a==b)
        bins+=np.bincount((3*twice(logit)+twice(recency)).ravel(),minlength=9)
    return bins
def summary(j,total):
    j=np.asarray(j,dtype=np.int64).reshape(3,3);strict=int(j.sum())
    credit=np.arange(3)
    l=int(credit@j.sum(1));r=int(credit@j.sum(0))
    d=credit[:,None]-credit
    return dict(strict=strict,total=int(total),target_ties=int(total)-strict,logistic_credit=l/2,recency_credit=r/2,net=(l-r)/2,gap=(l-r)/(2*strict) if strict else None,logistic_pred_ties=int(j[1,:].sum()),recency_pred_ties=int(j[:,1].sum()),unequal=int(j[d!=0].sum()),**{f'x{v}':int(j[d==v].sum()) for v in range(-2,3)},**{f'joint_{a}{b}':int(j[a,b]) for a in range(3) for b in range(3)})
def recovery(row,den,n=1000):
    if not den or not row['net']:return None
    counts=np.array([row[f'x{i}'] for i in range(-2,3)],dtype=float)
    counts[2]+=den-row['strict']
    if row['net']<0:counts=counts[::-1]
    if counts[1]==counts[3]==0:
        d=np.arange(n+1);p=(counts[0]+counts[4])/den
        return float(binom.pmf(d,n,p) @ binom.sf(d//2,d,counts[4]/(counts[0]+counts[4])))
    law=np.array([1.])
    for _ in range(n):law=np.convolve(law,counts/den)
    return float(law[2*n+1:].sum())

