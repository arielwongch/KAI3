# A54 | Does rewarding complementary pairs improve packing?

29 December 2026 · LongMemEval S · 64 reused multi-session histories

**Keep independent scoring and the existing packer.** Rewarding two previously unseen sessions dropped a complete question on both shortlists and recovered none. Relaxing the rule to any two different sessions helped partial coverage without completing another question. The [primary decision rule](protocol.md) failed.

## Results

[Raw](../../2026-12-28/a53/README.md) admits independently scored nearby dialogue into shortlist competition. Mixed keeps the earlier candidate pool. Within each comparison, all eight candidates and their scores were identical. Complete means the rendered context contains every marked message. Each row compares against its own control.

| Shortlist | Packing rule | Packs changed | Complete /64 | Wins / losses | Marks /173 | Marks gained / lost |
|---|---|---:|---:|---:|---:|---:|
| Raw | Control | 0 | 45 | — | 138 | — |
| Raw | Two new sessions, primary | 3 | 44 | 0 / 1 | 137 | 0 / 1 |
| Raw | Any two sessions | 5 | 45 | 0 / 0 | 139 | 1 / 0 |
| Mixed | Control | 0 | 45 | — | 135 | — |
| Mixed | Two new sessions | 3 | 44 | 0 / 1 | 134 | 0 / 1 |
| Mixed | Any two sessions | 6 | 45 | 0 / 0 | 137 | 2 / 0 |

The control already searches combinations. A54 changes the score of each combination by adding one quarter of the weaker relevance gain in its best qualifying incoming pair. The primary requires both sessions to be absent from the starting context. The ablation drops that condition. On raw the primary increased packs with two new sessions from 10 to 13. The ablation increased packs with distinct incoming sessions from 48 to 53.

## Every change to marked evidence

- **Loss on both shortlists** — On `81507db6`, message 153 belonged to session 16, already represented. Replacing 153 with unmarked 35 allowed sessions 3 and 10 to qualify. The 0.0104 bonus outweighed a 0.0011 relevance deficit, leaving two of three marks. An existing session can still contain a missing fact.
- **Partial gain on both** — On `2ce6a0f2`, allowing represented sessions replaced 243 with 67 alongside 241. The pair now spanned sessions 8 and 24. Both were already represented. Three of four required marks is the ceiling for this shortlist.
- **Extra mixed gain** — On `2788b940`, allowing represented sessions replaced 12 with 405. Required messages 10 and 431 remained unavailable on mixed. Raw already admitted 10 and kept it in all three packs.

## What packing could still fix

Of 19 raw control misses, **14 lack at least one required message** across the starting pack and shortlist. One more has all the messages available but cannot fit a legal selection. A label-aware search could complete four more cases for 49/64 and reach 149/173 marks. Neither bonus changed any of those four packs.

| Feasible raw miss | What the control missed | One legal repair using labels |
|---|---|---|
| `gpt4_d12ceb0e` | Evicted 279 | Add 5 and 59, evict 6 and 7 |
| `d6062bb9` | Evicted 201 | Add only 205, evict 25 and 26 |
| `bc149d6b` | Omitted 103 | Replace 416 with 103, same eviction |
| `a08a253f` | Omitted 307 | Replace 378 with 307, same eviction |

**Next test** — Prioritize the larger availability gap. Compare one targeted search for an uncovered part of the question with A53’s four nearby candidates under the same scoring budget. For example, reserve two of the four scores for candidates retrieved using query terms least represented in the starting context. Track complete losses separately and validate on fresh histories. [A51](../../2026-12-27/a51/README.md) already tried protecting the strongest individual score. It repaired `d6062bb9`, failed on `gpt4_d12ceb0e` and lost another completion. The repairs above illustrate the ceiling and require evidence labels.

## Checks and reproduction

Both controls matched the 128 A53 reference packs. The run enforced chronology, protected leading pair, retained query coverage, at most one pair eviction, at most three incoming messages and 800 incoming tokens, and 3,200 tokens each for raw and rendered text. The independent position and session audit verified 384 packs and six summaries. Sixteen focused tests passed. This uses cached scores on overlapping development histories. The two shortlists are sensitivity checks on the same questions. Session diversity is a proxy for distinct evidence. No answers were generated or graded.

Run from the repository root with the A53 caches and tokenizer installed locally.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='2'
venv/Scripts/python.exe -m experiments.evidence_selection.ComplementaryPairs
venv/Scripts/python.exe -m experiments.evidence_selection.CheckComplementaryPairs
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_a54_complement test_a53_context test_packing_ceiling
~~~

[Summary](summary.csv) · [Cases and positions](cases.csv) · [Experiment](../../../experiments/evidence_selection/ComplementaryPairs.py) · [Audit](../../../experiments/evidence_selection/CheckComplementaryPairs.py) · [Tests](../../../tests/test_a54_complement.py)
