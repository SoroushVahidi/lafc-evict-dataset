from fractions import Fraction as F
from itertools import combinations,product
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from replay import census,law,signed,checked,grid,sha
def tests():
    y=np.array([[0,1,2,0]],dtype=np.uint8);l=np.array([[1,2,2,1]]);g=np.array([[3,1,2,2]])
    z=census(y,l,g,4);ref=np.zeros((4,9),int)
    for a,b in combinations(range(4),2):
        if y[0,a]==y[0,b]:continue
        if y[0,a]>y[0,b]:a,b=b,a
        scores=[l[0],-np.arange(4),g[0],-(np.arange(4)//8)]
        steps=[int(s[a]>s[b])+int(s[a]>=s[b]) for s in scores]
        for j,(x,v) in enumerate(((0,1),(2,1),(0,2),(1,3))):ref[j,3*steps[x]+steps[v]]+=1
    assert np.array_equal(z,ref) and sum(z[:,[1,3,5,7]].ravel())>0
    joint=[1,1,0,0,1,0,0,1,1]
    for design in ('S1','S6'):
        tickets=[s for s,n in zip(range(-2,3),signed(joint)) for _ in range(n)]+([None]*2 if design=='S1' else [])
        counts=[0]*4
        for seq in product(tickets,repeat=3):
            v=sum(x or 0 for x in seq)
            idx=3 if all(x is None for x in seq) else 0 if v>0 else 1 if v<0 else 2
            counts[idx]+=1
        got=law(joint,sum(joint)+2,design,3)
        assert got['status']=='true_tie' and got['correct'] is None
        for key,v in zip(('positive','negative','estimated_tie','abstain'),counts):assert abs(got[key]-float(F(v,len(tickets)**3)))<1e-12
    assert law([0]*9,10,'S1',3)['abstain']==1 and law([0]*9,10,'S6',3)['abstain'] is None
    with TemporaryDirectory() as temp:
        p=Path(temp)/'input';p.write_bytes(b'synthetic');h=sha(p);p.write_bytes(b'changed')
        try:checked(p,h)
        except ValueError:pass
        else:raise AssertionError('alteration accepted')
        try:checked(p.with_name('missing'),h)
        except FileNotFoundError:pass
        else:raise AssertionError('missing input accepted')
    cells=[dict(window=str(i),family='synthetic',capacity=k) for i in range(5) for k in [32,64,128,256]]
    grid(cells)
    try:grid(cells[:-1]+[cells[0]])
    except ValueError:pass
    else:raise AssertionError('duplicate accepted')
if __name__=='__main__':tests();print('Synthetic checks passed.')

