"""Freeze three new alternatives and verify reproduction of old retrieval."""
from time import perf_counter
import json
from experiments.archive_memory.PrepareHistories import BASE, OUT, read, conversation_entries, DialogueArchive, get_provider_tokenizer
from ArchiveRankers import window, mmr, PairGraph, graph_rank

ARMS = ("window", "mmr", "graph")
FILE = "extensions.json"


def build():
    import torch
    torch.set_num_threads(4)
    old = read(OUT / "plan.json")
    originals = {(r["sid"], r["j"], r["arm"]): r for r in old["rows"]}
    tokenizer = get_provider_tokenizer()
    assert tokenizer.identity == old["tokenizer"]
    rows, stats = [], []
    for sample in read(BASE / "dataset.json"):
        sid = sample["sample_id"]
        turns = list(conversation_entries(sample["conversation"]))
        for width, control in [(1, "fusion"), (2, "pairs")]:
            index = DialogueArchive(turns, tokenizer, width)
            if width == 2:
                start = perf_counter()
                links = PairGraph(index)
                stats.append(dict(sid=sid, build_seconds=perf_counter()-start,
                                  graph_bytes=links.graph.nbytes, cosine_bytes=links.cosine.nbytes))
            for j, qa in enumerate(sample["qa"]):
                prev = originals[sid, j, control]
                budget = prev["budget"]
                ranks, timing = index.rank(qa["question"])
                ranking = ranks["fusion"]
                baseline, _ = index.pack(ranking, budget)
                if [e.text for e in baseline] != prev["texts"]:
                    raise RuntimeError(f"Baseline mismatch {sid} {j} {control}")
                for arm in (ARMS[:1] if width == 1 else ARMS[1:]):
                    start = perf_counter()
                    if arm == "window":
                        selected = list(window(index, ranking))
                    elif arm == "mmr":
                        selected = list(mmr(ranking, links.cosine))
                    else:
                        selected = graph_rank(ranking, links.graph)
                    elapsed = perf_counter()-start
                    assert sorted(selected) == list(range(len(index.units)))
                    records, tokens = index.pack(selected, budget)
                    ids = [e.metadata["dialogue_id"] for e in records]
                    assert tokens <= budget and len(ids) == len(set(ids))
                    rows.append(dict(sid=sid, j=j, arm=arm, ids=ids, budget=budget, tokens=tokens,
                                     rank_seconds=timing, rerank_seconds=elapsed,
                                     texts=[e.text for e in records]))
        print(sid, len(rows), flush=True)
    rows.sort(key=lambda r: (r["sid"], r["j"], r["arm"]))
    assert len(rows) == 600
    (OUT / FILE).write_text(json.dumps(dict(source=old["source"], stats=stats,
        tokenizer=tokenizer.identity, rows=rows), ensure_ascii=False), encoding="utf8")


if __name__ == "__main__":
    build()
