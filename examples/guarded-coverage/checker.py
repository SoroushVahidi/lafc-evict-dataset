#!/usr/bin/env python3
"""Standalone second certificate implementation: stdlib only; no scientific imports."""
import json,csv,sys,math
from fractions import Fraction as F
from decimal import Decimal,localcontext,ROUND_FLOOR,ROUND_CEILING
from pathlib import Path

def strict(b,v,e,u):
 # Independent radical elimination: first isolate b sqrt(u) from e.
 if b<=0 or b*b*u<=e:return False
 c=b*b*u+e-v*(1-u)
 return c<=0 or c*c<4*b*b*u*e
# Equivalent predicate for failure of the preceding feasible inequality.
def above(b,v,e,u):
 if b<=0:return False
 # b sqrt(u) > sqrt(v(1-u))+sqrt(e).
 left=b*b*u-e-v*(1-u)
 return left>0 and left**2>4*e*v*(1-u)
def bracket(b,v,e):
 if b<=0 or b*b<=e:return F(1),F(1)
 lo=F(0);hi=F(1)
 for _ in range(180):
  mid=(lo+hi)/2
  if above(b,v,e,mid):hi=mid
  else:lo=mid
 return lo,hi
def dc(q):return Decimal(q.numerator)/Decimal(q.denominator)
def dpow(x,n):
 out=Decimal(1)
 while n:
  if n&1:out*=x
  n//=2
  if n:x*=x
 return out
def calculate(data,design,rounding):
 p=list(map(F,data['laws'][design]['probabilities']));q0=F(data['laws'][design]['zero']);n=data['n'];t=n*data['numerator'];marks=data['laws'][design]['marks'];mu=[];v=[];ss=[]
 for j in range(4):
  a=sum(F(z['count'])*F(z['p'])*z['X'] for z in marks[j])/p[j];b=sum(F(z['count'])*F(z['p'])*z['X']**2 for z in marks[j])/p[j];mu.append(a);ss.append(b);v.append(b-a*a)
 totals={10:Decimal(0),16:Decimal(0)};checks=0
 with localcontext() as ctx:
  ctx.prec=90;ctx.rounding=rounding
  # Different recurrence: category counts use common rational denominator and multinomial coefficients.
  den=math.lcm(*(x.denominator for x in p[:4]));weights=[int(x*den) for x in p[:4]]
  for d in range(2,17):
   coeff=F(math.comb(n,d),den**d);zero=dpow(dc(q0),n-d)
   for a in range(d+1):
    for b in range(d-a+1):
     for c in range(d-a-b+1):
      x=(a,b,c,d-a-b-c);integer=math.factorial(d)
      integer=math.factorial(d)//math.prod(math.factorial(k) for k in x)*math.prod(weights[j]**x[j] for j in range(4))
      mean=sum(x[j]*mu[j] for j in range(4));var=sum(x[j]*v[j] for j in range(4));EQ=sum(x[j]*ss[j] for j in range(4));gap=t-mean;e=F(2401,625)*(n*EQ-mean**2-var)/(n-1)
      if design=='S2':
       fail=gap>0 and F(625*(n-1))*gap**2>2401*(n*EQ-mean**2);u=F(0 if fail else 1)
      else:
       if gap<=0 or gap**2<=e:u=F(1)
       else:
        # Linear grid scan is independent of the primary binary search.
        k=next(k for k in range(1,1001) if above(gap,var,e,F(k,1000)));u=F(k,1000)
      term=dc(coeff*integer*(1-u))*zero
      totals[16]+=term
      if d<=10:totals[10]+=term
      checks+=1
 return totals,checks

def verify(input_file,states_file,certificate_file):
 data=json.load(open(input_file));saved=json.load(open(certificate_file));summaries=[]
 for design in ['S3']:
  lower,count=calculate(data,design,ROUND_FLOOR);upper,_=calculate(data,design,ROUND_CEILING)
  for d in [10,16]:
   old=next(x for x in saved if x['design']==design and x['d_max']==d)['grid_bound'];assert max(F(lower[d]),F(old['lower']))<=min(F(upper[d]),F(old['upper']))
   summaries.append(dict(design=design,d_max=d,lower=str(lower[d]),upper=str(upper[d]),states=count))
 with open(states_file) as f:
  for row in csv.DictReader(f):
   if row['design']!='S3':continue
   b=F(row['b']);v=F(row['variance_A']);e=F(row['e2']);lo,hi=bracket(b,v,e);assert max(lo,F(row['root_lower']))<=min(hi,F(row['root_upper']))
 return dict(second_implementation=True,decimal_directed_precision=90,common_denominator_recurrence=True,root_bisection_bits=180,summary=summaries)
if __name__=='__main__':
 if len(sys.argv)!=5:raise SystemExit('Usage: checker.py exact-inputs.json certificate-states.csv certificates.json checker-result.json')
 out=verify(*sys.argv[1:4]);Path(sys.argv[4]).write_text(json.dumps(out,indent=2));print('independent certificates verified')
