"""Measure AHA Micro's actual ability to classify synthetic dialectical cases.
This is a minimal classification probe, not a test of generated insight quality.
Never truncate the sources to fit a model's context."""
import argparse
import hashlib
import json
from pathlib import Path

CORPUS = Path(__file__).resolve().parents[1] / "insight-bridge" / "dialectical-quality-cases.json"


def prompt_for(case, flip, source_aware):
    left, right = case["prior"], case["incoming"]
    a, b = ("Nei", "Ja") if flip else ("Ja", "Nei")
    source = ""
    if source_aware:
        source = "Kilde 1: " + " ".join(left["sentences"]) + "\nKilde 2: " + " ".join(right["sentences"]) + "\n"
    return (source + "Innsikt: " + left["claim"] + "\nNy tanke: " + right["claim"]
            + "\nVerdt ny undersøkelse, ikke bare gjentakelse? A=" + a + ", B=" + b + ".\nSvar (A/B):")


def probe(cases, predict, count_tokens, context, reserve=4):
    rows = []
    for case in cases:
        for source_aware in (False, True):
            for flip in (False, True):
                prompt = prompt_for(case, flip, source_aware)
                tokens = count_tokens(prompt)
                expected = "B" if case["worth_review"] == flip else "A"
                row = {"id": case["id"], "source_aware": source_aware,
                       "flipped": flip, "prompt_tokens": tokens, "expected": expected}
                if tokens + reserve > context:
                    row.update(status="context_too_long", answer=None, correct=False)
                else:
                    result = predict(prompt)
                    raw = result["continuation"]
                    answer = raw.strip().upper() if result["valid_utf8"] else ""
                    valid = answer in ("A", "B")
                    row.update(status="answered" if valid else "invalid_output",
                               answer=answer if valid else None, raw_sample=raw,
                               correct=valid and answer == expected)
                rows.append(row)
    summaries = {}
    for source_aware, label in ((False, "claim_only"), (True, "source_aware")):
        items = [r for r in rows if r["source_aware"] == source_aware]
        answered = [r for r in items if r["status"] == "answered"]
        correct = sum(r["correct"] for r in items)
        consistent_correct = sum(all(r["correct"] for r in items if r["id"] == c["id"]) for c in cases)
        summaries[label] = {"trials": len(items), "fit": sum(r["status"] != "context_too_long" for r in items),
                            "answered": len(answered), "correct": correct,
                            "accuracy_all_trials": correct / len(items),
                            "accuracy_answered": correct / len(answered) if answered else None,
                            "cases_correct_both_mappings": consistent_correct}
    return {"format": "aha-micro-dialectical-probe-v1", "mode": "synthetic",
            "label_status": "author_expectations_not_independent_review",
            "context_tokens": context, "case_count": len(cases), "summaries": summaries,
            "items": rows, "semantic_synthesis_verified": False,
            "canonical_write": False, "external_model_calls": 0}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("checkpoint", type=Path)
    p.add_argument("tokenizer", type=Path)
    p.add_argument("--out", required=True, type=Path)
    args = p.parse_args()
    import torch
    from generate import open_model, generate
    torch.set_num_threads(2)
    model, tok, meta = open_model(args.checkpoint, args.tokenizer)
    if meta["mode"] != "demo":
        raise ValueError("Synthetic checkpoint required")
    cases = json.loads(CORPUS.read_text(encoding="utf-8"))["cases"]
    result = probe(cases, lambda prompt: generate(model, tok, prompt, count=4, temperature=0),
                   lambda prompt: 1 + len(tok.encode(prompt)), model.config["block"])
    # Separate diagnostic: forced choice measures preference, not ability to
    # produce a valid answer. Both answer mappings still must be correct.
    def forced(prompt):
        from aha_tokenizer import BOS
        ids = [BOS] + tok.encode(prompt)
        a, b = tok.encode("A"), tok.encode("B")
        if len(a) != 1 or len(b) != 1 or a == b:
            raise ValueError("Expected distinct one-token answer choices")
        with torch.no_grad():
            logits = model(torch.tensor([ids], dtype=torch.long))[0, -1]
            sa, sb = float(logits[a[0]]), float(logits[b[0]])
        import math
        answer = "" if not math.isfinite(sa) or not math.isfinite(sb) or sa == sb else ("A" if sa > sb else "B")
        return {"continuation": answer, "valid_utf8": True}
    constrained = probe(cases, forced, lambda prompt: 1 + len(tok.encode(prompt)),
                        model.config["block"])
    result["forced_choice_diagnostic"] = constrained["summaries"]
    result["forced_choice_items"] = constrained["items"]
    result.update(checkpoint_sha256=hashlib.sha256(args.checkpoint.read_bytes()).hexdigest(),
                  corpus_id=meta["corpus_id"], model_config=model.config)
    with args.out.open("x", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print("DIALECTICAL_MICRO " + json.dumps({k:v for k,v in result.items() if k not in ("items", "forced_choice_items")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
