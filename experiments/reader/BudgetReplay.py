"""Exploratory replay of archived A3/A4 grades at two fixed budgets."""
import csv
from collections import Counter
from fractions import Fraction
from math import comb

from experiments.reader.LookupPrediction import CACHE, DEST, archive, fit, read, vector

OLD = DEST.parents[1]/"2026-12-21"


def grades():
    cases = {}
    for r in read(OLD / "context-budgets/cases.csv"):
        if r["cap"] == "1200":
            continue
        key = r["sample"] + "-" + r["derived_index"]
        cases["LoCoMo", key, int(r["cap"])] = tuple(int(r[k]) for k in
                                                    ("correct", "reader_tokens", "answer_tokens"))
    keys = {archive.read(archive.lp.OUT/f"history-{i:02d}.json")["qid"]: f"long-{i:02d}" for i in range(50)}
    for r in read(OLD / "longmemeval/questions.csv"):
        key = keys[r["question_id"]]
        cases["LongMemEval", key, int(r["cap"])] = tuple(int(r[k]) for k in
                                                          ("correct", "context_tokens", "answer_tokens"))
    assert len(cases) == 500
    return cases


def choose(rows, labels):
    models = {g:fit(rows, g) for g in sorted({r["group"] for r in rows})}
    controls = {(r["dataset"],r["key"]):int(r["tokens"]) for r in read(DEST.parent/"d1/cases.csv")
                if r["mode"] == "single"}
    for r in rows:
        ds, key = r["dataset"], r["key"]
        if ds not in ("LoCoMo", "LongMemEval"):
            continue
        probability = float(models[r["group"]].predict_proba([vector(r)])[0,1])
        for mode, wide in (("fixed3200",0), ("fixed6000",1), ("rule",r["rule"]),
                           ("learned", int(probability >= 0.5))):
            low, tokens, _ = labels[ds, key, 3200]
            assert controls[ds,key] == tokens
            correct, context, used = labels[ds,key,6000 if wide else 3200]
            yield dict(dataset=ds, key=key, mode=mode, wide=wide, correct=correct,
                       win=int(correct > low), loss=int(correct < low),
                       context_tokens=context, answer_tokens=used)


def matched_random(deltas, calls, observed):
    """Exact distribution if the same number of wide contexts is assigned at random."""
    up, down = deltas.count(1), deltas.count(-1)
    same = len(deltas)-up-down
    ways = Counter()
    for i in range(up+1):
        for j in range(down+1):
            remaining = calls-i-j
            if 0 <= remaining <= same:
                ways[i-j] += comb(up, i)*comb(down, j)*comb(same, remaining)
    denominator = comb(len(deltas), calls)
    assert sum(ways.values()) == denominator
    tail = sum(n for score,n in ways.items() if score >= observed)
    return sum(deltas)*calls/len(deltas), float(Fraction(tail, denominator))


def summary(rows):
    for ds in ("LoCoMo","LongMemEval"):
        changes = [r["win"]-r["loss"] for r in rows if r["dataset"] == ds and r["mode"] == "fixed6000"]
        for mode in ("fixed3200","fixed6000","rule","learned"):
            batch = [r for r in rows if r["dataset"] == ds and r["mode"] == mode]
            assert len(batch) == (200 if ds == "LoCoMo" else 50)
            def total(k):
                return sum(r[k] for r in batch)
            gain = total("win") - total("loss")
            expected, tail = matched_random(changes, total("wide"), gain)
            yield dict(dataset=ds, mode=mode, n=len(batch), wide=total("wide"),
                       correct=total("correct"), wins=total("win"), losses=total("loss"),
                       random_mean_correct=round(total("correct")-gain+expected, 3),
                       random_at_least_as_good=round(tail,6),
                       context_tokens=total("context_tokens"), answer_tokens=total("answer_tokens"))


def main():
    rows = archive.read(CACHE/"previous.json")
    outcomes = list(choose(rows, grades()))
    report = list(summary(outcomes))
    for name, batch in (("budget-cases",outcomes), ("budget-summary",report)):
        with (DEST/(name+".csv")).open("w", encoding="utf8", newline="") as f:
            w = csv.DictWriter(f,fieldnames=list(batch[0]))
            w.writeheader()
            w.writerows(batch)
    print("Verified", len(outcomes), "cached answer decisions")


if __name__ == "__main__":
    main()
