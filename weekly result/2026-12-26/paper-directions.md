# Research directions after A47

26 December 2026 | Design review only

I compared the [FYP notes](https://github.com/arielwongch/FYP-Paper/tree/main/papers), [project brief](https://github.com/arielwongch/FYP-Paper/blob/main/docs/fyp-addit-info.md), published designs and KAI3 at 860d151. The brief asks for knowledge updating, task success and systems costs alongside recall. [A17](../2026-12-21/answer-transfer/README.md) tied at 42/50 correct despite increased evidence coverage. [A47](soft-shortlist/README.md) found that changing only the shortlist produced no complete-case gains. These results motivate a separate experiment on how memory changes as the user supplies new information.

## First choice | Personal wiki with a change history

Combine the [personal wiki and diff cache ideas](https://github.com/arielwongch/FYP-Paper/blob/main/papers/paper-list.md) with [Mem0 update operations](https://arxiv.org/html/2504.19413v1) and [Zep's two timelines](https://arxiv.org/html/2501.13956v1). This is a proposed adaptation. KAI3's [versioned fact store](../../src/TemporalFactStore.py#L162) already tracks observed changes, corrections, retractions and sources. It initializes validity dates as unknown and [ranks records by similarity](../../src/TemporalFactStore.py#L370). Extend that store with explicit effective dates, a current view and access to the underlying dialogue. Keep unknown dates unknown.

**Example.** On May 1 the user lives in Leeds. On June 10 they report moving to York on June 1. In hindsight their June 5 home was York. On June 5 the agent still had Leeds on record. On June 12 they correct the move date to June 7. The revised historical answer for June 5 becomes Leeds. The agent should still be able to explain what it believed on June 10. A correction changes our knowledge of an event. It does not imply an extra move.

### Proposed pilot

1. Freeze timelines with ordinary changes, late reports, corrections, retractions, conflicting speakers and unknown dates. Include unchanged controls. Hold out entire histories and alternative phrasings. Ingest chronologically with no access to future turns.
2. Compare paired retrieval, the existing versioned store, a current-only wiki and a wiki with both timelines. Share extracted operations across the structured variants. Start with scripted writes to isolate temporal logic, then repeat with automatic extraction to measure write errors. Keep original source IDs available.
3. Ask what is true now, what was true on a specified date and what had been reported by that date. Include decisions such as which city to use for a booking. Score answers, supported abstentions, stale decisions and false updates. Compare current and historical answers separately.
4. Hold the reader and 3,200-token limit constant. Log write and read latency, cumulative tokens and stored bytes including the archive, index and changes. Compare replaying changes against rebuilding the current view. Verify identical state after replay.
5. Advance only if update errors fall without harming historical accuracy on held-out cases. Report paired gains and losses and costs. Follow with [MemoryAgentBench](https://arxiv.org/abs/2507.05257) for incremental interactions. A47's 20/20 update result measured evidence presence, so it cannot settle this question.

## Other independent experiments

| Direction | Controlled test | Main failure to measure |
|---|---|---|
| [A-MEM](https://arxiv.org/abs/2502.12110) linked notes | Compare fixed notes, links alone and links plus revisions. Expand one hop to original messages on multi-session questions. Match the number of retrieved candidates. | Irrelevant links and revisions that distort earlier facts. |
| [MemGPT](https://arxiv.org/abs/2310.08560) and [ReAct](https://arxiv.org/abs/2210.03629) | Let the reader see the initial context and request one targeted archive lookup. Compare to one pass and an automatic second pass under equal total token budgets. [Current chat](../../src/ReAct.py#L51) disables tools. | Extra cost, unnecessary searches and missed opportunities to ask for evidence. |
| [Dynamic Cheatsheet](https://arxiv.org/abs/2504.07952) | Carry validated procedures between tasks with new inputs. Compare no memory, past examples and reusable procedures under equal retry budgets. | Incorrect reuse when constraints change. Measure future task success and repeated mistakes. |

No new benchmark runs or production changes. The A48 packing diagnostic remains independent of these proposals.
