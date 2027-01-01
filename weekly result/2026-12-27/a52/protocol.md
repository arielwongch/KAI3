# A52 protocol

Revisit the 64 A48 multi-session histories with original prior pairs and a fixed shortlist of eight individual messages. Keep the 3,200 raw and rendered token caps, 800 incoming tokens, three additions and one whole-pair eviction. Evaluate every input, including the 45 complete controls. Reused development data only.

Rank individual messages across the full history with A5 lexical scoring. Exclude the prior and original pool before taking up to four unseen hits. Score these with the same pinned local MiniLM cross-encoder. Compare:

- Mixed A47 baseline.
- **Compete**, primary. Merge the unseen hits by cross-encoder score. Keep eight overall.
- **Reserve**. Keep the first six baseline messages and two highest cross-encoder unseen hits, backfilling if fewer than two are available.
- **In-pool**. Keep the first six and fill two slots with the highest lexical hits from the existing pool outside the original eight, backfilling if needed. No outside discoveries.

Report ability to find missing marks, admission to the shortlist, feasible complete sets under exact A48 restrictions, actual completions, paired gains and losses, scoring time. Require at least one of nine pool-blocked questions newly complete with no loss of a previously complete question and no net mark loss. Inspect the five shortlist misses and the slot-blocked question separately. No tuning from these outcomes.
