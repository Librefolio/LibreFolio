---
title: "Projects 85, 77, 81, 86 — the interface standards of release 1.4 (button, selection bar, row menu, explaining labels, moving figures)"
category: source
source_type: plan
date_ingested: 2026-12-10
original_path: LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/85_buttonStandard/
tags: [frontend, button, tooltip, selection, datatable, context-menu, accessibility, animation, gates, release-1.4, project-85, project-77, project-81, project-86]
related:
  - decisions/standard-button-tap-acts-long-press-names
  - decisions/labels-explain-themselves-no-info-icon
  - decisions/bulk-and-row-actions-hidden-or-off-with-reason
  - concepts/tweened-figures-keyed-and-bounded
  - problems/tooltip-unplaced-body-holds-pointer
  - decisions/context-menu-all-tables
---

# Source: the interface standards of release 1.4

## Summary

Five journal folders of `Release_2/Phase_1.4/` built the common interface of 1.4, all designed by one UI consultant
session (journal only, no code) and executed by lanes:

- **85 `buttonStandard`** (24/11 → 04/12/2026, about 169 commits tagged `(85 …)`): the standard button
  (`ui/button/`: `Button`, `CloseButton`, `ButtonGroup`, `buttonClasses`, `pressable`), the Tooltip's external-target
  mode, the finger's long press on table rows (BTN-0d), the explaining labels (BTN-9, `ExplainLabel`), the migration
  area by area (BTN-2…8, BTN-5 by lane 87, BTN-1 by lane 67, BTN-R), the docs (BTN-docs) and three fix lots
  (FIX-1, 1c, 1d).
- **77 `selectionPanel`** (19/11/2026; executed by lane 70 as SEL-0…SEL-E and SEL-M): the rule of bulk actions,
  the top bar and the dock, «Relink events» on three tables, the row menu that says why.
- **81 `testlistUx`** (23–24/11/2026): fixes from the developer's nightly test list — confirm before deleting or
  downloading several files (U21), right click on every row with a ⋮ and its gate (U15), the selection bar on the
  table's right edge (U20), and many small ones (U22–U48).
- **86 `allocationUx`**, animation part (01–02/12/2026): ANIM 1/1b/1c/2 — figures that move to their new value.
- **57 `uxFixes`** (10/11/2026): early 1.4 fixes; for this theme only N-1 matters (FX, Files and Assets lists stay
  on screen during a refresh instead of blanking to a spinner).

## Key takeaways

- **One button, three layers, a ratchet that reached zero.** About 1 100 hand-written buttons became `Button` (or
  `buttonClasses` + `pressable`); `button.baseline.tsv` has no line left on `b807ad21c`, only named exceptions —
  [[decisions/standard-button-tap-acts-long-press-names]].
- **Tap acts, long press names, mouse rest names, Tab names.** The bubble repeats the label only when the label is out
  of view; a help is the `aria-describedby` description, never the name.
- **Off is reachable.** Off-with-reason, icon-only-off and busy buttons use `aria-disabled`, never native `disabled`;
  Vitest's `toBeDisabled`/`toBeEnabled` were redefined so `toBeEnabled` cannot pass in silence on them.
- **No ⓘ beside a text** (R1–R5): a label or column title opens its own explanation; in table heads, no dots and no
  icon — [[decisions/labels-explain-themselves-no-info-icon]].
- **Every action on rows follows one rule**: hidden / off with its reason / on with its count, acting only on the rows
  it applies to; the bar at the top on the right, the dock below only when the top is out of view; row menus hide what
  makes no sense and explain what is blocked, with a WAI-ARIA keyboard —
  [[decisions/bulk-and-row-actions-hidden-or-off-with-reason]].
- **Figures move, keyed and bounded**: rows keyed by id so a cell never animates from another row's value; motion only
  with ≤ 50 rows in view; reduced motion respected — [[concepts/tweened-figures-keyed-and-bounded]].
- **A floating element is invisible until placed** — [[problems/tooltip-unplaced-body-holds-pointer]].

## The gates that hold these standards

