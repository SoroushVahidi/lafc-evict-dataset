"""Synthetic trace-to-label example; adapted from the literal LRU reference."""
import itertools,json
from reference import reference_misses,Request

def literal(resident,victim,incoming,suffix):
    if not resident or len(set(resident))!=len(resident) or incoming in resident or victim not in resident:raise ValueError('Invalid full-cache miss state')
    cache=list(resident);cache.remove(victim);cache.append(incoming);miss=0
    for item in suffix:
        if not isinstance(item,str) or not item:raise ValueError('Corrupt request')
        if item in cache:cache.remove(item)
        else:miss+=1;cache.pop(0)
        cache.append(item)
    return miss

def states(sequence,k):
    if k<1:raise ValueError('capacity')
    cache=[]
    for t,x in enumerate(sequence):
        if not isinstance(x,str) or not x:raise ValueError('Corrupt request')
        if x in cache:cache.remove(x)
        elif len(cache)==k:
            yield t,cache.copy(),x
            cache.pop(0)
        cache.append(x)

def run():
    examples=[];tested=0
    # Tiny exhaustive requests are tests, not a workload benchmark.
    for seq in itertools.product('abc',repeat=5):
        for k in [1,2]:
            for t,res,inc in states(seq,k):
                for h in [1,4,8,16]:
                    suffix=list(seq[t+1:t+1+h]);losses=[]
                    for v in res:
                        loss=literal(res,v,inc,suffix);after=[x for x in res if x!=v]+[inc];ref=reference_misses(after,[Request(x) for x in suffix],k);assert loss==ref;tested+=1;losses.append(loss)
                    if len(examples)<8 and (len(suffix)<h or len(set(losses))>1):examples.append(dict(sequence=list(seq),position=t,resident=res,incoming=inc,requested_horizon=h,actual_horizon=len(suffix),suffix=suffix,losses=losses))
    # Trigger must not be included; this witness distinguishes the off-by-one error.
    correct=literal(['a','b'],'a','c',['a']);wrong=literal(['a','b'],'a','c',['c']);assert correct==1 and wrong==0
    for args in [(['a','a'],'a','b',[]),(['a','b'],'a','a',[]),(['a','b'],'z','c',[]),(['a','b'],'a','c',[None])]:
        try:literal(*args)
        except ValueError:pass
        else:raise AssertionError('corrupt input accepted')
    assert literal(['a','b'],'a','c',[])==literal(['a','b'],'b','c',[])==0
    return dict(reference_comparisons=tested,mismatches=0,off_by_one_detected=True,truncation_explicit=True,corrupt_inputs_rejected=True,empty_suffix_tie=True,examples=examples,real_fixture_included=False,limitation='No independently redistribution-cleared request fixture available; synthetic parity does not establish historical equivalence.')
