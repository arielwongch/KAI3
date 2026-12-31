"""A18 offline annotated evidence ceiling on the frozen A17 cohort."""
import csv
from itertools import combinations
from functools import lru_cache
from experiments.transfer.TransferContexts import OUT,DEST as SOURCE,cohort,lm,lp,a5,mp,render
from experiments.transfer.TransferAnswers import requests_for

DEST = SOURCE.parents[1]/"2026-12-26"/"evidence-ceiling"


def export(name,rows):
    with (DEST/name).open("w",newline="",encoding="utf8") as f:
        w = csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def best(missing,pool,cost,slots,owner=None,budget=800):
    """Maximize marked additions, then minimize cost. Only marked turns can help."""
    for n in range(min(slots,len(missing&pool)),-1,-1):
        choices = []
        for included in combinations(sorted(missing&pool),n):
            if owner is not None and len({owner[i] for i in included})!=n:
                continue
            size = sum(cost(i) for i in included)
            if size<=budget:
                choices.append((size,included))
        if choices:
            return set(min(choices)[1])
    raise ValueError("Invalid budget")


def witness(entries,original,protect,add,tok,cap=3200):
    """Find a concrete chronological context by removing fewest unprotected pairs."""
    droppable = [j for j,p in enumerate(original) if not p&protect]
    for n in range(len(droppable)+1):
        for omit in combinations(droppable,n):
            keep = set(add)
            for j,p in enumerate(original):
                if j not in omit:
                    keep.update(p)
            ids = [mp.ident(e) for e in entries if mp.ident(e) in keep]
            count = tok.count("\n\n".join(e.text for e in entries if mp.ident(e) in keep))
            if count<=cap and tok.count(render(entries,ids))<=cap:
                assert protect<=keep and set(ids)==keep
                return ids,count
    return None


def analyze(case,ctx,audit,tok):
    key = case["question_id"]
    entries = list(lm.history_entries(case))
    pairs = a5.group(entries,"session_index")
    owner = {mp.ident(e):j for j,p in enumerate(pairs) for e in p}
    position = {mp.ident(e):i for i,e in enumerate(entries)}
    lookup = {mp.ident(e):e for e in entries}
    rows = ctx["rows"]
    prior = set(rows["pairs3200"]["ids"])
    retained = set(rows["single"]["ids"])
    units = [{mp.ident(e) for e in p} for p in pairs]
    original = [s for s in units if s&prior]
    assert set.union(*original)==prior
    pool = set().union(*(units[i] for i in ctx["pool"]))
    assert not prior&pool and retained<=prior|pool
    gold = a5.marked_ids(case)
    assert gold and gold<=lookup.keys()
    missing = gold-prior
    protect = gold&prior
    cost = lru_cache(None)(lambda i:tok.count(lookup[i].text)+1)
    selected = retained-prior
    assert len(selected)<=2 and sum(map(cost,selected))==rows["single"]["incoming"]<=800
    assert len(retained&gold)==int(audit["found"])
    flags = dict(key=key,kind=case["question_type"],correct=int(audit["correct"]),
                 required=len(gold),prior=len(protect),found=len(retained&gold),
                 outside=len(missing-pool),unselected=len((missing&pool)-selected),
                 evicted=len(protect-retained),needed=len(missing),needed_tokens=sum(map(cost,missing)))
    plans = {"protect":selected}
    for n in (2,3):
        plans[f"pair{n}"] = best(missing,pool,cost,n,owner)
        plans[f"oracle{n}"] = best(missing,pool,cost,n)
    plans["all_pool"] = best(missing,pool,cost,len(missing))
    plans["all_history3"] = best(missing,set(lookup),cost,3)
    results = []
    cache = {}
    for mode,added in plans.items():
        label = frozenset(added)
        if label not in cache:
            cache[label] = witness(entries,original,protect,added,tok)
        context = cache[label]
        if context is None:
            raise ValueError(f"{key} {mode}: loose bound, no packing witness")
        ids,count = context
        assert len(set(ids)&gold)==len(protect)+len(added&gold)
        assert mode=="all_history3" or added<=pool
        results.append(dict(key=key,mode=mode,found=len(set(ids)&gold),complete=int(gold<=set(ids)),
            incoming=sum(map(cost,added)),tokens=count,
            added_positions=" ".join(map(str,sorted(position[k] for k in added))),
            context_positions=" ".join(str(position[k]) for k in ids)))
    return flags,results


def main():
    cases,manifest = cohort()
    assert manifest==lp.read(OUT/"manifest.json")==lp.read(SOURCE/"cohort.json")
    DEST.mkdir(parents=True,exist_ok=True)
    with (SOURCE/"questions.csv").open(encoding="utf8") as f:
        audit = {r["key"]:r for r in csv.DictReader(f) if r["mode"]=="single"}
    tok = a5.get_provider_tokenizer()
    flags,proofs = [],[]
    for i,case in enumerate(cases):
        ctx = lp.read(OUT/f"context-{i:02d}.json")
        jobs = requests_for(case,ctx,manifest,tok)
        key = case["question_id"]
        r = audit[key]
        assert r["identity"] in jobs and "single" in jobs[r["identity"]]["arms"]
        result = lp.read(OUT/f"qa-{r['identity']}.json")
        assert int(r["correct"])==result["judgment"]["correct"] and result["prediction"]==r["prediction"]
        if "_abs" in key:
            continue
        entry,rows = analyze(case,ctx,r,tok)
        proofs.extend(rows)
        for row in rows:
            entry[row["mode"]] = row["found"]
        flags.append(entry)
    assert len(flags)==42 and sum(1-r["correct"] for r in flags)==8
    stats = []
    for group,batch in (("answerable",flags),("errors",[r for r in flags if not r["correct"]]),
                        ("multiple",[r for r in flags if r["required"]>1])):
        for mode in ("prior","found","protect","pair2","pair3","oracle2","oracle3","all_pool","all_history3"):
            stats.append(dict(group=group,mode=mode,n=len(batch),
                complete=sum(r[mode]==r["required"] for r in batch),
                marks=sum(r[mode] for r in batch),total=sum(r["required"] for r in batch)))
    export("summary.csv",stats)
    export("cases.csv",flags)
    export("errors.csv",[r for r in flags if not r["correct"]])
    export("witnesses.csv",proofs)


if __name__=="__main__":
    main()
