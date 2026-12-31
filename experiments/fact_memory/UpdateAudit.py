"""Frozen B3 test stream and exact source-aware scoring. No model or network access."""
from collections import Counter
import csv
from experiments.FrozenSources import historical_source
from hashlib import sha256
import json
from pathlib import Path
from experiments.fact_memory import WikiAudit as older
from experiments.fact_memory.PersonalWiki import Turn, Change
from experiments.fact_memory import FactUpdates as policy

OUT = older.OUT.parent / "b3"
FIELDS = ["parking pass", "locker code", "library card", "membership number"]
ALT = "access badge"


def timeline(field, v):
    events = []

    def emit(text, *writes, role="user"):
        n = len(events) + 1
        events.append((Turn(n, role, text), [
            (kind, Change(f, value, day or n, n)) for kind, f, value, day in writes]))

    f = field
    emit(f"My {f} is Atlas.", ("set",f,"Atlas",None))
    emit("My access badge is Lark.", ("set",ALT,"Lark",None))
    emit(f"My {f} is not Birch.")
    emit(f"Maybe my {f} is Cedar.")
    emit(f"My {f} is Cloud?", role="assistant")
    emit([f"My {f} became Drift on day 4.", f"I now use {f}: Drift since day 4.",
          f"Starting day 4 my {f} is Drift!", f"I've had Drift as my {f} since day 4."][v],
         ("set",f,"Drift",4))
    emit([f"To clarify, on day 4 my {f} was Elm.", f"I meant {f} was Elm as of day 4.",
          f"Correction: my {f} should be Elm since day 4.", f"The day 4 entry for my {f} should say Elm."][v],
         ("correction",f,"Elm",4))
    emit(f"If my {f} is Maple, let me know.")
    emit(f"Sam says my {f} is Fog.")
    emit([f"My {f} is Fir and my access badge is Plum.", f"I changed my {f} to Fir. My access badge is Plum.",
          f"Update: my access badge is Plum; my {f} is now Fir.", f"My {f} is Fir, my access badge is Plum."][v],
         *( [("set",ALT,"Plum",None),("set",f,"Fir",None)] if v == 2
            else [("set",f,"Fir",None),("set",ALT,"Plum",None)] ))
    emit(f"My {f} is gone?")
    emit(f"Don't forget my {f}.")
    emit(f"On day 18 my {f} is Future.")
    emit([f"Please drop my {f}.", f"I no longer have a {f}.", f"My {f} is no longer valid.",
          f"Please strike my {f} off the list."][v], ("withdrawal",f,None,None))
    emit(f"My {f} is Stone.", role="assistant")
    emit([f"My {f} is back to Atlas!", f"My {f} is Atlas.", f"I switched my {f} to Atlas.",
          f"I'm using Atlas again for my {f}."][v], ("reversal",f,"Atlas",None))
    emit(f"My {f} is Oak. Actually, my {f} is Pine.", ("set",f,"Oak",None),
         ("correction",f,"Pine",None))
    emit(f"I wish my {f} was Pinecone.")
    emit(f"My {f} is not available yet.")
    emit([f"I gave up my {f}.", f"My {f} was withdrawn.", f"Remove my {f} and forget my access badge.",
          f"I don't have my {f} anymore."][v], ("withdrawal",f,None,None),
         *([("withdrawal",ALT,None,None)] if v == 2 else []))
    return events


def fixtures():
    for field in FIELDS:
        for v in range(4):
            yield "new", f"{field}-{v}", [field, ALT], timeline(field,v)
    for field, names in older.FIELDS.items():
        for v in range(4):
            turns, writes = older.stream(field,v,names.split())
            events = [(t, [("b2",writes[t.day])] if t.day in writes else []) for t in turns]
            yield "regression", f"{field}-{v}", [field,"travel route"], events


def evaluate(mode, family, key, fields, events):
    journal, truth, stats = [], [], Counter()
    examples = []
    for t, writes in events:
        got = policy.extract(t, fields, mode)
        assert all(c.source == t.day and c.effective <= t.day for c in got)
        expected = [c for _, c in writes]
        remaining = Counter(got)
        for kind, c in writes:
            stats[kind+"_n"] += 1
            stats["writes"] += 1
            if remaining[c]:
                stats["exact"] += 1
                stats[kind+"_hit"] += 1
                remaining[c] -= 1
        stats["extras"] += sum(remaining.values())
        stats["negative_n"] += not writes
        stats["false_turns"] += bool(got) and not writes
        stats["multi_n"] += len(writes)>1
        stats["multi_hit"] += len(writes)>1 and expected == got
        journal.extend(got)
        truth.extend(expected)
        errors = []
        for field in fields:
            # Independent reference read for the latest observation.
            candidates = [c for c in truth if c.field == field]
            ref = sorted(candidates,key=lambda c:c.order)[-1] if candidates else None
            out = policy.read(journal, field, t.day, t.day)
            stats["probes"] += 1
            stats["supported"] += ref == out
            stats["value"] += (ref.value if ref else None) == (out.value if out else None)
            if ref != out:
                errors.append(field)
            if ref and ref.value is None and ref.source == t.day:
                stats["withdrawn"] += 1
                stats["stale"] += out is not None and out.value is not None
        if family == "new":
            def show(changes):
                return json.dumps([vars(c) for c in changes], separators=(",",":"))
            examples.append(dict(history=key,mode=mode,day=t.day,role=t.role,text=t.text,
                                 kinds=" ".join(k for k,_ in writes),expected=show(expected),
                                 emitted=show(got),failed_fields="|".join(errors)))
    return stats, examples


def save(name, rows):
    with (OUT/name).open("w",encoding="utf8",newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    freeze = dict(historical_source(p) for p in (Path(policy.__file__),Path(__file__),OUT/"protocol.md",Path(older.__file__),
               Path(older.__file__).parent/"PersonalWiki.py"))
    frozen = OUT / "freeze.json"
    if frozen.exists():
        assert json.loads(frozen.read_text()) == freeze
    else:
        frozen.write_text(json.dumps(freeze,indent=2)+"\n",encoding="utf8")
    summary, cases = [], []
    for family in ("new","regression"):
        for mode in policy.MODES:
            stats = Counter()
            for label, key, fields, events in fixtures():
                if label != family:
                    continue
                measures, examples = evaluate(mode, label, key, fields, events)
                stats.update(measures)
                cases.extend(examples)
            print(family, mode, dict(stats))
            if mode == "b2" and family == "regression":
                assert (stats["exact"],stats["writes"]) == (384,472)
            summary.append(dict(family=family,mode=mode,**stats))
    keys = list(dict.fromkeys(k for row in summary for k in row))
    save("summary.csv",[{k:r.get(k,0) for k in keys} for r in summary])
    save("cases.csv",cases)


if __name__ == "__main__":
    main()
