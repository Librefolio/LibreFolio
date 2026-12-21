# 🧺 AssetPickerPanel {: #assetpickerpanel }

A picker of **portfolio assets**: instruments out of the user's asset catalogue. Not to be confused with
`ui/media/AssetPickerModal.svelte`, which picks an image file. One panel, two modes.

## ☑️ `mode="multi"` {: #multi-mode }

The Asset Global lab's **+**. Rows are checked, and one press adds them all (`onadd`, in the order they were checked).

- The `selected` assets are left out of the list; `room` caps how many rows can be checked, and `fullLabel` is the
  note shown once they fill it.
- The caller supplies the `trigger` snippet.
- **Select visible** checks the visible rows up to `room`, or unchecks them when there is nothing left to check.
- The search wants every word of the query, accents aside (`pickerRows()`).

## 🔘 `mode="single"` {: #single-mode }

A drop-in for [`SearchSelect`](search-select.md#searchselect): one click chooses and closes.

- **The same test ids**: the root `${testId}`, `${testId}-trigger`, `${testId}-search`, `search-select-option-{id}`,
  `search-select-header-__section:{key}`.
- **The same search and keyboard**: `filterOptions()`, with its [ranking](search-select.md#ranking-the-matches), and
  `stepSelectable()`.
- **Sections.** `sections` are titled groups: an asset joins the first that takes it, and an empty one prints no
  title. `restLabel` titles the rest under them.
- **Other props**: `placeholder`, `loading`, `disabled`, `dropdownPosition` (default `auto`) and `dropdownMinWidth`
  (default 280).
- **Proposed assets.** `suggestedIds` lead the list, above every section and in the order of `assets`, each with its
  `badge` (and `badgeClass`). A `badgeTooltip` explains the badge and is also the row's own help, for a long press,
  the keyboard and a screen reader.
- **Foot action.** With both `createLabel` and `onCreateNew`, an action sits at the foot of the list (the transaction
  form's **New asset**): pressing it closes the list and chooses nothing. Without both, nothing is drawn. Its test id
  is `${testId}-create-new`, unless `createTestId` names another.
- **Escape.** An open list closes on Escape and consumes the key, so a modal around the picker stays open.
- **Reopening.** As in `SearchSelect`, only a touch or pen close blocks a reopening for 200 ms (the ghost click).
- **The trigger** is one line at a fixed height: the `w-4 h-4` icon, `ticker · name` and, for an inactive asset, the
  inactive badge. It always shows the current value, whatever its verdict or the filters.

## 🧩 Shared by both modes {: #shared }

- A search box, and the **Type** and **Currency** filters (two `CheckMenu`s).
- **`verdicts`**, a map of `PickerVerdict`s, read and never computed. An `ineligible` asset is listed read-only, with
  its reasons, in the `${testId}-blocked` section titled `blockedLabel`. A `warning` one can be chosen and shows ⚠. An
  asset without a verdict is selectable.
- **The caller's order**: the panel never sorts the rows (in single mode, a query ranks the matches, as `SearchSelect`
  does).
- **`searchText`**, what a query matches besides the name. The default, `assetSearchText()`, is the ISIN, the ticker
  and the other codes — never the currency or the type.
- **No amounts**: a row shows the icon, the name, the type and the currency.

## 📦 Files {: #files }

| File | Holds |
|:--|:--|
| `SelectPopover.svelte` | The dropdown shell. It closes on a **completed** click outside, not on the press, and on Escape. An optional `placement` places it in viewport coordinates through `dropdownPlacement()`. |
| `CheckMenu.svelte` | A compact multi-choice filter menu (nothing chosen means every value), with the test ids `${testId}-button`, `${testId}-panel`, `${testId}-clear` and `${testId}-{value}`. |
| `assetPicker.ts` | The pure helpers `applyFilters()`, `foldForSearch()`, `pickerRows()`, `toggleVisibleRows()`, `visibleRowsAllChecked()`, `assetSearchText()`, `assetSelectOrder()` (active assets first, then by name with `localeCompare`) and `dropdownPlacement()`; the types `PickerAsset`, `PickerVerdict`, `PickerSection` and `SelectionFilters`. |

No production file of `ui/select/` imports from `features/risk/`: the last block of `AssetPickerPanel.test.ts` reads
every source of the folder, tests aside, and fails on such an import.

## 📍 Where it is used {: #used-in }

| Caller | Mode | Where |
|:--|:--|:--|
| `risk/LabAssetPicker.svelte` | multi | the **Correlation** tab of the Assets page |
| `risk/BenchmarkSelect.svelte` | single | the benchmark picker of the Correlation tab and of the Dashboard's Risk tab |
| `ChartSignalsSection.svelte` | single | the chart's **Asset Comparison** signal |
| `signals/components/SignalAssetParamControl.svelte` | single | the comparison asset of the backend signals (Rolling Beta) |
| `transactions/form/TxFormAssetField.svelte` | single | the transaction form's asset field |
| `tools/pac-allocator/planner/steps/AssetsStep.svelte` | single | the assets step of the planner |
| `transactions/import/ReviewStep.svelte` | single | each resolve card of the guided import, with the candidates as `suggestedIds` |
| `assets/AssetMergeModal.svelte` | single | the target of **Merge assets** |

**Data source**: none of its own — the caller passes `assets` and `verdicts`; the currency menu takes its flags from
`currencyStore`.
