# B8 effective dates

**Keep the correction experimental.** On the two B7 histories the same six FIFO reviews supported two additional current reads and five additional historical reads. On the new synthetic probes, three extra flags consumed two more simulated reviews. No reader calls, paid reviews or production changes.

The verifier splits a comma before "my" into a clause boundary. This separated "As of day 3" from "my studio key was Hazel" on day 6. The repair keeps the accepted value and source 6 and restores effective day 3. Hazel becomes visible on day 6, covering days 3 through 7 in final history. A late review of the day 3 source cannot displace the newer report about that day.

## Matched outcomes

Each cell gives the guard count followed by the repaired count. There were zero paired losses in both read types and zero mistaken erasures across all rows. Historical reads use the entire history. Current reads use only information available at the time. Repeated reads of one event are correlated.

| Histories | Service | Current | Historical | Stale reads | Reviews used |
|---|---|---:|---:|---:|---:|
| B7 /72 | Automatic | 41 to 43 | 43 to 48 | 8 to 8 | 0 to 0 |
| B7 /72 | Perfect FIFO | 45 to 47 | 56 to 61 | 8 to 8 | 6 to 6 |
| B7 /72 | Imperfect FIFO | 45 to 47 | 56 to 61 | 8 to 8 | 6 to 6 |
| Probes /40 | Automatic | 15 to 31 | 14 to 35 | 1 to 0 | 0 to 0 |
| Probes /40 | Perfect FIFO | 23 to 39 | 19 to 40 | 1 to 0 | 2 to 4 |
| Probes /40 | Imperfect FIFO | 23 to 39 | 19 to 40 | 1 to 0 | 2 to 4 |

B7 stayed at nine flags. In the probes, the invalid zero and future dates were reviewed while the conflicting dates remained queued. The guard requested two reviews and the repair requested five. Both FIFO modes restored the same answers because the failed second services concerned either a superseded value or a date already withheld. The missed current read was the day 3 locker code, still pending at the time. On day 7 the backdated report about day 4 preserved the day 6 withdrawal. On day 9 both the reviewed day 3 statement and its subsequent correction left the day 8 reinstatement intact.

The rule targets comma-prefixed dates followed by a first-person is/was statement with a single accepted write. Other forms can still fail. The probes combine date correction and withholding invalid writes, so their gains cannot be attributed to date correction alone. Test on independent histories with competing review requests before adoption.

## Reproduction

Run these commands from the repository root. The first checks the frozen inputs before regenerating [paired results](results.json). Each service pair records service day then source day. See the [protocol](protocol.md) for labels, denominators and review timing.

~~~powershell
venv/Scripts/python.exe -m experiments.fact_memory.EffectiveDates
venv/Scripts/python.exe -m unittest discover -s tests -p test_effective_dates.py
~~~
