import itertools
from fractions import Fraction as F
from derive import reconstruct,KS
from extension import binomial_prefix
from base import I,S,dec
def tests():
    rows=[]
    for f,k,h in itertools.product(range(5),KS,(4,8,16)):
        g=f+1; positive=int(f==2 and k==64);neg=int(f==4 and k==32)
        row=dict(family=str(f),capacity=k,horizon=h,groups=g,total=g*k*(k-1)//2,strict=positive+neg+1,net=positive-neg)
        row.update({f'joint_{i}{j}':0 for i in range(3) for j in range(3)})
        row.update(joint_20=positive,joint_02=neg,joint_00=1,x2=positive,x0=1)
        row.update({'x-2':neg,'x1':0,'x-1':0});rows.append(row)
    # Include a full group cell with no strict support.
    rows[0].update(strict=0,joint_00=0,x0=0)
    d=reconstruct(rows)
    for design,law in d['laws'].items():
        for bucket in law['marks']:
            for mark in bucket:
                cap=64 if mark['X']>0 else 32; T=cap*(cap-1)//2
                gf=12*(int(mark['family'])+1);den=(sum(12*i for i in range(1,6)) if design=='S2' else 5*gf)*T
                assert abs(mark['X'])==den and F(mark['p'])==1/F(den)
                assert F(mark['p'])!=1/F(4*den)
                if design=='S3' and mark['family']=='4':assert den!=d['G']*T
        assert F(law['zero'])==F(law['strict_agreement'])+F(law['target_tie'])
    for altered in (rows+[rows[0]],rows[:-1],[dict(rows[0],strict=1,joint_10=1,**{'x1':1})]+rows[1:]):
        try:reconstruct(altered)
        except ValueError:pass
        else:raise AssertionError('malformed support accepted')
    n=5;q=F(1,3);D=2
    exact=sum(F(1,3)**sum(s)*F(2,3)**(n-sum(s)) for s in itertools.product((0,1),repeat=n) if sum(s)>D)
    prefix=binomial_prefix(n,q,D)
    assert F(S-prefix.hi,S)<=exact<=F(S-prefix.lo,S) and exact>0
    assert F(dec(exact,3))<=exact<=F(dec(exact,3,True)) and F(dec(exact,3))<exact
    print('Family marks, all-capacity denominators, zero-strict groups, half-credit and duplication rejections, directed rounding and binomial tail verified.')
if __name__=='__main__':tests()

