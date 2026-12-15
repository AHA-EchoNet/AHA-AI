"""AHA 10.0. Causal decoder, exact NumPy backward pass, no external weights."""
import numpy as np


class Decoder:
    def __init__(self, vocab, width=160, layers=4, heads=4, context=64, seed=10):
        if width % heads:
            raise ValueError("head width")
        self.cfg = dict(vocab=vocab,width=width,layers=layers,heads=heads,context=context)
        rng = np.random.default_rng(seed)
        self.p = {}
        def weight(k,m,n,scale):
            self.p[k] = rng.normal(0,scale,(m,n)).astype('f')
        d = width
        weight('word',vocab,d,.08)
        weight('pos',context,d,.025)
        for i in range(layers):
            weight(f'q{i}',d,3*d,d**-.5)
            weight(f'o{i}',d,d,(2*layers*d)**-.5)
            weight(f'u{i}',d,4*d,d**-.5)
            weight(f'v{i}',4*d,d,(8*layers*d)**-.5)
        weight('out',d,vocab,.03)

    def forward(self,ids,targets=None):
        p = self.p
        b,t = ids.shape
        d,h = self.cfg['width'],self.cfg['heads']
        if not 0<t<=self.cfg['context']:
            raise ValueError("context")
        g = {}
        def linear(x,k):
            def back(dy):
                g[k] = x.T@dy
                return dy@p[k].T
            return x@p[k],back

        def rms(x):
            r = 1/np.sqrt((x*x).mean(1,keepdims=True)+1e-5)
            y = x*r
            return y,lambda dy:r*(dy-y*(y*dy).mean(1,keepdims=True))

        def attention(x):
            q,k,v = x.reshape(b,t,3,h,d//h).transpose(2,0,3,1,4)
            scale = (d//h)**-.5
            scores = (q@k.swapaxes(-2,-1))*scale
            scores[...,np.triu_indices(t,1)[0],np.triu_indices(t,1)[1]] = -np.inf
            a = np.exp(scores-scores.max(-1,keepdims=True))
            a /= a.sum(-1,keepdims=True)
            def back(dy):
                dy = dy.reshape(b,t,h,d//h).transpose(0,2,1,3)
                da = dy@v.swapaxes(-2,-1)
                ds = a*(da-(a*da).sum(-1,keepdims=True))*scale
                parts = ds@k,ds.swapaxes(-2,-1)@q,a.swapaxes(-2,-1)@dy
                return np.stack(parts,axis=2).transpose(0,3,2,1,4).reshape(b*t,3*d)
            return (a@v).transpose(0,2,1,3).reshape(b*t,d),back

        def block(x,i):
            z,n1 = rms(x)
            z,q = linear(z,f'q{i}')
            z,a = attention(z)
            z,o = linear(z,f'o{i}')
            x = x+z
            z,n2 = rms(x)
            z,u = linear(z,f'u{i}')
            mask = z>0
            z,v = linear(np.maximum(z,0),f'v{i}')
            def back(dy):
                dx = dy+n2(u(v(dy)*mask))
                return dx+n1(q(a(o(dx))))
            return x+z,back

        x = (p['word'][ids]+p['pos'][:t]).reshape(b*t,d)
        tape = []
        for i in range(self.cfg['layers']):
            x,f = block(x,i)
            tape.append(f)
        x,n = rms(x)
        if targets is None:
            return x.reshape(b,t,d)[:,-1]@p['out']
        y = targets.ravel()
        active = y>=0
        idx = y[active]
        if not len(idx):
            raise ValueError("empty loss")
        logits,out = linear(x[active],'out')
        logits -= logits.max(1,keepdims=True)
        prob = np.exp(logits)
        total = prob.sum(1,keepdims=True)
        rows = np.arange(len(idx))
        loss = (np.log(total[:,0])-logits[rows,idx]).mean()
        prob /= total
        prob[rows,idx] -= 1
        dx = np.zeros_like(x)
        dx[active] = out(prob/len(idx))
        dx = n(dx)
        for f in reversed(tape):
            dx = f(dx)
        dx = dx.reshape(b,t,d)
        g['pos'] = np.zeros_like(p['pos'])
        g['pos'][:t] = dx.sum(0)
        g['word'] = np.zeros_like(p['word'])
        np.add.at(g['word'],ids,dx)
        return loss,g
