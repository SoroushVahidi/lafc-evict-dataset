"""Compare a sealed producer output with separately authorized references. Run after producer exit."""
import argparse,csv,hashlib,itertools,json,math,sys
from fractions import Fraction
from pathlib import Path
import numpy as np
from numba import njit
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'code'))
from windows import WINDOWS,sha
from replay import CONTRASTS,J
from full_panel import load,save,csvfile,check_files,require

@njit(cache=True)
def enumerate_counts(y,l,g):
    n,k=y.shape
    z=np.zeros((4,9),np.int64);strict=np.zeros(n,np.int64)
    for i in range(n):
        if y[i].min()==y[i].max():continue
        for a in range(k-1):
            for b in range(a+1,k):
                if y[i,a]==y[i,b]:continue
                x,bad=(a,b) if y[i,a]<y[i,b] else (b,a)
                lr,hr=l[i],g[i]
                v=2 if lr[x]>lr[bad] else int(lr[x]==lr[bad]);m=2 if hr[x]>hr[bad] else int(hr[x]==hr[bad])
                rec=2*int(x<bad);bucket=2 if x//8<bad//8 else int(x//8==bad//8)
                z[0,3*v+rec]+=1;z[1,3*m+rec]+=1;z[2,3*v+m]+=1;z[3,3*rec+bucket]+=1
                strict[i]+=1
    return z,strict

def read(p):
    with p.open(newline='') as f:return list(csv.DictReader(f))
def table(rows,fields):
    result={tuple(str(r[k]) for k in fields):r for r in rows};require(len(rows)==len(result),'duplicate '+str(fields));return result
