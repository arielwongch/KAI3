"""Exact A40 net-relevance search over shortlists larger than three."""
from itertools import combinations
from experiments.packing.JointReplacement import a10, gains, mp, render


def users(pairs, pool, whole, turns):
    scores = {}
    for j in pool:
        for i, e in enumerate(pairs[j]):
            if e.metadata["speaker"] == "user":
                tag = f"{j}.{i}"
                scores[mp.ident(e)] = turns[tag] if tag in turns else whole[j]
    return dict(sorted(scores.items(), key=lambda kv: -kv[1]))


def choices(entries, pairs, original, scores, prior_scores, question, tok):
    lookup = {mp.ident(e): e for e in entries}
    members = {j: set(map(mp.ident, pairs[j])) for j in original}
    prior = set.union(*members.values())
    assert prior.isdisjoint(scores) and scores.keys() <= lookup.keys()
    offered = [i for i in lookup if i in scores]
    query = set(a10.a5.terms(question))
    terms = {i: query.intersection(a10.a5.terms(a10.a9.spoken([lookup[i]])))
             for i in prior.union(offered)}

    def cover(ids):
        return set().union(*(terms[i] for i in ids))

    known = cover(prior)
    add = gains(scores)[0]
    drop = gains(prior_scores)[0]
    costs = {i: tok.count(lookup[i].text)+1 for i in offered}
    for n in range(min(3, len(offered))+1):
        for subset in combinations(offered, n):
            size = sum(costs[i] for i in subset)
            if size > 800:
                continue
            gross = sum(add[i] for i in subset)
            for j in [None, *reversed(original[1:])] if subset else [None]:
                keep = (prior - members.get(j, set())).union(subset)
                if known <= cover(keep):
                    yield dict(keep=keep, added=subset, victim=j, incoming=size,
                               net=gross-drop.get(j, 0))


def choose(options, entries, tok, objective):
    """Only render contenders. Test every tied score to preserve A40 reader tie breaks."""
    winner = top = None
    tested = 0
    for option in sorted(options, key=objective, reverse=True):
        score = objective(option)
        if top is not None and score < top:
            break
        tested += 1
        selected = [e for e in entries if mp.ident(e) in option["keep"]]
        raw = tok.count("\n\n".join(e.text for e in selected))
        if raw > 3200:
            continue
        ids = [mp.ident(e) for e in selected]
        reader = tok.count(render(entries, ids))
        if reader <= 3200 and (winner is None or reader < winner["reader"]):
            winner = dict(option, ids=ids, tokens=raw, reader=reader)
            top = score
    assert winner is not None
    return winner, tested


def select(entries, pairs, original, scores, prior_scores, question, tok):
    options = list(choices(entries, pairs, original, scores, prior_scores, question, tok))
    return choose(options, entries, tok, lambda o: (o["net"], o["victim"] is None))
