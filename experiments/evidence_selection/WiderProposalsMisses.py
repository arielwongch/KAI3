"""A42 post-run diagnostics for feasible but missed complete contexts."""
import csv
from experiments.evidence_selection import WiderProposalsAudit as audit
from experiments.evidence_selection.WiderProposalsAudit import DEST, OUT, a5, lp, lm, mp, pools, search, export


def main():
    cases, manifest = audit.freeze()
    tok = a5.get_provider_tokenizer()
    with (DEST / "cases.csv").open(encoding="utf8") as f:
        misses = feasible_misses(list(csv.DictReader(f)))
    results = []
    for case, data, entries, pairs, alt, docs, digest in pools.inputs(cases, manifest, tok):
        key = case["question_id"]
        if key not in misses:
            continue
        saved = lp.read(OUT / f"{key}.json")
        assert saved["identity"] == digest
        whole = {int(k): v for k, v in data["whole"].items()}
        turns = {**data["logits"], **saved["scores"]}
        priors = {int(k): v for k, v in data["prior_scores"].items()}
        positions = {mp.ident(e): i for i, e in enumerate(entries)}
        gold = a5.marked_ids(case)
        for r in misses[key]:
            neighbor, width = pools.MODES[r["mode"]]
            order = search.users(pairs, alt if neighbor else data["pool"], whole, turns)
            args = entries, pairs, data["original"], dict(list(order.items())[:width]), priors, case["question"], tok
            opts = list(search.choices(*args))
            for name, eligible in (("chosen", opts), ("complete", [o for o in opts if gold <= o["keep"]])):
                row, _ = search.choose(eligible, entries, tok, lambda o: (o["net"], o["victim"] is None))
                if name == "chosen":
                    assert lm.sha(row["ids"]) == r["context"]
                results.append(dict(key=key, mode=r["mode"], context=name, net=row["net"],
                                    victim=row["victim"], incoming=row["incoming"], reader=row["reader"],
                                    positions=" ".join(str(positions[i]) for i in row["added"]),
                                    ranks=" ".join(str(list(order).index(i)+1) for i in row["added"])))
    if results:
        export("alternatives.csv", results, DEST)


def feasible_misses(rows):
    missed = {}
    for r in rows:
        if r["ceiling"] == "1" and r["complete"] == "0":
            missed.setdefault(r["key"], []).append(r)
    return missed


if __name__ == "__main__":
    main()
