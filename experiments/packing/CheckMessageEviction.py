"""Reconstruct A51 mark sets and compare with A47-A50 artifacts using only CSVs."""
from collections import defaultdict
from experiments.packing.CheckEvictionCosts import read, key, ROOT, A47, A48, DEST as A50

DEST = ROOT / "2026-12-27/a51"


def main():
    baseline = {key(r):r for r in read(A50/"cases.csv") if r["mode"] == "mixed"}
    marks = defaultdict(dict)
    for r in read(A47/"marks.csv"):
        if r["mode"] == "mixed":
            marks[key(r)][r["position"]] = r
    limits = {key(r):r for r in read(A48/"misses.csv")}
    rows = read(DEST/"cases.csv")
    assert len(rows) == 824 and len(baseline) == 206
    modes = ("mixed", "protected", "peak", "sum")
    assert {(r["mode"],key(r)) for r in rows} == {(m,k) for m in modes for k in baseline}
    batches = defaultdict(list)
    for r in rows:
        k = key(r)
        b = baseline[k]
        if r["mode"] == "mixed":
            assert all(r[f] == b[f] for f in b.keys() & r.keys())
        incoming, dropped = (set(r[f].split()) for f in ("added","removed"))
        assert incoming.isdisjoint(dropped) and len(incoming)<=3
        assert int(r["incoming"])<=800 and int(r["reader"])<=3200
        assert len(dropped)==len(r["individual_gains"].split())<=2
        assert bool(dropped) == bool(r["pair_gain"])
        assert int(r["changed_victim"]) == (r["removed"] != b["removed"])
        assert int(r["changed"]) == (r["removed"] != b["removed"] or r["added"] != b["added"])
        gold = marks[k].keys()
        old = {i for i,m in marks[k].items() if m["prior"]=="1"}
        before = {i for i,m in marks[k].items() if m["selected"]=="1"}
        replies = {i for i,m in marks[k].items() if m["speaker"]=="assistant" and i not in old}
        after = (old-dropped) | (gold & incoming)
        assert len(after) == int(r["found"]) and len(gold) == int(r["required"])
        assert int(r["complete"]) == (after == gold)
        assert int(r["wins"]) == (after == gold and before != gold)
        assert int(r["losses"]) == (before == gold and after != gold)
        assert len(old & dropped) == int(r["evicted_marks"])
        assert len(gold & incoming) == int(r["recovered"])
        assert after-before == set(r["gained_marks"].split())
        assert before-after == set(r["lost_marks"].split())
        assert len(after & replies) == int(r["restored"])
        assert len((before-after) & replies) == int(r["lost_replies"])
        if k in limits:
            assert len(after) <= int(limits[k]["ceiling"])
        batches[r["group"],r["mode"]].append(r)
    summaries = read(DEST/"summary.csv")
    for s in summaries:
        group = batches.pop((s["group"],s["mode"]))
        assert int(s["n"]) == len(group)
        for f in s.keys()-{"group","mode","n","mean_encode_ms"}:
            assert int(s[f]) == sum(int(r[f]) for r in group)
        assert float(s["mean_encode_ms"]) == round(sum(float(r["encode_ms"]) for r in group)/len(group),2)
    assert not batches
    print("Verified", len(rows), "contexts and", len(summaries), "summary rows")


if __name__ == "__main__":
    main()
