# 🔎 SimpleSelect and SearchSelect

The two flat selects of `lib/components/ui/select/`: a fixed list, and a list with a search box whose matches are
ranked.

## 📋 SimpleSelect {: #simpleselect }

A basic dropdown for a fixed list of options, like a native `<select>`.

- A button trigger shows the selected value; the dropdown marks the active option with a checkmark.
- Disabled state, custom item rendering via snippets, keyboard navigation.

**Used in**: filter dropdowns, form fields with small option sets (e.g. theme selector, page size).

## 🔎 SearchSelect {: #searchselect }

A dropdown with an integrated search box. Typing narrows the options, and the options that survive are **ranked**,
best match first.

- **Matching** is a case-insensitive **substring** test — not a fuzzy one — on `value`, `label` and `searchText`. It
  tests the `icon` only when the icon *is* the symbol (an emoji or a flag the user can paste).
- **A URL or a file path never matches**: its characters are ours, not the user's, and a one-letter query would match
  every `/icons/…` path.
- **Section titles** (`SelectOption.header`) never match a query, are skipped by the keyboard, and are dropped when the
  search empties their section.
- **List size.** `maxVisibleItems` (default 8) with a scrollable list; `dropdownPosition` is `top`, `bottom` or
  `auto`.
- **`inlineSearch`.** The search input replaces the trigger while open; every `SearchSelect` wrapper of this section
  uses it. Without it a separate search box with a clear (✕) button heads the list.
- **Rendering.** `loading` shows a loading row; the `item` and `selectedItem` snippets customise the rows and the
  trigger.
- **Invalid state.** `invalid` gives the trigger the danger border and `aria-invalid` (a choice missing or refused);
  `describedBy` names the text that says why, `ariaLabel` the trigger when no visible label does.
- **Create footer.** `createLabel` + `onCreateNew` add a sticky **Create new** footer that receives the typed query;
  `createLabelFor(query)` lets the footer name what it will create.

| Key | Effect |
|:--|:--|
| ↑ / ↓ | Move, skipping titles and disabled rows; stop at the ends (no wrap-around) |
| Enter | Pick the highlighted row |
| Escape | Close |
| A printable key on the closed trigger | Open and start the search |

**Reopening.** Only a touch or pen close blocks a reopening for 200 ms (`closedByTouch`), as a ghost click on the
trigger can follow the tap; a mouse or keyboard close never does. Separately, with a value set, Enter is ignored for
200 ms after the trigger takes focus (`triggerFocusedAt`).

**Used in**: the `SearchSelect`-based wrappers of [Domain selects](domain-selects.md), plus direct uses such as the
import wizard's `ImportAssetPicker`.

### 🏅 Ranking the matches {: #ranking-the-matches }

The query decides **which** options survive; **how** each one matched decides their order. Every survivor gets a
tier, and the list is sorted by tier:

| Tier | The query… | Query `csv` against the import plugins |
|:---:|---|---|
| 0 | starts the `value` or the `label` | — |
| 1 | starts a **word** inside the `value` or the `label` | **Generic CSV** (`broker_generic_csv`) |
| 2 | appears inside the `value` or the `label`, mid-word | — |
| 3 | was found only in `searchText` or in the emoji icon | Avanza, DEGIRO, … — their descriptions say "CSV export" |

- **Best of two.** An option's tier is the better of what its `value` and its `label` say. A word starts after any
  character that is not a letter or a digit, in any script — a space, `_`, `-`, `/`, `.`, `(` — and every occurrence
  counts, not only the first one.
- **`searchText` and the icon never promote.** They can widen the result set, but a match found only there is always
  tier 3, because descriptions share vocabulary. Every import plugin's description mentions CSV: without the tiers a
  `CSV` query would keep the list in source order, with **Generic CSV** below the fold.
- **Stable, per section.** Ties keep the caller's order. Rows are reordered between two titles only (the rows ahead of
  the first title form a section of their own); titles never move, so a row never leaves its section. The sections of
  `AssetPickerPanel` or `ImportAssetPicker` stay as the caller decided.
- **Only the order.** The tier never changes the set. An empty (or blank) query keeps the source order, and the
  caller's array is never reordered in place.

**A new query starts at the top.** On every change of the query — typing, deleting, or the clear (✕) button — the
highlight returns to the first selectable row and the list scrolls back to the top. The effect is keyed on the query
value, not on input events, so the clear button, which changes the query without typing, behaves the same way.

The rules live in `optionFilter.ts` (`filterOptions()`) and are unit-tested in `optionFilter.test.ts` and
`SearchSelect.test.ts`; `e2e/select-components.spec.ts` reproduces the CSV case end to end on `ImportPluginSelect`.
