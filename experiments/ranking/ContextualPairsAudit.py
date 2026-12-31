"""A43 paired user shortlist replay. Score labels only after packing."""
import csv
from statistics import median
from time import perf_counter
from experiments.ranking.ContextualPairsScores import (DEST, OUT, a42, a40, a5, freeze, histories, identity,
                                     lm, lp, policy, search, shortlist)
from experiments.message_slots.ThirdMessageAudit import export, mp, render


def read(path):
    with path.open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def evaluate(item, spec, tok):
    case, data, entries, pairs, alt, cached, unseen = item
    key, group = case["question_id"], case["question_type"]
    saved = lp.read(OUT / f"{key}.json")
    if group == "multi-session":
        assert unseen.keys() == saved["extra"].keys()
    else:
        assert cached == saved["extra"]
    scores = shortlist(data, pairs, alt, saved["extra"])
    edges = policy.links(entries, scores)
    docs = policy.passages(entries, edges, a5.clean)
    assert saved["identity"] == identity(spec, data, alt, saved["extra"], docs)
    assert docs.keys() == saved["scores"].keys()
    weights = policy.bonuses(scores, edges, saved["scores"])
    original = data["original"]
    priors = {int(k): v for k, v in data["prior_scores"].items()}
    lookup = {mp.ident(e): e for e in entries}
    positions = {i: j for j,i in enumerate(lookup)}
    members = {j: set(map(mp.ident, pairs[j])) for j in original}
    prior = set.union(*members.values())
    assert prior == set(data["rows"]["prior"]["ids"])
    assert all(lookup[i].metadata["speaker"] == "user" for i in scores)
    start = perf_counter()
    options = list(search.choices(entries, pairs, original, scores, priors, case["question"], tok))
    setup = perf_counter()-start
    selected = {}
    for mode in policy.MODES:
        start = perf_counter()
        row, tested, objective = policy.select(options, entries, tok, weights[mode])
        selected[mode] = row, tested, objective, (perf_counter()-start+setup)*1000
    gold = a5.marked_ids(case)
    results, trace = [], []
    for mode, (row, tested, objective, elapsed) in selected.items():
        ids = row["keep"]
        assert row["ids"] == [i for i in lookup if i in ids]
        assert ids-prior == set(row["added"]) <= scores.keys() and len(ids-prior) <= 3
        assert prior-ids == members.get(row["victim"], set()) and row["victim"] != original[0]
        assert tok.count("\n\n".join(lookup[i].text for i in row["ids"])) == row["tokens"] <= 3200
        assert tok.count(render(entries, row["ids"])) == row["reader"] <= 3200
        assert sum(tok.count(lookup[i].text)+1 for i in ids-prior) == row["incoming"] <= 800
        results.append(dict(group=group, key=key, mode=mode, required=len(gold),
                            complete=int(gold <= ids), found=len(ids & gold), evicted=len((prior-ids)&gold),
                            recovered=len((ids-prior)&gold), dropped=int(row["victim"] is not None),
                            added=len(ids-prior), gained=int(gold <= ids and not gold <= prior),
                            lost=int(gold <= prior and not gold <= ids), retained=int(gold <= prior & ids),
                            incoming=row["incoming"], reader=row["reader"], context=lm.sha(row["ids"]),
                            positions=" ".join(str(positions[i]) for i in row["added"]),
                            missed=" ".join(map(str, sorted(positions[i] for i in gold-ids))),
                            victim=row["victim"], net=row["net"], bonus=objective-row["net"],
                            tested=tested, pack_ms=elapsed, joint_ms=saved["seconds"]*1000 if mode=="joint" else 0))
    for (a,b), pair in edges.items():
        trace.append(dict(group=group, key=key, first=a, second=b, distance=b-a,
                          first_score=scores[pair[0]], second_score=scores[pair[1]],
                          joint_score=saved["scores"].get(f"{a}.{b}", ""),
                          lift=weights["joint"].get(pair, ""), marks=len(set(pair)&gold),
                          **{m: int(set(pair) <= selected[m][0]["keep"]) for m in policy.MODES}))
    return results, trace, dict(group=group, key=key, session_pairs=len(edges), nearby_pairs=len(docs),
                                windows=saved["windows"], score_ms=saved["seconds"]*1000)


