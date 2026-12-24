"""Compare the 28 final coverage layers in order. Only elapsed seconds may differ."""
import csv
import hashlib
from decimal import Decimal, InvalidOperation
from pathlib import Path

HEADER="d coverage_lower coverage_upper mass_lower mass_upper states seconds".split()
def read(path):
    with Path(path).open(newline="") as f:
        records=list(csv.reader(f,strict=True))
    if len(records)!=29 or records[0]!=HEADER:raise ValueError("layer count or header")
    for d,row in enumerate(records[1:]):
        if len(row)!=len(HEADER) or row[0]!=str(d):raise ValueError("layer order, key or field count")
        try:t=Decimal(row[-1])
        except InvalidOperation as e:raise ValueError("invalid elapsed time") from e
        if not t.is_finite() or t<0:raise ValueError("invalid elapsed time")
    return records[1:]

def compare(reference,observed):
    a,b=read(reference),read(observed)
    for old,new in zip(a,b,strict=True):
        if old[:-1]!=new[:-1]:raise ValueError("scientific field changed at layer "+old[0])
    sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
    return dict(reference_sha256=sha(reference),observed_sha256=sha(observed),timings=[
        dict(d=i,reference=x[-1],observed=y[-1]) for i,(x,y) in enumerate(zip(a,b,strict=True))])
