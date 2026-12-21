# 🙈 Privacy masking {: #privacy-masking }

The header's eye button (`lib/components/ui/PrivacyToggle.svelte`) flips a single flag. Everything else is decided
where a number becomes a string, so this page is the contract for any code that renders money. What the user sees:
the *Privacy mode* section of [User Preferences](../../../../user/settings/preferences.md). Paths are relative to
`frontend/src/` unless they start with `backend/`.

```mermaid
flowchart LR
    Toggle["PrivacyToggle"] -->|"togglePrivacy()"| Store["privacyStore<br>(one rune)"]
    Store -->|"isPrivacyEnabled()"| Fmt["formatters<br>currencyFormat.ts, maskable.ts"]
    Fmt -->|"figure or •••"| Sites["templates, tooltips,<br>ECharts, title attributes"]
```

---

## 🗄️ The store {: #privacy-store }

`lib/stores/app/privacyStore.svelte.ts` holds one rune, hydrated **synchronously at module init** from
`localStorage['librefolio-privacy']`: the currency formatters import the store, so it is ready before the first amount
is formatted. Only the exact value `'1'` means on; an absent key means off.

- **Device-local, bare key.** The preference describes the screen being watched, not the account, so the key is not
  `lf_{userId}_…`. With a per-user key, switching account in front of a projector would adopt the other account's
  "off" and bring every value back.
- **Two guards.** `browser` answers whether `localStorage` exists; `try/catch` whether the call fails while existing
  (private modes, exceeded quota, denied storage). After a refused write `isPrivacyPersisted()` returns `false`: this
  session keeps masking, the next load will not. No component reads it.
- **No cross-tab sync.** There is no `storage` listener: another open tab follows on reload.

| Export | Use |
|:-------|:----|
| `isPrivacyEnabled()` | Read the flag. Called inside a runes template or a `$derived`, the read registers the dependency — no subscription needed. |
| `setPrivacyEnabled(value)`, `togglePrivacy()` | Write the flag and try to persist it. |
| `isPrivacyPersisted()` | `false` once a write has failed. |

---

## 🧰 The masking channel {: #privacy-channel }

Masking is decided at **formatter level**: before the string exists, the formatter hands the caller either the figure
or `PRIVACY_PLACEHOLDER` (`•••`). Where the node lands is then irrelevant: a masked string is as safe in a table cell
as in an ECharts tooltip or a `title` attribute. The placeholder is a constant and carries nothing derived from the
value: no magnitude, no digit count, no sign.

