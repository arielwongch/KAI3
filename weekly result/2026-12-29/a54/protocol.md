# A54 | Protocol fixed before replay

29 December 2026. Test whether incoming messages from distinct sessions fit together usefully under A53’s existing search constraints. These 64 LongMemEval S multi-session histories informed the design.

Primary comparison uses A53 raw, the independently scored shortlist after contextual discovery. Repeat on the original mixed shortlist as a sensitivity check. Replay each existing net-relevance control exactly. Hold the eight offered messages and all their scores, starting context, incoming limit of three messages and 800 tokens, one whole-pair eviction, protected first pair, query coverage, chronology, and 3,200 raw and rendered token caps fixed within each comparison. Reuse cached scores only.

Enumerate the same subsets and evictions as the control. For each pair of incoming messages from different sessions, give the pair one quarter of the weaker message’s relevance gain. Use only the single largest bonus for any subset, avoiding a triple count for three-message sets. This bounds the extra credit by one on the existing zero-to-four scale. Add it to net relevance. Break ties by unmodified net, no eviction, then smaller rendered size.

- **Primary** requires both incoming sessions to be absent from the initial context. Measure novelty against that fixed context so evicting a pair cannot manufacture novelty.
- **Ablation** allows any two different incoming sessions, including those already present.
- **Control** leaves net relevance unchanged.

Freeze all choices before evidence scoring. Report paired complete gains and losses, recovered and lost marks, and feasible completions from the label-aware ceiling under identical constraints. Advance the primary on raw only for at least one additional completion, zero complete losses and at least 138 of 173 marks. A mixed regression would require investigation before reuse. No answer grades, new model calls or external requests.
