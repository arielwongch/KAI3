"""A29. Keep each candidate message eligible and bias, never gate, by speaker."""
from itertools import combinations

from experiments.transfer.FreshUserTransfer import a5, a10, a14, mp, render
from experiments.speaker_routing.SpeakerFollowup import followup

BONUS = 0.5
MODES = ("neutral", "constant_user", "soft")


def expand(pairs, original, pool, whole, turns):
    """Preserve chronological unit order while retaining intact prior pairs."""
    assert len(pool) == len(set(pool)) and set(original).isdisjoint(pool)
    starts, units, owner, logits = {}, [], {}, {}
    candidates = set(pool)
    for j, pair in enumerate(pairs):
        starts[j] = len(units)
        if j not in candidates:
            units.append(pair)
            continue
        for k, entry in enumerate(pair):
            u = len(units)
            owner[u] = j
            logits[u] = whole[j] if len(pair) == 1 else turns[f"{j}.{k}"]
            units.append([entry])
    # Keep A17 pool order for ties.
    order = [starts[j] + k for j in pool for k in range(len(pairs[j]))]
    assert len(order) == len(logits) == len({mp.ident(units[i][0]) for i in order})
    return units, [starts[j] for j in original], owner, {i: logits[i] for i in order}


def options(gains, owner, cost, roles, prefer):
    benefits = {i: v + (BONUS if roles[i] == prefer else 0) for i, v in gains.items()}
    proposals = []
    for n in (1, 2):
        for ids in combinations(gains, n):
            if n == 2 and owner[ids[0]] == owner[ids[1]]:
                continue
            size = sum(cost(i) for i in ids)
            if size <= 800:
                proposals.append((sum(benefits[i] for i in ids) - n - size / 800, ids))
    return sorted(proposals, key=lambda x: -x[0])


def select(entries, pairs, original, pool, whole, turns, question, tok):
    units, prior, owner, logits = expand(pairs, original, pool, whole, turns)
    pack = a10.Pack(units, prior, question, tok, "session_index")
    roles = {i: units[i][0].metadata["speaker"] for i in logits}
    gains = a14.a12.gains(logits)[1]
    path, _ = followup(question)
    preference = dict(neutral=None, constant_user="user",
                      soft="assistant" if path == "pair_keyword" else "user")
    results = {}
    for mode, prefer in preference.items():
        proposals = options(gains, owner, pack.cost, roles, prefer)
        row = a14.a11.optimize(pack, proposals, None, "joint")
        row["added"] = [owner[i] for i in row["added"]]
        row["reader"] = tok.count(render(entries, row["ids"]))
        results[mode] = row
    return results
