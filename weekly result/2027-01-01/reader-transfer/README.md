# Does a shorter prompt transfer to new conversations?

**Use neutral as the next single-value control. Test list assembly separately.** On 12 independently written synthetic histories (105 turns), neutral recovered three answers where the original prompt said “unknown”. They were the red tin, the price per jar and the location under the wedging table. Neither prompt produced a complete supported list.

| Supported full answers | Original | Neutral | Gains / losses | Paired difference, 95% interval |
|---|---:|---:|---:|---:|
| All | 8/24 | 11/24 | 3 / 0 | +12.5 pp [0, 25] |
| Single value | 8/12 | 11/12 | 3 / 0 | +25 pp [0, 50] |
| List | 0/12 | 0/12 | 0 / 0 | 0 pp [0, 0] |

Neutral used 8,047 total tokens against 9,106 (11.6% fewer), including 279 versus 330 output tokens. Neither hit the output cap. Both passed through the same local Qwen2.5 0.5B reader with every dated turn visible. The gains and savings meet the [protocol](protocol.md) for further testing. Resampling whole histories 5,000 times includes zero gain. The zero-width list interval reflects identical observed failures and says little about other populations.

Both prompts returned six partial and six wrong lists. For example, both named Moss Books and missed Quay Coffee, which was confirmed later. Neutral also replaced a valid subset with an incorrect pickup passenger in one case. Zero losses refers to fully supported answers only. Retrieval alone cannot fix these observed failures because every source turn was already present. Test extracting candidates with source turns, applying later corrections and then assembling the list. Count stale additions and missing items separately.

## Audit trail

A separate agent authored the [histories](histories.json) without seeing the prompts. Another agent graded 39 distinct responses blind to prompt identity using visible dialogue and references. This is one automated review. Short synthetic histories and answerable questions cannot establish generalization or safe abstention. Normalized exact matches against LoCoMo questions and dialogue were excluded.

During verification two post-generation wording edits were found in the working draft. We restored the exact doorstop and tunnel lines from the blind packet. The original [input hash](freeze.json) and [case and packet hashes](answers.json) matched again. No grades or generated answers were changed.

Run `python -m experiments.reader.PromptTransfer --audit` from the repository root with the local LoCoMo source and existing environment. This checks [archived responses](responses.json), [cases](cases.csv) and [grades](grades.csv) and writes the [joined review](review.csv) and [summary](summary.csv). The [runner](../../../experiments/reader/PromptTransfer.py) uses `--generate` only for local Ollama generation or cache verification. Different outputs fail the frozen packet check and require a separate study.
