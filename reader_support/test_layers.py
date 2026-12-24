import csv
from pathlib import Path
import tempfile
import unittest
from check_layers import compare,HEADER

class ComparisonTests(unittest.TestCase):
    def test_mutations(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/"a",Path(d)/"b"
            source=[HEADER]+[[str(i),"1","2","3","4","5","0.7"] for i in range(28)]
            def write(p,rows):
                with p.open("w",newline="") as f:csv.writer(f).writerows(rows)
            write(a,source)
            mutations=[("seconds",1,6,"15"),("scientific",7,2,"3"),("time",1,6,"NaN"),("negative",1,6,"-1"),("header",0,3,"mass"),("duplicate",3,0,"1")]
            for name,row,col,value in mutations:
                with self.subTest(name=name):
                    changed=[r[:] for r in source];changed[row][col]=value;write(b,changed)
                    if name=="seconds":self.assertEqual(len(compare(a,b)["timings"]),28)
                    else:
                        with self.assertRaises(ValueError):compare(a,b)
            for changed in (source[:-1],source+[source[-1]],source[:1]+source[2:3]+source[1:2]+source[3:]):
                write(b,changed)
                with self.assertRaises(ValueError):compare(a,b)
if __name__=="__main__":unittest.main()
