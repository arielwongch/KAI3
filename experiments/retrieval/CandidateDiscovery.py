"""A20. Compare fixed-prefix candidate expansions under A18's packing constraints."""
import csv
from functools import lru_cache

from experiments.transfer.TransferRanks import ranks_for, CACHE, OUT, DEST as SOURCE, cohort, lm, lp, mp, a5
from experiments.retrieval.EvidenceCeiling import best, witness, DEST as A18
from experiments.transfer.TransferContexts import render

DEST = A18.parent / "candidate-discovery"


def expansions(original, pool, lexical, neighbors, fusion):
    blocked = set(original) | set(pool)
    assert len(blocked) == len(original) + len(pool)

    def unseen(ranking, extra=()):
        exclude = blocked.union(extra)
        return [j for j in dict.fromkeys(ranking) if j not in exclude]

    lex = unseen(lexical)[:8]
    near = unseen(neighbors, lex)[:8]
    wide = lex + near
    deep = unseen(fusion)[:len(wide)]
    assert len(deep) == len(wide)
    return dict(frozen=[], lexical=lex, neighbors=unseen(neighbors)[:8],
                combined=wide, deeper=deep)



def exploratory(pairs, original, pool, lexical, budget):
    """Post-hoc diagnostics; same maximum number of additions as combined."""
    blocked = set(original + pool)
    lex = [j for j in lexical if j not in blocked]
    nearby = list(dict.fromkeys(
        j for d in (1, 2) for k in pool for j in (k+d, k-d)
        if 0 <= j < len(pairs) and j not in blocked
        and pairs[k][0].metadata["session_index"] == pairs[j][0].metadata["session_index"]
    ))
    return dict(lexical_depth=lex[:budget], pool_neighbors=nearby[:budget]), nearby


def distance(ranking, j):
    return ranking.index(j) + 1 if j in ranking else ""


def evaluate(case, ctx, ranks, tok, baseline):
    entries = list(lm.history_entries(case))
    pairs = a5.group(entries, "session_index")
    units = [{mp.ident(e) for e in p} for p in pairs]
    prior = set(ctx["rows"]["pairs3200"]["ids"])
    original = [j for j in ranks["fusion"] if units[j] & prior]
    old = [units[j] for j in original]
    assert set.union(*old) == prior
    pool = ctx["pool"]
    lexical = a5.search(pairs, original, case["question"], "lexical", "session_index")
    near = a5.search(pairs, original, case["question"], "neighbors", "session_index")
    modes = expansions(original, pool, lexical, near, ranks["fusion"])
    extra_modes, nearby = exploratory(pairs, original, pool, lexical, len(modes["combined"]))
    modes.update(extra_modes)
    # Freeze all discovery choices before inspecting evidence.
    gold = a5.marked_ids(case)
    protect, missing = gold & prior, gold - prior
    lookup = {mp.ident(e): e for e in entries}
    cost = lru_cache(None)(lambda i: tok.count(lookup[i].text) + 1)
    key = case["question_id"]
    frozen = set().union(*(units[j] for j in pool))
    outside = missing - frozen
    assert len(outside) == int(baseline["outside"])
    audits, rows, proofs = [], [], {}
    blocked = set(original + pool)
    for j, unit in enumerate(units):
        if not unit & outside:
            continue
        record = dict(key=key, pair=j, marks=len(unit & outside))
        for name, order in (("lexical", lexical), ("neighbors", near), ("pool_neighbors", nearby), *ranks.items()):
            record[name] = distance([i for i in order if i not in blocked], j)
        record["same_session_prior"] = int(any(
            pairs[j][0].metadata["session_index"] == pairs[k][0].metadata["session_index"]
            for k in original))
        audits.append(record)
    for mode, extra in modes.items():
        available = frozen.union(*(units[j] for j in extra))
        add = best(missing, available, cost, 2)
        label = frozenset(add)
        if label not in proofs:
            proofs[label] = witness(entries, old, protect, add, tok)
        ids, tokens = proofs[label]
        found = len(gold & set(ids))
        assert found == len(protect) + len(add)
        assert found >= int(baseline["oracle2"])
        if mode == "frozen":
            assert found == int(baseline["oracle2"])
        rows.append(dict(key=key, mode=mode, required=len(gold), prior=len(protect),
                         pool=len(pool), extra=len(extra), new_marks=len(available & outside),
                         reachable=len(protect) + len(available & missing),
                         reachable_complete=int(missing <= available),
                         found=found, complete=int(found == len(gold)), incoming=sum(map(cost, add)),
                         raw=tokens, reader=tok.count(render(entries, ids)),
                         appended_pairs=" ".join(map(str, extra)), witness_hash=lm.sha(ids)))
    return rows, audits


def write(name, rows):
    with (DEST / name).open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    cases, manifest = cohort()
    assert manifest == lp.read(OUT / "manifest.json") == lp.read(SOURCE / "cohort.json")
    with (A18 / "cases.csv").open(encoding="utf8") as f:
        baseline = {r["key"]: r for r in csv.DictReader(f)}
    tok = a5.get_provider_tokenizer()
    CACHE.mkdir(exist_ok=True)
    results, audit = [], []
    for i, case in enumerate(cases):
        key = case["question_id"]
        if "_abs" in key:
            continue
        ctx = lp.read(OUT / f"context-{i:02d}.json")
        data = ranks_for(case, ctx, tok, manifest["source"])
        rows, missed = evaluate(case, ctx, data["ranks"], tok, baseline[key])
        results.extend(rows)
        audit.extend(missed)
    assert len(results) == 294 and sum(r["marks"] for r in audit) == 4
    summary = []
    for mode in dict.fromkeys(r["mode"] for r in results):
        batch = [r for r in results if r["mode"] == mode]
        assert len(batch) == 42
        summary.append(dict(mode=mode, **{k: sum(r[k] for r in batch) for k in
            ("pool", "extra", "new_marks", "reachable", "reachable_complete", "found", "complete")}))
    DEST.mkdir(exist_ok=True)
    write("cases.csv", results)
    write("outside.csv", audit)
    write("summary.csv", summary)
    for row in summary:
        print(row)


if __name__ == "__main__":
    main()
