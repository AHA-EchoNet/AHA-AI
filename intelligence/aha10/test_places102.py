import subprocess
import sys
import unittest
from pathlib import Path


class Places(unittest.TestCase):
    def test_splits(self):
        subprocess.run([sys.executable,"-B","-c","""
import random
from places102 import *
enable()
rng = random.Random(32)
assert len(d.VOCAB)==193
seq = prompt("Operahuset ligger i Oslo. Grieghallen ligger i Bergen.",
             "Hvor ligger Operahuset? Og Grieghallen?",True)
assert seq.count(d.IDS["<kilde>"])==2
assert seq[seq.index(d.IDS['grieghallen'])-1]==d.IDS["<kilde>"]
for _ in range(500):
    s,q,a = example(rng,True)
    assert len(prompt(s,q,True))+len(d.tokens(a))<64
    if a!=d.UNKNOWN:
        name = a.split()[0]
        assert name==[w for w in d.tokens(q) if w in SITES][-1]
        for w in a.split():
            for bank in (YEARS,d.CITIES):
                if w in bank:
                    assert w not in d.choices(SITES.index(name),bank,False)
"""],cwd=Path(__file__).parent,check=True)
