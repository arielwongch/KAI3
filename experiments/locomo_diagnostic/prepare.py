"""Build a fresh LoCoMo diagnostic set and review historical 50% disagreements offline."""
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "instance" / "locomo_diagnostic"


def sample_questions():
    data = json.loads((ROOT / "data/locomo/locomo10.json").read_text(encoding="utf8"))
    mapping = []
    counts = Counter()
    for sample in data:
        sid = sample["sample_id"]
        questions = sample["qa"]
        pool = range(10, len(questions))
        def rank(i):
            return hashlib.sha256(f"kai3-v1/{sid}/{i}".encode()).digest()

        chosen = []
        for category in range(1, 6):
            candidates = [i for i in pool if questions[i]["category"] == category]
            chosen.extend(sorted(candidates, key=rank)[:4])
        # Fill missing strata from the least represented available categories.
        local = Counter(questions[i]["category"] for i in chosen)
        for i in chosen:
            counts[questions[i]["category"]] += 1
        while len(chosen) < 20:
            i = min((i for i in pool if i not in chosen),
                    key=lambda i: (local[questions[i]["category"]], rank(i)))
            chosen.append(i)
            local[questions[i]["category"]] += 1
            counts[questions[i]["category"]] += 1
        sample["qa"] = [questions[i] for i in sorted(chosen)]
        mapping.extend((sid, j, i) for j, i in enumerate(sorted(chosen)))
    (OUT / "dataset.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf8")
    (OUT / "indices.json").write_text(json.dumps(mapping), encoding="utf8")
    print("Category counts", counts)


def cases(mode):
    path = ROOT / "data/result" / f"locomo-results(Compaction_50%_{mode}).json"
    with path.open(encoding="utf8") as stream:
        report = json.load(stream)
    rows = report["cases"]
    if any(r["case_state"] not in ("judged_correct", "judged_incorrect") for r in rows):
        raise ValueError("Incomplete judgments")
    return {(r["sample_id"], r["question_index"], r["question"]):
            (r["correct"], r["prediction"], r["answer"], r["evidence"]) for r in rows}


def review():
    once, repeated = cases("one_shot"), cases("repeated")
    if once.keys() != repeated.keys() or len(once) != 100:
        raise ValueError("Expected the original matched pilot")
    with (OUT / "disagreements.csv").open("w", newline="", encoding="utf8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["sample", "original_index", "question", "reference", "evidence",
                         "once", "repeated", "winner", "failure_reason"])
        for key, (correct, prediction, answer, evidence) in once.items():
            other, response, gold, ids = repeated[key]
            if (answer, evidence) != (gold, ids):
                raise ValueError(key)
            if correct != other:
                writer.writerow([*key, answer, evidence, prediction, response,
                                 "once" if correct else "repeated", ""])


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    sample_questions()
    review()

