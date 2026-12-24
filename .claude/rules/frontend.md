---
paths:
  - "frontend/**"
---

# Frontend Reference

## Structure

```text
frontend/
├── src/
│   ├── routes/(app)/          # Auth-protected pages
│   │   ├── dashboard/         # Dashboard (placeholder)
│   │   ├── brokers/           # List + [id] detail
│   │   ├── fx/                # Dual-view list + [pair] detail
│   │   ├── assets/            # Dual-view list + [id] detail
│   │   ├── transactions/      # Placeholder (Phase 7)
│   │   ├── files/             # File management
│   │   └── settings/          # User & global settings
│   ├── lib/
│   │   ├── features/signals/   # Signal Library (10 signals)
│   │   ├── components/        # Reusable components
│   │   │   ├── ui/            # Base (select/, input/, media/, modals, banners, data-editor/)
│   │   │   ├── charts/        # ECharts (LineChart, Candlestick, ChartSettings, etc.)
│   │   │   ├── assets/        # Asset-specific (12 components)
│   │   │   ├── fx/            # FX-specific
│   │   │   ├── layout/        # Header, Sidebar, Footer, LanguageSelector
│   │   │   └── table/         # Generic DataTable
│   │   ├── stores/            # Svelte stores (14+)
│   │   ├── api/               # Zodios client + OpenAPI types
│   │   ├── utils/             # Shared utilities
│   │   └── i18n/              # Translations (EN, IT, FR, ES) — 840+ keys
│   └── app.css                # Design system (Tailwind v4 via @theme)
├── e2e/                       # Playwright E2E tests (181+)
└── build/                     # Static build (served by FastAPI)
```

## Detailed Instructions (auto-loaded by path)

| Scope | Instruction file |
|-------|-----------------|
| Signal Library | `.claude/rules/frontend-signals.md` — all signals, base class, registry, adding new signals |
| E2E Testing | `.claude/rules/frontend-testing.md` — Playwright patterns, fixtures, conventions |
| Lint & Format | skill `lint-format-frontend` — Prettier + svelte-check, config, workflow |
| Dead code | skill `lint-format-frontend` — `./dev.py lint --dead-code` (knip), unused files/exports/deps |

## Financial numbers

**Frontend or backend — the pole star** (DEC-4 of release 1.5; developer, 16/12/2026). A calculation stays in the frontend only if the user sees it change in real time while typing or choosing: form fields, a selection, column filters, a slider. If it waits for the backend's data anyway, it belongs to the backend. Every frontend exception is declared where it lives, and in the list of rule 6 of the financial-math rule. Example: the Lots table footer sums the rows the user selects or filters, so it stays in the frontend (D-MF6(b) of release 1.3); the reward group row has fixed variants, so it comes from the backend.