| Gate | Holds |
|---|---|
| `frontend/src/button.gate.test.ts` (+ `button-ratchet.mjs`, `button.baseline.tsv`) | no new hand-written `<button>`; no colour in a `Button`'s `class` |
| `frontend/src/lib/components/table/rowMenuCoverage.gate.test.ts` | a table with `rowActions` keeps its right-click menu |
| `frontend/src/lib/components/ui/docsLinkCoverage.gate.test.ts` | every listed panel keeps its docs icon with its own tooltip (lane 70, RN-13, 16–19/11/2026: the 1.4 line «a documentation icon on the right of more panels»; not part of projects 85/77) |
| `frontend/src/__tests__/component.ts` (matchers) | `toBeDisabled`/`toBeEnabled` count `aria-disabled` |
| `frontend/e2e/press-no-select.spec.ts` | a long press selects no text on `lf-btn` and `data-lf-press` controls |

## Decisions and how they were taken

- Q-BTN-1 (24/11): everything in 1.4, plus a docs lot. Q-BTN-2: icon only with the name on a long press, as a general
  rule; no word under the icon (`stack` dropped). Q-BTN-3: the head's ⓘ outside the button (later moved onto the title
  by R1–R5).
- Consultant answers C1–C22 (24–25/11) grew the recipe (`chip`, `bar-*`, `tone`, `tint`, `segment`, `compact`,
  `dashed`, `wrap`, `inline`…); C18 chose the joined segments' colours in the gallery.
- D-3 (25/11): on a phone the long press on a row opens the row menu (not a tick), «Select» before the copies.
- Q-SEL-1…17 (19/11): the count always, hidden vs off, Assets keeps its fixed panel, the dock only when the top is out
  of view.
- ANIM (01/12): path (a) keyed rows, threshold 50 rows.

## What stayed open (on 04/12/2026, checked again on `b807ad21c`)

- **Done after the closing:** BTN-1 (planner) and BTN-R (Dashboard, Allocation, portfolio view) — the baseline is
  empty; the planner's `HelpTip` labels became `ExplainLabel`.
- **Residues for the developer:** narrowing the information tooltips (BTN-0b proposal never shown); the row menu's
  long press never tried on a real iPhone; «Show the others» in `AssetEnrichersModal` is `secondary dashed`, not the
  green chip C14 described (consultant: keep it); DE-KEY (b) in the data editor (Enter on a date that moves the row
  loses focus, accepted for 1.4).
- **1.5 list** (`ATTIVITA_INIZIO_1.5.md`): C4-375, RISK-TW, COPY-TW of project 86.

## Wiki pages created

- [[decisions/standard-button-tap-acts-long-press-names]]
- [[decisions/labels-explain-themselves-no-info-icon]]
- [[decisions/bulk-and-row-actions-hidden-or-off-with-reason]]
- [[concepts/tweened-figures-keyed-and-bounded]]
- [[problems/tooltip-unplaced-body-holds-pointer]]

## Source files

| Role | Path |
|------|------|
| Button folder | `frontend/src/lib/components/ui/button/Button.svelte` |
| Selection rule | `frontend/src/lib/components/table/selectionActions.ts` |
| Row menu | `frontend/src/lib/components/ui/ContextMenu.svelte` |
| Explaining label | `frontend/src/lib/components/ui/feedback/ExplainLabel.svelte` |
| Moving table cell | `frontend/src/lib/components/table/TweenedCell.svelte` |
| Release notes | `CHANGELOG.md` (`[Unreleased]`, «Interface and accessibility», «Dashboard and Allocation») |

Journal (read for this page): `85_buttonStandard/plan-phase02ButtonStandard.prompt.md`,
`85_buttonStandard/plan-phase02ButtonStandardStepInfoLabels.prompt.md`, `77_selectionPanel/plan-phase02SelectionPanel.prompt.md`,
`81_testlistUx/plan-phase02TestlistUx.prompt.md`, `86_allocationUx/plan-phase02AllocationUx.prompt.md`,
`86_allocationUx/notes/anim-analisi.md`, `57_uxFixes/plan-phase02UxFixes.prompt.md`, all under
`LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/`; lane notes outside the repository (`85-CHIUSURA.md`,
`SEL-CHIUSURA.md`, `86-CHIUSURA.md`, `85-TRIAGE-tooltip-train16.md`, `85-FIX-1c/1d-CHECKPOINT.md`, `BTN-R-analisi.md`,
`BTN-R-CHECKPOINT.md`, `85-BTN-areas-report-*.md`).
