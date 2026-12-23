"""Illustrative released-decision evaluation. Standard library only."""
import csv,json,math,random,itertools,hashlib
from pathlib import Path
KEYS=['trace_family','capacity','decision_id','horizon']
def groups(path):
    previous=None
    with open(path,newline='') as f:
        for key,it in itertools.groupby(csv.DictReader(f),lambda x:tuple(x[k] for k in KEYS)):
            assert previous is None or previous<key,'Groups must be strictly sorted and contiguous'
            previous=key
            rows=list(it);k=int(key[1]);assert len(rows)==k and len({x['candidate_page_id'] for x in rows})==k
            assert sorted(int(float(x['candidate_recency_rank'])) for x in rows)==list(range(k))
            for x in rows:
                x['y_loss']=float(x['y_loss']);assert math.isfinite(x['y_loss']) and 0<=x['y_loss']<=int(key[3]) and x['y_loss'].is_integer()
                for c in ['candidate_recency_rank','recent_candidate_request_rate']:x[c]=float(x[c]);assert math.isfinite(x[c])
            yield key,rows
def pairs(rows,strict=False):
    # O(K) resident storage, O(1) extra iterator memory; never materialize K^2 pairs.
    for i in range(len(rows)):
        for j in range(i+1,len(rows)):
            if not strict or rows[i]['y_loss']!=rows[j]['y_loss']:yield i,j

def score(x,which):
    # Lower means preferred eviction; both use only historical fields.
    return (x['candidate_recency_rank'],) if which=='recency' else (x['recent_candidate_request_rate'],x['candidate_recency_rank'])
def credit(a,b,which):
    if a['y_loss']==b['y_loss']:return None
    s,t=score(a,which),score(b,which)
    if s==t:return .5
    return float((s<t)==(a['y_loss']<b['y_loss']))
def exact(path):
    stats=[];totals=dict(groups=0,candidates=0,all_pairs=0,strict=0,disagreement=0,recency_credit=0.,rate_credit=0.,lru_regret=0.,uniform_regret=0.)
    for key,rows in groups(path):
        costs=[x['y_loss'] for x in rows];low=min(costs);strict=0;c=[0.,0.];diff=0
        for i,j in pairs(rows,True):
            strict+=1;a=credit(rows[i],rows[j],'recency');b=credit(rows[i],rows[j],'rate');c[0]+=a;c[1]+=b;diff+=a!=b
        cnt=len(rows);reg=min(rows,key=lambda x:score(x,'recency'))['y_loss']-low;unif=sum(costs)/cnt-low
        row=dict(zip(KEYS,key));row.update(candidates=cnt,strict_pairs=strict,optimal_count=costs.count(low),min_cost=low,max_cost=max(costs),lru_regret=reg,expected_uniform_regret=unif,recency_credit=c[0]/strict if strict else None,rate_credit=c[1]/strict if strict else None,disagreement=diff);stats.append(row)
        for k,v in dict(groups=1,candidates=cnt,all_pairs=cnt*(cnt-1)//2,strict=strict,disagreement=diff,recency_credit=c[0],rate_credit=c[1],lru_regret=reg,uniform_regret=unif).items():totals[k]+=v
    totals['regret_denominator']=totals['groups'];totals['strict_credit_denominator']=totals['strict'];totals['mean_lru_regret']=totals['lru_regret']/totals['groups'] if totals['groups'] else None;totals['mean_uniform_regret']=totals['uniform_regret']/totals['groups'] if totals['groups'] else None
    totals['recency_strict_mean']=totals['recency_credit']/totals['strict'] if totals['strict'] else None;totals['rate_strict_mean']=totals['rate_credit']/totals['strict'] if totals['strict'] else None;totals['paired_gap']=totals['recency_strict_mean']-totals['rate_strict_mean'] if totals['strict'] else None
    return totals,stats

def sample(path,design,attempts=1000,seed=151823):
    # Small O(number groups) index; rows are loaded one group at a time in a second pass.
    specs=[]
    for key,rows in groups(path):specs.append((key,len(rows)*(len(rows)-1)//2 if design=='S1' else sum(1 for _ in pairs(rows,True))))
    total=sum(n for _,n in specs)
    if total==0:return dict(design=design,attempts=attempts,available=False,reason='empty support',strict_draws=0)
    rng=random.Random(seed);tickets=sorted((rng.randrange(total),i) for i in range(attempts));draws=[];offset=0;cur=0
    for (key,rows),(same,n) in zip(groups(path),specs):
        assert key==same;wanted={}
        while cur<len(tickets) and tickets[cur][0]<offset+n:
            ticket,i=tickets[cur];wanted.setdefault(ticket-offset,[]).append(i);cur+=1
        if wanted:
            for rank,(a,b) in enumerate(pairs(rows,design=='S6')):
                if rank not in wanted:continue
                for draw in wanted[rank]:draws.append(dict(draw=draw,group=list(key),a=rows[a]['candidate_page_id'],b=rows[b]['candidate_page_id'],strict=rows[a]['y_loss']!=rows[b]['y_loss'],recency=credit(rows[a],rows[b],'recency'),rate=credit(rows[a],rows[b],'rate'),probability_numerator=1,probability_denominator=total))
        offset+=n
    assert len(draws)==attempts and cur==attempts
    strict=[d for d in draws if d['strict']];return dict(design=design,attempts=attempts,available=bool(strict),strict_draws=len(strict),strict_yield=len(strict)/attempts,recency_mean=sum(d['recency'] for d in strict)/len(strict) if strict else None,rate_mean=sum(d['rate'] for d in strict)/len(strict) if strict else None,disagreement=sum(d['recency']!=d['rate'] for d in strict),seed=seed,draws=sorted(draws,key=lambda x:x['draw']),interpretation='finite illustrative draws, not confidence claims or archived campaign replication')
