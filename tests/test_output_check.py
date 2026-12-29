"""Display checks using recorded fictional input or controlled unit-test fixtures."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from src import ontology_rag as rag, output_check
import app

class DisplayTests(unittest.TestCase):
    def test_recorded_response(self):
        file=Path(__file__).resolve().parents[1]/'docs/evidence-v2/evaluation_20261228_160252_484808.json'
        rows=json.loads(file.read_text(encoding='utf-8'))['results']
        self.assertEqual([row['case']['id'] for row in rows if output_check.echo(row['response']['text'])],['T07'])
        r=rows[6]
        hits=[dict(p,score=passage['score']) for passage in r['response']['passages']
              for p in app.CHUNKS if p['chunk_id']==passage['id']]
        with patch.object(rag,'retrieve',return_value=hits),patch.object(rag.llm,'generate',return_value=r['raw_generation']):
            result=app.chat(r['case']['question'])
        self.assertEqual(result['presentation'],'Guide excerpt')
        self.assertTrue(result['replacement_reason'])
        self.assertFalse(output_check.echo(result['text']))
        self.assertEqual(result['text'],'\n\n'.join(x['text'] for x in hits))

    def test_controlled_fragments(self):
        for text in ['{"question": "Example"}','Use this ontology context','"passages" : [','KB03-01']:
            self.assertTrue(output_check.echo(text))
    def test_question_prefix(self):
        q='How do I take better notes?'
        self.assertEqual(output_check.check(q,q+'\nWrite down the key ideas.',[]),('Write down the key ideas.',''))
    def test_no_context_no_invention(self):
        self.assertEqual(output_check.check('Example','Avoid repeating suggestions.',[])[0],'')
    def test_plain_text(self):
        self.assertEqual(output_check.check('Example','Read the question carefully.',[]),('Read the question carefully.',''))
