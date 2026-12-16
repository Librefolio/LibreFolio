# 🔧 DataTable — Columns, cells and filters

A `ColumnDef<T>` says what a column's cells show, how it sorts and which filter it offers.

## 🔧 Column definition (`ColumnDef<T>`)

The main fields; `lib/components/table/types.ts` has the full interface.

| Field | Type | Description |
|:--|:--|:--|
| `id` | `string` | Unique identifier for the column. |
| `header` | `string \| () => string` | Header text (a function for i18n). `headerHtml` replaces it with markup; `displayName` names the column in the visibility menu. |
| `cell` | `(row: T) => CellContent` | Cell content, see [Cell content types](#cell-content-types). |
| `type` | `'text' \| 'number' \| 'date' \| 'enum' \| 'multi-enum' \| 'size' \| 'currency-stack' \| 'custom'` | Drives the filter UI and the sort. |
| `getValue` | `(row: T) => unknown` | Raw value for sorting and filtering, when it differs from the rendered cell. |
| `sortFn` | `(a: T, b: T) => number` | A custom sort. |
| `sortable`, `filterable`, `resizable` | `boolean` | Default `true`. |
| `width`, `minWidth`, `maxWidth` | `number` | Pixels. `width` defaults to 150. A resize stays within `minWidth` (default 50) and `maxWidth` (default 600); the header cell's `min-width` is `minWidth` (default 60) until the column's width differs from its default — see [Column resize](layout.md#column-resize). |
| `enumOptions` | `EnumOption[]` | `{value, label, iconUrl?, dotColor?, searchText?}` for `enum` columns. |
| `getMultiValue` | `(row: T) => string[]` | Values of a `multi-enum` row (e.g. tags). |
| `getCurrencyValue`, `currencyOptions` | — | `currency-stack` columns: `{code, amount}` of a row, and the currencies on offer. |
| `hiddenByDefault` | `boolean` | Hidden until the user shows it. |
| `pinned` | `'left' \| 'right'` | Sticks to that edge while the table scrolls sideways, at every width — see [Sticky columns](layout.md#sticky-columns). |
| `align` | `'left' \| 'center' \| 'right'` | Cell and header alignment. |
| `headerTooltip`, `headerTooltipUrl` | `string \| () => string` | A help on the header's title, with no icon and no dots — see [Header help](#header-help). |
| `headerAction` | `HeaderAction \| () => HeaderAction \| null` | One action in the header, between the sort and the filter buttons — see [Header help](#header-help). |
| `urlKey` | `string` | URL parameter of the column's filter (default: the id). |
| `integerOnly` | `boolean` | Integer-only number filter. |

### 💬 Header help and header action {: #header-help }

- **`headerTooltip`.** On a sortable column the click sorts, and a resting mouse or a long press shows the help. On one
  that does not sort, the click, a tap at its release or Enter opens and closes it.
- **For a screen reader** the help is the title's description; it repeats the title in bold only when the title is cut.
- **`headerTooltipUrl`** adds a guide page: the help ends with a «Guide ↗» link, and Shift+Enter on the title opens it.
  On a column that does not sort, a long press opens it too.
- **`headerAction`** is the standard `Button` (ghost, xs, icon only) with `label` (its name: tooltip, long press,
  `aria-label`), `icon`, `onClick` and `state` (published as `data-state`); `data-testid="dt-header-action-<id>"`. A
  click never sorts; `null` draws nothing.

## 🎨 Cell content types {: #cell-content-types }

The `cell` function returns a string or number, or a structured object:

| Kind | Shape |
|:--|:--|
| Text | `string` or `number` |
| Icon + text | `{ type: 'icon-text', icon: Component, text: string, iconClass?: string }` |
| Image | `{ type: 'image', src: string, alt: string, text?: string, fallbackIcon?: Component, size?: number, circle?: boolean }` — thumbnail with fallback icon, default 32 px |
| Badge | `{ type: 'badge', text: string, variant: 'success'\|'warning'\|'error'\|'info'\|'default', customStyle?: string }` |
| Date | `{ type: 'date', value: Date \| string, format?: 'date'\|'datetime'\|'time'\|'relative' }` |
| Size | `{ type: 'size', bytes: number }` — KB/MB/GB, i18n-aware |
| Link | `{ type: 'link', text: string, href: string, external?: boolean }` |
| HTML | `{ type: 'html', html: string, tooltip?: {...}, onClick?: () => void, testId?: string }` |
| Editable | `editable-number`, `editable-text`, `editable-select`, `editable-checkbox` — inline inputs that report through their `onchange` |
| Editable date | `{ type: 'editable-date', value, onchange }` — the app's `SingleDatePicker`, an ISO `yyyy-mm-dd` value, future dates allowed |
| Editable amount | `{ type: 'editable-amount', amount, currency, onchange }` — the amount as decimal **text** (never a float) beside a `CurrencySearchSelect` |
| Custom | `{ type: 'custom', component: Component, props: object }` |

!!! warning "`html` is rendered as-is"

    `html` cells, `headerHtml` and `html` footer cells go through `{@html}` without sanitising, in
    `DataTableCellContent.svelte` (cells and footer cells) and `DataTableColumnHeader.svelte`
    (`headerHtml`), both listed as reviewed sinks in `frontend/src/htmlSink.gate.test.ts`.
    Escape every user- or provider-supplied value with `escapeHtml`
    (`$lib/utils/core/escapeHtml.ts`) when you build the string. The gate
    `frontend/src/htmlInterpolation.gate.test.ts` flags HTML templates that interpolate such a
    value unescaped.

## 🔍 Filters

A column's `type` picks its Excel-style filter in `DataTableColumnFilter.svelte` (one component per type under `filters/`): text, number, date, enum,
multi-enum, size or currency. Each applies a `FilterValue`, and `matchesColumnFilter` (`dataTableLogic.ts`) decides
whether a row passes. Filters are not persisted: they round-trip through the URL (`initialFilters`, `onFiltersChange`,
`urlKey`).

### 📅 Date filter {: #date-filter }

The filter of a `date` column is a `DateRangePicker` without presets (`compact`, `stacked`). It applies a
`DateFilter`, `{type: 'date', from?, to?}` (`types.ts`).

- **Either end may stay blank.** `matchesColumnFilter` drops a row only before `from` or after `to`; `TransactionsTable`
  filters its folded rows with the same function.
- **In the URL** the filter reads `from,to`, either side empty (`lib/features/files/urlFilters.ts`). The Transactions
  page keeps its own `date_start` and `date_end` (`lib/features/transactions/filterState.ts`).
- **No single day.** The picker cannot make a filter of one day
  ([No range of a single day](../datePickers.md#no-single-day-range)). A one-day filter that arrives through the URL
  still applies as it is.

!!! example "One end only"

    «From» 01/03/2025 alone keeps the rows from 1 March 2025 on; «To» 31/03/2025 alone keeps the rows up to 31 March.
