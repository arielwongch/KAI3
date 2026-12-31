"""Paired A7 outcomes and diagnostics of previously recovered evidence."""
from collections import defaultdict
import csv
from experiments.retrieval.VariableBudget import DEST, export, a5, a6


def read_csv(path):
    with path.open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def main():
    groups = defaultdict(dict)
    for row in read_csv(DEST/"cases.csv"):
        groups[row["dataset"],row["arm"]][row["key"]] = row
    totals = []
    for (dataset,arm),cases in groups.items():
        mode,_,policy = arm.partition("_")
        for minimum in (1,2):
            keys = [k for k,r in cases.items() if int(r["required"])>=minimum]
            def scores(label):
                return [int(groups[dataset,label][k]["complete"]) for k in keys]
            def total(field):
                return sum(int(cases[k][field] or 0) for k in keys)
            actual = scores(arm)
            controls = ["pairs3200"]
            if policy=="single800":
                controls += [mode+"_gate",mode+"_single400",mode+"_protected800","pairs6000"]
            for ref in controls:
                totals.append(dict(dataset=dataset,arm=arm,reference=ref,minimum_marks=minimum,
                              n=len(keys),complete=sum(actual),found=total("found"),changed=total("changed"),
                              over400=sum(int(cases[k]["size"] or 0)>400 for k in keys),
                              mean_tokens=round(total("tokens")/len(keys),1),
                              **a5.paired(actual,scores(ref))))
    export("summary.csv",totals)
    hits = read_csv(DEST/"missing-pairs.csv")
    funnel = []
    for dataset in ("LoCoMo","LongMemEval"):
        baseline = groups[dataset,"pairs3200"]
        misses = {k for k,r in baseline.items() if r["complete"]=="0"}
        for mode in a6.MODES:
            batch = [r for r in hits if r["mode"]==mode and r["key"] in misses]
            def count(rows):
                return len({r["key"] for r in rows})
            feasible = [r for r in batch if r["reason"] not in ("oversize","protected")]
            eligible = [r for r in feasible if r["reason"]!="no_linked_gain"]
            chosen = [r for r in eligible if r["selected"]=="1"]
            recovered = [r for r in chosen if groups[dataset,mode+"_single800"][r["key"]]["complete"]=="1"]
            funnel.append(dict(dataset=dataset,mode=mode,misses=len(misses),any_missing_pair=count(batch),
                               fits=count(feasible),eligible=count(eligible),chosen=count(chosen),
                               complete=count(recovered)))
    export("selection.csv",funnel)
    checks = []
    for case in read_csv(a6.DEST/"rescued-pairs.csv"):
        key = case["key"]
        dataset = "LongMemEval" if key.startswith("long") else "LoCoMo"
        mode = case["arm"].split("_")[0]
        match = [r for r in hits if r["key"]==key and r["mode"]==mode and r["size"]==case["pair_cost"]]
        assert len(match)<=1
        row = groups[dataset,mode+"_single800"][key]
        checks.append(dict(key=key,mode=mode,cost=case["pair_cost"],
                           rank=match[0]["rank"] if match else "",
                           eligibility=match[0]["reason"] if match else "outside_shortlist",
                           chosen_rank=row["rank"],complete=row["complete"],
                           protected_only=groups[dataset,mode+"_protected800"][key]["complete"]))
    export("prior-wins.csv",checks)


if __name__=="__main__":
    main()
