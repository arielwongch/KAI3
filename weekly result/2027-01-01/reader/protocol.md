# Reader prompt isolation | January 1

Choose two answerable questions per LoCoMo conversation using deterministic hash order. Exclude D4's previously selected questions and all normalized questions from its exclusion procedure. Prior use of these ten conversations makes this a development comparison. Freeze the sample and five prompts before generation.

Use the same dated 3,200-token paired fusion input and pinned D4 local reader for each condition. Cross a neutral instruction with speaker and time checks, value-only formatting, and both (the round 8 prompt). Also retain D4's original prompt as a separate control because it already requests short answers. Rotate generation order. One output per input. No prompt tuning or regeneration based on performance.

Blindly grade distinct answers against references before checking source support. Accept equivalent numeric forms and units. Wrong counts are wrong. Award partial for independently correct subsets or incomplete dates. A short answer can inherit an unambiguous subject from the question. Wrong explicit attribution is wrong. Use ambiguous for unresolved cases including unjustified date precision. Check every full grade against visible evidence, requiring support for speaker, time, count, item type and any extra claims. Do not infer a missing antecedent from the reference.

Primary metric is full answers supported by the context. Report gains and losses against D4 and within each factor comparison. Also measure token F1, clipping and total usage. Advance only for a net increase with no supported losses versus D4. Separately consider token savings only if no supported loss and total reader usage drops at least 5%. These small exploratory results cannot establish generalization.
