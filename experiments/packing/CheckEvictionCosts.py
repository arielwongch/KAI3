"""A50 cross-check restricted to prior A47-A49 artifacts and the exported A50 CSVs."""
from collections import defaultdict
from pathlib import Path
import csv


ROOT = Path(__file__).resolve().parents[2] / "weekly result"
A47 = ROOT / "2026-12-26/soft-shortlist"
A48 = ROOT / "2026-12-26/packing-ceiling"
A49 = ROOT / "2026-12-27/a49"
DEST = A49.parent / "a50"


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def key(r):
    return r["group"], r["key"]


def main():
    baseline = {key(r): r for r in read(A49 / "cases.csv") if r["mode"] == "mixed"}
    marks = defaultdict(dict)
    for r in read(A47 / "marks.csv"):
        if r["mode"] == "mixed":
            marks[key(r)][r["position"]] = r
    matched = {(r["key"], r["position"]) for r in read(A47 / "matched.csv") if r["mode"] == "mixed"}
    assert len(matched) == 9
    limits = {key(r): r for r in read(A48 / "misses.csv")}
    rows = read(DEST / "cases.csv")
    assert len(rows) == len(baseline) * 4 == 824
    selected = {}
    totals = defaultdict(lambda: defaultdict(int))
    summary = read(DEST / "summary.csv")
    for r in rows:
        k = key(r)
        mode = r["mode"]
        base = baseline[k]
        if mode == "mixed":
            for name in ("added", "removed", "reader", "incoming", "found", "complete", "restored"):
                assert base[name] == r[name]
        assert int(r["incoming"]) <= 800 and int(r["reader"]) <= 3200
        added, removed = (set(r[name].split()) for name in ("added", "removed"))
        assert len(added) <= 3 and len(removed) <= 2
        if mode == "no_eviction":
            assert not removed
        prior = {p for p, m in marks[k].items() if m["prior"] == "1"}
        required = set(marks[k])
        found = required & ((prior - removed) | added)
        selected[mode, *k] = found
        assert len(found) == int(r["found"])
        assert (required == found) == bool(int(r["complete"]))
        assert len(prior & removed) == int(r["evicted_marks"])
        assert len(required & added) == int(r["recovered"])
        assert all(1 <= int(marks[k][p]["rank"]) <= 8 for p in required & added)
        before = {p for p, m in marks[k].items() if m["selected"] == "1"}
        assert before - found == set(r["lost_marks"].split())
        assert found - before == set(r["gained_marks"].split())
        if k in limits:
            assert len(found) <= int(limits[k]["ceiling"])
            if required == found and limits[k]["repair"] == "joint":
                assert base["added"] != r["added"] and base["removed"] != r["removed"]
        sums = totals[r["group"], mode]
        sums["n"] += 1
        for field in list(summary[0])[3:]:
            sums[field] += int(r[field])
    assert len(selected) == len(rows)
    assert len(totals) == len(summary)
    for row in summary:
        assert all(int(row[f]) == count for f, count in totals[row["group"], row["mode"]].items())
    for mode in ("mixed", "per_message", "strongest", "no_eviction"):
        for group in ("stress", "indirect_stress"):
            print(mode, group, sum(pos in selected[mode, group, k] for k, pos in matched), "/9")
    print("Verified", len(rows), "rows")


if __name__ == "__main__":
    main()
