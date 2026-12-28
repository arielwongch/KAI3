# B2 | Can the personal wiki survive missed writes?

27 December 2026 · Offline synthetic mechanism pilot

**Keep the change journal. Improve extraction before testing a deployed wiki.** All 1,280 incremental states and serialized-prefix replays matched full rebuilds. The text parser captured only 384/472 reference writes (81.4%). Eight missed withdrawals left stale facts visible. A replay can reproduce a mistake perfectly.

## Evaluation

[Protocol](protocol.md) · [Parser and wiki](../../../experiments/archive_memory/b2_wiki.py) · [Evaluation](../../../experiments/archive_memory/b2_audit.py)

We crossed eight new fields with four wording variants. Each 20-day history contains ten initial reports, an update on day 14 effective on day 12, a correction on day 16, a final change, withdrawal or question, plus unrelated updates, assistant statements and hypothetical distractors. We fixed extraction rules before writing the synthetic histories. They share templates and an author, so the 32 histories are neither independent natural examples nor a blinded validation.

The seven probes cover the first report, what was known before a delayed report, the delayed report itself, its correction, a date before the change took effect, the current value and an unrelated unknown. The deterministic reader receives the field and both dates. It performs no language understanding. The source is a turn number within a single history.

| Writes | Read | Historical /160 | Current /32 | Unrelated unknown /32 | Correct with expected source /224 | False claims /48 unknown |
|---|---|---:|---:|---:|---:|---:|
| Reference | Latest only | 8 | 32 | 32 | 72 | 0 |
| Reference | Filter after limiting | 128 | 32 | 32 | 192 | 0 |
| Reference | Filter before limiting | 160 | 32 | 32 | 224 | 0 |
| Automatic | Latest only | 16 | 16 | 32 | 64 | 8 |
| Automatic | Filter after limiting | 112 | 16 | 32 | 160 | 8 |
| Automatic | Filter before limiting | 136 | 16 | 32 | 184 | 8 |

Unknown includes 16 withdrawn claims plus 32 never-asserted fields. Never-asserted answers require no citation. Correct withdrawals must cite the withdrawal. The reference is a hand-specified sequence of changes. Latest only intentionally ignores historical cutoffs. The other two modes apply the report and effective cutoffs either after or before limiting to eight recent writes for the field. The latest effective change wins, breaking ties by report day.

- **Retrieval**. Limiting candidates first dropped every opening report. With reference writes, date filtering before truncation recovered all 32. With automatic writes it recovered 24 because eight first reports had never been recorded.
- **Extraction**. The rules missed 64 updates phrased as “I now use”, eight delayed dates expressed at sentence end, eight “I meant” corrections and eight “I no longer have” withdrawals. They emitted zero spurious or malformed writes in these fixtures. Missed corrections and withdrawals each cost eight current answers.
- **Decision**. The automatic early view scored 85% historical and 50% current, below both 90% requirements. It also failed the zero false claims requirement. This study extends [B1](../b1/README.md) with larger timelines and two time dimensions, so the raw scores are not paired across rounds.

## Cost and verification

Mean per 20-day history, one local run. Times sum work over the 20 consecutive ingests or prefix reconstructions.

| Writes | Incremental ms | Rebuild every prefix ms | Replay every prefix ms | Raw bytes | Journal bytes | Index bytes |
|---|---:|---:|---:|---:|---:|---:|
| Reference | 0.028 | 0.178 | 0.892 | 1,340 | 973 | 165 |
| Automatic | 0.128 | 1.007 | 0.856 | 1,340 | 795 | 165 |

The automatic path saved work by parsing each turn once. The smaller journal partly reflects missing writes. Replay deserializes the complete JSON log for each cutoff. Costs exclude disk I/O, serializing outputs and model calls. Retaining original sources adds the raw payload to the journal and index. No LLM calls. Six unit tests passed.

**Next**. Test correction and withdrawal detection independently on new, naturally phrased reports. Include multiple updates in one turn, ambiguous dates and more than eight backdated changes. Check whether ordering by effective date before truncation preserves recent state. Log uncertain writes for review and compare targeted source lookup against silently retaining a stale value.

~~~powershell
venv/Scripts/python.exe experiments/archive_memory/b2_audit.py
$env:PYTHONPATH='tests'
venv/Scripts/python.exe -m unittest test_b2_wiki
~~~

[Summary](summary.csv) · [All 1,344 probe outcomes](cases.csv) · [Per-history costs and write errors](costs.csv)
