# Site organization plan - 2026-11-18

Status: implemented. Original routes, payloads, defaults, and saved data are preserved.

## Goal

Make page purpose, the next action, and the meaning of saved objects consistent
across Home, Chat, LOCOMO, LongMemEval, Compare Runs, and the memory inspector.
Keep existing routes, control IDs, input defaults, request values, and persistence
contracts intact. The saved-data audit recommendations remain a separate task.

## Information structure

| Area | Purpose | Primary action | Sidebar content |
| --- | --- | --- | --- |
| Chat | Explore one memory architecture in conversation | Send message / New chat | Recent chats |
| LOCOMO | Configure and evaluate one architecture | Start run / New run | Saved runs |
| LongMemEval | Configure and evaluate long histories | Start run / New run | Saved runs |
| Compare Runs | Compare exported result files | Select files / Upload JSON | Result files; open a full report |

Navigation groups: Conversation (Chat), Benchmarks (LOCOMO, LongMemEval), and
Analysis (Compare Runs). Home uses the same order and names. Page headers identify
the current workspace; data-file tools belong in the page body.

## Naming rules

- A **saved run** is a resumable job. A **result file** is a portable JSON copy.
  **Result library** names the collection of result files. Do not imply that an
  imported report is resumable or that a run and its export are identical objects.
- Use **New run**, **Start run**, **Run report**, **Download JSON**, and
  **Save to Compare Runs** consistently. Destructive actions keep explicit
  Delete/Cancel wording and their existing confirmation behavior.
- Use **Memory architecture** for the choice and centralize its public name and
  description. Group choices into recent/compressed, retrieval, combined, and
  baseline families. Architecture keys sent to the server stay unchanged.
- Use **Memory context budget (tokens)**, **Retrieval limit (k)**,
  **Reranker candidate pool**, **Stored record limit**, and **Summary limit (tokens)**.
  Window units are turns for LOCOMO/chat and messages for LongMemEval.
- Use **Retain limit (%)** and explain that it is an upper bound; actual output
  may be smaller. One-shot and repeated mode keys retain their existing values.
- Use readable configuration labels in saved-run details. Preserve technical
  field names inside explicit JSON override examples and raw diagnostics.

## Layout and progressive disclosure

1. Shared navigation communicates the three tasks; active links, collapsed icons,
   mobile drawer, and keyboard behavior remain available.
2. Benchmark setup follows Dataset -> Memory architecture -> Question selection
   -> Memory settings -> Evaluation -> Start run. The first three headings are
   numbered consistently in both benchmark pages.
3. LOCOMO's file selector and JSON upload move out of the header into an
   **Open a result file** disclosure. Sidebar saved jobs and file copies are distinct.
4. Advanced settings, full configurations, and technical report details remain
   secondary to the primary controls. The embedded report hides the file tools.
5. Shared spacing/type styles apply to the new groups and disclosure; controls
   stack at narrow widths, and only the inner content area scrolls.

## Source of truth

`src/ui_labels.json` owns workspace names/order, architecture names/descriptions,
family groups, common configuration labels, and public status labels.
`python tools/bundle_ui_labels.py` generates `src/ui_catalog.html` and embeds the
same catalog in workspace.js, compare.js, and longmemeval.js. Existing templates
and standalone script tests therefore use the same vocabulary without adding a
new runtime request or changing the API. Regenerate after catalog changes.

## Verification

Check real template rendering for all five routes. Run frontend state, import,
comparison, and LongMemEval controller checks. Verify desktop/mobile layouts,
collapsed icons, architecture selection/defaults, advanced disclosures, file
opening, saved-run navigation, comparison state, and run-start payloads against
isolated fixture endpoints. Do not start paid benchmark/provider work.

Matching counts remain visible in both saved-run and result-file sidebars. Matching
links sit under **View matches**, and expanded disclosures survive metadata/history
refreshes.

Browser review covered all five pages at 1440px and 390px, including page overflow,
collapsed icons, form defaults, baseline settings, advanced options, file tools, and
saved report viewing. The architecture scroll suite passed 140 clicks, 112 keyboard
selections, and 266 layout checks with zero JavaScript exceptions. Screenshots are
saved under `reports/ui-review-2026-11-18/`.
