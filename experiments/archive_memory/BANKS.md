# Fixed profiles and event memory

This experiment tests a memory that does its selection at write time. Nothing is searched when answering. The same text is sent to the reader for all 20 questions about a history. No raw tail, index lookup or model-generated search query is included.

[LD-Agent](https://arxiv.org/abs/2406.05925) separates persona modeling and event perception. [MemoryBank](https://arxiv.org/abs/2305.10250) synthesizes user characteristics across conversations and includes time-based reinforcement and forgetting. We adapt the distinction between persistent traits and individual events. We omit LD-Agent's topic retrieval and MemoryBank's forgetting model to isolate representation.

## Design

- [ObservationBanks.py](../../src/ObservationBanks.py) defines the extraction prompt and deterministic packing. [bank builder](ObservationBanks.py) partitions each original conversation into balanced consecutive blocks of up to 100 turns. Block boundaries may split a session. One shared API call per successful block produces two lists. The writer sees only the transcript and instructions. Speaker and reporting date come from the cited dialogue ID. ID validation cannot verify entailment or catch a mistaken reference to a different turn in the same block.
- Profile entries prioritize relationships, preferences, skills and commitments. Episode entries prioritize dated events and plans. Each block orders entries by estimated importance. Packing alternates across blocks to cover the whole timeline. The mixed arm also alternates between the two lists, starting with profiles. Identical strings are deduplicated. The final notes are ordered by numeric dialogue ID and must fit the earlier repeated control's actual token allowance.
- Notes come from one joint extraction, so costs are shared. Both kinds of notes may refer to the same fact. This pilot does not test independent extraction calls, online consolidation, lifelong updates or model training. Source-ID coverage is separate from semantic accuracy.
- The first six successful blocks used an 8,192-token generation limit. After 38 length failures the remaining blocks used a limit of 32,768, including reasoning. Only completed outputs were accepted. The final code uses the higher setting on new extractions. This does not raise the reader budget.

## Run from repository root

Reuse the frozen inputs described in [the archive experiment](README.md). The first two commands below incur provider charges if outputs are missing. Keep the observations, plan and cases together. The script checks cached block identity against source and prompt. Use a fresh output location when changing the model or generation settings for a clean run.

```powershell
python -m experiments.archive_memory.ObservationBanks
python -m experiments.archive_memory.RunBenchmark --banks
python -m experiments.archive_memory.BankSources
python -m experiments.archive_memory.CompareBanks
python tests/test_observation_banks.py
```

Outputs are in instance/archive_memory. The derived question indices map to original questions through instance/locomo_diagnostic/indices.json. [Weekly findings](../../weekly%20result/2026-12-21/README.md).
