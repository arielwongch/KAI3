# A27 | Can query wording preserve assistant recall?

**The frozen router missed the recovery target.** It retained 35/42 complete primary evidence sets with two prior marks lost, but recovered 13/21 displaced assistant marks. A follow-up rule reached 16/21 after inspection of these errors. Keep both experimental until tested independently.

| Policy | Complete primary /42 | Prior marks lost | Primary mean incoming tokens | Primary mean reader tokens | Displaced assistant marks recovered /21 |
|---|---:|---:|---:|---:|---:|
| Whole pair + keyword | 33 | 2 | 369.48 | 2,720.14 | 16 |
| User ranking + user first | 35 | 2 | 191.14 | 2,693.29 | 0 |
| Frozen query router | 35 | 2 | 231.29 | 2,696.10 | 13 |
| Exploratory follow-up | 35 | 2 | 231.29 | 2,696.10 | 16 |

## What worked and what failed

The frozen router sends explicit references to prior assistant actions or outputs to the whole-pair keyword path. Other questions use user-first. Across 63 distinct questions it chose the pair path for 7/9 primary assistant questions and 14/21 reserve questions. None of the 33 primary questions in other categories switched to the pair path. This includes all seven personal fact and five preference questions. Category is a diagnostic proxy for intent. It never enters the routing decision.

The 21 reserve questions were already complete before packing. To test recovery, A26 moved the highest-ranked original pair into the candidate pool for each of 30 assistant-category questions. This displaced 21 assistant marks. Of the eight marks the frozen router missed, five also defeated the whole-pair control. The other three (89527b6b, b759caee and 0e5e2d1a) referred to a previous conversation without explicitly naming an assistant action.

## Exploratory change

After reviewing those misses, I added a separate rule for a reference to a previous conversation, chat or discussion plus a recall cue. It keeps the default when a first-person reference follows the cue. Six reserve routes changed. Three recovered an extra assistant mark under stress. No primary routes changed. This rule may overfit the benchmark's repeated phrasing. A shared conversation can concern either speaker.

## Evaluation and limits

The [original router](../../../experiments/archive_memory/speaker_router.py) froze hashes and choices before the evaluator joined any A26 labels. This is a development replay on previously examined questions. The router chooses between two existing contexts using question text alone. The same choice applies before and after displacement. The [evaluator](../../../experiments/archive_memory/speaker_route_eval.py) checked each chosen A26 context against its marked messages and token limits. It replayed saved outputs, so these figures measure evidence coverage without new retrieval latency or answer accuracy measurements. No paid calls or production changes. All 166 offline tests passed.

The original target required at least 35 primary completions, no more than two prior evictions, and at least 16 displaced assistant marks recovered. The original rule failed the third test. The exploratory rule meets the numbers on development data only.

## A28 proposal

Freeze both implementations. Test them first on held-out queries or a separately written set of matched paraphrases, keeping the intended speaker fixed across wording changes. Include requests for new advice, personal facts framed as follow-ups, indirect references to old assistant replies, and mixed-speaker questions. Score route stability and incorrect switches separately. Then rerun retrieval on changed questions because wording also changes the ranking. Keep the A26 controls and report any tradeoff in personal evidence or assistant recovery before considering a reader run.

## Reproduction

Use the original A26 CSVs and local LongMemEval S data. The evaluation verifies the frozen decisions. The exploratory script writes separate outputs.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe experiments/archive_memory/speaker_route_eval.py
venv/Scripts/python.exe experiments/archive_memory/speaker_followup.py
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_speaker_router test_fresh_user_transfer test_user_first test_speaker_ranking test_message_ranking test_pair_attribution test_fixed_eviction test_candidate_discovery test_source_retention test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Route freeze](freeze.json) · [Original decisions](routes.csv) · [Primary, reserve and stress results](summary.csv) · [Per-question comparisons](cases.csv) · [Exploratory rule](../../../experiments/archive_memory/speaker_followup.py) · [Changed policy decisions](exploratory-routes.csv) · [Exploratory summary](exploratory-summary.csv) · [Exploratory cases](exploratory-cases.csv) · [Tests](../../../tests/test_speaker_router.py)
