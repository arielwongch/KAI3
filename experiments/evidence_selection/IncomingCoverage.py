"""A49. Maximize top-three user coverage under the A47 mixed eviction decision."""
from collections import defaultdict
from functools import lru_cache
from types import SimpleNamespace

from experiments.evidence_selection import ShortlistSearch as search
from experiments.packing.PackingCeiling import a47, a5, export, lm, rank, read, shortlist

DEST = a47.DEST.parents[1] / "2026-12-27" / "a49"
MODES = ("mixed", "users", "protected", "strict")


def targets(ranked, base, mode):
    """The shortlist is already in raw score order. No question or label inputs."""
    users = [i for i, role, _ in ranked if role == "user"]
    replies = [i for i, role, _ in ranked if role == "assistant"]
    if mode == "protected":
        guard = {i for i, role, _ in ranked[:2] if role == "assistant"}
    elif mode == "strict":
        guard = set(replies[:2])
    elif mode == "users":
        guard = set()
    else:
        raise ValueError(mode)
    return set(users[:3]), guard.intersection(base["added"])


def select(ranked, base, options, entries, tok, mode):
    users, guard = targets(ranked, base, mode)
    eligible = [o for o in options if o["victim"] == base["victim"] and guard <= set(o["added"])]
    return search.choose(eligible, entries, tok,
                         lambda o: (len(users.intersection(o["added"])), o["net"]))[0]


def evaluate(item, tok, ref):
    group, case, data, entries, pairs, prior, pool, scores = item
    turns = {**data["logits"], **scores}
    whole = {int(k): v for k, v in data["whole"].items()}
    priors = ({int(k): v for k, v in data["prior_scores"].items()} if "prior_scores" in data
              else {j: turns[f"p{j}"] for j in prior})
    ranked = rank(pairs, pool, whole, turns)[:8]
    offered = shortlist(ranked, "mixed")
    assert len(offered) == 8
    cached = SimpleNamespace(count=lru_cache(2500)(tok.count))
    options = list(search.choices(entries, pairs, prior, offered, priors, case["question"], cached))
    base = search.choose(options, entries, cached, lambda o: (o["net"], o["victim"] is None))[0]
    assert lm.sha(base["ids"]) == ref["context"]
    answers = {"mixed": base}
    for mode in MODES[1:]:
        answers[mode] = select(ranked, base, options, entries, cached, mode)
    # Freeze all selections before scoring.
    gold = a5.marked_ids(case)
    assert len(gold & base["keep"]) == int(ref["found"]) and len(gold) == int(ref["required"])
    lookup = {search.mp.ident(e): e for e in entries}
    old = {search.mp.ident(e) for j in prior for e in pairs[j]}
    missing = {i for i in gold - old if lookup[i].metadata["speaker"] == "assistant"}
    users, _ = targets(ranked, base, "users")
    rows = []
    for mode, row in answers.items():
        ids = [i for i in lookup if i in row["keep"]]
        assert ids == row["ids"] and row["keep"] - old == set(row["added"]) <= offered.keys()
        assert row["victim"] == base["victim"] and row["victim"] != prior[0]
        assert old - row["keep"] == old - base["keep"] and len(row["added"]) <= 3
        assert cached.count("\n\n".join(lookup[i].text for i in ids)) == row["tokens"] <= 3200
        assert cached.count(search.render(entries, ids)) == row["reader"] <= 3200
        assert sum(cached.count(lookup[i].text)+1 for i in row["added"]) == row["incoming"] <= 800
        assert len(users & row["keep"]) >= len(users & base["keep"])
        def positions(wanted):
            return " ".join(str(n) for n, i in enumerate(lookup) if i in wanted)
        rows.append(dict(group=group, key=case["question_id"], mode=mode, required=len(gold),
                         found=len(gold & row["keep"]), complete=int(gold <= row["keep"]),
                         wins=int(gold <= row["keep"] and not gold <= base["keep"]),
                         losses=int(gold <= base["keep"] and not gold <= row["keep"]),
                         changed=int(row["ids"] != base["ids"]), missing_replies=len(missing),
                         restored=len(missing & row["keep"]),
                         lost_replies=len((missing & base["keep"]) - row["keep"]),
                         users=len(users & row["keep"]), incoming=row["incoming"], reader=row["reader"],
                         added=positions(row["added"]), removed=positions(old-row["keep"]),
                         gained_marks=positions((gold & row["keep"])-base["keep"]),
                         lost_marks=positions((gold & base["keep"])-row["keep"])))
    return rows


def main():
    cases, manifest, previous, _ = a47.freeze()
    tok = a5.get_provider_tokenizer()
    refs = {(r["group"], r["key"]):r for r in read(a47.DEST / "cases.csv") if r["mode"]=="mixed"}
    assert len(refs) == 206
    details = []
    batches = defaultdict(list)
    for n, item in enumerate(a47.histories(cases, manifest, previous, tok), 1):
        ref = refs.pop((item[0], item[1]["question_id"]))
        rows = evaluate(item, tok, ref)
        details.extend(rows)
        for row in rows:
            batches[row["group"], row["mode"]].append(row)
        if n % 40 == 0:
            print("Checked", n, flush=True)
    assert not refs and len(details) == 206 * len(MODES)
    summary = []
    for (group, mode), rows in batches.items():
        sums = {k: sum(r[k] for r in rows) for k in rows[0] if isinstance(rows[0][k], int)}
        summary.append(dict(group=group, mode=mode, n=len(rows), **sums))
    DEST.mkdir(parents=True, exist_ok=True)
    export("cases.csv", details, DEST)
    export("summary.csv", summary, DEST)
    print("Wrote", DEST)


if __name__ == "__main__":
    main()
