"""Alternative rankers over a single frozen DialogueArchive."""
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from DialogueArchive import order


def window(index, ranking):
    """Expand individual turns to immediate same-session neighbors, once each."""
    if any(len(unit) != 1 for unit in index.units):
        raise ValueError("Window expansion requires individual turns")
    sessions = [unit[0].metadata["session"] for unit in index.units]
    seen = set()
    for i in ranking:
        for j in (i, i - 1, i + 1):
            if 0 <= j < len(sessions) and sessions[i] == sessions[j] and j not in seen:
                seen.add(j)
                yield j


def relevance(ranking):
    scores = np.zeros(len(ranking))
    scores[ranking] = 20 / (20 + np.arange(len(ranking)))
    return scores


def mmr(ranking, cosine, weight=.7):
    """Greedy MMR over a rank-decayed fusion prior and maximum redundancy."""
    if not 0 <= weight <= 1:
        raise ValueError("Invalid relevance weight")
    prior = relevance(ranking)
    redundancy = np.zeros(len(ranking))
    chosen = np.zeros(len(ranking), dtype=bool)
    for _ in ranking:
        score = weight * prior - (1 - weight) * redundancy
        score[chosen] = -np.inf
        i = int(score.argmax())
        chosen[i] = True
        redundancy = np.maximum(redundancy, cosine[i])
        yield i


def transition(similarity, degree=8):
    """Row stochastic nearest-neighbor graph with self-loops for isolates."""
    if degree < 1:
        raise ValueError("Degree must be positive")
    edges = np.maximum(similarity, 0)
    np.fill_diagonal(edges, 0)
    far = np.argsort(-edges, axis=1, kind="stable")[:, degree:]
    np.put_along_axis(edges, far, 0, axis=1)
    isolated = np.flatnonzero(edges.sum(axis=1) == 0)
    edges[isolated, isolated] = 1
    return edges / edges.sum(axis=1, keepdims=True)


def graph_rank(ranking, graph):
    """Personalized PageRank from top fusion matches, blended with direct rank."""
    prior = relevance(ranking)
    seed = np.zeros_like(prior)
    seed[ranking[:12]] = prior[ranking[:12]]
    seed /= seed.sum()
    p = seed
    for _ in range(50):
        updated = .25 * seed + .75 * (p @ graph)
        if np.abs(updated - p).sum() < 1e-8:
            p = updated
            break
        p = updated
    return order(.55 * prior + .45 * p / p.max())


class PairGraph:
    """Small conversation index. Quadratic construction is intended for this pilot."""
    def __init__(self, index):
        v = np.add.reduceat(index.vectors, index.starts, axis=0)
        v /= np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)
        self.cosine = v @ v.T
        texts = [" ".join(e.text.partition("] ")[2] for e in unit) for unit in index.units]
        try:
            terms = TfidfVectorizer(stop_words="english", ngram_range=(1, 2),
                                    dtype=np.float32).fit_transform(texts)
            lexical = (terms @ terms.T).toarray()
        except ValueError as exc:
            if "empty vocabulary" not in str(exc):
                raise
            lexical = np.zeros_like(self.cosine)
        self.graph = transition(.5 * lexical + .5 * self.cosine)

