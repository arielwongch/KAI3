"""Paired coverage comparisons for the local A6 replay."""
import csv
from collections import defaultdict
from experiments.retrieval.AdaptiveRetrieval import DEST, export, a5


def summarize(rows):
    groups = defaultdict(dict)
    for r in rows:
        groups[r["dataset"],r["arm"]][r["key"]] = r
    totals, decisions = [],[]
    for (dataset,arm),cases in groups.items():
        base = groups[dataset,"pairs3200"]
        assert base.keys()==cases.keys()
        for minimum in (1,2):
            keys = [k for k,r in cases.items() if int(r["required"])>=minimum]
            def scores(name):
                return [int(groups[dataset,name][k]["complete"]) for k in keys]
            actual = scores(arm)
            delta = a5.paired(actual,scores("pairs3200"))
            totals.append(dict(dataset=dataset,arm=arm,minimum_marks=minimum,n=len(keys),
                complete=sum(actual),found=sum(int(cases[k]["found"]) for k in keys),
                changed=sum(int(cases[k]["changed"]) for k in keys),
                mean_tokens=round(sum(int(cases[k]["tokens"]) for k in keys)/len(keys),1),**delta))
        if not arm.endswith("_gate"):
            continue
        small = groups[dataset,arm.replace("_gate","_400")]
        for reason in sorted({r["reason"] for r in cases.values()}):
            selected = [k for k,r in cases.items() if r["reason"]==reason]
            keys = [k for k in selected if cases[k]["complete"]!=""]
            delta = a5.paired([int(small[k]["complete"]) for k in keys],
                              [int(base[k]["complete"]) for k in keys])
            decisions.append(dict(dataset=dataset,arm=arm,reason=reason,total=len(selected),
                annotated=len(keys),accepted=sum(int(cases[k]["changed"]) for k in selected),
                proposal_wins=delta["wins"],proposal_losses=delta["losses"]))
    return totals,decisions


if __name__=="__main__":
    with (DEST/"cases.csv").open(encoding="utf8") as f:
        summary, decisions = summarize(csv.DictReader(f))
    export("summary.csv",summary)
    export("decisions.csv",decisions)
