"""D1. A local controller reads a prefix, then requests zero or one archive lookup."""
import csv
from functools import lru_cache
from time import perf_counter

from experiments.retrieval import Iterative as archive

DEST = archive.ROOT / "weekly result/2026-12-27/d1"
CAP, FIRST = 3200, 2400


def decide(question, visible):
    """Return query terms absent from the first page, with no access to unseen text."""
    seen = set(archive.terms(visible))
    return list(dict.fromkeys(t for t in archive.terms(question) if t not in seen))


def render(pairs, chosen):
    entries = [e for j in sorted(chosen) for e in pairs[j]]
    return [e.metadata["dialogue_id"] for e in entries], "\n\n".join(e.text for e in entries)


def fill(head, candidates, tail, cost, cap):
    """Keep the first page. Backfill from the original ranking after the lookup."""
    out = list(head)
    seen = set(head)
    remaining = cap + 1 - sum(cost(j) for j in head)
    for j in [*candidates, *tail]:
        if j not in seen and cost(j) <= remaining:
            remaining -= cost(j)
            out.append(j)
            seen.add(j)
        if remaining <= 0:
            break
    return out


def evaluate(job, tok):
    key, pairs, ranking, base, qa, _, idx = job
    dataset = "LoCoMo" if idx is None else "LongMemEval"
    question = qa["question"]
    ids = set(base["ids"])
    original = [j for j in ranking if pairs[j][0].metadata["dialogue_id"] in ids]
    baseline_ids, text = render(pairs, original)
    assert baseline_ids == base["ids"] and tok.count(text) == base["tokens"] <= CAP
    assert len(set(ranking)) == len(ranking) == len(pairs)

    @lru_cache(None)
    def cost(j):
        return tok.count(render(pairs, [j])[1]) + 1

    head = []
    used = 0
    for j in original:
        if used + cost(j) > FIRST + 1:
            break
        head.append(j)
        used += cost(j)
    while head and tok.count(render(pairs, head)[1]) > FIRST:
        head.pop()
    prefix_ids, prefix = render(pairs, head)
    assert tok.count(prefix) <= FIRST
    visible = " ".join(archive.clean(e) for j in head for e in pairs[j])
    missing = decide(question, visible)
    tail = original[len(head):]
    # Evaluate both actions once and reuse them for the gate and paired analysis.
    def lookup(query):
        start = perf_counter()
        candidates = archive.search(pairs, head, query, "lexical",
                                    "session" if idx is None else "session_index")
        elapsed = round((perf_counter() - start) * 1000, 3)
        chosen = fill(head, candidates, tail, cost, CAP)
        while True:
            new_ids, text = render(pairs, chosen)
            n = tok.count(text)
            if n <= CAP:
                break
            assert len(chosen) > len(head)
            chosen.pop()
        assert set(prefix_ids) <= set(new_ids) and len(set(new_ids)) == len(new_ids)
        return set(new_ids), n, 1, elapsed

    initial = (ids, base["tokens"], 0, 0)
    always = lookup(question)
    outcomes = dict(single=initial, always=always, selective=always if missing else initial,
                    targeted=lookup(" ".join(missing)) if missing else initial)
    if idx is None:
        gold = set(" ".join(qa.get("evidence", [])).split()) if qa["category"] != 5 else set()
    else:
        gold = set() if "_abs" in qa["question_id"] else archive.marked_ids(qa)
    for mode, (found, n, calls, ms) in outcomes.items():
        yield dict(dataset=dataset, key=key, mode=mode, missing_terms=len(missing),
                   first_tokens=tok.count(prefix), tokens=n, calls=calls, search_ms=ms,
                   changed=int(ids != found), required=len(gold), found=len(gold & found),
                   complete=int(gold <= found) if gold else "", gained=len(gold & (found-ids)),
                   lost=len(gold & (ids-found)), prefix_found=len(gold & set(prefix_ids)))


def summarize(rows):
    for dataset in ("LoCoMo", "LongMemEval"):
        batch = [r for r in rows if r["dataset"] == dataset]
        for mode in ("single", "always", "selective", "targeted"):
            group = [r for r in batch if r["mode"] == mode]
            scores = [r["complete"] for r in group if r["required"]]
            if mode == "single":
                baseline = scores
            assert len(group) == (200 if dataset == "LoCoMo" else 50)
            assert [r["key"] for r in group] == [r["key"] for r in batch if r["mode"] == "single"]
            comparison = archive.paired(scores, baseline)
            assert comparison["wins"] - comparison["losses"] == sum(scores) - sum(baseline)
            def total(field):
                return sum(r[field] for r in group)
            yield dict(dataset=dataset, mode=mode, n=len(group), annotated=len(scores),
                       complete=sum(scores), calls=total("calls"), found=total("found"),
                       required=total("required"), gained=total("gained"), lost=total("lost"),
                       mean_tokens=round(total("tokens")/len(group), 2),
                       search_ms=round(total("search_ms"), 2), **comparison)


def main():
    tok = archive.get_provider_tokenizer()
    with (archive.DEST / "cases.csv").open(encoding="utf-8-sig") as f:
        controls = {r["key"]:r for r in csv.DictReader(f) if r["mode"] == "pairs3200"}
    rows = []
    for n, job in enumerate(archive.jobs(tok), 1):
        batch = list(evaluate(job, tok))
        control = controls.pop(job[0])
        assert all(str(batch[0][k]) == control[k] for k in ("found","required","complete","tokens"))
        rows.extend(batch)
        if n % 50 == 0:
            print(n, flush=True)
    assert not controls and len(rows) == 1000
    summary = list(summarize(rows))
    DEST.mkdir(exist_ok=True, parents=True)
    for name, results in (("cases", rows), ("summary", summary)):
        with (DEST / (name+".csv")).open("w", newline="", encoding="utf8") as f:
            writer = csv.DictWriter(f, fieldnames=list(results[0]))
            writer.writeheader()
            writer.writerows(results)
    print("Wrote", DEST)


if __name__ == "__main__":
    main()
