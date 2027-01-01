"""B6. Reproducible offline withdrawal and review timing experiment."""
from collections import Counter, deque
import csv
from experiments.FrozenSources import historical_source
from hashlib import sha256
import json
from pathlib import Path
import sys

from experiments.fact_memory.PersonalWiki import Change, Turn
from experiments.fact_memory.FactUpdates import read
from experiments.fact_memory.VerificationAudit import source_ok, show
from experiments.fact_memory import WithdrawalAudit as b5_audit
from experiments.fact_memory import WithdrawalReview as b5_review
from experiments.fact_memory import FieldChanges as b6_review

DEST = Path(__file__).resolve().parents[2] / "weekly result/2026-12-29/b6"
FIELDS = ("museum pass", "parking permit", "access badge", "club card")
OTHER = "pet name"


def stream(field, variant, noisy):
    rows = []

    def emit(raw, kind=None, value=None, key=field, role="user"):
        day = len(rows) + 1
        text = raw[variant] if isinstance(raw, tuple) else raw
        labels = [(kind, Change(key, value, day, day))] if kind else []
        rows.append((Turn(day, role, text.format(x=field)), labels))

    emit("My {x} is Elm.", "set", "Elm")
    emit("My pet name is Coco.", "set", "Coco", OTHER)
    emit("The scanner stopped beside my {x}." if noisy else "The scanner is beside my {x}.")
    emit(("My {x} should read Sage.", "I got my {x} wrong. Use Sage.",
          "Replace the entry for my {x} with Sage.", "My {x} should say Sage."), "correction", "Sage")
    emit("I retired my {x} holder." if noisy else "I cleaned my {x} holder.")
    emit(("I’ve parted ways with my {x}.", "My {x} is no more.",
          "My {x} is out of use.", "I stopped using my {x}."), "withdrawal")
    emit("If I leave town, retire my {x}.")
    emit("My {x} has been disabled.", role="assistant")
    emit("Please don’t deactivate my {x}.")
    emit("My {x} is now Lake.", "set", "Lake")
    emit(("My {x} is over the desk.", "The stamp on my {x} is void.",
          "I gave up my {x} sleeve.", "My {x} photo is outdated.") if noisy else "Here is my {x}.")
    emit("My friend says I retired my {x}.")
    emit(("My {x} should be Fern.", "My {x} should read Fern.",
          "I got my {x} wrong. Use Fern.", "My {x} should say Fern."), "correction", "Fern")
    emit("The kiosk that issued my {x} closed." if noisy else "I visited the kiosk for my {x}.")
    emit(("I ditched my {x}.", "My {x} has been terminated.",
          "I turned in my {x}.", "My {x} is no longer usable."), "withdrawal")
    emit("My pet name is now Mimi.", "set", "Mimi", OTHER)
    emit("Should I give up my {x}?")
    emit("A clerk revoked the duplicate of my {x}." if noisy else "I found a duplicate of my {x}.")
    emit("Maybe I should hand in my {x}.")
    emit("My {x} is back to Rose.", "set", "Rose")
    emit("My {x} is wrong for this scanner." if noisy else "My {x} fits this scanner.")
    emit("I haven't surrendered my {x}.")
    emit(("I handed in my {x}.", "I cut up my {x} for good.",
          "My {x} has been withdrawn.", "I won't be using my {x} ever again."), "withdrawal")
    emit("A note about my {x} was withdrawn." if noisy else "I saw a note about my {x}.")
    return rows


def fixtures():
    for noisy in (False, True):
        for field in FIELDS:
            for variant in range(4):
                yield ("noise" if noisy else "clean", f"{field}-{variant}", [field, OTHER],
                       stream(field, variant, noisy))
    for label, key, fields, events in b5_audit.fixtures():
        yield "b5_" + label, key, fields, events


def freeze():
    paths = [Path(__file__), DEST / "protocol.md",
             *(Path(__file__).with_name(p + ".py") for p in
               ("PersonalWiki", "FactUpdates", "WriteVerification", "VerificationAudit",
                "WithdrawalReview", "WithdrawalAudit", "FieldChanges"))]
    hashes = dict(historical_source(p) for p in paths)
    hashes["fixtures"] = sha256(repr(list(fixtures())).encode()).hexdigest()
    target = DEST / "freeze.json"
    if target.exists():
        if json.loads(target.read_text()) != hashes:
            raise RuntimeError("B6 frozen inputs differ")
    elif "--freeze" in sys.argv:
        target.write_text(json.dumps(hashes, indent=2) + "\n", encoding="utf8")
    else:
        raise RuntimeError("Freeze before scoring")


