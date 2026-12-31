# 📄 Frontend Pages

## 📖 Overview

Application pages and routing structure. All authenticated routes are under `(app)/`. The build is
a static SPA: SSR is off in the root `+layout.ts` (FastAPI serves the static files), and only the
login page is prerendered; the other routes, the public link pages included, are served through the
SPA fallback.

## 🗺️ Page Structure

```
frontend/src/routes/
├── +layout.svelte            # Root layout (i18n init, splash removal, <html lang>)
├── +layout.ts                # ssr = false
├── +page.svelte              # Login page (public)
├── +page.ts                  # prerender = true
├── +error.svelte             # Error page
├── invite/
│   └── +page.svelte          # Invitation link page (public, /invite#token=…)
├── reset-password/
│   └── +page.svelte          # Password-reset link page (public, /reset-password#token=…)
├── setup/
│   └── +page.svelte          # Setup link page of the initial administrator (public, /setup#token=…)
├── verify-email/
│   └── +page.svelte          # Email-verification link page (public, /verify-email#token=…)
├── confirm-email-change/
│   └── +page.svelte          # New-email confirmation link page (public, /confirm-email-change#token=…)
├── designer-lab/             # Designer Lab (debug builds only; +page.ts answers 404 in a release build)
├── button-lab/               # Button Lab (debug builds only, same rule)
├── (app)/                    # Authenticated routes
│   ├── +layout.svelte        # App shell: auth check, bootstrap/onboarding gate, sidebar, header, guide host
│   ├── +layout.ts            # ssr = false, prerender = false
│   ├── welcome/
│   │   └── +page.svelte      # Welcome setup (onboarding), shown without the app shell
│   ├── dashboard/
│   │   └── +page.svelte      # Main dashboard
│   ├── brokers/
│   │   ├── +page.svelte      # Broker list
│   │   └── [id]/
│   │       ├── +page.svelte  # Broker detail
│   │       └── +page.ts      # Load function (brokerId)
│   ├── transactions/
│   │   └── +page.svelte      # Transactions list and management
│   ├── assets/
│   │   ├── +page.svelte      # Assets list and management
│   │   └── [id]/
│   │       ├── +page.svelte  # Asset detail
│   │       └── +page.ts      # Load function (assetId; invalid id → /assets)
│   ├── fx/
│   │   ├── +page.svelte      # FX pairs list and management
│   │   └── [pair]/
│   │       ├── +page.svelte  # FX pair detail
│   │       └── +page.ts      # Load function (pair slug; invalid slug → /fx)
│   ├── tools/
│   │   ├── +page.svelte      # Tools hub (ToolsHub)
│   │   └── [tool_code]/
│   │       └── +page.svelte  # One tool (ToolHost)
│   ├── files/
│   │   └── +page.svelte      # Files management (static + BRIM tabs)
│   └── settings/
│       └── [...path]/
│           └── +page.svelte  # Settings (4 tabs + Administration group of 5)
```

The labs: [Designer Lab](../designer-lab/index.md), [Buttons](../components/core-ui/buttons/index.md).

## 🔐 Login Page (`/`)

- Public access
- **LoginCard** / **RegisterCard** / **ForgotPasswordCard** (card-style, not modals), inside
  `AuthPageFrame`
- **Register here** only while the instance accepts anyone (`registration_mode` `open`), or while it
  has no account yet (`first_account_open`: the first account can be created in any mode)
- Animated background with waves and chart lines
- Redirect to dashboard after login
- User preferences (language, theme) applied on login

## 🔗 Account Link Pages (`/invite`, `/reset-password`, `/setup`, `/verify-email`, `/confirm-email-change`)

- Public access, not prerendered: the SPA fallback serves them
- The token of the link travels in the fragment (`#token=…`) and leaves the address bar on load
- `/invite` opens **RegisterCard** in invitation mode; `/reset-password` opens
  **ResetPasswordCard**; `/setup`, the setup link of the initial administrator, opens
  **SetupCard**; a link that cannot be used shows **LinkStatusCard**
- `/invite` and `/reset-password` end on the login page, with a success message; `/setup` signs the
  administrator in and goes to `/dashboard`
