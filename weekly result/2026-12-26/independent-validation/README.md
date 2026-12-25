# A33 | Independent validation of selective companion recovery

**Keep A32 experimental.** The frozen guarded policy tied user-first on all 20 fresh multi-session questions. A separate assistant test showed that A32 can recover replies when available, but its top-two requirement excluded many useful candidates. A31 recovered 11 additional addresses in the targeted probe.

## LongMemEval S | 20 previously unused multi-session questions

| Policy | Complete /20 | Marks /60 | Recovered /29 | Prior marks lost | Mean reader tokens |
|---|---:|---:|---:|---:|---:|
| Initial paired context | 8 | 31 | 0 | 0 | 2,946 |
| Whole pair + keyword | 10 | 39 | 10 | 2 | 2,792 |
| User first | 12 | 40 | 11 | 2 | 2,742 |
| A31 both members eligible | 11 | 38 | 9 | 2 | 2,763 |
| Enhanced router | 12 | 40 | 11 | 2 | 2,742 |
| A32 guarded | 12 | 40 | 11 | 2 | 2,742 |

A32 gained five complete sets and lost one relative to the initial context. Against whole-pair keyword it won two and lost none. Against A31 it won one and lost none. The top-two condition never fired on this cohort. A32 supplied exactly the same contexts as user-first and displaced zero incoming user clues.

Of 29 missing marks, seven were outside the pool. Eleven of the 22 available were recovered. Two original marks were evicted. Five of the eight incomplete cases needed more than two incoming messages even with perfect ranking. A better selector alone cannot complete those five under the two-slot budget.

We used the first 20 eligible questions in deterministic hash order. Exclusions cover previous question families, abstentions and reserved variants, repeated question text and overlapping answer sessions by ID or content, including within the new sample. Each question has evidence in two to five sessions. Distractor sessions can repeat. The policy fingerprint matched the [A32 freeze](../selective-companion/freeze.json) before evaluation.

## Independent assistant histories | 24 address questions

We adapted the first three test files of Google's [Schema-Guided Dialogue dataset](https://github.com/google-research-datasets/dstc8-schema-guided-dialogue). Its [dialogue annotations](https://github.com/google-research-datasets/dstc8-schema-guided-dialogue#data) identify the offer, user request and assistant reply. The questions, grouping and dates are constructed for this audit. These are not official SGD scores.

Twelve hotels and twelve event venues were selected by hash order with unique names and addresses. Each history contains one target conversation, four same-domain distractors and ten additional distractors. The 360 dialogues are disjoint. Four question templates name the place and ask for the address without giving it away. The exact address appears once in the target history. We mapped SYSTEM to assistant and used synthetic dates. An additional check requires both the address reply and the earlier named offer. Fourteen offers have intervening turns before the reply.

| Policy | Ordinary reply + offer /24 | After lead removal, reply + offer /24 | Targeted reply recovery /24 |
|---|---:|---:|---:|
| Initial context | 24 | 2 | 0 |
| Whole pair + keyword | 24 | 24 | 7 |
| User first | 24 | 2 | 0 |
| A31 both members eligible | 24 | 24 | 20 |
| Enhanced router | 24 | 8 | 2 |
| A32 guarded | 24 | 14 | 9 |

- **Ordinary retrieval** already contained all 24 replies and offers. Every method retained them. There were zero natural assistant misses to recover.
- **Lead removal** moved the highest-ranked original pair to the candidate pool, as in A26. It displaced only two address replies, usually removing the named offer instead. A32 recovered one of two missing addresses and kept 23/24 replies overall. Only 14 retained the named offer as well. The offer check is a strict provenance proxy. Other turns may also identify the place.
- **Targeted removal** was added after observing the ceiling above. We used the marked address to move its entire pair into the candidate pool, leaving the remaining original pairs in order. Selection still used only the normal query, roles and retrieval scores. All 24 address pairs were available. A32 accepted nine replacements, recovering all nine. The other 15 fell outside its top-two rule. None was rejected by the eviction guard. A31 won 11 cases against A32, lost none and tied 13. Every recovered address retained the named offer.

The interventions reuse the same histories. They diagnose recovery behavior and cannot estimate natural miss frequency. The small samples, templated address questions and source-specific differences limit generalization. Do not pool these scores. No reader answers or abstentions were graded. No paid calls or production changes.

## A34 proposal

Test whether the assistant reply can compete for the second slot independently of its user's rank. Freeze the user-first leader. Compare the best eligible assistant message across the pool against the second user message, keeping the ordinary packing and eviction guard. Include a separate variant restricted to the leader's own companion to isolate the value of cross-pair search. Log whether each failure came from ranking, absent candidates, budget, or eviction.

Use A33 as development data from here on. Aim to retain 12/20 complete multi-session sets without extra user-clue losses, recover at least 20/24 targeted addresses and preserve the 24/24 ordinary links. Recheck the A26 and A28 targets. Keep new dialogues and question templates separate for confirmation. Investigate adaptive slot counts separately for histories requiring more than two additions.

## Reproduction

The test JSONs stay in the local instance cache. The [SGD manifest](sgd-cohort.json) records the exact file hashes and session order. These commands use local models and A26/A32 manifests. Download only missing files and verify hashes before building. All 189 offline tests passed.

~~~powershell
$dir = 'instance/independent-a33'
New-Item -ItemType Directory -Force -Path $dir | Out-Null
$m = Get-Content 'weekly result/2026-12-26/independent-validation/sgd-cohort.json' -Raw | ConvertFrom-Json
foreach ($file in $m.files.PSObject.Properties) {
    $path = Join-Path $dir $file.Name
    if (!(Test-Path -LiteralPath $path)) {
        Invoke-WebRequest -UseBasicParsing -Uri ($m.source + $file.Name) -OutFile $path
    }
    if ((Get-FileHash -Algorithm SHA256 -LiteralPath $path).Hash -ne $file.Value) { throw $file.Name }
}
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='4'
venv/Scripts/python.exe experiments/archive_memory/independent_transfer.py
venv/Scripts/python.exe experiments/archive_memory/sgd_recall.py
venv/Scripts/python.exe experiments/archive_memory/independent_audit.py
venv/Scripts/python.exe experiments/archive_memory/targeted_recovery.py
$env:CHECK_LOCAL_ENCODER='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_independent_transfer test_selective_companion test_allow_companions test_pair_cost test_soft_speaker test_paraphrase_audit test_speaker_router test_fresh_user_transfer test_user_first test_speaker_ranking test_message_ranking test_pair_attribution test_fixed_eviction test_candidate_discovery test_source_retention test_evidence_ceiling test_transfer_answers test_message_packing test_source_aware test_granularity test_set_selection test_learned_relevance test_joint_selection test_multi_evidence test_routing test_semantic test_variable test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[LongMemEval manifest](multi-cohort.json) · [Results](summary.csv) · [Paired comparisons](comparisons.csv) · [Cases](cases.csv) · [Clues](clues.csv) · [Targeted results](targeted-summary.csv) · [Targeted comparisons](targeted-comparisons.csv) · [Targeted cases](targeted-cases.csv)

[LongMemEval builder](../../../experiments/archive_memory/independent_transfer.py) · [SGD adaptation](../../../experiments/archive_memory/sgd_recall.py) · [Audit](../../../experiments/archive_memory/independent_audit.py) · [Targeted probe](../../../experiments/archive_memory/targeted_recovery.py) · [Tests](../../../tests/test_independent_transfer.py)
