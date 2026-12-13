---
title: "Labels and column titles explain themselves: no ⓘ beside a text (rule R1–R5)"
category: decision
status: resolved
date: 2026-12-02
tags: [frontend, tooltip, accessibility, touch, datatable, help, release-1.4, project-85]
related: [decisions/standard-button-tap-acts-long-press-names, decisions/datatable-tooltip-custom-cell, problems/tooltip-click-pins-over-modal, problems/modal-layers-escape-and-backdrop, sources/project85-77-ui-standards-2026-12]
---

# Decision: the text explains itself, not an ⓘ beside it

## Context

Before 1.4 an explanation was an ⓘ icon (`HelpTip`, a `Tooltip` around `Info`, the ⓘ of `DataTableColumnHeader`)
placed beside a label, a badge or a column title. The consultant's list (`elenco-info.md`) held 96 such points. Many
read only with a mouse, the ⓘ took its own Tab stop, and a screen reader heard the whole explanation as the icon's
name (or an unnamed button). On a table head a click on the title sorted **and** pinned the help open.

## Decision — the one rule (developer, 25/11/2026)

> «on desktop, a resting mouse opens the tooltip; on mobile a quick tap opens/closes it, a long one does the action»

| Rule | Applies to | Behaviour |
|---|---|---|
| **R1** | a text that only explains (label, badge, chip, non-sortable column title, long title) | mouse rest opens; a tap opens and closes **at release**, never at `touchstart`; a long press does the secondary action if there is one (the guide). The ⓘ goes; a dotted underline marks the text — **never in a table head** |
| **R2** | a text that is already a control (a button, a sortable column title, a switch's text) | standard button: the tap acts, mouse rest and long press show the explanation (`help`). The separate ⓘ goes |
| **R3** | form field labels | stay as they are |
| **R4** | no text to lean on, status signs | a nearby badge or row label becomes the R1 target; otherwise the sign stays, with R1's gestures and a short accessible name |
| **R5** | mouse-only tips | become R1 or R2: nothing is readable by mouse alone |

Correction of the same day: **in table heads, no dots and no icon** — the help sits on the column title itself.

**One bubble.** The first bold line with the label appears only when the label is not in view (a symbol, a cut
text); with the label in view the bubble is the explanation alone. Screen reader: name = the label, description = the
explanation (`aria-describedby`), never the whole text as the name.

## Implementation

- **`ExplainLabel.svelte`** (85 BTN-9c, `950008bfc`) — R1 as a component: a `<button>` running `pressable` with
  `explainOnly`. A resting mouse opens, a click **pins**, a second click closes; a tap opens and closes at release, a
  finger that moves over 10 px opens nothing; Enter and Space toggle, Escape closes; one Tab stop, the one the ⓘ had.
  `guideHref` ends the bubble with «Guide ↗» (the bubble becomes `role="group"`, placed at the end of `body`, closed
  on blur), opens on a long press and with **Shift+Enter** (`aria-keyshortcuts`). `name` gives a symbol or a figure
  («12↓») a word; `truncate` measures whether the text is cut at opening. The dotted line is the one of `KpiMetricBar`.
- **Column titles** (`DataTableColumnHeader.svelte`, 85 BTN-9a, `811bb3d0e`) — with a tooltip the title is a
  `<button use:pressable>`: sortable → the click sorts, rest and long press explain (R2); not sortable →
  `explainOnly`, the long press opens the guide (R1). The click that sorts **no longer pins** the help. A sortable
  title without help is a standard `Button variant="ghost" inline`; a non-sortable one without help is plain text.
- **One description mechanism and one Escape per layer** (85 BTN-9b, `746c4aeb9`) — `describedBy.ts` for every help;
  a help pinned by its own trigger is an Escape layer (inside a dialog the first Escape closes the help, the second the
  dialog), one opened by a rest or a focus is not. See [[problems/modal-layers-escape-and-backdrop]].
- A KaTeX formula in a help is read as its MathML text (`descriptionText`), not as LaTeX source.

## Consequences

- The ratchet counts `ExplainLabel` and the head's help button as named exceptions
  ([[decisions/standard-button-tap-acts-long-press-names]]): they have no action, so a tap must explain.
- `HelpTip` stays only as a field label's icon (R3). The planner's 51 `<HelpTip>` used as labels were left for lane
  67 at the 85 closing (04/12/2026); lane 67's BTN-1 then moved them. On `b807ad21c` the app has 13 `<HelpTip` and
  63 `<ExplainLabel`, 40 of them in `features/tools/`.
- `MarqueeName` (planner) was noted at the closing as measuring nothing for C21 (the first line with the name).

## Source files

| Role | Path |
|------|------|
| R1 component | `frontend/src/lib/components/ui/feedback/ExplainLabel.svelte` |
| Column title help | `frontend/src/lib/components/table/DataTableColumnHeader.svelte` |
| Description span | `frontend/src/lib/components/ui/feedback/describedBy.ts` |
| Behaviour (`explainOnly`, `guide`, `onlongpress`) | `frontend/src/lib/components/ui/button/pressable.svelte.ts` |
| Head help tests | `frontend/src/lib/components/table/DataTableHeaderTooltip.test.ts` |
| Escape layers test | `frontend/src/lib/components/ui/modals/ModalBase.escapeLayers.test.ts` |
| Rules for agents | `.github/instructions/frontend.instructions.md` («Help beside a text (R1–R5)») |

Journal: `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/85_buttonStandard/plan-phase02ButtonStandardStepInfoLabels.prompt.md`.
