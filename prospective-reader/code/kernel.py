"""Deterministic forced-victim costs and grouped pair counts. Inputs use resident recency rank."""
import numpy as np
from numba import njit

@njit(cache=True)
def costs(ids,admission,trigger,future,lru):
    # Map the fixed suffix into resident indices and fresh event-local codes.
    k=len(ids);n=len(future)
    codes=np.empty(n,np.int32)
    for j in range(n):
        x=future[j];code=k if x==trigger else k+1+j
        if x!=trigger:
            for v in range(k):
                if ids[v]==x:
                    code=v;break
            if code>k:
                for p in range(j):
                    if future[p]==x:
                        code=codes[p];break
        codes[j]=code
    out=np.empty((k,3),np.uint8)
    # Circular doubly linked queue. Array copies initialize each forced branch.
    order=np.arange(k) if lru else np.argsort(admission)
    size=k+n+2
    left0=np.full(size,-1,np.int32);right0=left0.copy()
    for i in range(1,k):
        left0[order[i]]=order[i-1];right0[order[i-1]]=order[i]
    for victim in range(k):
        left=left0.copy();right=right0.copy()
        head=order[0];tail=order[-1]
        prev=left[victim];nxt=right[victim]
        if prev>=0:right[prev]=nxt
        else:head=nxt
        if nxt>=0:left[nxt]=prev
        else:tail=prev
        left[victim]=-1;right[victim]=-1
        if tail>=0:right[tail]=k
        else:head=k
        left[k]=tail;tail=k;miss=0
        for j in range(n):
            x=codes[j];hit=left[x]>=0 or head==x
            if not hit:
                miss+=1;old=head;head=right[old];left[old]=-1;right[old]=-1
                if head>=0:left[head]=-1
                else:tail=-1
            elif lru and x!=tail:
                prev=left[x];nxt=right[x]
                if prev>=0:right[prev]=nxt
                else:head=nxt
                left[nxt]=prev
            if not hit or (lru and x!=tail):
                left[x]=tail;right[x]=-1
                if tail>=0:right[tail]=x
                else:head=x
                tail=x
            if j==3:out[victim,0]=miss
            if j==7:out[victim,1]=miss
            if j==15:out[victim,2]=miss
    return out

