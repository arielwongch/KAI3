# B7 amendment and review replay

Two new 18-turn synthetic development histories share no sessions. Both use familiar grammar from earlier experiments. There is no independent confirmation split or measured generalization. The runner and writer inputs were hashed before scoring. No cases were excluded. No model calls, model tokens or paid reviews were used.

Run `python -m experiments.fact_memory.ReviewScheduling` from the repository root to verify the freeze and regenerate results. Run `python -m unittest discover -s tests -p test_b7_audit.py` for the checks, including old direct amendments.

## Automatic writes

Each day contributes two current reads. Equality requires the value, source and effective day to match, including explicit withdrawals. Temporary pauses retain the stored value. Staleness counts a retained value after withdrawal. The final historical check queries each effective day with all 18 turns visible.

| Writer | Current /72 | Gains / losses vs B5 | Stale on withdrawal /6 | All stale reads | Mistaken erasures | Historical /72 |
|---|---:|---:|---:|---:|---:|---:|
| B5 | 34 | 0 / 0 | 6 | 15 | 0 | 36 |
| B6 | 24 | 7 / 17 | 2 | 8 | 0 | 26 |
| Frozen B6 guard | 41 | 7 / 0 | 2 | 8 | 0 | 43 |

Advance the guard to independent confirmation only. The existing dated fallback stored Hazel from “As of day 3, my studio key was Hazel” with effective day 6, the source day. The scheduler therefore retained the day 3 request. This failure remains in the scores.

## Simulated review with the guard

One credit accrues at turns 1, 9 and 17 per history and carries forward. Every arm spent six credits. Skip removes queued single-field requests only upon seeing a newer unflagged write for the exact field and effective day. Perfect service restores the source labels at service time. Imperfect service leaves every second review unchanged. This is a deterministic stress test.

| Service | Current /72 | Gains / losses vs matched FIFO | Historical /72 | Stale reads | Total wait in turns | Delayed fixes | Unchanged reviews |
|---|---:|---:|---:|---:|---:|---:|---:|
| Perfect FIFO | 45 | 0 / 0 | 56 | 8 | 38 | 4 | 0 |
| Perfect skip | 48 | 3 / 0 | 60 | 7 | 26 | 4 | 0 |
| Imperfect FIFO | 45 | 0 / 0 | 56 | 8 | 38 | 2 | 2 |
| Imperfect skip | 47 | 2 / 0 | 54 | 8 | 26 | 2 | 2 |

All review arms had two stale withdrawal days and zero mistaken erasures. The ferry route request on day 3 was superseded on day 5. FIFO spent a credit on it in both scenarios without changing any effective-day answer. Skip avoided this waste but moved the ferry ticket withdrawal into the failed review slot under imperfect service. Keep FIFO pending broader tests. Per-history service pairs in results.json give service day followed by source day. Missing counter entries mean zero.
