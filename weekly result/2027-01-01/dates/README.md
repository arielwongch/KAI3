# B9 effective dates under competing reviews

**Keep B8 experimental.** It recovered 31 historical reads in two frozen histories. When a valid correction competed for the same review credits, the repair lost four current reads that B7 got right. The aggregate scores conceal this regression.

## Frozen comparison

I wrote and hashed the [histories](histories.json) and [protocol](protocol.md) after reading the B8 report and protocol and before opening the implementation. The runner checks their hashes with normalized line endings and verifies the B8 source manifest. Both policies used identical turns and up to two FIFO credits per history, available from days 1 and 9. Imperfect review leaves the second serviced source unchanged. Each score covers 48 reads across two fields and twelve days per history, including absence. Current reads use only reports available that day. Historical reads use the final journal. Exact matches require value, effective day and source. Repeated reads are correlated.

All counts run from B7 guard to B8 repair. Parentheses give paired gains and losses.

| Set | Service | Current | Historical | Reviews used |
|---|---|---:|---:|---:|
| Frozen | Automatic | 21 to 47 (+26/-0) | 17 to 48 (+31/-0) | 0 to 0 |
| Frozen | Perfect FIFO | 21 to 47 (+26/-0) | 17 to 48 (+31/-0) | 0 to 3 |
| Frozen | Imperfect FIFO | 21 to 47 (+26/-0) | 17 to 48 (+31/-0) | 0 to 3 |
| Exploratory | Automatic | 19 to 40 (+21/-0) | 16 to 43 (+27/-0) | 0 to 0 |
| Exploratory | Perfect FIFO | 23 to 40 (+21/-4) | 19 to 44 (+27/-2) | 2 to 4 |
| Exploratory | Imperfect FIFO | 23 to 40 (+21/-4) | 19 to 43 (+27/-3) | 2 to 4 |

In Harbor, the report on day 6 established Elm from day 3. The correction on day 11 changed only day 8 to Ash and preserved Spruce from day 9. Both writers accepted Pine on day 8 despite "day 5 or day 6" and neither requested review. Later reports hid that mistake in the final history. In Theatre, B8 correctly handled a leading zero in day 09. All three B8 reviews concerned already withheld statements. No review changed a frozen answer.

## Exploratory competition

The frozen guard issued no requests. After inspecting those results I replaced day 5 in each history with a direct "should read" correction for the second field, Flint or Silver. This changes the Theatre label too. These variants test a failure mode and supply no independent confirmation.

B7 served both requests immediately. B8 used its first credit on each history's invalid day 3 date. Harbor's dock key waited until day 9, losing current reads on days 5 and 6. A failed second service also lost historical day 5. In Theatre, the conflicting dates from day 4 consumed the second credit. The seat label stayed queued, losing days 5 and 6 in both read types. Requests rose from two to five. Test prioritizing valid corrections over already withheld dates on fresh inputs.

No stale reads after withdrawal or mistaken erasures were counted. Neither set contains withdrawals. Missing counters in [paired results](results.json) mean zero. Service pairs list service day then source day. All reviews were simulated offline. No paid calls or production changes.

~~~powershell
venv/Scripts/python.exe -m experiments.fact_memory.DateTransfer
venv/Scripts/python.exe -m unittest discover -s tests -p test_date_transfer.py
~~~

Three tests passed, covering the saved replay, review budgets, one-day correction, ambiguous assertion and displaced reviews.
