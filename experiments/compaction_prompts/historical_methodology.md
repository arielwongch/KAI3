## First-attempt prompt trial

The [prompt trial](./compaction_prompt_trial.py) runs the current
production prompt and 20 research candidates on matched LoCoMo inputs. Each
candidate receives the same source, model settings and API generation cap.
The 85% and 80% candidates intentionally change the working token goal from
4,500 to 4,250 and 4,000 for a 5,000-token target. The application tokenizer
measures the exact returned text after stripping surrounding whitespace.

```powershell
# Read all 21 rendered system prompts.
python experiments/compaction_prompts/compaction_prompt_trial.py --variants all --show-prompts
# Preview the experiment and call count.
python experiments/compaction_prompts/compaction_prompt_trial.py --variants all --target 5000
# Run one matched screening sample. This sends the sample to DeepSeek and incurs API charges.
python experiments/compaction_prompts/compaction_prompt_trial.py --variants all --samples conv-43 --execute --output instance/prompt-screen.jsonl
```

If a provider call fails, reuse the same options and output path with
`--resume`. Omit `--execute` to check the saved and pending counts without
making provider calls.

```powershell
python experiments/compaction_prompts/compaction_prompt_trial.py --variants all --samples conv-43 --resume --output instance/prompt-screen.jsonl
python experiments/compaction_prompts/compaction_prompt_trial.py --variants all --samples conv-43 --resume --execute --output instance/prompt-screen.jsonl
```

Without `--samples`, the runner uses the shortest and longest eligible LoCoMo
sources, for 42 logical calls with `--variants all` and one repeat. Run
finalists and the baseline on fresh sample IDs with `--repeats` and a new
output path. Compare complete responses at or below 5,000 using
`within_target`. The report also tracks the current 5,500-token allowance,
latency, usage, and the exact prompt and response for each call. For candidates
that consistently fit, check the same source-verified claims across outputs
for retention, attribution, corrections, uncertainty and contradictory claims.
The trial measures first attempts. Validate the finalists in the compactor's
normal retry and QA flow before adopting one.

Use `--retain-percentages` to compare the same prompts at multiple fractions
of each source. The trial floors each source's token count times the chosen
percentage. This preview covers four prompts at three percentages on one
conversation, for 12 logical calls.

```powershell
python experiments/compaction_prompts/compaction_prompt_trial.py --samples conv-43 --variants baseline section_checkpoints goal_80_percent weighted_sections --retain-percentages 5 10 20
```

Add `--execute --output instance/prompt-retention.jsonl` to run the sweep.
The report groups `within_target` and `within_current_allowance` by percentage.

Use the LongMemEval renderer to compare the same prompts on one question's
history. The trial sends the timestamped history during execution and leaves
the future question, reference answer, and evidence labels out of the request.

```powershell
python experiments/compaction_prompts/compaction_prompt_trial.py --dataset-kind longmemeval --samples 4f54b7c9 --variants baseline section_checkpoints goal_80_percent weighted_sections --retain-percentages 75 25 50
```

LongMemEval histories can make all three targets exceed the 16,384-token
generation cap. The API cap includes reasoning. In that case `within_target`
can distinguish incomplete responses, but successful responses will all be
shorter than the requested ceilings. Compare actual output lengths to see how
much of the source each prompt retained.

For repeated compaction, use the [repeated trial](./compaction_repeated_trial.py).
It feeds the full history to the production repeated writer using the
LongMemEval 10,000-token trigger. Each prompt starts with fresh memory at
75%, then 50%, then 25%. The repeated trial accepts complete outputs up to
10% above each target, subject to the source size and any tighter trigger limit.
Failed compaction stops that prompt's remaining conditions. The next prompt
then starts at 75%. Comparisons cover memory formation.

```powershell
python experiments/compaction_prompts/compaction_repeated_trial.py
python experiments/compaction_prompts/compaction_repeated_trial.py --execute --output instance/prompt-repeated.jsonl
```

The first command previews the plan. The second sends source history to
DeepSeek as needed and incurs charges. Each percentage may make multiple
provider calls as the history is ingested. Add `--resume` with the same
options to reuse saved conditions. If interrupted during a condition, resume
restarts that condition from empty memory.

The limit-first screen uses the same 10% tolerance with four prompts designed
to leave working headroom or drop whole notes as memory grows. An eligible
prompt must ingest the full history within the measured allowance at 75%, 50%,
and 25%. Measure answer accuracy after a prompt passes that gate.

```powershell
python experiments/compaction_prompts/compaction_repeated_trial.py --variants limit_rebuild_55 limit_rebuild_35 limit_note_quota limit_replace_notes
python experiments/compaction_prompts/compaction_repeated_trial.py --variants limit_rebuild_55 limit_rebuild_35 limit_note_quota limit_replace_notes --execute --output instance/prompt-limit-first.jsonl
```

The section budgets and private planning adapt published plan-and-write
strategies. The checkpoint prompt uses private section-level estimates, inspired
by research on explicit countdowns that counted English words or Chinese
characters. Those studies do not establish 5,000-token DeepSeek performance.
[Plan-and-write](https://www.amazon.science/publications/plan-and-write-structure-guided-length-control-for-llms-without-model-retraining)
[Countdown-aided prompting](https://arxiv.org/abs/2508.13805)

The densification prompt adapts the idea of adding specific facts while holding
length steady. Atomic claims and selective source IDs support finer-grained
review of faithfulness. The prompt trial leaves the production implementation
and its retry policy alone.
[Chain of Density](https://arxiv.org/abs/2309.04269)
[LongEval](https://aclanthology.org/2023.eacl-main.121/)
[Dialogue summarization faithfulness](https://aclanthology.org/2022.emnlp-main.325/)
