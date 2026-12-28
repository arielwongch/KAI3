import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments/archive_memory"))
from b5_review import decide, Change, allow
from b5_audit import Turn, plan, stream


class B5Review(unittest.TestCase):
    def check(self, text, role="user"):
        return decide(Turn(3,role,text), ["pass", "name"])

    def test_withdrawal_with_source(self):
        self.assertEqual(self.check("I've discontinued my pass.").writes, (Change("pass",None,3,3),))
        self.assertEqual(self.check("My pass is inactive.").writes, (Change("pass",None,3,3),))

    def test_protected_mentions(self):
        for raw in ("My pass is inactive?", "If I move, clear my pass.", "My friend says my pass is inactive.",
                    "Don't remove my pass.", "I'm thinking of revoking my pass."):
            self.assertEqual(self.check(raw).writes, ())
        self.assertEqual(self.check("My pass has expired.","assistant").writes, ())

    def test_incidental_and_uncertain(self):
        self.assertFalse(self.check("The sign beside my pass fell off.").flag)
        # The frozen policy treats spatial "over" as a status cue.
        spatial = self.check("The sign over my pass fell off.")
        self.assertTrue(spatial.flag)
        self.assertEqual(spatial.writes, ())
        d = self.check("My pass is out of use.")
        self.assertTrue(d.flag)
        self.assertEqual(d.writes, ())

    def test_correction(self):
        self.assertEqual(self.check("Revise my pass to Vale.").writes,(Change("pass","Vale",3,3),))

    def test_review_budget(self):
        self.assertFalse(allow(8,1))
        self.assertTrue(allow(9,1))
        self.assertTrue(allow(24,2))
        self.assertFalse(allow(24,3))

    def test_paired_perturbation(self):
        for v in range(4):
            clean = stream("pass",v,False)
            noisy = stream("pass",v,True)
            self.assertEqual([w for _,w in clean], [w for _,w in noisy])
            self.assertEqual(sum(a!=b for a,b in zip(clean,noisy)),6)
            turns = [t for t,_ in noisy]
            one = plan(["pass","box name"],turns,"old_flags")
            two = plan(["pass","box name"],turns,"b5")
            self.assertEqual([p["verified"] for p in one],[p["verified"] for p in two])
            for i in range(len(turns)):
                self.assertEqual(plan(["pass","box name"], turns[:i],"b5"),two[:i])
