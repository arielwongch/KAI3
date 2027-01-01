"""A30. Cross the source of relevance with the price of incoming tokens."""
from itertools import combinations

from experiments.speaker_routing.SoftSpeaker import expand, a10, a14, mp, render

MODES = {"message": (False, 1), "message_cost": (False, 2),
         "parent": (True, 1), "parent_cost": (True, 2)}


def options(gains, owner, cost, logits, multiplier, parent):
    proposals = []
    for n in (1, 2):
        for ids in combinations(logits, n):
            if n == 2 and owner[ids[0]] == owner[ids[1]]:
                continue
            size = sum(cost(i) for i in ids)
            if size > 800:
                continue
            value = sum(gains[owner[i] if parent else i] for i in ids) - n - multiplier * size / 800
            proposals.append((value, ids))
    # A11 keeps the first equal-valued feasible plan. Preserve A29 order for message scoring.
    return sorted(proposals, key=lambda x: (-x[0], -sum(logits[i] for i in x[1]) if parent else 0))


def select(entries, pairs, original, pool, whole, turns, question, tok):
    units, prior, owner, logits = expand(pairs, original, pool, whole, turns)
    pack = a10.Pack(units, prior, question, tok, "session_index")
    parent_gain = a14.a12.gains({j: whole[j] for j in pool})[1]
    message_gain = a14.a12.gains(logits)[1]
    rows = {}
    for mode, (parent, multiplier) in MODES.items():
        proposals = options(parent_gain if parent else message_gain, owner, pack.cost,
                            logits, multiplier, parent)
        row = a14.a11.optimize(pack, proposals, None, "joint")
        row["added"] = [owner[i] for i in row["added"]]
        row["reader"] = tok.count(render(entries, row["ids"]))
        rows[mode] = row
    return rows
