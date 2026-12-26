"""Synthetic integration test, never opens authentic pilot files."""
import json
import random
import unittest

import torch

from train import Micro, PRESETS, windows, batch, total_loss, evaluate
from aha_tokenizer import Tokenizer, PAD
from pilot_training_plan import config, plan_from_verified_files


class PrivatePilotIntegration(unittest.TestCase):
    def test_prepared_tokenizer_and_micro_training_step(self):
        settings=config(preset="small",steps=3,batch=2,vocab=280)
        self.assertEqual(settings["architecture"],PRESETS["small"])
        manifest={"format":"aha-private-writing-pilot-v1","production_ready":False}
        files={"manifest.json":json.dumps(manifest)}
        for split,n,g in (("train",100,10),("validation",20,3)):
            records=[dict(id=f"{split}-{i}",group_id=f"{split}-{i%g}",
                          split=split,kind="writing",language="nb",
                          text=f"Syntetisk eksempel {i} for {split}.") for i in range(n)]
            files[split+".jsonl"]="".join(json.dumps(r)+"\n" for r in records)
        plan,metadata=plan_from_verified_files(manifest,files,settings)
        self.assertTrue(plan["pilot_data_thresholds_met"])
        self.assertFalse(plan["authentic_training_authorized"])
        tok=Tokenizer(metadata["merges"])
        torch.manual_seed(settings["seed"])
        torch.set_num_threads(2)
        rng=random.Random(settings["seed"])
        model=Micro(tok.vocab_size,**settings["architecture"])
        tr,va=[windows((json.loads(line)["text"] for line in files[s+".jsonl"].splitlines()),
                       tok,settings["architecture"]["block"]) for s in ("train","validation")]
        self.assertEqual(len(tr),plan["splits"]["train"]["windows"])
        self.assertEqual(len(va),plan["splits"]["validation"]["windows"])
        initial,count=evaluate(model,va,settings["batch_size"])
        self.assertEqual(count,plan["splits"]["validation"]["target_tokens"])
        optimizer=torch.optim.AdamW(model.parameters(),lr=settings["learning_rate"])
        before=model.token.weight.detach().clone()
        for _ in range(settings["steps"]):
            model.train()
            x,y=batch([rng.choice(tr) for _ in range(settings["batch_size"])])
            optimizer.zero_grad(set_to_none=True)
            loss=total_loss(model,x,y)/int((y!=PAD).sum())
            self.assertTrue(torch.isfinite(loss))
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(),1.0,error_if_nonfinite=True)
            optimizer.step()
        final,count=evaluate(model,va,settings["batch_size"])
        self.assertTrue(torch.isfinite(torch.tensor([initial,final])).all())
        self.assertFalse(torch.equal(before,model.token.weight))
        self.assertEqual(count,plan["splits"]["validation"]["target_tokens"])
