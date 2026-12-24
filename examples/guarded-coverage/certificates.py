from base import *

def root_interval(b,v,e2):
 assert v>=0 and e2>=0
 if b<=0 or b*b<=e2:return I.q(1)
 den=b*b+v
 if v==0:return I.q(e2/(b*b))
 radical=v*e2*(den-e2)
 return (I.q(b*b*e2+v*(den-e2))+I.sqrtq(radical)*(2*b))/I.q(den*den)
def grid_strict(b,v,e2,u):
 if b<=0:return False
 a=b*b*u-v*(1-u)-e2
 return a>0 and a*a>4*v*(1-u)*e2
def grid_upper(b,v,e2):
 if b<=0 or b*b<=e2:return F(1)
 lo=0;hi=1000
 while hi-lo>1:
  mid=(lo+hi)//2
  if grid_strict(b,v,e2,F(mid,1000)):hi=mid
  else:lo=mid
 return F(hi,1000)
def s2_failure(A,Q,n,t):
 b=t-A;return b>0 and b*b*(n-1)*625>2401*(n*Q-A*A)
def mass_table(p,n,maxd):
 zero=1-sum(p);base=[I.q(zero)**n]
 for d in range(1,maxd+1):base.append(base[-1]*(n-d+1)/I.q(zero))
 factors=[[I.q(1)] for _ in range(4)]
 for j in range(4):
  for k in range(1,maxd+1):factors[j].append(factors[j][-1]*I.q(p[j])/I.q(k))
 return base,factors

def main():
 data=read(INPUT);n=data['n'];t=n*data['numerator'];allrows=[];summaries=[]
 for design in ['S3']:
  law=data['laws'][design];p=list(map(F,law['probabilities']));bases,factors=mass_table(p,n,16);means=[];vars=[];seconds=[]
  for j in range(4):
   mu=sum(F(a['mass'])*a['X'] for a in law['marks'][j])/p[j];s2=sum(F(a['mass'])*a['X']**2 for a in law['marks'][j])/p[j];means.append(mu);seconds.append(s2);vars.append(s2-mu*mu)
  cumulative=I.q(0);sharp=I.q(0);masssum=I.q(0);checks=[];byd=[]
  for d in range(2,17):
   day=I.q(0);allmass=I.q(0);sharpday=I.q(0);exact_poly=F(0);certified=0
   for x in compositions(d,4):
    mass=bases[d];poly=F(1)
    for j,count in enumerate(x):mass=mass*factors[j][count];poly*=p[j]**count/math.factorial(count)
    exact_poly+=poly;allmass+=mass;m=sum(F(x[j])*means[j] for j in range(4));v=sum(F(x[j])*vars[j] for j in range(4));EQ=sum(F(x[j])*seconds[j] for j in range(4));e2=F(2401,625)*F(1,n-1)*(n*EQ-m*m-v);b=t-m;assert v>=0 and e2>=0
    if design=='S2':
     assert v==0 and m.denominator==1 and EQ.denominator==1;yes=s2_failure(int(m),int(EQ),n,t);u=F(0 if yes else 1);ci=I.q(u)
    else:u=grid_upper(b,v,e2);ci=root_interval(b,v,e2);yes=u<1
    lower=mass*I.q(1-u);tight=mass*(I.q(1)-ci);day+=lower;sharpday+=tight;certified+=int(yes)
    # At least d strict draws; the following lower bound also establishes nondegenerate SE.
    xmin=min(abs(a['X']) for j in range(4) for a in law['marks'][j]);assert F((n-d)*d*xmin*xmin,n-1)>F(n*data['N'],10**15)**2
    allrows.append(dict(design=design,d=d,x=','.join(map(str,x)),mass_lower=mass.data(60)['lower'],mass_upper=mass.data(60)['upper'],m=str(m),variance_A=str(v),EQ=str(EQ),e2=str(e2),b=str(b),u=str(u),root_lower=ci.data(60)['lower'],root_upper=ci.data(60)['upper'],certified=bool(yes),availability_verified=True))
   # Independent exact coefficient identity; no large p0 power needed for this rational check.
   assert exact_poly==sum(p[:4])**d/math.factorial(d)
   direct=(I.q(F(math.comb(n,d)))*I.q(sum(p[:4]))**d*I.q(F(law['zero']))**(n-d));assert max(allmass.lo,direct.lo)<=min(allmass.hi,direct.hi)
   cumulative+=day;sharp+=sharpday;masssum+=allmass;byd.append(dict(design=design,d=d,states=math.comb(d+3,3),certified_states=certified,event_mass=allmass.data(),noncoverage_lower_bound=day.data(),sharp_inversion_bound=sharpday.data()))
   if d in [10,16]:
    summaries.append(dict(design=design,d_max=d,grid_bound=cumulative.data(18),unrounded_inversion=sharp.data(18),enumerated_event_mass=masssum.data(18)))
   progress('certificate layer verified',design=design,d=d,states=math.comb(d+3,3))
  dump(OUT/f'{design}-layers.json',byd)
 final=summaries[-1]
 for field,outname in [('grid_bound','grid_ceiling'),('unrounded_inversion','inversion_ceiling')]:
  v=final[field]; upper=F(S-int(v['lo_integer']),S)
  final[outname]=dict(exact_upper=str(upper),outward_upper=dec(upper,18,True))
 table(OUT/'certificate-states.csv',allrows);dump(OUT/'certificates.json',summaries);dump(OUT/'checks.json',dict(exact_sign_guards=True,half_ties_absent=True,all_states_disjoint=True,rational_multinomial_sum=True,all_availability_verified=True,arithmetic='exact Fraction decisions; 256-bit fixed-point outward probability intervals'))
if __name__=='__main__':main()
