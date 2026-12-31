"""Post-run, label-aware diagnostic. Never used for selection."""
from experiments.transfer.PairTransfer import cohort, DEST, OUT, lp, lm
from experiments.message_slots.ThirdMessageAudit import export, a5, mp
from experiments.retrieval.EvidenceCeiling import witness, render


def main():
    cases, manifest = cohort()
    assert manifest == lp.read(DEST / "multi-cohort.json")
    tok = a5.get_provider_tokenizer()
    rows = []
    for case in cases:
        key = case["question_id"]
        data = lp.read(OUT / f"multi-{key}.json")
        assert data["identity"] == lm.sha([manifest, key, tok.identity, data["limit"]])
        entries = list(lm.history_entries(case))
        pairs = a5.group(entries, "session_index")
        original = [set(map(mp.ident, pairs[j])) for j in data["original"]]
        prior = set.union(*original)
        pool = {mp.ident(e) for j in data["pool"] for e in pairs[j]}
        gold = a5.marked_ids(case)
        add = gold - prior
        size = sum(tok.count(e.text)+1 for e in entries if mp.ident(e) in add)
        if add - pool or len(add) > 3 or size > 800:
            continue
        ids, raw = witness(entries, original, gold & prior, add, tok)
        reader = tok.count(render(entries, ids))
        assert gold <= set(ids) and raw <= 3200 and reader <= 3200
        dropped = sum(p.isdisjoint(ids) for p in original)
        rows.append(dict(key=key, added=len(add), incoming=size, dropped_pairs=dropped,
                         raw=raw, reader=reader, context=lm.sha(ids)))
    export("witnesses.csv", rows, DEST)


if __name__ == "__main__":
    main()

