"""A21. Rebuild A17 pair scores locally and verify keyword context replay."""
from functools import lru_cache

from experiments.transfer.TransferContexts import OUT, DEST, cohort, lm, lp, mp, a5, a10, a14, ce, render
from experiments.transfer.TransferRanks import ranks_for

CACHE = OUT / "pair-scores-a21"


@lru_cache(None)
def encoder():
    return ce.Encoder()


def replay(case, ctx, tok, source):
    key = case["question_id"]
    ranking = ranks_for(case, ctx, tok, source)["ranks"]["fusion"]
    entries = list(lm.history_entries(case))
    pairs = a5.group(entries, "session_index")
    base = ctx["rows"]["pairs3200"]
    prior = set(base["ids"])
    original = [j for j in ranking if mp.ident(pairs[j][0]) in prior]
    pool, q = ctx["pool"], case["question"]
    docs = {j: "\n".join(map(a5.clean, pairs[j])) for j in pool}
    identity = lm.sha([ce.MODEL, ce.REV, ce.LIMIT, ce.OVERLAP, q, list(docs.items())])
    path = CACHE / f"{key}.json"
    if path.exists():
        data = lp.read(path)
        assert data["identity"] == identity
        scores = {int(k): v for k, v in data["scores"].items()}
    else:
        scores, chunks = encoder().score(q, docs)
        lp.save(path, dict(identity=identity, scores=scores, chunks=chunks))
    assert scores.keys() == docs.keys()
    terms = set(a5.terms(q))

    def overlap(e):
        return len(terms.intersection(a5.terms(a10.a9.spoken([e]))))

    for j in pool:
        pairs[j] = [max(pairs[j], key=overlap)]
    pack = a10.Pack(pairs, original, q, tok, "session_index")
    assert pack.base == dict(ids=base["ids"], tokens=base["tokens"])
    row = a14.rerank(pack, pool, scores, None)
    saved = ctx["rows"]["overlap"]
    for name in ("ids", "tokens", "incoming", "evicted", "score"):
        assert row[name] == saved[name], (key, name)
    assert list(row["added"]) == saved["added"]
    text = render(entries, row["ids"])
    assert text == saved["text"] and tok.count(text) == saved["reader_tokens"] <= 3200
    return entries, pack, row


def verified(tok):
    cases, manifest = cohort()
    assert manifest == lp.read(OUT / "manifest.json") == lp.read(DEST / "cohort.json")
    CACHE.mkdir(exist_ok=True)
    for i, case in enumerate(cases):
        if "_abs" not in case["question_id"]:
            ctx = lp.read(OUT / f"context-{i:02d}.json")
            yield case, *replay(case, ctx, tok, manifest["source"])


if __name__ == "__main__":
    for n, (case, _, _, _) in enumerate(verified(a5.get_provider_tokenizer()), 1):
        print(n, case["question_id"], flush=True)
