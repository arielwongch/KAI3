"""A39 paired evaluation. Keep retrieval and the A35 proposal fixed."""
import csv
from statistics import mean, median
from experiments.packing.ReplacementScores import OUT, DEST, inputs, freeze, a5, source, lp, lm, policy
from experiments.transfer.PairTransferAudit import paired, export
from experiments.message_slots.ThirdMessageAudit import a34, a35, mp, render


def evaluate(case, data, entries, pairs, prior_scores, tok, selector=policy.select):
    key, question = case["question_id"], case["question"]
    original, pool = data["original"], data["pool"]
    whole = {int(k): v for k, v in data["whole"].items()}
    args = entries, pairs, original, pool, whole, data["logits"], data["rows"]["user_first"]
    base = a34.policy.select(*args, question, tok)[0]["pool_reply"]
    proposal = a35.extend(*args, base, tok)[0]["three"]
    units, _, _, scores = a34.policy.expand(pairs, original, pool, whole, data["logits"])
    logits = {mp.ident(units[i][0]): score for i, score in scores.items()}
    rows, trace = selector(entries, pairs, original, pool, proposal, logits, prior_scores, question, tok)

    lookup = {mp.ident(e): e for e in entries}
    members = {j: set(map(mp.ident, pairs[j])) for j in original}
    prior = set.union(*members.values())
    assert prior == set(data["rows"]["prior"]["ids"])
    gold = a5.marked_ids(case)
    offered = set(proposal["ids"]) - prior
    initial = gold <= prior
    results = []
    for mode, row in rows.items():
        ids = set(row["ids"])
        new = ids - prior
        dropped = [j for j in original if not ids & members[j]]
        assert all(not ids & p or p <= ids for p in members.values())
        assert original[0] not in dropped
        assert mode == "three" or len(dropped) <= int(mode not in ("prior", "append"))
        assert new <= offered and len(new) <= 3
        assert row["ids"] == [i for i in lookup if i in ids]
        assert sum(tok.count(lookup[i].text)+1 for i in new) == row["incoming"] <= 800
        assert tok.count("\n\n".join(lookup[i].text for i in row["ids"])) == row["tokens"] <= 3200
        assert tok.count(render(entries, row["ids"])) == row["reader"] <= 3200
        complete = gold <= ids
        results.append(dict(key=key, mode=mode, required=len(gold), found=len(gold & ids),
                            complete=int(complete), retained=int(initial and complete),
                            gained=int(not initial and complete), lost=int(initial and not complete),
                            added=len(new), dropped=len(dropped), recovered=len(gold & new),
                            evicted=len((prior-ids) & gold), incoming=row["incoming"],
                            reader=row["reader"], context=lm.sha(row["ids"])))
    for d in trace:
        if d["mode"] == "guard" and d["action"] == "replace":
            assert d["incoming_score"] > d["victim_score"]
        d.update(key=key, incoming_mark=int(mp.ident(entries[d["position"]]) in gold),
                 victim_marks=len(gold & members[d["victim"]]) if d["victim"] is not None else "")
    # Every required mark must already be present or offered by A35.
    # Check whether the original context plus just the needed messages fits
    # with zero or one unmarked eviction, relaxing rank and term constraints.
    missing = gold - prior
    barrier = "unoffered" if missing-offered else "packing"
    if missing <= offered:
        for victim in [None, *original]:
            remove = members.get(victim, set())
            if remove & gold:
                continue
            keep = (prior-remove) | missing
            ids = [i for i in lookup if i in keep]
            if (tok.count("\n\n".join(lookup[i].text for i in ids)) <= 3200
                    and tok.count(render(entries, ids)) <= 3200):
                barrier = "fits" if victim is None else "one_drop"
                break
    return results, trace, dict(key=key, needed=len(missing), unoffered=len(missing-offered), diagnostic=barrier)


def summarize(results, modes=policy.MODES):
    for mode in modes:
        batch = [r for r in results if r["mode"] == mode]
        fields = "required found complete retained gained lost added dropped recovered evicted"
        yield dict(mode=mode, n=len(batch), **{k: sum(r[k] for r in batch) for k in fields.split()},
                   incoming=round(mean(r["incoming"] for r in batch), 2),
                   reader=round(mean(r["reader"] for r in batch), 2))


def main():
    cases, manifest, spec = freeze()
    tok = a5.get_provider_tokenizer()
    with (source.DEST / "cases.csv").open(encoding="utf8") as f:
        controls = {r["key"]: r for r in csv.DictReader(f) if r["mode"] == "three"}
    results, traces, costs, limits = [], [], [], []
    for case, data, entries, pairs, docs, digest in inputs(cases, manifest, tok):
        key = case["question_id"]
        saved = lp.read(OUT / (key + ".json"))
        assert saved["identity"] == digest
        scores = {int(k): v for k, v in saved["scores"].items()}
        assert scores.keys() == docs.keys()
        costs.append(dict(key=key, pairs=len(scores), windows=saved["windows"],
                          seconds=saved["seconds"], device=saved["device"]))
        rows, trace, limit = evaluate(case, data, entries, pairs, scores, tok)
        control = controls.pop(key)
        ref = next(r for r in rows if r["mode"] == "three")
        for k in ("context", "complete", "found", "evicted", "reader", "incoming"):
            assert str(ref[k]) == control[k], (key, k)
        results.extend(rows)
        traces.extend(trace)
        limits.append(limit)
    assert not controls and len(results) == 64*len(policy.MODES)
    summary = list(summarize(results))
    comparisons = [paired(results, m) for m in policy.MODES if m != "three"]
    for name, rows in (("summary", summary), ("cases", results), ("decisions", traces),
                       ("paired", comparisons), ("costs", costs), ("limits", limits)):
        export(name + ".csv", rows, DEST)
    print("Median prior scoring seconds", median(c["seconds"] for c in costs))
    print("Passed", [r["mode"] for r in summary if r["complete"] >= spec["min_complete"]
                     and r["found"] >= spec["min_found"] and r["evicted"] <= spec["max_evicted"]])


if __name__ == "__main__":
    main()
