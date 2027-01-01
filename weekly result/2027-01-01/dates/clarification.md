# Follow-up | Withhold invalid dates

This diagnostic was designed after inspecting the [frozen comparison and stress test](README.md). It addresses two failures. B8 wrote a value with two possible effective days, and other invalid dates consumed credits ahead of a valid correction.

[DateClarification](../../../experiments/fact_memory/DateClarification.py) leaves a date-prefixed user statement pending clarification if there are multiple day references or the day is outside the elapsed history. It neither writes nor schedules a review. It records the reason in the decision only. No question is sent to the user, and the current experiment has no mechanism to follow up.

| Paired histories | Service | Current /48 | Historical /48 | Reviews used |
|---|---|---:|---:|---:|
| Frozen | Automatic | 47 → 48 | 48 → 48 | 0 → 0 |
| Frozen | FIFO, either service quality | 47 → 48 | 48 → 48 | 3 → 0 |
| Competing | Automatic | 40 → 41 | 43 → 43 | 0 → 0 |
| Competing | Perfect FIFO | 40 → 48 | 44 → 48 | 4 → 2 |
| Competing | Imperfect FIFO | 40 → 48 | 43 → 48 | 4 → 2 |

The [replay](withhold.csv) also preserved all scored B7 and B8 reads. The imperfect service simulation fails every second request per history. Each competing history now uses only one credit, so the failure never occurs. This explains the identical final totals under both service qualities.

**Do not generalize this rule to real calendars.** These fixtures stipulate that a future date signals no confirmed write. A user could schedule a future change or describe a valid interval. The next test should include both, retain a clarification queue and measure unresolved corrections as well as available review slots.

Run `python -m experiments.fact_memory.DateClarification` from the project root.
