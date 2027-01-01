# Archive retrieval extensions

These are isolated search policies in [ArchiveRankers.py](../../src/ArchiveRankers.py). They use the archive and tokenizer from [the first comparison](README.md). They leave the production chat configuration unchanged.

## Methods

| Arm | Starting rank | Selection policy | Comparison |
|---|---|---|---|
| window | Individual turn fusion | Visit a hit, then its previous and next turn in the same session. Deduplicate and pack whole turns. | Individual fusion isolates the expansion. Pairs are the incumbent. |
| mmr | Pair fusion | Greedily select the best relevance score minus a penalty for similarity to the closest selected pair. | Same pairs and budget as the incumbent. |
| graph | Pair fusion | Diffuse relevance over an exchange graph and blend with direct relevance. | Same pairs and budget as the incumbent. |

- [LlamaIndex sentence windows](https://docs.llamaindex.ai/en/stable/examples/node_postprocessor/MetadataReplacementDemo/) motivate the first method. Here each unit is a dated dialogue turn. A neighbor may be omitted when it cannot fit. This expands a fixed neighborhood without a second model call.
- [Carbonell and Goldstein's MMR](https://www.cs.cmu.edu/afs/cs/Web/People/jgc/publication/MMR_DiversityBased_Reranking_SIGIR_1998.pdf) motivates diversity selection. Relevance is 20/(20 + zero-based fusion rank). MMR weights relevance 0.70 and maximum nonnegative cosine redundancy 0.30. The full ordering is computed before token packing, so skipped units can affect later ranks.
- [HippoRAG](https://arxiv.org/abs/2405.14831) motivates personalized PageRank. This lightweight adaptation uses exchange nodes in place of an extracted entity knowledge graph. Each node connects to up to eight positive neighbors using the mean of TF-IDF word unigram/bigram cosine and MiniLM cosine. Isolates self-loop. Restart probability is 0.25 on the top 12 fusion candidates, weighted by rank. Blend 55% direct relevance with 45% peak-normalized PageRank. Limit to 50 steps or L1 change below 1e-8. Dense matrices take quadratic space. Revisit storage before scaling.
- Settings were fixed before QA. No evidence IDs or answers enter ranking. All selected turns are rendered chronologically. The rerank timing column excludes embedding, graph construction, packing and API time.

## Reproduction

The preceding archive plan and cases must exist under instance/archive_memory. The preparation step checks all 400 original single-turn and pair reader contexts for exact reproduction. New cases share the existing cache directory but have separate arm names. The reader compares question, context and source run identity before reusing any saved result.

```powershell
python tests/test_dialogue_archive.py
python tests/test_archive_rankers.py
python -m experiments.archive_memory.RetrievalVariants
# Paid DeepSeek reader and judge. Repeat this command to resume.
python -m experiments.archive_memory.RunBenchmark --extensions
python -m experiments.archive_memory.CompareVariants
```

The last step is offline. It can also be run before paid evaluation to inspect raw evidence coverage. It produces extension-*.csv in instance/archive_memory. Scores are counts. The paired file counts wins and losses relative to the reference and flags outcomes that differ despite identical reader text.

The extension runner reuses verified prior predictions and judgments for identical input. The metrics include tokens for reused cases. See [results](../../weekly%20result/2026-12-20/archive-extensions/README.md).