def compare(a):
    root=a.panel;archive=a.archive;ref=a.reference;out=a.out;out.mkdir(exist_ok=True,parents=True)
    if a.partial:
        require(not (root/'panel-seal.json').exists(),'Use complete comparison on sealed panel')
    else:check_files(root,load(root/'panel-seal.json'))
    exact_key=('window','capacity','horizon','contrast');law_key=('window','contrast','design','budget')
    p3=table(read(ref/'exact.csv'),exact_key);e6=table(read(archive/'results/exact.csv'),exact_key)
    fields=['groups','pairs','strict',*J];results=[];detail=[];found=[];cellkeys=set();sums={};fail=0;array_size=0
    def arrays(w,k,h,name,x,y):
        nonlocal fail,array_size
        good=x.shape==y.shape
        if good:
            d=np.count_nonzero(x!=y);first=np.argwhere(x!=y)[0].tolist() if d else None
        else:d=max(x.size,y.size,1);first=None
        fail+=int(d);array_size+=x.size
        detail.append(dict(window=w,capacity=k,horizon=h,field=name,elements=x.size,reference_elements=y.size,mismatches=int(d),first_index=first,first_observed=int(x[tuple(first)]) if first is not None else None,first_expected=int(y[tuple(first)]) if first is not None else None))
    for w in WINDOWS:
        for k in (32,64,128,256):
            cell=root/'cells'/w/str(k)
            if not (cell/'cell.json').exists() and a.partial:continue
            cr=load(cell/'cell.json');require((cr['window'],cr['capacity'])==(w,k),'cell identity');check_files(cell,cr['files']);cellkeys.add((w,k))
            orig=archive/'cells'/w/str(k);ar=load(orig/'receipt.json');check_files(orig,ar['members'])
            t=np.load(cell/'t.npy');arrays(w,k,0,'decision_t',t,np.load(orig/'t.npy'))
            ids=np.load(cell/'ids.npy');arrays(w,k,0,'ordered_resident',ids,np.load(orig/'ids.npy'))
            lookup=table(cr['rows'],exact_key)
            for h in (4,8,16):
                with np.load(cell/f'H{h}.npz',allow_pickle=False) as v,np.load(orig/f'H{h}.npz',allow_pickle=False) as expected:
                    for n in ('y','l','g'):arrays(w,k,h,n,v[n],expected[n])
                    counts,u=enumerate_counts(v['y'],v['l'],v['g']);arrays(w,k,h,'strict_by_event',u.astype('int64'),expected['u'])
                for contrast,cc in zip(CONTRASTS,counts,strict=True):
                    key=(w,str(k),str(h),contrast);obs=lookup[key];found.append(obs);base=[len(t),len(t)*k*(k-1)//2,int(u.sum()),*map(int,cc)]
                    differences={name:sum(int(row[f])!=v for f,v in zip(fields,base)) for name,row in [('producer',obs),('E6',e6[key]),('P3-R1',p3[key])]}
                    bad=sum(differences.values());fail+=bad;results.append(dict(window=w,capacity=k,horizon=h,contrast=contrast,**differences,first_discrepancy=next((str((name,f,v,row[f])) for name,row in [('producer',obs),('E6',e6[key]),('P3-R1',p3[key])] for f,v in zip(fields,base) if int(row[f])!=v),'')))
    initial=dict(cells=len(cellkeys),remaining_cells=[(w,k) for w in WINDOWS for k in (32,64,128,256) if (w,k) not in cellkeys],exact_rows=len(found),integer_credits=9*len(found),intermediate_elements=array_size,intermediate_mismatches=sum(x['mismatches'] for x in detail),integer_comparison_errors=sum(sum(x[k] for k in ['producer','E6','P3-R1']) for x in results))
    if detail:csvfile(out/'intermediate-comparison.csv',detail)
    if results:csvfile(out/'exact-comparison.csv',results)
    if a.partial:
        save(out/'comparison.json',dict(**initial,verdict='INCOMPLETE',errors=fail));return
    require(len(found)==len(p3)==len(e6)==240 and len(cellkeys)==20,'full coverage')
    actual=table(read(root/'exact.csv'),exact_key)
    require(len(actual)==240 and all(all(int(actual[key][f])==int(r[f]) for f in fields) for key,r in table(found,exact_key).items()),'exported exact table')
    steps=read(root/'window-steps.csv');exp=read(a.steps);signedkeys=('window','family','contrast')
    require([tuple(r[f] for f in signedkeys) for r in steps]==[tuple(r[f] for f in signedkeys) for r in exp] and len(steps)==len(table(steps,signedkeys))==20,'signed-step records and order')
    step_errors=sum(int(r[f])!=int(s[f]) for r,s in zip(steps,exp,strict=True) for f in r if f not in signedkeys);fail+=step_errors
    laws=table(read(root/'laws.csv'),law_key);other=table(read(ref/'laws.csv'),law_key);original=table(read(archive/'results/conditional.csv'),law_key)
    require(laws.keys()==other.keys()==original.keys() and len(laws)==120,'probability keys')
    probs=[];maxerr=0;tol=3e-8
    for key,r in laws.items():
        row=dict(zip(law_key,key))
        for src,rr in [('P3-R1',other[key]),('E6',original[key])]:
            support_errors=sum(r[f]!=rr[f] for f in ('family','status','strict','physical','groups','pairs'));fail+=support_errors;row[src+'_support_errors']=support_errors
            d=rr['true_direction' if src=='E6' else 'direction'];direction_error=(float(r['direction']) if r['direction'] else None)!=(float(d) if d else None);fail+=int(direction_error);row[src+'_direction_error']=direction_error
            errors=[]
            for f in ('positive','negative','estimated_tie','abstain','correct','reversed'):
                x,y=r[f],rr[f]
                if not x or not y:
                    fail+=int(x!=y);row[src+'_'+f+'_definedness_error']=int(x!=y);continue
                row[src+'_'+f+'_definedness_error']=0
                error=abs(float(x)-float(y));require(math.isfinite(error),'nonfinite probability');errors.append(error)
            worst=max(errors,default=0.0);maxerr=max(maxerr,worst);row[src+'_max_abs']=worst;fail+=int(worst>tol)
        probs.append(row)
    csvfile(out/'probability-comparison.csv',probs)
    contrasts=[r for key,r in laws.items() if key[2:] == ('S6','1000')]
    defined=[r for r in contrasts if r['status']=='defined'];undefined=[(r['window'],r['contrast']) for r in contrasts if r['status']=='no_strict_target']
    wins=sum(float(r['correct'])>float(laws[(r['window'],r['contrast'],'S1','1000')]['correct']) for r in defined)
    below=[(r['window'],r['contrast']) for r in defined if float(r['correct'])<.95]
    forecasts=[r for r in read(ref/'forecast-direction.csv') if WINDOWS[r['window']]['family']=='twemcache']
    rev=[r['window'] for r in forecasts if r['design']=='S6' and r['contrast']=='logistic-recency' and r['origin']=='family' and int(laws[r['window'],r['contrast'],'S6','1000']['direction'])!=int(r['june_direction'])]
    primary=[r for r in found if r['contrast']=='logistic-recency']
    physical=sum(int(r['groups']) for r in primary if int(r['horizon'])==4);op=sum(int(r['pairs']) for r in primary);strict=sum(int(r['strict']) for r in primary)
    margins={};total=Fraction(0)
    for w in WINDOWS:
        sub=[r for r in primary if r['window']==w];den=sum(int(r['strict']) for r in sub)
        credit=sum(int(r[f'j{i}{j}'])*(i-j) for r in sub for i,j in itertools.product(range(3),repeat=2));total+=Fraction(credit,2)
        if den:margins.setdefault(WINDOWS[w]['family'],[]).append(Fraction(credit,2*den))
    pooled=100*total/strict;equal=100*sum(sum(v)/len(v) for v in margins.values())/len(margins)
    weights=load(root/'weights.json')['logistic-recency'];arch=load(ref/'gaps.json')
    weighting_match=all(Fraction(arch[key])==v==Fraction(weights[key]) for key,v in [('pooled_pp',pooled),('equal_family_pp',equal)]);fail+=int(not weighting_match)
    population_match=(physical,op,strict,len(defined),wins,len(below),len(undefined),len(set(rev)),len(margins))==(99407,2629192608,16628335,16,16,6,4,3,2) and all(WINDOWS[w]['family']=='wiki2018' for w,c in undefined);fail+=int(not population_match)
    save(out/'comparison.json',dict(**initial,verdict='MATCH' if fail==0 else 'MISMATCH',errors=fail,physical=physical,opportunities=op,strict=strict,signed_rows=20,signed_integer_errors=step_errors,signed_raw_sha256=sha(root/'window-steps.csv'),probability_rows=120,tolerance_absolute=tol,maximum_absolute_error=maxerr,defined=len(defined),weighting_match=weighting_match,population_match=population_match,s6_exceeds_s1=wins,s6_below_95=below,undefined_wiki=undefined,twemcache_reversals=rev,pooled_pp=str(pooled),equal_family_pp=str(equal),informative_families=list(margins)))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('panel','archive','reference','steps','out'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--partial',action='store_true');compare(p.parse_args())

