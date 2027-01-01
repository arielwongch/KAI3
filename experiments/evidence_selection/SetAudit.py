"""Audit A13 matched controls, ordering sensitivity, and case-level regressions."""
from collections import defaultdict
from statistics import mean
from experiments.evidence_selection.SetShortlist import read,export
from experiments.evidence_selection.SetSelection import ARMS,DEST,a5,a11,ce


def main():
    groups = defaultdict(dict)
    short = {r["key"]:r for r in read(DEST/"shortlists.csv")}
    for r in read(DEST/"cases.csv"):
        cases = groups[r["dataset"],r["mode"]]
        assert r["key"] not in cases
        assert short[r["key"]]["retained"]==r["eligible"]
        cases[r["key"]] = r
    for r in read(ce.DEST/"cases.csv"):
        mode = "full_rank" if r["mode"]=="rank" else r["mode"]
        if mode in ("full_rank","pairs3200","pairs6000"):
            row = groups[r["dataset"],mode][r["key"]]
            assert all(row[f]==r[f] for f in ("tokens","required","complete","found","gained","lost"))
    summary,paired,trace,resources,changes = [],[],[],[],[]
    for ds in ("LoCoMo","LongMemEval"):
        base = groups[ds,"pairs3200"]
        def get(mode,key):
            return groups[ds,mode][key]
        changed = [k for k in base if get("forward",k)["chosen"]!=get("reverse",k)["chosen"]]
        resources.append(dict(dataset=ds,n=len(base),doubles=sum(int(r["doubles"]) for r in base.values()),
            clipped=sum(int(r["clipped"]) for r in base.values()),
            order_changed=len(changed),changed_marked=sum(bool(base[k]["complete"]) for k in changed),
            changed_complete=sum(get("forward",k)["complete"]!=get("reverse",k)["complete"] for k in changed),
            mean_encode_ms=round(mean(float(r["encode_ms"]) for r in base.values()),2),
            mean_select_ms=round(mean(float(r["selection_ms"]) for r in base.values()),2)))
        for minimum in (1,2):
            keys = [k for k in base if int(base[k]["required"])>=minimum]
            def scores(mode):
                return [int(get(mode,k)["complete"]) for k in keys]
            for mode in ("pairs3200","pairs6000","full_rank",*ARMS):
                actual = scores(mode)
                def total(f):
                    return sum(int(get(mode,k)[f]) for k in keys)
                summary.append(dict(dataset=ds,mode=mode,minimum=minimum,n=len(keys),complete=sum(actual),
                    found=total("found"),required=total("required"),gained=total("gained"),lost=total("lost"),
                    two=sum(get(mode,k)["added"]=="2" for k in keys),
                    mean_tokens=round(total("tokens")/len(keys),1),**a5.paired(actual,scores("pairs3200"))))
            for mode,ref in (("independent","full_rank"),("mean","independent"),("mean","full_rank"),
                             ("mean","pairs6000"),("forward","reverse"),("direct","absolute")):
                paired.append(dict(dataset=ds,minimum=minimum,mode=mode,reference=ref,
                    different_selections=sum(get(mode,k)["chosen"]!=get(ref,k)["chosen"] for k in keys),
                    **a5.paired(scores(mode),scores(ref))))
        for k in base:
            values = {m:get(m,k)["found"] for m in ("full_rank",*ARMS)}
            if len(set(values.values()))>1:
                changes.append(dict(dataset=ds,key=k,required=base[k]["required"],baseline=base[k]["found"],**values))
    for case in read(a11.DEST/"trace.csv"):
        ds,k = case["dataset"],case["key"]
        for mode in ("full_rank",*ARMS):
            r = groups[ds,mode][k]
            trace.append(dict(dataset=ds,key=k,mode=mode,needed=case["needed"],retained=r["eligible"],
                target_rank=r["target_rank"],chosen=r["chosen"],found=r["found"],complete=r["complete"]))
    assert len(trace)==49
    for name,rows in zip(("summary","paired","trace","resources","changes"),
                         (summary,paired,trace,resources,changes)):
        if rows:
            export(name+".csv",rows)


if __name__=="__main__":
    main()
