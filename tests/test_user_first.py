import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/archive_memory"))
from user_first import member_view, user_first


def entry(role):
    return SimpleNamespace(metadata={"speaker": role})


class UserFirstTests(unittest.TestCase):
    def test_role_beats_position(self):
        user, assistant = entry("user"), entry("assistant")
        for pair in ([user, assistant], [assistant, user]):
            self.assertIs(user_first(pair, assistant), user)
            self.assertIs(user_first(pair, user), user)

    def test_fallback_preserves_keyword_tie_break(self):
        for role in ("user", "assistant"):
            a, b = entry(role), entry(role)
            self.assertIs(user_first([a, b], b), b)
            self.assertIs(user_first([a], a), a)

    def test_view_changes_only_candidates(self):
        user, assistant = entry("user"), entry("assistant")
        pairs = [[user, assistant], [assistant, user]]
        control = SimpleNamespace(pairs=[pairs[0], [assistant]])
        view = member_view(pairs, [1], control)
        self.assertIs(view[0], pairs[0])
        self.assertEqual(view[1], [user])
        self.assertEqual(pairs[1], [assistant, user])
        self.assertEqual(control.pairs[1], [assistant])
