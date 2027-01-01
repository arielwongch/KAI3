"""A44. Same eight candidate slots, three independent speaker policies."""
from experiments.message_slots.ThirdMessageAudit import mp

RULES = ("user", "mixed", "reserved")


def rank(pairs, pool, whole, turns):
    rows = []
    for j in pool:
        for i, e in enumerate(pairs[j]):
            tag = f"{j}.{i}"
            score = turns[tag] if tag in turns else whole[j]
            rows.append((mp.ident(e), e.metadata["speaker"], score))
    assert len({r[0] for r in rows}) == len(rows)
    return sorted(rows, key=lambda r: -r[2])


def shortlist(ranked, rule):
    users = [r for r in ranked if r[1] == "user"]
    replies = [r for r in ranked if r[1] == "assistant"]
    if rule == "user":
        chosen = users[:8]
    elif rule == "mixed":
        chosen = ranked[:8]
    elif rule == "reserved":
        chosen = users[:6] + replies[:2]
        if len(chosen) < 8:
            chosen += [r for r in ranked if r not in chosen][:8-len(chosen)]
    else:
        raise ValueError(rule)
    return {i: score for i, _, score in chosen}
