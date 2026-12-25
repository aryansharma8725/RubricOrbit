import json
from unittest import TestCase
from unittest.mock import patch
from engine import MODES, compare
from conversation import INTENT

class ConversationTests(TestCase):
    def test_followups(self):
        with patch('engine.Groq') as models, patch('orbit_judge.Groq') as judge:
            generate=models.return_value.chat.completions.create
            score=judge.return_value.chat.completions.create
            generate.return_value.choices[0].message.content='Sample answer'
            score.return_value.choices[0].message.content=json.dumps(dict(accuracy=35,relevance=20,clarity=15,completeness=15,instruction_following=15))
            for mode in [None,*MODES]:
                for text in ['okeyy so i get itt this','ok show an example',"I still don't get it",'yes']:
                    past=[dict(question='Java',answers={'A':'Want an example?', 'B':'Private to B'})]
                    t=compare(text,past,['A'],{'A':'mock'},'mock',mode=mode)
                    messages=generate.call_args.kwargs['messages']
                    checks=score.call_args.kwargs['messages']
                    payload=json.loads(checks[-1]['content'])
                    self.assertIn(INTENT,messages[0]['content'])
                    self.assertIn(INTENT,checks[0]['content'])
                    self.assertEqual(messages[-1]['content'],text)
                    self.assertEqual(payload['question'],text)
                    self.assertEqual(payload['preferred_mode'],mode)
                    self.assertEqual(messages[1:-1],payload['conversation_context'])
                    self.assertNotIn('Private to B',str(messages))
                    self.assertEqual(t['answers']['A'],'Sample answer')
