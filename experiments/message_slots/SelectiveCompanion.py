"""A32. Offer the user-first leader's reply when both are top-two messages."""
from experiments.message_slots.AllowCompanions import expand, a10, mp, render


def candidate(units, owner, logits, selected):
    order = sorted(logits, key=lambda i: -logits[i])
    lead = next((i for i in order if mp.ident(units[i][0]) in selected
                 and units[i][0].metadata["speaker"] == "user"), None)
    if lead is None:
        return (), "no_selected_user"
    reply = next((i for i in order if owner[i] == owner[lead]
                  and units[i][0].metadata["speaker"] == "assistant"), None)
    if reply is None:
        return (), "no_assistant"
    if set(order[:2]) != {lead, reply}:
        return (), "outside_top_two"
    return tuple(sorted((lead, reply))), "eligible"


def decide(base, trial):
    if trial is None:
        return {"unguarded": base, "guarded": base}
    safe = trial["evicted"] <= base["evicted"]
    return {"unguarded": trial, "guarded": trial if safe else base}


def replace(entries, pairs, original, pool, whole, turns, baseline, question, tok):
    units, prior, owner, logits = expand(pairs, original, pool, whole, turns)
    indices, reason = candidate(units, owner, logits, set(baseline["ids"]))
    trial = None
    if indices:
        pack = a10.Pack(units, prior, question, tok, "session_index")
        trial = pack.try_pack(indices)
        if trial is None:
            reason = "incoming_cap" if sum(map(pack.cost, indices)) > 800 else "packing"
        else:
            trial = dict(trial, added=[owner[i] for i in indices],
                         reader=tok.count(render(entries, trial["ids"])))
            if trial["reader"] > 3200:
                trial, reason = None, "reader_cap"
            elif trial["evicted"] > baseline["evicted"]:
                reason = "extra_eviction"
            else:
                reason = "accepted"
    return decide(baseline, trial), reason
