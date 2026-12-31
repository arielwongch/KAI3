"""A19. Offline lexical selection and source retention on A17 frozen pools."""
import csv
from statistics import mean
from time import perf_counter

from experiments.transfer.TransferContexts import OUT, DEST as SOURCE, cohort, lp, lm, mp, a5, a10, render

DEST = SOURCE.parents[1] / "2026-12-26" / "source-retention"
CONTROLS = ("pairs3200", "overlap", "single")
MODES = ("keyword", "keyword_keep", "coverage", "coverage_keep")


def pack(entries, pairs, prior, pool, question, tok, novelty, strict, cap=3200):
    query = set(a5.terms(question))

    def hits(group):
        return query.intersection(a5.terms(a10.a9.spoken(group)))

    original = {j: hits(p) for j, p in enumerate(pairs) if mp.ident(p[0]) in prior}
    assert set(original).isdisjoint(pool)
    assert {mp.ident(e) for j in original for e in pairs[j]} == prior
    known = set().union(*original.values())
    # A17 saved chronological IDs, not the fusion order. Break overlap ties by time.
    order = sorted(original, key=lambda j: -len(original[j]))
    options = [(j, e, hits([e])) for j in pool for e in pairs[j]]
    picked = []
    size = 0

    def fit(add):
        kept = set(order)
        supplied = set().union(*(h for _, _, h in add))
        extra = {mp.ident(e) for _, e, _ in add}
        for drop in [None] + order[:0:-1]:
            if drop is not None:
                remain = kept - {drop}
                covered = set().union(*(original[j] for j in remain))
                if not known <= (covered if strict else covered | supplied):
                    continue
                kept = remain
            ids = extra | {mp.ident(e) for j in kept for e in pairs[j]}
            selected = [e for e in entries if mp.ident(e) in ids]
            count = tok.count("\n\n".join(e.text for e in selected))
            if count <= cap:
                ordered = [mp.ident(e) for e in selected]
                reader = tok.count(render(entries, ordered))
                if reader <= cap:
                    return dict(ids=ordered, tokens=count, reader_tokens=reader,
                                lost_terms=len(known - set().union(*(original[j] for j in kept))))
        return None

    result = fit([])
    assert result and set(result["ids"]) == prior
    for _ in range(2):
        seen = known.union(*(h for _, _, h in picked))

        def score(item):
            h = item[2]
            return len(h) + (len(h - seen) if novelty else 0)

        for item in sorted(options, key=score, reverse=True):
            j, e, h = item
            if not h or any(k == j for k, _, _ in picked):
                continue
            cost = tok.count(e.text) + 1
            if size + cost > 800:
                continue
            trial = fit(picked + [item])
            if trial:
                picked.append(item)
                size += cost
                result = trial
                break
        else:
            break
    return dict(result, incoming=size, added=[j for j, _, _ in picked])


def write(name, rows):
    with (DEST / name).open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    cases, manifest = cohort()
    assert manifest == lp.read(OUT / "manifest.json") == lp.read(SOURCE / "cohort.json")
    tok = a5.get_provider_tokenizer()
    results = []
    for i, case in enumerate(cases):
        key = case["question_id"]
        if "_abs" in key:
            continue
        ctx = lp.read(OUT / f"context-{i:02d}.json")
        assert ctx["qid"] == key
        entries = list(lm.history_entries(case))
        pairs = a5.group(entries, "session_index")
        prior = set(ctx["rows"]["pairs3200"]["ids"])
        rows = {m: ctx["rows"][m] for m in CONTROLS}
        for mode in MODES:
            start = perf_counter()
            row = pack(entries, pairs, prior, ctx["pool"], case["question"], tok,
                       mode.startswith("coverage"), mode.endswith("_keep"))
            row["selection_ms"] = (perf_counter() - start) * 1000
            rows[mode] = row
        gold = a5.marked_ids(case)
        assert gold
        for mode, row in rows.items():
            ids = set(row["ids"])
            assert tok.count(render(entries, row["ids"])) == row["reader_tokens"] <= 3200
            assert row["tokens"] <= 3200 and row.get("incoming", 0) <= 800 and len(ids-prior) <= 2
            if mode in CONTROLS:
                assert render(entries, row["ids"]) == row["text"]
            results.append(dict(key=key, kind=case["question_type"], mode=mode,
                required=len(gold), found=len(ids & gold), complete=int(gold <= ids),
                gained=int(gold <= ids and not gold <= prior), lost=int(gold <= prior and not gold <= ids),
                evicted=len((gold & prior) - ids), recovered=len((gold & ids) - prior),
                added=len(ids-prior), incoming=row.get("incoming", 0), reader=row["reader_tokens"],
                lost_terms=row.get("lost_terms", ""), selection_ms=row.get("selection_ms", ""),
                historical_lookup_s=row.get("lookup", ""), context=lm.sha(row["ids"])))
    summary = []
    for mode in CONTROLS + MODES:
        batch = [r for r in results if r["mode"] == mode]
        assert len(batch) == 42
        totals = {k: sum(r[k] for r in batch) for k in
                  ("complete", "found", "gained", "lost", "evicted", "recovered", "added")}
        for k in ("incoming", "reader", "lost_terms", "selection_ms", "historical_lookup_s"):
            values = [r[k] for r in batch if r[k] != ""]
            totals["mean_" + k] = round(mean(values), 4) if values else ""
        summary.append(dict(mode=mode, **totals))
    DEST.mkdir(parents=True, exist_ok=True)
    write("cases.csv", results)
    write("summary.csv", summary)


if __name__ == "__main__":
    main()
