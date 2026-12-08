from collections import defaultdict
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

import torch

from role_reader import (RoleReader, fit_tokenizer, load_reader, make_batch,
                         make_examples, pack, report_predictions, select_span,
                         train_experiment)


class RoleReaderTests(unittest.TestCase):
    def test_dual_pairs_and_disjoint_candidates(self):
        groups = defaultdict(list)
        words = defaultdict(set)
        for split in ("train","validation","test"):
            for row in make_examples(split,8):
                groups[row.group].append(row)
                for part in row.scene.split("[")[1:]:
                    words[split].add(part.split(":",1)[1].split("]",1)[0])
        self.assertFalse(words["train"] & (words["validation"] | words["test"]))
        self.assertFalse(words["validation"] & words["test"])
        for a,b in groups.values():
            self.assertEqual(a.question,b.question)
            self.assertNotEqual(a.scene,b.scene)
            self.assertEqual({a.target,b.target},{0,1})
        direct, other = make_examples("train",4)[:2]
        self.assertEqual(direct.scene,other.scene)
        self.assertNotEqual(direct.question,other.question)
        self.assertNotEqual(direct.target,other.target)

    def test_score_reports_pairs_and_no_training_on_validation(self):
        train = make_examples("train",8)
        dev = make_examples("validation",8)
        tok = fit_tokenizer(train)
        with self.assertRaisesRegex(ValueError,"exclusively"):
            fit_tokenizer(train+dev)
        rows = [pack(r,tok) for r in dev]
        self.assertEqual(report_predictions(rows,[0]*len(rows))["complete_pairs"],0)
        self.assertEqual(report_predictions(rows,[0]*len(rows))["correct"],8)
        self.assertEqual(report_predictions(rows,[r.target for r in dev])["complete_pairs"],8)

    def test_spans_keep_original_spelling_without_feeding_names_to_model(self):
        train = make_examples("train",8)
        tok = fit_tokenizer(train)
        a = pack(train[0],tok)
        raw = train[0].scene
        name = a[2][0]
        b = pack(replace(train[0],scene=raw.replace("[p:"+name+"]","[p:Åshild]")),tok)
        self.assertEqual(a[:2],b[:2])
        self.assertIn("Åshild",b[2])
        with self.assertRaisesRegex(ValueError,"distinct"):
            pack(replace(train[0],scene=raw.replace("[p:"+name+"]",name)),tok)
        model = RoleReader(tok.vocab_size).eval()
        x1,o1,e1,_=make_batch([a])
        x2,o2,e2,_=make_batch([b,pack(train[2],tok)])
        with torch.no_grad():
            self.assertTrue(torch.allclose(model(x1,o1,e1)[0],model(x2,o2,e2)[0],atol=1e-5))

    def test_train_reload_answer_and_tokenizer_binding(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)/"reader"
            report = train_experiment(out,steps=1)
            self.assertEqual(report["validation"]["questions"],128)
            row = make_examples("validation",4)[0]
            model,tok = load_reader(out)
            self.assertEqual(model.token.num_embeddings,tok.vocab_size+2)
            answer = select_span(out,row.scene,row.question,row.role)
            self.assertIn(answer["selected_span"],pack(row,tok)[2])
            with (out/"tokenizer.json").open("ab") as f:
                f.write(b" ")
            with self.assertRaisesRegex(ValueError,"checksum"):
                load_reader(out)
