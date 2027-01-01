"""Post-hoc A33 probe. Relocate the address-bearing pair, leave the offer in place."""
from experiments.transfer.IndependentAudit import DEST, OUT, sgd, lp, lm, a5, ce, mp, evaluate, write, MODES, compare


def promote(original, target):
    if original.count(target) != 1:
        raise ValueError("Expected the target pair exactly once in the starting context")
    return [target] + [j for j in original if j != target]


def main():
    cases, manifest = sgd.cohort()
    assert manifest == lp.read(DEST / "sgd-cohort.json")
    tok = a5.get_provider_tokenizer()
    encoder = ce.Encoder()
    rows = []
    for case in cases:
        key = case["question_id"]
        data = lp.read(OUT / f"sgd-{key}.json")
        assert data["identity"] == lm.sha([manifest, key, tok.identity, data["limit"]])
        gold = a5.marked_ids(case)
        pairs = a5.group(lm.history_entries(case), "session_index")
        target, = [j for j, pair in enumerate(pairs) if gold.intersection(map(mp.ident, pair))]
        # A26 stress replay removes the first original pair and appends it to the pool.
        # The surviving originals retain their exact order. No label enters scoring.
        data["original"] = promote(data["original"], target)
        batch, _ = evaluate(case, data, tok, encoder, True, manifest["links"][key])
        for row in batch:
            assert row["missing"] == row["available"] == 1
            rows.append(dict(row, group="targeted", target_pair=target))
    summary = []
    for mode in MODES:
        batch = [r for r in rows if r["mode"] == mode]
        summary.append(dict(mode=mode, n=len(batch), recovered=sum(r["recovered"] for r in batch),
                            linked=sum(r["linked"] for r in batch)))
    write("targeted-cases.csv", rows)
    write("targeted-summary.csv", summary)
    write("targeted-comparisons.csv", [compare(rows, m) for m in MODES if m != "guarded"])
    print(summary)


if __name__ == "__main__":
    main()
