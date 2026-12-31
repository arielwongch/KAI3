"""Reconcile A52 position-level outcomes against frozen A47 and A48 artifacts."""
from collections import defaultdict
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "weekly result"
OLD = ROOT / "2026-12-26"
NEW = ROOT / "2026-12-28/a52"


def read(path):
    with path.open(encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def ids(row, field):
    return set(row[field].split())


def main():
    refs = defaultdict(dict)
    for row in read(OLD/"soft-shortlist/marks.csv"):
        if row["mode"] == "mixed" and row["group"] == "multi-session":
            refs[row["key"]][row["position"]] = row
    failures = {r["key"]:r for r in read(OLD/"packing-ceiling/misses.csv")
                if r["group"] == "multi-session"}
    assert len(refs) == 64 and len(failures) == 19
    rows = read(NEW/"cases.csv")
    lookup = {(r["key"], r["mode"]):r for r in rows}
    assert len(rows) == len(lookup) == 256
    for key, info in refs.items():
        gold = set(info)
        initial = {p for p,r in info.items() if int(r["prior"])}
        selected = {p for p,r in info.items() if int(r["selected"])}
        missing = {p for p,r in info.items() if r["status"] == "pool"}
        offered = {p for p,r in info.items() if r["status"] in ("packing", "recovered")}
        for mode in ("mixed", "compete", "reserve", "in_pool"):
            r = lookup[key, mode]
            assert r["reason"] == failures.get(key, {}).get("reason", "complete")
            assert ids(r, "marks")==gold and ids(r, "absent")==missing
            prior = ids(r, "initial")
            incoming = ids(r, "added")
            removed = ids(r, "removed")
            shortlist = ids(r, "shortlist")
            hits = ids(r, "hits")
            keep = (prior - removed) | incoming
            assert prior & gold == initial and removed <= prior
            assert not prior & (shortlist | hits)
            assert len(shortlist)==8 and incoming <= shortlist and len(incoming)<=3
            assert len(hits)<=4 and not (hits & ids(lookup[key,"mixed"], "shortlist"))
            if mode == "mixed":
                assert keep & gold == selected and shortlist & gold == offered
            assert int(r["found"]) == len(keep & gold)
            assert int(r["discovered"]) == len(missing & hits)
            assert int(r["admitted"]) == len(missing & shortlist)
            assert int(r["packed"]) == len(missing & keep)
            assert int(r["available"]) == int(gold <= prior | shortlist)
            assert int(r["complete"]) == int(gold <= keep)
            assert int(r["complete"]) <= int(r["feasible"]) <= int(r["available"])
            assert ids(r,"lost")==selected-keep and ids(r,"gained")==gold & keep-selected
            assert int(r["wins"]) == int(gold <= keep and gold != selected)
            assert int(r["losses"]) == int(gold == selected and not gold <= keep)
    summary = read(NEW/"summary.csv")
    assert len(summary)==24
    for group in summary:
        batch = [r for r in rows if r["mode"]==group["mode"] and group["reason"] in ("all", r["reason"])]
        assert len(batch)==int(group["n"])
        for k in ("lex_ms", "score_ms"):
            assert float(group["mean_"+k]) == round(sum(float(r[k]) for r in batch)/len(batch), 2)
        for k in group.keys() - {"mode", "reason", "n", "mean_lex_ms", "mean_score_ms"}:
            assert int(group[k]) == sum(int(r[k]) for r in batch)
    print("Verified 256 packs, 64 controls and 24 summary groups")


if __name__ == "__main__":
    main()
