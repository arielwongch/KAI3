# A51 | Prespecified comparison

Keep the A47 mixed eight, all A50 feasibility limits, the leading prior pair and prior query term coverage. Recompute the cost of each removable pair using CPU MiniLM logits for its constituent messages. Use the same gain transform as for whole pairs. Compare four costs.

- Mixed uses the whole pair once.
- Protected, the primary policy, takes the maximum across the pair and all its members. Its cost cannot fall below the baseline.
- Peak takes the maximum member score alone.
- Sum adds the member scores, in contrast to doubling the whole pair score in A50.

Use A50's decision criteria. Require fewer than three evicted multi-session marks, more than 45 complete multi-session cases and no losses of previously complete cases or recovered missing replies in any group. Report both A48 joint misses, paired outcomes and new scoring time. These cohorts are reused. No answer grading.
