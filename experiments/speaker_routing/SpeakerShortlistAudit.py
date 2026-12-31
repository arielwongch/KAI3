"""Controlled speaker eligibility audit. Labels enter after shortlist and packing."""
from collections import Counter
from functools import lru_cache
from types import SimpleNamespace
from experiments.speaker_routing.SpeakerShortlistScores import (freeze, histories, missing, policy, a43, a40, lp, lm,
                                      a5, DEST, OUT)
from experiments.ranking.ContextualPairsAudit import read, export, render, mp, search


def stage(in_pool, offered, selected):
    if not in_pool:
        return "pool"
    if not offered:
        return "shortlist"
    return "recovered" if selected else "packing"


def evaluate(item, tok):
    group, case, data, entries, pairs, original, variants, extra = item
    key = case["question_id"]
    docs, digest = missing(item)
    saved = lp.read(OUT / (key+".json"))
    assert saved["identity"] == digest and saved["scores"].keys() == docs.keys()
    turns = {**data["logits"], **extra, **saved["scores"]}
    whole = {int(j): v for j,v in data["whole"].items()}
    priors = ({j: turns[f"p{j}"] for j in original} if group == "stress"
              else {int(j): v for j,v in data["prior_scores"].items()})
    return pack_and_audit(group, case, entries, pairs, original, variants, whole, turns, priors, tok)


def pack_and_audit(group, case, entries, pairs, original, variants, whole, turns, priors, tok,
                   rules=policy.RULES, shortlist=policy.shortlist):
    key = case["question_id"]
    assert set(priors) == set(original)
    members = {j: set(map(mp.ident, pairs[j])) for j in original}
    prior = set.union(*members.values())
    lookup = {mp.ident(e): e for e in entries}
    positions = {i: n for n,i in enumerate(lookup)}
    # Reuse exact token counts for overlapping contexts within this history.
    cached = SimpleNamespace(count=lru_cache(1200)(tok.count))
    answers = {}
    for pool_name, pool in variants.items():
        ranked = policy.rank(pairs, pool, whole, turns)
        for rule in rules:
            offered = shortlist(ranked, rule)
            assert len(offered) == 8 and prior.isdisjoint(offered)
            row, tested = search.select(entries, pairs, original, offered, priors, case["question"], cached)
            answers[f"{pool_name}_{rule}"] = ranked, offered, row, tested

    gold = a5.marked_ids(case)
    assert gold and gold <= lookup.keys()
    results, marks = [], []
    for mode, (ranked, offered, row, tested) in answers.items():
        ids = row["keep"]
        assert row["ids"] == [i for i in lookup if i in ids]
        assert ids-prior == set(row["added"]) <= offered.keys() and len(ids-prior) <= 3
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
                            offered_replies=sum(lookup[i].metadata["speaker"]=="assistant" for i in offered),
                            packed_replies=sum(lookup[i].metadata["speaker"]=="assistant" for i in ids-prior),
                            positions=" ".join(str(positions[i]) for i in row["added"]), tested=tested))
        order = [i for i, _, _ in ranked]
        for i in sorted(gold, key=positions.get):
            role = lookup[i].metadata["speaker"]
            role_order = [k for k, speaker, _ in ranked if speaker == role]
            status = ("retained" if i in ids else "evicted") if i in prior else stage(
                i in order, i in offered, i in ids)
            marks.append(dict(group=group, key=key, mode=mode, position=positions[i],
                              speaker=role, prior=int(i in prior), selected=int(i in ids),
                              rank=order.index(i)+1 if i in order else "",
                              role_rank=role_order.index(i)+1 if i in role_order else "", status=status))
    return results, marks


def main():
    frozen = freeze()
    spec = frozen[-1]
    tok = a5.get_provider_tokenizer()
    controls = {r["key"]:r for r in read(a43.DEST / "cases.csv") if r["mode"] == "neighbor8"}
    stress = {(r["key"],int(r["position"])) for r in read(a43.DEST / "assistant-bound.csv")}
    results, marks = [], []
    for n, item in enumerate(histories(frozen, tok), 1):
        rows, clues = evaluate(item, tok)
        if item[0] != "stress":
            ref = next(r for r in rows if r["mode"] == "neighbor_user")
            old = controls.pop(ref["key"])
            for k in ("context", "complete", "found", "reader", "incoming", "evicted"):
                assert old[k] == str(ref[k]), (ref["key"], k)
        results.extend(rows)
        marks.extend(clues)
        if n % 10 == 0:
            print(n, flush=True)
    assert not controls and n == 134
    summary, comparisons, changes, flow = [], [], [], []
    for g in spec["thresholds"]:
        batch = [r for r in results if r["group"] == g]
        modes = list(dict.fromkeys(r["mode"] for r in batch))
        for row in a40.a39.summarize(batch, modes):
            mode = row["mode"]
            chosen = [r for r in batch if r["mode"] == mode]
            summary.append(dict(group=g, **row, **{k:sum(r[k] for r in chosen)
                                for k in ("offered_replies", "packed_replies")}))
            for base in dict.fromkeys(("neighbor_user", mode.split("_")[0]+"_user")):
                if mode == base:
                    continue
                outcome, diffs = a40.compare(batch, base, mode)
                comparisons.append(dict(group=g, **outcome))
                changes.extend(dict(group=g, **d) for d in diffs)
            if g == "stress":
                missing_marks = [d for d in marks if d["group"] == g and d["mode"] == mode
                                 and d["speaker"] == "assistant" and not d["prior"]]
                assert {(d["key"],d["position"]) for d in missing_marks} == stress
                counts = Counter(d["status"] for d in missing_marks)
                assert sum(counts.values()) == 21
                flow.append(dict(mode=mode, **{k:counts[k] for k in ("pool", "shortlist", "packing", "recovered")}))
    for name, rows in (("summary", summary), ("cases", results), ("marks", marks), ("paired", comparisons),
                       ("changes", changes), ("assistant-flow", flow)):
        export(name+".csv", rows, DEST)
    for r in flow:
        mode = r["mode"]
        if mode.startswith("late_"):
            continue
        scores = {row["group"]:row["complete"] for row in summary if row["mode"] == mode}
        scores["stress"] = r["recovered"]
        print(mode, all(scores[g] >= gate for g, gate in spec["thresholds"].items()))


if __name__ == "__main__":
    main()
