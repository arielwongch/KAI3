"""A17 protocol checks. Never contact a provider."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'experiments/archive_memory'))
import transfer_contexts as exp
from transfer_answers import requests_for
from transfer_audit import compare


def entry(mid,sid,body):
    return SimpleNamespace(text=f"[answer_secret | today | {mid}] user: {body}",
        metadata=dict(dialogue_id=mid,session_index=sid,timestamp="today"))


class TransferTest(unittest.TestCase):
    def test_exclude_siblings(self):
        samples = [dict(question_id=k,question_type="x") for k in
                   ("old","old_abs","new","new_abs","extra","extra_abs")]
        m = dict(by_question_type={"x":2},abstention_by_question_type={"x":1})
        result = exp.select(samples,["old"],m)
        self.assertEqual({exp.family(s["question_id"]) for s in result},{"new","extra"})
        self.assertEqual(sum("_abs" in s["question_id"] for s in result),1)
        self.assertEqual(result,exp.select(samples,["old"],m))

    def test_cannot_fill(self):
        with self.assertRaises(AssertionError):
            exp.select([],[],dict(by_question_type={"x":1},abstention_by_question_type={}))

    def test_neutral_ids(self):
        text = exp.render([entry("secret",2,"a"),entry("answer_b",2,"b")],["answer_b"])
        self.assertEqual(text,"[session 3 | today | message 2] user: b")

    def test_order_and_duplicates(self):
        for ids in (["b","a"],["a","a"],["unknown"]):
            with self.assertRaises(AssertionError):
                exp.render([entry("a",0,"one"),entry("b",0,"two")],ids)

    def test_exact_reuse_and_tamper_detection(self):
        entries = [entry("a",0,"one"),entry("b",0,"two")]
        case = dict(question_id="qid",question="test?",question_date="today")
        rows = {}
        for arm in exp.ARMS:
            ids = ["a","b"] if arm=="pairs6000" else ["a"]
            text = exp.render(entries,ids)
            rows[arm] = dict(ids=ids,text=text,reader_tokens=len(text))
        contexts = dict(qid="qid",rows=rows)
        with patch.object(exp.lm,"history_entries",return_value=entries):
            jobs = requests_for(case,contexts,{},SimpleNamespace(count=len))
            self.assertEqual(sorted(len(v["arms"]) for v in jobs.values()),[1,6])
            rows["first"]["text"] = "unverified"
            with self.assertRaises(AssertionError):
                requests_for(case,contexts,{},SimpleNamespace(count=len))

    def test_paired_order(self):
        a = dict(key="a",correct=1,identity="x")
        b = dict(key="b",correct=0,identity="y")
        with self.assertRaises(AssertionError):
            compare([a,b],[b,a])
        self.assertEqual(compare([a],[dict(a,correct=0,identity="z")])["wins"],1)
