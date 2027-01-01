"""Round ten offline schedule replay. No changes to production memory."""
from dataclasses import dataclass
from hashlib import sha256
import json
import re

from experiments.fact_memory.DateClarification import b8, withhold
from experiments.fact_memory.ReviewQueue import schedule

DEST = b8.DEST.parents[1] / "2027-01-01/schedules"
INPUTS = {
    "histories.json": "4614806e22f4d94f40547dfce0674856ab0b34dce2974ce6d26ada6d6cfc5aed",
    "protocol.md": "041ed167eab8daca8a6165d9a53a4f15432117dc01673267055f56b68f9c4d13",
}
FROM = re.compile(
    r"From day (\d+)(?: through day (\d+))?, my ([a-z -]+?) "
    r"(will be|was|is) ([a-z][a-z-]*)\.?", re.I)


@dataclass(frozen=True)
class Plan:
    writes: tuple = ()
    flag: bool = False
    clarify: bool = False
    through: int | None = None


def prior(turn, fields):
    p = withhold(turn, fields)
    return Plan(p.writes, p.flag, p.reason == "needs date clarification")


def scheduled(turn, fields):
    text = " ".join(turn.text.split())
    if turn.role != "user" or not text.lower().startswith("from day "):
        return prior(turn, fields)
    if b8.BLOCK.search(text):
        return Plan()
    match = FROM.fullmatch(text)
    if not match:
        return Plan(clarify=True)
    first, last, field, tense, value = match.groups()
    start = int(first)
    end = int(last) if last else None
    if (field.lower() not in fields or start < 1 or (end is not None and end < start)
            or (start > turn.day) != (tense.lower() == "will be")):
        return Plan(clarify=True)
    change = b8.Change(field.lower(), value, start, turn.day)
    return Plan((change,), through=end)


def read(journal, field, day):
    return max((c for p in journal.values() if p.through is None or day <= p.through
                for c in p.writes if c.field == field and c.effective <= day),
               key=lambda c: c.order, default=None)


def replay(rows, writer, mode):
    fields = sorted({r[1] for r in rows if len(r) > 1})
    plans = [writer(b8.Turn(i, "user", row[0]), fields) for i, row in enumerate(rows, 1)]
    service = dict(schedule(plans, "auto" if mode == "auto" else "fifo"))
    failed = list(service.values())[1::2] if mode == "imperfect" else []
    live, gold = {}, {}

    def hits(day):
        return {(day, f) for f in fields if read(live, f, day) == read(gold, f, day)}

    current = set()
    for day, (row, plan) in enumerate(zip(rows, plans), 1):
        live[day] = plan
        gold[day] = Plan()
        if len(row) > 1:
            gold[day] = Plan((b8.Change(*row[1:4], day),),
                             through=row[4] if len(row) == 5 else None)
        if day in service and service[day] not in failed:
            source = service[day]
            live[source] = gold[source]
        current.update(hits(day))
    past = set().union(*(hits(day) for day in live))
    stats = dict(current=len(current), historical=len(past), service=list(service.items()),
                 failed=failed, clarifications=[i for i, p in enumerate(plans, 1) if p.clarify],
                 unserved=[i for i, p in enumerate(plans, 1) if p.flag and i not in service.values()],
                 missed=[i for i, p in gold.items() if p.writes and
                         (p.writes, p.through) != (live[i].writes, live[i].through)])
    return stats, current, past


def evaluate():
    for name, digest in INPUTS.items():
        if sha256((DEST / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest() != digest:
            raise ValueError(f"Changed input {name}")
    results = {}
    for name, rows in json.loads((DEST / "histories.json").read_bytes()).items():
        runs = results[name] = {}
        for mode in ("auto", "fifo", "imperfect"):
            old, now, past = replay(rows, prior, mode)
            new, revised, history = replay(rows, scheduled, mode)
            runs[mode] = dict(prior=old, scheduled=new, current_gains=sorted(revised-now),
                              current_losses=sorted(now-revised), historical_gains=sorted(history-past),
                              historical_losses=sorted(past-history))
    return results


if __name__ == "__main__":
    (DEST / "results.json").write_text(json.dumps(evaluate(), indent=2) + "\n")
