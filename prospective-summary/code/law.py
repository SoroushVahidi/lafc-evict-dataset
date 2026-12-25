from fractions import Fraction
import numpy as np
import itertools,math
from scipy.fft import rfft,irfft,next_fast_len
CONTRASTS=('logistic-recency','HGB-recency','logistic-HGB','recency-bucket8')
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
