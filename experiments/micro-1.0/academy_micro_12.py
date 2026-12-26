"""Isolated CPU experiment. No checkpoint promotion or user-supplied data."""
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import copy
import argparse
import json
import random

import torch
from train import Micro, batch, total_loss, train
from generate import generate, open_model
from evaluate import normalized, answer_line
from alpha_launch import prepare_demo
from aha_tokenizer import fit, PAD, BOS
from academy_norwegian_12 import contrast_dialogue, course, lesson_order, word_tokenizer, varied_training, contrast, conflicts, paraphrases, sentences
from academy_norwegian_12 import curriculum, grammar, dialogue, tokenizer, encode
from academy_norwegian_12 import context_pairs, balance_review, review_batch, retention, review_queue, prioritize

PROBES = (
    "Kilde:\nPlanter bruker lysenergi til å danne sukker fra vann og karbondioksid.\n"
    "Spørsmål: Hva er fotosyntese?\nSvar:",
    "prøven er varm. prøven er ikke varm. Hva bør vi teste?",
)


def emit(**values):
    print("ACADEMY12 "+json.dumps(values, ensure_ascii=False, sort_keys=True), flush=True)


def sample(model, tok, text, count):
    return generate(model, tok, text, count=count, temperature=0)


def probe(model, tok):
    results = []
    for prompt in PROBES:
        s = sample(model, tok, prompt, 16)
        results.append(dict(text=s["continuation"], stop=s["stop"], tokens=s["generated_tokens"],
                            valid=s["valid_utf8"], blank=not s["continuation"].strip()))
    return results


def diagnose():
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        root = prepare_demo(work)
        token_file = work/"tok.json"
        fit(root, token_file, vocab_size=512, allow_demo=True)
        for steps in (25, 150):
            out = work/str(steps)
            train(root, token_file, out, steps=steps, batch_size=4, seed=42,
                  preset="wide-long", validation_interval=steps, allow_demo=True)
            model, tok, _ = open_model(out/"micro-best.pt", token_file)
            emit(arm="original", steps=steps, samples=probe(model,tok))


def score(model, tok, validation):
    metrics = {}
    examples = {}
    successes = defaultdict(list)
    outcomes_all = []
    for skill, question, answer in validation:
        sentence = skill.startswith("setning_")
        context = skill.startswith("ctx_")
        pred = sample(model, tok, question, 12 if context else (56 if sentence else 40))
        text = pred["continuation"]
        output = answer_line(text)
        valid = pred["valid_utf8"]
        m = metrics.setdefault(skill,dict(n=0, correct=0, blank=0, invalid=0))
        m["n"] += 1
        correct = valid and normalized(output) == normalized(answer)
        if context:
            correct = valid and pred["stop"] == "eos" and text.strip() == answer
        if sentence:
            output = text.strip()
            if skill in ("setning_observasjon", "setning_hypotese"):
                # Lexical diagnostic only. A match need not imply a true statement.
                import re
                words = set(re.findall(r"\w+", output.casefold()))
                expected = answer.casefold().split()
                noun = expected[3] if skill == "setning_observasjon" else expected[0]
                color = expected[4].strip(".") if skill == "setning_observasjon" else expected[3].strip(",")
                m["noun_color"] = m.get("noun_color",0) + int(valid and {noun,color} <= words)
            correct = valid and pred["stop"] == "eos" and output == answer
        m["correct"] += int(correct)
        successes[skill].append(correct)
        outcomes_all.append(correct)
        m["blank"] += int(not text.strip())
        m["invalid"] += int(not valid)
        examples.setdefault(skill, dict(expected=answer, generated=output))
    complete = {}
    for tag in ("kjent_", "ny_", "fersk_"):
        outcomes = [successes[tag+k] for k in ("person","farge","ting")]
        if any(outcomes):
            assert all(len(group)==32 for group in outcomes)
            complete[tag+"alle_tre"] = sum(all(triple) for triple in zip(*outcomes))
    agreement = successes["enighet"]
    if agreement:
        assert len(agreement)==32
        complete["alle_fire"] = sum(all(agreement[i:i+4]) for i in range(0,32,4))
    paired = [ok for (skill,_,_),ok in zip(validation, outcomes_all) if skill.startswith(("setning_dialog_","setning_ny_")) or skill in ("setning_nåtid","setning_fortid","setning_fremtid")]
    if paired:
        assert len(paired) == 160
        complete["pronoun_pairs"] = sum(paired[i] and paired[i+10] for i in range(160) if i%20 < 10)
    pairs = [(row[0],ok) for row,ok in zip(validation,outcomes_all) if row[0].startswith("ctx_")]
    if pairs:
        assert len(pairs)==1280
        for (tag,a),(_,b) in zip(pairs[::2],pairs[1::2]):
            key = "ctx_revision" if tag in ("ctx_changed","ctx_unchanged") else tag
            complete[key] = complete.get(key,0)+int(a and b)
    return metrics, examples, complete, successes


