"""Separate router flips from changed rankings on matched query rewrites."""
import csv

from experiments.speaker_routing.ParaphraseTransfer import DEST, OUT, freeze, ROUTERS, a5, lm, lp, original
from experiments.transfer.FreshUserAudit import audit
from experiments.speaker_routing.SpeakerRouteEval import read

ARMS = ("pair_keyword", "user_first")


def write(name, rows):
    with (DEST / name).open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def probe(group, target, first, second, fn):
    a, b = fn(first)[0], fn(second)[0]
    scored = target in ARMS
    return dict(group=group, target=target, original=a, rewrite=b, flip=int(a != b),
                scored=int(scored), correct=int(a == target)+int(b == target) if scored else "",
                both_correct=int(a == b == target) if scored else "")


def probes():
    rows = []
    for i, item in enumerate(lp.read(DEST / "probes.json"), 1):
        for name, fn in ROUTERS.items():
            rows.append(dict(item=i, router=name, **probe(*item, fn)))
    write("probe-results.csv", rows)
    for name in ROUTERS:
        for group in dict.fromkeys(r["group"] for r in rows):
            batch = [r for r in rows if r["router"] == name and r["group"] == group]
            print(name, group, len(batch), sum(r["flip"] for r in batch),
                  sum(r["correct"] for r in batch if r["scored"]))


def compare(records, routes, group, key):
    rows = []
    for policy in (*ARMS, *ROUTERS):
        old, new = [routes[v][policy] if policy in ROUTERS else policy for v in ("original", "rewrite")]
        before = records["original"][old]
        fixed = records["rewrite"][old]
        after = records["rewrite"][new]
        a, b, c = (int(r["complete"]) for r in (before, fixed, after))
        rows.append(dict(group=group, key=key, kind=before["kind"], policy=policy,
                         before=old, after=new, flip=int(old != new),
                         prior_before=int(records["original"]["prior"]["complete"]),
                         prior_after=int(records["rewrite"]["prior"]["complete"]),
                         original=a, held_route=b, rewrite=c, retrieval_delta=b-a, route_delta=c-b,
                         won=int(c > a), lost=int(c < a), changed=int(before["context"] != after["context"]),
                         original_tokens=int(before["reader"]), rewrite_tokens=int(after["reader"])))
    return rows


def main():
    cases, manifest = freeze()
    probes()
    tok = a5.get_provider_tokenizer()
    saved = {}
    for group, path in (("ordinary", "cases.csv"), ("stress", "stress-cases.csv")):
        for r in read(original.A26 / path):
            saved.setdefault((group, r["key"]), {})[r["mode"]] = r
    results = []
    for key, case in cases.items():
        data = lp.read(OUT / f"{key}.json")
        assert data["identity"] == lm.sha([manifest, key, tok.identity, data["limit"]])
        replay = {"ordinary": audit(case, data, tok)[0]}
        if data["stress"]:
            replay["stress"] = data["stress"][0]
        for group, batch in replay.items():
            records = dict(original=saved[group, key], rewrite={r["mode"]: r for r in batch})
            for variants in records.values():
                assert set(variants) == {"prior", *ARMS}
                assert all(int(r["required"]) == 1 for r in variants.values())
            results.extend(compare(records, manifest["routes"][key], group, key))
    assert len(results) == 72
    summary = []
    for group in ("ordinary", "stress"):
        for policy in (*ARMS, *ROUTERS):
            batch = [r for r in results if r["group"] == group and r["policy"] == policy]
            both = [r for r in batch if not r["prior_before"] and not r["prior_after"]]
            totals = {k: sum(r[k] for r in batch) for k in
                      ("flip", "prior_before", "prior_after", "original", "held_route", "rewrite",
                       "retrieval_delta", "route_delta", "won", "lost", "changed")}
            summary.append(dict(group=group, policy=policy, n=len(batch), **totals,
                                missing_both=len(both), recovered_before=sum(r["original"] for r in both),
                                recovered_after=sum(r["rewrite"] for r in both)))
    write("cases.csv", results)
    write("summary.csv", summary)


if __name__ == "__main__":
    main()
