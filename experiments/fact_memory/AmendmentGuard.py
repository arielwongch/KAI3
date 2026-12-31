"""Post-hoc B6 diagnosis. Preserve previously verified direct amendments only."""
from collections import Counter

from experiments.fact_memory.ReviewQueue import b5_review, b6_review, fixtures, freeze, save, score


def preserve_amendment(turn, fields):
    prior = b5_review.decide(turn, fields)
    if prior.reason == "direct amendment":
        return prior
    return b6_review.decide(turn, fields)


def main():
    freeze()
    groups = {}
    for group, _, fields, events in fixtures():
        plans = [preserve_amendment(turn, fields) for turn, _ in events]
        for mode in ("auto", "immediate", "fifo"):
            counts = score(events, fields, plans, mode, [])
            groups.setdefault((group, mode), Counter()).update(counts)
    keys = ("reads", "supported", "withdrawals", "stale_on_day", "stale_reads",
            "false_removals", "erased", "flags", "reviewed", "useful")
    save("posthoc.csv", [dict(group=group, mode=mode, **{k: counts[k] for k in keys})
                         for (group, mode), counts in groups.items()])


if __name__ == "__main__":
    main()
