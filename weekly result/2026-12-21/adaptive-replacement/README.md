# A6 | When should retrieval replace evidence?

**Keep paired retrieval as the default.** Conditional neighbor swaps gained two complete evidence sets on LoCoMo without breaking any. The gain was small, came entirely from single-citation questions and did not transfer to LongMemEval. A fixed 400-token allowance excluded every pair responsible for the earlier LongMemEval lexical wins.

## Matched replay

Each cell counts questions with all annotated evidence present. The three columns per dataset compare an 800-token allowance, a 400-token allowance and the same 400-token proposal subject to a decision rule. All final contexts stay within 3,200 tokens.

| Candidate source | LoCoMo 800 | 400 | Conditional | LongMemEval 800 | 400 | Conditional |
|---|---:|---:|---:|---:|---:|---:|
| Original question, lexical | 96 | 102 | 102 | **29** | 25 | 26 |
| Adjacent pairs | 100 | 102 | **105** | 25 | 26 | 26 |
| Query feedback | 95 | 102 | 102 | 26 | 25 | 26 |
| Pairs from the 6,000 ranking | 99 | 103 | 103 | 25 | 25 | 26 |

The 3,200 baseline covered **103/156** LoCoMo and **26/42** LongMemEval questions. With the full 6,000 allowance it covered **114/156** and **36/42**. All 250 questions ran. Only eligible annotated questions contribute to coverage. These are development results, with zero provider calls. New answer accuracy, abstention, and reader costs remain unmeasured.

## What changed and why

- **LoCoMo.** Shrinking the neighbor allowance reduced losses from eight to four and wins from five to three. The rule accepted 21 of 156 contexts, kept two wins and prevented all four losses. The paired two-sided p-value versus baseline was 0.50. Coverage on multi-citation questions stayed at 18/63. Both wins triggered on a capitalized phrase. In conv-48-0 the rescued pair itself had no new name match, so the rule admitted it alongside another pair. This weakens the case for using names alone.
- **LongMemEval.** The 800-token lexical search won four and lost one. At 400 it won zero and lost one. The rule prevented the loss. The four pairs containing the missing messages cost 678, 527, 584 and 632 tokens including the packing separator. None could enter the smaller proposal. All four wins required multiple messages and one was missed even at 6,000.
- **Candidate depth.** Taking unseen pairs directly from the larger context and conditionally swapping them into 3,200 tied the original totals on both datasets. On LoCoMo that tie hides one win and one loss.

## Implementation and checks

Reuse the [A5](../iterative-retrieval/README.md) rankings and chronological whole-pair packer. Each source supplies the same ordered candidates to both allowances. All 750 earlier 800-token contexts matched cached IDs and token counts exactly. The protected prefix and backfill depend on the allowance, so smaller swaps need not be subsets of larger swaps.

Reject a proposal that removes the last occurrence of any covered question term. Otherwise require an added pair to share a question term with the top five original pairs and introduce a missing question term, a date for a temporal query, or a new multiword capitalized phrase. Ignore headers and speaker labels. Accept or reject the entire proposal. The rule has no access to annotations. Feature extraction and the decision averaged 4.0 ms over 1,000 proposals, excluding retrieval and packing. All 47 offline tests passed.

## A7 | Test variable-size swaps

Hold candidate order and the 3,200 reader cap fixed. Compare the conditional 400 policy with a policy that can admit one whole pair up to 800 tokens when it independently adds linked evidence. Protect covered question terms, remove only enough low-ranked pairs to fit, and keep the old context if no candidate qualifies. Measure recoveries and regressions separately, including previously excluded long pairs and multi-message questions. Freeze the rule before testing fresh histories and verify answer accuracy before adoption.

## Reproduction

Run from the repository root with A3–A5 caches, the original datasets and tokenizer available locally.

~~~powershell
$env:HF_HUB_OFFLINE='1'
venv/Scripts/python.exe experiments/archive_memory/adaptive.py
venv/Scripts/python.exe experiments/archive_memory/adaptive_audit.py
venv/Scripts/python.exe experiments/archive_memory/adaptive_rescues.py
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_adaptive test_iterative test_longmem_pairs test_dialogue_archive test_longmemeval test_longmemeval_baseline
~~~

[Summary](summary.csv) · [Decision outcomes](decisions.csv) · [Six recovered pairs](rescued-pairs.csv) · [All 3,500 rows](cases.csv) · [Implementation](../../../experiments/archive_memory/adaptive.py)
