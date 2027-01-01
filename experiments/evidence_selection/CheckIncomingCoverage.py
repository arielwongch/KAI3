"""Cross-check A49 results against A47 annotated positions and A48 feasibility."""
import csv
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "weekly result"
A47 = ROOT / "2026-12-26" / "soft-shortlist"
A48 = ROOT / "2026-12-26" / "packing-ceiling"
DEST = ROOT / "2026-12-27" / "a49"


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main():
    baseline = {(r["group"], r["key"]): r for r in read(A47 / "cases.csv") if r["mode"] == "mixed"}
    marks = defaultdict(dict)
    for r in read(A47 / "marks.csv"):
        if r["mode"] == "mixed":
            marks[r["group"], r["key"]][r["position"]] = r
    matched = {(r["key"], r["position"]) for r in read(A47 / "matched.csv") if r["mode"] == "mixed"}
    assert len(matched) == 9
    feasible = {(r["group"], r["key"]) for r in read(A48 / "misses.csv")
                if r["repair"] in {"incoming", "either"}}
    rows = read(DEST / "cases.csv")
    assert len(rows) == len(baseline) * 4 == 824
    selected = {}
    for r in rows:
        key = r["group"], r["key"]
        if r["mode"] == "mixed":
            assert baseline[key]["positions"] == r["added"]
            assert baseline[key]["reader"] == r["reader"]
        assert int(r["incoming"]) <= 800 and int(r["reader"]) <= 3200
        assert len(r["added"].split()) <= 3
        assert not int(r["wins"]) or key in feasible
        retained = {p for p, m in marks[key].items() if m["prior"] == "1"} - set(r["removed"].split())
        ids = retained | set(r["added"].split())
        selected[r["mode"], *key] = ids
        assert len(ids.intersection(marks[key])) == int(r["found"])
        assert (set(marks[key]) <= ids) == bool(int(r["complete"]))
        before = {p for p, m in marks[key].items() if m["selected"] == "1"}
        assert before - ids == set(r["lost_marks"].split())
        assert ids.intersection(marks[key])-before == set(r["gained_marks"].split())
    assert len(selected) == len(rows)
    for mode in ("mixed", "users", "protected", "strict"):
        for group in ("stress", "indirect_stress"):
            restored = sum(pos in selected[mode, group, k] for k, pos in matched)
            print(mode, group, "aligned", restored, "/", len(matched))
    print("Verified", len(rows), "rows")


if __name__ == "__main__":
    main()
