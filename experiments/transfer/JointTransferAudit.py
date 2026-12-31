"""A41. Compare the frozen A40 objectives with A35 and A39 within each category."""
from collections import Counter
from statistics import median
from experiments.transfer.JointTransfer import DEST, OUT, GROUPS, N, a40, a5, cohort, identity, lm, lp
from experiments.message_slots.ThirdMessageAudit import export, mp


def classify(limit, outside):
    """Earliest stage preventing the primary arm from retaining all marks."""
    if limit["gain"]:
        return "complete"
    if outside:
        return "retrieval"
    if limit["unoffered"]:
        return "proposal"
    if not limit["best_complete"]:
        return "constraints"
    return "ranking"


def evaluate(case, manifest, tok):
    key = case["question_id"]
    data = lp.read(OUT / (key + ".json"))
    assert data["identity"] == identity(manifest, key, tok, data["limit"])
    scores = {int(k): v for k, v in data["prior_scores"].items()}
    assert scores.keys() == set(data["original"])
    entries = list(lm.history_entries(case))
    pairs = a5.group(entries, "session_index")
    rows, options, timing, limit = a40.evaluate(case, data, entries, pairs, scores, tok)
    prior = set(data["rows"]["prior"]["ids"])
    pool = {mp.ident(e) for j in data["pool"] for e in pairs[j]}
    gold = a5.marked_ids(case)
    assert gold and gold <= set(map(mp.ident, entries))
    outside = len(gold - prior - pool)
    assert outside <= limit["unoffered"] and limit["gain"] <= limit["best_complete"]
    assert all(r["found"] == len(prior & gold) + r["recovered"] - r["evicted"] for r in rows)
    assert [r["mode"] for r in rows] == list(a40.MODES)
    limit.update(outside_pool=outside, required=len(gold), prior_found=len(prior & gold),
                 outcome=classify(limit, outside))
    timing.update(build_seconds=data["build_seconds"], prior_seconds=data["prior_seconds"],
                  windows=data["windows"], pairs=len(scores), device=data["device"])
    for r in [*rows, *options, timing, limit]:
        r["group"] = case["question_type"]
    return rows, options, timing, limit


def main():
    cases, manifest = cohort()
    assert manifest == lp.read(DEST / "cohort.json")
    assert Counter(c["question_type"] for c in cases) == {g: N for g in GROUPS}
    tok = a5.get_provider_tokenizer()
    results, trials, costs, limits = [], [], [], []
    for i, case in enumerate(cases, 1):
        rows, opts, timing, detail = evaluate(case, manifest, tok)
        results.extend(rows)
        trials.extend(opts)
        costs.append(timing)
        limits.append(detail)
        if i % 10 == 0:
            print(i, flush=True)
    summary, comparisons, changes, timings = [], [], [], []
    for g in GROUPS:
        batch = [r for r in results if r["group"] == g]
        summary.extend(dict(group=g, **r) for r in a40.a39.summarize(batch, a40.MODES))
        for control in manifest["controls"]:
            for mode in (manifest["primary"], manifest["secondary"]):
                comparison, diffs = a40.compare(batch, control, mode)
                assert comparison["wins"]+comparison["losses"]+comparison["ties"] == N
                comparisons.append(dict(group=g, **comparison))
                changes.extend(dict(group=g, **d) for d in diffs)
        fields = ("greedy_ms", "joint_ms", "prior_seconds", "build_seconds", "feasible")
        timings.append(dict(group=g, **{k: median(c[k] for c in costs if c["group"] == g)
                                        for k in fields}))
    for name, rows in (("summary", summary), ("paired", comparisons), ("changes", changes),
                       ("cases", results), ("costs", costs), ("medians", timings),
                       ("limits", limits), ("options", trials)):
        if rows:
            export(name+".csv", rows, DEST)


if __name__ == "__main__":
    main()
