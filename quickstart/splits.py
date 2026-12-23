"""Add versioned evaluation masks to copies of v1.0 decision keys.

Requires numpy, pandas and pyarrow. The v1.0 processed streams contain 50,000
request positions each. A row number in a decision table is not a request index.
"""
import argparse
import hashlib
from pathlib import Path
import tempfile

STREAM = ['trace_name', 'dataset_source', 'trace_family', 'capacity']
KEY = STREAM + ['decision_t', 'horizon']
LENGTH = 50_000

def partition(trace, chunk):
    value = hashlib.sha256(f'7|trace={trace}|chunk={chunk}'.encode()).hexdigest()
    bucket = int(value[:8], 16) % 100
    return 'train' if bucket < 70 else 'val' if bucket < 85 else 'test'

def roles(t):
    import numpy as np
    role = np.searchsorted([30_000, 40_000], t, side='right')
    end = np.array([30_000, 40_000, LENGTH])[role]
    return np.array(['train','validation','test'])[role], t + 16 < end

def purge(t, h, request_labels):
    import numpy as np
    if (t < 0).any() or (t >= len(request_labels)).any() or (h < 0).any():
        raise ValueError('Invalid request index or horizon')
    stop = np.minimum(t+h, len(request_labels)-1)
    changes = np.r_[0, np.cumsum(request_labels[1:] != request_labels[:-1])]
    return stop-t, changes[t] != changes[stop]

def build(source, destination):
    import numpy as np
    import pandas as pd
    import pyarrow.parquet as pq
    if destination.exists():
        raise FileExistsError(destination)
    data = pq.ParquetFile(source).read(columns=KEY+['split']).to_pandas()
    if data.isna().any().any() or data.duplicated(KEY).any():
        raise ValueError('Missing or duplicated v1.0 decision-horizon key')
    if set(data['horizon']) != {4,8,16} or set(data['capacity']) != {32,64,128,256}:
        raise ValueError('Expected v1.0 capacities and horizons')
    totals=[]
    with tempfile.TemporaryDirectory(dir=destination.parent) as td:
        stage=Path(td)/'masks';stage.mkdir()
        for tag in ['chrono-guard16-v1','historical-purge-v1']:(stage/tag).mkdir()
        for index,(stream,group) in enumerate(data.groupby(STREAM, sort=True, observed=True)):
            trace=stream[0];g=group.sort_values(['decision_t','horizon']).reset_index(drop=True)
            t=g['decision_t'].to_numpy();h=g['horizon'].to_numpy()
            request_labels=np.repeat([partition(trace,c) for c in range((LENGTH+4095)//4096)],4096)[:LENGTH]
            actual,cross=purge(t,h,request_labels)
            if not np.array_equal(g['split'],request_labels[t]):
                raise ValueError('Provided split differs from the v1.0 request partition')
            if not g.groupby('decision_t').size().eq(3).all():
                raise ValueError('Physical mask needs complete horizon triples')
            g['actual_horizon']=actual;g['keep_group']=~cross
            g['keep_physical']=g.groupby('decision_t')['keep_group'].transform('all')
            g['chrono_role'],g['keep_chrono']=roles(t)
            for tag,cols in [('chrono-guard16-v1',['chrono_role','keep_chrono']),('historical-purge-v1',['keep_group','keep_physical'])]:
                g[KEY+['actual_horizon','split']+cols].to_parquet(stage/tag/f'stream-{index:02d}.parquet',index=False)
            for role,flag,protocol in [('chrono_role','keep_chrono','chrono-guard16-v1'),('split','keep_group','historical-purge-group-v1'),('split','keep_physical','historical-purge-physical-v1')]:
                parts=('train','validation','test') if role=='chrono_role' else ('train','val','test')
                counts=g.groupby(['horizon',role],observed=True)[flag].agg(['size','sum'])
                for hor in (4,8,16):
                    for part in parts:
                        total,kept=(map(int,counts.loc[(hor,part)]) if (hor,part) in counts.index else (0,0))
                        totals.append(dict(zip(STREAM,stream),horizon=hor,role=part,protocol=protocol,total=total,excluded=total-kept,retained=kept))
        pd.DataFrame(totals).to_csv(stage/'denominators.csv',index=False)
        stage.rename(destination)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('decision_view',type=Path);p.add_argument('output',type=Path)
    args=p.parse_args();build(args.decision_view,args.output)
