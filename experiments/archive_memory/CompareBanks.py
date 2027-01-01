"""Compare static memory by question, history and evidence age. No new calls."""
from hashlib import sha256
import json
from statistics import mean
from collections import Counter

from experiments.archive_memory.AnalyzeResults import load, table
from experiments.archive_memory.PrepareHistories import BASE, OUT, read
from experiments.archive_memory.ObservationBanks import ARMS, FILE, CACHE


def compare():
    info, old, _ = load()
    plan = read(OUT / FILE)
    assert plan["source"] == read(OUT / "plan.json")["source"]
    methods = ("full_context", "repeated", "one_shot", "pairs", *ARMS)
    cases = {a: old.get(a, {}) for a in methods}
    once = read(BASE / "one_shot.json")
    for c in once["cases"]:
        key = (c["sample_id"], c["question_index"])
        assert c["question"] == info[key][0]["question"]
        cases["one_shot"][key] = c
    frozen = {}
    for row in plan["rows"]:
        sid, j, arm = row["sid"], row["j"], row["arm"]
        key = sid, j
        assert row["tokens"] <= row["budget"] == cases["repeated"][key]["tokens"]
        assert frozen.setdefault((sid, arm), row["texts"]) == row["texts"]
        result = read(OUT / "cases" / f"{sid}-{j}-{arm}.json")
        identity = json.dumps([plan["source"], row["texts"], info[key][0]], sort_keys=True)
        assert sha256(identity.encode()).hexdigest() == result["identity"]
        cases[arm][key] = dict(result, correct=result["judge"]["correct"], tokens=row["tokens"])
    assert len(frozen) == 30 and all(r.keys() == info.keys() for r in cases.values())
    groups = {"all": list(info), "answerable": [k for k in info if info[k][0]["category"] != 5]}
    for cat in range(1, 6):
        groups[f"cat{cat}"] = [k for k in info if info[k][0]["category"] == cat]
    for loc in ("early", "late", "both"):
        groups[loc] = [k for k in info if info[k][2] == loc]
    groups["multiple sources"] = [k for k in info if len(info[k][1]) > 1]
    for sid in sorted({k[0] for k in info}):
        groups[sid] = [k for k in info if k[0] == sid]
    scores, paired = [], []
    print(methods)
    for label, keys in groups.items():
        row = [label, len(keys), *(sum(cases[a][k]["correct"] for k in keys) for a in methods)]
        scores.append(row)
        print(row)
        for a in ARMS:
            for ref in ("pairs", "repeated", "one_shot", *ARMS):
                if a == ref:
                    continue
                changes = Counter(cases[a][k]["correct"]-cases[ref][k]["correct"] for k in keys)
                paired.append([a, ref, label, changes[1], changes[-1], changes[0]])
    table("bank-scores.csv", ["group", "n", *methods], scores)
    table("bank-paired.csv", ["method", "reference", "group", "wins", "losses", "ties"], paired)
    metrics = []
    for a in ARMS:
        rows = list(cases[a].values())
        metrics.append([a, round(mean(r["tokens"] for r in rows), 1),
                        sum(r["answer_tokens"] for r in rows),
                        round(mean(len(t) for (_, name), t in frozen.items() if name == a), 1)])
    print(metrics)
    table("bank-metrics.csv", ["method", "mean_reader_tokens", "answer_api_tokens", "mean_notes"], metrics)
    files = [read(p) for p in CACHE.glob("conv-*.json")]
    assert len(files) == plan["blocks"] and all(b["valid"] for b in files)
    usage = Counter()
    for block in files:
        for att in block["attempts"]:
            usage[att.get("max_tokens", 8192), att.get("error", "accepted"), "calls"] += 1
            usage[att.get("max_tokens", 8192), att.get("error", "accepted"), "tokens"] += att["tokens"]
    print(usage)
    table("bank-build.csv", ["cap", "outcome", "unit", "value"], [[*k,v] for k,v in usage.items()])
    return info, cases


if __name__ == "__main__":
    compare()
