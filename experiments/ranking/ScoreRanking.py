"""A23 offline paired timing and score cache, with exact A17 control replay."""
from time import perf_counter

from experiments.transfer.TransferReplay import OUT, DEST, cohort, lm, lp, mp, a5, a10, a14, ce, render, replay, encoder

CACHE = OUT / "ranking-a23"


def score(case, pool, pairs, start_pair):
    key, q = case["question_id"], case["question"]
    docs = {
        "pair": {j: "\n".join(map(a5.clean, pairs[j])) for j in pool},
        "turn": {f"{j}.{k}": a5.clean(e) for j in pool if len(pairs[j]) == 2
                 for k, e in enumerate(pairs[j])},
    }
    identity = lm.sha([ce.MODEL, ce.REV, ce.LIMIT, ce.OVERLAP, q, start_pair,
                       list(docs["pair"].items()), list(docs["turn"].items())])
    path = CACHE / f"{key}.json"
    if not path.exists():
        model = encoder()
        data = dict(identity=identity, device=model.device)
        for name in (("pair", "turn") if start_pair else ("turn", "pair")):
            start = perf_counter()
            scores, chunks = model.score(q, docs[name]) if docs[name] else ({}, 0)
            data[name] = dict(scores=scores, seconds=perf_counter()-start, chunks=chunks)
        lp.save(path, data)
    data = lp.read(path)
    assert data["identity"] == identity
    data["pair"]["scores"] = {int(k): v for k, v in data["pair"]["scores"].items()}
    for name in docs:
        assert data[name]["scores"].keys() == docs[name].keys()
    return data


def verified(tok):
    cases, manifest = cohort()
    assert manifest == lp.read(OUT / "manifest.json") == lp.read(DEST / "cohort.json")
    CACHE.mkdir(exist_ok=True)
    n = 0
    for i, case in enumerate(cases):
        if "_abs" in case["question_id"]:
            continue
        ctx = lp.read(OUT / f"context-{i:02d}.json")
        entries, keyword, _ = replay(case, ctx, tok, manifest["source"])
        pairs, pool = a5.group(entries, "session_index"), ctx["pool"]
        data = score(case, pool, pairs, n % 2 == 0)
        n += 1
        view = mp.compact(pairs, pool, data["turn"]["scores"])
        learned = a10.Pack(view, keyword.original, case["question"], tok, "session_index")
        packs = dict(overlap=keyword, single=learned)
        for name, pack in packs.items():
            saved = ctx["rows"][name]
            row = a14.rerank(pack, pool, data["pair"]["scores"], None)
            for field in ("ids", "tokens", "incoming", "evicted", "score"):
                assert row[field] == saved[field], (case["question_id"], name, field)
            assert list(row["added"]) == saved["added"]
            assert render(entries, row["ids"]) == saved["text"]
            assert tok.count(saved["text"]) == saved["reader_tokens"] <= 3200
        yield case, entries, pairs, pool, packs, data


if __name__ == "__main__":
    tok = a5.get_provider_tokenizer()
    encoder().score("warm up", {0: "a short passage"})
    for n, (case, _, _, _, _, data) in enumerate(verified(tok), 1):
        print(n, case["question_id"], data["device"], round(data["pair"]["seconds"], 2),
              round(data["turn"]["seconds"], 2), flush=True)
