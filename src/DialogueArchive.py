"""Experimental searchable dialogue archive with optional compact working memory."""
from collections import Counter
from copy import deepcopy
import math
import re
from time import perf_counter

import numpy as np

from Embeddings import LocalEmbeddings, embed_checked
from MemoryEntry import MemoryEntry


def words(text):
    return re.findall(r"\w+", text.casefold())


def order(scores):
    return sorted(range(len(scores)), key=lambda i: (-scores[i], i))


def fuse(dense, lexical):
    """Reciprocal rank fusion. No keyword vote for zero-overlap documents."""
    scores = [0.] * len(dense)
    for values in (dense, lexical):
        for rank, i in enumerate(order(values), 1):
            if values is dense or values[i] > 0:
                scores[i] += 1 / (60 + rank)
    return scores


class DialogueArchive:
    """Frozen, single-conversation index. Only original dialogue enters the index."""

    def __init__(self, entries, tokenizer, width=1, embedder=None):
        if width not in (1, 2):
            raise ValueError("Expected turns or pairs")
        self.embedder = embedder or LocalEmbeddings()
        self.tokenizer = tokenizer
        units = []
        for e in entries:
            if (not units or len(units[-1]) == width or
                    units[-1][-1].metadata["session"] != e.metadata["session"]):
                units.append([])
            units[-1].append(deepcopy(e))
        if not units:
            raise ValueError("Empty conversation")
        self.units = units
        self.text = ["\n\n".join(e.text for e in u) for u in units]
        self.length = [tokenizer.count(t) for t in self.text]
        # Strip benchmark session and ID prefixes for ranking, keep report dates.
        keys = ["\n".join(e.metadata["timestamp"] + " " + e.text.partition("] ")[2]
                          for e in u) for u in units]
        self.tf = [Counter(words(k)) for k in keys]
        df = Counter(w for doc in self.tf for w in doc)
        self.idf = {w: math.log(1 + (len(keys)-n+.5)/(n+.5)) for w, n in df.items()}
        lengths = [sum(doc.values()) for doc in self.tf]
        self.norm = [1.2 * (.25 + .75 * n * len(keys) / max(1, sum(lengths))) for n in lengths]
        chunks = [self.embedder.chunks(k) for k in keys]
        if not all(chunks):
            raise ValueError("Empty embedding key")
        self.starts = np.cumsum([0] + [len(c) for c in chunks[:-1]])
        self.vectors = np.asarray(embed_checked(self.embedder, [t for c in chunks for t in c]),
                                  dtype=np.float32)

    def rank(self, query):
        start = perf_counter()
        q = np.asarray(embed_checked(self.embedder, [query])[0], dtype=np.float32)
        dense = np.maximum.reduceat(self.vectors @ q, self.starts)
        encoded = perf_counter()
        terms = set(words(query)) & self.idf.keys()
        lexical = [sum(self.idf[t] * doc[t] * 2.2 / (doc[t] + norm) for t in sorted(terms))
                   for doc, norm in zip(self.tf, self.norm)]
        scores = fuse(dense, lexical)
        return {"dense": order(dense), "bm25": [i for i in order(lexical) if lexical[i]],
                "fusion": order(scores)}, (encoded-start, perf_counter()-encoded)

    def pack(self, ranking, budget, summary=""):
        """Select whole units by rank, render in time order, enforce exact total."""
        selected = []
        remaining = budget - self.tokenizer.count(summary)
        if remaining < 0:
            raise ValueError("Summary exceeds reader budget")
        for i in ranking:
            if self.length[i] <= remaining:
                selected.append(i)
                remaining -= self.length[i] + 1
        while True:
            records = ([MemoryEntry(summary, {"type": "compaction"})] if summary else [])
            records.extend(e for i in sorted(selected) for e in self.units[i])
            text = "\n\n".join(e.text for e in records)
            count = self.tokenizer.count(text)
            if count <= budget:
                return deepcopy(records), count
            selected.pop()

