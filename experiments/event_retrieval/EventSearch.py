"""C5. Parse two comparison events, then seek a feasible hit for each."""
import re
from itertools import product

from experiments.retrieval.Iterative import terms

MODES = ("single", "always", "weak", "both", "reserve")
LIMIT = 6
DROP = set("""first last latest recent earlier later earliest before after since
between time times day days week weeks month months year years hour hours long ago
much passed elapsed happened happen came come took take event events number either
versus until then date dates difference start end get got""".split())


def split(question):
    q = " ".join(question.casefold().split())
    for pattern in (r"\bbetween\b(.+?)\band\b(.+)",
                    r"\bfrom\b(.+?)\b(?:to|until)\b(.+)",
                    r"(.+?)\b(?:before or after|after or before|before|after|earlier than|later than)\b(.+)"):
        match = re.search(pattern, q)
        if match:
            left, right = match.groups()
            break
    else:
        if not re.search(r"\b(first|earlier|later|last|earliest|long|time|days?|weeks?|months?|years?|hours?)\b", q):
            return None
        parts = re.split(r"\b(?:or|and|versus)\b", q, maxsplit=1)
        if len(parts) != 2:
            return None
        left, right = parts
    sides = [list(dict.fromkeys(w for w in terms(s) if w not in DROP)) for s in (left,right)]
    a, b = map(set, sides)
    if not (a-b and b-a):
        return None
    return tuple(" ".join(s) for s in sides)


def coverage(event, documents):
    wanted = set(terms(event))
    return max((len(wanted & doc) / len(wanted) for doc in documents), default=0.0)


def reserve(primary, other, cost, remaining):
    feasible = ((r,s) for r,s in product(range(min(len(primary),LIMIT)), range(min(len(other),LIMIT)))
                if primary[r] != other[s] and cost(primary[r])+cost(other[s]) <= remaining)
    best = max(feasible, key=lambda x:(1/(x[0]+1)+1/(x[1]+1),-x[0],-x[1]), default=None)
    return [primary[best[0]],other[best[1]]] if best is not None else []


def orders(full, left, right, scores, cost, remaining):
    """All inputs are ranked indices outside the fixed page."""
    out = {mode:full for mode in MODES[1:]}
    if not left or not right:
        return out, []
    primary, other = (left, right) if scores[0] <= scores[1] else (right,left)
    preferred = [primary[0], other[0]]
    chosen = reserve(primary, other, cost, remaining)
    for mode, front in (("weak",preferred[:1]), ("both",preferred), ("reserve",chosen or preferred)):
        out[mode] = list(dict.fromkeys([*front, *full]))
    return out, chosen
