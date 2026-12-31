"""Post-run rank and budget checks on A41 misses. No policy changes."""
import csv
from experiments.retrieval.EvidenceCeiling import witness
from experiments.message_slots.ThirdMessageAudit import a34, a35
from experiments.transfer.JointTransferAudit import DEST, OUT, a5, cohort, identity, lm, lp, mp, export


def main():
    with (DEST / "limits.csv").open(encoding="utf8") as f:
        misses = {r["key"] for r in csv.DictReader(f) if r["gain"] == "0"}
    cases, manifest = cohort()
    assert manifest == lp.read(DEST / "cohort.json")
    tok = a5.get_provider_tokenizer()
    diagnostics = []
    for case in cases:
        key = case["question_id"]
        if key not in misses:
            continue
        data = lp.read(OUT / f"{key}.json")
        assert data["identity"] == identity(manifest, key, tok, data["limit"])
        entries = list(lm.history_entries(case))
        pairs = a5.group(entries, "session_index")
        pool, original = data["pool"], data["original"]
        whole = {int(k): v for k, v in data["whole"].items()}
        args = entries, pairs, original, pool, whole, data["logits"], data["rows"]["user_first"]
        base = a34.policy.select(*args, case["question"], tok)[0]["pool_reply"]
        offered = set(a35.extend(*args, base, tok)[0]["three"]["ids"])
        units, _, _, scores = a34.policy.expand(pairs, original, pool, whole, data["logits"])
        ranked = [mp.ident(units[i][0]) for i in sorted(scores, key=lambda i: -scores[i])]
        users = [mp.ident(units[i][0]) for i in sorted(scores, key=lambda i: -scores[i])
                 if units[i][0].metadata["speaker"] == "user"]
        members = [set(map(mp.ident, pairs[j])) for j in original]
        prior = set.union(*members)
        gold = a5.marked_ids(case)
        missing = gold - prior
        size = sum(tok.count(e.text)+1 for e in entries if mp.ident(e) in missing)
        proof = witness(entries, members, prior & gold, missing, tok) if len(missing) <= 3 and size <= 800 else None
        for pos, e in enumerate(entries):
            i = mp.ident(e)
            if i not in missing:
                continue
            diagnostics.append(dict(key=key, position=pos, role=e.metadata["speaker"],
                                    in_pool=int(i in ranked), proposed=int(i in offered),
                                    message_rank=ranked.index(i)+1 if i in ranked else "",
                                    user_rank=users.index(i)+1 if i in users else "",
                                    needed_tokens=size, fits_relaxed=int(bool(proof)),
                                    dropped_pairs=sum(not p.intersection(proof[0]) for p in members) if proof else ""))
    if diagnostics:
        export("misses.csv", diagnostics, DEST)


if __name__ == "__main__":
    main()