The frontend computes no financial quantity — cost, P&L, capital, NAV, returns, FX value, yields: it shows the fields the backend computes in `backend/app/services/financial_math/`; interactive measures (the measuring tool, what-if, the aggregates of the lots the user chooses — D-MF6(b)), the transaction form's trade amount (`txTradeAmount.ts`: one product or quotient on exact decimals, and the total of a parent with its linked charges, one sum per currency, never a route of its own) and the Rebalancer's table «Maximum acceptable cost» (`planner/acceptableCost.ts`: its cells on the preview's total and the levels' λ, and the «Custom» λ from the euros typed — developer decision of 21/11/2026, R1-F (b) of project 67, so a choice or a figure changes it at once) and the Targets step's summary row (`planner/limitSums.ts`: the limits typed, summed, a percentage on the preview's total — TL-4 of project 67; drawn only, the verdict is the backend's), the FX_CONVERSION pair's tooltip in the transaction form and the bulk editor (`fx/fxConversionHelper.ts`: the implied rate from the two amounts typed and its spread from the market rate already on the page, «—» without one, exact on the amounts' decimal text — DEC-4 of release 1.5, DF-8h-8; the import's preview reads the rate its parse computed, `pair_rates`, until the user changes a leg's amount), the split of an imported row into a trade and its charges (`transactions/import/splitRowCharges.ts`, beside `txTradeAmount.ts`: the trade leg is the row's amount less the charges typed), the value proposed for «Create event» from a dividend or an interest (`transactions/events/eventValue.ts`: the income ÷ the quantity held at the start of the day × the quote base, both sent by the backend, so the field fills as the window opens — developer decision of 15/12/2026, PF-E1), and the charts' change from a base (`utils/core/changePct.ts`: the series on screen, re-read when the view, the zoom or the ruler changes), and the weights of a distribution while typed (`utils/core/distributionWeights.ts`: a percentage as its share, the total and the 100 % check — F-2), and the charts' flows by bucket (`components/charts/timeSeriesAggregation.ts`, `aggregateSumSeries`: the income, costs and deposits of the days grouped into a week, a month or a year, at the resolution the zoom and the width choose — FS-E8), and the value of a position on the Rebalancer's Assets step (`planner/positionValue.ts`: quantity × price ÷ quote base in the price's currency, while the user types either — D3 of project 67), and the moving risk/return chart's drawing between two published instants (`components/charts/scatterTrajectory.ts`): position, size, error bars and line slope are mixed for the animation only; every written figure is that of a published instant (release 1.5, Trajectory, E8), and the colour scale of a planner plan's margin (`planner/marginScale.ts`: the margin against the base of the targets × 0,00025, drawing only, PN-R2B of release 1.5) are the only exceptions, and each must be declared where it lives. The line, in one sentence (DEC-4 of release 1.5): a calculation stays in the frontend only if the user sees it change in real time as they type or choose; if it waits for the backend's data anyway, it belongs to the backend.

## Design System

- **The design system — read it before building or changing any UI**: the two themes («Stone and Sage» in light, «Slate and Sage» in dark), every colour role with its value in both themes and when to use it, the shared colour folder `lib/theme/` (components take colours from it, never define them) and all the colour rules: skill `design-system` (`.claude/skills/design-system/SKILL.md`)
- **Tailwind CSS 4**: config via `@theme {}` in `app.css` (no TS config file); the colour roles live in `lib/theme/tokens.css`, which `app.css` imports
- **Colours are roles**: new and migrated code writes only the role utilities (`bg-lf-card`, `text-lf-muted`, `border-lf-input`…), never a palette class (`bg-white`, `text-gray-500`, `dark:bg-slate-800`) or a hand-written colour (`#1a4031`, `rgba(…)`, `white`). Every role, its value in both themes and when to use it: skill `design-system` and its `palette.md`, the one list (not repeated here, so it cannot age)
- **Dark theme**: a role changes value under `html.dark` — never write `dark:` on a role utility. A component not migrated yet keeps its look from the frozen legacy remap of `app.css` (P1); migrate an element whole, never mixing roles and palette classes on it
- **Gates**: `src/themeRoles.gate.test.ts` (a ratchet: legacy classes and colour literals per file only go down; role grammar) and `src/themeTokens.gate.test.ts` (both themes, contrast pairs). A file split is declared in the same commit: `node frontend/scripts/theme/theme-roles.mjs --split OLD:NEW1,NEW2`. How to migrate, the class → role table and the merge rule of the baseline: skill `theme-roles` (`.claude/skills/theme-roles/SKILL.md`)
- **Font**: `'LF Flags', 'LF Emoji', Inter, system-ui, sans-serif` (`html`, `@theme --font-sans`; `--font-mono` also starts with both)
- **Flags and emoji**: `'LF Flags'` draws only the flags (`unicode-range: U+1F1E6-1F1FF`), `'LF Emoji'` the other emoji (its range holds no text sign: no digit, `#`, `*`, ©®™, arrow or geometric shape); both in `static/lf-flags.css`, linked by `app.html` and `offline.html`. Apple's flags and emoji on Apple devices; elsewhere the self-hosted Noto flags subset and one file with only the emoji the app and the guide write (`scripts/update_js_cache.py`). Never name an emoji font in a `font-family`: emoji fonts also draw digits, `#` and `*`. A component with its own stack starts it with `'LF Flags', 'LF Emoji'` or wraps the flag in `.emoji-flag`. Gate: `src/flagFont.gate.test.ts`; ECharts text gets `'LF Flags'` only
- **Icons**: lucide-svelte; in an HTML string, `iconSvg` with the `lucide-static` file, never a hand-written SVG