- `/verify-email` opens **VerifyEmailCard** and `/confirm-email-change` opens **EmailChangeCard**
  (both in `lib/features/email/`); the token is spent only by the click of its owner
- Details: [Account Link Pages](../components/features/auth/link-pages.md#link-pages)

## 👋 Welcome (`/welcome`)

- First-run setup of the onboarding: language, base currency and avatar
- Rendered by the `(app)` layout without the app shell (no sidebar or header)
- The layout's gate sends the user here (`/welcome?returnTo=<requested path>`) while the Welcome
  flow is due or a Welcome replay is armed (`appBootstrap.resolveDestination`); afterwards the
  page continues to `returnTo`, or to `/dashboard` when the intro tour starts
- Architecture: [Onboarding Guides](../onboarding/index.md)

## 📊 Dashboard (`/dashboard`) {: #dashboard }

<div class="screenshot-container" style="margin: 0.5rem 0 1rem 0; border-radius: 8px; overflow: hidden; box-shadow: 0 4px 16px rgba(0,0,0,0.1); max-width: 700px;">
    <img class="gallery-img" data-category="dashboard" data-name="main" alt="Dashboard" style="width: 100%; display: block;">
</div>

- Portfolio view in five tabs: Overview (`KpiSection`, `GrowthChart`, `AllocationPanel`),
  Positions (`PositionsPanel`, with the FIFO `LotsAnalysisPanel`), Allocation, Risk (`RiskLevelsPanel`) and
  Transactions (`TransactionsTable`)
- Toolbar with the date range (`DateRangePicker`) and the display currency
  (`CurrencySearchSelect`)
- [DataQualityBanner](../data-quality-banner/index.md) above the tabs; its actions can open
  `FxPairAddModal` to add a missing FX pair
- **Transactions tab** — it writes through the [transactions writer](#transactions-writer). The route (`routes/(app)/dashboard/+page.svelte`) mounts
  `createTransactionsWriter({…, canWrite: () => true, lockReadOnlyRows: true})`, `PortfolioTransactionsBar`
  (`testIdPrefix="dashboard"`) and `PortfolioTransactionsWriterModals`:
    - the bar receives the brokers of the filter (`brokerIds`, from `PortfolioView`): «Import» and «Add Transaction»
      start on the only editable one, or on none; «Uploaded Reports» opens `BrokerImportFilesModal` with `brokers`,
      one `BrokerImportFilesSection` each; «View in Transactions» carries the period, the column filters and the brokers
    - the Dashboard's brokers are owned, so editable; `writer.disabledIds` (`readOnlyRowIds`) takes the checkbox off a
      row paired with a broker the user cannot edit
- **KPI row** — `KpiSection`, also mounted on the broker detail Overview:
    - it reads `PortfolioSummary`: `period_pnl` and its rows `period_unrealized_gain_loss_delta`
      (tooltip rows `period_unrealized_breakdown`, in backend order), `period_realized_gain_loss`,
      `period_income` and `period_fees_taxes` (a positive magnitude, shown negated; the tooltip
      splits `period_fees` / `period_taxes`)
    - `simple_roi_percent`, `twrr_percent`, `mwrr_cumulative_percent`, `mwrr_annualized_percent`; `net_worth`, `total_gain_loss` with `total_gain_loss_percent` (since inception), `market_value`,
      `open_cost_basis`, `cash_total` and `net_deposited_capital` (`total_deposited` / `total_withdrawn`, period only)
    - the start-of-period carets come from `period_market_value_start`, `period_book_value_start`
      and the first history point's `cash_value`; the Cash tooltip from the last history point's
      `cash_from_contributed_capital` / `cash_from_generated_returns`
    - the day-change lines read `pnl_change_1d`: the Total P&L's change from the calendar day before the valuation
      date (`date_to`, else today) to it, from the engine's daily states, never derived from `history`; null for a
      portfolio born on the valuation date
    - Card 1 shows it as «amount (share)», the share being `pnl_change_1d_vs_nav_percent`: a fraction of the day
      before's `|nav_value|`, with the change's sign, null on a zero base; its tooltip says «versus yesterday's
      portfolio value». A null change drops the line, a null share its percentage
    - Card 2 repeats none of it, and no card shows a share of the day before's total P&L: it explodes near zero
    - the timing effect reads `timing_effect_percent`, the backend's
      `mwrr_cumulative_percent − twrr_percent` (null when either is missing), shown ×100 in pp:
      `—` with no label when null, labelled neutral below 0.05 pp; its colour intensity saturates
      at 3 pp
    - each card's help icon is a `DocsLink` to `user/dashboard/kpi-cards/#card-1-period-pl`,
      `#card-2-returns` and `#card-3-net-worth`: keep these explicit anchors in every language
- **Positions tab** — `PositionsPanel`, also mounted on the broker detail Positions tab:
    - **Portfolio** / **Period** (modes `holdings` / `performance`) × Table / Map: `ExposureTable`,
      `ExposureTreemap`, `ContributionTable` with `OtherPeriodEffectsTable`, `PerformanceChart`;
      both toggles persist per user in `localStorage` (`dashboard-positions-semantic`,
      `dashboard-positions-visual`)
    - the table layouts (`dashboard-holdings-v5`, `dashboard-performance-v2`) are shared with the
      broker detail page; the Period view's Status filter is a hidden-by-default enum column of
      `ContributionTable`, not a panel toggle, and `PerformanceChart` shows an Open / Closed badge
    - `positions_contribution` is fetched apart, on demand: `PositionsPanel` asks for it the first
      time the Period view is shown; a cached copy shows at once and is refreshed when stale; a
      failed request is asked again at most three times, 2, 4 and 8 s later
      ([Lazy sections after a failure](../state/domain-state/lazy-retry.md#lazy-report-retry))
    - `ExposureTreemap`'s type and broker tooltips take their value, NAV weight, G/L and G/L % from
      `summary.holding_groups`, passed by `PositionsPanel` as `holdingGroups`: the group of the same
      `(broker_id, asset_type)`, `asset_type` null for the whole broker (G/L counts only holdings with a known value
      and G/L)
    - a group not sent reads **Value** `—` and **Unrealized P&L** `—`, and has no NAV weight row; the tiles' areas are
      ECharts' sum of their leaves
    - `PerformanceChart` computes no return: it shows the backend's fractions, all on the base of `period_pnl_percent` (the
      start value plus what entered the position in the period), rounded to 4 decimals and ×100 for display only.
      `period_pnl_percent` sits beside `period_pnl` (the bar label and the tooltip's **Period P&L** row); `period_unrealized_delta_percent`, `period_realized_gain_loss_percent`,
      `period_income_percent` and `period_fees_taxes_percent` beside the tooltip's four component rows
    - `period_fees_taxes_percent` is positive, a cost, and shown negative; a null fraction shows no return
    - the lots panel opens from the **Analyze Lots** row action (⋮) or the right-click menu of
      every view — there is no plain-click trigger — and is mirrored in `?asset=<id>`;
      `LotsAnalysisPanel` renders inline below, with a slide transition, and scrolls itself into
      view. Its `broker_ids` are the broker filter, or every owned broker with a share above 0%
    - architecture: [Lots Analysis](../components/features/lots-analysis/index.md) and the
      [Lots Analysis Service](../../backend/transactions/lots_analysis_service/index.md)

## 🏦 Brokers (`/brokers`)

<div class="screenshot-container" style="margin: 0.5rem 0 1rem 0; border-radius: 8px; overflow: hidden; box-shadow: 0 4px 16px rgba(0,0,0,0.1); max-width: 700px;">
    <img class="gallery-img" data-category="brokers" data-name="list" alt="Broker List" style="width: 100%; display: block;">
</div>

- Grid of broker cards with icons ([fallback chain](../components/features/brokers/forms.md#brokericon))
- Add/Edit broker via **BrokerModal** (extends ModalBase); the icon is picked in the form
  (`ImagePickerWrapper` → **AssetPickerModal**)
- Sharing via **BrokerSharingModal**; brokers the user has no access to are listed apart as
  `BrokerDiscoveryCard`s, whose sharing view is read-only
- Delete via **DeleteBrokerDialog**, with a force option when the broker still has transactions

### 🔍 Broker Detail (`/brokers/[id]`)

<div class="screenshot-container" style="margin: 0.5rem 0 1rem 0; border-radius: 8px; overflow: hidden; box-shadow: 0 4px 16px rgba(0,0,0,0.1); max-width: 700px;">
    <img class="gallery-img" data-category="brokers" data-name="detail" alt="Broker Detail" style="width: 100%; display: block;">
</div>

- Header with back button, icon and name; toolbar actions: edit (**BrokerModal**, owners and
  editors), share (opens the Info tab), refresh, and AI export
- Tabs: Overview (KPIs, cash balances, growth chart, allocation), Positions (**Analyze Lots**, from
  the ⋮ menu or the right-click menu, opens the FIFO lots panel, mirrored in `?asset=<id>`), Allocation, Risk,
  Transactions and Info
- Transactions tab: the broker's transactions, its report files (*Uploaded Reports* →
  **BrokerImportFilesModal**), a link to the Transactions page and, for owners and editors,
  import and new transaction in the bulk workspace, this broker pre-selected
- «Delete», «Link the charges» and «Unlink the charges» go through the
  [charge flows of the Transactions page](#transactions-charge-flows)
- Info tab: broker details and the embedded sharing panel
  ([BrokerSharingPanel](../components/features/brokers/modals.md#broker-sharing-panel))

### ✍️ The transactions writer {: #transactions-writer }

What writes on a broker's Transactions tab lives in `lib/features/portfolio-view/`, so any page mounting
`PortfolioView` (the Dashboard) reuses it. The broker page gives it its broker and `canEdit`.

| Piece | What it holds |
|:--|:--|
| `createTransactionsWriter()` (`transactionsWriter.svelte.ts`) | The bulk workspace's state, the selection, the three charge flows, the selection bar's actions and the `transactionsWriter` object the view takes; no row actions and no checkboxes when `canWrite()` is false |
| `PortfolioTransactionsBar.svelte` | The commands above the table: standard `Button`s at the size of «Columns», each line `items-stretch` so they share its height |
| `PortfolioTransactionsWriterModals.svelte` | The bulk workspace and the three charge panels |

## 📝 Transactions (`/transactions`)

<div class="screenshot-container" style="margin: 0.5rem 0 1rem 0; border-radius: 8px; overflow: hidden; box-shadow: 0 4px 16px rgba(0,0,0,0.1); max-width: 700px;">
    <img class="gallery-img" data-category="transactions" data-name="list" alt="Transactions List" style="width: 100%; display: block;">
</div>

- Master ledger of all user transactions
- Advanced filtering and pagination; filters are mirrored in the URL (`lib/features/transactions/filterState.ts`)
- A row opens read-only in the Form modal; adding, editing, cloning, deleting and importing go
  through the bulk workspace (`TransactionBulkModal`). After every saved operation the page clears
  its selection ([Selection on the Transactions page](../state/transaction-draft/workspace-intent.md#transactions-selection))
- **Relink events** (`tx-reconcile-events-button`) opens `EventReconciliationModal`: the dividends, interest and
  adjustments without an asset event, each with the event of the same day the server found; see
  [Event Reconciliation](../../backend/transactions/service/event_reconciliation.md#event-reconciliation)
- **Linked charges** (`TransactionsTable`, rules in `lib/features/transactions/txTableRows.ts`): a FEE or TAX linked
  to a parent folds under it. The parent shows the badge «N charges» and a 🔗, and both open or close the group.
    - Each open charge shows `↳`; its 🔗 scrolls to the parent, or opens it read-only when the filters hide it.
    - The charges stay folded under any filter not on the type: the filters read the parents and the rows on their own,
      a charge follows its parent, and the table pages the rows itself, never splitting an open group.
    - An open charge takes no room on its page (`countsOnPage`): a page of 10 holds 10 parents or rows of their own
      and every charge open under them, so opening or closing moves no row to another page. The grouped pager's total
      counts the same rows; the flat branch pages with `paginateFlat(…, 'openers')`.
    - The head of the Type column carries «Open all / Close all» (`dt-header-action-typeIcon`, `data-state`
      `open-all` | `close-all`): it opens the parents of the page in view, or closes them when they are all open. It shows
      only on the folded list with a parent on the page; the Bulk's picker turns it off (`chargesToggleAll={false}`).
    - A sort, or a filter on the type, makes the table flat: every charge is a row of its own with `↳`, and the
      `DataTable` filters, sorts and pages.
    - Pairs keep their own rules: legs side by side and ghost partners, with no filter and no sort.

### 🔗 Charge flows {: #transactions-charge-flows }

The selection bar's charge actions, shared with a broker's Transactions tab and the Dashboard:

| Action | Flow | What it does |
|:--|:--|:--|
| **Link** (one parent and its charges) | `createChargesLinkFlow` (`lib/features/transactions/chargesLinkFlow.svelte.ts`) | Follows `linkSelection` of `chargeLinkRules.ts`, loads the type rules itself once two rows are selected, and saves at once (`linkCommit`) after the `TxChargesActionModal` confirmation |
| **Unlink** | `createChargesUnlinkFlow` (`chargesUnlinkFlow.svelte.ts`) | Takes the selected rows `isUnlinkable` says (a saved parent, a broker the user edits), fixes them at the click, and saves at once (`unlinkCommit`, parent `0`) after the same panel in `unlink` mode. It never asks for the type rules, so one ticked charge is enough and a broker's page keeps its cold path |
| **Delete** | `createChargesDeleteFlow` (`chargesDeleteFlow.svelte.ts`) | A parent whose charges are not all selected opens the same panel («Keep the charges» / «Delete all») before the bulk workspace ([Deleting a parent and keeping its charges](../state/transaction-draft/charge-actions.md#delete-parent-keep-charges)) |

## 💼 Assets (`/assets`)

<div class="screenshot-container" style="margin: 0.5rem 0 1rem 0; border-radius: 8px; overflow: hidden; box-shadow: 0 4px 16px rgba(0,0,0,0.1); max-width: 700px;">
    <img class="gallery-img" data-category="assets" data-name="list" alt="Asset List" style="width: 100%; display: block;">
</div>

- Full list of tracked financial instruments
- Interactive data tables with sorting and filtering

### 🔍 Asset Detail (`/assets/[id]`)

<div class="screenshot-container" style="margin: 0.5rem 0 1rem 0; border-radius: 8px; overflow: hidden; box-shadow: 0 4px 16px rgba(0,0,0,0.1); max-width: 700px;">
    <img class="gallery-img" data-category="assets" data-name="detail-chart" alt="Asset Detail" style="width: 100%; display: block;">
</div>

- [Live prices](../components/features/live-ticker.md) and historical charts (ECharts)
- Technical signals and related events
- Detailed performance metrics and history

## 💱 FX Rates (`/fx`)

<div class="screenshot-container" style="margin: 0.5rem 0 1rem 0; border-radius: 8px; overflow: hidden; box-shadow: 0 4px 16px rgba(0,0,0,0.1); max-width: 700px;">
    <img class="gallery-img" data-category="fx" data-name="list" alt="FX List" style="width: 100%; display: block;">
</div>

- List of configured currency pairs and conversion rates
- Direct route and chain management ([FX Conversion Chain](../fx-chain-algorithm.md))
- Live data sync and technical signals

### 🔍 FX Pair Detail (`/fx/[pair]`) {: #fx-pair-detail-fxid }

<div class="screenshot-container" style="margin: 0.5rem 0 1rem 0; border-radius: 8px; overflow: hidden; box-shadow: 0 4px 16px rgba(0,0,0,0.1); max-width: 700px;">
    <img class="gallery-img" data-category="fx" data-name="detail-chart" alt="FX Detail" style="width: 100%; display: block;">
</div>

- `[pair]` is a slug such as `EUR-USD`: its order sets the display direction, while stores and API
  calls use the alphabetical (canonical) pair; an invalid slug redirects to `/fx` (`+page.ts`)
- Rate summary (`FxPriceSummary`), full chart with signals and measurements (`PriceChartFull`,
  `ChartSignalsSection`, `MeasurePanel`), and the rate editor (`FxDataEditorSection`)

## 🧰 Tools (`/tools`, `/tools/[tool_code]`)

- `/tools` mounts `ToolsHub`: the catalogue of computation tools read from
  `GET /api/v1/tools/catalog`, one card per tool with its compatibility label
- `/tools/[tool_code]` mounts `ToolHost`, which resolves the tool's compiled renderer in
  `lib/features/tools/registry.ts` and mounts it; a tool without a compatible renderer is shown as
  unavailable. The registry holds two tools, the PAC allocator (`/tools/pac_allocator`) and the
  Portfolio rebalancer (`/tools/portfolio_rebalancer`)
- Contract and frontend binding: [Tool plugins](../../architecture/patterns/tool_plugins/frontend.md#frontend-and-documentation)

## 📁 Files (`/files`)

<div class="screenshot-container" style="margin: 0.5rem 0 1rem 0; border-radius: 8px; overflow: hidden; box-shadow: 0 4px 16px rgba(0,0,0,0.1); max-width: 700px;">
    <img class="gallery-img" data-category="files" data-name="static-tab" alt="Files Page" style="width: 100%; display: block;">
</div>

- **Two tabs**: Static Resources / Broker Reports (BRIM)
- **DataTable** with sorting, filtering, pagination, URL-synced filters
- **Grid view** toggle with image previews and search
- Upload interface with:
    - Image files → **ImageEditModal** (crop, rotate, flip)
    - Non-image files → **FileEditModal** (rename)
- Copy link, download, delete actions; delete only on the files the user may delete (`can_delete`)
- Static Resources: a **Visibility** column (common or personal) and the switch between the two, see
  [Scope of uploaded files](../components/core-ui/file-upload.md#scope-flow)
- File thumbnails via `?img_preview=` API

## ⚙️ Settings (`/settings`)

<div class="screenshot-container" style="margin: 0.5rem 0 1rem 0; border-radius: 8px; overflow: hidden; box-shadow: 0 4px 16px rgba(0,0,0,0.1); max-width: 700px;">
    <img class="gallery-img" data-category="settings" data-name="user-preferences" alt="Settings Page" style="width: 100%; display: block;">
</div>

- **Tabs** from the tab registry (`SETTINGS_TABS` and `SETTINGS_TAB_GROUPS`, see
  [Settings Components](../components/features/settings/tab-registry.md#tab-registry)): Profile, Preferences,
  Plugins and About, then, for a superuser only, the **Administration** group on the right, whose
  tabs show in a second bar: Global Settings, Users, Backup, Email and Security. A regular user has
  none of them, so no group.
- **Addresses** (route `settings/[...path]`): `/settings/<tab>` for Profile, Preferences, Plugins and
  About, `/settings/admin/<tab>` for the group (`global`, `users`, `backup`, `email`, `security`), and
  `/settings/admin` for its first tab. An address opens its tab from the first render, choosing a tab
  writes its address, and an unknown address or a hidden tab goes back to `/settings`, the first tab.
- Badges, summed on Administration, count what an administrator should look at: the security checks that need
  attention on Security, the [notices](../../architecture/security/configuration-checks.md#admin-notices) on Global
  Settings and Backup
- **ProfileTab**: Avatar editing via AssetPickerModal, username and email editing, account
  deletion through `AccountDeletionDialog`
- **PreferencesTab**: Language, currency, theme, and the Onboarding category (guide replays —
  see [Settings Components](../components/features/settings/index.md))
- **GlobalSettingsTab**: superusers only, behind an edit lock (see
  [Settings Components](../components/features/settings/global-settings.md#globalsettingstab-admin-only)); the
  values stay readable through the API by every signed-in user, whose app reads them
- **AboutTab**: Version info (from Git tag), system info
- **UsersTab**: superusers only — the accounts of the instance, each with its avatar, and the open
  invitations, with the invitation, reset-link and deletion dialogs (see
  [Settings Components](../components/features/settings/users.md#userstab))
- **SecurityTab**: superusers only — the configuration checks of the instance
  (`GET /security/checks`) and the browser's open-registration check, most severe first, with
  **Check again** and the passed checks folded below (see
  [Settings Components](../components/features/settings/security.md#securitytab))
- **PasswordChangeModal** from profile
- Mobile responsive with dropdown category selector

??? info "Data from an earlier version"

    A bookmark may carry the old form `?tab=<id>`. It opens its tab once, and the address becomes the tab's own.
