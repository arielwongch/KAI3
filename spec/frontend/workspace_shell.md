# Shared workspace shell

Status: organization updated and browser-verified on 2026-11-18.

## Ownership and navigation

Chat (`/chat`), LOCOMO (`/benchmark`), LongMemEval (`/longmemeval`), and Compare
Runs (`/compare`) render the same sidebar. Navigation groups are Conversation,
Benchmarks, and Analysis. Home uses the same names and order. Active links keep
`aria-current`, collapsed links keep visible icons and accessible titles, and the
mobile drawer retains its existing keyboard/focus behavior.

The sidebar distinguishes recent chats, saved benchmark runs, and exported result
files. Benchmark actions are **New run** and **Start run**. Downloading a complete
report is **Download JSON**; creating a comparison copy is **Save to Compare Runs**.
Matching counts are visible while matching links are under **View matches**.

Architecture names, descriptions, groups, workspace labels, common configuration
labels, and status labels come from `src/ui_labels.json`. Regenerate the shared
Jinja catalog and bundled browser labels with `python tools/bundle_ui_labels.py`.
The generated files are committed alongside the source catalog; no new browser
request or backend API contract is required.

Benchmark setup groups Dataset, Memory architecture, and Question selection in
that order. Architecture choices have purpose-based family headings. LOCOMO's
result-file selector/upload live under **Open a result file**, outside the page
header and separate from the resumable sidebar jobs. Embedded reports hide this
disclosure. Retain controls say **Retain limit (%)** and explain the upper bound.

The [organization plan](../../plans/ui_organization_2026-11-18.md) records the
vocabulary, scope, maintenance rule, and verification. Existing run/data audit
recommendations are separate from these presentation changes.

## Layout and design

`style.css` owns the charcoal/lime tokens, DM Sans body text, Space Grotesk
headings/branding, sidebar, buttons, and workspace layout. Compare loads those
styles before its scoped `compare.css`, adopts the benchmark-style header and
internal content scroller, and sizes its library/charts to the available width.
Feature-specific interactions belong to [Chat](chat.md),
[Benchmark](benchmark.md), and [Compare Runs](compare_runs.md).

Desktop navigation is 252px wide, collapsing to 76px. The `kai-app` container and
720px mobile breakpoint select the compact drawer. Compare's content container
stacks charts, cards, and controls below 680px of available content width.

## Sidebar interactions

`workspace-shell.js` owns sidebar behavior for all three pages:

- Desktop collapse updates width, icon, accessible label, and expanded state.
- Mobile open activates the drawer/backdrop, expands a previously collapsed
  sidebar, and focuses the active workspace link.
- Backdrop, Escape, the mobile collapse control, or a navigation link closes the
  drawer. Escape respects open native dialogs; dismissal can restore opener focus.
- Closed mobile navigation is inert. While the drawer is open, workspace content
  is inert; returning to desktop clears the drawer/background-blocking state.

Sidebar state is page-local; it is not persisted across navigation/reload. Feature
state such as chat history and result selection retains its own documented rules.

## Assets and verification

Shared `loading.js` and `style.css` provide small inline spinners for asynchronous
actions across Chat, Test Benchmark, and Compare Runs. Indicators sit beside the
relevant action, file, or status; concurrent operations on the same target retain
the indicator until all finish. Success and failure both clear it. Targets expose
`aria-busy`; reduced-motion preferences keep the indicator visible without rotation.
User-choice dialogs pause loading indicators while waiting for a decision.

The helper source is bundled into both workspace entry scripts so cached templates
and servers started before the update do not need a new static asset route.
Run `python tools/bundle_loading.py` after changing `src/loading.js`. Workspace
startup also creates the loading-status element if an older template lacks it.

The 2026-11-03 loading update passed 29 frontend regression checks and the related
result-library/frontend Python checks. Isolated headless Chrome at 1440px and
390px checked saved-run loading/selection, active-run polling, failures, Compare
loading, and Chat thinking/availability states with fixture responses and no
JavaScript exceptions. Screenshots were inspected; provider calls were not used.

[Template](../../src/workspace_sidebar.html), [navigation script](../../src/workspace-shell.js),
[styles](../../src/style.css), [Chat/Benchmark template](../../src/index.html), and
[Compare template](../../src/compare.html) implement the shell. `app.py` allows
the shared script/styles as public assets; the Jinja template and private source/
configuration files are not public static assets.

Headless Chrome checked 1440px/390px layouts, all three link groups, shared fonts,
expanded/collapsed widths, mobile open/dismissal, and content focus blocking, with
no JavaScript errors. The committed implementation (`8035e9b`) passed the final
143-test offline suite; earlier scoped checks passed 15 result tests and 14
frontend state tests. The shell itself was exercised in-browser. The post-commit
Markdown review did not rerun those tests. Full
keyboard/screen-reader/accessibility and cross-browser acceptance remains open
in the [UI plan](../../plans/ui_refinement.md).
