import argparse, json, math, random, time
from pathlib import Path
import torch
from torch import nn
import torch.nn.functional as F
ROOT=Path(__file__).resolve().parent
BLOCK, WIDTH, HEADS, LAYERS=96,128,4,5

def corpus():
    rows=set(); unseen=set()
    for p in ['Ada','Emil','Sara','Nora','Jonas','Mina','Oda','Ivar','Lina','Maja','Noah','Lea']:
        for loc in ['parken','biblioteket','skolen','museet','hagen','byen','skogen','kafeen','verkstedet','havnen']:
            for obj in ['en bok','et kart','en blyant','et bilde','en notatbok','en kopp','et brev','en tegning']:
                for when in ['om morgenen','etter lunsj','før middag','om kvelden']:
                    rows.add(f'{p} gikk til {loc} {when}. Der fant {p} {obj}.')
                    rows.add(f'{p} tok med {obj} til {loc} {when}. Det ble en fin dag.')
                    rows.add(f'På vei til {loc} møtte {p} en venn. De snakket sammen {when}.')
                    rows.add(f'{when.capitalize()} ville {p} besøke {loc}. Først måtte {p} finne {obj}.')
                    rows.add(f'Hvor skal {p}? Til {loc}, svarte {p} og tok med {obj}.')
                    rows.add(f'{p} var glad for å se {obj}. Det lå ved inngangen til {loc}.')
                    rows.add(f'Det regnet {when}. Likevel bestemte {p} seg for å gå til {loc}.')
                    rows.add(f'Da {p} kom hjem fra {loc}, skrev {p} om dagen.')
                    unseen.add(f'Selv om det var sent, ble {p} værende ved {loc} for å lete etter {obj}.')
                    unseen.add(f'Hva fant {p} ved {loc}? Svaret var {obj}. Det skjedde {when}.')
    rows=sorted(rows); random.Random(42).shuffle(rows); n=len(rows)//10
    unseen=sorted(unseen); random.Random(44).shuffle(unseen)
    return rows[n:],rows[:n],unseen[:1000]

class AHA(nn.Module):
    def __init__(self,vocab):
        super().__init__(); self.emb=nn.Embedding(vocab,WIDTH); self.pos=nn.Embedding(BLOCK,WIDTH)
        self.layers=nn.TransformerEncoder(nn.TransformerEncoderLayer(WIDTH,HEADS,WIDTH*4,dropout=0,activation='gelu',batch_first=True,norm_first=True),LAYERS,enable_nested_tensor=False)
        self.norm=nn.LayerNorm(WIDTH); self.head=nn.Linear(WIDTH,vocab,bias=False); self.head.weight=self.emb.weight
        for m in self.modules():
            if isinstance(m,(nn.Linear,nn.Embedding)):
                nn.init.normal_(m.weight,std=.02)
                if getattr(m,'bias',None) is not None: nn.init.zeros_(m.bias)
    def forward(self,x):
        t=x.shape[1]; mask=torch.ones(t,t,dtype=torch.bool,device=x.device).triu(1)
        h=self.emb(x)+self.pos(torch.arange(t,device=x.device))
        return self.head(self.norm(self.layers(h,mask=mask,is_causal=True)))

@torch.no_grad()
def sample(model,prompt,alphabet,count=80,seed=123):
    stoi={c:i for i,c in enumerate(alphabet)}
    if not prompt or any(c not in stoi for c in prompt): raise ValueError('Prompt must be nonempty and use the training alphabet.')
    g=torch.Generator().manual_seed(seed); ids=torch.tensor([[stoi[c] for c in prompt]]); model.eval()
    for _ in range(count):
        probs=(model(ids[:,-BLOCK:])[:,-1]/.8).softmax(-1)
        ids=torch.cat([ids,torch.multinomial(probs,1,generator=g)],1)
    return ''.join(alphabet[i] for i in ids[0].tolist())

