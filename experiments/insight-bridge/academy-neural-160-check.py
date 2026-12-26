"""Independent finite-difference check and frozen Python/JS comparison."""
import importlib.util, subprocess, json
import numpy as np
from pathlib import Path
here=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("neural",here/"academy-neural-160.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
rng=np.random.default_rng(42);a=m.init(rng)
x=rng.integers(0,m.N,(3,m.K));y=rng.integers(0,m.N,3)
_,grads=m.grad(a,x,y)
for k in range(5):
    ix=np.unravel_index(np.abs(grads[k]).argmax(),grads[k].shape)
    orig=a[k][ix];eps=.001
    def loss():return float(-np.log(m.forward(a,x)[2][np.arange(3),y]).mean())
    a[k][ix]=orig+eps;hi=loss();a[k][ix]=orig-eps;lo=loss();a[k][ix]=orig
    assert abs((hi-lo)/(2*eps)-grads[k][ix])<.001,(k,ix)
a=m.load(here/"academy-160.json")
contexts=["","kirken", "historien om", "a"*40, "øå"]
p=np.array([m.forward(a,np.pad(m.encode(t),(m.K,0))[-m.K:][None,:])[2][0] for t in contexts])
script='const l=require("./academy-neural-160.cjs"),w=l.open();console.log(JSON.stringify('+json.dumps(contexts)+'.map(t=>l.predict(w,t))))'
other=json.loads(subprocess.check_output(["node","-e",script],cwd=here))
assert np.max(np.abs(p-other))<2e-6
print("5 gradient checks and 5 Python/JavaScript distribution checks passed")
