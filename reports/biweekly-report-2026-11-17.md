# KAI3 Biweekly Progress Report

**Period: 3–17 November 2026**

## Project background

KAI3 explores how LLM agents can remember long conversations accurately while using less context, time, and computation. The goal is an adaptive memory system that decides what to keep, summarize, or retrieve.

## Previous meeting’s targets

- **Research adaptive memory designs:** Completed for this cycle.
- **Implement established hybrid architectures:** In progress.
- **Try a hybrid memory architecture:** Prototype completed.

## Work completed

- Reviewed adaptive memory and conversation-compression approaches.
- Added configurable **compaction**: replacing conversation history with a shorter summary, either once or repeatedly.
- Added **LongMemEval** benchmarking and prepared a fixed 50-question development set.
- Fixed problems in fact extraction, memory updates, and benchmark recovery. Improved recording of token usage and failures.

## Results and analysis

**What worked**

- **LoCoMo compaction:** After fixes and resuming the run, all 100 questions were evaluated; **46 were judged correct (46%)**. This shows the approach can complete a benchmark, but a fresh controlled run is needed to confirm performance.
- **Periodic summaries:** Earlier runs scored **34–36%**. Less frequent updates used fewer recorded tokens, suggesting a possible efficiency benefit. Missing usage data and changing window sizes prevent a firm conclusion.

**What failed or remains unclear**

- **LongMemEval:** Summaries sometimes exceeded the size limit, preventing memory formation from finishing. The attempted runs produced no evaluated answers, so accuracy is unknown.
- The revised retry policy recovered some compression steps, but full-history completion remains unreliable.
- Fact-store fixes still need a successful live rerun. Human review is also needed to check answer labels and whether compression loses important information.
- Different experiment settings mean we cannot yet conclude that compaction outperforms the other memory methods.

## Next steps

1. Complete one LongMemEval question successfully before expanding to the 50-question set.
2. Compare memory methods under matching settings, measuring accuracy, token usage, and time.
3. Review compressed summaries for lost facts and check automated judgments manually.
4. Continue implementing established hybrid architectures and rerun the repaired fact store.
5. Use these findings to guide the adaptive memory design.
