"""Exercise intermediate comparisons and a scientific mutation using one synthetic cell."""
import csv,tempfile,json
from argparse import Namespace
from pathlib import Path
import numpy as np
from full_panel import save,sha,one_cell,csvfile,H
from test_full import SyntheticModel
from compare_panel import compare,enumerate_counts

def main():
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp);out=d/'panel';ref=d/'ref';arc=d/'archive';w='metakv-1-87aea19d';k=32
        (out/'cells').mkdir(parents=True);ref.mkdir();(arc/'results').mkdir(parents=True)
        seq=np.arange(50000,dtype=np.int32)%32;seq[40003:40012]=np.arange(66,75)
        r=one_cell(out/'cells',w,k,seq,{h:np.ones(7) for h in H},{h:SyntheticModel() for h in H},{'synthetic':True})
        a=out/'cells'/w/'32';b=arc/'cells'/w/'32';b.mkdir(parents=True)
        for n in ('t.npy','ids.npy'):(b/n).write_bytes((a/n).read_bytes())
        for h in H:
            with np.load(a/f'H{h}.npz') as z:
                _,u=enumerate_counts(z['y'],z['l'],z['g']);np.savez_compressed(b/f'H{h}.npz',**dict(z),u=u)
        save(b/'receipt.json',{'members':{p.name:sha(p) for p in b.iterdir()}})
        csvfile(ref/'exact.csv',r['rows']);csvfile(arc/'results/exact.csv',r['rows'])
        args=Namespace(out=d/'checked',panel=out,archive=arc,reference=ref,partial=True)
        for expected in (0,1):
            compare(args);res=json.loads((args.out/'comparison.json').read_text())
            assert res['cells']==1 and len(res['remaining_cells'])==19 and res['intermediate_mismatches']==expected and res['verdict']=='INCOMPLETE'
            if expected==0:
                t=np.load(a/'t.npy');t[0]+=1;np.save(a/'t.npy',t);r['files']['t.npy']=sha(a/'t.npy');save(a/'cell.json',r)
    print('COMPARATOR_FIXTURE_OK')
if __name__=='__main__':main()

