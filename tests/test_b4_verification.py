import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments/archive_memory"))
from b4_verification import Turn,Change,decide,allow_review
from b4_audit import prepare,score,source_ok


class VerificationTests(unittest.TestCase):
    def check_turn(self,text,role="user"):
        return decide(Turn(5,role,text), ["studio","garage"])

    def test_agreement_rejects_negated_removal(self):
        result = self.check_turn("Please don't remove my studio.")
        self.assertEqual(result.proposals,(Change("studio",None,5,5),))
        self.assertEqual(result.accepted,())
        self.assertFalse(result.review)

    def test_ambiguous_correction_and_explicit_withdrawal(self):
        self.assertTrue(self.check_turn("My studio should be Lime.").review)
        self.assertEqual(self.check_turn("Typo: my studio should be Lime.").accepted,
                         (Change("studio","Lime",5,5),))
        self.assertEqual(self.check_turn("I don't use my studio anymore.").accepted,
                         (Change("studio",None,5,5),))

    def test_ignore_attribution_role_and_hypothetical(self):
        for text in ["Lea said my studio is Green.", "If my studio is Red, call me.",
                     "Remove my studio?"]:
            self.assertEqual(self.check_turn(text).accepted,())
        self.assertEqual(self.check_turn("My studio is Red.","assistant").proposals,())

    def test_backdated_and_multifield(self):
        result = self.check_turn("My studio is Moss since day 2, my garage is Ash.")
        self.assertEqual(result.accepted,(Change("studio","Moss",2,5),Change("garage","Ash",5,5)))
        self.assertEqual(self.check_turn("My studio is Ash on day 9.").accepted,())

    def test_credits_and_deferral(self):
        self.assertTrue(allow_review(True,1,0))
        self.assertFalse(allow_review(True,4,1))
        self.assertTrue(allow_review(True,5,1))
        self.assertFalse(allow_review(False,6,0))
        self.assertTrue(allow_review(True,9,2))

    def test_pending_keeps_old_value_and_oracle_is_explicit(self):
        fields=["studio"]
        turns=[Turn(1,"user","My studio is Sun."), Turn(2,"user","My studio should be Lime.")]
        refs=[(t,[("set",Change("studio",v,t.day,t.day))]) for t,v in zip(turns,["Sun","Lime"])]
        plans=prepare(fields,turns)
        self.assertEqual(score(plans,refs,fields,"verified",set())["supported"],1)
        self.assertEqual(score(plans,refs,fields,"bounded_oracle",{2})["supported"],2)
        self.assertEqual(plans[-1]["verified"],())

    def test_source_span_is_necessary_but_not_sufficient(self):
        t=Turn(3,"user","My studio is not Lime.")
        self.assertFalse(source_ok(Change("studio","Lime",3,2),t))
        self.assertFalse(source_ok(Change("studio","Dawn",3,3),t))
        self.assertTrue(source_ok(Change("studio","Lime",3,3),t))
        self.assertEqual(self.check_turn(t.text).accepted,())

    def test_unrecognized_withdrawal_and_benign_signal(self):
        self.assertFalse(self.check_turn("My studio has lapsed.").review)
        self.assertTrue(self.check_turn("My studio sign fell off.").review)
