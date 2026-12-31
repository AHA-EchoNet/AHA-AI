import unittest
import subprocess
import sys
from pathlib import Path


class Expansion(unittest.TestCase):
    def test_extension(self):
        subprocess.run([sys.executable,"-B","-c","""
from expand101 import enable,scenario,d
import random
old=d.VOCAB.copy()
enable()
enable()
assert old==d.VOCAB[:113]
assert len(d.IDS)==len(d.VOCAB)==154
assert [len(a) for a in (d.NAMES,d.CITIES,d.JOBS)]==[36,24,24]
rng=random.Random(4)
for _ in range(500):
    s,q,a=scenario(rng,True)
    assert len(d.prompt(s,q,True))+len(d.tokens(a))<64
    for word in d.tokens(a):
        assert word in d.IDS
    if a!=d.UNKNOWN:
        name=d.tokens(a)[0]
        assert name in d.NAMES
        for word in d.tokens(a):
            for bank in (d.CITIES,d.JOBS):
                if word in bank:
                    assert word not in d.choices(d.NAMES.index(name),bank,False)
"""],cwd=Path(__file__).parent,check=True)
