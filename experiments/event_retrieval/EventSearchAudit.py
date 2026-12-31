"""C5 offline audit. Annotated messages enter only once all packs are fixed."""
import csv
from functools import lru_cache
from hashlib import sha256
from time import perf_counter

from experiments.event_retrieval import EventSearch as policy
from experiments.event_retrieval.CalendarAudit import C3, DEST as C4, GROUPS, archive, d1, lm, read, transfer

DEST = C4.parent/"c5"


def export(name, rows):
    with (DEST/name).open("w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def evaluate(job, tok, manifest):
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
    start = perf_counter()
    full = search(query)
    full_ms = (perf_counter()-start)*1000
    start = perf_counter()
    sides = policy.split(query)
    left, right, scores = [], [], (0.,0.)
    if sides:
        docs = [set(archive.terms(" ".join(map(archive.clean,pairs[j])))) for j in head]
        scores = tuple(policy.coverage(side, docs) for side in sides)
        left, right = map(search, sides)
    orders, chosen = policy.orders(full, left, right, scores, cost, remaining)
    extra_ms = (perf_counter()-start)*1000
    results = {}
    for mode in policy.MODES:
        selected = original.copy() if mode=="single" else d1.fill(head,orders[mode],tail,cost,d1.CAP)
        while True:
            packed, text = d1.render(pairs,selected)
            size = tok.count(text)
            if size <= d1.CAP:
                break
            assert mode != "single" and len(selected) > len(head)
            selected.pop()
        assert prefix <= set(packed) and len(packed)==len(set(packed))
        if mode == "single":
            assert packed == base["ids"] and size == base["tokens"]
        results[mode] = set(packed), size, selected
    gold = archive.marked_ids(sample)
    assert gold
    baseline = results["always"][0]
    rows, gaps = [], []
    for mode, (present,size,selected) in results.items():
        enabled = mode in ("weak","both","reserve")
        rows.append(dict(key=key,group=sample["question_type"], mode=mode,
                         required=len(gold),found=len(present&gold), complete=int(gold<=present),
                         changed=int(present!=baseline), gained=len((present-baseline)&gold),
                         lost=len((baseline-present)&gold), tokens=size,
                         split=int(enabled and bool(sides)), active=int(enabled and bool(left and right)),
                         reserve=int(mode=="reserve" and bool(chosen)),
                         retained=int(mode=="reserve" and bool(chosen) and set(chosen)<=set(selected)),
                         left_score=round(scores[0],4),right_score=round(scores[1],4),
                         calls=int(mode!="single")+2*int(enabled and bool(sides)),
                         full_ms=round(full_ms if mode!="single" else 0,3),
                         extra_ms=round(extra_ms if enabled else 0,3),
                         remaining=remaining, prefix=" ".join(map(str,head)),
                         packed=" ".join(map(str,sorted(selected)))))
    for j,p in enumerate(pairs):
        for e in p:
            turn = e.metadata["dialogue_id"]
            if turn not in gold-baseline:
                continue
            def rank(order):
                return order.index(j)+1 if j in order else ""
            gaps.append(dict(key=key,group=sample["question_type"],pair=j,split=int(bool(sides)),
                             lexical=rank(full),left=rank(left),right=rank(right),
                             proposed=rank(orders["reserve"]),cost=cost(j),remaining=remaining,
                             **{m:int(turn in results[m][0]) for m in policy.MODES[2:]}))
    assert len(gaps)==len(gold-baseline)
    return rows,gaps


def summarize(rows):
    for group in ("all",*GROUPS):
        batch = [r for r in rows if group in ("all",r["group"])]
        baseline = [r["complete"] for r in batch if r["mode"]=="always"]
        for mode in policy.MODES:
            selected = [r for r in batch if r["mode"]==mode]
            scores = [r["complete"] for r in selected]
            counts = {k:sum(r[k] for r in selected) for k in
                      ("complete","found","required","changed","gained","lost","tokens",
                       "split","active","reserve","retained","calls","full_ms","extra_ms")}
            for k in ("full_ms","extra_ms"):
                counts[k] = round(counts[k],3)
            yield dict(group=group,mode=mode,n=len(selected),**counts,**archive.paired(scores,baseline))


def main():
    tok = archive.get_provider_tokenizer()
    manifest = read(C3/"cohort.json")
    assert manifest["source"] == sha256((archive.lp.DATA/"longmemeval_s_cleaned.json").read_bytes()).hexdigest()
    with (C4/"cases.csv").open(encoding="utf8") as f:
        prior = {(r["key"],r["mode"]):r for r in csv.DictReader(f) if r["mode"] in ("single","always")}
    rows, gaps = [], []
    for job in transfer():
        batch, missing = evaluate(job,tok,manifest)
        for r in batch[:2]:
            ref = prior.pop((r["key"],r["mode"]))
            assert all(str(r[k])==ref[k] for k in ("required","found","complete","tokens","group"))
        rows.extend(batch)
        gaps.extend(missing)
    assert not prior and len(rows)==180
    with (C4/"gaps.csv").open(encoding="utf8") as f:
        assert [(r["key"],int(r["pair"]),r["lexical"]) for r in csv.DictReader(f)] == [
            (r["key"],r["pair"],str(r["lexical"])) for r in gaps]
    export("cases.csv", rows)
    export("gaps.csv", gaps)
    export("summary.csv", list(summarize(rows)))
    print("Verified", len(rows), "contexts and",len(gaps),"missing turns")


if __name__=="__main__":
    main()
