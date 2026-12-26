import hashlib,json,tempfile,unittest
from pathlib import Path
from historygo_quiz import load_canonical_snapshot,export
from source_review import prepare,approved_export

REV='a'*40
PATH='data/quiz/by/demo_sets.json'
REPO='Paradispartiet/History-Go'

def raw(x):return json.dumps(x,sort_keys=True).encode()
def pin(data):return {'sha256':hashlib.sha256(data).hexdigest(),
                      'git_blob_sha':hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()}

class CanonicalQuizPreflightTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.manifest={'schema':'history_go_knowledge_manifest_v1','runtime':{'subjectCanonicalRegistries':{
            'by':{'knowledge_units':'subjects/by/knowledge_units.generated.json','knowledge_unit_ids':['ku_by_one']},
            'historie':{'knowledge_units':'subjects/historie/knowledge_units.generated.json'}}}}
        self.global_doc={'schema':'history_go_knowledge_unit_registry_v1','units':[
            {'knowledge_unit_id':'ku_by_two','subject_id':'by','status':'reviewed','quiz_refs':['q2']}]}
        self.by={'schema':'history_go_knowledge_unit_registry_v1','subject_id':'by','units':[
            {'knowledge_unit_id':'ku_by_one','subject_id':'by','status':'reviewed','quiz_refs':['q1']}]}
        self.his={'schema':'history_go_knowledge_unit_registry_v1','subject_id':'historie','units':[
            {'knowledge_unit_id':'ku_historie_one','subject_id':'historie','status':'reviewed','quiz_refs':[]}]}
        def question(i):
            return {'id':f'local-{i}', 'quiz_id':f'q{i}','categoryId':'by','question':f'Synthetic question {i}?',
                    'options':['yes','no'],'answerIndex':0,'answer':'yes','knowledge':'Synthetic explanation.',
                    'primary_knowledge_unit_id':f'ku_by_{["one","two"][i-1]}',
                    'knowledge_unit_ids':[f'ku_by_{["one","two"][i-1]}']}
        self.quiz={'sets':[{'set_id':'set1','title':'Synthetic','questions':[question(1),question(2)]}]}
    def snapshot(self):
        files={'knowledge_manifest.json':self.manifest,'knowledge_units.generated.json':self.global_doc,
               'subjects/by/knowledge_units.generated.json':self.by,
               'subjects/historie/knowledge_units.generated.json':self.his}
        locks={}
        for path,doc in files.items():
            p=self.root/path;p.parent.mkdir(parents=True,exist_ok=True);data=raw(doc);p.write_bytes(data);locks[path]=pin(data)
        self.quizraw=raw(self.quiz)
        self.lock=raw({'format':'aha-historygo-knowledge-snapshot-v1','repository':REPO,'revision':REV,'registry_files':locks,'quiz_files':{PATH:pin(self.quizraw)}})
        return load_canonical_snapshot(self.root,self.lock,REV)
    def prepare(self,snapshot):
        return prepare(self.quizraw,'quiz_sets',REPO,REV,PATH,canonical_snapshot=snapshot)
    def test_manifest_global_and_scoped_and_full_subject(self):
        snap=self.snapshot();self.assertEqual(snap['unit_count'],3);self.assertEqual(snap['registry_count'],3)
        q=self.prepare(snap);self.assertEqual(q['questions']['local-1']['canonical_identity']['resolved_units'][0]['registry_path'],'subjects/by/knowledge_units.generated.json')
        self.assertEqual(q['questions']['local-2']['canonical_identity']['resolved_units'][0]['registry_path'],'knowledge_units.generated.json')
        self.assertTrue(all(d['canonical_identity']['identity_status']=='ready_for_factual_review' for d in q['questions'].values()))
        self.assertTrue(all(d['canonical_fact_ids']==[] and not d['training_approved'] for d in q['questions'].values()))
        self.assertNotIn('Synthetic explanation',json.dumps(q))
        for decision in q['questions'].values():
            decision.update(training_approved=True,redistribution_approved=True,public_content=True,canonical_fact_ids=['ku_by_one'])
        for fn in (approved_export,export):
            with self.assertRaisesRegex(ValueError,'pending review'):
                fn(self.quizraw,q)
    def test_template_is_held_even_with_exact_existing_id_and_reverse_links(self):
        from historygo_quiz import instruction_only_knowledge
        generic="Riktig svar må begrunnes med Fiktiv modell, det konkrete ankeret Fiktivt verksted og minst én eksplisitt begrepsrelasjon."
        self.assertTrue(instruction_only_knowledge(generic))
        self.assertFalse(instruction_only_knowledge("En forklaring viser hvordan moment og vinkelhastighet gir effekt."))
        self.quiz['sets'][0]['questions'][0]['knowledge']=generic
        self.by['units'][0]['canonical_claim']=generic
        q=self.prepare(self.snapshot())
        first=q['questions']['local-1']['canonical_identity']
        self.assertEqual(first['identity_status'],'hold')
        self.assertEqual(set(first['hold_reasons']),{'instruction_only_knowledge','canonical_claim_is_instruction'})
        self.assertEqual(q['questions']['local-2']['canonical_identity']['identity_status'],'ready_for_factual_review')
        # Even a manually signed review that omits preflight metadata cannot
        # export a source whose Knowledge field is this editorial instruction.
        simple=prepare(self.quizraw,'quiz_sets',REPO,REV,PATH)
        simple['questions']={'local-1':dict(training_approved=True,redistribution_approved=True,
            public_content=True,canonical_fact_ids=['ku_by_one'],group_id='synthetic',rights='test',reviewer='test')}
        with self.assertRaisesRegex(ValueError,'Instruction-only Knowledge'):
            export(self.quizraw,simple)
        # A question whose own text was repaired still needs a repaired
        # canonical parent; its former generic ID is not factual approval.
        self.quiz['sets'][0]['questions'][0]['knowledge']='Et avgrenset system har en definert systemgrense.'
        q=self.prepare(self.snapshot())
        self.assertEqual(q['questions']['local-1']['canonical_identity']['hold_reasons'],['canonical_claim_is_instruction'])

    def test_duplicate_quiz_id_held_even_when_both_linked(self):
        self.quiz['sets'][0]['questions'][1]['quiz_id']='q1'
        self.global_doc['units'][0]['quiz_refs']=['q1']
        q=self.prepare(self.snapshot())
        self.assertTrue(all('quiz_id_missing_or_not_unique' in d['canonical_identity']['hold_reasons'] for d in q['questions'].values()))
        self.assertTrue(all('canonical_reverse_quiz_reference_mismatch' in d['canonical_identity']['hold_reasons'] for d in q['questions'].values()))
    def test_unknown_or_draft_or_wrong_subject_held(self):
        self.quiz['sets'][0]['questions'][0]['knowledge_unit_ids'].append('ku_unknown')
        self.global_doc['units'][0]['status']='draft'
        q=self.prepare(self.snapshot())
        self.assertIn('canonical_units_missing',q['questions']['local-1']['canonical_identity']['hold_reasons'])
        self.assertIn('canonical_unit_not_reviewed_upstream',q['questions']['local-2']['canonical_identity']['hold_reasons'])
    def test_pinned_bytes_and_revision_mismatch(self):
        snap=self.snapshot()
        with self.assertRaisesRegex(ValueError,'revision'):
            load_canonical_snapshot(self.root,self.lock,'b'*40)
        with self.assertRaisesRegex(ValueError,'bytes'):
            prepare(self.quizraw+b' ','quiz_sets',REPO,REV,PATH,canonical_snapshot=snap)
        p=self.root/'subjects/by/knowledge_units.generated.json';p.write_bytes(p.read_bytes()+b' ')
        with self.assertRaisesRegex(ValueError,'bytes'):
            load_canonical_snapshot(self.root,self.lock,REV)
    def test_missing_declared_registry_or_overlap_fails(self):
        self.snapshot();lock=json.loads(self.lock);del lock['registry_files']['subjects/by/knowledge_units.generated.json']
        with self.assertRaisesRegex(ValueError,'file lock'):
            load_canonical_snapshot(self.root,raw(lock),REV)
        self.global_doc['units'].append(self.by['units'][0])
        with self.assertRaisesRegex(ValueError,'overlaps'):
            self.snapshot()
    def test_scope_ownership_mismatch_fails(self):
        self.manifest['runtime']['subjectCanonicalRegistries']['by']['knowledge_unit_ids']=['ku_wrong']
        with self.assertRaisesRegex(ValueError,'coverage'):
            self.snapshot()

if __name__=='__main__':unittest.main()
