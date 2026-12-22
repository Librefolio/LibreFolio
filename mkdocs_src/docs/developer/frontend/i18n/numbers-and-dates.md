# 🔢 Numbers, Amounts and Dates {: #ui-locale }

**The rule**: every figure — number, amount, percentage, exact decimal, file size, duration, date, chart axis and
tooltip — is written in the **interface language**, through `uiLocale()` from `$lib/stores/app/uiLocale`, never in the
browser's locale: a percentage never sits beside an amount written another way. Paths are relative to `frontend/src/`.

## 🗺️ Which Locale

`resolveUiLocale(uiLanguage, browserTag)` builds the locale. The browser counts only for its region: when its
**primary** tag (`navigator.language`) is in the interface language and names a region, that tag is the locale.

| Browser primary tag | Locale | Examples |
|:--------------------|:-------|:---------|
| In the interface language, with a region | The browser's tag, canonical | `en-GB`, `en-US`, `it-CH`, `fr-CA`, `es-MX`, `es-419` |
| Without a region, in another language, absent (server side) or invalid | The language's default: `en-GB` for English (12/10/2026, 12 Oct 2026, 14:05), the bare language for `it`, `fr`, `es` | English UI on `en` or `it-IT` → `en-GB`; Italian UI on `en-US` → `it` |

!!! example "Three browsers"

    An Italian interface on an `it-CH` browser writes a decimal point (`12.50%`). A French one on `fr-CA` writes
    numeric dates the ISO way (`2026-10-12`). A bare `en` browser gets `en-GB`: kept as it is, `Intl` would write it
    American (10/12/2026, 2:05 PM).

- **The `navigator.languages` list is never read**: browsers list `en-US` among the secondary languages of most
  users, so reading it would give an Italian who chose English American dates.
- **The rule has its own module**, `lib/stores/app/uiLocaleRule.ts`, re-exported by `uiLocale.ts`, importing nothing
  (`uiLocale.test.ts` checks it): an E2E spec imports it by path to write a day as the app does
  (`dayAsThePanelWritesIt`, in `brokers-detail.spec.ts`), and Playwright resolves neither `$app` nor `$lib`.

## 🧰 Formatters

