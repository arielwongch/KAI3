"""Offline per-question, per-history and evidence checks for the new rankers."""
from collections import Counter
from statistics import mean
from experiments.archive_memory.AnalyzeResults import load, table
from experiments.archive_memory.RetrievalVariants import ARMS, FILE
from experiments.archive_memory.PrepareHistories import OUT, read


def report():
    info, arms, _ = load(extensions=True)
    names = ("fusion", "pairs", *ARMS)
    groups = {"all": list(info),
              "answerable": [k for k, (q, _, _) in info.items() if q["category"] != 5]}
    for i in range(1, 6):
        groups[f"cat{i}"] = [k for k in info if info[k][0]["category"] == i]
    for label in ("early", "late", "both"):
        groups[label] = [k for k in info if info[k][2] == label]
    groups["one source"] = [k for k in info if len(info[k][1]) == 1]
    groups["multiple sources"] = [k for k in info if len(info[k][1]) > 1]
    for small, label in [(True, "under 1500"), (False, "1500 or more")]:
        groups[label] = [k for k in groups["answerable"] if (arms["repeated"][k]["tokens"] < 1500) == small]
    for sid in sorted(set(k[0] for k in info)):
        groups[sid] = [k for k in info if k[0] == sid]
    complete = all("correct" in arms[a][k] for k in info for a in names)
    scores, coverage, matched = [], [], []
    for label, keys in groups.items():
        annotated = [k for k in keys if info[k][1]]
        coverage.append([label, len(annotated), *(sum(arms[a][k]["complete"] for k in annotated)
                                                for a in names)])
        if not complete:
            continue
        scores.append([label, len(keys), *(sum(arms[a][k]["correct"] for k in keys) for a in names)])
        for a in ARMS:
            for ref in (("pairs", "fusion") if a == "window" else ("pairs",)):
                diff = Counter(arms[a][k]["correct"]-arms[ref][k]["correct"] for k in keys)
                same = [k for k in keys if arms[a][k]["texts"] == arms[ref][k]["texts"]]
                matched.append([a, ref, label, diff[1], diff[-1], diff[0], len(same),
                                sum(arms[a][k]["correct"] != arms[ref][k]["correct"] for k in same)])
    print(names)
    for row, score in zip(coverage[:14], scores or [None]*14):
        print(row, score)
    table("extension-evidence.csv", ["group", "n", *names], coverage)
    if not complete:
        print("Reader results pending")
        return
    table("extension-scores.csv", ["group", "n", *names], scores)
    table("extension-paired.csv", ["arm", "reference", "group", "wins", "losses", "ties",
                                  "same_text", "same_text_flips"], matched)
    print([r for r in matched if r[2] == "all"])
    metrics = []
    for a in names:
        rows = list(arms[a].values())
        full = [r for r in rows if r["complete"]]
        cases = [read(OUT / "cases" / f"{r['sid']}-{r['j']}-{a}.json") for r in rows]
        reused = [c for c in cases if c.get("reused_from")]
        for c in reused:
            old = read(OUT / "cases" / (c["reused_from"] + ".json"))
            assert all(c[field] == old[field] for field in ("identity", "prediction", "judge"))
        overlaps = []
        for k in info:
            source = set(arms["pairs"][k]["ids"])
            delivered = set(arms[a][k]["ids"])
            overlaps.append(len(source & delivered) / len(source | delivered))
        metric = [a, round(mean(r["tokens"] for r in rows), 1),
                  round(mean(overlaps), 3), len(reused),
                  round(mean(r.get("rerank_seconds", 0)*1000 for r in rows), 2),
                  sum(r["answer_tokens"] for r in rows), len(full), sum(r["correct"] for r in full)]
        print(metric)
        metrics.append(metric)
    table("extension-metrics.csv", ["arm", "mean_reader_tokens", "mean_jaccard_vs_pairs", "reused", "extra_ranking_ms",
          "answer_tokens_including_reuse", "complete_evidence", "correct_with_complete_evidence"], metrics)
    stats = read(OUT / FILE)["stats"]
    print("Graph and cosine bytes", sum(r["graph_bytes"] + r["cosine_bytes"] for r in stats))


if __name__ == "__main__":
    report()