@torch.no_grad()
def mastered_training_rows(model, pool):
    """Check all target tokens including EOS with a causal forward pass."""
    model.eval()
    correct = set()
    for start in range(0, len(pool), 32):
        part = pool[start:start+32]
        size = max(len(x) for x,y in part)
        x,y = batch([(a+[PAD]*(size-len(a)),b+[PAD]*(size-len(b))) for a,b in part])
        logits = model(x)
        logits[:,:,PAD] = logits[:,:,BOS] = -torch.inf
        ok = ((logits.argmax(-1) == y) | (y == PAD)).all(dim=1)
        correct.update(start+i for i,passed in enumerate(ok.tolist()) if passed)
    model.train()
    return correct


def experiment(arm, seed, validation, explicit=False, variant="base"):
    contextual = variant == "context"
    if contextual:
        variant = "balanced"
    study = variant in ("mixed","staged","repeat","dialog","replica","review","adaptive","balanced")
    tok = tokenizer() if study or variant == "base" else word_tokenizer()
    if study:
        validation = validation + list(course("validation"))
    dialog = variant in ("dialog","replica","review","adaptive","balanced")
    if dialog:
        validation += list(contrast_dialogue("validation"))
        turns = defaultdict(list)
        for row in contrast_dialogue("train"):
            turns[row[0]].append(encode(tok,row))
    if contextual:
        validation += list(context_pairs("validation"))
        contexts = defaultdict(list)
        for row in context_pairs("train"):
            contexts[row[0]].append(encode(tok,row))
    width = 128 if variant == "wide" else 96
    data = defaultdict(list)
    rows = list(varied_training()) if arm in ("varied", "paraphrase", "sentence_replay") else curriculum(arm=="expanded")
    if arm in ("paraphrase", "sentence_replay"):
        rows.extend(paraphrases("train"))
    if arm == "sentence_replay":
        new = defaultdict(list)
        for row in sentences("train", explicit):
            new[row[0]].append(encode(tok,row))
    for row in rows:
        data[row[0]].append(encode(tok,row))
    skills = sorted(data)
    torch.manual_seed(seed)
    rng = random.Random(seed)
    model = Micro(tok.vocab_size, block=128, width=width, heads=4, layers=3)
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.001)
    checkpoints = (300, 1000)
    if arm == "sentence_replay":
        checkpoints = (1000, 2000, 3000) if explicit else (1000, 2000)
    if study:
        lessons = defaultdict(list)
        for row in course("train"):
            lessons[row[0]].append(encode(tok,row))
        grammar_keys = ("verbbøying","substantiv","adjektivsamsvar","ordstilling")
        order = lesson_order(seed, variant == "mixed" or dialog)
        if dialog:
            checkpoints = (2000, 3000)
        trace = hashlib.sha256()
        def draw(pool, keys, count):
            return [rng.choice(pool[rng.choice(keys)]) for _ in range(count)]
    def fingerprint(step):
        digest = hashlib.sha256()
        for tensor in model.parameters():
            digest.update(bytes(tensor.detach().contiguous().view(torch.uint8).flatten().tolist()))
        emit(arm="fingerprint",seed=seed,variant=variant,steps=step,
             batches=trace.hexdigest(),weights=digest.hexdigest())

    if dialog:
        fingerprint(0)
    baseline = None
    policy = "evidence" if variant == "adaptive" else "standard"
    if variant == "balanced":
        policy = "adaptive"
        pools = {"grammar":[row for k in grammar_keys for row in data[k]],
                 "agreement":data["enighet"],
                 "syntax":[row for k in sorted(lessons) for row in lessons[k]]}
        queues = {k:[] for k in pools}
        counts = {k:0 for k in pools}
    if variant in ("adaptive","balanced"):
        pool = [row for key in sorted(new) for row in new[key]]
        pending = []
        replaced = 0
        windows = []
    final = 4000 if variant in ("review","adaptive","balanced") else checkpoints[-1]
    if contextual:
        policy = "balanced"
        checkpoints = (2000,3000,4000)
        order.extend(range(3000,4000))
    for iteration in range(1, final+1):
        step = iteration
        if iteration > 3000 and not contextual:
            step -= 1000
            if iteration == 3001:
                policy = "adaptive" if variant == "adaptive" else "evidence"
                if variant == "balanced":
                    policy = "balanced"
                    mastered = initial_correct.copy()
                    pending, replaced, windows = [], 0, []
                model.load_state_dict(saved_model)
                optimizer.load_state_dict(saved_optimizer)
                torch.set_rng_state(saved_rng)
                trace = saved_trace.copy()
                turn_trace = hashlib.sha256()
                fingerprint(2000)

        model.train()
        if study:
            index = order[step-1]
            rng = random.Random(seed*10000+index)
            if index < 300:
                rows = draw(data, grammar_keys, 16)
            elif index < 650:
                rows = draw(lessons, ["setning_svo"], 16)
            elif index < 1000:
                rows = draw(lessons, ["setning_fordi"], 16)
            else:
                rows = draw(data, skills, 6) + draw(lessons, sorted(lessons), 2)
                rows += draw(new, sorted(new), 8)
            if dialog and step > 2000:
                dialogue_rows = draw(turns, sorted(turns), 8)
                rows = review_batch(rows, dialogue_rows, "evidence" if policy in ("adaptive","balanced") else policy)
                if policy in ("adaptive","balanced"):
                    if step > 2100 and step % 100 == 1:
                        correct = mastered_training_rows(model,pool)
                        mastered,pending = review_queue(mastered,correct,seed*10000+step)
                        windows.append((step,len(correct),len(pending)))
                    rows,used = prioritize(rows,pool,pending)
                    replaced += used
                if policy == "balanced":
                    if step > 2100 and step % 100 == 1:
                        for k,items in pools.items():
                            ok = mastered_training_rows(model,items)
                            history[k],queues[k] = review_queue(history[k],ok,seed*10000+step)
                    rows,selected = balance_review(rows,pools,queues,step)
                    for key in selected:
                        counts[key] += 1
                if contextual and step > 3000:
                    # Keep two prior dialogue rows, three evidence rows and three general rows.
                    rows = rows[:3]+rows[5:10]+draw(contexts,sorted(contexts),8)
                    dialogue_rows = rows[8:]
                if variant in ("review","adaptive","balanced"):
                    turn_trace.update(repr(dialogue_rows).encode())
            trace.update(repr(rows).encode())
        else:
            rows = [rng.choice(data[rng.choice(skills)]) for _ in range(16)]
            if step > 1000:
                rows[8:] = [rng.choice(new[rng.choice(sorted(new))]) for _ in range(8)]
        size = max(len(x) for x,y in rows)
        x,y = batch([(a+[PAD]*(size-len(a)), b+[PAD]*(size-len(b))) for a,b in rows])
        optimizer.zero_grad(set_to_none=True)
        loss = total_loss(model,x,y)/(y!=PAD).sum()
        if not torch.isfinite(loss):
            raise ValueError("Nonfinite loss")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        if dialog and step in (1,2,3,4,5,10,50,100,500,1000):
            fingerprint(step)
        if step in checkpoints:
            metrics, examples, complete, outcomes = score(model,tok,validation)
            if variant in ("review","adaptive","balanced"):
                if step == 2000:
                    baseline = outcomes
                    if variant in ("adaptive","balanced"):
                        mastered = mastered_training_rows(model,pool)
                        windows.append((step,len(mastered),0))
                    if variant == "balanced":
                        initial_correct = mastered.copy()
                        history = {k:mastered_training_rows(model,v) for k,v in pools.items()}
                    saved_model = None if contextual else copy.deepcopy(model.state_dict())
                    saved_optimizer = None if contextual else copy.deepcopy(optimizer.state_dict())
                    saved_rng = torch.get_rng_state()
                    saved_trace = trace.copy()
                    turn_trace = hashlib.sha256()
                else:
                    if policy in ("adaptive","balanced"):
                        emit(arm="queue",seed=seed,policy=policy,replaced=replaced,windows=windows,
                             additional=counts if policy=="balanced" else {})
                    if contextual and step == 3000:
                        context_before = outcomes
                    if contextual and step == 4000:
                        baseline = context_before
                    changes = {key:retention(baseline[key],outcomes[key]) for key in metrics}
                    emit(arm="retention",seed=seed,steps=step,policy=policy,changes=changes,
                         dialogue_hash=turn_trace.hexdigest())
            if study:
                fingerprint(step)
            emit(arm=arm,seed=seed,steps=step,variant="context" if contextual else variant,policy=policy,parameters=sum(p.numel() for p in model.parameters()),metrics=metrics,examples=examples,complete=complete,
                 samples=probe(model,tok))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, choices=(42,73), required=True)
    parser.add_argument("--study", choices=("original","transfer","paraphrase","sentences"), default="paraphrase")
    parser.add_argument("--explicit", action="store_true")
    parser.add_argument("--variant", choices=("base","words","wide","mixed","staged","repeat","dialog","replica","review","adaptive","balanced","context"), default="base")
    args = parser.parse_args()
    seed = args.seed
    if args.variant in ("dialog","replica","review","adaptive","balanced","context"):
        torch.backends.mkldnn.enabled = False
        torch.backends.mha.set_fastpath_enabled(False)
        print("CPU",torch.backends.cpu.get_cpu_capability(),torch.__version__)
    if args.variant in ("mixed","staged","repeat","dialog","replica","review","adaptive","balanced","context"):
        if args.study != "sentences" or not args.explicit:
            parser.error("Course requires --study sentences --explicit")
        torch.use_deterministic_algorithms(True)
        torch.set_num_threads(1)
    else:
        torch.set_num_threads(2)
    if seed == 42 and args.study != "sentences":
        diagnose()
    validation = list(grammar("validation")) + list(dialogue("validation"))
    # Keep the earlier evaluation available. The transfer comparison holds all
    # training settings fixed between the expanded and varied curricula.
    parser_mode = args.study
    if parser_mode == "original":
        for arm in ("control","expanded"):
            experiment(arm, seed, validation, args.explicit, args.variant)
    else:
        # Known color is repeated for matched triples. Never sum both copies.
        validation += list(contrast("validation")) + list(conflicts("validation"))
        arms = ("expanded","varied")
        if parser_mode in ("paraphrase","sentences"):
            validation += list(paraphrases("validation"))
            arms = ("varied","paraphrase")
        if parser_mode == "sentences":
            validation += list(sentences("validation", args.explicit))
            arms = ("sentence_replay",)
        for arm in arms:
            experiment(arm, seed, validation, args.explicit, args.variant)
