# A50 | Can a higher eviction cost protect existing evidence?

27 December 2026 · LongMemEval S · 206 input variants

**Keep mixed ranking.** Charging the pair score per removed message prevented one of three lost multi-session marks but also recovered one fewer incoming mark. Two wins and two losses left completeness at 45/64. The policy lost a knowledge update and an indirect reply. No variant met the [predefined criteria](protocol.md).

| Policy | Multi /64 | Wins / losses | Prior marks lost | Incoming marks recovered | Temporal /20 | Updates /20 | Missing replies /21 | Indirect missing replies /11 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Mixed | 45 | 0 / 0 | 3 | 46 | 18 | 20 | 18 | 9 |
| Per message | 45 | 2 / 2 | 2 | 45 | 18 | 19 | 18 | 8 |
| Strongest | 45 | 0 / 0 | 3 | 46 | 18 | 20 | 18 | 9 |
| No eviction | 21 | 2 / 26 | 0 | 2 | 13 | 17 | 18 | 8 |

Wins, losses and mark counts refer to multi-session questions. Every policy kept 7/9 aligned missing replies in both formulations and 6/6 earlier rewrites. Looking only at the matched nine would miss the loss on `c4f10528`. In the indirect ordinary and displaced inputs for that question the higher cost excluded required position 423 twice. Those inputs overlap.

## Why outcomes changed

- **Joint changes can work.** On `d6062bb9`, per-message charging admitted only position 205 and removed pair 25–26, saving position 201. The second [A48 joint opportunity](../../2026-12-26/packing-ceiling/README.md), `gpt4_d12ceb0e`, still lost position 279. Banning eviction kept both contexts complete.
- **Changing the victim affects the incoming set.** The primary arm gained position 307 on `a08a253f` but lost 220 on `55241a1f` and 300 on `60472f9c`. It skipped all additions on update `0977f2af` and missed 247. Across the 64 multi-session questions it spent 3,022 fewer incoming tokens yet increased total reader length by 1,089 tokens because it kept more prior text.
- **Some histories need room for new information.** Banning eviction skipped all additions in 51/64 cases and recovered just two new marks. It fixed the ordinary assistant failure (30/30 versus 29/30), while indirect ordinary fell from 12/12 to 11/12. The displacement test removes a pair before packing, so its 18/21 result with no eviction does not establish that ordinary histories have enough free space.
- **The strongest-message check rarely intervened.** It changed one multi-session context, one ordinary context and two personal rewrites. It added one partial personal mark but changed no completions.

## Next decision

Test whether individual relevance scores for the victim's two messages can separate useful prior evidence from expendable context. Hold the eight candidates fixed and include a control that attributes the pair score only once. Require the change to retain both incoming and prior evidence on fresh histories before combining it with an incoming preference.

## Design

The [protocol](protocol.md) was saved before replay. Each arm receives the same eight mixed-speaker candidates as [A47](../../2026-12-26/soft-shortlist/README.md). All arms allow zero to three additions and keep the first prior pair. A single eviction is permitted except for the no-eviction control. Every legal context preserves previously covered query terms. It must fit 800 incoming tokens and 3,200 tokens in both raw and reader formats.

- **Mixed** maximizes the sum of incoming message relevance minus the relevance of one removed pair.
- **Per message**, the primary policy, charges the removed pair's score once per message it contains. This assumes both members are as valuable as their pair. A higher cost can make a smaller, eviction-free set preferable.
- **Strongest** keeps the original charge but requires at least one incoming message to outrank the removed pair.
- **No eviction** tries to fit new evidence only in remaining space. The unchanged prior is legal.

Scores come from cached logits with the existing monotone transformation. All selections finish before annotations enter the audit. A completion requires all marked messages. Original and indirect displacement counts refer to individual assistant messages missing at the start. Ordinary, displacement and rewrite groups overlap and must be interpreted separately. Replays measure evidence coverage on development inputs. No reader calls, new answer grading or production changes.

## Reproduction

From the repository root with the A47 caches and tokenizer installed, run

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='2'
venv/Scripts/python.exe experiments/archive_memory/a50_eviction.py
venv/Scripts/python.exe experiments/archive_memory/a50_check.py
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_a50_eviction test_a49_incoming test_packing_ceiling test_soft_shortlist
~~~

[Summary](summary.csv) · [Case changes and message positions](cases.csv) · [Policy](../../../experiments/archive_memory/a50_eviction.py) · [Independent checks](../../../experiments/archive_memory/a50_check.py)

All 824 contexts passed checks. The independent audit reconstructed mark changes from A47 positions, checked A48 bounds, compared A49 mixed controls and verified summary totals. All 21 focused tests passed.