def train(steps,batch_size):
    torch.manual_seed(42); torch.set_num_threads(3); tr,va,ood=corpus(); assert not set(tr)&set(va) and not set(tr)&set(ood) and not set(va)&set(ood)
    alphabet=sorted(set('\n'.join(tr)) | set('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyzæøåÆØÅ0123456789 .,!?-:')); stoi={c:i for i,c in enumerate(alphabet)}
    def encode(rows): return torch.tensor([stoi[c] for c in '\n'.join(rows)])
    train_ids,val_ids,ood_ids=encode(tr),encode(va),encode(ood); model=AHA(len(alphabet)); opt=torch.optim.AdamW(model.parameters(),lr=.0015); rng=torch.Generator().manual_seed(43)
    def batch(data,g):
        starts=torch.randint(len(data)-BLOCK,(batch_size,),generator=g); w=data[starts[:,None]+torch.arange(BLOCK+1)];return w[:,:-1],w[:,1:]
    def loss(x,y):return F.cross_entropy(model(x).reshape(-1,len(alphabet)),y.reshape(-1))
    @torch.no_grad()
    def evaluate(data):
        model.eval();g=torch.Generator().manual_seed(99);v=sum(float(loss(*batch(data,g))) for _ in range(8))/8;model.train();return v
    start=time.monotonic(); initial=evaluate(val_ids); history=[{'step':0,'validation_loss':initial,'unseen_template_loss':evaluate(ood_ids)}];print('baseline',initial,flush=True)
    for step in range(1,steps+1):
        opt.zero_grad(set_to_none=True);l=loss(*batch(train_ids,rng));l.backward();nn.utils.clip_grad_norm_(model.parameters(),1);opt.step()
        if step%50==0 or step==steps:
            v=evaluate(val_ids); o=evaluate(ood_ids); history.append({'step':step,'validation_loss':v,'unseen_template_loss':o});print(step,v,o,flush=True)
    model.eval()
    with torch.no_grad():
        x=train_ids[:24][None];y=x.clone();y[:,12:]=(y[:,12:]+1)%len(alphabet);causal=bool(torch.allclose(model(x)[:,:12],model(y)[:,:12],atol=1e-5,rtol=1e-5))
    assert causal
    weights=ROOT/'aha-micro-0.2.pt';torch.save({'state_dict':model.state_dict(),'alphabet':alphabet,'config':{'block':BLOCK,'width':WIDTH,'heads':HEADS,'layers':LAYERS}},weights)
    restored=AHA(len(alphabet));restored.load_state_dict(torch.load(weights,weights_only=True)['state_dict']);restored.eval()
    with torch.no_grad(): assert torch.equal(model(x),restored(x))
    report={'parameters':sum(p.numel() for p in model.parameters()),'train_sentences':len(tr),'validation_sentences':len(va),'unseen_template_sentences':len(ood),'train_characters':len(train_ids),'validation_characters':len(val_ids),'vocab_size':len(alphabet),'steps':steps,'batch_size':batch_size,'characters_processed':steps*batch_size*BLOCK,'seconds':round(time.monotonic()-start,2),'initial_validation_loss':initial,'final_validation_loss':history[-1]['validation_loss'],'initial_perplexity':math.exp(initial),'final_perplexity':math.exp(history[-1]['validation_loss']),'causal_mask_test':causal,'checkpoint_reload_test':True,'sentence_split_disjoint':True,'history':history,'samples':[sample(restored,p,alphabet,80,123+i) for i,p in enumerate(['Ada gikk','Nora tok','Hvor skal Jonas?','Selv om det var sent','Hva er historie?'])]}
    (ROOT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=False,indent=2),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--steps',type=int,default=300);p.add_argument('--batch',type=int,default=8);p.add_argument('--prompt');p.add_argument('--count',type=int,default=80);a=p.parse_args()
    if a.prompt is None:train(a.steps,a.batch)
    else:
        torch.set_num_threads(3);ck=torch.load(ROOT/'aha-micro-0.2.pt',weights_only=True);m=AHA(len(ck['alphabet']));m.load_state_dict(ck['state_dict']);print(sample(m,a.prompt,ck['alphabet'],a.count))
