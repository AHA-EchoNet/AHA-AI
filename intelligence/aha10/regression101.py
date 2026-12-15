"""Replay 10.0 stress prompts on both quantized models."""
import json
import sys
from chat10 import load
from export10 import quantize
from expand101 import enable,d
from release10 import stress


def run():
    base = load(sys.argv[1],True)
    quantize(base)
    before = stress(base)
    enable()
    new = load(sys.argv[2],True)
    quantize(new)
    # Reuse the old sampling lists while retaining all new token IDs.
    del d.NAMES[24:]
    del d.CITIES[12:]
    del d.JOBS[12:]
    return dict(before=before,after=stress(new))


if __name__=="__main__":
    print(json.dumps(run()))