## Stores (`lib/stores/`)

| Store | File | Pattern | Role |
|-------|------|---------|------|
| `TimeSeriesStore<T>` | `.ts` | Generic class | Client-side time-series cache with `Map<string,T>`, gap-detection for delta-fetching, idempotent merge |
| `fxStoreRegistry` | `.ts` (in `lib/features/fx/`, not `lib/stores/`) | Registry | `pairKey → TimeSeriesStore<FxDataPoint>` map |
| `chartSettingsStore` | `.svelte.ts` | Svelte 5 runes | 2-level: global + per-pair overrides. Session-lifetime only |
| `themeStore` | `.ts` | Functions + localStorage | Dark/light/auto. Key: `librefolio-theme` |
| `countryStore`, `sectorStore`, `currencyStore` | `.ts` | Writable | Backend data caches |
| `currencyGraphStore` | `.ts` | Writable | Currency conversion graph for triangulation |
| `toastStore` | `.svelte.ts` | Svelte 5 runes | Toast notifications with auto-dismiss |
| `notify` | `.svelte.ts` | Svelte 5 runes | One notification, two halves: event ring buffer (machine) + optional toast (human) |
| `auth`, `settings`, `language`, `globalSettings` | `.ts` | Writable | Global app state |

**Pattern**: `.svelte.ts` = Svelte 5 runes; `.ts` = Svelte 4 writable or plain class.

## Privacy masking

Privacy hides the **number**, never the currency or the sign (`€•••`, `-••• CHF`); an absent `—`
stays `—`. Render money only through `lib/utils/currency/currencyFormat.ts` with an explicit
`sensitivity` (`personal` = wealth; `public` = prices, WAC, rates, percentages) or the primitives
in `lib/utils/privacy/maskable.ts`; mask held quantities with `maskableQuantity()` **at the call
site** (positions and lots masked, transactions visible).

- A **legacy** (non-runes) component that calls a formatter inside its template freezes that
  output at mount: the call compiles into `$.untrack`, so the privacy flag is never tracked.
  Render through `ui/display/CurrencyAmount.svelte` instead.
- ECharts formatters run outside effect tracking: the render `$effect` must read
  `isPrivacyEnabled()`, or the chart keeps the state it was drawn with.
- The gate `utils/privacy/moneyRenderSites.test.ts` sees only source lines with a currency
  token: axes without one, a `public` marking and legacy freezing need their own tests (a
  component test that toggles privacy in place, both ways).

## Telling the user (and the machine) that something happened

Use `notify()` from `$lib/stores/app/notify.svelte.ts`. It always records a
structured event; it raises a toast only when one is owed.

```ts
notify({
    name: 'tx.import.committed',          // stable, NEVER translated
    detail: {imported: 47, skipped: 3},   // structured
    toast: {variant: 'success', message: $t('tx.import.done', {n: 47})},  // optional
});
```

The toast and the event are **not alternative channels** — they are the human
half and the machine half of one notification. `toast` is a *field*, not another
call. The message stays free-form HTML (AI Export puts the prompt size in it);
the structured payload lives in `detail`, which is what tests read, because the
toast text is translated into four languages.

### When a toast is owed

A toast is owed when the outcome is **not already visible**, or is
**irreversible**, or is **partial**. Everything else is a silent event.

| # | case | toast | example |
|---|------|-------|---------|
| 1 | outcome already visible in the current view | ✗ | inline cell save — the value changes under the user's eyes; a deleted row disappears |
| 2 | outcome invisible | ✓ | copy to clipboard, file download, background sync started, a save that does not change the current view |
| 3 | irreversible or costly | ✓ with the count | bulk delete, asset merge, committed import — "47 imported, 3 skipped" |
| 4 | partial / degraded | ✓ always | 10 assets synced, 2 failed. Silence here would be a lie |
| 5 | error | ✓ always | already the practice: 45 of the 98 existing call sites |
| 6 | internal transition | ✗ | cache invalidated, store reloaded, wizard step, debounce fired |

