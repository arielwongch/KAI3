"""C6 check. Independently map saved pair indices back to raw annotated turns."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT/"weekly result/2026-12-29/c6"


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
    assert len(refs)==36 and len(rows)==108
    index = {(r["key"],r["mode"]):r for r in rows}
    assert len(index)==108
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
        promoted = positions(r["promoted"])
        pool = positions(r["top6"])
        added = positions(r["added"])
        assert not (added & pool)
        assert not promoted or len(promoted)==2 and promoted <= pool|added
        assert int(r["retained"])==int(bool(promoted) and promoted<=chosen)
        assert int(r["calls"])==1+int(bool(r["query_side"]))
        if r["mode"]=="target" and not r["query_side"]:
            assert not added and chosen == positions(index[key,"pack"]["packed"])
        if r["mode"]!="target":
            assert not added and not r["query_side"]
        if r["mode"]=="always":
            continue
        for mode in (["always","pack"] if r["mode"]=="target" else ["always"]):
            control = positions(index[key,mode]["packed"])
            if chosen==control:
                continue
            diffs.append(dict(key=key,group=r["group"],mode=r["mode"],control=mode,
                              required=len(gold),prefix_marks=count(head),
                              gained=count(chosen-control),lost=count(control-chosen),
                              added=" ".join(map(str,sorted(chosen-control))),
                              removed=" ".join(map(str,sorted(control-chosen))),
                              changed_evidence=" ".join(str(j) for j,_ in sorted(gold) if j in chosen^control)))
    candidates = values("candidates.csv")
    pools = {}
    for c in candidates:
        key, j = c["key"], int(c["pair"])
        gold = labels[key]
        assert int(c["marked"])==sum(i==j for i,_ in gold)
        pool = pools.setdefault(key,{})
        assert j not in pool
        pool[j] = int(c["cost"])
    for key in refs:
        target = index[key,"target"]
        if target["split"]=="1":
            assert set(pools[key])==positions(target["top6"])|positions(target["added"])
            for mode in ("pack","target"):
                promoted = positions(index[key,mode]["promoted"])
                assert sum(pools[key][j] for j in promoted)<=int(target["remaining"])
    summaries = values("summary.csv")
    assert len(summaries)==16
    for s in summaries:
        group = [r for r in rows if s["mode"]==r["mode"] and s["group"] in ("all", r["group"])]
        assert len(group)==int(s["n"])
        for field in ("complete","found","required","calls","split","chosen","retained","tokens"):
            assert sum(int(r[field]) for r in group)==int(s[field])
        controls = [index[r["key"],s["control"]] for r in group]
        assert sum(a["packed"]!=b["packed"] for a,b in zip(group,controls))==int(s["changed"])
        delta = [int(a["complete"])-int(b["complete"]) for a,b in zip(group,controls)]
        assert [delta.count(x) for x in (1,-1,0)]==[int(s[k]) for k in ("wins","losses","ties")]
    with (DEST/"changes.csv").open("w",encoding="utf8",newline="") as f:
        writer=csv.DictWriter(f, fieldnames="key group mode control required prefix_marks gained lost added removed changed_evidence".split())
        writer.writeheader()
        writer.writerows(diffs)
    print("Checked",len(rows),"outcomes and",len(summaries),"summary rows")


if __name__=="__main__":
    main()
