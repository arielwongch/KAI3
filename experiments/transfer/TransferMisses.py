"""A17 retrospective evidence localization. No model or API calls."""
from experiments.transfer.TransferContexts import OUT,DEST,lp,lm,cohort,a5
from experiments.transfer.TransferAudit import export
import csv


def main():
    cases,manifest = cohort()
    assert lp.read(OUT/"manifest.json")==manifest
    with (DEST/"questions.csv").open(encoding="utf8") as f:
        audit = {(r["key"],r["mode"]):r for r in csv.DictReader(f)}
    rows = []
    for n,case in enumerate(cases):
        key = case["question_id"]
        if "_abs" in key:
            continue
        ctx = lp.read(OUT/f"context-{n:02d}.json")
        entries = list(lm.history_entries(case))
        pairs = a5.group(entries,"session_index")
        prior = set(ctx["rows"]["pairs3200"]["ids"])
        ids = lambda j:{e.metadata["dialogue_id"] for e in pairs[j]}
        pool = set().union(*(ids(j) for j in ctx["pool"]))
        assert not prior & pool
        gold = a5.marked_ids(case)
        for mode in ("whole","first","overlap","single","adaptive"):
            result = audit[key,mode]
            if result["correct"]=="1":
                continue
            r = ctx["rows"][mode]
            selected = set().union(*(ids(j) for j in r["added"]))
            final = set(r["ids"])
            assert final<=prior|selected and selected<=pool
            counts = dict(absent=len(gold-prior-pool),unselected=len((gold&pool)-selected),
                          companion=len((gold&selected)-final),evicted=len((gold&prior)-final))
            assert sum(counts.values())==len(gold-final)
            rows.append(dict(key=key,mode=mode,kind=case["question_type"],marks=len(gold),
                             found=len(gold&final),**counts))
    export("failure-locations.csv",rows)


if __name__=="__main__":
    main()
