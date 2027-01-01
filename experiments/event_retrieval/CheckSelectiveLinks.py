"""Audit C2 position-level changes and recompute coverage from the local cache."""
import csv

from experiments.event_retrieval.SelectiveLinks import DEST, MODES, a5, d1


def main():
    with (DEST / "cases.csv").open(encoding="utf8") as f:
        records = list(csv.DictReader(f))
    rows = {(r["sid"], int(r["index"]), r["mode"]):r for r in records}
    assert len(rows) == len(records) == 1000
    source = a5.read(a5.ROOT / "data/locomo/locomo10.json")
    by_sid = {s["sample_id"]:s for s in source}
    rankings = a5.read(a5.ROOT / "instance/c2/rankings.json")
    assert len(rankings) == 200
    for original in rankings:
        sid, j = original["sid"], original["index"]
        qa = by_sid[sid]["qa"][j]
        base = set(original["ids"])
        gold = set(" ".join(qa.get("evidence", [])).split()) if qa["category"] != 5 else set()
        for mode in MODES:
            row = rows.pop((sid, j, mode))
            added, removed = set(row["added"].split()), set(row["removed"].split())
            assert removed <= base and added.isdisjoint(base)
            new = (base-removed) | added
            assert len(new & gold) == int(row["found"])
            assert int(row["gained"]) == len(added & gold)
            assert int(row["lost"]) == len(removed & gold)
            assert str(int(gold <= new) if gold else "") == row["complete"]
            assert int(row["tokens"]) <= d1.CAP
            if mode == "unlinked":
                assert base == new and int(row["tokens"]) == original["tokens"]
    assert not rows
    print("Verified all 1000 C2 source-level comparisons.")


if __name__ == "__main__":
    main()
