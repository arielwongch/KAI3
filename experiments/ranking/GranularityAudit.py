"""A14 equal-budget discovery audit and resource accounting."""
from collections import defaultdict
import csv
from statistics import mean
from experiments.ranking.GranularityEval import DEST,export,MODES,gi,a5,a10,ce


def read(path):
    with path.open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def summarize(base,cases):
    keys = [k for k,r in base.items() if r["complete"]!=""]
    misses = [k for k in keys if int(base[k]["missing"])]
    incomplete = [k for k in misses if not int(base[k]["pool_complete"])]
    new = [k for k in incomplete if int(cases[k]["pool_complete"])]
    dropped = [k for k in misses if int(base[k]["pool_complete"]) and not int(cases[k]["pool_complete"])]
    def total(field,subset=keys):
        return sum(int(cases[k][field]) for k in subset)
    def values(batch):
        return [int(batch[k]["complete"]) for k in keys]
    return dict(n=len(keys),misses=len(misses),original_incomplete=len(incomplete),
        any_hit=sum(int(cases[k]["discovered"])>0 for k in misses),full_pool=total("pool_complete"),
        newly_full=len(new),dropped_full=len(dropped),newly_packed=total("complete",new),
        fits=total("fits"),selected=total("all_selected"),rescued=total("complete",misses),
        broken=len(keys)-len(misses)-total("complete")+total("complete",misses),
        complete=total("complete"),found=total("found"),required=total("required"),
        mean_pool=round(total("pool")/len(keys),2),mean_overlap=round(total("overlap")/len(keys),2),
        **a5.paired(values(cases),values(base)))


def main():
    groups = defaultdict(dict)
    for r in read(DEST/"cases.csv"):
        cases = groups[r["dataset"],r["mode"]]
        assert r["key"] not in cases
        cases[r["key"]] = r
    for r in read(ce.DEST/"cases.csv"):
        if r["mode"]=="rank":
            check = groups[r["dataset"],"original"][r["key"]]
            assert all(check[k]==r[k] for k in ("required","complete","tokens","found","gained","lost"))
    checks = {}
    for r in read(a10.DEST/"cases.csv"):
        if r["mode"]=="single":
            o = groups[r["dataset"],"original"][r["key"]]
            assert o["discovered"]==r["discovered"] and o["pool"]==r["pool"]
            checks[r["key"]] = r["diagnosis"]
    summary,resources,transitions,history_rows,trace = [],[],[],[],[]
    for ds in ("LoCoMo","LongMemEval"):
        base = groups[ds,"original"]
        histories,lookups = {},[]
        for k,r in base.items():
            index = a5.read(gi.CACHE/(k+".json"))
            histories.setdefault(index["history"],index["stats"])
            lookups.append(index["lookup_s"])
            if checks[k]=="fits_2" or k in ("long-19","long-23","long-28","long-29"):
                for m in MODES:
                    row = groups[ds,m][k]
                    trace.append(dict(dataset=ds,key=k,mode=m,**{f:row[f] for f in
                        ("missing","discovered","all_selected","found","required","complete")}))
        for k,stats in histories.items():
            history_rows.append(dict(dataset=ds,history=k,**stats))
        def sum_stat(name):
            return sum(r[name] for r in histories.values())
        resources.append(dict(dataset=ds,histories=len(histories),questions=len(base),
            turns=sum_stat("turns"),sessions=sum_stat("sessions"),truncated=sum_stat("truncated"),
            turn_bytes=sum_stat("turn_bytes"),session_bytes=sum_stat("session_bytes"),
            text_bytes=sum_stat("text_bytes"),build_s=round(sum_stat("build_s"),2),
            mean_lookup_ms=round(1000*mean(lookups),2),extra_pairs=sum(int(r["extra"]) for r in base.values()),
            extra_scoring_s=round(sum(float(r["extra_seconds"]) for r in base.values()),2)))
        for mode in MODES:
            cases = groups[ds,mode]
            assert cases.keys()==base.keys()
            for minimum in (1,2):
                subset = {k:r for k,r in base.items() if int(r["required"])>=minimum}
                summary.append(dict(dataset=ds,mode=mode,minimum=minimum,**summarize(subset,cases)))
            for k,r in cases.items():
                b = base[k]
                if r["complete"]!=b["complete"] or r["pool_complete"]!=b["pool_complete"]:
                    transitions.append(dict(dataset=ds,key=k,mode=mode,diagnosis=checks[k],
                        pool_before=b["pool_complete"],pool_after=r["pool_complete"],
                        complete_before=b["complete"],complete_after=r["complete"]))
    assert len(trace)==35
    for name,rows in zip(("summary","resources","transitions","histories","trace"),
                         (summary,resources,transitions,history_rows,trace)):
        export(name+".csv",rows)


if __name__=="__main__":
    main()
