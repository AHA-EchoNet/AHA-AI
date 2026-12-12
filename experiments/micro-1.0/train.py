"""Train AHA Micro from random weights using a frozen AHA corpus."""
import argparse
import hashlib
import json
import math
import random
import sys
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "knowledge"))
from aha_tokenizer import BOS, EOS, PAD, checked_trainer_rows, load
from knowledge import quiz_parts

PROMPT_BOUNDARY = "prompt-boundary-v1"
WHOLE_TEXT = "whole-text-v1"

PRESETS = {
    "small": dict(block=64, width=64, heads=4, layers=2),
    "wide": dict(block=64, width=128, heads=4, layers=4),
    "wide-long": dict(block=128, width=128, heads=4, layers=4),
    # Experimental only: fresh weights and larger positional embeddings.
    "academy-3": dict(block=4096, width=256, heads=8, layers=6),
    "wide-insight": dict(block=1024, width=128, heads=4, layers=4),
}


def training_parts(row, quiz_tokenization):
    if row["kind"] != "quiz" or quiz_tokenization == WHOLE_TEXT:
        return row["text"]
    parts = quiz_parts(row["qa"])
    if "".join(parts) != row["text"]:
        raise ValueError("Quiz text does not match its structured question and answer")
    return parts


def encode_document(text_or_parts, tokenizer):
    if isinstance(text_or_parts, str):
        return tokenizer.encode(text_or_parts, boundaries=True)
    # Training must see the exact same tokens through "Svar:" as generation.
    # Keep the ordinary tokenizer and text, but prevent merges across this cut.
    return [BOS] + [i for part in text_or_parts for i in tokenizer.encode(part)] + [EOS]


class Micro(nn.Module):
    def __init__(self, vocab, block=64, width=64, heads=4, layers=2):
        super().__init__()
        self.config = dict(vocab=vocab, block=block, width=width, heads=heads, layers=layers)
        self.token = nn.Embedding(vocab, width)
        self.position = nn.Embedding(block, width)
        self.stack = nn.TransformerEncoder(
            nn.TransformerEncoderLayer(width, heads, width*4, dropout=0.0,
                                       activation="gelu", batch_first=True, norm_first=True),
            layers, enable_nested_tensor=False)
        self.norm = nn.LayerNorm(width)
        self.output = nn.Linear(width, vocab, bias=False)
        self.output.weight = self.token.weight
        for module in self.modules():
            if isinstance(module, (nn.Linear, nn.Embedding)):
                nn.init.normal_(module.weight, std=0.02)
                if getattr(module, "bias", None) is not None:
                    nn.init.zeros_(module.bias)

    def features(self, x):
        t = x.size(1)
        if not 1 <= t <= self.config["block"]:
            raise ValueError("Sequence outside context window")
        mask = torch.ones((t,t), dtype=torch.bool, device=x.device).triu(1)
        h = self.token(x) + self.position(torch.arange(t, device=x.device))
        return self.norm(self.stack(h, mask=mask, is_causal=True))

    def forward(self, x):
        return self.output(self.features(x))


def windows(texts, tokenizer, block):
    rows = []
    for text in texts:
        ids = encode_document(text, tokenizer)
        # No concatenation across records; each target appears once per document.
        for start in range(0, len(ids)-1, block):
            x = ids[start:start+block]
            y = ids[start+1:start+block+1]
            x = x[:len(y)]
            rows.append((x + [PAD]*(block-len(x)), y + [PAD]*(block-len(y))))
    if not rows:
        raise ValueError("No training windows")
    return rows


def batch(rows):
    return torch.tensor([r[0] for r in rows], dtype=torch.long), torch.tensor([r[1] for r in rows], dtype=torch.long)


def total_loss(model, x, y):
    if model.config["block"] == 4096:
        # Only trailing columns ignored by every row can be omitted.
        columns = (y != PAD).any(dim=0).nonzero()
        if columns.numel():
            end = int(columns[-1, 0]) + 1
            x, y = x[:, :end], y[:, :end]
    return F.cross_entropy(model(x).reshape(-1, model.config["vocab"]),
                           y.reshape(-1), ignore_index=PAD, reduction="sum")


@torch.no_grad()
def evaluate(model, rows, batch_size):
    model.eval()
    loss, count = 0.0, 0
    for start in range(0,len(rows),batch_size):
        x,y = batch(rows[start:start+batch_size])
        loss += float(total_loss(model,x,y))
        count += int((y!=PAD).sum())
    if not count or not math.isfinite(loss):
        raise ValueError("Invalid validation loss")
    return loss/count, count


