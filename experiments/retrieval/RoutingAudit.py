"""Paired A9 comparisons with A8 consistency checks and a retrospective ceiling."""
from collections import defaultdict
import csv
from experiments.retrieval.QueryRouting import a8,a5,DEST,export,ROUTES,POLICIES


def read_rows(path):
    with path.open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def main():
    groups = defaultdict(dict)
    for r in read_rows(DEST/"cases.csv"):
        assert r["key"] not in groups[r["dataset"],r["mode"]]
        groups[r["dataset"],r["mode"]][r["key"]] = r
    for r in read_rows(a8.DEST/"cases.csv"):
        if r["mode"]=="semantic8":
            continue
        new = groups[r["dataset"],r["mode"]][r["key"]]
        assert all(new[k]==r[k] for k in ("tokens","required","found","complete","gained","lost"))
    totals,decisions,prior,comparisons = [],[],[],[]
    for dataset in ("LoCoMo","LongMemEval"):
        base = groups[dataset,"pairs3200"]
        for minimum in (1,2):
            keys = [k for k,r in base.items() if int(r["required"])>=minimum]
            def scores(arm):
                if arm=="oracle":
                    return list(map(max,zip(*(scores(m) for m in ("pairs3200",*ROUTES)))))
                return [int(groups[dataset,arm][k]["complete"]) for k in keys]
            for mode in ("pairs3200","pairs6000","rrf",*ROUTES,*POLICIES,"oracle"):
                actual = scores(mode)
                totals.append(dict(dataset=dataset,mode=mode,minimum=minimum,n=len(keys),
                                   complete=sum(actual),**a5.paired(actual,scores("pairs3200"))))
                if mode=="adaptive":
                    for ref in ("rrf",*ROUTES,"exact","intent","pairs6000"):
                        comparisons.append(dict(dataset=dataset,minimum=minimum,reference=ref,
                                                **a5.paired(actual,scores(ref))))
        for policy in POLICIES:
            cases = groups[dataset,policy]
            for reason in sorted({r["reason"] for r in cases.values()}):
                batch = [k for k,r in cases.items() if r["reason"]==reason]
                marked = [k for k in batch if base[k]["complete"]!=""]
                delta = a5.paired([int(cases[k]["complete"]) for k in marked],
                                  [int(base[k]["complete"]) for k in marked])
                decisions.append(dict(dataset=dataset,policy=policy,reason=reason,total=len(batch),
                                      marked=len(marked),**delta))
        for k,b in base.items():
            if b["complete"]=="0" and any(groups[dataset,m][k]["complete"]=="1" for m in ROUTES):
                r = groups[dataset,"adaptive"][k]
                prior.append(dict(dataset=dataset,key=k,route=r["route"],reason=r["reason"],
                                  **{m:groups[dataset,m][k]["complete"] for m in (*ROUTES,*POLICIES)}))
    for name,rows in zip(("summary","decisions","recoveries","paired"),(totals,decisions,prior,comparisons)):
        export(name+".csv",rows)


if __name__=="__main__":
    main()
