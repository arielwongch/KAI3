"""A27 offline policy replay. Route before reading any control outcomes."""
import csv
from collections import defaultdict
from statistics import mean

from experiments.speaker_routing import SpeakerRouter as router
from experiments.speaker_routing.SpeakerRouter import DEST, A26, lp

POLICIES = ("pair_keyword", "user_first", "routed")


def read(name):
    with name.open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def write(name, rows):
    with (DEST / name).open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def compare(group, cases, clues, routes):
    by_id = defaultdict(dict)
    for r in cases:
        assert r["mode"] not in by_id[r["key"]]
        by_id[r["key"]][r["mode"]] = r
    marks = defaultdict(list)
    for r in clues:
        marks[r["key"]].append(r)
    assert marks.keys() == by_id.keys()
    rows = []
    for key, controls in by_id.items():
        decision = routes[key]
        assert set(controls) == {"prior", "pair_keyword", "user_first"}
        for policy in POLICIES:
            mode = decision["route"] if policy == "routed" else policy
            row = controls[mode]
            assert len(marks[key]) == int(row["required"])
            assert sum(int(m[mode]) for m in marks[key]) == int(row["found"])
            assert int(row["complete"]) == (row["required"] == row["found"])
            assert int(row["reader"]) <= 3200 and int(row["incoming"]) <= 800
            assistant = [m for m in marks[key] if m["speaker"] == "assistant" and not int(m["prior"])]
            rows.append(dict(group=group, key=key, kind=row["kind"], policy=policy, route=mode,
                             reason=decision["reason"] if policy == "routed" else "control",
                             assistant_missing=len(assistant),
                             assistant_recovered=sum(int(m[mode]) for m in assistant),
                             **{k: int(row[k]) for k in ("required", "found", "complete", "recovered",
                                                        "evicted", "incoming", "reader")},
                             context=row["context"]))
    return rows


def summarize(group, rows):
    results = []
    for policy in POLICIES:
        batch = [r for r in rows if r["policy"] == policy]
        totals = {k: sum(r[k] for r in batch) for k in
                  ("required", "found", "complete", "recovered", "evicted", "assistant_missing",
                   "assistant_recovered")}
        results.append(dict(group=group, policy=policy, n=len(batch),
                            pair_routes=sum(r["route"] == "pair_keyword" for r in batch), **totals,
                            mean_reader=round(mean(r["reader"] for r in batch), 2),
                            mean_incoming=round(mean(r["incoming"] for r in batch), 2)))
    return results


def main():
    router.main()
    routes = {r["key"]: r for r in read(DEST / "routes.csv")}
    manifest = lp.read(A26 / "cohort.json")
    rows, summary = [], []
    for group, cases, marks in (("primary", "cases", "clues"),
                                ("reserve", "assistant-reserve", "assistant-clues"),
                                ("stress", "stress-cases", "stress-clues")):
        batch = compare(group, read(A26 / (cases+".csv")), read(A26 / (marks+".csv")), routes)
        expected = {"primary": manifest["selected"], "reserve": manifest["assistant_reserve"],
                    "stress": [r["key"] for r in rows if r["kind"] == "single-session-assistant"]}[group]
        assert {r["key"] for r in batch} == set(expected)
        rows.extend(batch)
        summary.extend(summarize(group, batch))
        if group == "primary":
            for kind in manifest["quotas"]:
                summary.extend(summarize(kind, [r for r in batch if r["kind"] == kind]))
    write("cases.csv", rows)
    write("summary.csv", summary)
    primary = next(r for r in summary if r["group"] == "primary" and r["policy"] == "routed")
    stress = next(r for r in summary if r["group"] == "stress" and r["policy"] == "routed")
    assert stress["assistant_missing"] == 21
    print(primary, stress)
    print("Passed", primary["complete"] >= 35 and primary["evicted"] <= 2
          and stress["assistant_recovered"] >= 16)


if __name__ == "__main__":
    main()