def train(root, tokenizer_path, out, steps=100, batch_size=8, seed=42, allow_demo=False,
          validation_interval=25, quiz_tokenization=PROMPT_BOUNDARY, preset="small"):
    if preset not in PRESETS:
        raise ValueError("Unknown model preset")
    if steps < 1 or batch_size < 1:
        raise ValueError("Positive steps and batch size required")
    if type(validation_interval) is not int or validation_interval < 1:
        raise ValueError("Positive validation interval required")
    if quiz_tokenization not in (PROMPT_BOUNDARY, WHOLE_TEXT):
        raise ValueError("Unsupported quiz tokenization")
    out = Path(out)
    if out.exists():
        raise FileExistsError(out)
    tok, metadata = load(tokenizer_path)
    corpus_id, mode, train_rows, train_sha = checked_trainer_rows(root,"train")
    val_id, val_mode, val_rows, _ = checked_trainer_rows(root,"validation")
    if corpus_id != val_id or mode != val_mode or metadata["corpus_id"] != corpus_id or metadata["mode"] != mode or metadata["train_sha256"] != train_sha:
        raise ValueError("Corpus and tokenizer do not match")
    if mode != "reviewed" and not (mode == "demo" and allow_demo):
        raise ValueError("Demo training requires explicit opt-in")
    torch.manual_seed(seed)
    torch.set_num_threads(2)
    rng = random.Random(seed)
    model = Micro(tok.vocab_size, **PRESETS[preset])
    block = model.config["block"]
    tr, va = (windows((training_parts(row,quiz_tokenization) for row in rows),tok,block)
              for rows in (train_rows,val_rows))
    optimizer = torch.optim.AdamW(model.parameters(),lr=0.001)
    initial, val_tokens = evaluate(model,va,batch_size)
    history = [{"step":0,"validation_loss":initial}]
    best, best_state = None, None
    tokens_processed = 0
    for step in range(1,steps+1):
        model.train()
        x,y = batch([rng.choice(tr) for _ in range(batch_size)])
        count = int((y!=PAD).sum())
        optimizer.zero_grad(set_to_none=True)
        loss = total_loss(model,x,y)/count
        if not torch.isfinite(loss):
            raise ValueError("Nonfinite training loss")
        loss.backward()
        nn.utils.clip_grad_norm_(model.parameters(),1.0)
        optimizer.step()
        tokens_processed += count
        if step == steps or step % validation_interval == 0:
            value,_ = evaluate(model,va,batch_size)
            measurement = {"step":step,"validation_loss":value}
            history.append(measurement)
            if best is None or value < best["validation_loss"]:
                best = measurement
                # state_dict alone shares storage with the live parameters.
                # Copy now, so later steps cannot mutate the selected model.
                best_state = {name: value.detach().clone()
                              for name, value in model.state_dict().items()}
    model.eval()
    with torch.no_grad():
        x,_ = batch(tr[:1])
        changed = x.clone()
        changed[:,block//2:] = (changed[:,block//2:]+1)%tok.vocab_size
        if not torch.allclose(model(x)[:,:block//2],model(changed)[:,:block//2],atol=1e-5,rtol=1e-5):
            raise RuntimeError("Causal mask failed")
    out.mkdir(parents=True,exist_ok=False)
    tokenizer_sha = hashlib.sha256(Path(tokenizer_path).read_bytes()).hexdigest()
    checkpoint = out/"micro.pt"
    best_checkpoint = out/"micro-best.pt"
    checkpoint_metadata = {"config":model.config,"corpus_id":corpus_id,
                           "tokenizer_sha256":tokenizer_sha,"mode":mode,
                           "quiz_tokenization":quiz_tokenization}
    torch.save({**checkpoint_metadata, **history[-1], "state_dict":model.state_dict()},checkpoint)
    torch.save({**checkpoint_metadata, **best, "state_dict":best_state}, best_checkpoint)
    saved = torch.load(checkpoint,map_location="cpu",weights_only=True)
    restored = Micro(**saved["config"])
    restored.load_state_dict(saved["state_dict"])
    restored.eval()
    with torch.no_grad():
        if not torch.equal(model(x),restored(x)):
            raise RuntimeError("Checkpoint reload failed")
    saved_best = torch.load(best_checkpoint,map_location="cpu",weights_only=True)
    if (saved_best["step"] != best["step"] or
            saved_best["validation_loss"] != best["validation_loss"] or
            any(not torch.equal(tensor, saved_best["state_dict"][name])
                for name,tensor in best_state.items())):
        raise RuntimeError("Best checkpoint reload failed")
    final = history[-1]["validation_loss"]
    report = {"mode":mode,"corpus_id":corpus_id,"tokenizer_sha256":tokenizer_sha,
              "checkpoint_sha256":hashlib.sha256(checkpoint.read_bytes()).hexdigest(),
              "best_checkpoint_sha256":hashlib.sha256(best_checkpoint.read_bytes()).hexdigest(),
              "preset":preset,"config":model.config,"parameters":sum(p.numel() for p in model.parameters()),
              "training_records":len(train_rows),"validation_records":len(val_rows),
              "quiz_tokenization":quiz_tokenization,
              "train_windows":len(tr),"validation_windows":len(va),
              "validation_tokens":val_tokens,"tokens_processed":tokens_processed,
              "steps":steps,"batch_size":batch_size,"seed":seed,
              "initial_validation_loss":initial,"final_validation_loss":final,
              "best_validation_step":best["step"], "best_validation_loss":best["validation_loss"],
              "validation_interval":validation_interval,
              "history":history,"causal_mask_test":True,"checkpoint_reload_test":True}
    (out/"report.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus",type=Path)
    p.add_argument("tokenizer",type=Path)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--steps",type=int,default=100)
    p.add_argument("--batch",type=int,default=8)
    p.add_argument("--seed",type=int,default=42)
    p.add_argument("--validation-interval",type=int,default=25)
    p.add_argument("--quiz-tokenization",choices=(PROMPT_BOUNDARY,WHOLE_TEXT),
                   default=PROMPT_BOUNDARY)
    p.add_argument("--preset",choices=tuple(PRESETS),default="small")
    p.add_argument("--allow-demo",action="store_true")
    a=p.parse_args()
    print(json.dumps(train(a.corpus,a.tokenizer,a.out,a.steps,a.batch,a.seed,
                           a.allow_demo,a.validation_interval,a.quiz_tokenization,a.preset),indent=2))


if __name__=="__main__":
    main()
