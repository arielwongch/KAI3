# A30 | Does charging more for long messages protect evidence?

**No variant passed all four checks.** Retain standard message scoring as the joint-selection reference. Doubling the cost penalty saved incoming tokens but failed to protect more primary evidence and reduced assistant recovery. Giving both messages their parent's relevance score led the optimizer to prefer short user messages.

## Controlled comparison

| Policy | Complete /42 | Evicted marks | Assistant recovery /21 | Original /6 | Rewrite /6 | Mean incoming | Mean reader |
|---|---:|---:|---:|---:|---:|---:|---:|
| Whole pair + keyword | 33 | 2 | 16 | 5 | 5 | 369.48 | 2,720.14 |
| User first | 35 | 2 | 0 | 0 | 0 | 191.14 | 2,693.29 |
| Enhanced router | 35 | 2 | 16 | 5 | 3 | 231.29 | 2,696.10 |
| Individual message | 34 | 3 | 15 | 5 | 5 | 452.05 | 2,728.48 |
| Individual message, double cost | 34 | 3 | 12 | 4 | 5 | 366.81 | 2,734.98 |
| Parent pair | 33 | 2 | 0 | 0 | 0 | 198.93 | 2,708.48 |
| Parent pair, double cost | 33 | 2 | 0 | 0 | 0 | 198.93 | 2,708.48 |
| Target | ≥35 | ≤2 | ≥16 | ≥5 | ≥5 | | |

The 42 primary questions supply the completion, eviction and token columns. Recovery uses 21 displaced assistant marks in 30 stress cases. The six original stress examples are a subset of those cases and have six matched rewrites. These samples overlap. Results measure annotated evidence on development replays. Answer quality remains untested.

## What the traces show

- **Pair relevance alone cannot choose the member.** All 21 missing assistant messages belonged to pairs the parent variants selected. In every case the chosen companion was a shorter user message. Both members received equal relevance, so cost affected their relative value before individual scores could break ties. Doubling cost changed only one of 111 contexts under parent scoring. The whole-pair keyword control explicitly chooses a member before pricing it and recovered 16.
- **Stronger token penalties trade away recall.** With individual ranking, doubling cost cut mean incoming tokens by 18.9% and changed eight primary contexts. Mean reader tokens increased slightly. Both variants retained 58/72 marks and lost the same number of prior marks. All six assistant misses under standard cost and all nine under double cost selected the shorter companion.
- **Multi-session 3a704032.** Both individual variants chose a 551-token unmarked assistant message at position 17 and a 107-token user message at 292. They skipped a 100-token marked user message at 8 and evicted the marked turn at 167. Parent scoring selected positions 16 and 12, keeping 167 but still missing 8. The enhanced router selected 292 and 8, preserving both marks.
- **Assistant 89527b6b.** All variants selected pair 89. The 113-token user question outranked its 622-token marked reply individually and cost less. Only one member per pair was permitted. The enhanced control admitted the reply alongside a 46-token user message, demonstrating that the budget could accommodate it.

## Method

The [policy](../../../experiments/archive_memory/pair_cost.py) retains all candidate messages without a speaker bonus. Individual scoring inherits A29's neutral rank objective. Parent scoring uses whole-pair ranks and assigns each member the same relevance. Equal proposal scores favor the higher sum of individual logits. Each proposal pays one point per addition plus either one or two times incoming tokens divided by 800. The standard eviction penalty and feasibility guards stay fixed. Both methods allow at most two messages from distinct pairs, 800 incoming tokens and 3,200 total tokens.

The [audit](../../../experiments/archive_memory/pair_cost_audit.py) reused the A29 replay code with an optional selector and decision trace. The three historical controls and neutral reference matched all 444 saved contexts across 111 inputs. We checked 777 policy contexts. All 177 offline tests passed. No paid calls or production changes.

## A31 proposal

Isolate the one-member-per-pair constraint before redesigning ranking. Keep A30's individual scores and standard costs fixed. Compare the distinct-pair rule with allowing both members of one pair within the same two slots. Add a diagnostic counting how often a missed marked reply and its selected companion actually fit together, including eviction losses. Compare with choosing the member by keyword overlap before charging cost. Keep both phrasings and the four A30 checks. Test independently before considering adoption.

## Reproduce

Run from the repository root using the local A26 and A28 score caches, A29 results and pinned models.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe experiments/archive_memory/pair_cost_audit.py
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_pair_cost test_soft_speaker test_paraphrase_audit test_speaker_router test_fresh_user_transfer test_user_first test_speaker_ranking test_message_ranking test_pair_attribution test_fixed_eviction test_candidate_discovery test_source_retention test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Freeze](freeze.json) · [Summary](summary.csv) · [Cases](cases.csv) · [Evidence](clues.csv) · [Selection and eviction traces](decisions.csv) · [Tests](../../../tests/test_pair_cost.py)

Trace positions and pair indices are zero-based. Relevance ranks are one-based. Evicted original messages have no candidate ranks.
