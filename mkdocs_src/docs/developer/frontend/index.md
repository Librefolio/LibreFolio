# 🎨 Frontend Development

The frontend is a SvelteKit single-page app, served as static files by the backend. It presents what the backend
computes: complex financial calculations live in the backend.

## 📖 Stack

- **SvelteKit 2** — framework and routing.
- **Svelte 5** — reactivity with **Runes** (`$state`, `$derived`, `$effect`).
- **Tailwind CSS 4** — utility CSS, configured with `@theme` in CSS ([Styling](styling.md)).
- **TypeScript** — types, with an API client generated from OpenAPI (Zodios).
- **lucide-svelte** — icons.

## 📂 Directory Structure

```text
frontend/
├── src/
│   ├── routes/              # SvelteKit pages and routing
│   │   ├── (app)/           # Signed-in app: dashboard, brokers/[id], assets, transactions, fx, files, tools, settings, welcome
│   │   ├── +page.svelte     # Sign-in page (public)
│   │   ├── setup/ invite/ reset-password/ verify-email/ confirm-email-change/   # Public account pages
│   │   └── designer-lab/ button-lab/   # Debug-build tools
│   └── lib/
│       ├── api/             # API client (Zodios, generated from OpenAPI)
│       ├── actions/         # Svelte actions (portal, buttonsFit, scrollOnOverflow, numericArrows)
│       ├── components/
│       │   ├── charts/      # ECharts wrappers
│       │   ├── layout/      # Sidebar, Header, LanguageSelector, ChangelogModal, HelpMenu
│       │   ├── table/       # DataTable suite (table, toolbar, selection panel, pagination, column filter)
│       │   └── ui/          # Generic UI: button/ date/ display/ feedback/ input/ media/ modals/ select/ tabs/ toolbar/ data-editor/
│       ├── features/        # One folder per domain: its components, state and logic
│       │   ├── ai-export/       # AI Export menu, options, snapshot client and prompt templates
│       │   ├── allocation/      # Allocation view: controller, filters, tiles, matrix and table
│       │   ├── assets/          # Asset cards, forms, modals, merge and browse helpers
│       │   ├── auth/            # LoginCard, RegisterCard, ForgotPasswordCard
│       │   ├── backup/          # Instance backup (admins): Backup tab, job and download card
│       │   ├── brokers/         # Broker cards, forms, import, sharing and the FIFO lots views (lots/)
│       │   ├── changelog/       # Bundled CHANGELOG.md and translations, split into chapters; «What's new» modal
│       │   ├── dashboard/       # Dashboard panels and charts, view store and date-range controller
│       │   ├── email/           # Email tab, address verification, password-reset and shared-link emails
│       │   ├── files/           # Files table and grid, preview modal and file-set badges
│       │   ├── fx/              # FX cards, table, pair and sync modals, fxStoreRegistry, fxCardInversionStore
│       │   ├── instance/        # Instance config, profile helpers, notices and blocked-instance page
│       │   ├── legal/           # Legal notice of the instance: LegalNotice (full) and LegalLinks (one line)
│       │   ├── live-updates/    # Activity-aware polling of live prices and its "Updates paused" pill
│       │   ├── onboarding/      # Welcome setup, intro tour and contextual guides
│       │   ├── plugin-settings/ # Plugins tab, Configure dialog and form for plugin-declared settings
│       │   ├── portfolio-view/  # Portfolio page: toolbar, banners, Overview, Positions, Allocation, Transactions, Risk
│       │   ├── price-refresh/   # Price refresh helpers (priceRefresh, onPricesCaughtUp)
│       │   ├── risk/            # Risk panels, levels, stores and request logic
│       │   ├── security/        # CSP notice and image error fallback
│       │   ├── settings/        # Settings tab registry and tabs
│       │   ├── signals/         # Signal Library: chart signals, backend renderer, signalCatalogStore
│       │   ├── support/         # Donation popup, social share, support links and donationsVisible()
│       │   ├── tools/           # Tools hub, tool host and registry, PAC allocator and Portfolio Rebalancer
│       │   ├── transactions/    # Transactions table, forms, import, bulk, events, txStore, transactionTypeStore
│       │   └── update-check/    # New-release check and its modals
│       ├── i18n/            # Generated catalogues (EN, IT, FR, ES) and their sources
│       ├── services/        # livePriceService, fxCreationSync
│       ├── stores/          # Store Client System (state/)
│       │   ├── app/             # auth, clientSession, settings, globalSettings, themeStore, language, privacyStore, pageBusy, toastStore, …
│       │   ├── core/            # EntityStore, EditBuffer, TimeSeriesStore
│       │   ├── reference/       # brokerStore, assetStore, currencyStore, countryStore, sectorStore, fxRoutesStore, …
│       │   ├── portfolio/       # portfolioStore (report cache), portfolioMutation
│       │   ├── files/           # imagePreviewCache
│       │   ├── assetPriceStoreRegistry.ts   # Price series per asset and currency
│       │   ├── signalResultCache.ts         # Computed signals per series
│       │   ├── dateRangeStore.svelte.ts     # Date range shared by the pages
│       │   ├── chartSettingsStore.svelte.ts # Chart aesthetics and signal configs (localStorage)
│       │   └── currencyGraphStore.ts        # FX currency graph (session cache)
│       ├── theme/           # Colour roles (tokens.css) and chart colours
│       ├── workers/         # Web workers: price processing, currency routes
│       ├── types/           # TypeScript type definitions
│       └── utils/           # Utilities (urlFilters, chartUtils, files/, layout/, …)
├── e2e/                     # Playwright E2E tests
└── static/                  # Static assets
```

