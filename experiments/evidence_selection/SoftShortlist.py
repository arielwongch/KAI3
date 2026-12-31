"""A47. Keep both roles eligible, with no text-based routing."""
from experiments.speaker_routing import SpeakerShortlists as base

MODES = ("mixed", "bonus_list", "bonus", "rank_list", "rank")
BONUS = 0.5
PLACES = 2


def shortlist(ranked, mode):
    if mode == "mixed":
        return base.shortlist(ranked, mode)
    raw = {i: v for i, _, v in ranked}
    if mode in ("bonus", "bonus_list"):
        adjusted = {i: v + (BONUS if role == "user" else 0.)
                    for i, role, v in ranked}
        order = sorted(raw, key=lambda i: -adjusted[i])
    elif mode in ("rank", "rank_list"):
        # Move users ahead of replies up to two places above them. Preserve
        # within-role order and the original score distribution for packing.
        def priority(item):
            pos, (_, role, _) = item
            return (pos-PLACES, 0) if role == "user" else (pos, 1)
        order = [r[0] for _, r in sorted(enumerate(ranked), key=priority)]
        adjusted = {i: ranked[n][2] for n, i in enumerate(order)}
    else:
        raise ValueError(mode)
    values = raw if mode.endswith("_list") else adjusted
    return {i: values[i] for i in order[:8]}
