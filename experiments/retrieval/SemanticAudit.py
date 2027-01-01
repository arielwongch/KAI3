"""Compare A8 matched cohorts and separate retrieval, ordering and eviction losses."""
from collections import defaultdict
import csv
from experiments.retrieval.SemanticRetrieval import a5, DEST, export


def summarize(rows):
    groups = defaultdict(dict)
    for r in rows:
        cases = groups[r["dataset"],r["mode"]]
        assert r["key"] not in cases
        cases[r["key"]] = r
    summary,selection,paired = [],[],[]
    for (dataset,mode),cases in groups.items():
        base = groups[dataset,"pairs3200"]
        assert cases.keys()==base.keys()
        for minimum in (1,2):
            keys = [k for k in cases if int(base[k]["required"])>=minimum]
            def scores(arm):
                return [int(groups[dataset,arm][k]["complete"]) for k in keys]
            def total(field):
                return sum(int(cases[k][field]) for k in keys)
            actual = scores(mode)
            summary.append(dict(dataset=dataset,mode=mode,minimum=minimum,n=len(keys),
                complete=sum(actual),found=total("found"),required=total("required"),
                gained=total("gained"),lost=total("lost"),mean_tokens=round(total("tokens")/len(keys),1),
                **a5.paired(actual,scores("pairs3200"))))
            if mode.startswith("semantic"):
                for ref in ("lexical","neighbors","rrf","pairs6000","semantic8"):
                    if mode!=ref:
                        paired.append(dict(dataset=dataset,mode=mode,minimum=minimum,reference=ref,
                                           **a5.paired(actual,scores(ref))))
        if mode.startswith("pairs"):
            continue
        misses = [r for k,r in cases.items() if base[k]["complete"]=="0"]
        def count(field):
            return sum(int(r[field]) for r in misses)
        selection.append(dict(dataset=dataset,mode=mode,misses=len(misses),
                    pool=count("pool_hit"),shortlist=count("shortlist_hit"),first=count("first_hit"),
                    feasible=count("feasible_hit"),chosen=count("chosen_hit"),complete=count("complete"),
                    lost_prior_mark=sum(int(r["chosen_hit"]) and int(r["lost"])>0 for r in misses)))
    return summary,selection,paired


if __name__=="__main__":
    with (DEST/"cases.csv").open(encoding="utf8") as f:
        results = summarize(csv.DictReader(f))
    for name,rows in zip(("summary","selection","paired"),results):
        export(name+".csv",rows)
