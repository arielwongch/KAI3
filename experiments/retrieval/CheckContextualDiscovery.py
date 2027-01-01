"""Reconstruct A53 evidence metrics from exported positions and A52 references."""
from pathlib import Path
import csv
from collections import Counter

BASE = Path(__file__).resolve().parents[2]/"weekly result/2026-12-28"


def read(path):
    with path.open(encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def positions(row, key):
    return set(row[key].split())


def check(rows, ref):
    base = positions(ref,"initial")
    gold = positions(ref,"marks")
    hidden = positions(ref,"absent")
    expected = (base - positions(ref,"removed")) | positions(ref,"added")
    hits = positions(rows["blend"],"hits")
    assert len(hits) <= 4 and hits.isdisjoint(base | positions(ref, "shortlist"))
    for mode,r in rows.items():
        added = positions(r,"added")
        removed = positions(r,"removed")
        slate = positions(r,"shortlist")
        proposed = hits if mode != "mixed" else set()
        keep = (base - removed) | added
        assert positions(r,"hits") == proposed
        assert positions(r,"initial")==base and positions(r,"marks")==gold
        assert len(slate)==8 and base.isdisjoint(slate) and added<=slate
        assert len(added)<=3 and removed<=base
        assert int(r["reader"])<=3200 and int(r["incoming"])<=800
        assert hidden == positions(r,"absent")
        assert int(r["discovered"])==len(proposed & hidden)
        assert int(r["admitted"])==len(slate & hidden)
        assert int(r["packed"])==len(keep & hidden)
        assert int(r["extra"])==len(proposed)
        assert int(r["extra_admitted"])==len(proposed & slate)
        assert int(r["extra_packed"])==len(proposed & keep)
        assert int(r["required"])==len(gold) and int(r["found"])==len(gold & keep)
        assert int(r["complete"])==int(gold<=keep)
        assert int(r["available"])==int(gold<=base|slate)
        assert int(r["wins"])==int(gold<=keep and not gold<=expected)
        assert int(r["losses"])==int(gold<=expected and not gold<=keep)
        assert positions(r,"gained")==gold & (keep-expected)
        assert positions(r,"lost")==gold & (expected-keep)
        if mode == "mixed":
            assert keep==expected
    return hidden,hits


def main():
    controls = {r["key"]:r for r in read(BASE/"a52/cases.csv") if r["mode"]=="mixed"}
    rows = read(BASE/"a53/cases.csv")
    depth = {(r["key"],r["position"]):r for r in read(BASE/"a53/depth.csv")}
    assert len(controls)==64 and len(rows)==256 and len(depth)==13
    histogram = Counter()
    for key, ref in controls.items():
        variants = {r["mode"]:r for r in rows if r["key"]==key}
        assert set(variants)=={"mixed","raw","blend","anchor"}
        hidden,hits = check(variants,ref)
        for p in hidden:
            rank = depth.pop((key,p))["rank"]
            assert (p in hits)==bool(rank and int(rank)<=4)
            histogram[rank or "absent"] += 1
    assert not depth
    summary = read(BASE/"a53/summary.csv")
    assert len(summary)==4
    for s in summary:
        batch = [r for r in rows if r["mode"]==s["mode"]]
        assert len(batch)==int(s["n"])==64
        for metric in s.keys()-{"mode","n","mean_key_ms","mean_score_ms"}:
            assert int(s[metric]) == sum(int(r[metric]) for r in batch)
    print("Verified 256 packs and 4 summary rows. Hidden ranks", histogram)


if __name__ == "__main__":
    main()
