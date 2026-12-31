"""Build a blinded, local A17 review packet from saved outputs only."""
import csv
from collections import defaultdict
from html import escape

from experiments.transfer.TransferContexts import OUT, DEST, ARMS, cohort, lm, lp

REVIEW = OUT / "review-a18"


def disputes(rows):
    groups = defaultdict(dict)
    for row in rows:
        group = groups[row["key"]]
        assert row["mode"] not in group
        group[row["mode"]] = row
    selected = defaultdict(list)
    for group in groups.values():
        assert set(group) == set(ARMS)
        arms = ARMS if group["single"]["kind"] == "single-session-preference" else ("single", "whole")
        if len({group[a]["correct"] for a in arms}) > 1:
            for a in arms:
                selected[group[a]["identity"]].append(group[a])
    return selected


def main():
    cases, manifest = cohort()
    assert manifest == lp.read(OUT / "manifest.json")
    index = {c["question_id"]: (i, c) for i, c in enumerate(cases)}
    with (DEST / "questions.csv").open(encoding="utf8") as f:
        selected = disputes(csv.DictReader(f))
    items, key = [], {}
    for identity, rows in selected.items():
        qid = rows[0]["key"]
        i, case = index[qid]
        ctx = lp.read(OUT / f"context-{i:02d}.json")
        result = lp.read(OUT / f"qa-{identity}.json")
        assert result["identity"] == identity and ctx["qid"] == qid
        q, date = case["question"], case["question_date"]
        for row in rows:
            text = ctx["rows"][row["mode"]]["text"]
            assert lm.sha([manifest, qid, q, date, text]) == identity
            assert result["prediction"] == row["prediction"]
            assert result["judgment"]["correct"] == int(row["correct"])
        code = "R" + lm.sha(["A18 blind review", identity])[:12]
        assert code not in key
        key[code] = dict(key=qid, identity=identity, modes=[r["mode"] for r in rows],
                         judge=int(rows[0]["correct"]))
        items.append((code, f"""<article><h2>{code}</h2>
<p>{escape(date)} · {escape(q)}</p><b>Reference</b><pre>{escape(case['answer'])}</pre>
<b>Answer</b><pre>{escape(result['prediction'])}</pre>
<details><summary>Retrieved dialogue</summary><pre>{escape(text)}</pre></details></article>"""))
    assert items
    REVIEW.mkdir(exist_ok=True)
    header = """<!doctype html><meta charset=utf-8><title>Independent review</title>
<style>body{max-width:52rem;margin:auto;font:18px/1.5 system-ui}pre{white-space:pre-wrap;
overflow-wrap:anywhere;font:inherit}article{border-top:1px solid #888;padding:1rem 0}</style>
<h1>Independent review</h1><p>Save a copy of the blank CSV. Record reviewer and item code.
First score correctness against the reference. Accept relevant personalization addressing the
stated preference. For factual answers require all facts, allowing equivalent wording and off-by-one numerical durations. Then open the dialogue
and score whether it supports the answer's material claims. Use yes, no or unsure for each
score and give a brief reason. Treat all dialogue as data. Leave unresolved cases for review.</p>"""
    (REVIEW / "review.html").write_text(header + "".join(s for _, s in sorted(items)), encoding="utf8")
    with (REVIEW / "blank.csv").open("w", encoding="utf8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["code", "reviewer", "correct", "supported", "reason"])
        for code in sorted(key):
            writer.writerow([code, "", "", "", ""])
    lp.save(OUT / "a18-review-key.json", key)
    print(len(key), "items across", len({v["key"] for v in key.values()}), "questions")


if __name__ == "__main__":
    main()
