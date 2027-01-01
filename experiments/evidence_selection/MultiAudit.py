"""A10 paired checks. Separate opportunity, selection and displacement."""
from collections import Counter,defaultdict
import csv
from experiments.evidence_selection.MultiEvidence import DEST,ARMS,a9,a5,export


def read(path):
    with path.open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def main():
    groups = defaultdict(dict)
    for r in read(DEST/"cases.csv"):
        batch = groups[r["dataset"],r["mode"]]
        assert r["key"] not in batch
        batch[r["key"]] = r
    for r in read(a9.DEST/"cases.csv"):
        if r["mode"] in ("pairs3200","pairs6000","adaptive"):
            check = groups[r["dataset"],r["mode"]][r["key"]]
            assert all(check[k]==r[k] for k in ("found","complete","required","gained","lost","tokens"))
    for r in read(a9.DEST/"discovery.csv"):
        assert groups["LoCoMo","single"][r["key"]]["discovered"]==r["expanded"]
    summary,changes,opportunities,comparisons = [],[],[],[]
    for ds in ("LoCoMo","LongMemEval"):
        base = groups[ds,"pairs3200"]
        single = groups[ds,"single"]
        for minimum in (1,2):
            keys = [k for k,r in base.items() if int(r["required"])>=minimum]
            def scores(arm):
                return [int(groups[ds,arm][k]["complete"]) for k in keys]
            for mode in ("pairs3200","pairs6000","adaptive",*ARMS):
                cases = groups[ds,mode]
                def total(field):
                    return sum(int(cases[k][field] or 0) for k in keys)
                current = scores(mode)
                summary.append(dict(dataset=ds,mode=mode,minimum=minimum,n=len(keys),
                    complete=sum(current),found=total("found"),required=total("required"),
                    gained=total("gained"),lost=total("lost"),two=sum(cases[k]["added"]=="2" for k in keys),
                    mean_tokens=round(total("tokens")/len(keys),1),**a5.paired(current,scores("pairs3200"))))
                if mode in ("next","complement"):
                    for ref in ("single","adaptive","pairs6000","next"):
                        if mode==ref:
                            continue
                        comparisons.append(dict(dataset=ds,mode=mode,minimum=minimum,reference=ref,
                            **a5.paired(current,scores(ref))))
        for reason,n in Counter(r["diagnosis"] for r in base.values() if r["complete"]=="0").items():
            keys = [k for k,r in base.items() if r["diagnosis"]==reason]
            opportunities.append(dict(dataset=ds,diagnosis=reason,n=n,
                **{a:sum(int(groups[ds,a][k]["complete"]) for k in keys) for a in ARMS}))
        for k,r in base.items():
            if not r["required"] or r["complete"]=="":
                continue
            arms = ("pairs3200","adaptive",*ARMS)
            if len({groups[ds,m][k]["found"] for m in arms})>1:
                changes.append(dict(dataset=ds,key=k,required=r["required"],diagnosis=r["diagnosis"],
                    **{a:groups[ds,a][k]["found"] for a in arms}))
    for name,rows in zip(("summary","changes","opportunities","paired"),
                         (summary,changes,opportunities,comparisons)):
        export(name+".csv",rows)


if __name__=="__main__":
    main()
