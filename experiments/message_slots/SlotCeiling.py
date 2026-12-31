"""A35 annotated upper bounds with concrete feasible witnesses."""
import csv
from functools import lru_cache
from experiments.message_slots import SecondSlotAudit as a34
from experiments.message_slots.SecondSlotAudit import lm, mp, a5
from experiments.retrieval.EvidenceCeiling import best, witness, render

DEST = a34.DEST.parent / "slot-budget"


def write(name, rows):
    DEST.mkdir(exist_ok=True)
    with (DEST / name).open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def ceilings(group, case, data, tok):
    entries = list(lm.history_entries(case))
    lookup = {mp.ident(e): e for e in entries}
    pairs = a5.group(entries, "session_index")
    original = [set(map(mp.ident, pairs[j])) for j in data["original"]]
    prior = set.union(*original)
    pool = {mp.ident(e) for j in data["pool"] for e in pairs[j]}
    gold = a5.marked_ids(case)
    missing = gold - prior
    cost = lru_cache(None)(lambda i: tok.count(lookup[i].text)+1)
    verify = lru_cache(None)(lambda add: witness(entries, original, gold & prior, add, tok))
    for slots in (2, 3, 4):
        add = best(missing, pool, cost, slots)
        proof = verify(frozenset(add))
        assert proof is not None, (group, case["question_id"], slots)
        ids, raw = proof
        assert gold & set(ids) == (gold & prior) | add
        yield dict(group=group, key=case["question_id"], slots=slots, required=len(gold),
                   missing=len(missing), unavailable=len(missing-pool), found=len(gold & set(ids)),
                   complete=int(gold <= set(ids)), incoming=sum(map(cost, add)), raw=raw,
                   reader=tok.count(render(entries, ids)), context=lm.sha(ids),
                   positions=" ".join(str(i) for i, k in enumerate(lookup) if k in add))


if __name__ == "__main__":
    tok = a5.get_provider_tokenizer()
    rows = [r for g, c, d, _ in a34.inputs(tok) if g in ("primary", "multi")
            for r in ceilings(g, c, d, tok)]
    assert len(rows) == 186
    write("ceiling.csv", rows)

