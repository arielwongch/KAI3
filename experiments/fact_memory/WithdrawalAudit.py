"""B5. Synthetic paired stress, no generation, no live reviewer."""
import csv
from collections import Counter
from experiments.FrozenSources import historical_source
from hashlib import sha256
import json
from pathlib import Path
import sys
from experiments.fact_memory import VerificationAudit as b4
from experiments.fact_memory import WithdrawalReview as policy
from experiments.fact_memory.PersonalWiki import Change, Turn

DEST = b4.DEST.parent / "b5"
FIELDS = ("studio pass", "radio handle", "library key", "travel badge")
OTHER = "box name"


def stream(f, variant, noisy):
    rows = []
    def emit(text, kind=None, value=None, field=f, role="user"):
        day = len(rows)+1
        rows.append((Turn(day, role, text.format(x=f)),
                     [(kind, Change(field,value,day,day))] if kind else []))

    emit("My {x} is Pine.", "set", "Pine")
    emit("My box name is Silver.", "set", "Silver", OTHER)
    emit("My {x} print came off." if noisy else "My {x} looks fine.")
    emit("I fixed a photo of my {x}." if noisy else "I took a photo of my {x}.")
    emit("Don't remove my {x}.")
    emit(["Revise my {x} to Dune.", "Please replace my {x} with Dune.",
          "My {x} should read Dune.", "I got my {x} wrong. Use Dune."][variant], "correction", "Dune")
    emit("I might retire my {x} tomorrow.")
    emit("My {x} has expired.", role="assistant")
    emit("The printer stopped near my {x}." if noisy else "The printer is near my {x}.")
    emit(["I’ve discontinued my {x}.", "My {x} has been revoked.",
          "My {x} is out of use.", "I've parted ways with my {x}."][variant], "withdrawal")
    emit("Who said my {x} is Blue?")
    emit("My {x} is now Walnut.", "set", "Walnut")
    emit("My {x} had the wrong font." if noisy else "My {x} has a small font.")
    emit("If I switch teams, clear my {x}.")
    emit(["The correct value for my {x} is Frost.", "Please amend my {x} to Frost.",
          "Replace the entry for my {x} with Frost.", "My {x} should say Frost."][variant],
         "correction","Frost")
    emit("Someone asked if my {x} was cancelled.")
    emit("I took a day off to collect my {x}." if noisy else "I collected my {x}.")
    emit("I'm considering giving up my {x}.")
    emit(["My {x} is no longer in use.", "Please clear my {x} from your notes.",
          "My {x} has been retired.", "My {x} is no more."][variant], "withdrawal")
    emit("My box name is now Birch.", "set","Birch",OTHER)
    emit("My {x} is back to Stone.", "set", "Stone")
    emit("Do not erase my {x}.")
    emit("Fix the border around my {x}." if noisy else "The border surrounds my {x}.")
    emit("Keep my {x} as it is.")
    return rows


def fixtures():
    for noisy in (False, True):
        for field in FIELDS:
            for v in range(4):
                yield "noise" if noisy else "clean", f"{field}-{v}", [field, OTHER], stream(field,v,noisy)


def freeze():
    paths = [Path(__file__),Path(policy.__file__), DEST/"protocol.md",
             *(Path(__file__).with_name(p+".py") for p in
               ("PersonalWiki","FactUpdates","WriteVerification","VerificationAudit"))]
    hashes = dict(historical_source(p) for p in paths)
    hashes["fixtures"] = sha256(repr(list(fixtures())).encode()).hexdigest()
    path = DEST / "freeze.json"
    if path.exists():
        assert json.loads(path.read_text()) == hashes
    elif "--freeze" in sys.argv:
        path.write_text(json.dumps(hashes,indent=2)+"\n",encoding="utf8")
    else:
        raise RuntimeError("Freeze before scoring")


def plan(fields, turns, mode):
    used = 0
    plans = []
    for turn in turns:
        prior = b4.policy.decide(turn, fields)
        candidate = policy.decide(turn,fields)
        writes = prior.accepted if mode=="b4" else candidate.writes
        flag = prior.review if mode in ("b4","old_flags") else candidate.flag
        selected = flag and policy.allow(turn.day,used)
        used += int(selected)
        plans.append(dict(turn=turn,verified=writes,flagged=flag,selected=selected,
                          reason=prior.reason if mode in ("b4","old_flags") else candidate.reason))
    return plans


def save(name, rows):
    with (DEST/name).open("w",encoding="utf8",newline="") as f:
        w = csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    freeze()
    if "--freeze" in sys.argv:
        return
    cases,summary = [],[]
    for group in ("clean","noise","B4"):
        inputs = list(fixtures()) if group!="B4" else list(b4.fixtures())
        for mode in ("b4","old_flags","b5"):
            auto, oracle = Counter(), Counter()
            for label,key,fields,events in inputs:
                if label != ("new" if group=="B4" else group):
                    continue
                plans = plan(fields,[t for t,_ in events],mode)
                chosen = {p["turn"].day for p in plans if p["selected"]}
                records = []
                stats = b4.score(plans, events, fields,"verified", set(),records)
                perfect = b4.score(plans,events,fields,"bounded_oracle",chosen)
                assert stats["written"]==stats["span_ok"]
                assert len(chosen) <= (len(events)+7)//8
                for r,p in zip(records,plans,strict=True):
                    r.pop("reviewed")
                    cases.append(dict(group=group,mode=mode,history=key,queued=int(p["selected"]),**r))
                auto.update(stats)
                oracle.update(perfect)
            assert auto["turns"] == (320 if group=="B4" else 384)
            assert auto["reads"] == 2*auto["turns"]
            row = dict(group=group,mode=mode,turns=auto["turns"],writes=auto["written"],
                       exact=auto["exact"],corrections=auto["correction_hit"],
                       withdrawals=auto["withdrawal_hit"],erased=auto["erased"],
                       stale=auto["stale"],supported=auto["supported"],errors=auto["error_turns"],
                       flags=auto["flags"],flag_errors=auto["flag_errors"],
                       queued=oracle["reviewed"],queue_errors=oracle["fixed_turns"],
                       oracle_supported=oracle["supported"],oracle_stale=oracle["stale"])
            if mode=="old_flags":
                control = row
            if mode=="b5":
                assert all(control[k]==row[k] for k in ("writes","supported","stale","erased","errors"))
            if mode=="b4" and group=="B4":
                assert row["supported"]==544 and row["stale"]==12
            print(row)
            summary.append(row)
    save("cases.csv",cases)
    save("summary.csv",summary)


if __name__=="__main__":
    main()
