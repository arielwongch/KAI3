# A50 | Protocol frozen before the replay

Hold A47’s original mixed eight candidates fixed, including ranking, raw scores, query term protection and token budgets. Every policy can select fewer incoming messages or do nothing. Test whether charging more for dropping a pair keeps useful prior evidence without preventing needed additions.

- **Primary, per_message.** Charge the whole pair's relevance once per message removed. With two messages the cost doubles, with one it stays unchanged. This tests an assumption of equally costly members without extra scoring.
- **Mixed baseline.** Charge once per removed pair.
- **Strongest.** Use the baseline cost, but permit an eviction only if at least one addition beats the victim pair's score.
- **No eviction.** Allow additions only in free space.

Admit a policy for further testing if it saves at least one of the three baseline multi-session evicted marks, improves 45/64 multi-session completeness, and loses no previously complete case or recovered missing assistant reply in any group. Compare A48's two joint repair opportunities specifically. All cohorts are reused. Gold marks only enter the audit after selection.
