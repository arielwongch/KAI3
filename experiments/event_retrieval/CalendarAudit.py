"""C4. Replay cached C3 ranks. Gold annotations enter only after packing."""
from collections import Counter
import csv
from hashlib import sha256
from functools import lru_cache
from time import perf_counter

from experiments.event_retrieval import CalendarSearch as policy
from experiments.event_retrieval.LinkTransfer import DEST as C3, GROUPS, lm, read
from experiments.reader.LookupInputs import transfer, archive, d1

DEST = C3.parents[1] / "2026-12-28/c4"


def export(name, rows):
    with (DEST / name).open("w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def evaluate(job, tok, manifest):
    key, pairs, ranking, base, sample, _, _ = job
    assert base["identity"] == lm.sha([manifest, key, tok.identity])
    assert sorted(ranking) == list(range(len(pairs)))
    ids = set(base["ids"])
    original = [j for j in ranking if pairs[j][0].metadata["dialogue_id"] in ids]
    baseline_ids, text = d1.render(pairs, original)
    assert baseline_ids == base["ids"] and tok.count(text) == base["tokens"] <= d1.CAP
    question = sample["question"]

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
    tail = original[len(head):]
    prefix = set(d1.render(pairs, head)[0])
    candidates = archive.search(pairs, head, question, "lexical", "session_index")
    start = perf_counter()
    days = [policy.parse_day(p[0].metadata["timestamp"]) for p in pairs]
    signal = policy.intent(question, policy.parse_day(sample["question_date"]))
    index_ms = (perf_counter()-start)*1000

    def pack(order):
        chosen = d1.fill(head, order, tail, cost, d1.CAP)
        while True:
            selected, text = d1.render(pairs, chosen)
            size = tok.count(text)
            if size <= d1.CAP:
                assert prefix <= set(selected) and len(selected) == len(set(selected))
                return set(selected), size
            assert len(chosen) > len(head)
            chosen.pop()

    results = {"single": (ids, base["tokens"])}
    orders = {}
    times = {"single":0}
    for mode in policy.MODES[1:]:
        start = perf_counter()
        order = policy.reorder(candidates, head, days, signal, mode)
        times[mode] = round((perf_counter()-start)*1000, 4)
        assert sorted(order) == sorted(set(candidates)-set(head))
        orders[mode] = order
        results[mode] = pack(order)
    gold = archive.marked_ids(sample)
    lookup = results["always"][0]
    rows = []
    for mode,(chosen,size) in results.items():
        rows.append(dict(key=key, group=sample["question_type"], mode=mode, cue=signal[0],
                         required=len(gold), found=len(gold & chosen), complete=int(gold <= chosen),
                         changed=int(chosen != lookup), gained=len(gold & (chosen-lookup)),
                         lost=len(gold & (lookup-chosen)), tokens=size,
                         order_changed=int(orders.get(mode,orders["always"]) != orders["always"]),
                         index_ms=round(index_ms, 4), reorder_ms=times[mode]))
    gaps = []
    for j, pair in enumerate(pairs):
        for e in pair:
            turn = e.metadata["dialogue_id"]
            if turn in gold - lookup:
                def rank(mode):
                    return orders[mode].index(j)+1 if j in orders[mode] else ""
                witness = pack([j, *orders["always"]])[0]
                gaps.append(dict(key=key, group=sample["question_type"], pair=j,
                                 day=days[j], cue=signal[0], lexical=rank("always"),
                                 combined=rank("combined"), pair_cost=cost(j),
                                 remaining=d1.CAP+1-sum(cost(i) for i in head),
                                 fits=int(turn in witness), completes=int(gold <= witness)))
    assert len(gaps) == len(gold - lookup)
    return rows, gaps


def summarize(rows):
    for group in ("all", *GROUPS):
        for mode in policy.MODES:
            selected = [r for r in rows if r["mode"] == mode and group in ("all",r["group"])]
            scores = [r["complete"] for r in selected]
            if mode == "single":
                baseline = scores
            lookup = [r["complete"] for r in rows if r["mode"]=="always" and group in ("all",r["group"])]
            counts = {k:sum(r[k] for r in selected) for k in
                      ("complete","found","required","changed","gained","lost","tokens","order_changed")}
            rel = archive.paired(scores,baseline)
            yield dict(group=group, mode=mode, n=len(selected), **counts,
                       base_wins=rel["wins"], base_losses=rel["losses"], **archive.paired(scores,lookup))


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    tok = archive.get_provider_tokenizer()
    manifest = read(C3/"cohort.json")
    assert manifest["source"] == sha256((archive.lp.DATA/"longmemeval_s_cleaned.json").read_bytes()).hexdigest()
    with (C3.parent/"d3/cases.csv").open(encoding="utf8") as f:
        refs = {(r["key"],r["mode"]):r for r in csv.DictReader(f)
                if r["dataset"]=="C3" and r["mode"] in ("single","always")}
    with (C3/"cases.csv").open(encoding="utf8") as f:
        prior = {r["key"]:r for r in csv.DictReader(f) if r["mode"]=="unlinked"}
    rows, gaps = [], []
    for job in transfer():
        batch, missing = evaluate(job, tok, manifest)
        for result in batch[:2]:
            control = refs.pop((result["key"],result["mode"]))
            for k in ("required","found","complete"):
                assert str(result[k]) == control[k]
                if result["mode"] == "single":
                    assert control[k] == prior[result["key"]][k]
            if result["mode"] == "single":
                assert str(result["tokens"]) == prior[result["key"]]["tokens"]
        rows.extend(batch)
        gaps.extend(missing)
    assert not refs and len(rows) == 216
    export("cases.csv", rows)
    export("gaps.csv", gaps)
    export("summary.csv", list(summarize(rows)))
    print(Counter(r["cue"] for r in rows if r["mode"]=="combined"))


if __name__ == "__main__":
    main()