| Primitive | File | Use it for |
|:----------|:-----|:-----------|
| `formatCurrencyAmountPlain`, `formatCurrencyAmountHtml` | `lib/utils/currency/currencyFormat.ts` | Every money amount: the **money primitives**. Option `sensitivity`: `'personal'` or `'public'`; omitted means `personal`, i.e. masked. |
| `formatCompactCurrencyAmountHtml`, `formatCompactCurrencyAmountPlain`, `formatExactCurrencyAmountHtml`, `formatExactCurrencyAmountPlain` | `lib/utils/currency/currencyFormat.ts` | An amount from its decimal string: compact in a transactions table, every digit in a detail ([Compact table numbers](../../i18n/numbers-and-dates.md#compact-table-numbers)). Same `sensitivity` and masking as the money primitives. |
| `maskable(formatted, sensitivity?)` | `lib/utils/privacy/maskable.ts` | A formatted amount *without its sign*, replaced whole. |
| `maskCurrencyParts(parts, sensitivity?)` | `lib/utils/privacy/maskable.ts` | An `Intl.NumberFormat` with `style: 'currency'`: pass its `formatToParts(…)`. |
| `maskFormattedNumber(formatted, sensitivity?)` | `lib/utils/privacy/maskable.ts` | A number with no currency, such as an axis tick. |
| `maskableQuantity(formatted)` | `lib/utils/privacy/maskable.ts` | A quantity the user holds, where it sits next to a price. |
| `shouldMaskAmount(sensitivity?)` | `lib/utils/privacy/maskable.ts` | The decision itself; `public` returns `false` before reading the store. |
| `CurrencyAmount.svelte` | `lib/components/ui/display/` | One amount rendered from a legacy parent ([below](#privacy-legacy-freeze)). |

!!! example "What the user sees with privacy on"

    A balance of `-1,234.50 €` becomes `-••• € 🇪🇺 EUR`; a compact `1,2 Mio. €` becomes `••• €`; a missing value
    stays `—`.

### 📏 The rules the primitives carry {: #privacy-rules }

- **`personal` or `public`.** `personal` is wealth: values, cash, P&L, proceeds, fees, taxes. `public` is a number that
  does not let anyone infer what the user owns: market and unit prices, WAC, FX rates, the amounts of asset-level
  events. The default is `personal` on purpose: a public value left unclassified disappears, which the user reports; a
  personal value left in the clear would leak, which nobody sees.
- **The currency stays.** The money primitives mask the absolute value and append symbol, flag and code afterwards.
  A formatter that lets `Intl` place the currency cannot append it, so `maskCurrencyParts` works on the parts.
- **One run of magnitude parts.** From the first to the last magnitude part (`integer`, `group`, `decimal`,
  `fraction`, `compact`, the exponent parts, `nan`, `infinity`), **inner literals included**, becomes one `•••`;
  `currency`, the sign and the outer literals stay: `-$1,234.50` gives `-$•••`. `compact` is inside the run on
  purpose: `€•••K` would still disclose the order of magnitude.
- **The sign stays.** The money primitives write `+` or `-` outside `maskable`. `maskFormattedNumber` and
  `maskableQuantity` keep the leading sign run exactly as the locale wrote it (`/^[\p{Cf}+\-\u2212]*/u`: U+2212 in
  `sv-SE`, a bidi mark before the minus in Arabic) rather than rebuilding an ASCII hyphen, which would change the
  unmasked output too.
- **The cost of the sign**, stated in the `maskable` docstring: where a site passes `showSign: value !== 0`, a prefix
  appears exactly when the amount is non-zero, so a masked column still shows which rows are zero. This is a product
  owner's rule: do not move the sign inside the mask.
- **Absence is the caller's job.** Check for a missing, non-finite or unavailable value first and render `—`: masking
  an absence would claim a figure that does not exist, and an em-dash handed to `maskFormattedNumber` comes back
  masked.
- **A quantity's class is decided at the call site.** The same number is masked in positions and lots, where quantity
  × public price rebuilds what the user owns, and stays visible in the Transactions list. So `maskableQuantity` is a
  separate, searchable name with no `sensitivity`, and a site that must stay visible (`formatTxQuantity` and
  `formatTxQuantityHtml` in `lib/features/transactions/txDisplayHelpers.ts`) does not call it.
- **A copy is never clearer than the cell.** `formatCompactCurrencyAmountHtml` writes the whole value in
  `data-copy-text`, which the table's copies read, only when privacy does not mask the amount: a masked cell has no
  attribute, so its copy stays `•••`. `formatTxQuantityHtml` writes it whatever the toggle, as a transaction quantity
  stays visible.
- **Its callers**: `ExposureTable.svelte`, `unifiedLotsTableHelpers.ts`, `LotCustodyModal.svelte`,
  `lotGanttSeries.ts` and `lotGanttTooltips.ts` (the Gantt), `lotWacTooltips.ts` (the WAC chart),
  `LotAnalysisFailedNotice.svelte` and `GapFixStep.svelte`. Units and tickers stay outside the argument, as the currency
  does for money; a partially closed lot keeps its open share (`formatLotQuantityCell` renders `••• (60%)`).

??? info "Known limit: `pt-CV`"

    In `pt-CV` ICU types the escudo sign `$` as a `decimal` part (and the `currency` part is a zero-width space), so
    the masked string loses the only visible symbol.

---

## 🚧 The anti-regression gate {: #privacy-gate }

`lib/utils/privacy/moneyRenderSites.test.ts` tests a premise, not behaviour: that the places rendering money are the
places we know. It scans every `.ts` and `.svelte` file under `frontend/src/` (test files and the `node_modules`,
`__mocks__` and `__tests__` folders excluded), line by line, for two forms:

- **Form A**: `style: 'currency'`, exact;
- **Form B**: a template literal interpolating a currency token (`currency` or `symbol`) beside a numeric-looking one
  (`toFixed`, `toLocaleString`, `amount`, `price`, `total`, …), a heuristic.

Every hit must be registered in `REGISTRY`, keyed by file and whitespace-collapsed content rather than by line number,
so an unrelated edit above a site does not turn the gate red. Each entry carries a status and a written reason:

| Status | Meaning |
|:-------|:--------|
| `masked` | Goes through the channel, at the site or at its function boundary. |
| `not-money` | Matches a form but renders no amount. |
| `public` | Real money in the clear by rule: a market price, an asset-level event, a rate. |
| `residual` | Real money outside the channel, deliberately not fixed yet. |
| `unmasked` | Real money outside the channel, found by the gate and not yet triaged. |

- The test fails on an unregistered hit and on an entry whose code is gone. It asserts the `residual`, `unmasked` and
  `public` lists by exact content, so fixing or reclassifying a site is a visible edit.
- It carries a positive control (hits ≥ entries, both forms found, the risk helper found), because "no unregistered
  site" is also true of a scanner that reads nothing. It runs in `./dev.py test front-utility core-unit`.
- A line that matches `SAFE_CALL` is not scanned for Form B: it names a formatter of `currencyFormat.ts`
  (`formatCurrencyAmountPlain`, `formatCurrencyAmountHtml`, `formatCurrencyAmountNumber`, the compact and exact
  formatters `formatCompactCurrencyAmountPlain`, `formatCompactCurrencyAmountHtml`, `formatExactCurrencyAmountPlain`,
  `formatExactCurrencyAmountHtml`, the currency-code formatters), the risk helpers' `formatCurrencyAmount`, or calls
  `maskable(` or `maskFormattedNumber(`.
- The skip is **line-granular**: a masked call on a line also hides an unmasked fallback written on the same line.
  Entry to `SAFE_CALL` has a price: the name must be an export pinned by unit tests that would break if its masking
  were removed.

What the gate cannot see:

1. **Money without a currency token**: axis ticks and labels, such as the value axis of the lot comparison chart
   (`formatAxisAmount` in `lib/components/charts/valueAxisTicks.ts`). Only their own tests protect them.
2. **A `public` marking.** `{sensitivity: 'public'}` sits on a `SAFE_CALL` line and is never a hit, and a `public`
   entry is not re-examined. Only the tests of that site protect the decision: for the Positions price and average
   cost, the privacy block of `ExposureTable.test.ts`.
3. **Reactivity.** A site can be registered, masked and green and still not follow the toggle: see the legacy freeze
   below.

---

## 🧊 Legacy components freeze masked output {: #privacy-legacy-freeze }

In a **legacy** (non-runes) component, a function call inside a template expression is compiled into `$.untrack(…)`,
and only the values the expression names are tracked. The privacy flag, read *inside* the formatter, never becomes a
dependency, so the output keeps the state it had at mount: turned on in place, privacy leaves the digits visible;
turned off, `•••` stays. The tests tag this case `R20`.

The same `{@html formatCurrencyAmountHtml(amount, code)}`, compiled with the locked Svelte (5.48.0), excerpt:

```js
// legacy parent: export let amount; export let code;
$.deep_read_state(amount()),
$.deep_read_state(code()),
$.untrack(() => formatCurrencyAmountHtml(amount(), code()))

// runes parent: let {amount, code} = $props();
$.html(node, () => formatCurrencyAmountHtml($$props.amount, $$props.code));
```

Neither the gate, which reads source text, nor a formatter unit test, which calls the formatter fresh, can see this.
The remedy:

- render the amount through a runes child (`lib/components/ui/display/CurrencyAmount.svelte` renders one amount), or
  migrate the parent to runes when it is small;
- cover the site with a component test that toggles privacy **in place, in both directions**, including a mount with
  privacy already on: `lib/features/brokers/BrokerCard.test.ts`, and `lib/components/ui/display/CurrencyAmount.test.ts`.
- `CurrencyAmount.test.ts` mounts the child under `__tests__/harness/CurrencyAmountLegacyHost.svelte`, legacy by
  construction (`export let`), which also renders the same call inline as a control that must stay frozen.

`lib/features/brokers/BrokerCard.svelte`, the legacy parent this was found on, renders money through `CurrencyAmount`
and uses runes since 1.5.

---

## 📈 ECharts formatters {: #privacy-echarts }

ECharts calls `formatter` and `renderItem` callbacks itself, outside Svelte's effect tracking. They read the current
flag whenever they run, but the read registers nothing, so a toggle does not redraw what is painted: an axis keeps its
ticks, a bar its label, an open tooltip its text until shown again. The render `$effect` must read the flag itself,
`void isPrivacyEnabled();` beside its other `void` dependencies, so a toggle rebuilds the option with every formatter
called again:

- `lib/features/brokers/lots/LotComparisonChart.svelte`: axis formatters; each render replaces `xAxis`, `yAxis` and
  `series` (`replaceMerge`);
- `lib/features/brokers/lots/LotGanttChart.svelte`: the lot quantity on each bar is built in `renderItem`
  (`lotGanttSeries.ts`).

Both effects also read `void uiLocale();`, so a language switch redraws the chart as a toggle does
([Numbers, amounts and dates](../../i18n/numbers-and-dates.md#ui-locale-reactivity)).

Keep the formatter a pure exported helper, as `formatAxisAmount` (`valueAxisTicks.ts`) and `formatAxisCurrency`
(`lotComparisonChartHelpers.ts`) are, so a unit test can pin it; the effect wiring is only exercised by a test that
mounts the chart.

---

## 🧩 Contract for Tool renderers {: #tool-renderer-privacy-contract }

A Tool's compiled renderer ([Tool plugins](../../../architecture/patterns/tool_plugins/frontend.md#frontend-and-documentation))
presents results the backend computed from the user's own scenario, so it renders through the same channel:

- **money** only through the money primitives, with an **explicit** `sensitivity` on every call, so the
  classification is read at the site rather than implied by the default;
- **quantities** through `maskableQuantity` where they are holdings;
- **rates and percentages** marked `public` explicitly wherever they pass through a masking primitive;
- **`—`** for an empty, non-finite or unavailable value, checked before formatting, never masked;
- runes mode for the component, and the ECharts rule above for any chart it draws.

The PAC allocator renders through `lib/features/tools/pac-allocator/planner/format.ts`, its only privacy adapter:
every amount, quantity, price, rate and percentage the planner shows goes through it.

- An `exact_ratio` number (the `ExactRatio` branch of `backend/app/schemas/pac_allocator/exact.py`, whose
  authoritative value is its reduced `numerator` and `denominator`) is shown through the backend's `display_decimal`,
  a projection the schema marks `non_authoritative`, with `≈` in front unless that projection equals the ratio.
- An amount is instead rounded exactly from the ratio to its currency's minor unit, `≈` marking a rounding that
  changed it.
