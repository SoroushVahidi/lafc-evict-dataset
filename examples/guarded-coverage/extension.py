from base import *
import subprocess

def binomial_prefix(n,q,D):
 zero=1-q;term=I.q(zero)**n;total=term
 for d in range(1,D+1):term=term*(n-d+1)*I.q(q)/(I.q(d)*I.q(zero));total+=term
 return total

def main():
 data=read(INPUT);n=data['n'];G=data['G'];N=data['N'];law=data['laws']['S2'];p=list(map(F,law['probabilities']));q=sum(p);chosen=27
 # Bound arithmetic magnitudes before compiling/running the integer coverage classifier.
 maxA=G*32640*chosen;maxQ=G*G*32640**2*chosen;assert max((maxA+n*data['numerator'])**2*(n-1)*625,2401*n*maxQ)<2**127
 compiler=['g++','-std=c++17','-O2','-frounding-math','-ffp-contract=off',str(ROOT/'full_s2.cpp'),'-o',str(OUT/'full_s2')]
 subprocess.run(compiler,check=True,timeout=60);params=OUT/'parameters.txt';params.write_text(' '.join(map(str,[n,G,data['numerator'],chosen,1200,496,2016,8128,32640,*[x[field] for x in data['by_K'] for field in ['positive','negative']]]))+'\n')
 proc=subprocess.Popen([str(OUT/'full_s2'),str(params),str(OUT/'layers.csv')],stdout=subprocess.PIPE,text=True)
 for line in proc.stdout:
  print(line.rstrip(),flush=True)
  if line.startswith('S2_LAYER'):
   content=(OUT/'layers.csv').read_bytes();last=int(content.decode().strip().splitlines()[-1].split(',')[0]);saved=OUT/f'layer-{last:02d}.csv';saved.write_bytes(content);dump(saved.with_suffix('.json'),dict(d=last,sha256=sha(saved),source_sha256=sha(ROOT/'full_s2.cpp'),parameters_sha256=sha(params),checkpoint_only=True))
 assert proc.wait(timeout=30)==0
 records=rows(OUT/'layers.csv');assert records and [int(x['d']) for x in records]==list(range(len(records)));coverage=I.q(0);total=I.q(0);allchecks=[]
 for row in records:
  d=int(row['d']);assert int(row['states'])==math.comb(d+7,7)
  ci=I(I.q(F(row['coverage_lower'])).lo,I.q(F(row['coverage_upper'])).hi);mi=I(I.q(F(row['mass_lower'])).lo,I.q(F(row['mass_upper'])).hi)
  exact=I.q(math.comb(n,d))*I.q(q)**d*I.q(1-q)**(n-d);assert max(mi.lo,exact.lo)<=min(mi.hi,exact.hi)
  coverage+=ci;total+=mi;allchecks.append(dict(d=d,states=int(row['states']),mass_crosscheck=True))
 last=int(records[-1]['d']);assert last==chosen,('incomplete disagreement layers',last,chosen);prefix=binomial_prefix(n,q,last);omitted=I(max(0,S-prefix.hi),max(0,S-prefix.lo))
 # D=0 is unavailable (SE=0); D=1 requires at least one strict agreement.
 correction=I.q(0);single=[]
 for j,prob in enumerate(p):
  X=(1 if j%2==0 else -1)*G*[496,2016,8128,32640][j//2];target=n*data['numerator'];covered=(X-target)**2*625<=2401*X*X
  if covered and last>=1:correction+=I.q(n*prob)*I.q(F(law['target_tie']))**(n-1)
  single.append(dict(category=j,X=X,wald_covers=covered,withheld_if_all_other_draws_target_tied=True))
 assert min(abs(a['X']) for marks in law['marks'] for a in marks)>F(n*N,10**15)
 # All represented d>=2 have >=2 strict draws and SE bounded strictly above threshold, even with cancellations.
 for d in range(2,last+1):assert F((n-d)*d*(G*496)**2,n-1)>F(n*N,10**15)**2
 lower=coverage-correction;bound=I(max(0,lower.lo),min(S,lower.hi+omitted.hi));width=F(bound.hi-bound.lo,S)
 out=dict(classification='VERIFIED_ENCLOSURE',coverage=bound.data(18),width_upper=dec(width,18,True),target_width='0.00001',target_met=width<=F(1,100000),requested_d=chosen,completed_d=last,omitted_disagreement_tail=omitted.data(22),single_disagreement_withholding_correction=correction.data(75),all_trial=True,z='49/25',arithmetic='exact int128 criterion; outward long-double elementary operations with extra endpoint serialization guards; Python 256-bit tail and availability enclosure',compiler=compiler,remaining_bottleneck=None if width<=F(1,100000) else 'resource-limited signed-capacity enumeration; all omitted mass retained')
 dump(OUT/'full-S2-coverage.json',out);dump(OUT/'mass-crosschecks.json',allchecks);table(OUT/'single-disagreement.csv',single);progress('full S2 enclosure recorded',completed_d=last,target_met=out['target_met'],width=out['width_upper'])
if __name__=='__main__':main()
