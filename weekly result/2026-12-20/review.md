# Historical 50% disagreements

I matched each of the 24 disputed answers to its own ingestion ID and frozen memory reference. Run `python experiments/locomo_diagnostic/trace.py` after prepare.py to reproduce the source, replacement and reader traces under instance/locomo_diagnostic. The numbers below use original zero-based QA indices and one-based committed rewrite numbers. These are qualitative diagnoses of disagreements only. They do not estimate the frequency of errors in the full sample.

## Temporal questions

| Conversation / index | Winner | Observation |
|---|---|---|
| 26 / 6 | Once | Reader miss. The final repeated memory explicitly places planned camping in June 2023. The answer abstains. |
| 26 / 8 | Once | The first rewrite generalizes last week relative to June 9 into early June. The reader repeats the approximation. |
| 30 / 6 | Once | The first rewrite keeps the February 8 retrospective but omits the January plan for next month. |
| 41 / 0 | Once | Rewrite 3 keeps last night relative to May 4. Rewrite 4 dates dinner with Mom to May 4, which prevents the May 3 lookup. |
| 41 / 1 | Once | Rewrite 4 turns yesterday relative to December 22 into December 22. The reader reproduces the wrong day. |
| 41 / 4 | Once | Rewrite 4 loses last week relative to January 1. The reader uses January 1 as the joining date. |
| 41 / 5 | Once | The January 1 beach note still says last month at rewrite 3 and disappears at 4. The annotated D3:15 is John's reply, so inspect the preceding turn too. |
| 42 / 7 | Repeated | Both outputs contain January 21. The once answer distinguishes completion from printing. Judgment depends on that distinction. |
| 42 / 8 | Once | The repeated memory carries three years without tying that duration clearly to the January 2022 turn. The reader declines to infer 2019. |
| 42 / 9 | Repeated | The once answer mentions finishing but omits printing despite both appearing in memory. |
| 44 / 0, 7 | Once | Both misses trace to one omission. Three years as of March 27 survives through rewrite 5 and disappears at 6. Pixie's adoption survives. |
| 47 / 4 | Repeated | Both readers have one month as of March 27. Only the repeated reader infers February. |
| 48 / 0 | Once | The project survives through rewrite 3. Rewrite 4 keeps the field of study but loses the project. Last week relative to January 23 is also a loose match for beginning of January. |
| 50 / 8 | Once | Conflicting timing. Repeated preserves both a May 1 announcement and the May 16 claim of last week. The judge penalizes uncertainty. |

Four temporal losses cluster at a single rewrite in conversation 41. Two more share one lost duration in conversation 44. Check whether any gain survives removing these two histories. Distinguish uncertainty from hallucination in the shop example.

## Other questions

| Conversation / index | Winner | Observation |
|---|---|---|
| 30 / 9 | Repeated | Both visits to Rome survive in the repeated context. The once reader abstains. Names in the question differ from the dialogue. |
| 41 / 6 | Repeated | The once answer omits the gym. Repeated keeps dinner with gym friends. |
| 42 / 1 | Once | Repeated adds hiking as shared despite a qualification about not being into hiking. |
| 42 / 5 | Repeated | Hobbies lists overlap substantially. Check the judge's handling of extra interests and spending time with friends. |
| 48 / 1 | Once | Repeated retains the Karlie photo near the friend's death but the reader declines to identify the friend. |
| 50 / 3 | Repeated | Both mention The Fireworks. The once answer qualifies the headliner as evidence of preference. |
| 50 / 4 | Once | Boston mentions survive but the planned meeting is obscured by travel history. The repeated reader selects Tokyo. |
| 50 / 5 | Once | Working on classic cars as a dream is visible through rewrite 2. The final reader selects only the remaining custom-car ambition. |
| 50 / 6 | Once | Classic cars appear through rewrite 6. Later mentions of vintage restoration give weaker preference evidence. |

## Testable design decision

Carry the original reported date and relative phrase together. Preserve the difference between a plan and a later report. Evaluate reader behavior separately by checking whether the final context already supports the answer. A dated ledger alone cannot resolve reader abstention or inconsistent labels.
