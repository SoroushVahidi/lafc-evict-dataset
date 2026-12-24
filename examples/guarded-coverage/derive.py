"""Reconstruct the marked laws from the nine guarded twice-credit bins."""
import csv,json,itertools
from pathlib import Path
from fractions import Fraction as F
KS=(32,64,128,256)
def reconstruct(rows):
    cells=[]; seen=set()
    for row in sorted(rows,key=lambda r:(r['family'],int(r['capacity']),int(r['horizon']))):
        f=row['family'];k=int(row['capacity']);h=int(row['horizon']);g=int(row['groups'])
        key=(f,k,h)
        if key in seen:raise ValueError('duplicate cell '+str(key))
        seen.add(key)
        v=[[int(row[f'joint_{i}{j}']) for j in range(3)] for i in range(3)]
        support=[sum(v[i][j] for i in range(3) for j in range(3) if i-j==step) for step in (-2,-1,0,1,2)]
        strict=sum(support);total=g*k*(k-1)//2
        if min(min(a) for a in v)<0 or g<0 or not 0<=strict<=total or strict!=int(row['strict']) or total!=int(row['total']):raise ValueError('inconsistent margins')
        if any(support[t] for t in (1,3)):raise ValueError('half-credit differences require a different support')
        if list(map(lambda key:int(row[key]),('x-2','x-1','x0','x1','x2')))!=support or F(row['net'])!=support[4]-support[0]:raise ValueError('signed margins')
        cells.append(dict(cell=len(cells),family=f,K=k,H=h,groups=g,T=k*(k-1)//2,total=total,strict=strict,positive=support[4],negative=support[0],agreement=support[2],half=0))
    families=sorted({c['family'] for c in cells})
    if len(families)!=5 or seen!=set(itertools.product(families,KS,(4,8,16))):raise ValueError('incomplete frame')
    gf={f:sum(c['groups'] for c in cells if c['family']==f) for f in families}
    G=sum(gf.values());N=sum(c['strict'] for c in cells)
    num=sum(c['positive']-c['negative'] for c in cells)
    if N<=0 or min(gf.values())<=0:raise ValueError('empty support')
    laws={}
    for design in ('S2','S3'):
        marks=[[] for _ in range(8)];agree=tied=F(0)
        for c in cells:
            f=c['family'];den=(G if design=='S2' else len(families)*gf[f])*c['T'];p=F(1,den)
            for j,count in enumerate((c['positive'],c['negative'])):
                if count:
                    marks[2*KS.index(c['K'])+j].append(dict(family=f,H=c['H'],count=count,p=str(p),mass=str(count*p),X=den if j==0 else -den))
            agree+=c['agreement']*p;tied+=(c['total']-c['strict'])*p
        probs=[sum((F(m['mass']) for m in bucket),F(0)) for bucket in marks]
        if sum(probs)+agree+tied!=1 or sum(F(m['mass'])*m['X'] for bucket in marks for m in bucket)!=num:raise ValueError('weighted law normalization or mean')
        laws[design]=dict(probabilities=list(map(str,probs)),zero=str(agree+tied),strict_agreement=str(agree),target_tie=str(tied),marks=marks)
    byk=[dict(K=k,**{field:sum(c[field] for c in cells if c['K']==k) for field in ('strict','positive','negative')}) for k in KS]
    return dict(N=N,G=G,numerator=num,family_groups=gf,cells=cells,by_K=byk,laws=laws,n=10000,z='49/25',post_hoc=True)
if __name__=='__main__':
    import sys
    with open(sys.argv[1]) as f:d=reconstruct(list(csv.DictReader(f)))
    Path(sys.argv[2]).write_text(json.dumps(d,indent=2)+'\n')

