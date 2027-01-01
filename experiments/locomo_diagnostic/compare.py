"""Compare complete, aligned diagnostic runs. Never sends model requests."""
from collections import Counter
import csv
import json
from pathlib import Path
from statistics import mean

OUT = Path(__file__).resolve().parents[2] / "instance/locomo_diagnostic"
ARMS = ("full_context", "one_shot", "repeated", "dated")


def summarize(name):
    with (OUT / f"{name}.json").open(encoding="utf8") as stream:
        d = json.load(stream)
    cases = d["cases"]
    assert d["status"] == "completed" and len(cases) == 200, name
    assert all(c["case_state"] in ("judged_correct", "judged_incorrect") for c in cases)
    keys = {(c["sample_id"], c["question_index"], c["category"], c["question"]):
            int(c["correct"]) for c in cases}
    assert len(keys) == 200
    config = d["config"]
    if name != "full_context":
        assert config["retain_percent"] == 50 and config["memory_context_tokens"] == 8000
        assert config["compaction_mode"] == ("one_shot" if name == "one_shot" else "repeated")
        assert config["compaction_trigger_tokens"] == 6400
    identity = [d[k] for k in ("dataset_hash", "answer_prompt_hash", "judge_prompt_hash",
                               "answer_model", "judge_model", "answer_settings", "judge_settings")]
    builds = [m["ingestion"] for m in d["memories"]]
    assert len(builds) == 10 and not d.get("previous_ingestions")
    events = [e for b in builds for e in b.get("compaction_events", [])]
    assert all(e["committed"] and e["status"] == "completed" for e in events)
    tokens = [c["diagnostics"].get("memory_context_tokens") for c in cases]
    metrics = dict(correct=sum(keys.values()), reader_tokens=round(mean(tokens)) if None not in tokens else None,
                   writes=len(events), retries=sum(len(e["attempts"])-1 for e in events),
                   write_tokens=sum(b["memory_tokens"] for b in builds) if events else 0,
                   rewrite_seconds=round(sum(e["seconds"] for e in events)),
                   answer_seconds=round(mean(c["diagnostics"]["answer_seconds"] for c in cases), 2),
                   retained_percent=round(100*sum(e["after_tokens"] for e in events) /
                                          sum(e["before_tokens"] for e in events), 2) if events else None)
    print(name, metrics)
    return keys, identity, d.get("memory_prompt_hash"), metrics


def compare():
    data = {name: summarize(name) for name in ARMS}
    baseline, identity, _, _ = data["full_context"]
    for k, ident, _, _ in data.values():
        assert k.keys() == baseline.keys() and ident == identity
    assert data["one_shot"][2] == data["repeated"][2] != data["dated"][2]
    results = {name: a[0] for name, a in data.items()}
    groups = {"all": list(baseline)}
    for cat in range(1, 6):
        groups[f"category {cat}"] = [k for k in baseline if k[2] == cat]
    groups["answerable"] = [k for k in baseline if k[2] != 5]
    groups["temporal excluding 41 and 44"] = [k for k in groups["category 2"]
                                               if k[0] not in ("conv-41", "conv-44")]
    # Split by position in the raw dialogue, independently of each arm's rewrites.
    positions = {}
    for sample in json.loads((OUT / "dataset.json").read_text(encoding="utf8")):
        turns = [t["dia_id"] for k, session in sorted(
            ((int(k.split("_")[1]), v) for k, v in sample["conversation"].items()
             if k.startswith("session_") and isinstance(v, list))) for t in session]
        pos = {value: (i + 1) / len(turns) for i, value in enumerate(turns)}
        for index, question in enumerate(sample["qa"]):
            if question["category"] == 5:
                continue
            ids = " ".join(question["evidence"]).split()
            where = {pos[item] <= 0.5 for item in ids}
            label = {frozenset([True]): "early only", frozenset([False]): "late only",
                     frozenset([False, True]): "both halves", frozenset(): "no evidence"}[frozenset(where)]
            positions[sample["sample_id"], index] = label
    for label in ("early only", "late only", "both halves", "no evidence"):
        groups[label] = [k for k in groups["answerable"] if positions[k[:2]] == label]
    for sid in sorted({k[0] for k in baseline}):
        groups[sid] = [k for k in baseline if k[0] == sid]
    with (OUT / "paired.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.writer(f)
        writer.writerow(["group", "n", *ARMS, "dated wins vs repeated", "dated losses vs repeated"])
        for group, rows in groups.items():
            diff = Counter(results["dated"][k]-results["repeated"][k] for k in rows)
            row = [group, len(rows), *(sum(r[k] for k in rows) for r in results.values()), diff[1], diff[-1]]
            print(*row)
            writer.writerow(row)
    (OUT / "metrics.json").write_text(json.dumps({n: a[3] for n, a in data.items()}, indent=2))


if __name__ == "__main__":
    compare()
