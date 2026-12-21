---
title: "One standard button: a tap acts, a long press names, the name only when the word is out of view"
category: decision
status: resolved
date: 2026-12-04
tags: [frontend, button, tooltip, accessibility, touch, keyboard, gates, ratchet, release-1.4, project-85]
related: [decisions/labels-explain-themselves-no-info-icon, decisions/bulk-and-row-actions-hidden-or-off-with-reason, decisions/context-menu-all-tables, decisions/datatable-tooltip-custom-cell, problems/tooltip-click-pins-over-modal, problems/tooltip-unplaced-body-holds-pointer, problems/dispatched-click-reaches-disabled-button-in-jsdom, decisions/colour-factorisation-at-pixel-parity, sources/project85-77-ui-standards-2026-12]
---

# Decision: one standard button for the whole app

## Context

On 24/11/2026 the developer saw that the icon-only buttons of the planner's «Targets» step named themselves only in
a mouse tooltip: a finger never saw the name. They asked for «a custom standard button that covers every need of the
app», reused everywhere. The UI consultant's inventory (project 85) counted about 1 100 buttons, 637 different class
combinations (498 used once), four ways of giving an icon its name (`Tooltip`, `title`, `aria-label`, nothing — only
the first reached a finger, and badly: the tap acted **and** left the name open), about 25 phone icons with no name at
all, the ✕ of about 25 dialogs without a name, and the «disabled with a reason» pattern working in only three places
out of about 270 disabled buttons. Five hand-written long presses existed, all at 500 ms.

## Options considered

1. **Fix the planner's three buttons by hand** (what project 67 TL-3 had done: `tipAllowed`, `wordHidden`,
   `stopPropagation` on each click). Right behaviour, but copied file by file.
2. **One component only.** Cannot reach a button written as HTML inside a table cell, an `<a>` styled as a button, or
   a control with another role (tab, option, menu item).
3. **Three layers** (chosen): a class recipe, a behaviour action, and the component that joins them.

## Decision

All in release 1.4 (developer, Q-BTN-1, 24/11/2026: «better to migrate now that the goal is clear»).

### Three layers in `frontend/src/lib/components/ui/button/`

- **`buttonClasses()`** — the recipe: a string of classes made of colour roles only. Usable by a component, a cell
  written as HTML, or an `<a>`. Variants: `primary`, `secondary`, `ghost`, `ghost-strong`, `danger`, `danger-solid`,
  `warning`, `ai`, `link`, `link-muted`, `chip`, `bar-ghost`, `bar-solid`, `bar-link`; sizes `xs`–`lg`; options
  (`tone`, `tint`, `segment`, `pill`, `compact`, `dashed`, `wrap`, `truncate`, `dense`, `inline`, `outline`…). The hover
  colours apply only to a live button (`not-disabled:not-aria-disabled:hover:`).
- **`use:pressable`** — the behaviour, a Svelte action (the house style: actions, no `{@attach}`). It goes on any
  clickable element, so a tab, an option or a menu item can say why it is off.
- **`Button.svelte`** — recipe plus behaviour. `label` is **mandatory**: no unnamed button can be born again.
  `CloseButton` (the ✕ of a dialog) and `ButtonGroup` (`role="group"`, its children drawn as segments) sit beside it.

### The gestures (`pressable.svelte.ts`)

| Who | Gesture | Effect |
|---|---|---|
| finger, pen | tap (released before 500 ms) | the action, on release |
| | long press (500 ms within 10 px) | the name (and the help), **no action**: the click the browser may send within 400 ms is dropped. The name opens above the finger, below only without room |
| | moves over 10 px | nothing (a scroll) |
| mouse | rest 500 ms | the name |
| | click | the action; closes the name and cancels a pending one until the pointer leaves and returns |
| keyboard | focus brought by Tab | the name at once; a focus given back by a closing dialog shows nothing |
| | Enter, Space / Esc | the action / closes the name |

- **Touch is told by `pointerType`, not a media query.** A Playwright `click()` stays a mouse click in the `mobile`
  project, and a tablet with a mouse behaves as a computer.
- **A plain `click` with no pointer sequence acts** (a test's `fireEvent.click`, a screen reader, `element.click()`).
- The click listener runs in the **capture** phase, so a dropped click never reaches the element's own handlers.
- While the action lives the element carries **`data-lf-press`**: `button.css` gives it `user-select: none` and
  `-webkit-touch-callout: none`, so a long press on a tab or a picker row selects no text and opens no browser menu
  (85 FIX-1c). An attribute, not a class: Svelte rewrites a dynamic `class` whole.
- The constants (`LONG_PRESS_MS`, `MOVE_TOLERANCE_PX`, `LONG_PRESS_CLICK_WINDOW_MS`) are exported and reused by the
  table rows' long press (`rowTouch.ts`): one gesture timing in the whole app.

### When the bubble shows — «repeats its label only when not in view»

From project 77 SEL-D2, made general (85, R2):

- **word in view, no help** → no bubble at all (it would only repeat the word); a long press still does not act;
- **word out of view** (icon only, `display="auto"` with the word hidden, a `truncate`d word that is cut) → the name,
  in bold on the first line;
- **with a help or a reason** → the help or the reason; the bold name above it only if the word is out of view.

Most buttons with a visible word therefore gained **no new tooltip**, which also protects the tests that count open
tooltips and the gallery shots that want none.

A help is the element's **description**, not part of its name: `describedBy.ts` puts the text in a hidden span at the
end of `body` and adds its id to the element's `aria-describedby` beside the ids the caller set. One mechanism for
`pressable`, the plain `Tooltip` wrapper and the hand-built help buttons (85 BTN-9b, `746c4aeb9`).

### Disabled, busy, toggle, menu

- **Disabled without a reason** → native `disabled`, except a button that can be an icon (`display` `icon` or `auto`):
  `aria-disabled`, so the first tap, click or keyboard focus still shows its name (an icon's name must reach the finger
  while it is off). The `display` decides, not the measured width, so tests stay deterministic.
- **Disabled with a `reason`** → `aria-disabled`, reachable, the reason at the first tap, click or focus; the click is
  stopped (`preventDefault`: a `submit` does not send); `reasonCode` is published as `data-disabled-reason` for tests.
- **`busy`** → `aria-busy` + `aria-disabled`, **never native `disabled`** (the button under the finger keeps the
  focus); the icon becomes a spinner without changing width; clicks are stopped, no double send.
- **`pressed`** → `aria-pressed`; **`menu`** → `aria-haspopup`, `aria-expanded`, ▾; **`expanded`** → a disclosure;
  **`href`** → an `<a>` with the same look.
- **`class` carries size and position only**, never a colour: the colour gate cannot see a class passed as a property.

`display="auto"` **measures nothing**: it carries the rule the button already had — the page toolbar's decision
(`hideWord`) or the class it was written with (`hideWordBelow`). The plan's container query was not delivered.

### What stays outside

The information icons have no action, so a tap opens their explanation: the table head's help (now on the title,
[[decisions/labels-explain-themselves-no-info-icon]]), `ExplainLabel`, the planner's `HelpTip`. They and a handful of
controls no variant can draw are the ratchet's named `EXCEPTIONS` (below).

