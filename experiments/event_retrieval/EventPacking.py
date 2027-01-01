"""C6 packing experiment. No access to question IDs, types or annotations."""
from itertools import product

from experiments.event_retrieval.EventSearch import LIMIT, coverage, split

MODES = ("always", "pack", "target")


def choose(left, right, scores, cost, remaining):
    """Side lists are in full-query order with any additional hits appended."""
    best, chosen = None, []
    for (r, i), (s, j) in product(enumerate(left), enumerate(right)):
        if i == j or cost(i) + cost(j) > remaining:
            continue
        a, b = scores(i)[0], scores(j)[1]
        if a and b:
            value = (a+b, 1/(r+1)+1/(s+1), -r, -s)
            if best is None or value > best:
                best, chosen = value, [i, j]
    return chosen


def orders(question, full, prefix, words, cost, remaining, search):
    sides = split(question)
    choices = {"always": [], "pack": [], "target": []}
    visible, missing, added = (), None, []
    if sides:
        visible = tuple(coverage(side, prefix) for side in sides)
        pools = [full[:LIMIT], full[:LIMIT]]
        scores = {}

        def select():
            for pool in pools:
                for i in pool:
                    if i not in scores:
                        scores[i] = tuple(coverage(side, [words(i)]) for side in sides)
            return choose(*pools, scores.__getitem__, cost, remaining)

        choices["target"] = choices["pack"] = select()
        if visible.count(1.0) == 1:
            missing = 1 - visible.index(1.0)
            extra = search(sides[missing])[:LIMIT]
            added = [i for i in extra if i not in pools[missing]]
            pools[missing] = pools[missing] + added
            choices["target"] = select()
    rankings = {k: list(dict.fromkeys([*chosen, *full])) for k, chosen in choices.items()}
    return rankings, choices, visible, missing, added
