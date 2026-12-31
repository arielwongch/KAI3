"""Freeze one pair ranking per question and replay it at three context caps."""
from time import perf_counter
from experiments.archive_memory.PrepareHistories import BASE, OUT, read, conversation_entries, get_provider_tokenizer, DialogueArchive
from experiments.archive_memory.RunBenchmark import save, main

CAPS = (1200, 3200, 6000)
ARMS = tuple(f"pairs_{n}" for n in CAPS)
FILE = "pair_budgets.json"


def freeze():
    import torch
    torch.set_num_threads(4)
    tokenizer = get_provider_tokenizer()
    old = read(OUT / "plan.json")
    assert tokenizer.identity == old["tokenizer"]
    refs = {(r["sid"], r["j"]): r for r in old["rows"] if r["arm"] == "pairs"}
    rows, ranks = [], []
    for sample in read(BASE / "dataset.json"):
        sid = sample["sample_id"]
        index = DialogueArchive(list(conversation_entries(sample["conversation"])), tokenizer, 2)
        for j, qa in enumerate(sample["qa"]):
            prior = refs[sid, j]
            scores, timing = index.rank(qa["question"])
            ranking = scores["fusion"]
            assert sorted(ranking) == list(range(len(index.units)))
            baseline, _ = index.pack(ranking, prior["budget"])
            if [t.text for t in baseline] != prior["texts"]:
                raise ValueError(f"Old reader context changed for {sid}-{j}")
            ranks.append(dict(sid=sid, j=j, ranking=ranking, question=qa["question"]))
            for cap, arm in zip(CAPS, ARMS):
                start = perf_counter()
                entries, tokens = index.pack(ranking, cap)
                elapsed = perf_counter()-start
                ids = [e.metadata["dialogue_id"] for e in entries]
                assert len(ids) == len(set(ids)) and 0 < tokens <= cap
                rows.append(dict(sid=sid, j=j, arm=arm, ids=ids, budget=cap, tokens=tokens,
                                 rank_seconds=sum(timing), pack_seconds=elapsed,
                                 texts=[e.text for e in entries]))
        print(sid, len(rows), flush=True)
    assert len(ranks) == len(refs) == 200 and len(rows) == 600
    save(OUT / FILE, dict(source=old["source"], tokenizer=tokenizer.identity,
                          rankings=ranks, rows=rows))


if __name__ == "__main__":
    import argparse
    cli = argparse.ArgumentParser()
    cli.add_argument("--evaluate", action="store_true", help="Run paid reader and judge on frozen contexts")
    if cli.parse_args().evaluate:
        main(FILE, ARMS)
    else:
        freeze()
