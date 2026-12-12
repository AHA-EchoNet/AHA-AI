import random
import unittest
from dialectical_alignment import alignment_cases,ablate,alignment_metrics,training_batch,ALIGNMENT_ARMS
from dialectical_finetune import load_cases
from dialectical_readout import crossed_cases,CROSSED_TRAINING,rows_for,metrics
from dialectical_evidence import evidence_cases

class Tokenizer:
    def encode(self,s): return list(s.encode())

class AlignmentTests(unittest.TestCase):
    def fixture(self):
        old=load_cases()
        held=crossed_cases(old)
        matched=crossed_cases([*old,held],CROSSED_TRAINING)
        ev=evidence_cases([*old,held,matched])
        return [*old,held,matched,ev]
    def test_disjoint_and_balanced(self):
        existing=self.fixture()
        rows=alignment_cases(existing)
        self.assertEqual(len(rows),24)
        self.assertEqual(sum(c["worth_review"] for c in rows),12)
        with self.assertRaisesRegex(ValueError,"Repeated claim"):
            alignment_cases([*existing,rows])
    def test_one_side_cannot_solve_training_group(self):
        cases=alignment_cases(self.fixture())
        for arm in ALIGNMENT_ARMS:
            rows=rows_for(cases,Tokenizer(),2048,arm)
            for a,b,c,d in zip(rows[::4],rows[1::4],rows[2::4],rows[3::4]):
                self.assertEqual([r[2] for r in (a,b,c,d)],[1,0,0,1])
                if arm=="pair_evidence_sources":
                    self.assertEqual(a[1],c[1]);self.assertEqual(b[1],d[1])
                elif arm=="pair_evidence_claims":
                    self.assertEqual(a[1],b[1]);self.assertEqual(c[1],d[1])
                else:
                    self.assertEqual(len({tuple(r[1]) for r in (a,b,c,d)}),4)
    def test_group_metrics(self):
        rows=[("g:0:0",[1],1),("g:0:1",[2],0),("g:1:0",[1],0),("g:1:1",[2],1)]
        self.assertEqual(alignment_metrics(metrics(rows,[1,0,1,0]))["all_four_correct"],0)
        self.assertEqual(alignment_metrics(metrics(rows,[1,0,0,1]))["all_four_correct"],1)
        with self.assertRaisesRegex(ValueError,"Incomplete"):
            alignment_metrics({"predictions":[{"id":"g:0:0","expected":1,"prediction":1}]})
    def test_equal_budget_and_balanced_batches(self):
        old=[[(str(i),[i],0) for i in range(4)],[(str(i+4),[i],1) for i in range(4)]]
        group=[old[0][0],old[1][0],old[0][1],old[1][1]]
        for arm in (*ALIGNMENT_ARMS,"pair_matched"):
            rng=random.Random(42);counts={}
            for step in range(150):
                rows,kind=training_batch(step,rng,old,[group],[group],arm)
                self.assertEqual(len(rows),4)
                self.assertEqual(sum(r[2] for r in rows),2)
                counts[kind]=counts.get(kind,0)+1
            self.assertEqual(sum(counts.values()),150)
            if arm in ALIGNMENT_ARMS:
                self.assertEqual(counts,{"alignment":75,"matched":38,"ordinary":37})
            else:
                self.assertEqual(counts,{"matched":75,"ordinary":75})
if __name__=="__main__":
    unittest.main()
