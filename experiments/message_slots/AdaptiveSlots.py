"""A35 append-only user expansion of A34. No annotations at selection time."""
from experiments.message_slots.SecondSlot import expand, mp, render

MODES = ("restore", "three", "four")


def extend(entries, pairs, original, pool, whole, turns, first, base, tok):
    units, _, _, scores = expand(pairs, original, pool, whole, turns)
    lookup = {mp.ident(e): e for e in entries}
    users = [mp.ident(units[i][0]) for i in sorted(scores, key=lambda i: -scores[i])
             if units[i][0].metadata["speaker"] == "user"]
    kept = set(base["ids"])
    displaced = [i for i in users if i in first["ids"] and i not in kept]
    order = displaced + [i for i in users[:4] if i not in kept and i not in displaced]
    row = dict(ids=base["ids"], incoming=base["incoming"], tokens=base["tokens"], reader=base["reader"])
    n = len(base["added"])
    rows, trace, tried = {}, [], set()
    for mode, limit in zip(MODES, (3, 3, 4)):
        for i in order:
            if n >= limit or (mode == "restore" and i not in displaced):
                break
            if i in tried:
                continue
            tried.add(i)
            size = row["incoming"] + tok.count(lookup[i].text) + 1
            reason = "incoming_cap"
            if size <= 800:
                ids = [j for j in lookup if j in kept or j == i]
                raw = tok.count("\n\n".join(lookup[j].text for j in ids))
                reader = tok.count(render(entries, ids))
                if raw > 3200:
                    reason = "raw_cap"
                elif reader > 3200:
                    reason = "reader_cap"
                else:
                    reason = "accepted"
                    kept.add(i)
                    n += 1
                    row = dict(ids=ids, incoming=size, tokens=raw, reader=reader)
            trace.append(dict(stage=mode, position=list(lookup).index(i), incoming=size, reason=reason))
        rows[mode] = row
    return rows, trace

