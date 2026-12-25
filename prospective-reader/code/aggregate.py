"""Recreate signed ordering probabilities and weighting from window-level integer counts."""
import argparse
import csv
import itertools
import json
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
from replay import CONTRASTS, law

FIELDS = ["window","family","contrast","physical","groups","pairs","strict","m2","m1","zero","p1","p2"]
KEYS = ["m2","m1","zero","p1","p2"]

def evaluate(path, roster):
    expected = {(w["window"], w["family"], c) for w in roster for c in CONTRASTS}
    observed = set()
    distributions = []
    weighted = defaultdict(list)
    totals = defaultdict(lambda: [Fraction(), 0])
    with path.open(newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != FIELDS:
            raise ValueError("Unexpected header")
        for r in reader:
            key = r["window"], r["family"], r["contrast"]
            if key not in expected or key in observed:
                raise ValueError("Unexpected or duplicate key")
            observed.add(key)
            physical, groups, pairs, strict, *steps = [int(r[n]) for n in FIELDS[3:]]
            if min(physical,groups,pairs,strict,*steps) < 0 or groups != 3*physical or sum(steps)!=strict or strict>pairs:
                raise ValueError("Invalid signed mass or support")
            # One representative credit cell per signed step; law depends only on these five sums.
            representative = [steps[2],steps[1],steps[0],steps[3],0,0,steps[4],0,0]
            if strict:
                net = Fraction(sum(i*v for i,v in zip(range(-2,3),steps)),2)
                weighted[r["contrast"],r["family"]].append(net/strict)
                totals[r["contrast"]][0] += net
                totals[r["contrast"]][1] += strict
            for design, budget in itertools.product(["S1","S6"],[1000,10000,100000]):
                distributions.append(dict(window=key[0],family=key[1],contrast=key[2],design=design,budget=budget,physical=physical,groups=groups,strict=strict,pairs=pairs,**law(representative,pairs,design,budget)))
    if observed != expected:
        raise ValueError("Incomplete window/contrast panel")
    result = {}
    for c,(net,strict) in totals.items():
        per_family = [sum(v)/len(v) for (contrast,_),v in weighted.items() if contrast==c]
        result[c] = {"pooled_pp":str(100*net/strict),"equal_family_pp":str(100*sum(per_family)/len(per_family)),"informative_families":len(per_family)}
    return distributions,result

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("summary",type=Path)
    p.add_argument("out",type=Path)
    a=p.parse_args()
    records,gaps=evaluate(a.summary,json.loads((Path(__file__).resolve().parents[1]/"metadata/windows.json").read_text()))
    a.out.mkdir()
    with (a.out/"laws.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,records[0]);writer.writeheader();writer.writerows(records)
    (a.out/"weighting.json").write_text(json.dumps(gaps,indent=2)+"\n")
