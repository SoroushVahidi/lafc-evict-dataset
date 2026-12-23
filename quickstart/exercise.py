"""Offline examples. Run with Python 3.12."""
import hashlib, json, sys, tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from mini import exact, sample
from trace_demo import run

def verify(folder):
    for entry in (folder/'SHA256SUMS').read_text().splitlines():
        digest,name=entry.split(None,1)
        if hashlib.sha256((folder/name).read_bytes()).hexdigest()!=digest:
            raise ValueError('Checksum mismatch: '+name)

def synthetic():
    verify(HERE);p=HERE/'synthetic.csv'
    totals,groups=exact(p)
    assert (totals['groups'],totals['strict'],totals['disagreement'])==(2,1,1)
    assert (totals['mean_lru_regret'],totals['mean_uniform_regret'])==(.5,.25)
    assert groups[1]['recency_credit'] is None
    with tempfile.TemporaryDirectory() as td:
        tied=Path(td)/'tied.csv';lines=p.read_text().splitlines()
        tied.write_text('\n'.join([lines[0],*lines[-2:]])+'\n')
        assert sample(tied,'S6')['available'] is False
    s1=sample(p,'S1',16);s6=sample(p,'S6',16)
    assert s6['strict_draws']==16 and s1['strict_draws']<16 and s1==sample(p,'S1',16)
    trace=run();assert trace['reference_comparisons']==4224
    return dict(strict=1,disagreements=1,mean_lru_regret=.5,mean_uniform_regret=.25,synthetic_replays=4224)

if __name__ == "__main__":
    print(json.dumps(synthetic(), indent=2))
