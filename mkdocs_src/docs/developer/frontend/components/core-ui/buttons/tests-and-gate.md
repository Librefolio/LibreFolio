# 🧪 Tests and the Gate

## 🧪 Tests {: #tests }

- **Assert the accessible name from the i18n key**, never a `title`: a standard button has none, its name is
  `aria-label` or the word. `ToastContainer.test.ts` runs a marker locale, so the name proves it came from the key:

    ```ts
    const dismiss = within(screen.getByTestId(`toast-${variant}`)).getByTestId('toast-dismiss');
    expect(dismiss).toHaveAccessibleName(marked('common.close'));
    ```

- **Assert why it is off with attributes**, never with the reason's text: `aria-busy`, `aria-disabled` and
  `data-disabled-reason`. `ImageEditModal.test.ts` checks `data-disabled-reason="edit-not-ready"` and that the
  control keeps `tabIndex` 0.
- **`toBeDisabled` from `$test/component` counts `aria-disabled="true"`** (`src/__tests__/component.ts`), as
  Playwright's does. jest-dom reads only the native attribute: without the override, `toBeEnabled()` would pass in
  silence on a reason-off or busy button the user cannot use. Only the element's own attribute counts, not an
  ancestor's.
- In jsdom, `fireEvent.click` with no pointer sequence acts. jsdom has no `PointerEvent`: `Button.test.ts` builds a
  `MouseEvent` named `pointerdown` with a `pointerType` property, and advances fake timers by `LONG_PRESS_MS`.

## 🚦 The gate {: #gate }

`src/button.gate.test.ts` is a **ratchet** on hand-written `<button>` elements:
`frontend/scripts/button/button-ratchet.mjs` counts the ones left in every production source of `frontend/src` and
compares each file with its line in `src/button.baseline.tsv`.

What counts:

- in a `.svelte` file, its `<button>` elements (read from the Svelte compiler's AST, never inside a comment), plus the
  `<button` written inside the string literals of its `<script>` blocks;
- in a `.ts` / `.js` file, the `<button` inside its string literals;
- not a `<button>` element whose `role` is one literal of `OTHER_ROLES`
  ([Things that are not buttons](hand-written.md#not-buttons)); a `<button role="option">` written as HTML inside a
  script string still counts.

The rules, as numbered in `button-ratchet.mjs`:

| Rule | Meaning |
|------|---------|
| B1 | A file never rises above its baseline line (absent: 0) plus its `EXCEPTIONS` allowance: a new hand-written button fails |
| B2 | A drop passes and is reported; `--update` tightens the baseline to it and never widens it |
| B3 | A moved or split file is declared: `--move OLD NEW`; `--accept FILE --reason R` takes a file as it is |
| B4 | The `class` of a `<Button>` / `<CloseButton>` carries size and position only, never a colour utility |

The commands, from any directory:

```bash
node frontend/scripts/button/button-ratchet.mjs --report                  # the total, the drops and the verdict
node frontend/scripts/button/button-ratchet.mjs --check                   # the gate's verdict; exit 1 on a violation
node frontend/scripts/button/button-ratchet.mjs --update                  # tighten the baseline to what dropped
node frontend/scripts/button/button-ratchet.mjs --move OLD NEW            # carry OLD's line to NEW (a move or a split)
node frontend/scripts/button/button-ratchet.mjs --accept FILE --reason R  # take FILE as it is
node frontend/scripts/button/button-ratchet.mjs --init                    # write the first baseline
```

- `--accept` is used only with the release coordinator's OK; whoever owns the area brings the count back down. Read
  the current totals with `--report`, not from a page.
- **Merge conflict on the baseline**: for each file keep the **lower** count, then run the gate on the merged tree.
  Never raise a line to make the gate pass.

### 📌 `EXCEPTIONS` {: #exceptions }

The hand-written `<button>` elements that stay for good, each with its count and reason. The list and the counts
are `EXCEPTIONS` in `button-ratchet.mjs`; the reasons here are summaries of the ones written there. The count is per file: the file's other buttons still move to `Button`.

| File (under `frontend/src/`) | Count | Reason |
|------------------------------|-------|--------|
| `lib/components/ui/button/Button.svelte` | 1 | The standard button itself |
| `lib/components/table/DataTableColumnHeader.svelte` | 1 | The ⓘ of a table header: an information icon, tap = explanation, long press = guide |
| `lib/features/tools/pac-allocator/planner/shared/HelpTip.svelte` | 1 | The planner's ⓘ beside a field's `<label for>` (R3) or a sign without words (R4): no action, tap = explanation |
| `lib/components/ui/feedback/ExplainLabel.svelte` | 1 | A text that explains: no action, tap = explanation, long press = guide (rule R1) |
| `lib/components/ui/date/CalendarMonth.svelte` | 1 | The day of a month: a cell of the calendar, a control of its own; no ARIA grid around it, so no `gridcell` |
| `lib/features/support/SupportActions.svelte` | 1 | The share buttons in the official colours of external brands: no variant draws them; `pressable` gives them the behaviour |
| `lib/features/support/SocialShareModal.svelte` | 1 | «Copy and go» in the official colours of the chosen platform: no variant draws them; `pressable` gives it the behaviour |
| `lib/components/ui/input/Switch.svelte` | 1 | The `semantics="pressed"` lever: a track and a knob, which no variant draws; the `switch` branch is a literal `role="switch"` and is not counted |
| `lib/components/ui/select/FxProviderSelect.svelte` | 2 | The direct and chain route rows: each part carries its own tip (`pressable` `partTips`), which `Button` does not pass |
| `lib/components/ui/select/FilterButton.svelte` | 1 | The soft info fill of «a filter is on»: no variant draws it, and the button opens a popup, so it is never a toggle |
| `lib/features/brokers/lots/LotGanttChart.svelte` | 2 | The invisible hit areas over each segment and marker: transparent overlays kept in step with the canvas, driving the chart's own tooltip; a Button's name would collide with it |
| `lib/features/allocation/AllocationMatrix.svelte` | 1 | The cell of the matrix: its fill is the data (an inline style), which `Button` does not pass; `pressable` gives it the behaviour |
| `lib/features/dashboard/YieldOnCostCell.svelte` | 3 | The Yield on Cost value, its dash and their ⓘ: they only explain, with no action (`Tooltip interactiveChild` + `describedBy`) |
| `lib/features/portfolio-view/BrokerFilterSelect.svelte` | 1 | The trigger of the broker filter: the tint of «a filter is on», which no variant draws (as `FilterButton`) |
| `lib/features/portfolio-view/PortfolioToolbar.svelte` | 1 | «Refresh»: the tone of «updates paused for inactivity», which no variant draws; `pressable` gives it the behaviour |
| `lib/features/tools/pac-allocator/planner/steps/LiquidityStep.svelte` | 3 | The Cash step's three choice cards (icon, title, a line of explanation): no variant draws a card; `pressable` gives them the behaviour |
| `lib/features/tools/pac-allocator/planner/shell/StepNav.svelte` | 1 | A step of the planner's progress list: the current step's fill with `aria-current="step"`, which no variant draws; `pressable` gives it the behaviour |
