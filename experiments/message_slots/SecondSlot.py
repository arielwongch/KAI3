"""A34. Hold the selected user leader fixed and contest only the second slot."""
from experiments.message_slots.AllowCompanions import expand, a10, mp, render

MODES = ("sibling", "pool_reply")


def contest(units, owner, scores, selected, sibling):
    order = sorted(scores, key=lambda i: -scores[i])
    included = [i for i in order if mp.ident(units[i][0]) in selected]
    leader = next((i for i in included if units[i][0].metadata["speaker"] == "user"), None)
    if leader is None:
        return None, None, None, "no_user"
    incumbent = next((i for i in included if i != leader), None)
    challenger = next((i for i in order if units[i][0].metadata["speaker"] == "assistant"
                       and (not sibling or owner[i] == owner[leader])), None)
    if challenger is None:
        reason = "no_reply"
    elif incumbent is not None and scores[challenger] <= scores[incumbent]:
        reason = "incumbent"
    else:
        reason = "trial"
    return leader, incumbent, challenger, reason


def select(entries, pairs, original, pool, whole, turns, base, question, tok):
    units, prior, owner, scores = expand(pairs, original, pool, whole, turns)
    pack = a10.Pack(units, prior, question, tok, "session_index")
    position = {mp.ident(e): n for n, e in enumerate(entries)}

    def pos(i):
        return position[mp.ident(units[i][0])] if i is not None else None

    rows, diagnostics = {}, {}
    for mode in MODES:
        lead, other, reply, reason = contest(units, owner, scores, set(base["ids"]), mode == "sibling")
        row = base
        if reason == "trial":
            ids = tuple(sorted((lead, reply)))
            trial = pack.try_pack(ids)
            if trial is None:
                reason = "incoming_cap" if sum(map(pack.cost, ids)) > 800 else "packing"
            elif trial["evicted"] > base["evicted"]:
                reason = "extra_eviction"
            elif (count := tok.count(render(entries, trial["ids"]))) > 3200:
                reason = "reader_cap"
            else:
                row = dict(trial, reader=count, added=[owner[i] for i in ids])
                reason = "accepted"
        assert row["evicted"] <= base["evicted"]
        assert lead is None or mp.ident(units[lead][0]) in row["ids"]
        rows[mode] = row
        diagnostics[mode] = dict(reason=reason, lead=pos(lead), incumbent=pos(other),
                                 reply=pos(reply), same_pair=int(lead is not None and reply is not None
                                                                and owner[lead] == owner[reply]),
                                 margin=scores[reply]-scores[other] if None not in (reply, other) else None)
    return rows, diagnostics
