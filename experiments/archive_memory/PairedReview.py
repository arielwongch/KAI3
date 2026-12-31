"""A2. Reproduce the paired-retrieval miss audit without any model calls."""
import csv
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "instance/locomo_diagnostic"
ARC = ROOT / "instance/archive_memory"
OUT = ROOT / "weekly result/2026-12-21/paired-failures"


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def extract():
    data = read(BASE / "dataset.json")
    original = {s["sample_id"]:s for s in read(ROOT / "data/locomo/locomo10.json")}
    mapping = {(s,j):i for s,j,i in read(BASE / "indices.json")}
    full = {(c["sample_id"],c["question_index"]):c for c in read(BASE / "full_context.json")["cases"]}
    plan = read(ARC / "plan.json")
    pairs = {(r["sid"],r["j"]):r for r in plan["rows"] if r["arm"]=="pairs"}
    assert len(pairs) == 200 and pairs.keys() == mapping.keys() == full.keys()
    details = []
    for sample in data:
        sid = sample["sample_id"]
        history = sample["conversation"]
        assert history == original[sid]["conversation"]
        turns = {}
        for session, items in history.items():
            if not isinstance(items,list):
                continue
            for t in items:
                text = f"[{session} | {history[session+'_date_time']} | {t['dia_id']}] {t['speaker']}: {t['text']}"
                if t.get("blip_caption"):
                    text += "\nImage caption: " + str(t["blip_caption"])
                turns[t["dia_id"]] = text
        for j, q in enumerate(sample["qa"]):
            k = sid,j
            row = pairs[k]
            case = read(ARC / "cases" / f"{sid}-{j}-pairs.json")
            identity = sha256(json.dumps([plan["source"],row["texts"],q],sort_keys=True).encode()).hexdigest()
            assert case["identity"] == identity
            assert original[sid]["qa"][mapping[k]] == q and full[k]["question"] == q["question"]
            assert [turns[i] for i in row["ids"]] == row["texts"]
            gold = list(dict.fromkeys(" ".join(q["evidence"]).split())) if q["category"] != 5 else []
            hit = [i for i in gold if i in row["ids"]]
            miss = [i for i in gold if i not in row["ids"]]
            status = ("no_ids" if not gold else "all" if not miss else "partial" if hit else "none")
            correct = case["judge"]["correct"]
            assert correct in (0,1)
            details.append(dict(key=f"{sid[5:]}.{j}", sample=sid, derived_index=j,
                original_index=mapping[k], category=q["category"], correct=correct,
                coverage=status, present=" ".join(hit), missing=" ".join(miss),
                full_correct=full[k]["correct"], question=q["question"], reference=q.get("answer"),
                prediction=case["prediction"], rationale=case["judge"]["rationale"],
                uncertain=case["judge"].get("uncertain"), full_prediction=full[k]["prediction"],
                budget=row["budget"], tokens=row["tokens"], source_ids=row["ids"],
                sources={i:turns[i] for i in gold}, context=row["texts"]))
    assert len(details)==200 and sum(d["correct"] for d in details)==130
    return details

def write_csv(name, rows):
    with (OUT / name).open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def report():
    details = extract()
    labels = {}
    for line in Path(__file__).with_name("paired_review.txt").read_text(encoding="utf-8-sig").splitlines():
        if line.strip():
            key, label, note = line.split("|", 2)
            assert key not in labels
            labels[key] = label, note
    misses = [r for r in details if not r["correct"]]
    assert set(labels) == {r["key"] for r in misses} and len(labels) == 70
    OUT.mkdir(exist_ok=True)
    local = ARC / "paired_review_contexts.json"
    local.write_text(json.dumps(misses, ensure_ascii=False), encoding="utf8")
    rows = []
    for d in misses:
        label, note = labels[d["key"]]
        alternate = []
        for arm in ("fusion", "tiered", "window", "mmr", "graph", "profiles", "mixed", "episodes"):
            result = read(ARC / "cases" / f"{d['sample']}-{d['derived_index']}-{arm}.json")
            if result["judge"]["correct"]:
                alternate.append(arm)
        rows.append(dict(sample=d["sample"], derived_index=d["derived_index"],
                         original_index=d["original_index"], category=d["category"],
                         review=label, diagnosis=note, citation_coverage=d["coverage"],
                         cited_in_context=d["present"], cited_missing=d["missing"],
                         full_correct=d["full_correct"], other_correct=" ".join(alternate),
                         question=d["question"], reference=d["reference"], prediction=d["prediction"],
                         judge_rationale=d["rationale"], judge_uncertain=d["uncertain"],
                         full_answer=d["full_prediction"], reader_tokens=d["tokens"], cap=d["budget"],
                         citations="\n".join(d["sources"].values()), delivered_ids=" ".join(d["source_ids"])))
    write_csv("misses.csv", rows)
    focus = [r for r in rows if r["review"] == "retrieval" and r["full_correct"]]
    write_csv("retrieval-checks.csv", focus)
    totals = []
    for field in ("review", "citation_coverage", "category", "sample"):
        for key in sorted({r[field] for r in rows}):
            subset = [r for r in rows if r[field] == key]
            totals.append(dict(group=field, value=key, misses=len(subset),
                full_correct=sum(r["full_correct"] for r in subset),
                another_memory_correct=sum(bool(r["other_correct"]) for r in subset),
                all_cited=sum(r["citation_coverage"]=="all" for r in subset)))
    write_csv("summary.csv", totals)
    print(Counter(r["review"] for r in rows))
    print(Counter((bool(r["other_correct"]),r["full_correct"]) for r in rows))
    print(Counter((r["correct"],r["full_correct"]) for r in details))
    print(Counter((r["coverage"],r["correct"]) for r in details))
    print(Counter((r["category"],r["correct"]) for r in details))


if __name__=="__main__":
    report()

