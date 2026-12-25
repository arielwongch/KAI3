# A32 | Add a companion only when both messages rank highly

**Advance selective companion recovery to independent validation.** Both variants met every development threshold. The guarded version preserved the user-first baseline's 35/42 complete sets, recovered 16/21 displaced assistant marks and recovered the same five of six clues under both phrasings. It traded two assistant recoveries for one additional complete primary set compared with A31.

| Policy | Complete /42 | Marks /72 | Prior marks lost | Assistant recovery /21 | Original /6 | Rewrite /6 |
|---|---:|---:|---:|---:|---:|---:|
| Whole pair + keyword | 33 | 56 | 2 | 16 | 5 | 5 |
| User first | 35 | 60 | 2 | 0 | 0 | 0 |
| Enhanced router | 35 | 60 | 2 | 16 | 5 | 3 |
| A31 both members eligible | 34 | 56 | 3 | 18 | 6 | 6 |
| Selective, unguarded | 35 | 59 | 2 | 16 | 5 | 5 |
| Selective, guarded | 35 | 59 | 2 | 16 | 5 | 5 |
| Threshold | ≥35 | | ≤2 | ≥16 | ≥5 | ≥5 |

The last two columns use matched stress cases. The originals overlap the 21 displaced assistant marks. These are evidence counts on previously examined histories. All nine assistant marks in the ordinary primary histories were already present. No new answer judgments, paid calls or production changes.

## Decision rule

Start with A26's user-first result. Find its highest-scoring newly selected user turn. If that turn and its assistant companion occupy the top two individual-message ranks across the full candidate pool, try packing both together. They consume both slots. Retain the original choice when either token budget or the packing constraints fail. The guarded variant also rejects a replacement that evicts more original pairs than user-first. Rank and eviction decisions use no annotations or question-type labels. The budgets remain 800 incoming and 3,200 total tokens.

## What the guard protects

- The rank rule allowed four replacements on 42 primary questions. The guard blocked one (75499fd8) and one additional reserve replacement (fca762bc). Each would have removed one more original pair. Neither changed any annotated mark. Guarded and unguarded results agreed on all 141 recorded mark observations.
- On gpt4_f2262a51 the guard allowed pair 15 to use both slots, displacing pair 32. Both plans removed one original pair. The incoming cost rose from 242 to 675 tokens. Coverage fell from one of five clues to zero. The question was already incomplete, so the loss is invisible in the completion score.
- Guarded selection averaged 220.26 incoming and 2,722.29 reader tokens on the primary set. Unguarded averaged 229.93 and 2,718.69. Prefer guarded for fewer original-pair removals. Its evidence benefit over unguarded remains unproven.

## Assistant stress and phrasing

The stress intervention moves the top original pair into the candidate pool. Selective recovery replaced the user-first choice on 22/30 stress histories. None was blocked by the eviction guard. All five missed assistant clues failed the top-two condition. A31 recovered two of those (488d3006 and 16c90bf4). The enhanced router and selective policy tied at 16 with different misses. Selective gained fea54f57 and 8cf51dda while losing those two A31 recoveries relative to the router.

Across the six matched rewrites, the guarded policy missed only 488d3006 under both phrasings. It recovered d596882b and 8cf51dda where the enhanced router failed after rewriting. Ordinary reserve and rewrite sets were complete at 21/21 and 12/12 with either variant.

## A33 proposal

Freeze the guarded rule as the primary candidate. Evaluate on unused question families with an independent source of assistant-recall questions because A26 exhausted the original assistant reserve. Include multi-session questions requiring clues from different pairs. Compare against user-first, A31 and the enhanced router using paired wins, losses, incoming user clues displaced, prior marks evicted, assistant recovery and reader tokens. Report separate results for each source and distinguish natural misses from stress cases. Keep thresholds fixed on the existing development sets. Avoid tuning on the validation cohort. Answer accuracy and abstention still need separate validation.

## Reproduce

Use the repository's local A26 and A28 caches, A31 results and pinned models. All 555 historical controls matched across 111 inputs. The audit checked 777 policy contexts and all 184 offline tests passed.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe experiments/archive_memory/selective_audit.py
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_selective_companion test_allow_companions test_pair_cost test_soft_speaker test_paraphrase_audit test_speaker_router test_fresh_user_transfer test_user_first test_speaker_ranking test_message_ranking test_pair_attribution test_fixed_eviction test_candidate_discovery test_source_retention test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Freeze](freeze.json) · [Summary](summary.csv) · [Cases](cases.csv) · [Decisions](decisions.csv) · [Clue presence](clues.csv) · [Policy](../../../experiments/archive_memory/selective_companion.py) · [Audit](../../../experiments/archive_memory/selective_audit.py) · [Tests](../../../tests/test_selective_companion.py)

In decisions.csv, before, proposed and after count original pairs evicted. In cases.csv, evicted counts marked messages removed from the starting context. The replacement, win, loss and displacement columns compare against user-first.
