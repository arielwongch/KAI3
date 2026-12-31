"""Offline paired analysis. Evidence means annotated raw IDs, never summary lineage."""
import csv
from collections import Counter
from statistics import mean
from hashlib import sha256
import json
from experiments.archive_memory.PrepareHistories import BASE, OUT, LIVE, read

ARMS = ("full_context", "repeated", "dense", "bm25", *LIVE)


def load(extensions=False):
    data = read(BASE / "dataset.json")
    info = {}
    for s in data:
        turns = [t["dia_id"] for _, session in sorted((int(k.split("_")[1]), v)
                 for k, v in s["conversation"].items() if k.startswith("session_") and isinstance(v, list))
                 for t in session]
        pos = {t: (i+1)/len(turns) for i, t in enumerate(turns)}
        for j, q in enumerate(s["qa"]):
            gold = set(" ".join(q["evidence"]).split()) if q["category"] != 5 else set()
            bins = {pos[t] <= .5 for t in gold}
            age = "both" if len(bins) == 2 else "early" if True in bins else "late" if bins else "none"
            info[s["sample_id"], j] = (q, gold, age)
    plan = read(OUT / "plan.json")
    arms = {a: {} for a in ARMS}
    for name in ("full_context", "repeated"):
        report = read(BASE / (name + ".json"))
        if name == "repeated":
            assert plan["source"] == report["run_id"]
        for c in report["cases"]:
            key = c["sample_id"], c["question_index"]
            assert c["question"] == info[key][0]["question"]
            arms[name][key] = {"correct": c["correct"], "prediction": c["prediction"],
                               "tokens": c["diagnostics"]["memory_context_tokens"]}
    if extensions:
        from experiments.archive_memory.RetrievalVariants import FILE, ARMS as EXTRA
        ext = read(OUT / FILE)
        assert ext["source"] == plan["source"] and ext["tokenizer"] == plan["tokenizer"]
        arms.update({a: {} for a in EXTRA})
        plan["rows"].extend(ext["rows"])
    for row in plan["rows"]:
        a, sid, j = row["arm"], row["sid"], row["j"]
        key = sid, j
        q, gold, age = info[key]
        assert row["tokens"] <= row["budget"] == arms["repeated"][key]["tokens"]
        assert len(row["ids"]) == len(set(row["ids"]))
        row["complete"] = gold <= set(row["ids"]) if gold else None
        row["any"] = bool(gold.intersection(row["ids"])) if gold else None
        path = OUT / "cases" / f"{sid}-{j}-{a}.json"
        if path.exists():
            r = read(path)
            assert r["identity"] == sha256(json.dumps([plan["source"], row["texts"], q],
                                                       sort_keys=True).encode()).hexdigest()
            if "judge" in r:
                row.update(correct=r["judge"]["correct"], prediction=r["prediction"],
                           answer_tokens=r["answer_tokens"], answer_seconds=r["answer_seconds"])
        arms[a][key] = row
    assert all(v.keys() == info.keys() for v in arms.values())
    return info, arms, plan["stats"]


def table(name, header, rows):
    with (OUT / name).open("w", newline="", encoding="utf8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def analyze():
    info, arms, stats = load()
    groups = {"all": list(info), "answerable": [k for k, (q, _, _) in info.items() if q["category"] != 5]}
    for cat in range(1, 6):
        groups[f"cat{cat}"] = [k for k, (q, _, _) in info.items() if q["category"] == cat]
    for age in ["early", "late", "both"]:
        groups[age] = [k for k, (_, _, loc) in info.items() if age == loc]
    for sid in sorted({k[0] for k in info}):
        groups[sid] = [k for k in info if k[0] == sid]
    scores, coverage = [], []
    for label, keys in groups.items():
        scored = [sum(a[k]["correct"] for k in keys) if all("correct" in a[k] for k in keys)
                  else "" for a in arms.values()]
        scores.append([label, len(keys), *scored])
        annotated = [k for k in keys if info[k][1]]
        coverage.append([label, len(annotated),
                         *(sum(arms[a][k]["complete"] for k in annotated) for a in ARMS[2:])])
    table("accuracy.csv", ["group", "n", *ARMS], scores)
    table("evidence.csv", ["group", "n", *ARMS[2:]], coverage)
    print("Complete evidence", ARMS[2:], *coverage[:10], sep="\n")
    print("Correct", ARMS, *scores[:10], sep="\n")
    for width in (1, 2):
        print("index", width, {k: round(sum(s[k] for s in stats if s["width"] == width), 2)
                               for k in ("text_bytes", "vector_bytes", "seconds")})
    matched = []
    for arm in LIVE:
        rows = list(arms[arm].values())
        print(arm, "reader tokens", round(mean(r["tokens"] for r in rows)),
              "no raw turns", sum(not r["ids"] for r in rows),
              "shared rank + individual pack ms", round(1000*mean(sum(r["rank_seconds"])+r["pack_seconds"] for r in rows), 2))
        if any("correct" not in r for r in rows):
            continue
        print("mean answer seconds", round(mean(r["answer_seconds"] for r in rows), 2),
              "total answer tokens", sum(r["answer_tokens"] for r in rows),
              "evidence/correct", Counter((r["complete"], r["correct"]) for r in rows if r["complete"] is not None))
        for other in ("repeated", "fusion"):
            if arm == other or not all("correct" in r for r in arms[other].values()):
                continue
            for label, keys in groups.items():
                changes = Counter(arms[arm][k]["correct"]-arms[other][k]["correct"] for k in keys)
                matched.append([arm, other, label, changes[1], changes[-1], changes[0]])
                if label == "all":
                    print(matched[-1])
    table("paired.csv", ["arm", "control", "group", "wins", "losses", "ties"], matched)


if __name__ == "__main__":
    analyze()

