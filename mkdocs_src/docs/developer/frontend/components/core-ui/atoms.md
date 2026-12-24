# ⚛️ UI Atoms

Small, standalone UI primitives, input helpers and display blocks, in `lib/components/ui/` and its
`input/`, `date/` and `display/` subfolders.

---

## 🌓 ThemeToggle

A **light/dark toggle** in the header (and on the login page).

- Shows 🌙 in light mode and ☀️ in dark mode; a click switches to the other theme
- Writes the device preference through `applyTheme()` (`lib/stores/app/themeStore.ts`,
  `localStorage` key `librefolio-theme`); while the stored preference is *auto*, the icon follows
  the operating system
- The three-way choice — light, dark, auto — saved in the user settings lives in the
  [Preferences tab](../features/settings/index.md); at login the saved theme is applied

**Used by**: `Header.svelte`, the login page.

---

## 🙈 PrivacyToggle {: #privacytoggle }

The header's **eye button** that hides or shows every monetary amount (`ui/PrivacyToggle.svelte`).

- Flips the device-local flag of `lib/stores/app/privacyStore.svelte.ts` (`isPrivacyEnabled()`,
  `togglePrivacy()`); `aria-pressed` reflects it, test id `privacy-toggle`
- It sits in the header, not in Settings, because the need is contextual: someone walks up to the
  screen

