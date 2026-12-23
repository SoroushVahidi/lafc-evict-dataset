"""Read one immutable v1.0 example partition. Requires pyarrow."""
import argparse
import hashlib
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen
REV='37173bc96de2a615455bf9713bb90d846156af29'
FILE='data/candidate_rows/split=val/trace_family=wiki2018/capacity=32/horizon=16/candidate_rows.parquet'
URL='https://huggingface.co/datasets/SoroushVahidi/lafc-evict/resolve/'+REV+'/'+FILE
DIGEST='9f061ca28b72a642e52e59a4f80d5a35bf4536924ce9d81a08c847a82a20b4f8'
def load(path=None):
    import pyarrow.parquet as pq
    if path is None:
        with urlopen(URL,timeout=30) as response: data=response.read(288276)
    else:
        data=Path(path).read_bytes()
    if len(data)!=288275 or hashlib.sha256(data).hexdigest()!=DIGEST:
        raise ValueError('Unexpected partition bytes')
    table=pq.ParquetFile(BytesIO(data)).read(columns=['decision_t','candidate_page_id','y_loss'])
    if table.num_rows!=131072:raise ValueError('Unexpected partition length')
    return table
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--input',type=Path)
    t=load(parser.parse_args().input);print(f'{t.num_rows} candidate rows; first request index {t["decision_t"][0].as_py()}')
