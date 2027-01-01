import json
import unittest

from experiments.fact_memory.ReviewPriority import (
    Change, DEST, Plan, Turn, baseline, choose, evaluate, parse, replay,
)


class ReviewPriorityTests(unittest.TestCase):
    def test_cancellation_targets_only_one_future_plan(self):
        journal = {1: Plan((Change("key", "Lake", 1, 1),)),
                   2: Plan((Change("key", "Bay", 8, 2),))}
        text = "Cancel the day 8 change to my key."
        for day, role, raw in ((3, "assistant", text), (8, "user", text),
                               (3, "user", "Do not " + text.lower())):
            plan, target = parse(Turn(day, role, raw), ["key"], journal)
            self.assertIsNone(target)
            self.assertFalse(plan.writes)
        self.assertEqual(parse(Turn(3, "user", text), ["key"], journal), (Plan(), 2))
        journal[3] = Plan((Change("key", "Sky", 8, 3),))
        self.assertEqual(parse(Turn(4, "user", text), ["key"], journal), (Plan(clarify=True), None))

    def test_reinstates_previous_value(self):
        rows = [["My vault key is Red.", "vault key", "Red", 1],
                ["My vault key will be Jade starting day 4.", "vault key", "Jade", 4],
                ["Cancel the day 4 change to my vault key.", "cancel", 2],
                ["A sunny day."]]
        stats, now, past = replay(["vault key"], rows, True, True, False)
        self.assertEqual(stats["parsed"], [2])
        self.assertEqual(stats["suppressed"], [3])
        self.assertEqual(len(now), 4)
        self.assertEqual(now, past)

    def test_rank_only_current_scoped_changes(self):
        waiting = {1: None, 2: ("key", 2), 3: ("key", 3), 4: ("pass", 4)}
        journal = {5: Plan((Change("key", "Silver", 8, 5),), through=9)}
        self.assertEqual(choose(waiting, journal, 9, False), 1)
        self.assertEqual(choose(waiting, journal, 7, True), 3)
        self.assertEqual(choose(waiting, journal, 9, True), 4)
        self.assertEqual(choose(waiting, journal, 10, True), 3)
        self.assertEqual(choose({1: None, 2: ("key", 12)}, journal, 9, True), 1)

    def test_recorded_replay_and_legacy_fifo(self):
        result = evaluate()
        self.assertEqual(json.loads(json.dumps(result)), json.loads((DEST / "results.json").read_bytes()))
        for name, old in baseline.evaluate().items():
            for mode, former in (("perfect", "fifo"), ("imperfect", "imperfect")):
                current = result[name][mode]["original_fifo"]
                for metric in ("current", "historical", "service", "failed"):
                    self.assertEqual(current[metric], old[former]["scheduled"][metric])

    def test_budget_and_regressions(self):
        result = evaluate()
        for name in ("marina", "theatre", "clinic", "archive"):
            for arm in ("original_fifo", "original_active", "extended_fifo", "extended_active"):
                for mode in ("perfect", "imperfect"):
                    run = result[name][mode][arm]
                    self.assertEqual(len(run["service"]), 2)
                    self.assertEqual(run["service"][1][0], 9)
                    self.assertEqual(len(run["failed"]), int(mode == "imperfect"))
            comparison = "extended_fifo_to_extended_active"
            self.assertFalse(any(result[name]["imperfect"][comparison].values()))
            self.assertTrue(result[name]["perfect"][comparison]["historical_losses"])
        self.assertEqual(result["theatre"]["perfect"][comparison]["current_losses"],
                         [(11, "prop key"), (12, "prop key")])
