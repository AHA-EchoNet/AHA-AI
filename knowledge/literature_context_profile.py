"""Aggregate-only token and context profile of the pinned public archive.

No source text, per-work identifiers, tokenizer fitting on literature, approval,
or model training. Tokenizer is fitted only on existing synthetic TRAIN rows.
"""
import argparse
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path
from aha_tokenizer import Tokenizer, FIRST_MERGE, fit, load
from dialectical_language_corpus import assemble
from literature_intake import archive_bytes, digest, xml_members, passages, review_queue
from literature_archive_probe import PINNED_SHA256

class ExactCounter:
    """Same ordered, nonoverlapping BPE merges as Tokenizer.encode.

    A Unicode codepoint represents one token ID. latin-1 maps each UTF-8
    byte to the same integer codepoint; str.replace implements each ordered
    nonoverlapping pair merge in C. No text is logged.
    """
    def __init__(self,tok):
        if not isinstance(tok,Tokenizer):raise ValueError("Expected AHA tokenizer")
        self.replacements=[(chr(a)+chr(b),chr(FIRST_MERGE+i))
                           for i,(a,b) in enumerate(tok.merges)]
    def ids(self,text):
        value=text.encode("utf-8").decode("latin-1")
        for before,after in self.replacements:
            value=value.replace(before,after)
        return [ord(c) for c in value]
    def count(self,text):
        value=text.encode("utf-8").decode("latin-1")
        for before,after in self.replacements:
            value=value.replace(before,after)
        return len(value)

def blocks(rows,max_chars=4096):
    """Nonoverlapping adjacent passages, never across skipped/section boundaries.

    Oversize single passages are retained as singleton blocks, not truncated.
    Character budget is a planning target, not a token-context guarantee.
    """
    if type(max_chars) is not int or not 1<=max_chars<=12000:
        raise ValueError("Invalid character budget")
    batch=[];size=0
    for r in rows:
        if batch:
            prev=batch[-1]
            if (r["segment"]!=prev["segment"] or r["kind"]!=prev["kind"]
                or r["index"]!=prev["index"]+1 or size+1+r["characters"]>max_chars):
                yield batch;batch=[];size=0
        size+=r["characters"]+(1 if batch else 0)
        batch.append(r)
    if batch:yield batch

def profile(raw,tok,tokenizer_digest):
    queue=review_queue(raw)
    expected={w["path"]:w for w in queue["works"]}
    seen=set()
    count=ExactCounter(tok)
    paragraph_tokens=0;block_tokens=0;characters=0;words=0;passage_count=0
    total_blocks=0;multi_blocks=0;multi_passages=0;multi_words=0
    oversize=0;bands=Counter();fit_counts=Counter();fit_words=Counter()
    for path,data in xml_members(raw):
        if path not in expected:continue
        work=expected[path]
        if path in seen or digest(data)!=work["xml_sha256"]:
            raise ValueError("Document identity changed")
        seen.add(path)
        rows,excluded=passages(data,include_segments=True)
        if excluded!=work["excluded_passages"] or [
            {k:v for k,v in r.items() if k not in ("text","segment","kind")}
            for r in rows]!=work["passages"]:
            raise ValueError("Passage admission changed")
        paragraph_tokens+=sum(count.count(r["text"])+2 for r in rows)
        for batch in blocks(rows):
            text="\n".join(r["text"] for r in batch)
            n=count.count(text)+2 # BOS/EOS, exact for this block
            bw=sum(r["word_count"] for r in batch)
            total_blocks+=1
            block_tokens+=n
            words+=bw
            characters+=sum(r["characters"] for r in batch)
            passage_count+=len(batch)
            if len(batch)>1:
                multi_blocks+=1;multi_passages+=len(batch);multi_words+=bw
            if len(text)>4096:oversize+=1
            bands["1-256" if n<=256 else "257-512" if n<=512 else "513-1024" if n<=1024 else "1025-2048" if n<=2048 else "2049-4096" if n<=4096 else "4097+"]+=1
            for cap in (256,512,1024,2048,4096):
                if n<=cap:
                    fit_counts[str(cap)]+=1;fit_words[str(cap)]+=bw
    if seen!=set(expected) or passage_count!=queue["candidate_passages"]:
        raise ValueError("Incomplete passage conservation")
    return {"format":"aha-literature-context-profile-v1",
        "archive_sha256":queue["archive_sha256"],"tokenizer_sha256":tokenizer_digest,
        "tokenizer_vocab_size":tok.vocab_size,"tokenizer_training_source":"synthetic_train_only",
        "documents":len(seen),"passages":passage_count,"characters":characters,"words":words,
        "paragraph_tokens_including_bos_eos":paragraph_tokens,
        "context_tokens_including_bos_eos":block_tokens,
        "context_blocks":total_blocks,"multi_passage_blocks":multi_blocks,
        "passages_in_multi_blocks":multi_passages,"words_in_multi_blocks":multi_words,
        "oversize_singleton_blocks":oversize,"block_character_target":4096,
        "context_token_bands":dict(sorted(bands.items())),
        "blocks_fitting_context":{str(n):fit_counts[str(n)] for n in (256,512,1024,2048,4096)},
        "words_fitting_context":{str(n):fit_words[str(n)] for n in (256,512,1024,2048,4096)},
        "source_text_exported":False,"training_approved":0,"training_started":False,
        "independent_quality_verified":False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive",type=Path)
    p.add_argument("--allow-public-cc0-inspection",action="store_true")
    a=p.parse_args()
    if not a.allow_public_cc0_inspection:p.error("Explicit public inspection opt-in required")
    try:
        raw=archive_bytes(a.archive)
        if digest(raw)!=PINNED_SHA256:raise ValueError("Pinned archive digest mismatch")
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/"synthetic"
            assemble(root)
            model=root/"tokenizer.json"
            fit(root/"corpus",model,vocab_size=512,allow_demo=True)
            tok,meta=load(model)
            if meta["mode"]!="demo":raise ValueError("Synthetic tokenizer required")
            r=profile(raw,tok,digest(model.read_bytes()))
    except Exception as exc:
        print("AHA_LITERATURE_CONTEXT_FAILED "+json.dumps({"error_class":type(exc).__name__,"source_text_exported":False,"training_started":False}),file=sys.stderr)
        return 1
    print("AHA_LITERATURE_CONTEXT "+json.dumps(r,sort_keys=True))
    return 0 if r["passages"] else 1

if __name__=="__main__":sys.exit(main())
