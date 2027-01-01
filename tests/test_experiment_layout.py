import json
from pathlib import Path
import tempfile
import unittest

from experiments.FrozenSources import historical_source


ROOT = Path(__file__).resolve().parents[1]


class ExperimentLayoutTests(unittest.TestCase):
    def test_relocated_sources_match_frozen_studies(self):
        results = ROOT / "weekly result"
        files = {p.name: p for p in (ROOT / "experiments").glob("*/*.py")}
        entries = json.loads((ROOT / "experiments/FrozenSources.json").read_bytes())
        manifests = [json.loads(p.read_bytes()) for p in results.glob("*/b[3-7]/freeze.json")]
        for name, entry in entries.items():
            with self.subTest(source=name):
                key, digest = historical_source(files[name])
                self.assertEqual(key, entry["original"])
                for manifest in manifests:
                    if key in manifest:
                        self.assertEqual(manifest[key], digest)

    def test_changed_source_does_not_inherit_historical_identity(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "SpeakerRouter.py"
            path.write_text("changed = True\n", encoding="utf8")
            self.assertEqual(historical_source(path)[0], path.name)

    def test_link_and_router_fingerprints(self):
        results = ROOT / "weekly result"
        routing = json.loads((results / "2026-12-26/routing-robustness/freeze.json").read_bytes())
        cohort = json.loads((results / "2026-12-27/c3/cohort.json").read_bytes())
        for module, digest in [
            ("speaker_routing/SpeakerRouter.py", routing["original"]),
            ("speaker_routing/SpeakerFollowup.py", routing["enhanced"]),
            ("event_retrieval/LinkedNotes.py", cohort["policy"]),
        ]:
            self.assertEqual(historical_source(ROOT / "experiments" / module)[1], digest)
