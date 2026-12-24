"""Compare a lawfully held retained head and processed June segment to the documented identities."""
import argparse
import csv
import hashlib
import itertools
import json
from pathlib import Path

def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("family")
    p.add_argument("retained_csv",type=Path)
    p.add_argument("processed_jsonl",type=Path)
    a=p.parse_args()
    with (Path(__file__).resolve().parents[1]/"source-segments.csv").open() as f:
        row=next(r for r in csv.DictReader(f) if r["family"]==a.family)
    if (sha(a.retained_csv),sha(a.processed_jsonl))!=(row["raw_sha256"],row["processed_sha256"]):
        raise ValueError("Retained raw or processed digest differs")
    with a.retained_csv.open(newline="") as raw,a.processed_jsonl.open() as processed:
        def ids():
            for r in csv.DictReader(raw):
                v=r[row["field"]].strip()
                if v:
                    yield str(int(v)*512//4096) if a.family=="cloudphysics" else v
        count=0
        for i,(v,line) in enumerate(zip(itertools.islice(ids(),50000),processed,strict=True)):
            r=json.loads(line)
            if str(r["item_id"])!=v or r["request_index"]!=i:raise ValueError("position mismatch at "+str(i))
            count+=1
    if count!=50000:raise ValueError("incomplete segment")
    print(a.family,count,"processed identities match, in order; retained-input check")
if __name__=="__main__":main()
