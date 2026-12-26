import copy,unittest,json
from historygo_quiz import quiz_source_resolution
import test_historygo_quiz_canonical as fixture
REV=fixture.REV
class SourceAliasResolutionTests(unittest.TestCase):
    def binding(self,url,path='data/quiz/politikk/a_sets.json',ref=None,label='oslo_statue'):
        q={'source':[label]}
        doc={'sources':{label:url}} if url is not None else {}
        unit={'sources':[ref or {'source_id':'src_shared','title':label}]}
        return quiz_source_resolution(q,doc,{'ku_demo':(unit,'registry')},path,REV)
    def test_same_upstream_label_distinct_urls_do_not_share_binding(self):
        a=self.binding('https://example.org/statue-a')
        b=self.binding('https://example.org/statue-b','data/quiz/politikk/b_sets.json')
        self.assertEqual(a['status'],'resolved_for_review')
        x,y=a['bindings'][0],b['bindings'][0]
        self.assertEqual(x['upstream_source_id'],y['upstream_source_id'])
        self.assertNotEqual(x['exact_url_sha256'],y['exact_url_sha256'])
        self.assertNotEqual(x['scoped_binding_sha256'],y['scoped_binding_sha256'])
        self.assertFalse(a['upstream_source_id_is_global_identity'] or a['source_retrieved'] or a['factual_review_approved'] or a['independence_verified'] or a['training_approved'])
    def test_same_url_different_context_is_same_exact_url_not_same_binding(self):
        a=self.binding('https://example.org/statue').get('bindings')[0]
        b=self.binding('https://example.org/statue','data/quiz/politikk/b_sets.json').get('bindings')[0]
        self.assertEqual(a['exact_url_sha256'],b['exact_url_sha256'])
        self.assertNotEqual(a['scoped_binding_sha256'],b['scoped_binding_sha256'])
    def test_conflicting_urls_or_bad_mapping_pending(self):
        for r in [self.binding('https://example.org/a',ref={'source_id':'src_shared','title':'oslo_statue','url':'https://example.org/b'}),
                  self.binding('https://user:pass@example.org/a'),self.binding('not a url'),self.binding(None),
                  self.binding('https://example.org/a',ref={'source_id':'src_other','title':'other'})]:
            self.assertEqual(r['status'],'pending')
            self.assertFalse(r['bindings']);self.assertTrue(r['unresolved'])
    def test_exact_url_fallback_and_fragments_not_collapsed(self):
        a=self.binding(None,ref={'source_id':'src_shared','title':'oslo_statue','url':'https://example.org/a#one'})
        b=self.binding(None,ref={'source_id':'src_shared','title':'oslo_statue','url':'https://example.org/a#two'})
        self.assertNotEqual(a['bindings'][0]['exact_url_sha256'],b['bindings'][0]['exact_url_sha256'])
        self.assertEqual(a['status'],'resolved_for_review')
    def test_integrated_pinned_preflight_preserves_approval_boundary(self):
        f=fixture.CanonicalQuizPreflightTests();f.setUp();self.addCleanup(f.tmp.cleanup)
        q=f.quiz['sets'][0]['questions'][0];q['source']=['local_alias'];f.quiz['sources']={'local_alias':'https://example.org/a'}
        f.by['units'][0]['sources']=[{'source_id':'src_shared','title':'local_alias'}]
        result=f.prepare(f.snapshot());a=result['questions']['local-1']['canonical_identity']
        self.assertEqual(a['source_resolution_review']['bindings'][0]['knowledge_unit_id'],'ku_by_one')
        self.assertEqual(a['source_resolution_review']['bindings'][0]['quiz_path'],fixture.PATH)
        self.assertFalse(result['questions']['local-1']['training_approved'])
        self.assertEqual(a['source_knowledge_unit_ids'],['ku_by_one'])
        self.assertEqual(a['identity_status'],'ready_for_factual_review')
    def test_question_without_source_has_no_fabricated_provenance(self):
        self.assertIsNone(quiz_source_resolution({}, {}, {}, fixture.PATH,REV))
        r=quiz_source_resolution({'source':{'bad':'value'}},{},{},fixture.PATH,REV)
        self.assertEqual(r['status'],'pending')
        self.assertFalse(r['training_approved'])
