"""A43. Score co-selected users in chronological order within a session."""
from itertools import combinations
from experiments.evidence_selection.ShortlistSearch import choose, gains, mp

MODES = ("neighbor8", "session", "nearby", "joint")
RADIUS = 8
BONUS = 0.05


def links(entries, scores):
    """Keys are chronological message positions, independent of retrieval order."""
    indices = [i for i, e in enumerate(entries) if mp.ident(e) in scores]
    assert len(indices) == len(scores)
    return {(a, b): (mp.ident(entries[a]), mp.ident(entries[b]))
            for a, b in combinations(indices, 2)
            if entries[a].metadata["session_index"] == entries[b].metadata["session_index"]}


def passages(entries, edges, clean):
    return {f"{a}.{b}": clean(entries[a]) + "\n" + clean(entries[b])
            for a, b in edges if b-a <= RADIUS}


def bonuses(scores, edges, logits):
    """Reward evidence that scores higher together than either component alone."""
    single = gains(scores)[0]
    combined = gains(logits)[0]
    weights = {m: {} for m in MODES}
    for (a, b), pair in edges.items():
        weights["session"][pair] = BONUS
        if b-a <= RADIUS:
            weights["nearby"][pair] = BONUS
            lift = combined[f"{a}.{b}"] - max(single[i] for i in pair)
            weights["joint"][pair] = max(0., lift)
    return weights


def select(options, entries, tok, weights):
    def objective(o):
        extra = sum(weights.get(pair, 0.) for pair in combinations(o["added"], 2))
        return o["net"] + extra, o["victim"] is None
    row, tested = choose(options, entries, tok, objective)
    return row, tested, objective(row)[0]
