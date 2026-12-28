# A53 | Frozen protocol

Replay the 64 A52 multi-session questions on the same local caches. Compare against A52 mixed and lexical competition. Leave the original pool, eight-message shortlist, three-message addition limit, one-pair eviction, 800 incoming tokens, and both 3,200-token limits fixed.

Each unseen user message in a represented session receives a contextual search key from its strongest nearby retrieved pair, including the starting context. Its key score is the pair's cached whole-pair logit minus 0.5 per pair of distance in that session. Ties follow chronological order. Take the four highest keys, with no per-session quota. This uses the question through anchor relevance. It can locate messages with no shared query terms. Return only the original target messages to the packer.

- Raw control scores each of those four target messages alone with the pinned A52 MiniLM cross-encoder.
- Blended primary averages the contextual key and individual logit. Use this score in shortlist competition and packing.
- Anchor-only ablation transfers the key score unchanged.

The baseline pool keeps its original scores in all arms. Measure the number of hidden marks at proposal, shortlist and final pack, paired completions and mark losses, feasibility under each shortlist and extra costs. Advance the primary only with at least one newly packed hidden mark, more than 45 complete contexts, no loss of any previously complete case and at least 135 marks. A52's post-hoc miss audit motivated this experiment, so these are development data. No answer grading or external calls.
