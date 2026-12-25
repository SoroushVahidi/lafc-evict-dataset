"""Historical native LRU and SIEVE comparators; return miss and victim per request."""
from collections import OrderedDict
import numpy as np

def require(value,message):
 if not value: raise ValueError(message)

def lru(seq,cap):
 residents=OrderedDict();ans=[]
 for x in seq:
  hit=x in residents;victim=-1
  if hit:residents.move_to_end(x)
  else:
   if len(residents)==cap:victim=residents.popitem(last=False)[0]
   residents[x]=None
  ans.append((int(not hit),victim))
 return np.asarray(ans,dtype='<i4')
def sieve(seq,cap,inspect=False):
 # Oldest-to-newest slots and cursor. A null hand starts at the oldest slot.
 queue=[];bits={};hand=None;ans=[];events=set()
 for x in seq:
  hit=x in bits;victim=-1
  if hit:bits[x]=True
  else:
   if len(queue)==cap:
    i=0 if hand is None else hand
    if inspect and all(bits.values()):events.add('all_visited')
    while bits[queue[i]]:
     bits[queue[i]]=False;i+=1
     if i==cap:i=0;events.add('wrap')
    if i==0:events.add('tail')
    if i==cap-1:events.add('head')
    victim=queue.pop(i);del bits[victim]
    hand=i if i<len(queue) else None
   queue.append(x);bits[x]=False
  if inspect:
   require(len(queue)==len(bits)<=cap and set(queue)==set(bits) and (hand is None or 0<=hand<len(queue)),'oracle invariant')
  ans.append((int(not hit),victim))
 return np.asarray(ans,dtype='<i4'),events
