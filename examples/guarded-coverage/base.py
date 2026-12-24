import os,sys,json,csv,math,time,hashlib,itertools
from pathlib import Path
from fractions import Fraction as F
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parent
OUT=Path(os.environ.get('COVERAGE_OUTPUT','.')).resolve()
INPUT=Path(os.environ.get('COVERAGE_INPUT','exact-inputs.json')).resolve()
S=1<<256
def now():return datetime.now(timezone.utc).isoformat()
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(Path(p).read_text())
def dump(p,obj):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);q=p.with_name(p.name+'.tmp-'+str(os.getpid()))
 with q.open('w') as f:json.dump(obj,f,indent=2,default=lambda x:str(x) if isinstance(x,F) else x);f.write('\n');f.flush();os.fsync(f.fileno())
 q.replace(p)
def rows(p):
 with Path(p).open() as f:return list(csv.DictReader(f))
def table(p,data):
 if not data:Path(p).write_text('empty\n');return
 fields=list(dict.fromkeys(k for x in data for k in x))
 with Path(p).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(data)
def manifest(p):return {line.split(None,1)[1].removeprefix('./'):line.split()[0] for line in Path(p).read_text().splitlines() if line.strip()}
def progress(message,**kwargs):print(json.dumps(dict(timestamp=now(),message=message,**kwargs)),flush=True)
def dec(q,digits=16,upper=False):
 q=F(q);m=10**digits;v=-((-q.numerator*m)//q.denominator) if upper else (q.numerator*m)//q.denominator
 sign='-' if v<0 else '';v=abs(v);return sign+str(v//m)+'.'+str(v%m).zfill(digits)
class I:
 def __init__(self,lo,hi=None):self.lo=int(lo);self.hi=int(lo if hi is None else hi);assert self.lo<=self.hi
 @classmethod
 def q(cls,q):
  q=F(q);return cls(q.numerator*S//q.denominator,-((-q.numerator*S)//q.denominator))
 def __add__(self,o):
  if not isinstance(o,I):o=I.q(o)
  return I(self.lo+o.lo,self.hi+o.hi)
 __radd__=__add__
 def __sub__(self,o):
  if not isinstance(o,I):o=I.q(o)
  return I(self.lo-o.hi,self.hi-o.lo)
 def __mul__(self,o):
  if not isinstance(o,I):o=I.q(o)
  v=[self.lo*o.lo,self.lo*o.hi,self.hi*o.lo,self.hi*o.hi];return I(min(v)//S,-((-max(v))//S))
 __rmul__=__mul__
 def __truediv__(self,o):
  if not isinstance(o,I):o=I.q(o)
  assert o.lo>0
  v=[F(a*S,b) for a in [self.lo,self.hi] for b in [o.lo,o.hi]];low=min(v);hi=max(v)
  return I(low.numerator//low.denominator,-((-hi.numerator)//hi.denominator))
 def __pow__(self,n):
  assert n>=0;v=self;a=I.q(1)
  while n:
   if n&1:a=a*v
   n//=2
   if n:v=v*v
  return a
 def data(self,digits=18):return dict(lower=dec(F(self.lo,S),digits),upper=dec(F(self.hi,S),digits,True),lo_integer=str(self.lo),hi_integer=str(self.hi),scale_bits=256)
 @classmethod
 def sqrtq(cls,q):
  q=F(q);assert q>=0;a=math.isqrt(q.numerator*S*S//q.denominator);return cls(a,a if a*a*q.denominator==q.numerator*S*S else a+1)
def compositions(d,k):
 if k==1:yield (d,);return
 for i in range(d+1):
  for rest in compositions(d-i,k-1):yield (i,)+rest
