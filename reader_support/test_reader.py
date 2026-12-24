import csv
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import reader

class ReaderTests(unittest.TestCase):
    def test_missing_and_corrupt(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"missing"
            with self.assertRaisesRegex(ValueError,"missing pinned"):
                reader.object_file(p,"0"*64,"",True)
            p.write_text("bad")
            with self.assertRaisesRegex(ValueError,"invalid pinned"):
                reader.object_file(p,"0"*64,"",True)

    def test_partial_child(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"seal.json"
            with self.assertRaises(subprocess.CalledProcessError) as observed:
                reader.call("-c","import os,signal,sys;from pathlib import Path;Path(sys.argv[1]).write_text('{}');os.kill(os.getpid(),signal.SIGTERM)",p)
            self.assertEqual(observed.exception.returncode,-15)
            self.assertEqual(json.loads(p.read_text()),{})

    def test_broken_source_path(self):
        with self.assertRaises(FileNotFoundError):
            reader.digest(ROOT/"missing-input-file")

if __name__=="__main__":unittest.main()