## Consequences

### The gate: a ratchet that only goes down

`frontend/src/button.gate.test.ts` runs `frontend/scripts/button/button-ratchet.mjs` against
`frontend/src/button.baseline.tsv` (85 BTN-0, `c6a77d826`):

- **B1** a file never rises above its line plus its exception allowance (a new hand-written `<button>` fails, a
  `<button` inside a script string — a cell written as HTML — included, comments excluded);
- **B2** a drop passes and is reported; `--update` tightens, never widens; **B3** `--move` and `--accept` (coordinator's
  OK only);
- **B4** the `class` of a `<Button>` / `<CloseButton>` carries no colour utility;
- a `<button>` whose role is one literal of `OTHER_ROLES` (`option`, `tab`, `menuitem*`, `treeitem`, `radio`,
  `checkbox`, `switch`, `combobox`) is another control and is not counted (85 C11).

The baseline started at about 1 100 buttons and on `dev_release2` @ `b807ad21c` holds **no line**: the last 138
(the planner, BTN-1 in lane 67; Dashboard, Allocation and portfolio view, BTN-R) were migrated on 04/12/2026, after the
developer reopened them («we migrated 1 000 of them!»). What stays hand-written is the `EXCEPTIONS` list, each with its
reason (the button itself, `ExplainLabel`, the head's help, `HelpTip`, the calendar day, the support share buttons in
the brands' colours, the `Switch` lever, the FX route rows, `FilterButton`, the Gantt hit areas, the allocation matrix
cell, the Yield-on-Cost cell, the broker filter trigger, the paused «Refresh»).

### Tests: `toBeEnabled` would have passed in silence

jest-dom's `toBeDisabled`/`toBeEnabled` read only the native `disabled`. On an `aria-disabled` button the first fails
and the second, worse, **passes in silence** (478 `toBeEnabled` and 27 `not.toBeDisabled` in Vitest at the time).
`frontend/src/__tests__/component.ts` redefines both after jest-dom so they also count `aria-disabled="true"`, as
Playwright's already do. Every existing assertion kept its meaning without a rewrite; a test that needs `toBeDisabled`
must import `expect` through `$test/component`. In Playwright, clicking a button off with a reason needs
`click({force: true})`.

### Accepted and open

- Every lot changed gallery shots (unified padding, a 2 px `outline-lf-focus` ring for every button): wanted.
- **Never tested on a real iPhone**: iOS sends no `contextmenu`, so the row menu's long press comes from our own timer;
  the developer's phone is Android (85 closing, 04/12/2026, «Residuo»).
- Narrowing the information tooltips (proposal of BTN-0b) never reached the developer.
- The ratchet's reason for `DataTableColumnHeader` still says «the ⓘ of a table header», though the ⓘ is gone and the
  help sits on the title.

## Source files

| Role | Path |
|------|------|
| The component | `frontend/src/lib/components/ui/button/Button.svelte` |
| The recipe | `frontend/src/lib/components/ui/button/buttonClasses.ts` |
| The behaviour | `frontend/src/lib/components/ui/button/pressable.svelte.ts` |
| Long-press styles, `data-lf-press` | `frontend/src/lib/components/ui/button/button.css` |
| Dialog ✕, group | `frontend/src/lib/components/ui/button/CloseButton.svelte`, `frontend/src/lib/components/ui/button/ButtonGroup.svelte` |
| Description for screen readers | `frontend/src/lib/components/ui/feedback/describedBy.ts` |
| Tooltip, external-target mode | `frontend/src/lib/components/ui/feedback/Tooltip.svelte` |
| Ratchet and gate | `frontend/scripts/button/button-ratchet.mjs`, `frontend/src/button.gate.test.ts`, `frontend/src/button.baseline.tsv` |
| Matchers counting `aria-disabled` | `frontend/src/__tests__/component.ts` |
| E2E: long press selects no text | `frontend/e2e/press-no-select.spec.ts` |
| Developer manual | `mkdocs_src/docs/developer/frontend/components/core-ui/buttons/index.md` |
| Rules for agents | `.github/instructions/frontend.instructions.md` («Buttons»), `.claude/skills/design-system/SKILL.md` (rule 13) |

Journal: `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/85_buttonStandard/plan-phase02ButtonStandard.prompt.md`.
