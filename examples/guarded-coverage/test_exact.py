from base import *
from certificates import grid_strict,grid_upper,root_interval,s2_failure
from checker import bracket
import subprocess

def criterion(xs,n,target,z=F(49,25),strict=None,N=1):
 A=sum(xs);Q=sum(x*x for x in xs);v=F(n*Q-A*A,n-1) if n>1 else F(0);strict=sum(x!=0 for x in xs) if strict is None else strict
 available=n>1 and strict>=2 and v>F(n*N,10**15)**2
 return available and (A-target)**2<=z*z*v

def main():
 tests=[]
 for b,v,e in [(F(2),F(0),F(1)),(F(1),F(1),F(0)),(F(2),F(0),F(0)),(F(0),F(0),F(0)),(F(-1),F(2),F(1)),(F(1),F(3),F(1)),(F(7,3),F(5,7),F(2,9))]:
  iv=root_interval(b,v,e);lo,hi=bracket(b,v,e);assert max(F(iv.lo,S),lo)<=min(F(iv.hi,S),hi)
  u=grid_upper(b,v,e)
  if b>0 and b*b>e:assert grid_strict(b,v,e,u) and (u==0 or not grid_strict(b,v,e,u-F(1,1000)))
  else:assert u==1
  tests.append(dict(case='root_boundary',b=str(b),variance=str(v),e2=str(e),grid=str(u)))
 # Deliberate sign-guard fault: squaring alone would wrongly certify this event.
 assert not s2_failure(100,1200,10,1);assert (1-100)**2*9*625>2401*(10*1200-10000)
 # Exact endpoint equality and availability tests, including cancellation.
 assert criterion([1,-1],2,F(0),z=F(0),strict=2)
 assert criterion([1,0],2,F(1)+F(49,25),strict=2)
 assert not criterion([1,0],2,F(1)+F(49,25)+F(1,10**20),strict=2)
 assert not criterion([0,0],2,0,strict=2)
 assert not criterion([1,0],2,0,strict=1)
 # Tiny exact multinomial masses checked against full ordered sequences.
 probs=[F(1,10),F(1,5),F(1,20),F(1,20),F(3,5)];counts={}
 for seq in itertools.product(range(5),repeat=4):
  key=tuple(seq.count(i) for i in range(4));mass=math.prod(probs[i] for i in seq);counts[key]=counts.get(key,F(0))+mass
 for x,mass in counts.items():
  d=sum(x);want=F(math.factorial(4),math.factorial(4-d))*probs[4]**(4-d)*math.prod(probs[j]**x[j]/math.factorial(x[j]) for j in range(4));assert mass==want
 # Deliberate zero-mass fault: treating excluded high disagreements as zeros changes the event.
 six=probs[:4]+[F(1,10),F(1,2)];absence=F(0)
 for seq in itertools.product(range(6),repeat=4):
  if 4 not in seq:absence+=math.prod(six[j] for j in seq)
 assert absence==F(9,10)**4 and absence!=1
 assert sum(six[:4])+six[5]==F(9,10)
 # Compile independent full S2 enumerator and compare a tiny all-trial census with rational ordered enumeration.
 exe=OUT/'tiny-full-s2';subprocess.run(['g++','-std=c++17','-O2','-frounding-math','-ffp-contract=off',str(ROOT/'full_s2.cpp'),'-o',str(exe)],check=True,timeout=60)
 G=100;n=4;T=[1,2,3,4];cnt=[1,1,2,1,1,1,1,1];p=[F(cnt[j],G*T[j//2]) for j in range(8)];zero=1-sum(p);agreement=F(1,20);tied=zero-agreement
 param=OUT/'tiny-parameters.txt';param.write_text(' '.join(map(str,[n,G,1,n,60,*T,*cnt]))+'\n');subprocess.run([str(exe),str(param),str(OUT/'tiny-layers.csv')],check=True,timeout=60)
 lo=sum(F(x['coverage_lower']) for x in rows(OUT/'tiny-layers.csv'));hi=sum(F(x['coverage_upper']) for x in rows(OUT/'tiny-layers.csv'));X=[(1 if j%2==0 else -1)*G*T[j//2] for j in range(8)]+[0,0];pr=p+[agreement,tied];exact=F(0);nominal=F(0)
 for seq in itertools.product(range(10),repeat=n):
  xs=[X[j] for j in seq];mass=math.prod(pr[j] for j in seq);s=sum(j<9 for j in seq);A=sum(xs);Q=sum(a*a for a in xs);v=F(n*Q-A*A,n-1)
  if v>0 and (A-n)**2<=F(2401,625)*v:nominal+=mass
  if criterion(xs,n,n,strict=s):exact+=mass
 assert lo<=nominal<=hi
 correction=sum(n*p[j]*tied**(n-1) for j in range(8) if (X[j]-n)**2<=F(2401,625)*X[j]**2)
 assert nominal-correction==exact
 dump(OUT/'tests.json',dict(passed=True,boundary_tests=tests,deliberate_sign_fault_rejected=True,deliberate_zero_mass_fault_rejected=True,endpoint_equality_included=True,withheld_intervals_fail=True,multinomial_ordered_sequence_check=True,cpp_interval_contains_rational_census=True,single_disagreement_withholding_checked=True,no_monte_carlo_proof=True))
 progress('predeclared independent tests passed')
if __name__=='__main__':main()
