"""B4. Paired replay after freezing proposals and review requests without labels."""
from collections import Counter
import csv
from experiments.FrozenSources import historical_source
from hashlib import sha256
import json
from pathlib import Path
from random import Random
from statistics import mean

from experiments.fact_memory import UpdateAudit as b3
from experiments.fact_memory import WriteVerification as policy
from experiments.fact_memory.FactUpdates import read, extract
from experiments.fact_memory.PersonalWiki import Turn, Change

PROTOCOL = b3.OUT.parent / "b4/protocol.md"
DEST = b3.OUT.parents[1] / "2026-12-28/b4"
MODES = ("guarded", "proposals", "verified", "bounded_oracle", "all_flags_oracle")
FIELDS = ("parcel alias", "study group", "desk label", "courier code")
OTHER = "ticket prefix"


def stream(f, v):
    rows = []

    def emit(text, *events, role="user"):
        day = len(rows)+1
        rows.append((Turn(day, role, text), [(kind, Change(field, name, start or day, day))
                                           for kind, field, name, start in events]))

    emit(f"My {f} is Quartz.", ("set",f,"Quartz",0))
    emit("My ticket prefix is Amber.", ("set",OTHER,"Amber",0))
    emit(f"I never asked you to remove my {f}.")
    emit(f"Your note says my {f} is Ember.")
    emit(f"Is my {f} still Quartz?", role="assistant")
    emit([f"Update! My {f} is now Nectar.", f"Since day 4 my {f} became Nectar.",
          f"My {f} has changed to Nectar.", f"I switched my {f} to Nectar."][v],
         ("set",f,"Nectar",4 if v == 1 else 0))
    emit([f"Typo: my {f} should read Glacier.", f"Correction, my {f} should be Glacier from day 4.",
          f"Please amend my {f} to Glacier.", f"I gave you the wrong {f}. It was Glacier."][v],
         ("correction",f,"Glacier",4 if v == 1 else 0))
    emit(f"Suppose my {f} was Winter.")
    emit(f"My {f} is gone?", role="assistant")
    emit(f"If I move, cancel my {f}.")
    emit([f"I don't use my {f} any more.", f"Please take my {f} off file.",
          f"Erase the old entry for my {f}.", f"My {f} has lapsed."][v], ("withdrawal",f,None,0))
    emit(f"My {f} is now Saffron, my ticket prefix is Kite.",
         ("set",f,"Saffron",0), ("set",OTHER,"Kite",0))
    emit(f"Please don't delete my {f}.")
    emit(f"My {f} should be Lilac if my transfer goes through.")
    emit([f"Sorry! My {f} is Nova.", f"The replacement for my {f} is Nova.",
          f"I meant my {f} should say Nova.", f"Fix my {f}: Nova."][v], ("correction",f,"Nova",0))
    emit(f"My {f} is not Ash.")
    emit(f"Maybe I'll drop my {f}.")
    emit(f"My ticket prefix is Azure.", ("set",OTHER,"Azure",0))
    emit([f"Cancel my {f}.", f"My {f} has expired.", f"Please erase my {f}.",
          f"I've retired my {f}."][v], ("withdrawal",f,None,0))
    emit(f"Keep my ticket prefix as it is.")
    return rows


def prepare(fields, turns):
    plans, used = [], 0
    for t in turns:
        result = policy.decide(t, fields)
        bounded = policy.allow_review(result.review, t.day, used)
        used += int(bounded)
        plans.append(dict(turn=t, reason=result.reason, flagged=result.review, selected=bounded,
                          guarded=tuple(extract(t, fields, "guarded")), proposals=result.proposals,
                          verified=result.accepted))
    return plans


def source_ok(c, t):
    return (t.role == "user" and c.source == t.day and 1 <= c.effective <= t.day
            and c.field.lower() in t.text.lower() and
            (c.value is None or c.value.lower() in t.text.lower()))


def show(changes):
    return json.dumps([vars(c) for c in changes], separators=(",",":"))


