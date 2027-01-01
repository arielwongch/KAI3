# Round 8 | Keeping adjacent speaker and time evidence

**Keep fixed 3,200.** Reserving two predecessor pairs at most restored the turn naming John's charity game but displaced Gina's description of her store. More adjacent exchanges survived, with no net gain in marked evidence. The [prespecified](protocol.md) rule required a gain without losses.

| Measure | Fixed | Reservation |
|---|---:|---:|
| Complete annotated sets / 80 | 58 | 58 |
| Marked turns / 117 | 86 | 86 |
| Eligible cue and reply boundaries / 260 | 96 | 213 |
| Temporal subset / 109 | 36 | 103 |
| Total dialogue tokens | 253,537 | 253,382 |
| Maximum per dialogue | 3,189 | 3,187 |

All 80 rankings reproduced the fixed turn IDs, token counts and input hashes. D5 bindings matched. Both arms used the pinned D4 tokenizer on the final rendered dialogue, excluding prompt overhead. Out of 80 questions, 69 changed, adding 286 turns and displacing 311. All 122 promoted predecessor turns reached the output. The 117 extra intact boundaries count both turns together. This measure favors the selection rule by design. Cue matching can misread words like “may” and cannot establish relevance.

- **Gain** in `conv-43-174`. John's D28:10 explicitly identifies a benefit basketball game the prior week. The next speaker asks how the game went.
- **Loss** in `conv-30-49`. Gina's D11:14 dates an internship interview to yesterday. Keeping it pushed out D3:6, where she says how she wanted customers to feel. D3:8 survived.
- The other 57 complete and 21 incomplete sets retained their status. No other annotated turn changed.

## What the reader evidence covers

The [D7a review](../../2026-12-29/d7a/README.md) includes 20 sample cases and three selected changes. Among these 23 fixed answers, 11 were supported, two contradicted and ten unverified. Six were both full and supported (four sample, two selected). All listed fixed citations survived reservation. Only one reviewed input was unchanged, with a full but unverified answer. The other 22 lack a treatment answer, so unsupported claims and fully supported correct answers cannot be compared across arms. No reader ran. These are development histories. Test relevance to the question on unused histories before considering promotion.

## Reproduce

Run from the root with D4 and D5 caches, LoCoMo and the tokenizer available locally. [Case rows](cases.csv) record hashes, turn changes and fixed-arm judgments.

~~~powershell
$env:HF_HUB_OFFLINE='1'
$env:PYTHONPATH='src;tests'
venv/Scripts/python.exe -m experiments.packing.QualifierReplay
venv/Scripts/python.exe -m unittest test_qualifier_replay
~~~