Every formatter defaults to `uiLocale()`, so runes code passes no locale. A legacy component passes
`$uiLocaleStore` ([Reactivity](#ui-locale-reactivity)); a unit test may pass a fixed one to stay deterministic.

| Formatter | File | Writes |
|:----------|:-----|:-------|
| `formatPercent(value, {digits, signed, scale, suffix, trim, empty, locale})` | `lib/utils/core/formatPercent.ts` | A percentage through `Intl` (`style: 'percent'`), rounded first with `toFixed`. Defaults: `digits` 2, `signed` `true` (`+` before a positive value, no sign on zero), `trim` `false` (`true` makes `digits` a maximum). `scale: 100` for a fraction; `suffix: 'pp'` for percentage points, `''` for a bare number. |
| `formatFixed(value, digits, {signed, trim, locale})` | `lib/utils/core/formatFixed.ts` | The localized `toFixed`: same digits and rounding, with the locale's decimal mark and grouping. `trim` makes `digits` a maximum; `signed` defaults to `false`. |
| `formatExactDecimal(value, {minFrac, maxFrac, locale})` | `lib/utils/core/formatFixed.ts` | An exact decimal (backend decimal string, quantity, rate, split ratio), no float in between: the digits of `formatDecimalForDisplay` (cut after `maxFrac` 8, never rounded, trailing zeros dropped, padded to `minFrac` 0, `-0` read as `0`), handed to `Intl.NumberFormat` as a string. `''` for empty input; a non-plain decimal comes back unformatted. |
| `formatPrice(value, {minDecimals, floorDecimals, signed, locale})`, `priceFractionDigits(value, {minDecimals, floorDecimals})` | `lib/utils/core/formatFixed.ts` | A price, digits as in [Prices](#prices) below. |
| `formatCompactDecimal(text, {minFraction, locale})` | `lib/utils/core/formatFixed.ts` | A number of a transactions table without a currency, digits as in [Compact table numbers](#compact-table-numbers) below. |
| `formatCurrencyAmountPlain`, `formatCurrencyAmountHtml` | `lib/utils/currency/currencyFormat.ts` | Money, masked under [privacy](../state/app-state/privacy-masking.md#privacy-masking); option `locale`. |
| `formatCompactCurrencyAmountHtml`, `formatCompactCurrencyAmountPlain`, `formatExactCurrencyAmountHtml`, `formatExactCurrencyAmountPlain` | `lib/utils/currency/currencyFormat.ts` | Money from its decimal string, compact for a table or with every digit for a detail ([Compact table numbers](#compact-table-numbers)); masked like the other money formatters. |
| `formatDateTime(value, locale?)` | `lib/utils/core/formatDateTime.ts` | A date and time, to the minute. |
| `formatAxisDate(locale, value, withYear?)` | `lib/utils/core/formatAxisDate.ts` | A short date for a chart axis or tooltip. An empty `locale` means `uiLocale()`; a bare `YYYY-MM-DD` is read as a local calendar day. The same file has `formatDay`, `formatDayRange` and `formatDayWithWeekday`. |

### 💶 Prices {: #prices }

`formatPrice` shows as many decimals as 4 significant digits need, never fewer than `floorDecimals`, never more than
12, and at least `minDecimals` (2 by default; an exchange rate passes 4). `floorDecimals` (default `minDecimals`) keeps
a site's range: the data editor passes `{minDecimals: 0, floorDecimals: 4}`, the candlestick tooltip below 1
`{minDecimals: 1, floorDecimals: 6}`.

!!! example "Prices in an Italian interface"

    `0.0000034573` → `0,000003457`, `1.23456` → `1,235`, `65000.123` → `65.000,12`, `0.5` → `0,50`.

- A string is written exactly, a number as it is; `''` for an empty, non-numeric or non-finite value, never its input.
- `priceFractionDigits` gives the same `{min, max}` to a formatter that writes the amount itself
  (`formatCurrencyAmountPlain`'s `minFraction`/`maxFraction`).

### 💱 The decimals of a currency {: #currency-decimals }

An amount takes **its currency's decimals**, from CLDR through the browser's `Intl`: JPY none, KWD three, two for a
code `Intl` does not take. `cldrCurrencyDigits(code)` (`lib/utils/currency/currencyDigits.ts`) is the one function that
gives them.

- The shared money formatters read it themselves. A formatter that writes the number alone takes the code in its
  `currency` option.
- A site that writes an amount by hand calls it too; so does a rule that depends on what prints as zero.
- Only the screen changes: no stored or computed number does.

### 📏 Compact table numbers {: #compact-table-numbers }

The transactions' tables show a stored value **compact**; the detail shows every digit. A value keeps every decimal
place within its 15 significant digits.

The rule, on the value's decimal text (`compactDecimalText(text, minFraction, unitPlaces)`):

1. **Decimals**: `unitPlaces` when the integer part is not zero: 2, or the currency's own for an amount. Below one
   unit, as many as the first 2 significant digits need, and never fewer than `unitPlaces`.
2. **Rounding**: half-up on the text (`halfExpand`), never through a float.
3. **Trailing zeros** dropped, down to `minFraction`: the currency's decimals for an amount, 2 for a number written
   without a currency, 0 for a quantity.

!!! example "Compact numbers"

    An amount in EUR of `12.345` shows `12.35`, `0.02600996` shows `0.026`, `0.0995` shows `0.10` and `0.020000`
    shows `0.02`. In JPY `1234.56` shows `1,235` and `0.45` shows `0.45`; in KWD `12.3456` shows `12.346`. A quantity of `10` shows `10`, one of
    `1.5` shows `1.5`.

**Shown half-up, stored half-even.** The display rounds half-up, a tie away from zero. The backend rounds a value it
computes half-even at its 15th significant digit, and so do the frontend helpers that compute a value to send. The two
never meet: a compact cell is only text.

| Helper | File | Gives |
|:-------|:-----|:------|
| `compactDecimalText(text, minFraction, unitPlaces)` | `lib/utils/core/formatFixed.ts` | The compact canonical text (`.` separator, `-` sign), or `null` for a text that is no decimal |
| `compactDecimalParts(text, {minFraction, unitPlaces, locale})` | `lib/utils/core/formatFixed.ts` | `{negative, shown, whole}`: the compact magnitude and, when it drops digits, the whole one (`null` otherwise), both in the locale |
| `formatCompactDecimal(text, {minFraction, locale})` | `lib/utils/core/formatFixed.ts` | The compact number as plain text, `-` below zero |
| `padDecimalFraction(text, min)`, `localeDecimalText(text, locale)` | `lib/utils/core/formatFixed.ts` | The building blocks: pad a fraction with zeros; write a canonical decimal in the locale, handed to `Intl` as a string |
| `compactAmountText(text, currency)` | `lib/utils/currency/currencyFormat.ts` | `compactDecimalText` with the currency's decimals (two without a currency) |
| `formatCompactCurrencyAmountHtml`, `formatCompactCurrencyAmountPlain` | `lib/utils/currency/currencyFormat.ts` | A compact amount with its currency, masked under privacy |
| `formatTxQuantityHtml(qty)` | `lib/features/transactions/txDisplayHelpers.ts` | A transaction quantity, compact, signed, with its 📈 / 📉 |
| `formatExactCurrencyAmountHtml`, `formatExactCurrencyAmountPlain` | `lib/utils/currency/currencyFormat.ts` | An amount with every digit and the currency's decimals at least, for a detail |

**Where it applies.** The compact formatters write:

- the transactions table: amount, quantity, unit price (`unitPriceCell.ts`), and the tooltips of a linked event and of
  a linked pair;
- the Bulk grid (`TransactionBulkModal`): amount, unit price, cost basis;
- the group tree of linked charges (`TxGroupTree`) and the movement column of the event reconciliation;
- the qualifying transactions of the WAC preview (`WacPreviewSection`).

Other tables (assets, FX, exposure) keep the [price digits](#prices). The detail shows every digit: the form's charges
total and parent amount, and the event chooser of the reconciliation (`eventValueHtml`), through the exact formatters.

**Copies keep the whole value.** `formatCompactCurrencyAmountHtml` and `formatTxQuantityHtml` put the whole value in
`data-copy-text` when the compact text drops digits, and the table's copies take it
([The row menu](../components/core-ui/data-table/selection.md#row-menu)). The attribute is never written while privacy
masks the amount. The `Plain` variants, used in tooltips and lists, carry none.

**The rounding helpers** of `lib/utils/core/parseDecimalInput.ts` work on the decimal text, never through a float:

- `roundToDecimalPlaces(value, places, rounding)`, `rounding` being `'halfEven'` or `'halfExpand'`: the compact rule
  passes `'halfExpand'`;
- `ratioToSignificantDigits(numerator, denominator)`: a quotient, exact up to 15 significant digits
  (`REAL_SIGNIFICANT_DIGITS`), rounded half-even at the 15th past them (the amount or unit price of
  `form/txTradeAmount.ts`);
- `roundToSignificantDigits(value)`: the same rounding for a decimal, with a `rounded` flag (the CSV import, the WAC
  preview, the Bulk cost basis).

No helper inverts an FX rate: the other direction of a pair is the backend's `inverse_rate` (DF-8h-7).

### 🧩 Domain Helpers

The helpers built on the formatters take a `locale` parameter that defaults to `uiLocale()` as well:

| Domain | Folder | Helpers |
|---|---|---|
| Lots | `lib/features/brokers/lots/` | `formatLotQuantity`, `formatLotQuantityMasked`, `formatLotQuantityCell`, `formatQuantity` (Gantt), `formatAxisPercent`, `formatAxisCurrency` |
| Value axes of the charts | `lib/components/charts/valueAxisTicks.ts` | `formatAxisNumber` (a public figure), `formatPriceAxisTick` (a price or a rate), `formatAxisAmount` (an amount, masked) |
| Risk | `lib/features/risk/` | `formatCurrencyAmount`, `dayFormatter` |
| PAC planner | `lib/features/tools/pac-allocator/planner/format.ts` | `formatPlannerDate`, `formatPlannerTimestamp`, `formatCopyStamp` |
| File sizes | `lib/utils/files/upload.ts` | `formatBytes` |

## 🚫 Never, for Display

- `toFixed` or `toPrecision`: they write no locale at all, so an Italian screen would read `9.2` beside `4788,01`;
- `formatDecimalForDisplay` for a figure that is only read: it writes a dot in every language, where
  `formatExactDecimal` writes the same digits in the interface locale;
- `toLocaleString(undefined, …)`, a `toLocaleString()`, `toLocaleDateString()` or `toLocaleTimeString()` with no
  locale, `Intl.NumberFormat(undefined, …)` or any other `Intl.*Format(undefined, …)`: the browser's locale;
- a hard-coded `'en'` or `'en-US'`;
- `$currentLanguage` or `$locale` as the locale of a figure: a bare language drops the browser's region, and a bare
  `en` writes American dates;
- a native `<input type="date">`, drawn in the browser's language: use the app's date pickers (gate
  `nativeDateInput.gate.test.ts`).

`$currentLanguage` and `$locale` stay right for **text**, outside this rule: translations, country, currency and
sector names, `Intl.ListFormat`, the AI Export response language. Name collation (`nameComparator`) is text too; its
callers pass no locale, so it sorts by the browser's rules.

## ⚡ Reactivity {: #ui-locale-reactivity }

`uiLocale()` reads the store through Svelte's `fromStore`, so the read is tracked wherever Svelte tracks:

- **Runes components**: a read in a template, a `$derived` or an `$effect` is tracked, even inside a helper's default
  parameter, so `{formatPercent(value)}` follows an in-place language switch.
- **Legacy components** (`export let`, `$:`): a function call in a template expression compiles into
  `$.untrack(…)`, so a read inside the helper is untracked and the figure keeps the mount's language. The template
  reads `$uiLocaleStore` itself and passes it down.
- **ECharts**: `formatter` and `renderItem` run outside any tracking. The `$effect` that calls `setOption` reads the
  locale itself, `void uiLocale();` beside its other `void` dependencies, so a switch redraws the chart
  (`lib/components/charts/ScatterChart.svelte`), as for the [privacy flag](../state/app-state/privacy-masking.md#privacy-echarts).

Call sites written for legacy mode still pass the locale, harmless in runes:
`formatSharePercentage(broker.user_share_percentage, $uiLocaleStore)` in `routes/(app)/brokers/[id]/+page.svelte`,
`formatDate($currentUser?.created_at, $uiLocaleStore)` in `lib/features/settings/tabs/ProfileTab.svelte`. The same
trap is behind the
[privacy freeze](../state/app-state/privacy-masking.md#privacy-legacy-freeze) (devWiki: `problems/legacy-component-language-untracked`).

## 🧩 Known Exceptions {: #known-exceptions }

- **Decimal fields**: `formatDecimalForDisplay` (`lib/utils/core/formatDecimal.ts`) stays locale-neutral, with a dot,
  wherever its output must read back through `normalizeDecimalInput` (`lib/utils/core/parseDecimalInput.ts`): the
  value of `ExactDecimalInput` and `ExactQuantityInput`, the edit buffer of `CompactCashCell`. Localizing a field
  means localizing its reading too.
- **Logic that displays nothing** uses it too: `pluralCount` in the PAC planner's `format.ts`.
- **Figures inside catalogue messages**: svelte-i18n writes an ICU `number` argument and the `#` of a plural in its
  own locale, the bare language, without `uiLocale()`'s region. It shows only where the region changes the notation:
  on an `es-MX` browser a plural's `#` reads `1234` where the rest of the page writes `1,234`.
- The `number` arguments are `{covered, number, percent}` (`risk.warnings.historical_replay_mostly_excluded`,
  `risk.warnings.simulation_mostly_excluded`) and the `{max, number}` and `{count, number}` of the base catalogue's
  limit messages; the catalogues hold no ICU dates.
- **The AI Export prompt** writes its figures locale-neutral by design: `uiLocale()` never changes a byte of it. The
  language reaches it only as text: the response language, the translated additional-data section, the legal notice,
  Export Data's reply sentence (`aiExport.replyInstructions.dataReceived`).
- **The AI Export panel's** token count, byte size and copied message are ordinary figures.
- **Currency minor digits**: `new Intl.NumberFormat('en', {style: 'currency', currency})` only reads
  `maximumFractionDigits` (`lib/utils/currency/currencyDigits.ts`, see [The decimals of a currency](#currency-decimals));
  it writes nothing.
- **The time zone**: `Intl.DateTimeFormat().resolvedOptions().timeZone`
  (`lib/features/settings/tabs/GlobalSettingsTab.svelte`) reads the browser's zone, not a notation.

## 🧪 Testing {: #ui-locale-testing }

- Drive the language with `currentLanguage.set(…)` (`$lib/stores/app/language`), as the selector does; reset it to
  English after the test.
- Pin `navigator.language` when the region matters: the test runtime's tag can follow the host (`LANG=it_CH.UTF-8`
  gives `it-CH`). Stub it before the first import, as `lib/utils/core/__tests__/formatPercent.test.ts` does (below),
  or per test with `vi.stubGlobal`, `vi.resetModules()` and a fresh `import()`, as `lib/stores/app/uiLocale.test.ts`
  does.
- Compute a localized expectation with `Intl` in the same runtime, never as a typed literal: French, Italian and
  Spanish carry no-break spaces (U+202F, U+00A0), placed differently across ICU releases. Check the expectation
  differs from the English text, or the case proves nothing.
- Switch the language in place, after mount and in both directions: only that catches a legacy freeze.

```ts
vi.hoisted(() => { vi.stubGlobal('navigator', {language: 'en-US', languages: ['en-US']}); })
```

Two source gates read figure sites:

- **The HTML escaping gate** (`htmlInterpolation.gate.test.ts`) trusts a computed-key read passed as the first
  argument of `formatFixed`, `formatPercent` or `formatPrice`, as it trusts `x[k].toFixed(n)`. Only those three names
  and only that argument: `formatExactDecimal(x[k])` in an HTML template is still reported.
- **The [money gate](../state/app-state/privacy-masking.md#privacy-gate)** (`lib/utils/privacy/moneyRenderSites.test.ts`) keys its
  registry by file and snippet: rewriting a registered expression, a `toFixed` into a `formatFixed`, means updating
  its snippet.
