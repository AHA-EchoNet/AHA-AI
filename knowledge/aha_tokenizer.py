"""Small deterministic byte BPE tokenizer trained only on AHA training records."""
import argparse
import hashlib
import heapq
import json
from collections import Counter
from pathlib import Path

# All 256 bytes are representable, independent of training coverage.
PAD, BOS, EOS = 256, 257, 258
FIRST_MERGE = 259


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def pair_counts(sequences):
    counts = Counter()
    for seq in sequences:
        counts.update(zip(seq, seq[1:]))
    return counts


def merge(seq, pair, new_id):
    out, i = [], 0
    while i < len(seq):
        if i+1 < len(seq) and (seq[i], seq[i+1]) == pair:
            out.append(new_id)
            i += 2
        else:
            out.append(seq[i])
            i += 1
    return out


class Tokenizer:
    def __init__(self, merges):
        self.merges = []
        self.bytes = {i: bytes([i]) for i in range(256)}
        seen = set()
        for pair in merges:
            if (not isinstance(pair, (list, tuple)) or len(pair) != 2
                    or any(type(i) is not int or i not in self.bytes for i in pair)
                    or tuple(pair) in seen):
                raise ValueError("Invalid merge table")
            pair = tuple(pair)
            self.bytes[FIRST_MERGE+len(self.merges)] = self.bytes[pair[0]]+self.bytes[pair[1]]
            self.merges.append(pair)
            seen.add(pair)
        self._merge_rank = {pair: FIRST_MERGE + i for i, pair in enumerate(self.merges)}

    @property
    def vocab_size(self):
        return FIRST_MERGE+len(self.merges)

    def encode(self, text, boundaries=False):
        # The original encoder scans every vocabulary merge in rank order.
        # A newly formed token can participate only in later-ranked merges:
        # every pair references earlier token IDs. Thus a priority queue of
        # currently adjacent pairs produces precisely the same sequence.
        # Original byte positions break ties left-to-right, preserving
        # non-overlapping merges such as "aaa" with the pair ("a", "a").
        seq = list(text.encode("utf-8"))
        n = len(seq)
        if n < 2 or not self._merge_rank:
            return [BOS]+seq+[EOS] if boundaries else seq
        prev = list(range(-1, n-1))
        following = list(range(1, n+1))
        following[-1] = -1
        live = [True] * n
        pending = []
        def offer(i):
            if i < 0 or not live[i]:
                return
            j = following[i]
            if j < 0:
                return
            rank = self._merge_rank.get((seq[i], seq[j]))
            if rank is not None:
                heapq.heappush(pending, (rank, i, j))
        for i in range(n-1):
            offer(i)
        while pending:
            rank, i, j = heapq.heappop(pending)
            # A neighboring merge may have invalidated this queued pair.
            if (not live[i] or not live[j] or following[i] != j
                    or self._merge_rank.get((seq[i], seq[j])) != rank):
                continue
            seq[i] = rank
            live[j] = False
            k = following[j]
            following[i] = k
            if k >= 0:
                prev[k] = i
            offer(prev[i])
            offer(i)
        out = []
        i = 0
        while i >= 0:
            out.append(seq[i])
            i = following[i]
        return [BOS]+out+[EOS] if boundaries else out

    def decode(self, ids, strip_special=False):
        pieces = []
        for i in ids:
            if type(i) is not int:
                raise ValueError("Token ID must be an integer")
            if i in (PAD, BOS, EOS) and strip_special:
                continue
            if i not in self.bytes:
                raise ValueError("Unknown or special token ID")
            pieces.append(self.bytes[i])
        return b"".join(pieces).decode("utf-8", errors="strict")


def learn(texts, vocab_size=1024, min_frequency=2):
    if type(vocab_size) is not int or not FIRST_MERGE <= vocab_size <= 8192:
        raise ValueError("Vocabulary size must be 259..8192")
    if type(min_frequency) is not int or min_frequency < 2:
        raise ValueError("Minimum pair frequency must be at least two")
    sequences = [list(text.encode("utf-8")) for text in texts if text]
    if not sequences:
        raise ValueError("No nonempty training text")
    merges = []
    while FIRST_MERGE+len(merges) < vocab_size:
        counts = pair_counts(sequences)
        if not counts:
            break
        pair = min(counts, key=lambda p: (-counts[p], p))
        if counts[pair] < min_frequency:
            break
        sequences = [merge(seq, pair, FIRST_MERGE+len(merges)) for seq in sequences]
        merges.append(pair)
    return Tokenizer(merges)


