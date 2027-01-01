"""A39. Replay A35's additions in score order with at most one prior pair removed."""
from experiments.message_slots.SecondSlot import a10, mp, render

MODES = ("prior", "three", "append", "one", "guard")


def select(entries, pairs, original, pool, proposal, incoming_scores, prior_scores, question, tok):
    """Keep the top prior pair and original query-term coverage. No labels used."""
    lookup = {mp.ident(e): e for e in entries}
    positions = {i: n for n, i in enumerate(lookup)}
    members = {j: set(map(mp.ident, pairs[j])) for j in original}
    prior = set.union(*members.values())
    candidates = [i for i in proposal["ids"] if i not in prior]
    assert len(candidates) <= 3 and set(candidates) <= {mp.ident(e) for j in pool for e in pairs[j]}
    candidates.sort(key=lambda i: -incoming_scores[i])
    query = set(a10.a5.terms(question))
    terms = {i: query.intersection(a10.a5.terms(a10.a9.spoken([lookup[i]])))
             for i in prior.union(candidates)}

    def cover(ids):
        return set().union(*(terms[i] for i in ids))

    known = cover(prior)
    order = sorted(reversed(original[1:]), key=prior_scores.get)
    cache = {}

    def pack(ids):
        key = frozenset(ids)
        if key not in cache:
            ordered = [i for i in lookup if i in ids]
            raw = tok.count("\n\n".join(lookup[i].text for i in ordered))
            reader = tok.count(render(entries, ordered))
            size = sum(tok.count(lookup[i].text)+1 for i in ids-prior)
            cache[key] = (dict(ids=ordered, tokens=raw, reader=reader, incoming=size)
                          if raw <= 3200 and reader <= 3200 and size <= 800 else None)
        return cache[key]

    rows = dict(prior=pack(prior), three=proposal)
    traces = []
    for mode in MODES[2:]:
        kept = prior.copy()
        removed = None
        for i in candidates:
            trial = kept | {i}
            victim = None
            if pack(trial):
                reason = "append"
                kept = trial
            elif mode == "append" or removed is not None:
                reason = "no_eviction"
            else:
                reason = "no_fit"
                for j in order:
                    reduced = trial - members[j]
                    if not known <= cover(reduced) or not pack(reduced):
                        continue
                    victim = j
                    if mode == "guard" and incoming_scores[i] <= prior_scores[j]:
                        reason = "score_block"
                    else:
                        reason = "replace"
                        kept, removed = reduced, j
                    break
            traces.append(dict(mode=mode, position=positions[i], action=reason,
                               incoming_score=incoming_scores[i], victim=victim,
                               victim_score=prior_scores[victim] if victim is not None else None))
        rows[mode] = pack(kept)
    return rows, traces
