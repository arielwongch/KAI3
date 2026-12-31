"""Recover fusion order and scores from original A17 histories, offline."""
from time import perf_counter

from experiments.transfer.TransferContexts import OUT, DEST, cohort, lm, lp, mp, a5, gi
from DialogueArchive import fuse

CACHE = OUT / "fusion-a20"


def ranks_for(case, ctx, tok, source):
    key = case["question_id"]
    assert key == ctx["qid"]
    base = ctx["rows"]["pairs3200"]
    identity = lm.sha([source, key, case["question"], ctx["limit"], base["ids"], ctx["pool"], tok.identity])
    path = CACHE / f"{key}.json"
    if path.exists():
        data = lp.read(path)
        assert data["identity"] == identity
        return data
    start = perf_counter()
    entries = list(lm.history_entries(case))
    for e in entries:
        e.metadata["session"] = e.metadata["session_index"]
    gi._load_model().max_seq_length = ctx["limit"]
    archive = lp.DialogueArchive(entries, tok, 2)
    ranks, _ = archive.rank(case["question"])
    packed, count = archive.pack(ranks["fusion"], 3200)
    assert [mp.ident(e) for e in packed] == base["ids"] and count == base["tokens"], key
    # Recreate reciprocal rank fusion using ordinal scores in place of similarities.
    dense = [0] * len(archive.units)
    lexical = dense.copy()
    for name, values in (("dense", dense), ("bm25", lexical)):
        for i, j in enumerate(ranks[name]):
            values[j] = len(values) - i
    scores = fuse(dense, lexical)
    assert sorted(range(len(scores)), key=lambda j: -scores[j]) == ranks["fusion"]
    data = dict(identity=identity, ranks=ranks, scores=scores, seconds=perf_counter()-start)
    lp.save(path, data)
    return data


def main():
    cases, manifest = cohort()
    assert manifest == lp.read(OUT / "manifest.json") == lp.read(DEST / "cohort.json")
    tok = a5.get_provider_tokenizer()
    CACHE.mkdir(exist_ok=True)
    for i, case in enumerate(cases):
        if "_abs" not in case["question_id"]:
            data = ranks_for(case, lp.read(OUT / f"context-{i:02d}.json"), tok, manifest["source"])
            print(i, case["question_id"], round(data["seconds"], 2), flush=True)


if __name__ == "__main__":
    main()