### Publish state, do not print it

Every container that reloads publishes `data-busy` (`'true'`/`'false'`) plus
`aria-busy` on its root. It is the one signal for "all load waves are in" — the
assets and fx pages load rows first and prices second, and only `data-busy`
knows about both. A console line cannot do this job: it is an edge, so a reader
that arrives late has already missed it, and `debug` is compiled out of a
production build.

Naming: `area.thing.past-tense` — `asset.saved`, `fx.rates.synced`,
`tx.import.committed`.

### API errors in the console

The API client writes every unexpected API failure to the browser console, in production too (lot H-60):
`lib/api/apiErrorConsole.ts`, called by the Axios response interceptor and by the `zod-validation` plugin of
`lib/api/zodios-client.ts`. One line: `console.error('[API]', '<status> <METHOD> <path>', {code, reason_code,
component_id, request_id, error_type})`, `network` for a call nothing answered, `schema` for an answer that breaks its
schema (with the issues' paths). How much follows the instance, `client_log_level` of `/system/instance` (the backend's
`LOG_LEVEL`): `error` writes server errors, network failures and schema mismatches; `debug` writes every 4xx too. A
canceled request is not a failure.

- **In a `catch`**, write through `logLocalError(message, error, level?)` (`lib/api/apiErrorConsole.ts`): silent for an API
  error, one line for a local one. Gate: `src/consoleErrors.gate.test.ts`.
- **Do not add a `console.*` of your own for an API error**, and never print an error object whole: an Axios error
  holds the request's body and configuration, a `ZodiosError` message embeds the whole answer it refused.
- **Never print** a request body, a header (the `X-Request-Id` aside), a token, a password, a query string, the text of
  a `detail`, the `input` a 422 can repeat.
- **To show the id to the user**, in a generic error message: `withRequestId(t, message, error)`
  (`lib/api/requestIdMessage.ts`, H-60r). The message stays whole and the code follows it, «… (code: <id>)»
  (`common.errorWithRequestId`), only for a 5xx carrying a LibreFolio id: the failure whose id the server log always
  holds. Pass the caught error as it is (a wrapper is followed through `originalError` or `cause`); never build that
  text by hand, never instead of a message that tells the user what to do.
- A console line is for the human who investigates; it is never the signal a test or a component reads («Publish
  state, do not print it»).

## Help for a check: guide or support (FB-27)

A check or state that tells the user something is wrong ends in one of two kinds of help, and the choice is data, never
a component's guess. `lib/features/instance/checkGuides.json` gives every check an entry: `guide` (the administrator
solves it alone → the section of the administrator's guide, a `DocsLink`) or `support` (whoever hosts the instance
solves it → «Contact support»). A limit that applies to a self-hosted instance too (`backup.upload_limit`,
`backup.restore_limit`) is a `guide`. `CheckHelp.svelte` renders the choice; a new check needs its entry, and the table
test fails without it.

- **Support goes through `lib/features/support/supportChannel.ts`** (`supportChannel`, `reportHref`): the instance's
  `LIBREFOLIO_SUPPORT_URL`, a `mailto:` or an http(s) page, with a report as the subject and body (`title` and `body`
  in the query of a page). The report of a check is `buildCheckReport` (`features/instance/checkSupportReport.ts`):
  the code, the severity, the instance's address, the version and the date; never a personal datum, a secret or the
  check's details.
- **The page of an interrupted restore splits by who can act**: the recovery is a command on the server, so on a self-hosted
  instance (`selfHostedConfirmed()`) it links the recovery guide, on a managed one only the support (or the line below).
