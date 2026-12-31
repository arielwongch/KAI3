"""Reconstruct A54 evidence metrics using exported positions and A53 controls."""
from pathlib import Path
import csv

BASE = Path(__file__).resolve().parents[2]/"weekly result"
DEST = BASE/"2026-12-29/a54"


def read(path):
    with path.open(encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def positions(row, key):
    return set(row[key].split())


def check(row, ref):
    base = positions(ref,"initial")
    slate = positions(ref,"shortlist")
    gold = positions(ref,"marks")
    expected = (base - positions(ref,"removed")) | positions(ref,"added")
    added, removed = positions(row,"added"), positions(row,"removed")
    assert positions(row,"initial")==base and positions(row,"marks")==gold
    assert positions(row,"shortlist")==slate and len(slate)==8 and slate.isdisjoint(base)
    assert added<=slate and len(added)<=3 and removed<=base
    keep = (base - removed) | added
    sessions = dict(zip(row["shortlist"].split(),row["shortlist_sessions"].split(),strict=True))
    active = {sessions[i] for i in added}
    novel = active - positions(row,"initial_sessions")
    assert int(row["distinct_pair"]) == int(len(active)>=2)
    assert int(row["novel_pair"]) == int(len(novel)>=2)
    assert 0 <= float(row["bonus"]) <= 1
    if row["mode"] == "control":
        assert keep==expected and float(row["bonus"])==0
    elif not int(row[row["mode"]+"_pair"]):
        assert float(row["bonus"])==0
    assert int(row["reader"])<=3200 and int(row["raw"])<=3200 and int(row["incoming"])<=800
    assert int(row["required"])==len(gold) and int(row["found"])==len(gold & keep)
    assert int(row["complete"])==int(gold<=keep)
    assert int(row["available"])==int(gold<=base|slate)
    assert int(row["wins"])==int(gold<=keep and not gold<=expected)
    assert int(row["losses"])==int(gold<=expected and not gold<=keep)
    assert int(row["changed"])==int(keep!=expected)
    assert positions(row,"gained")==gold & (keep-expected)
    assert positions(row,"lost")==gold & (expected-keep)
    assert int(row["gains"])==len(positions(row,"gained"))
    assert int(row["drops"])==len(positions(row,"lost"))
    best = (base - positions(row,"best_removed")) | positions(row,"best_added")
    assert positions(row,"best_added")<=slate and positions(row,"best_removed")<=base
    assert int(row["feasible"])==int(gold<=best)==int(ref["feasible"])
    assert int(row["max_marks"])==len(gold & best)==int(ref["max_marks"])>=len(gold & keep)


def main():
    refs = {(r["mode"],r["key"]):r for r in read(BASE/"2026-12-28/a53/cases.csv")
            if r["mode"] in {"raw","mixed"}}
    rows = read(DEST/"cases.csv")
    summaries = read(DEST/"summary.csv")
    assert len(rows)==384 and len(refs)==128 and len(summaries)==6
    groups = {(s,m) for s in ("raw","mixed") for m in ("control","novel","distinct")}
    for s in summaries:
        groups.remove((s["slate"],s["mode"]))
        batch = [r for r in rows if r["slate"]==s["slate"] and r["mode"]==s["mode"]]
        assert len(batch)==int(s["n"])==len({r["key"] for r in batch})==64
        for r in batch:
            check(r, refs[r["slate"],r["key"]])
        for metric in s.keys()-{"slate","mode","n"}:
            assert int(s[metric])==sum(int(r[metric]) for r in batch)
    print("Verified 384 contexts against 128 A53 controls and six summaries.")


if __name__ == "__main__":
    main()
