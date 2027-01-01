"""Isolate the price of locking A34's context, using annotated user additions only."""
from itertools import combinations
from experiments.message_slots.SlotCeiling import a34, lm, a5, mp, write, render


def audit(group, case, data, tok):
    entries = list(lm.history_entries(case))
    pairs = a5.group(entries, "session_index")
    pool, original = data["pool"], data["original"]
    base = a34.policy.select(entries, pairs, original, pool, {int(k): v for k, v in data["whole"].items()},
                             data["logits"], data["rows"]["user_first"], case["question"], tok)[0]["pool_reply"]
    gold = a5.marked_ids(case)
    fixed = set(base["ids"])
    candidates = [e for j in pool for e in pairs[j]
                  if mp.ident(e) in gold-fixed and e.metadata["speaker"] == "user"]
    for slots in (2, 3, 4):
        best = 0
        for n in range(1, slots-len(base["added"])+1):
            for extra in combinations(candidates, n):
                if base["incoming"] + sum(tok.count(e.text)+1 for e in extra) > 800:
                    continue
                keep = fixed.union(map(mp.ident, extra))
                ids = [mp.ident(e) for e in entries if mp.ident(e) in keep]
                if (tok.count("\n\n".join(e.text for e in entries if mp.ident(e) in keep)) <= 3200
                        and tok.count(render(entries, ids)) <= 3200):
                    best = n
                    break
        found = len(fixed & gold) + best
        yield dict(group=group, key=case["question_id"], slots=slots, found=found,
                   complete=int(found == len(gold)), gained=best, control=lm.sha(base["ids"]))


if __name__ == "__main__":
    import csv
    tok = a5.get_provider_tokenizer()
    with (a34.DEST / "cases.csv").open(encoding="utf8") as f:
        controls = {(r["group"], r["key"]): r["context"] for r in csv.DictReader(f) if r["mode"] == "pool_reply"}
    rows = [r for g, c, d, _ in a34.inputs(tok) if g in ("primary", "multi")
            for r in audit(g, c, d, tok)]
    assert len(rows) == 186 and all(r["control"] == controls[r["group"], r["key"]] for r in rows)
    write("fixed.csv", rows)