- **No address → no link and no GitHub issue** (a public issue would publish the instance's address): a line tells the
  user to contact whoever provides the service. A check that passed has no support control.

## Buttons (`lib/components/ui/button/`)

Every button is the standard `Button` (project 85): a tap runs the action at its release; a long press, a resting
mouse and Tab show its name, never the action. The full contract is the header comment of `Button.svelte`; the
explained version, with examples, is the developer page `components/core-ui/buttons/` (`index.md` and its sub-pages) of the MkDocs site.

- **`label` is mandatory**, from an i18n key: the name for everyone (`aria-label` whenever the word in view is not it)
  and the tooltip's text. The name shows only when the word is out of view
- **`display`**: `text`, `icon-text` (the default with an `icon`), `icon`, `auto`. `auto` measures nothing: the word
  hides by the rule the place already has, `hideWord={!showActionLabels}` of `PageToolbar` or `hideWordBelow`
  (`sm`…`xl` a breakpoint, `@xs`…`@4xl` a container)
- **Off**: `reason` (with `reasonCode`, published as `data-disabled-reason` for the tests) → `aria-disabled`, still
  reachable, the reason at the first tap, click or focus. `disabled` alone → native `disabled`, except an icon, which
  stays reachable for its name. `busy` (with `busyLabel`) → `aria-busy`, the spinner, clicks stopped, the focus kept
- **Kinds**: `pressed` a toggle (`aria-pressed`); `menu` with `bind:open` a menu button; `expanded` a disclosure (never
  with `menu`); `href` an `<a>` with the same look; `help` an explanation under the name (`math` for `$…$`)
- **Look**: `variant`, `size` (`xs`…`lg`), `tone`, `tint` and the shape options (`compact`, `dense`, `inline`, `pill`,
  `segment`, `dashed`, `truncate` or `wrap`, never both, and `spread`: a button as wide as its row, the ▾ at the right
  edge): what each one is and which roles it draws, skill `design-system`, «Buttons»
- **Content**: `leading` (a logo, a flag, a status icon, a category's colour swatch), `children` (a rich word: `label`
  stays the accessible name), `badge`
- **`class` takes size and position only** (`w-full`, `ml-auto`), never a colour: the gate refuses a colour role there.
  Every `data-*` (the `data-testid` first) lands on the `<button>` itself
- **`CloseButton`**: the ✕ of a dialog, a panel or a banner, named «Close» unless the caller gives a more precise name.
  **`ButtonGroup`** (`label` mandatory): `Button`s joined into segments, toggles with `aria-pressed`, not radios
- **Where a component cannot reach** (a button written as HTML in a table cell, an `<a>` that looks like a button):
  `buttonClasses({…})` for the look and `use:pressable={{label, …}}` for the behaviour. An element that writes `lf-btn`
  by hand also carries `relative`: the 40 px finger target (`button.css`) is an absolute `::after`, and without it, on a
  phone, it covers the whole container
- **A choice is not a button**: an entry of a list → `role="option"` in a `listbox` (`aria-multiselectable` for ticks),
  `aria-selected`; a category or view switcher → `role="tab"` in a `tablist`; a set of exclusive values →
  `role="radio"` in a named `radiogroup`. The role is written literally on the element
- **Rest props win**: an `aria-*` passed to a `Button` lands after its own, so it replaces it. Never pass one as
  `undefined` (`aria-expanded={cond ? x : undefined}` wipes the value `expanded` sets): pass a defined value
- **A guide anchor on a `Button`**: `bind:element={el}` and `$effect(() => { if (el) return guideAnchors.register('id',
  el); })`, on the element that carries the step's test
  id. There is no `guide` prop: `ui/` never imports from `features/onboarding`
- **Tests**: a button is found by its accessible name from the i18n key, never by a `title` (it has none);
  `aria-busy`, `aria-disabled` and `data-disabled-reason` say why it is off. The `toBeDisabled` of `$test/component`
  counts `aria-disabled`, as Playwright's does
- **The gate** `src/button.gate.test.ts`, over `src/button.baseline.tsv`: per file, the hand-written `<button>`s only go
  down (a file absent counts 0), so a new one fails. A `<button>` with a role of its own (`option`, `tab`, `menuitem`,
  `switch`, `checkbox`…) does not count; the lasting exceptions are `EXCEPTIONS` in
  `frontend/scripts/button/button-ratchet.mjs`, each with its reason. `node frontend/scripts/button/button-ratchet.mjs
  --check` gives the verdict; `--update` tightens the baseline to what dropped (never widens it); `--move OLD NEW`
  carries a moved or split file; `--accept FILE --reason R` only with the release coordinator's OK

### Help beside a text (R1–R5)

- **R1, a text that explains** → `ExplainLabel` (`ui/feedback/`): the text itself opens the explanation (a resting
  mouse, a click, a tap; a long press opens `guideHref`), with a dotted line under it. Never in a table head: there a
  column's `headerTooltip` does it
- **R2, a text that is already a button** → its `help` (`Button`, or `pressable`): a long press or a rest shows it
- **R3, a field's `<label for>`** stays a label (its click leads into the field): the ⓘ beside it stays a `Tooltip`
  named `common.aboutLabel` («About {label}»), the icon `aria-hidden`
- **R4, a sign without words** (an icon, «12↓») gets a short name: `name` of `ExplainLabel`, `label` of `Tooltip`
  (`common.note`, `common.warning`, `common.error`); the help is its description, never its name
- **R5, no help for the mouse alone**: every tooltip opens by tap and keyboard too, through R1 or R2
- A hand-built help (`Tooltip interactiveChild`) describes itself with `use:describedBy={help}`
  (`ui/feedback/describedBy.ts`); never the whole help as `aria-label`

## Custom components

**Ours first.** Before writing a component, look for one that already does the job: the table below, then
`lib/components/ui/` and the feature folders (`lib/features/<feature>/`), then the developer manual
(`mkdocs_src/docs/developer/frontend/components/`). A pattern the app already has is reused or extended, never written
a second time. Paths under `lib/components/` unless said.

**When none fits, the new one is modular:** small, one job, reusable outside the page that asked for it; its parts
apart (the markup, the pure logic in a `.ts` beside it with its tests, the texts in i18n). A component that grows a
second job is split.

**Libraries and browser before hand code.** Reach first for a library we already ship (ECharts, lucide-svelte,
DOMPurify, marked, KaTeX, Zod…) and for what the browser does on its own (`:user-invalid` for a field, container
queries, `toSorted`…), then write code by hand. **A browser feature that replaces a shared component's hand-written
code** (`<dialog>`, `popover`, anchor positioning…) goes only inside that component (`ModalBase`, `Tooltip`,
`ContextMenu`, the selects), with the same look, never bare in a page because «it is standard»: kept in one place, the
look stays the same everywhere when it changes (the developer, 16/12/2026). Which feature fits, how far it is
supported (every recent browser: *Widely available* freely, newer ones as progressive enhancement without polyfills)
and what of ours wins over a guide: skill `modern-web-guidance`.

| Component | Use it for | Where |
|-----------|------------|-------|
| `Button`, `CloseButton`, `ButtonGroup` | every button, the ✕, a group of toggles («Buttons» above) | `ui/button/` |
| `Tooltip` | a help on an icon or a wrapped element: rest, tap, keyboard; `label` names an icon trigger | `ui/feedback/` |
| `ExplainLabel` | a text that explains itself (R1) | `ui/feedback/` |
| `HelpTip` | the planner's ⓘ beside a field's `<label for>` (R3) or a sign without words (R4) | `features/tools/pac-allocator/planner/shared/` |
| `InfoBanner` | an inline notice inside the content (not a toast) | `ui/feedback/` |
| `DataQualityBanner` | data-quality issues (`DataQualityIssue`), grouped (dashboard) or flat (detail pages) | `ui/feedback/` |
| `LoadingSpinner` | a loading state | `ui/feedback/` |
| `ProgressBar` | a progress bar: a value, or a moving segment while it is unknown (native `<progress>`) | `ui/feedback/` |
| `DataTable` | every table: sort, filter, pin, selection, row menu, long press | `table/` |
| `DataTableToolbar` | a table's selection bar and bulk actions | `table/` |
| `PageToolbar` | a page's toolbar: filters, summary, actions, tabs, its responsive tiers (`showActionLabels`) | `ui/toolbar/` |
| `ViewModeToggle` | grid/list, or any set of view modes | `ui/` |
| `ModalBase` | the frame of every dialog: backdrop, Escape one layer at a time, the raised card | `ui/modals/` |
| `ConfirmModal` | a confirmation | `ui/modals/` |
| `SyncModalBase`, `PageSyncModal` | a sync dialog: range, progress, results, retry | `ui/modals/` |
| `ContextMenu` | a row's menu (right click, long press), a blocked item with its reason | `ui/` |
| `SimpleSelect`, `SearchSelect`, `TreeSelect`, `CheckMenu` | a choice: plain, searchable, hierarchical, several ticks | `ui/select/` |
| `AssetPickerPanel`, `FxProviderSelect`, `CurrencySearchSelect`, `CountrySearchSelect`, `SectorSearchSelect`, `BrokerSearchSelect`, `UserSearchSelect` | choosing one of the app's own things; an asset with `AssetPickerPanel` (`mode="single"` for one, `mode="multi"` for several) | `ui/select/` |
| `Switch`, `TagInput`, `ExactDecimalInput`, `PasswordInput` | an on/off, a list of tags, an exact decimal, a password | `ui/input/` |
| `DateRangePicker`, `SingleDatePicker` | a period, a day | `ui/date/` |
| `CurrencyAmount` | a money amount in a legacy component (privacy, «Privacy masking») | `ui/display/` |
| `KpiMetricBar` | a labelled bar for one metric | `ui/display/` |
| `EntityCardFooter` | the foot of an asset or FX card: settings, sync and refresh; merge (optional) and remove. A click does not open the card. Props: `settings` (`testId?`, `onclick`), `sync` (`label`, `testId?`, `onclick`, `reasonCode`, `reason?`, `busy?`, `syncing?`), `onrefresh`, `merge?` and `remove` (`label`, `testId?`, `onclick`) | `ui/display/` |
| `DocsLink` | a link to the user guide | `ui/` |
| `DataEditor` | a table editor of dated rows (the price and rate history of an asset or an FX pair): editable cells on `DataTable`, each row's status (original, edited, deleted, appended), CSV import, a new row, the changed rows handed to the caller to save | `ui/data-editor/` |
| `PriceChartFull`, `LineChart`, `PriceChartCompact` | the detail chart (signals, measure, edit), the core line chart, a card's mini chart | `charts/` |

## i18n

- **Library**: svelte-i18n
- **Languages**: EN, IT, FR, ES (read the live key count from `./dev.py i18n audit`)
- **Generated catalogue**: `lib/i18n/{en,it,fr,es}.json`, built by `scripts/i18n_catalog.py`, ignored by git and
  read-only — never edit it (a hand edit stops the build). The npm pre-hooks, Vitest and `./dev.py front build` write it
- **Sources** (edit these, or better use the CLI): `lib/i18n/base/` (the generic vocabulary), one folder per global subsystem
  (`app`, `charts`, `dataQuality`) `lib/i18n/<subsystem>/`, each feature's own `lib/features/<feature>/i18n/` (at any depth, e.g.
  `features/transactions/import/i18n`, named after the folder that holds `i18n/`), all with their `prefixes.txt`, and each plugin's `backend/app/services/<family>/<plugin>/i18n/`
- **CLI**: `./dev.py i18n where|add|update|remove|search|tree|audit|check|build|move|split|absorb` — `add` writes to the
  source that owns the key (see skill `devpy-i18n`)

## Where to Find Things

| What | Where |
|------|-------|
| Frontend pages | `frontend/src/routes/(app)/` |
| Base UI components | `frontend/src/lib/components/ui/` |
| Chart components | `frontend/src/lib/components/charts/` |
| Signal Library | `frontend/src/lib/features/signals/` |
| Asset components | `frontend/src/lib/features/assets/` |
| Stores | `frontend/src/lib/stores/` |
| API Client (Zodios) | `frontend/src/lib/api/` |
| Translations (sources) | `frontend/src/lib/i18n/base/`, `frontend/src/lib/i18n/<subsystem>/`, `frontend/src/lib/features/<feature>/i18n/`, plugins' `i18n/` |
| E2E Tests | `frontend/e2e/` |
