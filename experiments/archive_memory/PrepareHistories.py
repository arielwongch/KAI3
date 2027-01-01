"""Freeze budget-matched archive contexts before running reader/judge calls."""
from pathlib import Path
import json
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from Benchmark import conversation_entries
from Compaction import get_provider_tokenizer
from DialogueArchive import DialogueArchive

BASE = ROOT / "instance/locomo_diagnostic"
OUT = ROOT / "instance/archive_memory"
LIVE = ("fusion", "pairs", "tiered")


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def prepare():
    import torch
    torch.set_num_threads(4)
    tokenizer = get_provider_tokenizer()
    OUT.mkdir(exist_ok=True)
    base = read(BASE / "repeated.json")
    old = {(c["sample_id"], c["question_index"]): c for c in base["cases"]}
    summaries = {m["sample_id"]: m["memory"]["entries"][0]["text"] for m in base["memories"]}
    rows, stats = [], []
    for sample in read(BASE / "dataset.json"):
        sid = sample["sample_id"]
        entries = list(conversation_entries(sample["conversation"]))
        for width in (1, 2):
            start = perf_counter()
            index = DialogueArchive(entries, tokenizer, width)
            stats.append(dict(sid=sid, width=width, seconds=perf_counter()-start,
                              vector_bytes=index.vectors.nbytes,
                              text_bytes=sum(len(t.encode()) for t in index.text)))
            for j, qa in enumerate(sample["qa"]):
                ref = old[sid, j]
                assert ref["question"] == qa["question"] and ref["category"] == qa["category"]
                diag = ref["diagnostics"]
                budget = diag["memory_context_tokens"]
                assert budget == tokenizer.count(diag["supplied_context"])
                assert diag["supplied_context"].startswith(summaries[sid])
                ranks, timing = index.rank(qa["question"])
                for arm in (("dense", "bm25", "fusion", "tiered") if width == 1 else ("pairs",)):
                    start = perf_counter()
                    records, tokens = index.pack(ranks.get(arm, ranks["fusion"]), budget,
                                                 summaries[sid] if arm == "tiered" else "")
                    ids = [e.metadata["dialogue_id"] for e in records if "dialogue_id" in e.metadata]
                    rows.append(dict(sid=sid, j=j, arm=arm, ids=ids, budget=budget, tokens=tokens,
                                     rank_seconds=timing, pack_seconds=perf_counter()-start,
                                     texts=[e.text for e in records]))
        print(sid, len(rows), flush=True)
    assert len(rows) == 1000
    (OUT / "plan.json").write_text(json.dumps(dict(source=base["run_id"], stats=stats,
        tokenizer=tokenizer.identity, rows=rows), ensure_ascii=False), encoding="utf8")


if __name__ == "__main__":
    prepare()
