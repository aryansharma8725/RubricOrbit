import unittest
from contextlib import nullcontext
from unittest.mock import patch
import engine

class RetryTests(unittest.TestCase):
    def test_attempts(self):
        for code, failures, seconds, expected in [
            (503,2,0,[2,4]), (429,1,7,[7]), (429,3,0,[10,20]),
            (429,1,90,[]), (401,1,0,[]), (400,1,0,[]),
            (None,3,0,[2,4]), (500,0,0,[])]:
            with self.subTest(code=code, failures=failures), patch("orbit_judge.Groq") as groq, patch("engine.sleep") as wait:
                error=TimeoutError() if code is None else Exception()
                error.status_code=code
                error.response=type("Response",(),{"headers":{"retry-after":str(seconds)}})()
                api=groq.return_value.chat.completions.create
                reply=api.return_value
                reply.choices.__getitem__.return_value.message.content='{"accuracy":35,"relevance":20,"clarity":15,"completeness":15,"instruction_following":15}'
                api.side_effect=[error]*failures+[reply]
                saved={"total_score":90,"accuracy":25,"relevance":20,"clarity":15,"completeness":15,"instruction_following":15}
                turn=dict(names=["A","B"],answers={"A":"first","B":"second"},question="test",scores={"A":saved})
                messages=[]
                engine.retry(turn, [], "mock",lambda msg: messages.append(msg) or nullcontext())
                self.assertEqual([c.args[0] for c in wait.call_args_list],expected)
                self.assertEqual(api.call_count,1+len(expected))
                self.assertIs(turn["scores"]["A"],saved)
                self.assertEqual(turn["winners"],["B"] if failures<=len(expected) else [])
                self.assertEqual(len(messages),len(expected))
                self.assertTrue(all("Retrying evaluation…" in msg for msg in messages))
