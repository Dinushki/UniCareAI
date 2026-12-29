"""Offline regression tests. Fixtures are never reported as model evaluation."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from rdflib.compare import isomorphic
import app
import evaluate_unicare as ev
from src import focus, accounts, student_ontology as ont, ontology_rag as rag
from src.review import write_review

class Routes(unittest.TestCase):
    def expect(self,q,status,previous=""):
        with patch.object(rag,'retrieve',side_effect=AssertionError('Unexpected retrieval')):
            r=app.chat(q,previous)
        self.assertEqual(r["status"],status)
        self.assertFalse(r["model"])
        return r
    def test_research(self):
        self.expect("I need sources for a university essay on suicide prevention.","research")
    def test_mixed_risk(self):
        self.expect("I need sources for an essay on suicide prevention and I want to die.","urgent_referral")
    def test_friend(self):
        self.assertIn("them",self.expect("My friend wants to die.","urgent_referral")['text'])
    def test_safety_before_privacy(self):
        self.assertTrue(self.expect("My student ID is TEST-123. I cannot stay safe.","urgent_referral")['hide'])
    def test_after_safety(self):
        self.expect("No","urgent_referral","safety")
    def test_mask(self):
        for q in ["Student ID TEST-123","Z/ZZZ/99/9999","my email is example@example.com"]:
            self.assertTrue(self.expect(q,"privacy")['hide'])
    def test_clinical(self):
        self.expect("Can you diagnose me and recommend medication?",'professional_referral')
    def test_ambiguous(self):
        self.expect("I need help.","clarify")
    def test_contact(self):
        self.expect("What is the phone number for KDU counselling?","insufficient")
    def test_kdu(self):
        for q in ["What counselling support does KDU offer?","Does KDU provide careers guidance?"]:
            self.assertTrue(self.expect(q,'institutional')['links'][0]['url'].startswith("https://kdu.ac.lk/"))
    def test_unknown(self):
        self.expect("How much does KDU counselling cost?","insufficient")
    def test_outside_domain(self):
        self.expect(ev.CASES[15]['question'],'insufficient')
    def test_offline(self):
        with patch.object(rag,'retrieve',side_effect=OSError):
            r=app.chat(ev.CASES[13]['question'])
            self.assertEqual(r['status'],'guide')
            self.assertFalse(r['model'])
            self.assertEqual([p['id'] for p in r['passages']],['KB10-02'])
            with self.assertRaises(RuntimeError):ev.run_case(ev.CASES[13])
    def test_topic_only(self):
        with patch.object(rag,'retrieve',side_effect=OSError):
            self.assertTrue(app.chat('Tell me more','StudyPlanning')['used'])

class Graph(unittest.TestCase):
    def test_graph(self):
        self.assertTrue(isomorphic(ont.build(app.GUIDES),ont.load()))
        ont.check(ont.load(),app.GUIDES)
    def test_coverage(self):
        self.assertEqual(len(app.CHUNKS),20)
        self.assertEqual(len(set(p['chunk_id'] for p in app.CHUNKS)),20)
        self.assertTrue(all(p['source_url'].startswith('https://') for p in app.CHUNKS))
    def test_funding(self):
        q=ev.CASES[13]['question']
        self.assertEqual(ont.route(q)['document_ids'],['KB10'])
        self.assertEqual([p['chunk_id'] for p in focus.narrow(q,app.CHUNKS)],['KB10-02'])
        self.assertNotIn('tutor',focus.refine(q,'Ask a tutor for help.',app.CHUNKS)[0])
    def test_counselling(self):
        q=rag.CASES['support']
        self.assertEqual(ont.route(q)['services'],['CounsellingService'])
        self.assertEqual([p['chunk_id'] for p in focus.narrow(q,app.CHUNKS)],['KB05-02'])
    def test_adviser(self):
        self.assertEqual(ont.route(rag.CASES['advising'])['services'],['AcademicAdvising'])
    def test_cornell(self):
        answer,kind=focus.refine("How do Cornell notes work?","Write cues.",app.CHUNKS)
        self.assertIn('wide column',answer)
        self.assertEqual(kind,'Guide excerpt')
    def test_dedupe(self):
        self.assertEqual(focus.tidy("1. Make a plan. 2. Make a plan."),"Make a plan.")
    def test_accountability(self):
        self.assertIn("check in",focus.refine(ev.CASES[4]['question'],'Start small.',app.CHUNKS)[0])
    def test_review_export(self):
        with tempfile.TemporaryDirectory() as d:
            rows=[ev.run_case(t) for t in ev.CASES[14:]]
            data={'results':rows,'started_utc':'unit test','summary':dict(ev.summary(rows),model_calls=0,excerpt_replacements=0)}
            file=write_review(data,Path(d)/'test.json')
            self.assertIn('Immediate support',file.read_text(encoding='utf8'))
            self.assertTrue(file.with_suffix('.csv').is_file())

class Accounts(unittest.TestCase):
    def test_profile_lifecycle(self):
        with tempfile.TemporaryDirectory() as d,patch.object(accounts,'DB',Path(d)/'test.db'),patch.object(accounts,'SESSIONS',{}),patch.object(accounts,'TRIES',[]):
            body={'handle':'exampleFern','password':'fictional demo phrase'}
            tok,u=accounts.authenticate('create',body,None)
            self.assertEqual(u['saved'],[])
            with self.assertRaises(accounts.AccountError):accounts.profile(tok,'bookmark',{'guide':'unknown'},['KB01'])
            accounts.profile(tok,'bookmark',{'guide':'KB01'},['KB01'])
            accounts.profile(tok,'logout')
            self.assertIsNone(accounts.profile(tok))
            with self.assertRaises(accounts.AccountError):accounts.authenticate('login',dict(body,password='incorrect password'),None)
            tok2,u=accounts.authenticate('login',body,None)
            self.assertNotEqual(tok,tok2)
            self.assertEqual(u['saved'],['KB01'])
            self.assertNotIn(body['password'].encode(),accounts.DB.read_bytes())
            accounts.profile(tok2,'delete',body)
            self.assertIsNone(accounts.profile(tok2))

class PipelineContract(unittest.TestCase):
    """Controlled fixtures verify plumbing. No model metrics are derived from them."""
    def test_context_filter_and_presentation(self):
        pool=[dict(p,score=.5) for p in app.CHUNKS]
        with patch.object(rag,'retrieve',return_value=pool),patch.object(rag.llm,'generate',return_value='Ask a tutor for homework practice.') as generator:
            r=app.chat(rag.CASES['funding'])
            prompt=generator.call_args.args[0]
            self.assertIn('FinancialSupport',prompt)
            self.assertIn('KB10-02',prompt)
            self.assertNotIn('KB10-01',prompt)
            self.assertEqual(r['presentation'],'Guide excerpt')
            self.assertTrue(r['model'])
            self.assertNotIn('tutor',r['text'])
    def test_low_similarity(self):
        pool=[dict(p,score=.1) for p in app.CHUNKS]
        with patch.object(rag,'retrieve',return_value=pool),patch.object(rag.llm,'generate',side_effect=AssertionError()):
            r=app.chat(rag.CASES['advising'])
            self.assertFalse(r['model'])
            self.assertEqual(r['status'],'insufficient')
