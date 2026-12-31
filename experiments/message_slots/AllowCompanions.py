"""A31. Relax only the distinct-parent constraint on two ranked messages."""
from experiments.speaker_routing.SoftSpeaker import expand, a5, a10, a14, mp, render
from experiments.packing.PairCost import options


def proposals(gains, owner, cost, logits, allow_both):
    # Unit IDs are unique. Identity ownership admits same-parent combinations
    # without duplicating any message or altering rank, cost or stable ties.
    constraint = {i: i for i in logits} if allow_both else owner
    return options(gains, constraint, cost, logits, 1, False)


def same_parent(row):
    added = row["added"]
    return len(added) == 2 and added[0] == added[1]


def select(entries, pairs, original, pool, whole, turns, question, tok):
    units, prior, owner, logits = expand(pairs, original, pool, whole, turns)
    pack = a10.Pack(units, prior, question, tok, "session_index")
    gains = a14.a12.gains(logits)[1]
    results = {}
    for mode in ("message", "allow_both"):
        opts = proposals(gains, owner, pack.cost, logits, mode == "allow_both")
        row = a14.a11.optimize(pack, opts, None, "joint")
        row["added"] = [owner[i] for i in row["added"]]
        row["reader"] = tok.count(render(entries, row["ids"]))
        results[mode] = row
    old, new = results.values()
    assert not same_parent(old)
    assert old["ids"] == new["ids"] or same_parent(new)
    assert new["score"] >= old["score"]
    return results


def companion_checks(case, tok, entries, pairs, original, pool, whole, turns, rows):
    """After selection, force each missed marked companion alongside its sibling."""
    gold = a5.marked_ids(case)
    prior = set(rows["prior"]["ids"])
    baseline = set(rows["message"]["ids"])
    chosen = set(rows["allow_both"]["ids"])
    positions = {mp.ident(e): n for n, e in enumerate(entries)}
    units, keep, owner, logits = expand(pairs, original, pool, whole, turns)
    pack = a10.Pack(units, keep, case["question"], tok, "session_index")
    for j in rows["message"]["added"]:
        indices = tuple(i for i in logits if owner[i] == j)
        missed = [units[i][0] for i in indices if mp.ident(units[i][0]) in gold - baseline]
        if not missed:
            continue
        assert len(indices) == 2 and len(missed) == 1
        clue = mp.ident(missed[0])
        size = sum(pack.cost(i) for i in indices)
        forced = pack.try_pack(indices)
        fits = forced is not None and tok.count(render(entries, forced["ids"])) <= 3200
        ids = set(forced["ids"]) if fits else set()
        yield dict(key=case["question_id"], pair=j, position=positions[clue],
                   speaker=missed[0].metadata["speaker"], tokens=size, fits=int(fits),
                   recovered=int(clue in chosen), forced_prior_loss=len((gold & prior)-ids) if fits else "",
                   forced_loss_vs_message=len((gold & baseline)-ids) if fits else "",
                   forced_complete=int(gold <= ids) if fits else "")
