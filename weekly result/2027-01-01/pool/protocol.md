# Candidate availability diagnostic

Replay the 80 frozen D4 inputs. Compare the fixed round 10 input hashes and ranks, D5 bindings and the 6,000-token cache. Work with distinct (question, evidence ID) pairs. Count unavailable IDs explicitly. Require the D4 fusion ranking to be a full permutation of the archive. For missed IDs, separate unresolvable annotations, units skipped before the final accepted rank and units beyond it. A late accepted small unit can make earlier units look skipped even after most of the budget has gone.

Measure coverage of the fixed context plus candidate units at ranks 1–32, 1–64, 1–128, 1–256 or unrestricted. Separately check immediate same-session neighbors on either side of the top eight units and of every packed unit, and the earlier temporal boundary pool. These unions are candidate sets only. Compare with the actual wide pack independently.

Use labels only to diagnose feasibility. Protect the first eight units and any previously reviewed D7a citations. Then prioritize units carrying marked evidence within each pool in their original relative order and fill the rest normally using the original 3,200-token packer. Count complete sets, marked turns, losses and displacement. This constructive check does not prove an optimal ceiling. No new answers or promotion decisions from these data.
