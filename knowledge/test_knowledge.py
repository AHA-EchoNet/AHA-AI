import copy, json, tempfile, unittest
from pathlib import Path
from knowledge import build, normalize, search, split_for

DEMO=Path(__file__).parent/'examples'/'demo.jsonl'
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)
        self.rows=[json.loads(l) for l in DEMO.read_text().splitlines()]
    def tearDown(self): self.tmp.cleanup()
    def run_build(self, rows):
        p=self.root/'input.jsonl';p.write_text('\n'.join(map(json.dumps,rows)),encoding='utf-8')
        return build([p],self.root/'out')
    def read(self,name): return [json.loads(x) for x in (self.root/'out'/name).read_text().splitlines()]
    def test_all_kinds(self): self.assertEqual(len(self.run_build(self.rows)['by_kind']),5)
    def test_split_disjoint(self):
        self.run_build(self.rows)
        groups=[{r['group_id'] for r in self.read(s+'.jsonl')} for s in ('train','validation','test')]
        self.assertTrue(all(groups)); self.assertFalse(groups[0]&groups[1] or groups[0]&groups[2] or groups[1]&groups[2])
    def test_quiz_excluded_from_search(self):
        self.run_build(self.rows); self.assertTrue(all(r['kind']!='quiz' and r['split']=='train' for r in self.read('search.jsonl')))
    def test_exam_held_out(self):
        self.run_build(self.rows); self.assertEqual(len(self.read('exam.jsonl')),2)
        self.assertTrue(all(r['split']=='test' and r['qa'] for r in self.read('exam.jsonl')))
    def test_no_approval(self):
        self.rows[0]['approved']=False
        with self.assertRaises(ValueError): self.run_build(self.rows)
        self.assertFalse((self.root/'out').exists())
    def test_private_rejected(self):
        self.rows[0]['public_content']=False
        with self.assertRaises(ValueError): self.run_build(self.rows)
    def test_provenance_required(self):
        del self.rows[0]['source']['rights']
        with self.assertRaises(ValueError): self.run_build(self.rows)
    def test_duplicate_id(self):
        with self.assertRaises(ValueError): self.run_build(self.rows+[self.rows[0]])
    def test_dedup_same_group(self):
        r=copy.deepcopy(self.rows[0]);r['id']='new'
        self.assertEqual(self.run_build(self.rows+[r])['duplicates_removed'],1)
    def test_duplicate_cross_group(self):
        r=copy.deepcopy(self.rows[0]);r.update(id='new',group_id='other')
        with self.assertRaises(ValueError): self.run_build(self.rows+[r])
    def same_fact(self):
        place=copy.deepcopy(next(r for r in self.rows if r['kind']=='place'))
        quiz=copy.deepcopy(next(r for r in self.rows if r['kind']=='quiz'))
        place.update(group_id='demo-topic-0',canonical_fact_ids=['demo:railway-opening'])
        place['content']={'text':'Demobanen åpnet 14. juni 1900.'}
        quiz.update(group_id='demo-topic-15',canonical_fact_ids=['demo:railway-opening'])
        quiz['content']={'question':'Hvilket år åpnet Demobanen?', 'answer':'1900', 'explanation':'Åpningen fant sted 14. juni.'}
        return place, quiz
    def test_canonical_fact_detects_exposure_despite_different_wording(self):
        place, quiz=self.same_fact()
        self.assertEqual((split_for(place['group_id']),split_for(quiz['group_id'])),('train','test'))
        self.assertNotEqual(normalize(place)['fingerprint'],normalize(quiz)['fingerprint'])
        with self.assertRaisesRegex(ValueError,'Canonical fact in different groups'):
            self.run_build([place,quiz])
        self.assertFalse((self.root/'out').exists())
    def test_grouped_place_fact_and_quiz_are_excluded_from_training_and_search(self):
        place, quiz=self.same_fact()
        place['group_id']=quiz['group_id']
        self.assertEqual(self.run_build([place,quiz])['canonical_facts_checked'],1)
        self.assertEqual(self.read('train.jsonl'),[])
        self.assertEqual(self.read('search.jsonl'),[])
        self.assertEqual(len(self.read('test.jsonl')),2)
        self.assertEqual(len(self.read('exam.jsonl')),1)
    def test_exact_duplicate_does_not_hide_another_sources_fact_id(self):
        place, quiz=self.same_fact()
        earlier=copy.deepcopy(place)
        earlier['id']='unannotated-place'
        del earlier['canonical_fact_ids']
        with self.assertRaisesRegex(ValueError,'Canonical fact in different groups'):
            self.run_build([earlier,place,quiz])
    def test_bad_fact_id_list_is_rejected(self):
        self.rows[0]['canonical_fact_ids']='not-a-list'
        with self.assertRaisesRegex(ValueError,'must be a list'):
            self.run_build(self.rows)
    def test_known_adapter_locators_survive_normalization(self):
        examples = {
            'language': {'entry_id':'sp-00001', 'verified_source_urls':['https://example.invalid/source']},
            'place': {'record_key':'place:desc', 'claim_ids':[]},
            'subject': {'record_key':'section:p1', 'claim_ids':['fact-1']},
            'quiz': {'question_key':'card:1', 'knowledge_unit':'ku-1', 'source_question_id':'source-q1'},
        }
        for kind, origin in examples.items():
            with self.subTest(kind=kind):
                row = copy.deepcopy(next(r for r in self.rows if r['kind'] == kind))
                row['origin'] = origin
                self.assertEqual(normalize(row)['evidence'][0]['origin'], origin)
    def test_origin_rejects_invalid_line_types_and_non_https_reference(self):
        for kind, origin in [('writing', {'start_line':True, 'end_line':9}),
                             ('language', {'verified_source_urls':['http://example.invalid/']} )]:
            with self.subTest(kind=kind):
                row = copy.deepcopy(next(r for r in self.rows if r['kind'] == kind))
                row['origin'] = origin
                with self.assertRaises(ValueError):
                    normalize(row)
    def test_search_cites_source(self):
        self.run_build(self.rows); result=search(self.root/'out'/'search.jsonl','Akershus festning')
        self.assertEqual(result[0]['title'],'Akershus festning');self.assertIn('revision',result[0]['source'])
    def test_no_results(self):
        self.run_build(self.rows);self.assertEqual(search(self.root/'out'/'search.jsonl','qzxnonexistent'),[])
    def test_no_overwrite(self):
        self.run_build(self.rows)
        with self.assertRaises(ValueError): self.run_build(self.rows)
    def test_stable_split(self): self.assertEqual(split_for('demo-topic-15'),'test')
    def test_invalid_language(self):
        self.rows[0]['language']='not a tag'
        with self.assertRaises(ValueError): self.run_build(self.rows)

if __name__=='__main__': unittest.main()