def schedule(plans, mode):
    """Return (service day, source day) pairs. No labels or future access."""
    waiting = deque()
    used = 0
    for day, plan in enumerate(plans, 1):
        if plan.flag:
            waiting.append(day)
        if mode != "auto" and waiting and b5_review.allow(day, used):
            used += 1
            yield day, waiting.popleft()
        if mode != "fifo":
            waiting.clear()


def score(events, fields, plans, mode, audit):
    service = dict(schedule(plans, mode))
    stats, live, refs = Counter(), {}, {}
    for (turn, labels), plan in zip(events, plans, strict=True):
        day = turn.day
        truth = tuple(c for _, c in labels)
        assert day == len(live) + 1
        assert all(source_ok(c, turn) for c in truth + plan.writes)
        refs[day] = truth
        live[day] = plan.writes
        stats["flags"] += plan.flag
        stats["error_flags"] += plan.flag and plan.writes != truth
        stats["turns"] += 1
        stats["auto_errors"] += plan.writes != truth
        stats["auto_false_writes"] += not truth and bool(plan.writes)
        reviewed = service.get(day)
        improves = False
        before = [c for writes in live.values() for c in writes]
        if reviewed:
            stats["reviewed"] += 1
            stats["delayed"] += reviewed < day
            stats["wait"] += day - reviewed
            stats["error_reviews"] += live[reviewed] != refs[reviewed]
            live[reviewed] = refs[reviewed]  # Simulated ideal service only.
        journal = [c for writes in live.values() for c in writes]
        for c in live[day]:
            if c.value is None and c not in truth:
                stats["false_removals"] += 1
                prior = read(journal, c.field, day - 1, day - 1)
                stats["erased"] += prior is not None and prior.value is not None
        errors, stale = [], []
        for field in fields:
            ref = next((c for writes in reversed(refs.values()) for c in reversed(writes)
                        if c.field == field), None)  # All references take effect on source day.
            got = read(journal, field, day, day)
            stats["reads"] += 1
            stats["supported"] += got == ref
            if got != ref:
                errors.append(field)
            elif reviewed and read(before, field, day, day) != ref:
                improves = True
            if ref and ref.value is None:
                stats["withdrawn_reads"] += 1
                if got and got.value is not None:
                    stale.append(field)
                    stats["stale_reads"] += 1
                    stats["stale_on_day"] += ref.source == day
                if ref.source == day:
                    stats["withdrawals"] += 1
                    stats["hit_on_day"] += got == ref
        stats["useful"] += improves
        audit.append(dict(day=day, text=turn.text, role=turn.role, truth=show(truth),
                          automatic=show(plan.writes), flag=int(plan.flag), reason=plan.reason,
                          service_source=reviewed or "", useful=int(improves),
                          errors="|".join(errors), stale="|".join(stale)))
    return stats


def save(name, rows):
    with (DEST / name).open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    freeze()
    if "--freeze" in sys.argv:
        return
    totals, cases = {}, []
    for group, key, fields, events in fixtures():
        for writer in (b5_review, b6_review):
            plans = [writer.decide(t, fields) for t, _ in events]
            for mode in ("auto", "immediate", "fifo"):
                records = []
                result = score(events, fields, plans, mode, records)
                assert result["reviewed"] <= 3 and result["reads"] == 48
                name = writer.__name__[:2]
                totals.setdefault((group, name, mode), Counter()).update(result)
                cases.extend(dict(group=group, writer=name, mode=mode, key=key, **row) for row in records)
    summary = []
    for (group, writer, mode), stats in totals.items():
        assert stats["reads"] == 768
        if group.startswith("b5_") and writer == "b5" and mode == "auto":
            assert stats["supported"] == 680 and stats["stale_on_day"] == 12
        summary.append(dict(group=group, writer=writer, mode=mode, **stats))
    columns = list(dict.fromkeys(k for row in summary for k in row))
    save("summary.csv", [{k: row.get(k, 0) for k in columns} for row in summary])
    save("cases.csv", cases)


if __name__ == "__main__":
    main()
