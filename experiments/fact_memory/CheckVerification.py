"""B4 artifact verification and post-hoc ambiguous-keyword stress test."""
import csv
import json
from experiments.fact_memory.VerificationAudit import DEST, fixtures, prepare, score, save
from experiments.fact_memory.PersonalWiki import Turn


def verify():
    with (DEST/"cases.csv").open(encoding="utf8") as f:
        rows=list(csv.DictReader(f))
    with (DEST/"summary.csv").open(encoding="utf8") as f:
        summaries={r["mode"]:r for r in csv.DictReader(f) if r["group"]=="new"}
    assert len(rows)==1600
    refs = {(r["history"],r["day"]):r for r in rows if r["mode"]=="verified"}
    for mode in ("guarded","proposals","verified","bounded_oracle","all_flags_oracle"):
        stats=dict(stale=0,erased=0,reviewed=0,supported=0)
        for key in sorted({r["history"] for r in rows}):
            fields=(key.rsplit("-",1)[0],"ticket prefix")
            data=[r for r in rows if r["history"]==key and r["mode"]==mode]
            assert len(data)==20
            pred,truth={},{}
            for day,r in enumerate(data,1):
                assert int(r["day"])==day
                expected=json.loads(r["expected"])
                emitted=json.loads(r["actual"])
                withdrawn={c["field"] for c in expected if c["value"] is None}
                for records,state in ((expected,truth),(emitted,pred)):
                    for c in records:
                        f=c["field"]
                        assert f in fields and c["source"]==day and c["effective"]<=day
                        assert r["role"]=="user" and f in r["text"].lower()
                        if c["value"] is not None:
                            assert c["value"].lower() in r["text"].lower()
                        old=state.get(f)
                        if state is pred and c["value"] is None and f not in withdrawn and old and old["value"] is not None:
                            stats["erased"]+=1
                        if not old or old["effective"]<=c["effective"]:
                            state[f]=c
                stats["reviewed"]+=int(r["reviewed"])
                if mode.endswith("_oracle"):
                    assert r["actual"]==(r["expected"] if int(r["reviewed"]) else refs[key,r["day"]]["actual"])
                stats["supported"]+=sum(pred.get(f)==truth.get(f) for f in fields)
                stats["stale"]+=sum(pred.get(f,{}).get("value") is not None for f in withdrawn)
        assert all(v==int(summaries[mode][k]) for k,v in stats.items())
    print("Independently replayed",len(rows),"decisions")


def stress():
    # Explicitly exploratory. Preserve real changes and dates while making two
    # otherwise negative user turns mention a signal word without requesting an edit.
    from collections import Counter
    totals = {m:Counter() for m in ("verified","bounded_oracle","all_flags_oracle")}
    for group,key,fields,events in fixtures():
        if group!="new":
            continue
        field=fields[0]
        for i,text in ((3,f"My {field} sign fell off."),(4,f"Remind me to fix the cover on my {field}.")):
            assert not events[i-1][1]
            events[i-1]=(Turn(i,"user",text),[])
        plans=prepare(fields,[t for t,_ in events])
        for mode,t in totals.items():
            selected={p["turn"].day for p in plans if p["selected"]} if mode=="bounded_oracle" else (
                {p["turn"].day for p in plans if p["flagged"]} if mode=="all_flags_oracle" else set())
            t.update(score(plans,events,fields,mode,selected))
    rows=[dict(mode=m,**{k:t[k] for k in ("turns","flags","flag_errors","reviewed","fixed_turns","reads",
                                               "supported","stale","erased")}) for m,t in totals.items()]
    save("stress.csv",rows)
    print(rows)


if __name__=="__main__":
    verify()
    stress()
