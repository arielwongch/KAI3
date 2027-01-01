# Scheduled changes under review pressure

**Keep this experimental.** The new parser recovered 14 current reads and 16 historical reads without losing any in each mode. Two valid corrections still went unserved with perfect FIFO.

We froze the [protocol](protocol.md) and [two synthetic histories](histories.json) before scoring. The [replay](../../../experiments/fact_memory/ScheduledChanges.py) checks both hashes after normalizing line endings. Each cell compares round nine withholding with the new parser. Each history contributes 24 field-day checks per read type. Current checks use knowledge after that day's service. Historical checks revisit those days after all 12 turns. Both require matching source and effective day as well as value.

| Service | Current /48 | Historical /48 | Missed updates /15 | Reviews used | Failed | Unserved |
|---|---:|---:|---:|---:|---:|---:|
| Automatic | 14 to 28 | 14 to 30 | 13 to 6 | 0 | 0 | 6 |
| Perfect FIFO | 21 to 35 | 23 to 39 | 9 to 2 | 4 | 0 | 2 |
| Imperfect FIFO | 21 to 35 | 19 to 35 | 11 to 4 | 4 | 2 | 2 |

The last three columns are identical across writers. Each history has three review requests and earns credits on days one and nine. Automatic mode counts every flag as unserved. An effective review substitutes the original source label. Imperfect service consumes the second credit without repair. Missed updates include any incorrectly stored valid source, even if superseded. These counts overlap with unresolved requests.

Pending clarifications fell from 13 to 5 in every mode. Seven newly accepted sources were valid and one hypothetical was ignored. The remaining five are two alternative dates, a future date in past tense, a reversed range and day zero. The replay records pending source IDs without simulating replies. See [paired reads and source IDs](results.json).

In the orchard, the second review repairs day five on day nine, after a scheduled change has taken effect. In the gallery, day nine repairs the day-five booth key after another correction was requested on day seven. Both repairs help historical reads only. Each day-seven request remains queued. The gallery also tests restoration of the outer range on day nine and two scheduled changes with the same start date, where the later source wins.

The parser recognizes a narrow English form with a single-word value, an optional inclusive end and explicit future tense for future starts. Both histories were written for this grammar. Test independent paraphrases, cancellations and clarification replies before considering deployment.

Run from the repository root with the project environment.

~~~powershell
venv/Scripts/python.exe -m experiments.fact_memory.ScheduledChanges
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_scheduled_changes test_date_clarification test_date_transfer
~~~

All 11 tests passed offline.