def main():
    transfer, multi, spec = freeze()
    tok = a5.get_provider_tokenizer()
    ref = {(r["key"], r["mode"]): r for r in read(a42.DEST / "cases.csv")
           if r["mode"] in ("original4", "neighbor8")}
    rows, traces, costs, times, comparisons, summary, changes = [], [], [], [], [], [], []
    for n, item in enumerate(histories(transfer, multi, tok), 1):
        results, trace, timing = evaluate(item, spec, tok)
        base = results[0]
        if base["group"] != "multi-session":
            old = ref.pop((base["key"], "neighbor8"))
            for k in ("context", "found", "evicted", "incoming", "reader"):
                assert old[k] == str(base[k])
        rows.extend(results)
        traces.extend(trace)
        costs.append(timing)
        if n % 10 == 0:
            print(n, flush=True)
    assert len(rows) == 104*len(policy.MODES) and len(ref) == 40
    for group in dict.fromkeys(r["group"] for r in rows):
        batch = [r for r in rows if r["group"] == group]
        controls = ["neighbor8"]
        if group != "multi-session":
            controls.append("original4")
            past = [r for r in ref.values() if r["group"] == group]
        else:
            controls.append("gain")
            past = [r for r in read(a40.DEST / "cases.csv") if r["mode"] == "gain"]
        for r in past:
            batch.append({k: int(v) if k not in ("context", "key", "group", "mode") else v
                          for k, v in r.items() if k in rows[0] and k not in ("pack_ms", "tested")})
        summary.extend(dict(group=group, **r) for r in a40.a39.summarize(batch, [controls[1], *policy.MODES]))
        for mode in policy.MODES:
            group_rows = [r for r in batch if r["mode"] == mode]
            times.append(dict(group=group, mode=mode, pack_ms=median(r["pack_ms"] for r in group_rows),
                              score_ms=median(r["joint_ms"] for r in group_rows),
                              total_ms=median(r["pack_ms"]+r["joint_ms"] for r in group_rows)))
            for base in controls:
                if mode == base:
                    continue
                out, diffs = a40.compare(batch, base, mode)
                comparisons.append(dict(group=group, **out))
                changes.extend(dict(group=group, **d) for d in diffs)
        for group_mode in ("joint", "nearby"):
            out, diffs = a40.compare(batch, "session", group_mode)
            comparisons.append(dict(group=group, **out))
            changes.extend(dict(group=group, **d) for d in diffs)
    # Exact upper bound for user-only admissions under the A34 relocation stress test.
    stress = [r for r in read(DEST.parent / "second-slot/clues.csv")
              if r["group"] == "stress" and r["speaker"] == "assistant" and r["prior"] == "0"]
    bound = [dict(key=r["key"], position=r["position"], pool_reply=r["pool_reply"], user_only_max=0)
             for r in stress]
    assert len(bound) == 21
    for name, table in (("summary", summary), ("cases", rows), ("links", traces), ("costs", costs),
                        ("timing", times), ("paired", comparisons), ("changes", changes), ("assistant-bound", bound)):
        export(name+".csv", table, DEST)
    for m in policy.MODES:
        groups = {r["group"]: r for r in summary if r["mode"] == m}
        passed = (groups["temporal-reasoning"]["complete"] >= spec["min_temporal"]
                  and groups["knowledge-update"]["complete"] >= spec["min_updates"]
                  and all(groups[g]["evicted"] <= spec["max_prior_lost"]
                          for g in ("temporal-reasoning", "knowledge-update")))
        print(m, passed)


if __name__ == "__main__":
    main()
