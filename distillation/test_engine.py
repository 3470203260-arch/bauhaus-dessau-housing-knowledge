import copy, importlib.util, json, tempfile, unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location('engine',Path(__file__).with_name('engine.py'))
E=importlib.util.module_from_spec(spec);spec.loader.exec_module(E)

class ResearchDistillationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.p=E.build()
    def candidate(self):
        return dict(id='candidate-test',subject='测试对象',predicate='测试关系',object='测试取值',statement='独立测试候选，不属于历史成果。',locator='测试节段',evidence_excerpt='合成测试节段',source_ids=['S01'],epistemic_status='本文分析',status='needs_semantic_review')
    def test_counts_not_inflated(self):
        s=self.p['statistics'];self.assertEqual((s['sources'],s['cards'],s['core'],s['extension'],s['new_historical_units']),(19,153,52,101,0))
    def test_all_relation_claim_links(self):self.assertTrue(all(len(c['relation_ids'])==1 for c in self.p['cards']))
    def test_interpretations_separate(self):self.assertEqual(sum(c['epistemic_status']=='本文分析' for c in self.p['cards']),8)
    def test_unknown_source_blocked(self):
        c=self.candidate();c['source_ids']=['S999'];self.assertEqual(E.check_candidate(c,self.p)['release_status'],'blocked')
    def test_missing_excerpt_blocked(self):
        c=self.candidate();c['evidence_excerpt']='';self.assertEqual(E.check_candidate(c,self.p)['release_status'],'blocked')
    def test_valid_candidate_not_verified(self):self.assertEqual(E.check_candidate(self.candidate(),self.p)['release_status'],'needs_semantic_review')
    def test_fake_review_status_blocked(self):
        c=self.candidate();c['status']='confirmed';self.assertEqual(E.check_candidate(c,self.p)['release_status'],'blocked')
    def test_private_reviewer_blocked(self):
        c=self.candidate();c['human_reviewer']='synthetic-name';self.assertEqual(E.check_candidate(c,self.p)['release_status'],'blocked')
    def test_exact_duplicate_blocked(self):
        c=self.candidate();c['statement']=self.p['cards'][0]['statement'];self.assertTrue(E.check_candidate(c,self.p)['exact_duplicates'])
    def test_alias_not_fuzzy(self):
        self.assertTrue(E.same_entity('德绍包豪斯校舍',{'label':'德绍校舍','aliases':''}));self.assertFalse(E.same_entity('另一所校舍',{'label':'德绍校舍','aliases':''}))
    def test_source_record_count_not_independence(self):self.assertTrue(all('不等于独立证据' in c['source_independence'] for c in self.p['cards']))
    def test_input_files_unchanged(self):
        for name,digest in self.p['inputs'].items():self.assertEqual(E.fingerprint(E.ROOT/name),digest)
    def test_review_covers_all_cards(self):
        self.assertTrue(all(c['source_review']['knowledge_id']==c['id'] for c in self.p['cards']))
    def test_old_statement_review_rejected(self):
        units={u['id']:u for u in E.read(E.ROOT/'atlas/knowledge_units.json')}
        reviews=copy.deepcopy(E.read(E.ROOT/'atlas/evidence_review.json'))
        reviews[0]['statement_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'stale evidence review'):E.validate_evidence_review(reviews,units)
    def test_missing_review_rejected(self):
        units={u['id']:u for u in E.read(E.ROOT/'atlas/knowledge_units.json')}
        reviews=E.read(E.ROOT/'atlas/evidence_review.json')[:-1]
        with self.assertRaisesRegex(ValueError,'coverage mismatch'):E.validate_evidence_review(reviews,units)
    def test_audit_cannot_forge_personal_review(self):
        units={u['id']:u for u in E.read(E.ROOT/'atlas/knowledge_units.json')}
        reviews=copy.deepcopy(E.read(E.ROOT/'atlas/evidence_review.json'))
        reviews[0]['human_review_added']=True
        with self.assertRaisesRegex(ValueError,'cannot create human signoff'):E.validate_evidence_review(reviews,units)
    def test_missing_locator_fails_build(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp:
            r=Path(tmp)
            for name in self.p['inputs']:
                dst=r/name;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes((E.ROOT/name).read_bytes())
            units=E.read(r/'atlas/knowledge_units.json');units[0]['locator']=''
            (r/'atlas/knowledge_units.json').write_text(json.dumps(units),encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'missing source or locator'):E.build(r)
    def test_relation_mismatch_fails_build(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp:
            r=Path(tmp)
            for name in self.p['inputs']:
                dst=r/name;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes((E.ROOT/name).read_bytes())
            rels=E.read(r/'atlas/relations.json');rels[0]['predicate']='无关的合成谓词'
            (r/'atlas/relations.json').write_text(json.dumps(rels),encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'relation/claim mismatch'):E.build(r)

if __name__=='__main__':unittest.main()
