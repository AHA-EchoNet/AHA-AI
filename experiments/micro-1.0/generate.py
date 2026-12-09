"""Generate experimental text directly from independently trained Micro weights."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import torch
from train import Micro, PROMPT_BOUNDARY, WHOLE_TEXT
from aha_tokenizer import BOS, EOS, PAD, load


def open_model(checkpoint, tokenizer_path):
    tokenizer, metadata = load(tokenizer_path)
    checkpoint = torch.load(checkpoint, map_location="cpu", weights_only=True)
    if checkpoint["tokenizer_sha256"] != hashlib.sha256(Path(tokenizer_path).read_bytes()).hexdigest():
        raise ValueError("Checkpoint tokenizer checksum mismatch")
    if (checkpoint["corpus_id"] != metadata["corpus_id"]
            or checkpoint["mode"] != metadata["mode"]
            or checkpoint["config"]["vocab"] != tokenizer.vocab_size):
        raise ValueError("Checkpoint and tokenizer metadata mismatch")
    protocol = checkpoint.get("quiz_tokenization", WHOLE_TEXT)
    if protocol not in (PROMPT_BOUNDARY, WHOLE_TEXT):
        raise ValueError("Unsupported checkpoint quiz tokenization")
    model = Micro(**checkpoint["config"])
    model.load_state_dict(checkpoint["state_dict"], strict=True)
    model.eval()
    return model, tokenizer, {**metadata, "quiz_tokenization": protocol}


@torch.no_grad()
def generate(model, tokenizer, prompt, count=80, temperature=0.8, top_k=40, seed=42):
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("Prompt must not be empty")
    if type(count) is not int or not 1 <= count <= 1024:
        raise ValueError("Token count must be 1..1024")
    if not math.isfinite(temperature) or temperature < 0:
        raise ValueError("Temperature must be finite and nonnegative")
    if type(top_k) is not int or top_k < 0:
        raise ValueError("top_k must be a nonnegative integer")
    if len(prompt.encode("utf-8")) > 32768:
        raise ValueError("Prompt too long")
    model.eval()
    block = model.config["block"]
    ids = [BOS] + tokenizer.encode(prompt)
    generated = []
    rng = torch.Generator(device="cpu").manual_seed(seed)
    stop = "length"
    for _ in range(count):
        x = torch.tensor([ids[-block:]], dtype=torch.long)
        logits = model(x)[0,-1].clone()
        logits[PAD] = logits[BOS] = -torch.inf
        if not torch.isfinite(logits).any():
            raise RuntimeError("No valid next-token logits")
        if temperature == 0:
            next_id = int(logits.argmax())
        else:
            logits = logits / temperature
            if top_k:
                values, indices = torch.topk(logits, min(top_k, logits.numel()-2))
                next_id = int(indices[torch.multinomial(values.softmax(-1), 1, generator=rng)].item())
            else:
                next_id = int(torch.multinomial(logits.softmax(-1), 1, generator=rng).item())
        if next_id == EOS:
            stop = "eos"
            break
        generated.append(next_id)
        ids.append(next_id)
    raw = b"".join(tokenizer.bytes[i] for i in generated)
    try:
        continuation = raw.decode("utf-8", errors="strict")
        valid_utf8 = True
    except UnicodeDecodeError:
        continuation = raw.decode("utf-8", errors="replace")
        valid_utf8 = False
    return {"prompt": prompt, "continuation": continuation,
            "generated_tokens": len(generated), "stop": stop,
            "valid_utf8": valid_utf8, "temperature": temperature,
            "top_k": top_k, "seed": seed, "context_tokens": block}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("checkpoint", type=Path)
    p.add_argument("tokenizer", type=Path)
    p.add_argument("--prompt", action="append", required=True)
    p.add_argument("--count", type=int, default=80)
    p.add_argument("--temperature", type=float, default=0.8)
    p.add_argument("--top-k", type=int, default=40)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    torch.set_num_threads(2)
    model, tok, metadata = open_model(a.checkpoint, a.tokenizer)
    report = {"mode": metadata["mode"], "corpus_id": metadata["corpus_id"],
              "quiz_tokenization": metadata["quiz_tokenization"],
              "checkpoint_sha256": hashlib.sha256(a.checkpoint.read_bytes()).hexdigest(),
              "experimental": True, "samples": [
                  generate(model,tok,prompt,a.count,a.temperature,a.top_k,a.seed+i)
                  for i,prompt in enumerate(a.prompt)]}
    output = json.dumps(report, ensure_ascii=False, indent=2)+"\n"
    if a.out:
        with a.out.open("x",encoding="utf-8") as f:
            f.write(output)
    print(output, end="")


if __name__ == "__main__":
    main()
