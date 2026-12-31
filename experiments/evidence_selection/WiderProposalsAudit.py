"""A42. Compare feasible evidence ceilings and actual choices for matched user pools."""
import csv
from statistics import median
from time import perf_counter
from experiments.evidence_selection import WiderProposals as pools
from experiments.evidence_selection import ShortlistSearch as search
from experiments.evidence_selection.WiderProposals import OUT, DEST, SOURCE, MODES, a40, a5, lp, lm, mp
from experiments.message_slots.ThirdMessageAudit import a34, a35, export, render


def freeze():
    cases, manifest = pools.verified()
    spec = dict(source=lm.sha(manifest), pools=a40.a33.fingerprint(pools),
                policy=a40.a33.fingerprint(search), primary="original8", control="gain",
                modes=list(MODES), endpoint="complete evidence per category", slots=3, incoming=800, cap=3200)
    DEST.mkdir(exist_ok=True)
    path = DEST / "freeze.json"
    if path.exists():
        assert lp.read(path) == spec
    else:
        lp.save(path, spec)
    return cases, manifest


def control(entries, pairs, original, data, whole, scores, question, tok):
    args = entries, pairs, original, data["pool"], whole, data["logits"], data["rows"]["user_first"]
    base = a34.policy.select(*args, question, tok)[0]["pool_reply"]
    proposal = a35.extend(*args, base, tok)[0]["three"]
    units, _, _, logits = a34.policy.expand(pairs, original, data["pool"], whole, data["logits"])
    prior = set(data["rows"]["prior"]["ids"])
    offered = {mp.ident(units[u][0]): score for u, score in logits.items()
               if mp.ident(units[u][0]) in proposal["ids"]}
    assert set(offered) == set(proposal["ids"])-prior
    return search.select(entries, pairs, original, offered, scores, question, tok)[0]


def evaluate(case, data, entries, pairs, alt, docs, digest, tok, ref):
    key, question = case["question_id"], case["question"]
    saved = lp.read(OUT / f"{key}.json")
    assert saved["identity"] == digest and docs.keys() == saved["scores"].keys()
    original, pool = data["original"], data["pool"]
    scores = {int(k): v for k, v in data["prior_scores"].items()}
    whole = {int(k): v for k, v in data["whole"].items()}
    turns = {**data["logits"], **saved["scores"]}
    ranked = [search.users(pairs, p, whole, turns) for p in (pool, alt)]
    assert len(ranked[0]) == len(ranked[1]) >= 8
    replay = control(entries, pairs, original, data, whole, scores, question, tok)
    assert lm.sha(replay["ids"]) == ref["context"]
    prior = set(data["rows"]["prior"]["ids"])
    gold = a5.marked_ids(case)
    assert len(gold & replay["keep"]) == ref["found"]
    lookup = {mp.ident(e): e for e in entries}
    positions = {i: n for n, i in enumerate(lookup)}
    members = {j: set(map(mp.ident, pairs[j])) for j in original}
    rows, marks = [], []
    for mode, (neighbor, width) in MODES.items():
        order = ranked[neighbor]
        shortlist = dict(list(order.items())[:width])
        args = entries, pairs, original, shortlist, scores, question, tok
        # Labels are only used for the independent ceiling and post-selection checks.
        options = list(search.choices(*args))
        best, _ = search.choose(options, entries, tok, lambda o: (len(o["keep"] & gold), o["net"]))
        start = perf_counter()
        selected, tested = search.select(*args)
        elapsed = perf_counter()-start
        ids = set(selected["ids"])
        assert selected["ids"] == [i for i in lookup if i in ids]
        assert ids-prior == set(selected["added"]) <= shortlist.keys()
        assert len(ids-prior) <= 3
        assert prior-ids == members.get(selected["victim"], set()) and selected["victim"] != original[0]
        assert tok.count("\n\n".join(lookup[i].text for i in selected["ids"])) == selected["tokens"] <= 3200
        assert tok.count(render(entries, selected["ids"])) == selected["reader"] <= 3200
        assert sum(tok.count(lookup[i].text)+1 for i in ids-prior) == selected["incoming"] <= 800
        assert len(ids & gold) <= len(best["keep"] & gold)
        rows.append(dict(group=case["question_type"], key=key, mode=mode, required=len(gold),
                         complete=int(gold <= ids), found=len(ids & gold), evicted=len((prior-ids) & gold),
                         recovered=len((ids-prior) & gold), dropped=int(selected["victim"] is not None),
                         added=len(ids-prior), gained=int(gold <= ids and not gold <= prior),
                         lost=int(gold <= prior and not gold <= ids), retained=int(gold <= prior & ids),
                         incoming=selected["incoming"], reader=selected["reader"], context=lm.sha(selected["ids"]),
                         pool=len(pool), swapped=len(set(alt)-set(pool)) if neighbor else 0,
                         pool_complete=int(gold <= prior.union(order)), offered_complete=int(gold <= prior.union(shortlist)),
                         ceiling=int(gold <= best["keep"]), best_found=len(gold & best["keep"]),
                         trials=len(options), tested=tested, pack_ms=elapsed*1000,
                         extra_scoring_ms=saved["seconds"]*1000 if neighbor else 0))
        for i in sorted(gold, key=positions.get):
            marks.append(dict(group=case["question_type"], key=key, mode=mode, position=positions[i],
                              speaker=lookup[i].metadata["speaker"], prior=int(i in prior),
                              rank=list(order).index(i)+1 if i in order else "", offered=int(i in shortlist),
                              selected=int(i in ids), a40=int(i in replay["keep"])))
    return rows, marks


def main():
    cases, manifest = freeze()
    tok = a5.get_provider_tokenizer()
    with (SOURCE / "cases.csv").open(encoding="utf8") as f:
        refs = {(r["key"], r["mode"]): {k: int(v) if k not in ("key", "mode", "group", "context") else v
                for k, v in r.items()} for r in csv.DictReader(f) if r["mode"] in ("guard", "gain")}
    results, traces = [], []
    for n, args in enumerate(pools.inputs(cases, manifest, tok), 1):
        rows, marks = evaluate(*args, tok, refs[args[0]["question_id"], "gain"])
        results.extend(rows)
        traces.extend(marks)
        if n % 10 == 0:
            print(n, flush=True)
    assert len(results) == len(cases)*len(MODES)
    summary, timings, comparisons, changes = [], [], [], []
    for group, keys in manifest["selected"].items():
        batch = [r for r in [*refs.values(), *results] if r["group"] == group]
        summary.extend(dict(group=group, **r) for r in a40.a39.summarize(batch, ("guard", "gain", *MODES)))
        for mode in MODES:
            sample = [r for r in batch if r["mode"] == mode]
            assert {r["key"] for r in sample} == set(keys)
            totals = ("pool_complete", "offered_complete", "ceiling", "best_found", "swapped")
            measures = ("pack_ms", "extra_scoring_ms", "tested", "trials")
            timings.append(dict(group=group, mode=mode, **{k: sum(r[k] for r in sample) for k in totals},
                                **{k: median(r[k] for r in sample) for k in measures}))
            for baseline in ("guard", "gain", "original4", "original8"):
                if baseline == mode:
                    continue
                result, diffs = a40.compare(batch, baseline, mode)
                comparisons.append(dict(group=group, **result))
                changes.extend(dict(group=group, **d) for d in diffs)
    for name, rows in (("summary", summary), ("cases", results), ("marks", traces),
                       ("paired", comparisons), ("changes", changes), ("diagnostics", timings)):
        export(name+".csv", rows, DEST)


if __name__ == "__main__":
    main()
