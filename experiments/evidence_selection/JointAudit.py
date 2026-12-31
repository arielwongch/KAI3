"""Paired offline comparisons and regression checks for A11."""
import csv
from collections import defaultdict
from experiments.evidence_selection.JointSelection import a5,a10,ARMS,DEST,export


def read(path):
    with path.open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def main():
    groups = defaultdict(dict)
    for r in read(DEST/"cases.csv"):
        cases = groups[r["dataset"],r["mode"]]
        assert r["key"] not in cases
        cases[r["key"]] = r
    trace,summary,paired,shifts = [],[],[],[]
    for r in read(a10.DEST/"cases.csv"):
        ds,key,mode = r["dataset"],r["key"],r["mode"]
        if (ds,mode) not in groups:
            continue
        check = groups[ds,mode][key]
        assert all(check[k]==r[k] for k in ("tokens","found","required","complete","gained","lost"))
        if mode!="complement":
            continue
        joint = groups[ds,"joint"][key]
        focus = r["diagnosis"]=="fits_2" or (ds=="LongMemEval" and
            groups[ds,"pairs3200"][key]["complete"]=="0" and r["complete"]=="1")
        if focus:
            trace.append(dict(dataset=ds,key=key,needed=joint["needed_in_pool"],
                              rank_before_penalty=joint["target_rank"],eligible=joint["eligible"],
                              **{m:groups[ds,m][key]["chosen"] for m in ("complement",*ARMS)},
                              joint_complete=joint["complete"]))
        if joint["found"]!=r["found"] or joint["complete"]!=r["complete"]:
            shifts.append(dict(dataset=ds,key=key,required=r["required"],diagnosis=r["diagnosis"],
                               **{m:groups[ds,m][key]["found"] for m in ("pairs3200","complement",*ARMS)}))
    assert len(trace)==7
    for ds in ("LoCoMo","LongMemEval"):
        base = groups[ds,"pairs3200"]
        for minimum in (1,2):
            keys = [k for k,r in base.items() if int(r["required"])>=minimum]
            def scores(mode):
                return [int(groups[ds,mode][k]["complete"]) for k in keys]
            for mode in ("pairs3200","pairs6000","single","complement",*ARMS):
                cases = groups[ds,mode]
                def total(field):
                    return sum(int(cases[k][field]) for k in keys)
                actual = scores(mode)
                summary.append(dict(dataset=ds,mode=mode,minimum=minimum,n=len(keys),complete=sum(actual),
                    found=total("found"),required=total("required"),gained=total("gained"),lost=total("lost"),
                    zero=sum(cases[k]["added"]=="0" for k in keys),
                    two=sum(cases[k]["added"]=="2" for k in keys),lead_kept=total("lead_kept"),
                    mean_tokens=round(total("tokens")/len(keys),1),**a5.paired(actual,scores("pairs3200"))))
                if mode!="joint":
                    paired.append(dict(dataset=ds,minimum=minimum,reference=mode,
                                       **a5.paired(scores("joint"),actual)))
    for name,rows in zip(("summary","paired","trace","changes"),(summary,paired,trace,shifts)):
        if rows:
            export(name+".csv",rows)


if __name__=="__main__":
    main()
