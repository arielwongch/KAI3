# C7 | When is one event hit enough?

Completed December 31 on the 36 reused LongMemEval development cases. **Keep full-question lookup.** A single reservation recovered the C6 regression but never beat full lookup. Doubling candidate depth made the two-hit policy worse.

| Policy | Complete /36 | Temporal /12 | Gains / losses vs full | Changed contexts | Marks /60 |
|---|---:|---:|---:|---:|---:|
| Full query | 29 | 8 | 0 / 0 | 0 | 53 |
| Two hits from six | 28 | 7 | 0 / 1 | 3 | 52 |
| Single hit from six | 29 | 8 | 0 / 0 | 1 | 53 |
| Two hits from twelve | 27 | 7 | 1 / 3 | 9 | 51 |
| Single hit from twelve | 29 | 8 | 0 / 0 | 1 | 53 |

On `2a1811e2` the prefix already covered one event. Reserving only pair 140 avoided repeating that event and retained both marks. The rule activated six times, changing only one final context. Neither earlier C5 win triggered it because both events were partially covered.

At depth twelve, forcing two hits recovered `gpt4_4fc4f797` with 101 and 189. It lost `50635ada`, `gpt4_1916e0ea` and `2a1811e2`. On `8c18457d` the new combination still omitted the needed pair. Wider choice can displace useful evidence when term overlap drives the selection.

Each method ran one full query per question with the same 2,400-token prefix limit and 3,200-token total limit. All 180 contexts passed checks and both controls reproduced the 72 original packs. The single-hit rule falls back to full order unless exactly one side is covered. This comparison therefore also changes when reservations are made. No answer-quality or timing inference follows.

Next, compare no reservation against one and two hits on the same eligible cases. Keep that diagnostic secondary to testing source support. [Protocol](protocol.md) · [Results](summary.csv) · [Cases](cases.csv)

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:OMP_NUM_THREADS='2'
venv/Scripts/python.exe -m experiments.event_retrieval.SingleEventReservation
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m unittest test_c7_single test_c6_packing
~~~