How the flag reaches the formatters is in [Privacy masking](../../state/app-state/privacy-masking.md#privacy-masking).

**Used by**: `Header.svelte`.

---

## 📖 DocsLink

A **help icon that opens a documentation page** (`ui/DocsLink.svelte`).

- `path` (required) is relative to the docs root; the link opens `/mkdocs/{lang}/{path}` in a new
  tab, in the current UI language (no prefix for English)
- `localizedFallbackPath` replaces `path` in the other languages, for pages that exist only in
  English
- `icon`: `help` (default) or `book`; `label` is the tooltip and the accessible name, `math` renders
  LaTeX in it; `labelDisplay`: `hidden` (default), `responsive` or `visible`
- Literal `path` values are checked by `./dev.py mkdocs check-links` (`scripts/docs_links.py`)

**Used by**: metric cards (`RiskMetricCard`, `KpiSection`), the risk levels, the chart signals
section, the Tools hub, the asset detail page.

---

## 🌊 AnimatedBackground

**Animated chart-like background** for the login and error pages.

- Three wave layers and an SVG with three chart lines, animated with CSS
- Theme-aware colours (adapts to light/dark mode)
- Fixed behind the page (`z-index: -10`)

**Used by**: `routes/+page.svelte` (login, behind `LoginCard`/`RegisterCard`), `routes/+error.svelte`, the instance
pages shown while a restore waits or after one was interrupted (`InstanceAwaitingRestorePage`,
`InstanceRestoreInterruptedPage`).

---

## 📋 OrderableList

A **drag-and-drop reorderable list** (`ui/OrderableList.svelte`).

- HTML5 drag and drop on desktop, with a grip handle and a green left border on the drop target
- Up/down arrow buttons below the `md` breakpoint
- Items rendered by a caller snippet; `keyFn` gives each a stable key
- Optional equal-width responsive grid and per-item warning tone
- Reports the new order through `onReorder(items)`

**Used by**: DataTable column reorder (in `ColumnVisibilityToggle`), `FxProviderSelect`,
`ChartSignalsSection`, `ImportWizardModal` (and its duplicates step), `AssetEnrichersModal`, the PAC planner steps.

---

## 🔑 PasswordInput {: #passwordinput }

*Located in `lib/components/ui/input/`*

A **password field with visibility toggle** (eye icon).

- Toggle between `type="password"` and `type="text"`
- `neverSaved`: for a secret that must not be stored by a password manager. It forces
  `autocomplete="off"`, renders the field as `type="text"` with the `lf-masked` class while hidden,
  and exposes `data-masked` (`true`/`false`)
- The eye is a standard `Button` (`display="icon"`, Eye / EyeOff from lucide-svelte) that never
  submits the form and is disabled with the field
- The eye button is named after what a press does: its `label` is `$_('auth.showPassword')` while
  the field is masked, `$_('auth.hidePassword')` while it shows the text
- It is in the tab order, and has no `aria-pressed` on purpose: a toggle whose name changes must
  not also report a pressed state (WAI-ARIA APG, Button pattern)
- `autocomplete` (`current-password` by default, or `new-password`, `off`, `on`), `id` and `name`
  are passed to the input: password managers rely on them — see the
  [password-manager contract](../features/auth/passwords.md#password-manager-contract)

**Used by**: [LoginCard, RegisterCard](../features/auth/index.md), `SetupCard`, `ResetPasswordCard`, `PasswordChangeModal`,
`BackupDownloadCard`, the restore flow (`RestoreFlowSteps`, `RestoreReportModal`), `PluginSettingsForm`.

---

## 💪 PasswordStrength {: #passwordstrength }

*Located in `lib/components/ui/input/`*

A **password strength indicator** powered by `@zxcvbn-ts/core`.

- Strength bar with a label, from score 0 (very weak) to 4 (very strong), in three colours: danger,
  warning, success
- With `showRules` (default), a checklist of the
  [password rules](../../../architecture/security/passwords.md#password-rules) the server publishes
  (`GET /system/instance`), or of the rules a caller passes in `rules`, such as a secure backup's
- Until the server answers, or if it sends none, the checklist uses the five built-in rules
  (`DEFAULT_PASSWORD_RULES`, `lib/features/auth/passwordRules.ts`)
- Its bindable `valid` tells a form whether they all hold
- Hidden while the password is empty

Details: [PasswordStrength](../features/auth/passwords.md#passwordstrength).

**Used by**: [RegisterCard](../features/auth/index.md) (below password field), `SetupCard`, `ResetPasswordCard`,
`PasswordChangeModal`, `BackupDownloadCard` (a secure backup's password, with `rules`).

---

## 🔢 ExactDecimalInput {: #exactdecimalinput }

*Located in `lib/components/ui/input/`*

A **decimal text field that never goes through a JavaScript number**.

### ⌨️ Typing and committing

- `type="text"` with `inputmode="decimal"`: `,` and `.` both work as the decimal separator, and
  characters that can never belong to a number are filtered out while typing
- A text without an exponent filters as usual: a lone typed `e` is dropped, `EUR 12,34` gives
  `12,34`
- `value` (bindable string) is the field text; on blur or Enter a valid value is rewritten in
  canonical form (`.` separator, trailing zeros trimmed), then `oncommit` fires
- An invalid value stays as typed: never cut, never coerced on blur

### 🔬 Scientific notation

A number pasted in scientific notation is read exactly, never stripped of its `e`
(`filterDecimalInput`, and `normalizeDecimalInput` for every field that reads through it, in
`lib/utils/core/parseDecimalInput.ts`).

- A text that is wholly such a number, with `.` or `,` as its decimal mark, is expanded to a plain
  decimal when its exponent is within ±100 (`MAX_DECIMAL_EXPONENT`, the backend's bound): `1e-8` →
  `0.00000001`, `1,5E+3` → `1500`. The usual checks then apply to the result.
- Any other text holding an exponent — past ±100 (`3E+150`), or not wholly a number (`1e5x`,
  `1.234,5e2`) — stays as typed, invalid.
- Under it, a `<p>` after the field: `data-testid="<testid>-exponent-error"`, `data-max` 100, and
  `common.decimalExponentOutOfRange` (*Write the number out in full…*).

### ✅ Validation

- Validation is exact: digit budget (`maxIntegerDigits`, `maxFractionDigits`, default 12 each),
  `min`/`max`, `required`, `allowNegative`.
- `maxFractionDigits={NO_DECIMAL_CAP}` (`lib/utils/core/parseDecimalInput.ts`) puts no limit on the decimal places: a
  value field that keeps every decimal within 15 significant digits passes it, and limits those digits instead
  ([ExactQuantityInput](#exactquantityinput)).
- `min`/`max` are strings, compared as exact decimals with the value stripped of the zeros the
  budget does not count. They are compared only once the digits fit the budget: a longer value is
  invalid anyway, and comparing the text would build a BigInt of every pasted digit, zeros included.
- `onvaliditychange` reports `{normalized, empty, syntaxValid, requiredValid, digitsValid,
  rangeValid, valid}`, and `externalInvalid` lets the parent mark it invalid.

**Digit counts.** The digits are counted as the backend counts them (`digit_counts` in
`backend/app/services/financial_math/significant_digits.py`): leading integer zeros and trailing
fraction zeros are not digits of the value. `decimalDigitCounts(value)`
(`lib/utils/core/parseDecimalInput.ts`) gives these counts for a canonical decimal, with the value
without those zeros (`stripped`).

!!! example "What counts as a digit"

    `0.10000000000` has one decimal, `5.0` none and `007` one integer digit. So `0.10000000000` is
    valid at `maxFractionDigits={10}`, `5.0` at `maxFractionDigits={0}` (the PAC priority fields; a
    blur commits it as `5`) and `0000000000001.5` at the default 12 integer digits.

### 💬 The message for too many decimals

A fraction longer than `maxFractionDigits`, its trailing zeros not counted, is flagged
(`digitsValid: false`, `aria-invalid`, red border) and also said under the field:

- a `<p>` rendered right after the `<input>`, as its sibling, with
  `data-testid="<testid>-digits-error"` (when `testid` is set) and `data-max` set to the budget
- its text follows the budget (`common.decimalPlacesExceeded`, an ICU plural): *Whole numbers only*
  for `maxFractionDigits={0}`, as in the PAC priority fields, *At most 1 decimal place* for 1,
  *At most N decimal places* above
- it is withdrawn as soon as the value is back within the budget; with `NO_DECIMAL_CAP` it never shows

Too many integer digits and the other limits are flagged without a message. The field has no
`maxlength`: with one, the browser would silently cut a longer paste down to a number that looks
valid.

### ↕️ Arrow keys

- ↑/↓ step by `step` in exact decimal arithmetic, clamped to the bounds (to 0 without
  `allowNegative`); `accelerateOnHold` (default `false`) climbs by powers of ten while the key is
  held.
- A value whose text fits the budget steps from that text, its typed places kept (`1.50` → `2.50`
  at step 1).
- A value whose text is longer, within the budget only because the zeros it starts or ends with are
  not counted, steps from the value without them, so no BigInt is as long as the text (`5.`
  followed by 40 000 zeros, ↑ at step 1 → `6`).
- A value past the digit budget, or a text kept for its exponent, is not stepped.

### 🐢 Long pastes

The checks stay linear on a long paste. The regular expressions of `normalizeDecimalInput` and
`formatDecimalForDisplay` (`lib/utils/core/formatDecimal.ts`) and its trailing-zero strip avoid
backtracking patterns, which would take seconds on a 40 000-character text, in the paster's own
tab. `decimalDigitCounts` drops its zeros with two loops, never a `/0+$/`, for the same reason.

**Used by**: the PAC planner steps and cells (targets, limits, routing, fees, liquidity, prices, FX, manual accounts),
`ExactQuantityInput`, a broker's operating profile (`BrokerOperatingProfileBox`).


---

## 📦 ExactQuantityInput {: #exactquantityinput }

*Located in `lib/components/ui/input/`*

`ExactDecimalInput` for **quantities**, with a controlled value.

- `value` is always the normalized draft (`.` separator), while the text the user types stays in a
  private buffer: a parent echoing the value back never rewrites `1,20` into `1.20` mid-typing;
  `resetKey` forces the buffer to reload
- A new value from the parent is shown in canonical form (`formatDecimalForDisplay`: `.`
  separator, trailing zeros trimmed) when its digits fit the budget, counted as `ExactDecimalInput`
  counts them: `0.10000000000` at `maxFractionDigits={10}` is shown `0.1`
- A value past the budget is shown as given, and refused: formatting would cut it to fit
- `signRule`: `positive`, `negative`, `nonzero`, `zero` or `any` (default) — a sign that breaks the
  rule makes the value invalid and the border red, a matching one turns it green
- `maxSignificantDigits`: past that many significant digits (`exceedsSignificantDigits`) the value is invalid
  (`digitsValid` and `valid` false). The field shows no message of its own for it: the parent writes one
- `accelerateOnHold` defaults to `true`
- `testid` is passed to the inner field, so the message under it is `<testid>-digits-error`

**Used by**: the quantity field of the transaction form (`TxFormSingleSection`, `TxFormPairSection`, in
`TransactionFormModal`; `tx-form-quantity`). It passes `maxIntegerDigits={15}` (the backend's limit for a quantity),
`maxFractionDigits={NO_DECIMAL_CAP}` and `maxSignificantDigits={REAL_SIGNIFICANT_DIGITS}` (15): every decimal place
is accepted within 15 significant digits. Past them the form shows `tx-form-quantity-significant-error`
(`transactions.errors.significantDigitsExceeded`).

!!! example "Quantities the form accepts"

    `0.000000000000000001` (one significant digit) and `1234.56789012345` (15) are accepted;
    `1234.567890123456` (16) is refused, and stays as typed.

---

## ⏱️ CompactDurationBadge {: #compactdurationbadge }

*Located in `lib/components/ui/date/`*

A **"Custom" duration chip** that turns into an inline editor.

- Shows `customLabel` while inactive and `{amount}{unit}` when `active`; a click opens a small
  number field plus a unit `SimpleSelect` fed by `options` (units among days, weeks, months,
  years)
- Every valid draft — within `min`/`max` and accepted by `isAllowed(amount, unit)` — is applied at
  once (`amount`, `unit` are bindable, `onapply` fires); a click outside or Escape closes the editor

**Used by**: the custom window of `DateRangePicker`, the calendar-return window of the asset
detail page.

---

## 📊 Display blocks {: #display-blocks }

*Located in `lib/components/ui/display/`* — generic presentation blocks, kept out of `dashboard/`
and `risk/` so any panel can reuse them.

| Component | What it draws | Used by |
|---|---|---|
| `KpiMetricBar` | Label, value and a horizontal bar (`barPct`, clamped to 0–100, non-finite → 0), with an optional caret `marker`; `numericValue` + `formatValue` animate the value | `KpiSection` |
| `KpiDivergingFlowBar` | A bar growing left or right of a centre line: two magnitudes (`depositPct`, `withdrawPct`) or one signed value (`signedPct`); `layout` `stacked`, `inline` or `responsive` (inline while its own box is at least `inlineFromWidth` wide, name and value above the bar below that) | `KpiSection`, risk L2 |
| `RiskMetricCard` | One risk metric: plain-language `label` with its `technicalName`, animated value, `caption`, `sentiment` accent, `docsPath` ⓘ link, optional `submetrics`/`sparkline`; the number scales with the card (container queries) and the value line keeps its place while `loading` | risk levels L1–L2 |
| `RiskCardGrid` | The layout of risk cards: `auto-fit` columns of at least `minWidth` (default `16rem`), no breakpoints, rows always full (the column count drops to a divisor of the card count) | risk levels L1–L2 |
| `CurrencyAmount` | One money amount through `formatCurrencyAmountHtml`, rendered in runes mode so a legacy parent follows the privacy toggle — see [legacy components](../../state/app-state/privacy-masking.md#privacy-legacy-freeze) | `BrokerCard`, `GapFixStep`, the portfolio overview and allocation panels |
| `TrendFigure` | A change drawn with an arrow, so its figure has no sign: an arrow or a sign, never both. The arrow (▲▼, or `icons`) is hidden from screen readers, which get the direction in words after the figure, nothing at zero; `data-direction` is `up`, `down` or `flat` | `AssetCard`, `FxCard`, `AssetPriceSummary`, `FxPriceSummary`, `ProfileMapBars` |
| `BrokerBadge` | Inline broker name with its icon fallback chain | Lots views, import wizard, transaction modals |
| `CompactCashCell` (in `lib/features/transactions/form/`, not in `ui/display/`) | Compact `{amount, currency}` editor for table cells, with a sign hint | `TransactionFormModal`, WAC preview |