## ⚡ Svelte 5 Runes

The app's components use **Runes**. Svelte's **legacy** mode (`export let` props, `$:` statements) is left only in
test hosts that prove a runes child works under a legacy parent: do not write it in new code.

!!! warning "A legacy component does not track runes state read inside a function"

    In legacy mode, a function call inside a template expression compiles into `$.untrack(…)`, so runes state read in
    that function is not tracked (a masked amount would not follow the privacy toggle). Render the value through a
    runes child, such as `lib/components/ui/display/CurrencyAmount.svelte`, or migrate the component — see
    [Legacy components freeze masked output](state/app-state/privacy-masking.md#privacy-legacy-freeze).

| Rune | What it does | Example |
|---|---|---|
| `$state` | Reactive state | `let count = $state(0);` |
| `$derived` | Value recomputed when its dependencies change | `let double = $derived(count * 2);` |
| `$effect` | Side effect re-run when its dependencies change | `$effect(() => console.log(count));` |
| `$props` | Component props | `let { title, active = false } = $props();` |

## 📚 Sections

| Section | What it covers |
|---|---|
| [Store Client System](state/index.md) | Stores and reactive state, by category |
| [FX Chain Algorithm](fx-chain-algorithm.md) | DFS + graphology for multi-step FX routes |
| [Pages](pages/index.md) | Application pages and routing |
| [Styling](styling.md) | Tailwind CSS, colour roles and fonts |
| [Designer Lab](designer-lab/index.md) | Debug-build tool to restyle the app live and export the changes |
| [Components](components/index.md) | Reusable UI components |
| [DataTable](components/core-ui/data-table/index.md) | Table with sorting, filtering, pagination |
| [Toolbar & Responsive Layout](components/core-ui/toolbar.md) | `PageToolbar` shell, threshold-driven tiers, per-page tuning |
| [Authentication](components/features/auth/index.md) | LoginCard, RegisterCard, ForgotPasswordCard |
| [Settings](components/features/settings/index.md) | User preferences, profile, and global settings |
| [File Upload](components/core-ui/file-upload.md) | File uploader, image crop, asset picker |
| [Internationalization](i18n/index.md) | Languages, the key catalogue and number formats |
| [PWA & Mobile](pwa.md) | Installable app, icons and mobile CSS |
| [Data Quality Banner](data-quality-banner/index.md) | How data problems reach the user |
| [Onboarding Guides](onboarding/index.md) | Welcome setup, intro tour and contextual guides |

---

## 🏗️ Build & Development

Frontend tasks run through `dev.py front`, from the repository root:

```bash
./dev.py front dev            # Vite dev server with Hot Module Replacement, at localhost:5173
./dev.py front build          # Production build, minified (output in frontend/build/)
./dev.py front build --debug  # Debug build: no minify, with source maps
./dev.py front check          # svelte-check: TypeScript and Svelte diagnostics
./dev.py front format         # Prettier (--check only verifies, writes nothing)
./dev.py front preview        # Serve the production build locally
```

!!! tip "Development workflow"

    Run `./dev.py server` in one terminal and `./dev.py front dev` in another. The Vite config defines no proxy, so
    the dev server does not forward `/api` calls to the backend on its own.
