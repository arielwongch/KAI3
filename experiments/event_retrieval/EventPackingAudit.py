"""C6 offline audit. Annotated messages enter only once all packs are fixed."""
import csv
from functools import lru_cache
from hashlib import sha256

from experiments.event_retrieval import EventPacking as policy
from experiments.event_retrieval.CalendarAudit import C3, DEST as C4, GROUPS, archive, d1, lm, read, transfer

C5 = C4.parent/"c5"
DEST = C4.parents[1]/"2026-12-29/c6"


def export(name, rows):
    with (DEST/name).open("w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def evaluate(job, tok, manifest, policy=policy):
    key, pairs, ranking, base, sample, _, _ = job
    assert base["identity"] == lm.sha([manifest, key, tok.identity])
    ids = set(base["ids"])
    assert sorted(ranking) == list(range(len(pairs)))
    original = [j for j in ranking if pairs[j][0].metadata["dialogue_id"] in ids]

    @lru_cache(None)
    def cost(j):
        return tok.count(d1.render(pairs, [j])[1])+1

    head, used = [], 0
    for j in original:
        if used + cost(j) > d1.FIRST + 1:
            break
        used += cost(j)
        head.append(j)
    while head and tok.count(d1.render(pairs, head)[1]) > d1.FIRST:
        head.pop()
    remaining = d1.CAP + 1 - sum(cost(j) for j in head)
    tail = original[len(head):]
    prefix = set(d1.render(pairs,head)[0])

    def search(query):
        return [j for j in archive.search(pairs, head, query, "lexical", "session_index") if j not in head]

    query = sample["question"]
    full = search(query)

    @lru_cache(None)
    def words(j):
        return set(archive.terms(" ".join(map(archive.clean,pairs[j]))))

    orders, choices, visible, missing, added = policy.orders(
        query, full, [words(j) for j in head], words, cost, remaining, search)
    assert orders["always"] == full
    assert set(orders["pack"]) == set(full)
    results = {}
    for mode in policy.MODES:
        selected = d1.fill(head,orders[mode],tail,cost,d1.CAP)
        while True:
            packed, text = d1.render(pairs,selected)
            size = tok.count(text)
            if size <= d1.CAP:
                break
            assert len(selected) > len(head)
            selected.pop()
        assert prefix <= set(packed) and len(packed)==len(set(packed))
        results[mode] = set(packed), size, selected
    gold = archive.marked_ids(sample)
    assert gold
    baseline = results["always"][0]
    rows = []
    for mode, (present,size,selected) in results.items():
        chosen = choices[mode]
        targeted = mode=="target" and missing is not None
        rows.append(dict(key=key, group=sample["question_type"], mode=mode,
                         required=len(gold), found=len(present&gold), complete=int(gold<=present),
                         changed=int(present!=baseline), gained=len((present-baseline)&gold),
                         lost=len((baseline-present)&gold), tokens=size, calls=1+int(targeted),
                         split=int(bool(visible)), chosen=int(bool(chosen)),
                         retained=int(bool(chosen) and set(chosen)<=set(selected)),
                         visible=" ".join(str(round(s,4)) for s in visible),
                         query_side=("left","right")[missing] if targeted else "",
                         added=" ".join(map(str,added)) if targeted else "",
                         promoted=" ".join(map(str,chosen)), remaining=remaining,
                         top6=" ".join(map(str,full[:6])), prefix=" ".join(map(str,head)),
                         packed=" ".join(map(str,sorted(selected)))))
    # Post-replay diagnosis only. These values never feed the policy.
    diagnostic = []
    if visible:
        from experiments.event_retrieval.EventSearch import split, coverage
        left,right = split(query)
        for j in full[:6]+added:
            diagnostic.append(dict(key=key, pair=j, source="full" if j in full[:6] else "extra",
                                   cost=cost(j), remaining=remaining,
                                   left=round(coverage(left,[words(j)]),4),
                                   right=round(coverage(right,[words(j)]),4),
                                   marked=len(gold & set(d1.render(pairs,[j])[0]))))
    return rows, diagnostic


def summarize(rows):
    for group in ("all",*GROUPS):
        batch = [r for r in rows if group in ("all",r["group"])]
        for mode, control in (("always","always"),("pack","always"),("target","always"),("target","pack")):
            selected = [r for r in batch if r["mode"]==mode]
            ref = {r["key"]:r for r in batch if r["mode"]==control}
            counts = {k:sum(r[k] for r in selected) for k in
                      ("complete","found","required","tokens","split","chosen","retained","calls")}
            changes = sum(r["packed"]!=ref[r["key"]]["packed"] for r in selected)
            paired = archive.paired([r["complete"] for r in selected],
                                    [ref[r["key"]]["complete"] for r in selected])
            yield dict(group=group,mode=mode,control=control,n=len(selected),changed=changes,**counts,**paired)


def main():
    tok = archive.get_provider_tokenizer()
    manifest = read(C3/"cohort.json")
    assert manifest["source"] == sha256((archive.lp.DATA/"longmemeval_s_cleaned.json").read_bytes()).hexdigest()
    with (C5/"cases.csv").open(encoding="utf8") as f:
        prior = {r["key"]:r for r in csv.DictReader(f) if r["mode"]=="always"}
    rows, candidates = [], []
    for job in transfer():
        batch, details = evaluate(job,tok,manifest)
        candidates.extend(details)
        control = batch[0]
        ref = prior.pop(control["key"])
        assert all(str(control[k])==ref[k] for k in
                   ("required","found","complete","tokens","group","packed","prefix","remaining"))
        rows.extend(batch)
    assert not prior and len(rows)==108
    export("cases.csv", rows)
    export("summary.csv", list(summarize(rows)))
    export("candidates.csv", candidates)
    print("Verified",len(rows),"contexts")


if __name__=="__main__":
    main()
