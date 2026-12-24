import numpy as np
from recipe import guard,selection,joint,validate_group,recovery,summary
def main():
    # Exact ties, reversed score polarity and half credit.
    y=np.array([0,1,2]);a=np.array([1.,1.,0.]);r=np.array([0.,1.,2.])
    j=joint(y,a,r).reshape(3,3)
    assert j[1,0]==1 and j[2,0]==2 and j.sum()==3
    assert not np.array_equal(j,joint(y,-a,r).reshape(3,3))
    assert np.array_equal(j,joint(y[::-1],a[::-1],r[::-1]).reshape(3,3))
    try:validate_group(['z','a'],[0,1])
    except ValueError:pass
    else:raise AssertionError('misordered identifiers accepted')
    t=np.array([50,100,30010,30100]);roles=np.array([0,0,1,1]);draws=selection(t,roles,32,'cloudphysics')
    rng=np.random.Generator(np.random.PCG64(1053))
    for role,start in [(0,0),(1,2)]:
        pick=np.sort(rng.choice(np.arange(start,start+2),2,replace=False));a=rng.integers(32,size=128);b=(a+rng.integers(1,32,size=128))%32
        p,l,h=draws[role]
        assert np.array_equal(p,pick) and np.array_equal(l.ravel(),np.minimum(a,b)) and np.array_equal(h.ravel(),np.maximum(a,b))
        assert np.all(l<h) and not np.array_equal(l.ravel(),a)
    assert guard(np.array([29983,29984,39983,39984,49983,49984])).tolist()==[0,-1,1,-1,2,-1]
    v=summary(j,3);assert v['net']==2.5 and recovery(v,3,n=1)==1.
if __name__=='__main__':main();print('Ordering, tickets, sign, half-credit and boundary tests passed.')

