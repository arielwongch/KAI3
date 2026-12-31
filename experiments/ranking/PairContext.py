"""A37. Rank the optional user message with its pair but admit only the user."""
from experiments.message_slots.SecondSlot import expand, mp, render

# Integer weights for user rank and pair rank. Break ties with original user order.
WEIGHTS = {"blend": (1, 1), "pair": (0, 1), "guarded_blend": (1, 1)}
MODES = tuple(WEIGHTS)


def cost(mode, rank, pair_rank, reply_higher):
    user, pair = WEIGHTS[mode]
    if mode == "guarded_blend" and reply_higher:
        pair_rank = max(rank, pair_rank)
    return user*rank + pair*pair_rank


def select(entries, pairs, original, pool, whole, turns, first, restored, question, tok):
    units, _, owner, scores = expand(pairs, original, pool, whole, turns)
    lookup = {mp.ident(e): e for e in entries}
    positions = {k: i for i, k in enumerate(lookup)}
    users = [u for u in sorted(scores, key=lambda u: -scores[u])
             if units[u][0].metadata["speaker"] == "user"][:4]
    order = sorted(users, key=lambda u: -whole[owner[u]])
    prior = {mp.ident(e) for j in original for e in pairs[j]}
    kept = set(restored["ids"])
    trials, trace = {}, []
    if len(kept - prior) < 3:
        for rank, u in enumerate(users, 1):
            i = mp.ident(units[u][0])
            if i in kept or i in first["ids"]:
                continue
            j = owner[u]
            replies = [scores[v] for v in scores if owner[v] == j
                       and units[v][0].metadata["speaker"] == "assistant"]
            size = restored["incoming"] + tok.count(lookup[i].text) + 1
            d = dict(position=positions[i], rank=rank, pair_rank=order.index(u)+1,
                     reply_higher=int(bool(replies) and max(replies) > scores[u]),
                     user_score=scores[u], pair_score=whole[j], reply_score=max(replies, default=""),
                     incoming=size, reason="incoming_cap")
            trace.append(d)
            if size > 800:
                continue
            ids = [k for k in lookup if k in kept or k == i]
            raw = tok.count("\n\n".join(lookup[k].text for k in ids))
            reader = tok.count(render(entries, ids))
            if raw > 3200 or reader > 3200:
                d["reason"] = "raw_cap" if raw > 3200 else "reader_cap"
                continue
            d["reason"] = "feasible"
            trials[rank] = dict(ids=ids, tokens=raw, reader=reader, incoming=size)

    rows = {}
    for mode in MODES:
        options = {d["rank"]: cost(mode, d["rank"], d["pair_rank"], d["reply_higher"])
                   for d in trace if d["rank"] in trials}
        winner = min(options, key=options.get, default=None)
        rows[mode] = trials.get(winner, restored)
        for d in trace:
            d[mode] = int(d["rank"] == winner)
    return rows, trace

