import numpy as np
from collections import OrderedDict,deque
def states(seq,k,policy,lo=40000,hi=49984):
    rec=OrderedDict();adm={};q=deque();b=deque()
    qn=np.zeros(int(seq.max())+1,int);bn=np.zeros_like(qn)
    times=[];candidates=[];admissions=[];rates=[]
    def add(hist,counts,x):
        if len(hist)==64:counts[hist.popleft()]-=1
        hist.append(x);counts[x]+=1
    for t,x in enumerate(seq[:hi]):
        if x in rec:
            rec.move_to_end(x);add(b,bn,x)
        else:
            if len(rec)==k:
                if t>=lo:
                    ids=np.fromiter(rec,np.int32,k)
                    times.append(t);candidates.append(ids)
                    admissions.append(np.fromiter((adm[v] for v in rec),np.int32,k))
                    rates.append(np.column_stack((qn[ids]/max(1,len(q)),bn[ids]/max(1,len(b)))))
                old=next(iter(rec if policy=='LRU' else adm))
                del rec[old];del adm[old]
            rec[x]=None;adm[x]=t
        add(q,qn,x)
    n=len(times)
    return np.array(times,dtype=np.int64),np.asarray(candidates,np.int32).reshape(n,k),np.asarray(admissions,np.int32).reshape(n,k),np.asarray(rates,float).reshape(n,k,2)

