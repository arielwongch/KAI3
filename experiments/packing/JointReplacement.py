"""A40. Choose up to three proposed messages and at most one whole-pair eviction."""
from itertools import combinations
from experiments.ranking.LearnedRelevance import gains
from experiments.packing.Replacement import a10, mp, render

MODES = ("count", "gain")


def priority(mode, option):
    tail = (option["net"], option["victim"] is None, -option["reader"])
    if mode == "gain":
        return tail
    if mode == "count":
        return (len(option["positions"]), *tail)
    raise ValueError(mode)


def select(entries, pairs, original, pool, proposal, incoming_scores, prior_scores, question, tok):
    lookup = {mp.ident(e): e for e in entries}
    positions = {i: n for n, i in enumerate(lookup)}
    members = {j: set(map(mp.ident, pairs[j])) for j in original}
    prior = set.union(*members.values())
    offered = [i for i in proposal["ids"] if i not in prior]
    assert len(offered) <= 3 and set(offered) <= {mp.ident(e) for j in pool for e in pairs[j]}
    query = set(a10.a5.terms(question))
    terms = {i: query.intersection(a10.a5.terms(a10.a9.spoken([lookup[i]])))
             for i in prior.union(offered)}

    def cover(ids):
        return set().union(*(terms[i] for i in ids))

    known = cover(prior)
    add_scores = gains({i: incoming_scores[i] for i in offered})[0]
    drop_scores = gains(prior_scores)[0]
    costs = {i: tok.count(lookup[i].text)+1 for i in offered}
    options = []
    for n in range(len(offered)+1):
        for subset in combinations(offered, n):
            size = sum(costs[i] for i in subset)
            if size > 800:
                continue
            gross = sum(add_scores[i] for i in subset)
            for j in [None, *reversed(original[1:])] if subset else [None]:
                keep = (prior - members.get(j, set())).union(subset)
                if not known <= cover(keep):
                    continue
                ids = [i for i in lookup if i in keep]
                raw = tok.count("\n\n".join(lookup[i].text for i in ids))
                if raw > 3200:
                    continue
                reader = tok.count(render(entries, ids))
                if reader > 3200:
                    continue
                options.append(dict(ids=ids, tokens=raw, reader=reader, incoming=size,
                                    positions=tuple(positions[i] for i in subset), victim=j,
                                    gross=gross, net=gross-drop_scores.get(j, 0)))
    rows = {mode: max(options, key=lambda o: priority(mode, o)) for mode in MODES}
    return rows, options
