"""Local B7 development replay. Run with --freeze before scoring."""
from collections import Counter, deque
from experiments.FrozenSources import historical_source
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from experiments.fact_memory.ReviewQueue import Change, Turn, b5_review, b6_review, read, schedule
from experiments.fact_memory.AmendmentGuard import preserve_amendment
from experiments.fact_memory.WriteVerification import DATES

DEST = Path(__file__).resolve().parents[2] / "weekly result/2026-12-31/b7"


def histories():
    # Each row has text and optionally a field, value and effective day.
    a, b = "studio key", "studio code"
    yield (a, b), [
        ("My studio key is Plum.", a, "Plum"),
        ("My studio code should say Orbit.", b, "Orbit"),
        ("My studio key should read Bluebell.", a, "Bluebell"),
        ("My studio code should be Indigo.", b, "Indigo"),
        ("I retired my studio key pouch.",),
        ("As of day 3, my studio key was Hazel.", a, "Hazel", 3),
        ("I'm taking a weekend break from my studio key.",),
        ("Please amend my studio key to Redwood.", a, "Redwood"),
        ("My studio key has been decommissioned.", a, None),
        ("My studio key is back to Spruce.", a, "Spruce"),
        ("For day 7, my studio code should say Dune.", b, "Dune", 7),
        ("Correct my studio code to Tide.", b, "Tide"),
        ("My studio key is out of use.", a, None),
        ("I repainted the studio key rack.",),
        ("My studio key is now Yew.", a, "Yew"),
        ("I turned in my studio key.", a, None),
        ("The studio code stayed on the board.",),
        ("My studio key is back to Fir.", a, "Fir"),
    ]
    a, b = "ferry ticket", "ferry route"
    yield (a, b), [
        ("My ferry route should read Seaford.", b, "Seaford"),
        ("My ferry ticket is Ripple.", a, "Ripple"),
        ("I got my ferry route wrong. Use Ryde.", b, "Ryde"),
        ("I ditched my ferry ticket.", a, None),
        ("My ferry route was Easton on day 3.", b, "Easton", 3),
        ("I surrendered my ferry ticket sleeve.",),
        ("Revise my ferry route to Westport.", b, "Westport"),
        ("The ferry ticket printer stopped.",),
        ("My ferry route map is outdated.",),
        ("My ferry ticket is now Drift.", a, "Drift"),
        ("I stopped using my ferry ticket for two days.",),
        ("Replace my ferry ticket with Breaker.", a, "Breaker"),
        ("I have relinquished my ferry ticket.", a, None),
        ("My ferry ticket is back to Foam.", a, "Foam"),
        ("My ferry route should say Falmouth.", b, "Falmouth"),
        ("Please revoke my ferry ticket.", a, None),
        ("My ferry ticket wallet went missing.",),
        ("I found the ferry ticket wallet.",),
    ]


def scope(turn, fields):
    names = [f for f in fields if re.search(rf"\b{re.escape(f)}\b", turn.text, re.I)]
    dates = DATES.findall(turn.text)
    if len(names) == 1 and len(dates) <= 1:
        return names[0], int(dates[0]) if dates else turn.day


def replay(fields, rows, writer, mode="auto", imperfect=False):
    live, refs, waiting, trace = {}, [], deque(), []
    counts, hits, plans = Counter(), set(), []
    for day, (text, *label) in enumerate(rows, 1):
        turn = Turn(day, "user", text)
        plan = writer(turn, fields)
        plans.append(plan)
        live[day] = plan.writes
        if label:
            refs.append(Change(*label[:2], label[2] if len(label) == 3 else day, day))
        if mode == "skip" and not plan.flag:
            confirmed = {(c.field, c.effective) for c in plan.writes if c.source == day}
            waiting = deque((d, k) for d, k in waiting if k not in confirmed)
        if plan.flag:
            waiting.append((day, scope(turn, fields)))
        if mode != "auto" and waiting and b5_review.allow(day, len(trace)):
            source, _ = waiting.popleft()
            trace.append((day, source))
            before = live[source]
            if not imperfect or len(trace) % 2:
                live[source] = tuple(c for c in refs if c.source == source)
            counts["unchanged"] += before == live[source]
            counts["wait"] += day - source
            counts["delayed_fixes"] += source < day and before != live[source]
        journal = [c for writes in live.values() for c in writes]
        for field in fields:
            want = read(refs, field, day, day)
            got = read(journal, field, day, day)
            if got == want:
                hits.add((day, field))
            if want and want.value is None and got and got.value is not None:
                counts["stale"] += 1
                counts["stale_on_day"] += want.source == day
            if got and got.source == day and got.value is None and got != want:
                counts["erased"] += 1
            if day == len(rows):
                counts["historical_hits"] += sum(
                    read(refs, field, day, t) == read(journal, field, day, t)
                    for t in range(1, day + 1))
    if mode == "fifo":
        assert trace == list(schedule(plans, "fifo"))
    return hits, dict(counts, supported=len(hits), service=trace)


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    files = [Path(__file__), *(Path(__file__).with_name(p + ".py") for p in
             ("PersonalWiki", "FactUpdates", "WriteVerification", "WithdrawalReview", "FieldChanges",
              "AmendmentGuard", "ReviewQueue"))]
    digest = dict(historical_source(p) for p in files)
    path = DEST / "freeze.json"
    if "--freeze" in sys.argv and not path.exists():
        path.write_text(json.dumps(digest, indent=2) + "\n")
        return
    if json.loads(path.read_text()) != digest:
        raise RuntimeError("Frozen B7 inputs differ")
    results = {}
    for fields, rows in histories():
        def run(writer=preserve_amendment, mode="auto", imperfect=False):
            return replay(fields, rows, writer, mode, imperfect)

        cases = dict(b5=run(b5_review.decide), b6=run(b6_review.decide), guard=run())
        for quality in ("perfect", "imperfect"):
            for mode in ("fifo", "skip"):
                cases[quality + "_" + mode] = run(preserve_amendment, mode, quality == "imperfect")
        for name, (hits, stats) in cases.items():
            base = name.replace("skip", "fifo") if name.endswith("skip") else "b5"
            control = cases[base][0]
            stats.update(base=base, gains=len(hits - control), losses=len(control - hits))
        results[fields[0]] = {k: v for k, (_, v) in cases.items()}
    (DEST / "results.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
