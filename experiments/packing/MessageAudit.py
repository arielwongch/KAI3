"""A16 evidence retention, companion omission and case-level audit."""
import csv
from collections import defaultdict
from statistics import mean
from experiments.packing.MessagePacking import DEST,ARMS,export,a5,a15


def read(path):
    with path.open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def main():
    groups = defaultdict(dict)
    for r in read(DEST/"cases.csv"):
        cases = groups[r["dataset"],r["mode"]]
        assert r["key"] not in cases
        cases[r["key"]] = r
    for r in read(a15.DEST/"cases.csv"):
        if r["mode"] in ("mixed","combined"):
            arm = "whole" if r["mode"]=="mixed" else "a15"
            row = groups[r["dataset"],arm][r["key"]]
            assert all(row[f]==r[f] for f in ("required","complete","found","tokens","incoming","gained","lost"))
    new = {r["key"] for r in read(a15.DEST/"trace.csv") if r["new_pool"]=="1"}
    assert len(new)==10
    summary,comparisons,resources,changes,trace = [],[],[],[],[]
    for ds in ("LoCoMo","LongMemEval"):
        base = groups[ds,"whole"]
        for mode in ARMS:
            cases = groups[ds,mode]
            assert base.keys()==cases.keys()
            def avg(field):
                return round(mean(float(r[field]) for r in cases.values()),2)
            resources.append(dict(dataset=ds,mode=mode,n=len(cases),mean_incoming=avg("incoming"),
                mean_tokens=avg("tokens"),mean_evicted=avg("evicted"),mean_added=avg("added"),
                mean_messages=avg("messages"),changed_pairs=sum(int(r["new_choices"]) for r in cases.values()),
                scored=sum(int(r["scored"]) for r in cases.values()),mean_scoring_ms=avg("score_ms"),
                mean_replay_ms=avg("replay_ms")))
        for minimum in (1,2):
            keys = [k for k,r in base.items() if int(r["required"])>=minimum]
            def scores(mode):
                return [int(groups[ds,mode][k]["complete"]) for k in keys]
            for mode in ARMS:
                cases = groups[ds,mode]
                def total(field):
                    return sum(int(cases[k][field]) for k in keys)
                current = scores(mode)
                summary.append(dict(dataset=ds,mode=mode,minimum=minimum,n=len(keys),
                    complete=sum(current),found=total("found"),required=total("required"),
                    gained=total("gained"),lost=total("lost"),omitted=total("omitted"),
                    omitted_marks=total("omitted_marks"),new_packed=sum(int(cases[k]["complete"]) for k in keys if k in new),
                    **a5.paired(current,scores("whole"))))
            for mode,ref in (("single","fixed_single"),("adaptive","single"),("adaptive","fixed_single"),
                             ("a15_trim","a15")):
                comparisons.append(dict(dataset=ds,mode=mode,minimum=minimum,reference=ref,
                                        **a5.paired(scores(mode),scores(ref))))
        for k,b in base.items():
            values = {m:groups[ds,m][k]["found"] for m in ARMS}
            if len(set(values.values()))>1:
                changes.append(dict(dataset=ds,key=k,required=b["required"],**values))
            if k in new or k in ("conv-49-10","long-12","conv-47-11","conv-47-15",
                                 "long-19","long-23","long-28","long-29"):
                for mode in ARMS:
                    r = groups[ds,mode][k]
                    trace.append(dict(dataset=ds,key=k,new_pool=int(k in new),mode=mode,
                        **{f:r[f] for f in ("required","found","complete","incoming","evicted","omitted_marks","new_choices")}))
    assert len(trace)==18*len(ARMS)
    for name,rows in zip(("summary","paired","resources","changes","trace"),
                         (summary,comparisons,resources,changes,trace)):
        if rows:
            export(name+".csv",rows)


if __name__=="__main__":
    main()
