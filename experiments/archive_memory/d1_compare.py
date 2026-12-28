"""Match C1 and D1 on the same LoCoMo cases and audit D1's lookup gate."""
import csv
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "weekly result/2026-12-27"


def read(track):
    with (RESULTS / track / "cases.csv").open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def main():
    adjacency = {(f"{r['sid']}-{r['index']}", r["mode"]): r for r in read("c1")}
    assert len(adjacency) == 800
    lookup = {(r["dataset"], r["key"], r["mode"]): r for r in read("d1")}
    assert len(lookup) == 1000
    changes = []
    for (dataset, key, mode), base in lookup.items():
        if mode != "single":
            continue
        hits = {}
        for arm in ("single", "always", "selective", "targeted"):
            r = lookup[dataset, key, arm]
            assert int(r["found"])-int(base["found"]) == int(r["gained"])-int(r["lost"])
            assert int(r["tokens"]) <= 3200 and int(r["first_tokens"]) <= 2400
            assert int(r["found"]) >= int(r["prefix_found"])
            assert r["required"] == base["required"]
            hits[arm] = r["complete"]
        called = int(lookup[dataset, key, "selective"]["calls"])
        assert hits["selective"] == hits["always" if called else "single"]
        if dataset == "LoCoMo":
            control = adjacency[key, "unlinked"]
            assert all(control[f] == base[f] for f in ("found", "required", "complete", "tokens"))
            hits.update({arm: adjacency[key, arm]["complete"] for arm in ("linked","adjacent")})
        if base["complete"] and len(set(hits.values())) > 1:
            changes.append(dict(dataset=dataset, key=key, required=base["required"], called=called, **hits))
    with (RESULTS/"lookup-changes.csv").open("w",encoding="utf8",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=["dataset","key","required","called","single","always",
                                            "selective","targeted","linked","adjacent"])
        writer.writeheader()
        writer.writerows(changes)
    print("Checked 200 LoCoMo controls and 250 lookup decisions.", len(changes), "discordant rows.")


if __name__ == "__main__":
    main()
