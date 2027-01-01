"""A16 message and companion packing invariants."""
from types import SimpleNamespace
import unittest
from test_multi_evidence import Tokens,Pack
from experiments.packing.MessagePacking import compact,restore


def fixture(cap=40):
    entries = [SimpleNamespace(text="[id] user: "+s,metadata={"dialogue_id":i,"session":i//2})
               for i,s in enumerate(("garden","trip","soil","pot","bloom","pink","tea","green"))]
    pairs = [entries[i:i+2] for i in range(0,len(entries),2)]
    scores = {"2.0":1,"2.1":3,"3.0":4,"3.1":2}
    def pack(p):
        return Pack(p,[0,1],"garden",Tokens(),"session",cap)
    return pack(pairs),pack(compact(pairs,[2,3],scores)),scores


class MessageTest(unittest.TestCase):
    def test_best_turn_and_no_mutation(self):
        full,short,_ = fixture()
        self.assertEqual(short.try_pack((2,3))["ids"],[0,1,2,3,5,6])
        self.assertEqual(len(full.pairs[2]),2)

    def test_restore_both(self):
        full,short,s = fixture()
        row = restore(full,short,short.try_pack((2,3)),s)
        self.assertEqual(row["ids"],list(range(8)))
        self.assertEqual(row["incoming"],14)

    def test_restore_stronger_companion_first(self):
        full,short,s = fixture(21)
        row = restore(full,short,short.try_pack((3,2)),s)
        self.assertEqual(row["ids"],[0,1,2,3,5,6,7])
        self.assertEqual(row["tokens"],21)

    def test_shared_allowance(self):
        full,short,s = fixture()
        row = short.try_pack((2,3))
        self.assertEqual(restore(full,short,row,s,10),row)

    def test_do_not_evict_for_companion(self):
        full,short,s = fixture(18)
        row = short.try_pack((2,3))
        self.assertEqual(restore(full,short,row,s),row)

    def test_order_after_eviction(self):
        full,short,s = fixture(15)
        row = restore(full,short,short.try_pack((2,3)),s)
        self.assertEqual(row["ids"],[0,1,5,6,7])
        self.assertEqual(row["evicted"],1)

    def test_empty_and_singleton(self):
        full,short,s = fixture()
        row = short.try_pack(())
        self.assertEqual(restore(full,short,row,s),row)
        single = [full.pairs[0][:1]]
        self.assertEqual(compact(single,[0],{}),single)

    def test_tie_uses_first(self):
        full,_,_ = fixture()
        views = compact(full.pairs,[2],{"2.0":1,"2.1":1})
        self.assertEqual(views[2],full.pairs[2][:1])
