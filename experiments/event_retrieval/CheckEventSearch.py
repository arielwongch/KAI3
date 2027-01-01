"""C5 check. Independently map saved pair indices back to raw annotated turns."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT/"weekly result/2026-12-28/c5"


def load(path):
    with path.open(encoding="utf8") as f:
        return json.load(f)


def values(name):
    with (DEST/name).open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def positions(s):
    return set(map(int, s.split()))


def main():
    labels = {}
    depth = {}
    for case in load(ROOT/"data/longmemeval/longmemeval_s_cleaned.json"):
        pairs = [turns[i:i+2] for turns in case["haystack_sessions"]
                 for i in range(0,len(turns),2)]
        key = case["question_id"]
        labels[key] = {(j,k) for j,pair in enumerate(pairs)
                       for k,e in enumerate(pair) if e.get("has_answer") is True}
        depth[key] = len(pairs)
    rows = values("cases.csv")
    refs = {r["key"]:r for r in rows if r["mode"]=="always"}
    assert len(refs)==36 and len(rows)==180
    diffs = []
    for r in rows:
        key = r["key"]
        chosen = positions(r["packed"])
        base = positions(refs[key]["packed"])
        head = positions(r["prefix"])
        assert positions(refs[key]["prefix"]) == head <= chosen <= set(range(depth[key]))
        assert int(r["tokens"]) <= 3200 and r["changed"] == str(int(chosen!=base))
        gold = labels[key]
        def count(group):
            return sum(j in group for j,_ in gold)
        gained, lost = count(chosen-base), count(base-chosen)
        assert len(gold)==int(r["required"]) and count(chosen)==int(r["found"])
        assert int(count(chosen)==len(gold))==int(r["complete"])
        assert gained==int(r["gained"]) and lost==int(r["lost"])
        if r["mode"]=="reserve" and (gained or lost):
            diffs.append(dict(key=key,group=r["group"], required=len(gold),prefix_marks=count(head),
                              gained=gained,lost=lost,left_score=r["left_score"],right_score=r["right_score"],
                              added=" ".join(map(str,sorted(chosen-base))),
                              removed=" ".join(map(str,sorted(base-chosen))),
                              changed_evidence=" ".join(str(j) for j,_ in sorted(gold) if j in chosen^base)))
    for s in values("summary.csv"):
        group = [r for r in rows if s["mode"]==r["mode"] and s["group"] in ("all", r["group"])]
        for field in ("complete","found","required","changed","gained","lost","calls","split","active","reserve","retained"):
            assert sum(int(r[field]) for r in group)==int(s[field])
        delta = [int(r["complete"])-int(refs[r["key"]]["complete"]) for r in group]
        assert [delta.count(x) for x in (1,-1,0)]==[int(s[k]) for k in ("wins","losses","ties")]
    with (DEST/"changes.csv").open("w",encoding="utf8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(diffs[0]))
        writer.writeheader()
        writer.writerows(diffs)
    print("Checked",len(rows),"outcomes. Mark changes:",len(diffs))


if __name__=="__main__":
    main()
