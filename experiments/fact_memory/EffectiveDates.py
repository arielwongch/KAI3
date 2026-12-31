"""B8 offline experiment for explicit retrospective statements."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from experiments.fact_memory.ReviewScheduling import (
    Change, Turn, histories, preserve_amendment, read, replay, scope,
)
from experiments.fact_memory.WriteVerification import BLOCK

DEST = Path(__file__).resolve().parents[2] / "weekly result/2026-12-31/b8"
PREFIX = re.compile(r"(?:as of|on|since|from|for) day ([0-9]+), (my .+)", re.I)


def corrected(turn, fields):
    """Repair the date lost when the old verifier splits at the prefix comma."""
    plan = preserve_amendment(turn, fields)
    if turn.role != "user" or not plan.writes:
        return plan
    text = " ".join(turn.text.split())
    match = PREFIX.fullmatch(text)
    if not match or len(plan.writes) != 1:
        return plan
    change, = plan.writes
    if not re.fullmatch(rf"my {re.escape(change.field)} (?:is|was) .+", match[2], re.I):
        return plan
    if BLOCK.search(text):
        return replace(plan, writes=(), reason="blocked dated statement")
    key = scope(turn, fields)
    if not key or not 1 <= key[1] <= turn.day:
        return replace(plan, writes=(), flag=True, reason="ambiguous or invalid date")
    if change.value is None or change.effective == key[1]:
        return plan
    return replace(plan, writes=(replace(change, effective=key[1]),), reason="dated prefix")


def probes():
    a, b = "locker code", "gate pass"
    yield (a, b), [
        ("My locker code is Pine.", a, "Pine"),
        ("My gate pass should read Sand.", b, "Sand"),
        ("My locker code should read Grey.", a, "Grey"),
        ("My locker code is now Elm.", a, "Elm"),
        ("As of day 3, my locker code was Jade.", a, "Jade", 3),
        ("Please revoke my locker code.", a, None),
        ("On day 4, my locker code was Ash.", a, "Ash", 4),
        ("My locker code is back to Oak.", a, "Oak"),
        ("As of day 3, my locker code was Mint.", a, "Mint", 3),
        ("Since day 7, my gate pass is Pearl.", b, "Pearl", 7),
    ]
    a, b = "shed key", "shed code"
    yield (a, b), [
        ("My shed key is Pink.", a, "Pink"),
        ("My shed code is Flax.", b, "Flax"),
        ("As of day 0, my shed key was Lime.",),
        ("On day 12, my shed code was Clay.",),
        ("As of day 2, my shed key was Moon?",),
        ("As of day 2, my shed key was Sky on day 1.",),
        ("As of day 2, my shed key was not Gold.",),
        ("My shed key was Slate on day 4.", a, "Slate", 4),
        ("My shed code is now Salt.", b, "Salt"),
        ("As of day 2, my shed code was Rose.", b, "Rose", 2),
    ]


def measure(fields, rows, writer, mode, imperfect):
    current, stats = replay(fields, rows, writer, mode, imperfect)
    # Rebuild the final journal to locate paired historical reversals.
    fixed = {source for i, (_, source) in enumerate(stats["service"], 1)
             if not imperfect or i % 2}
    gold, journal = [], []
    for day, (text, *label) in enumerate(rows, 1):
        truth = [Change(*label[:2], label[2] if len(label) == 3 else day, day)] if label else []
        gold.extend(truth)
        plan = writer(Turn(day, "user", text), fields)
        journal.extend(truth if day in fixed else plan.writes)
        stats["flags"] = stats.get("flags", 0) + int(plan.flag)
    n = len(rows)
    history = {(t, field) for field in fields for t in range(1, n + 1)
               if read(gold, field, n, t) == read(journal, field, n, t)}
    assert len(history) == stats["historical_hits"]
    return stats, current, history


def evaluate():
    results = {}
    for group, source in (("b7", histories), ("probes", probes)):
        results[group] = {}
        for service, mode, imperfect in (("auto", "auto", False), ("fifo", "fifo", False),
                                         ("imperfect", "fifo", True)):
            pairs = {}
            for fields, rows in source():
                control, old, past = measure(fields, rows, preserve_amendment, mode, imperfect)
                candidate, new, revised = measure(fields, rows, corrected, mode, imperfect)
                pairs[fields[0]] = dict(reads=len(rows)*len(fields), guard=control,
                    corrected=candidate, current_gains=sorted(new-old), current_losses=sorted(old-new),
                    historical_gains=sorted(revised-past), historical_losses=sorted(past-revised))
            results[group][service] = pairs
    return results


def main():
    files = [Path(__file__), DEST / "protocol.md", *(Path(__file__).with_name(p + ".py") for p in
             ("PersonalWiki", "FactUpdates", "WriteVerification", "WithdrawalReview", "FieldChanges",
              "AmendmentGuard", "ReviewQueue", "ReviewScheduling"))]
    hashes = {p.name: sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest() for p in files}
    target = DEST / "freeze.json"
    if "--freeze" in sys.argv and not target.exists():
        target.write_text(json.dumps(hashes, indent=2) + "\n")
        return
    if json.loads(target.read_text()) != hashes:
        raise RuntimeError("Frozen B8 inputs differ")
    (DEST / "results.json").write_text(json.dumps(evaluate(), indent=2) + "\n")


if __name__ == "__main__":
    main()
