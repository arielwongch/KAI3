# Round 10 | Event cues

Reuse the 80 D4 development inputs. Reproduce all round 9 CSV fields before accepting results. Keep the frozen ranking, eight anchors, same-session speaker changes, time request, predecessor time cue and childhood restriction, at most two missing predecessors in anchor order, whole pairs and 3,200 dialogue tokens.

Cross round 9 word overlap and semantic similarity with and without a tense screen. Also retain fixed as control. Use the highest cosine between the question and either turn body after removing speaker names, with normalized local all-MiniLM-L6-v2 vectors (1110a243fdf4706b3f48f1d95db1a4f5529b4d41). Require at least 0.30. Ignore captions. For past questions veto exchanges containing future or aspiration markers. Freeze the expressions in code before scoring. Use no labels, answer text or reviews in the filter.

Primary comparison is semantic with tense versus both fixed and overlap alone. Advance to fresh testing only if complete marked sets increase against each without paired losses or lost D7a citations. Record every changed turn ID, including marked changes and citation losses, input hashes, tokens, promotions and boundary decisions. Tense and meaning ablations are diagnostic. The known charity example motivated this experiment. No claim of independent validation, answer quality or production readiness.
