"""A12 paired outcomes, regression trace, and cost accounting."""
import csv
from collections import defaultdict
from statistics import mean,median
from experiments.ranking.LearnedRelevance import a5,a11,DEST,ARMS,export


def read(path):
    with path.open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def main():
    groups = defaultdict(dict)
    for r in read(DEST/"cases.csv"):
        cases = groups[r["dataset"],r["mode"]]
        assert r["key"] not in cases
        cases[r["key"]] = r
    for r in read(a11.DEST/"cases.csv"):
        mode = "lexical" if r["mode"]=="joint" else r["mode"]
        if (r["dataset"],mode) in groups:
            row = groups[r["dataset"],mode][r["key"]]
            assert all(row[k]==r[k] for k in ("found","required","complete","tokens","gained","lost"))
    summary,paired,trace,changes,resources,ranks = [],[],[],[],[],[]
    for case in read(a11.DEST/"trace.csv"):
        ds,key = case["dataset"],case["key"]
        for arm in ARMS:
            r = groups[ds,arm][key]
            if arm=="lexical":
                assert r["target_rank"]==case["rank_before_penalty"]
            trace.append(dict(dataset=ds,key=key,arm=arm,needed=case["needed"],
                target_rank=r["target_rank"],eligible=r["eligible"],chosen=r["chosen"],
                complete=r["complete"]))
    assert len(trace)==28
    for ds in ("LoCoMo","LongMemEval"):
        base = groups[ds,"pairs3200"]
        resources.append(dict(dataset=ds,n=len(base),
            candidates=sum(int(r["pool"]) for r in base.values()),
            chunks=sum(int(r["chunks"]) for r in base.values()),
            mean_encode_ms=round(mean(float(r["encode_ms"]) for r in base.values()),2),
            mean_select_ms=round(mean(float(r["selection_ms"]) for r in base.values()),2)))
        for k,b in base.items():
            values = {arm:groups[ds,arm][k]["found"] for arm in ARMS}
            if len(set(values.values()))>1:
                changes.append(dict(dataset=ds,key=k,required=b["required"],baseline=b["found"],**values))
        for minimum in (1,2):
            keys = [k for k,r in base.items() if int(r["required"])>=minimum]
            def scores(mode):
                return [int(groups[ds,mode][k]["complete"]) for k in keys]
            for arm in ("pairs3200","pairs6000","complement",*ARMS):
                cases = groups[ds,arm]
                def total(field):
                    return sum(int(cases[k][field]) for k in keys)
                actual = scores(arm)
                summary.append(dict(dataset=ds,mode=arm,minimum=minimum,n=len(keys),complete=sum(actual),
                    found=total("found"),required=total("required"),gained=total("gained"),lost=total("lost"),
                    zero=sum(cases[k]["added"]=="0" for k in keys),
                    two=sum(cases[k]["added"]=="2" for k in keys),
                    mean_tokens=round(total("tokens")/len(keys),1),**a5.paired(actual,scores("pairs3200"))))
                if arm in ARMS:
                    for ref in ("lexical","complement","pairs6000","encoder"):
                        if arm!=ref:
                            paired.append(dict(dataset=ds,minimum=minimum,arm=arm,reference=ref,
                                               **a5.paired(actual,scores(ref))))
                    if minimum==1:
                        misses = [cases[k] for k in keys if base[k]["complete"]=="0"]
                        eligible = [int(r["target_rank"]) for r in misses if r["target_rank"]]
                        ranks.append(dict(dataset=ds,arm=arm,misses=len(misses),eligible=len(eligible),
                            median_target_rank=median(eligible),top_1=eligible.count(1),
                            top_10=sum(x<=10 for x in eligible),
                            any_mark_selected=sum(int(r["gained"])>0 for r in misses),
                            complete=sum(int(r["complete"]) for r in misses)))
    for name,rows in zip(("summary","paired","trace","changes","resources","ranks"),
                         (summary,paired,trace,changes,resources,ranks)):
        if rows:
            export(name+".csv",rows)


if __name__=="__main__":
    main()
