"""Offline replay of scheduled changes and finite review credits."""
from hashlib import sha256
import json
import re

from experiments.fact_memory import ScheduledChanges as baseline
from experiments.fact_memory.ReviewScheduling import b5_review, scope

DEST = baseline.DEST.parent / "priority"
INPUTS = {
    "histories.json": "449d7dbd89e92f427dd790ae580ab21d85c172b640545bbf8de27c39a6f129fd",
    "protocol.md": "e061a7d430a077c7c668179a73f9fd59360b1fe484e0e84b3e974f9fc7cd3aac",
}
Plan = baseline.Plan
Turn = baseline.b8.Turn
Change = baseline.b8.Change


def parse(turn, fields, journal):
    text = " ".join(turn.text.split())
    if turn.role != "user":
        return Plan(), None
    cancel = re.fullmatch(r"Cancel the day (\d+) change to my ([a-z -]+)\.?", text, re.I)
    if cancel:
        start, field = int(cancel[1]), cancel[2].lower()
        matches = [s for s, p in journal.items() for c in p.writes
                   if c.field == field and c.effective == start > turn.day]
        if len(matches) == 1:
            return Plan(), matches[0]
        return Plan(clarify=True), None
    if baseline.b8.BLOCK.search(text) and "cancel" in text.lower():
        return Plan(), None
    text = re.sub(r"^Starting day ", "From day ", text, flags=re.I)
    text = re.sub(r"^(My [a-z -]+ will be [a-z-]+) starting day (\d+)\.?$",
                  r"From day \2, \1.", text, flags=re.I)
    return baseline.scheduled(Turn(turn.day, turn.role, text), fields), None


def choose(waiting, journal, day, active):
    """Return an ID using only visible plans and the scopes of queued messages."""
    if active:
        for source, key in waiting.items():
            if not key or key[1] > day:
                continue
            field, effective = key
            order = effective, source
            current = baseline.read(journal, field, day)
            if current and current.order > order:
                continue
            if any(other and other[0] == field and other[1] <= day and (other[1], s) > order
                   for s, other in waiting.items()):
                continue
            return source
    return next(iter(waiting))


def replay(fields, rows, extended, active, imperfect):
    live, truth, waiting = {}, {}, {}
    cancellations, suppressed, annotations = {}, set(), {}
    service, requests, failed, clarifications = [], [], [], []
    current, writes, cancelled, correct_writes, correct_cancels = set(), [], [], [], []

    def hits(day):
        return {(day, f) for f in fields if baseline.read(live, f, day) == baseline.read(truth, f, day)}

    for day, (text, *label) in enumerate(rows, 1):
        turn = Turn(day, "user", text)
        plan, target = parse(turn, fields, live) if extended else (baseline.scheduled(turn, fields), None)
        if target is not None:
            del live[target]
            suppressed.add(target)
        live[day] = plan
        truth[day] = Plan()
        if label and label[0] == "cancel":
            cancelled.append(day)
            cancellations[day] = label[1]
            truth[label[1]] = Plan()
            if target == label[1]:
                correct_cancels.append(day)
        elif label:
            truth[day] = Plan((Change(*label[:3], day),), through=label[3] if len(label) == 4 else None)
            if label[2] > day:
                writes.append(day)
                if plan == truth[day]:
                    correct_writes.append(day)
        annotations[day] = truth[day]
        if plan.clarify:
            clarifications.append(day)
        if plan.flag:
            requests.append(day)
            waiting[day] = scope(turn, fields)
        if waiting and b5_review.allow(day, len(service)):
            source = choose(waiting, live, day, active)
            del waiting[source]
            service.append((day, source))
            if imperfect and len(service) % 2 == 0:
                failed.append(source)
            elif source not in suppressed:
                live[source] = annotations[source]
                if source in cancellations:
                    revoked = cancellations[source]
                    suppressed.add(revoked)
                    live[revoked] = Plan()
        current.update(hits(day))
    historical = set().union(*(hits(t) for t in range(1, len(rows) + 1)))
    stats = dict(current=len(current), historical=len(historical), requests=requests, service=service,
                 failed=failed, pending=list(waiting), clarifications=clarifications,
                 scheduled=writes, parsed=correct_writes, cancellations=cancelled, suppressed=correct_cancels)
    return stats, current, historical


def load(directory, hashes):
    for name, digest in hashes.items():
        if sha256((directory / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest() != digest:
            raise ValueError(f"Changed input {name}")
    return json.loads((directory / "histories.json").read_bytes())


def evaluate():
    cases = load(DEST, INPUTS)
    prior = load(baseline.DEST, baseline.INPUTS)
    result = {}
    for name, case in cases.items():
        result[name] = compare(case["fields"], case["rows"])
    for name, rows in prior.items():
        fields = sorted({row[1] for row in rows if len(row) > 1})
        result[name] = compare(fields, rows)
    return result


def compare(fields, rows):
    result = {}
    for imperfect in (False, True):
        modes = result["imperfect" if imperfect else "perfect"] = {}
        traces = {}
        for extended, writer in enumerate(("original", "extended")):
            for active, policy in enumerate(("fifo", "active")):
                key = f"{writer}_{policy}"
                stats, now, past = replay(fields, rows, extended, active, imperfect)
                traces[key] = now, past
                modes[key] = stats
        if len({len(stats["service"]) for stats in modes.values()}) != 1:
            raise ValueError("Unequal review budget")
        for start, end in (("original_fifo", "extended_fifo"), ("original_fifo", "original_active"),
                           ("extended_fifo", "extended_active")):
            before, past = traces[start]
            after, revised = traces[end]
            modes[f"{start}_to_{end}"] = dict(
                current_gains=sorted(after-before), current_losses=sorted(before-after),
                historical_gains=sorted(revised-past), historical_losses=sorted(past-revised))
    return result


if __name__ == "__main__":
    (DEST / "results.json").write_text(json.dumps(evaluate(), indent=2) + "\n", encoding="utf8")
