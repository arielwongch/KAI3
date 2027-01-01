"""Explain paired outcomes from frozen contexts. Gold labels are used only here."""
from collections import Counter
from statistics import mean
from experiments.archive_memory.AnalyzeResults import load, table
from experiments.archive_memory.PrepareHistories import BASE, LIVE, read, conversation_entries, get_provider_tokenizer


def explain():
    info, arms, _ = load()
    tokenizer = get_provider_tokenizer()
    turns = {s["sample_id"]: {e.metadata["dialogue_id"]: e.text
                              for e in conversation_entries(s["conversation"])}
             for s in read(BASE / "dataset.json")}
    overlap, groups = Counter(), Counter()
    nfit = Counter()
    per_question = []
    for k, (q, gold, age) in info.items():
        if not gold:
            continue
        sid, j = k
        text = "\n\n".join(t for i, t in turns[sid].items() if i in gold)
        size = tokenizer.count(text)
        count = "multiple" if len(gold) > 1 else "single"
        budget = arms["repeated"][k]["tokens"]
        nfit[count, size <= budget] += 1
        overlap[tuple(int(arms[a][k]["complete"]) for a in ("dense", "bm25", "fusion"))] += 1
        for arm in LIVE:
            row = arms[arm][k]
            source = [turns[sid][idx] for idx in row["ids"]]
            assert len(set(row["ids"])) == len(source)
            assert row["texts"][int(arm == "tiered"):] == source
            assert tokenizer.count("\n\n".join(row["texts"])) == row["tokens"] <= budget
            groups[arm, count, row["complete"], row["correct"]] += 1
            per_question.append([sid, j, arm, q["category"], age, len(gold), size, budget,
                                 len(source), row["tokens"], len(set(row["ids"]) & gold),
                                 row["correct"], arms["repeated"][k]["correct"]])
    print("Feasible raw evidence", nfit)
    print("Dense/BM25/fusion complete", overlap)
    for arm in LIVE:
        for count in ("single", "multiple"):
            print(arm, count, "complete correct/incorrect, incomplete correct/incorrect",
                  *(groups[arm, count, covered, correct]
                    for covered in (True, False) for correct in (1, 0)))
        for control in ("repeated", "fusion"):
            if control == arm:
                continue
            diff = Counter()
            for k in info:
                diff[k[0]] += arms[arm][k]["correct"] - arms[control][k]["correct"]
            print(arm, control, "wins/losses by conversation",
                  sum(v > 0 for v in diff.values()), sum(v < 0 for v in diff.values()))
    for label, small in (("under 1500", True), ("at least 1500", False)):
        keys = [k for k in info if info[k][0]["category"] != 5 and
                (arms["repeated"][k]["tokens"] < 1500) == small]
        print(label, len(keys), [(a, sum(arms[a][k]["correct"] for k in keys),
                                  round(mean(len(arms[a][k]["ids"]) for k in keys), 1)) for a in LIVE])
    table("diagnostics.csv", ["sample", "derived_index", "arm", "category", "age", "gold_count",
          "gold_tokens", "budget", "raw_turns", "tokens", "gold_found", "correct", "repeated_correct"],
          per_question)


if __name__ == "__main__":
    explain()