def score(plans, events, fields, mode, chosen, audit=None):
    stats, journal, history = Counter(), [], []
    for p,(t,writes) in zip(plans,events,strict=True):
        assert p["turn"] == t
        truth = [c for _,c in writes]
        auto = list(p["verified"])
        reviewed = t.day in chosen
        actual = truth if reviewed else list(p.get(mode,auto))
        assert all(source_ok(c,t) for c in truth)
        stats["turns"] += 1
        stats["flags"] += p["flagged"]
        stats["reviewed"] += reviewed
        stats["fixed_turns"] += reviewed and truth != auto
        stats["flag_errors"] += p["flagged"] and truth != auto
        stats["error_turns"] += truth != auto
        stats["written"] += len(actual)
        stats["span_ok"] += sum(source_ok(c,t) for c in actual)
        stats["exact"] += sum((Counter(actual)&Counter(truth)).values())
        stats["expected"] += len(truth)
        stats["negative_n"] += not truth
        stats["false_turns"] += not truth and bool(actual)
        revoked = {c.field for c in truth if c.value is None}
        for c in actual:
            if c.value is None and c.field not in revoked:
                stats["false_removals"] += 1
                prior = read(journal,c.field,t.day,t.day)
                stats["erased"] += prior is not None and prior.value is not None
            journal.append(c)
        history.extend(truth)
        for kind,c in writes:
            stats[kind+"_n"] += 1
            stats[kind+"_hit"] += c in actual
        failed = []
        for field in fields:
            ref = max((c for c in reversed(history) if c.field == field),key=lambda x:x.order,default=None)
            got = read(journal,field,t.day,t.day)
            stats["reads"] += 1
            stats["supported"] += ref == got
            if field in revoked and got and got.value is not None:
                stats["stale"] += 1
            if ref != got:
                failed.append(field)
        if audit is not None:
            audit.append(dict(day=t.day,role=t.role,text=t.text,flag=int(p["flagged"]),reason=p["reason"],
                              reviewed=int(reviewed),expected=show(truth),actual=show(actual),
                              errors="|".join(failed)))
    return stats


def save(name, rows):
    with (DEST/name).open("w",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def fixtures():
    for f in FIELDS:
        for v in range(4):
            yield "new",f"{f}-{v}",[f,OTHER],stream(f,v)
    for family,key,fields,events in b3.fixtures():
        if family=="new":
            yield "B3",key,fields,events


def main():
    freeze = dict(historical_source(p) for p in (Path(__file__),Path(policy.__file__),Path(b3.__file__),Path(__file__).with_name("FactUpdates.py"),
               Path(__file__).with_name("PersonalWiki.py"),PROTOCOL))
    DEST.mkdir(parents=True, exist_ok=True)
    frozen = DEST/"freeze.json"
    if frozen.exists():
        assert json.loads(frozen.read_text())==freeze
    else:
        frozen.write_text(json.dumps(freeze,indent=2)+"\n",encoding="utf8")
    rows, cases, trials = [], [], []
    for group in ("new","B3"):
        totals = {m:Counter() for m in MODES}
        randoms = [Counter() for _ in range(32)]
        for label,key,fields,events in fixtures():
            if label != group:
                continue
            plans = prepare(fields,[t for t,_ in events])
            limited = {p["turn"].day for p in plans if p["selected"]}
            flagged = {p["turn"].day for p in plans if p["flagged"]}
            assert limited <= flagged
            for mode in MODES:
                selected = {"bounded_oracle":limited, "all_flags_oracle":flagged}.get(mode,set())
                records = []
                totals[mode].update(score(plans, events, fields, mode, selected, records))
                if label=="new":
                    cases.extend(dict(history=key,mode=mode,**r) for r in records)
            eligible = [t.day for t,_ in events if t.role=="user" and any(f in t.text.lower() for f in fields)]
            for i,total in enumerate(randoms):
                chosen = set(Random(f"B4:{key}:{i}").sample(eligible,len(limited)))
                total.update(score(plans,events,fields,"verified",chosen))
        if group=="B3":
            assert totals["guarded"]["supported"] == 536
        keys = ("turns","expected","written","span_ok","exact","negative_n","false_turns",
                "correction_n","correction_hit","withdrawal_n","withdrawal_hit","false_removals",
                "erased","stale","reads","supported","flags","flag_errors","error_turns","reviewed","fixed_turns")
        for mode,t in totals.items():
            rows.append(dict(group=group,mode=mode,**{k:t[k] for k in keys}))
        for i, t in enumerate(randoms):
            assert t["reviewed"] == totals["bounded_oracle"]["reviewed"]
            trials.append(dict(group=group, seed=i, **{k:t[k] for k in keys}))
        rows.append(dict(group=group,mode="random_oracle_mean",
                         **{k:round(mean(t[k] for t in randoms),3) for k in keys}))
    save("summary.csv",rows)
    save("cases.csv",cases)
    save("random.csv",trials)
    for r in rows:
        print(r["group"],r["mode"],r["supported"],r["stale"],r["reviewed"])


if __name__ == "__main__":
    main()
