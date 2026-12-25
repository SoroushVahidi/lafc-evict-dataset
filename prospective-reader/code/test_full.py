"""Exercise checkpoint recovery, direct pair counting, and source integrity on synthetic data."""
import tempfile
from pathlib import Path
import numpy as np
from full_panel import H,one_cell,build_sources,load,require
from test_candidate import main as fixture
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from compare_panel import enumerate_counts
from replay import census

class SyntheticModel:
    def predict(self,x):return x[:,0]+x[:,5]

def main():
    fixture()
    rng=np.random.default_rng(312)
    y=rng.integers(0,5,(7,32),dtype=np.uint8);l=rng.integers(1,33,(7,32),dtype=np.uint16);g=rng.integers(1,33,(7,32),dtype=np.uint16)
    direct,u=enumerate_counts(y,l,g);np.testing.assert_array_equal(direct,census(y,l,g,4));assert all(direct.sum(axis=1)==sum(u))
    seq=np.arange(50000,dtype=np.int32)%32;seq[40001:40016]=np.arange(66,81)
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);name='metakv-1-87aea19d';coef={h:np.ones(7) for h in H};boost={h:SyntheticModel() for h in H}
        a=one_cell(root,name,32,seq,coef,boost,{'fixture':1});assert a['physical']>0
        assert one_cell(root,name,32,seq,coef,boost,{'fixture':1})==a
        for action in (lambda:one_cell(root,name,32,seq,coef,boost,{'fixture':2}),):
            try:action()
            except ValueError:pass
            else:raise AssertionError('Wrong binding accepted')
        (root/name/'32/t.npy').write_bytes(b'plausible invalid member')
        try:one_cell(root,name,32,seq,coef,boost,{'fixture':1})
        except ValueError:pass
        else:raise AssertionError('Tampered checkpoint accepted')
    print('FULL_FIXTURE_OK')
if __name__=='__main__':main()

