"""A33 independent replay. Report unmodified and lead-removal histories separately."""
import csv
from statistics import mean

from experiments.transfer import IndependentTransfer as multi
from experiments.transfer import SgdRecall as sgd
from experiments.transfer.IndependentTransfer import DEST, OUT, lp, lm, policy, a5, ce, A32, fingerprint
from experiments.message_slots.SelectiveAudit import a31, replay
from experiments.transfer.TransferContexts import mp

MODES = ("prior", "pair_keyword", "user_first", "allow_both", "enhanced", "guarded")


def evaluate(case, data, tok, encoder, stress, link):
    selected = {}
    decision = []

    def capture(entries, pairs, original, pool, whole, turns, rows):
        variants, reason = policy.replace(entries, pairs, original, pool, whole, turns,
                                          rows["user_first"], case["question"], tok)
        rows.update(variants)
        selected.update(rows)
        decision.append(reason)

    _, clues = replay(case, data, stress, tok, encoder, a31.policy.select, capture)
    prior = selected["prior"]
    if not stress:
        for name in ("prior", "pair_keyword", "user_first"):
            for field in ("ids", "tokens", "reader"):
                assert selected[name][field] == data["rows"][name][field]
    gold = a5.marked_ids(case)
    prior_ids = set(prior["ids"])
    entries = list(lm.history_entries(case))
    if link:
        session = case["haystack_session_ids"].index(case["answer_session_ids"][0])
        turns = [mp.ident(e) for e in entries if e.metadata["session_index"] == session]
        anchor = turns[link["offer"]]
        assert gold == {turns[link["answer"]]}
    else:
        assert len({e.metadata["session_index"] for e in entries if mp.ident(e) in gold}) >= 2
    group = "sgd_stress" if stress else ("sgd" if link else "multi")
    rows = []
    for mode in MODES:
        row = selected[mode]
        ids = set(row["ids"])
        baseline = set(selected["user_first"]["ids"])
        lost = [c for c in clues if c["user_first"] and not c[mode]]
        rows.append(dict(group=group, key=case["question_id"], mode=mode, decision=decision[0],
                         required=len(gold), found=len(ids & gold), complete=int(gold <= ids),
                         missing=len(gold-prior_ids), available=sum(c["in_pool"] for c in clues),
                         recovered=len((ids-prior_ids) & gold), evicted=len((prior_ids-ids) & gold),
                         user_displaced=sum(c["speaker"] == "user" and not c["prior"] for c in lost),
                         win=int(gold <= ids and not gold <= baseline),
                         loss=int(gold <= baseline and not gold <= ids),
                         linked=int(gold <= ids and anchor in ids) if link else "",
                         incoming=row.get("incoming", 0), reader=row["reader"], context=lm.sha(row["ids"])))
    return rows, [dict(group=group, **c) for c in clues]


def write(name, rows):
    with (DEST / name).open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def compare(rows, name):
    focus = {r["key"]: r for r in rows if r["mode"] == "guarded"}
    other = [r for r in rows if r["mode"] == name]
    assert len(focus) == len(other)
    return dict(against=name,
                wins=sum(focus[r["key"]]["complete"] > r["complete"] for r in other),
                losses=sum(focus[r["key"]]["complete"] < r["complete"] for r in other),
                ties=sum(focus[r["key"]]["complete"] == r["complete"] for r in other),
                changed=sum(focus[r["key"]]["context"] != r["context"] for r in other))


def main():
    tok = a5.get_provider_tokenizer()
    encoder = ce.Encoder()
    rows, clues, totals, comparisons = [], [], [], []
    for source, module in (("sgd", sgd), ("multi", multi)):
        cases, manifest = module.cohort()
        assert manifest == lp.read(DEST / f"{source}-cohort.json")
        assert manifest["policy"] == fingerprint(policy) == lp.read(A32 / "freeze.json")["policy"]
        for case in cases:
            key = case["question_id"]
            data = lp.read(OUT / f"{source}-{key}.json")
            assert data["identity"] == lm.sha([manifest, key, tok.identity, data["limit"]])
            for stress in ([False, True] if source == "sgd" else [False]):
                batch, trace = evaluate(case, data, tok, encoder, stress,
                                        manifest.get("links", {}).get(key))
                rows.extend(batch)
                clues.extend(trace)
        print(source, len(cases), flush=True)
    for group, n in (("multi", 20), ("sgd", 24), ("sgd_stress", 24)):
        subset = [r for r in rows if r["group"] == group]
        for mode in MODES:
            batch = [r for r in subset if r["mode"] == mode]
            assert len(batch) == len({r["key"] for r in batch}) == n
            sums = {k: sum(r[k] for r in batch) for k in
                    ("required", "found", "complete", "missing", "available", "recovered", "evicted", "user_displaced")}
            totals.append(dict(group=group, mode=mode, n=n, **sums,
                               linked=sum(r["linked"] for r in batch) if group != "multi" else "",
                               mean_incoming=round(mean(r["incoming"] for r in batch), 2),
                               mean_reader=round(mean(r["reader"] for r in batch), 2)))
            if mode != "guarded":
                comparisons.append(dict(group=group, **compare(subset, mode)))
    write("summary.csv", totals)
    write("comparisons.csv", comparisons)
    write("cases.csv", rows)
    write("clues.csv", clues)


if __name__ == "__main__":
    main()
