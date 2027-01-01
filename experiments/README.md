# Memory experiments

Start with the task you want to investigate. The [module index](ModuleIndex.md) maps all 191 former archive scripts to their current names. Experiment IDs still identify datasets, caches and dated results.

## Find the code

| Task | Folder | Starting point |
|---|---|---|
| Prepare histories, build memory banks and compare baselines | [archive_memory](archive_memory/) | [PrepareHistories](archive_memory/PrepareHistories.py) |
| Find missing evidence and expand candidates | [retrieval](retrieval/) | [ContextualDiscovery](retrieval/ContextualDiscovery.py) |
| Score turns and pairs | [ranking](ranking/) | [MessageRanking](ranking/MessageRanking.py) |
| Choose a shortlist or evidence set | [evidence_selection](evidence_selection/) | [ShortlistSearch](evidence_selection/ShortlistSearch.py) |
| Fit evidence within a budget and decide what to evict | [packing](packing/) | [MessagePacking](packing/MessagePacking.py) |
| Reserve space for additional messages | [message_slots](message_slots/) | [AdaptiveSlots](message_slots/AdaptiveSlots.py) |
| Decide whose replies to retrieve | [speaker_routing](speaker_routing/) | [SpeakerRouter](speaker_routing/SpeakerRouter.py) |
| Retrieve events by date and follow links | [event_retrieval](event_retrieval/) | [SingleEventReservation](event_retrieval/SingleEventReservation.py) |
| Store corrections, withdrawals and historical values | [fact_memory](fact_memory/) | [FactUpdates](fact_memory/FactUpdates.py) |
| Test policies on other histories | [transfer](transfer/) | [TransferContexts](transfer/TransferContexts.py) |
| Run a reader or request more context | [reader](reader/) | [SecondSearch](reader/SecondSearch.py) |
| Check saved answers, sources and costs | [evaluation](evaluation/) | [SourceReview](evaluation/SourceReview.py) |
| Study compaction prompts | [compaction_prompts](compaction_prompts/) | [Study report](compaction_prompts/REPORT.md) |
| Inspect LoCoMo histories and summaries | [locomo_diagnostic](locomo_diagnostic/) | [Trace](locomo_diagnostic/trace.py) |

## Speaker and date checks

- [ListAssembly](reader/ListAssembly.py) compares direct and drafted lists. [DraftCitations](reader/DraftCitations.py) checks copying and cited text.
- [CandidateAvailability](packing/CandidateAvailability.py) locates missing evidence in the ranking and measures how much could fit.
- [ReviewPriority](fact_memory/ReviewPriority.py) tests allocating review credits to active corrections.

- [PromptTransfer](reader/PromptTransfer.py) compares single answers and lists on complete synthetic histories.
- [SemanticEvent](packing/SemanticEvent.py) tests event similarity and tense filters for preceding turns.
- [ScheduledChanges](fact_memory/ScheduledChanges.py) replays future and temporary changes under limited review.

- [PromptFactors](reader/PromptFactors.py) isolates brevity and speaker/time instructions on matched inputs. [PromptReview](evaluation/PromptReview.py) checks correctness and source support.
- [TargetedQualifier](packing/TargetedQualifier.py) tests when to restore a preceding turn.
- [DateTransfer](fact_memory/DateTransfer.py) tests backdated reports under competing reviews. [DateClarification](fact_memory/DateClarification.py) explores withholding unresolved dates.

- [EffectiveDates](fact_memory/EffectiveDates.py) compares a fact's effective date with the day it was reported.
- [QualifierReplay](packing/QualifierReplay.py) measures which evidence is displaced when retaining adjacent dialogue.
- [ConciseAnswers](reader/ConciseAnswers.py) replays cached answers by default. The optional `--generate` flag uses local Ollama for missing responses.
- [ConciseReview](evaluation/ConciseReview.py) joins the locked answer grades to source citations.
- [CompactionFidelity](evaluation/CompactionFidelity.py) separates natural questions from planted probes in archived prompt comparisons.

## Run a module

From the repository root with the project environment active, use the dotted module path. For example, these checks inspect cached inputs and need no paid provider calls.

~~~powershell
python -m experiments.evaluation.SourceReview audit
python -m experiments.evaluation.ReviewerHandoff --history
python -m experiments.fact_memory.ReviewScheduling
~~~

The [weekly results](<../weekly result/>) document per-study inputs, options and outcomes. Some generation commands require local models or call paid providers. The existing compaction prompt and LoCoMo diagnostic studies retain their own commands.

## Add a study

Choose a folder by the behavior under test. Use a descriptive PascalCase module name as in `src`. Import other modules through `experiments.<topic>`. Keep the study ID in the docstring and result path so several studies can share an implementation.

[Historical source identities](FrozenSources.json) record pre-move and relocated digests for scripts checked by frozen studies. [FrozenSources](FrozenSources.py) recognizes only the registered relocated contents after normalizing line endings and the UTF-8 byte order mark. Editing the logic invalidates that match. Keep the original result manifests intact and use a new study identity for changed behavior.