def checked_trainer_rows(root, split):
    # Deliberately verify only the manifest and the requested trainer file.
    # The evaluation and retrieval directories are not opened.
    if split not in ("train", "validation"):
        raise ValueError("Only trainer splits are supported")
    root = Path(root)
    raw = (root/"manifest.json").read_bytes()
    corpus_id = sha(raw)
    if corpus_id != (root/"manifest.sha256").read_text(encoding="ascii").strip():
        raise ValueError("Manifest checksum mismatch")
    manifest = json.loads(raw)
    if manifest["format"] != "aha-corpus-v1":
        raise ValueError("Unsupported corpus")
    name = f"trainer/{split}.jsonl"
    data = (root/name).read_bytes()
    info = manifest["files"][name]
    if sha(data) != info["sha256"] or len(data) != info["bytes"]:
        raise ValueError(f"Split checksum mismatch: {split}")
    records = [json.loads(line) for line in data.splitlines() if line.strip()]
    if not records or any("use_scope" in r or "authorization" in r or r["split"] != split or not isinstance(r["text"], str)
                          or not r["text"].strip() for r in records):
        raise ValueError("Invalid trainer records")
    return corpus_id, manifest["mode"], records, info["sha256"]


def checked_split(root, split):
    corpus_id, mode, records, train_sha = checked_trainer_rows(root, split)
    return corpus_id, mode, [r["text"] for r in records], train_sha


def fit(root, out, vocab_size=1024, min_frequency=2, allow_demo=False):
    corpus_id, mode, texts, train_sha = checked_split(root, "train")
    if mode != "reviewed" and not (mode == "demo" and allow_demo):
        raise ValueError("Demo corpus requires explicit --allow-demo")
    tok = learn(texts, vocab_size, min_frequency)
    model = {"format": "aha-byte-bpe-v1", "corpus_id": corpus_id, "mode": mode,
             "train_sha256": train_sha, "requested_vocab_size": vocab_size,
             "vocab_size": tok.vocab_size, "min_frequency": min_frequency,
             "special_ids": {"pad": PAD, "bos": BOS, "eos": EOS},
             "merges": tok.merges}
    with Path(out).open("x", encoding="utf-8") as f:
        json.dump(model, f, ensure_ascii=False, sort_keys=True, indent=2)
        f.write("\n")
    return model


def load(path):
    model = json.loads(Path(path).read_text(encoding="utf-8"))
    if model["format"] != "aha-byte-bpe-v1" or model["special_ids"] != {
            "pad": PAD, "bos": BOS, "eos": EOS}:
        raise ValueError("Unsupported tokenizer format")
    tok = Tokenizer(model["merges"])
    if tok.vocab_size != model["vocab_size"]:
        raise ValueError("Vocabulary size mismatch")
    return tok, model


def evaluate(root, model_path):
    tok, model = load(model_path)
    corpus_id, mode, texts, _ = checked_split(root, "validation")
    if model["corpus_id"] != corpus_id or model["mode"] != mode:
        raise ValueError("Tokenizer belongs to another corpus")
    tokens = 0
    for text in texts:
        ids = tok.encode(text)
        if tok.decode(ids) != text:
            raise ValueError("Round trip failed")
        tokens += len(ids)
    byte_count = sum(len(text.encode("utf-8")) for text in texts)
    return {"mode": mode, "records": len(texts), "tokens": tokens,
            "utf8_bytes": byte_count, "bytes_per_token": byte_count/tokens,
            "round_trip": True, "vocab_size": tok.vocab_size,
            "tokenizer_sha256": sha(Path(model_path).read_bytes())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fit")
    f.add_argument("root", type=Path)
    f.add_argument("--out", required=True, type=Path)
    f.add_argument("--vocab", type=int, default=1024)
    f.add_argument("--min-frequency", type=int, default=2)
    f.add_argument("--allow-demo", action="store_true")
    e = sub.add_parser("evaluate")
    e.add_argument("root", type=Path)
    e.add_argument("model", type=Path)
    args = parser.parse_args()
    result = (fit(args.root, args.out, args.vocab, args.min_frequency, args.allow_demo)
              if args.cmd == "fit" else evaluate(args.root, args.model))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
