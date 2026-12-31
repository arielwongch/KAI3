"""A15 matched outcomes, vote diagnostics and regression cases."""
import csv
from collections import defaultdict
from experiments.retrieval.SourceAware import DEST,ARMS,a14,a5,export


def read(path):
    with path.open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def main():
    groups = defaultdict(dict)
    for row in read(DEST/"cases.csv"):
        batch = groups[row["dataset"],row["mode"]]
        assert row["key"] not in batch
        batch[row["key"]] = row
    old = {}
    for r in read(a14.DEST/"cases.csv"):
        if r["mode"]=="original":
            old[r["key"]] = r
        if r["mode"]=="mixed":
            row = groups[r["dataset"],"mixed"][r["key"]]
            assert all(row[f]==r[f] for f in ("found","required","complete","missing","tokens",
                                              "pool_complete","discovered","gained","lost"))
    summary,trace,changes,votes = [],[],[],[]
    candidates = read(DEST/"candidates.csv")
    for ds in ("LoCoMo","LongMemEval"):
        base = groups[ds,"mixed"]
        new = {k for k,r in base.items() if r["pool_complete"]=="1" and old[k]["pool_complete"]=="0"}
        assert len(new)==(9 if ds=="LoCoMo" else 1)
        for minimum in (1,2):
            keys = [k for k,r in base.items() if int(r["required"])>=minimum]
            def scores(cases):
                return [int(cases[k]["complete"]) for k in keys]
            for m in ARMS:
                batch = groups[ds,m]
                assert batch.keys()==base.keys()
                def total(field):
                    return sum(int(batch[k][field]) for k in keys)
                actual = scores(batch)
                summary.append(dict(dataset=ds,mode=m,minimum=minimum,n=len(keys),complete=sum(actual),
                    found=total("found"),required=total("required"),gained=total("gained"),lost=total("lost"),
                    changed=total("changed"),two=sum(batch[k]["added"]=="2" for k in keys),
                    newly_complete=sum(int(batch[k]["complete"]) for k in keys if k in new),
                    mean_tokens=round(total("tokens")/len(keys),1),**a5.paired(actual,scores(base))))
        for k,b in base.items():
            if k in new or k in ("conv-47-11","conv-47-15","long-19","long-23","long-28","long-29"):
                for m in ARMS:
                    r = groups[ds,m][k]
                    trace.append(dict(dataset=ds,key=k,mode=m,new_pool=int(k in new),
                        **{f:r[f] for f in ("required","found","complete","needed_in_pool","chosen")}))
            marks = {m:groups[ds,m][k]["found"] for m in ARMS}
            if len(set(marks.values()))>1:
                changes.append(dict(dataset=ds,key=k,required=b["required"],**marks))
        for limit in (0,5):
            for v in (1,2,3):
                subset = [r for r in candidates if r["dataset"]==ds and int(r["votes"])==v
                          and (not limit or int(r["rank"])<=limit)]
                count = sum(int(r["useful"]) for r in subset)
                votes.append(dict(dataset=ds,rank_range="top5" if limit else "all",votes=v,
                                  n=len(subset),useful=count,
                                  percent=round(100*count/len(subset),2) if subset else ""))
    assert len(trace)==16*len(ARMS)
    for name,rows in zip(("summary","trace","changes","votes"),(summary,trace,changes,votes)):
        if rows:
            export(name+".csv",rows)


if __name__=="__main__":
    main()
