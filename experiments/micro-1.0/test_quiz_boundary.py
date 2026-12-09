import json
import shutil
import tempfile
import unittest
from pathlib import Path

import torch

from train import PROMPT_BOUNDARY, WHOLE_TEXT, training_parts, windows
from aha_tokenizer import BOS, EOS, PAD, Tokenizer
from evaluate import assess, load_validation_questions
from freeze_corpus import freeze
from generate import generate
from knowledge import normalize
from norwegian_practice import write

DEMO = Path(__file__).resolve().parents[2] / "knowledge" / "examples" / "demo.jsonl"


class StopImmediately(torch.nn.Module):
    def __init__(self, vocab):
        super().__init__()
        self.config = {"block": 128}
        self.vocab = vocab
        self.received = None

    def forward(self, x):
        self.received = x[0].tolist()
        logits = torch.zeros(1, x.shape[1], self.vocab)
        logits[:, :, EOS] = 1
        return logits


class QuizBoundaryTests(unittest.TestCase):
    def test_training_window_matches_real_generation_prefix(self):
        raw = next(row for line in DEMO.read_text(encoding="utf-8").splitlines()
                   if (row := json.loads(line))["kind"] == "quiz")
        # Force a boundary merge while exercising Norwegian UTF-8 in the prompt.
        raw["content"]["question"] = "Hvem så Øyvind? Hva betyr «Svar:» her?"
        record = normalize(raw)
        tok = Tokenizer([(ord(":"), ord(" "))])
        model = StopImmediately(tok.vocab_size)
        assess([record], lambda prompt: generate(model, tok, prompt, count=1, temperature=0))
        (x, y), = windows([training_parts(record, PROMPT_BOUNDARY)], tok, 200)
        self.assertEqual(x[:len(model.received)], model.received)
        legacy, _ = windows([training_parts(record, WHOLE_TEXT)], tok, 200)[0]
        self.assertNotEqual(legacy[:len(model.received)], model.received)
        self.assertEqual(x[0], BOS)
        self.assertEqual(y[len(model.received)-1], ord(" "))
        self.assertEqual(tok.decode([i for i in y if i != PAD], strip_special=True), record["text"])
        self.assertEqual(training_parts({"kind":"writing","text":record["text"]},
                                        PROMPT_BOUNDARY), record["text"])
        with self.assertRaisesRegex(ValueError, "structured"):
            training_parts({**record, "text": record["text"]+"x"}, PROMPT_BOUNDARY)

    def test_validation_uses_only_verified_trainer_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixture = root/"practice.jsonl"
            write(fixture)
            target = root/"corpus"
            m = freeze([fixture], target, demo=True)
            shutil.rmtree(target/"evaluation")
            shutil.rmtree(target/"retrieval")
            rows = load_validation_questions(target, m["corpus_id"], "demo")
            self.assertEqual(len(rows), 32)
            self.assertTrue(all(row["split"] == "validation" for row in rows))
            with self.assertRaisesRegex(ValueError, "ID or mode"):
                load_validation_questions(target, m["corpus_id"], "reviewed")
            with (target/"trainer"/"validation.jsonl").open("ab") as f:
                f.write(b" ")
            with self.assertRaisesRegex(ValueError, "checksum"):
                load_validation_questions(target, m["corpus_id"], "demo")
