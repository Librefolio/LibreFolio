# 🎨 Frontend Development

This section covers the SvelteKit frontend architecture, components, and development patterns.

## 📖 Overview

LibreFolio's frontend is built with:

- **SvelteKit 2.x** - Full-stack web framework
- **Svelte 5** - Reactive UI framework using **Runes** (`$state`, `$derived`, `$effect`)
- **Tailwind CSS 4.x** - Utility-first CSS (configured via `@theme` in CSS)
- **TypeScript** - Type safety
- **lucide-svelte** - Icon library

## 📂 Directory Structure

```
frontend/
├── src/
│   ├── routes/           # SvelteKit pages and routing
│   │   ├── (app)/        # Authenticated app routes (Dashboard, Brokers, etc.)
│   │   │   ├── dashboard/
│   │   │   ├── brokers/
│   │   │   │   └── [id]/    # Broker detail page
│   │   │   ├── assets/
│   │   │   ├── transactions/
│   │   │   ├── fx/
│   │   │   ├── files/
│   │   │   └── settings/
│   │   └── +page.svelte  # Login page (Public)
│   └── lib/
│       ├── api/          # API client (Zodios, generated from OpenAPI)
│       ├── components/   # Reusable components
│       │   ├── layout/   # Sidebar, Header, LanguageSelector
│       │   ├── table/    # DataTable suite (DataTable, toolbar, selection panel, pagination, column filter)
│       │   └── ui/       # Generic UI atoms
│       │       ├── input/    # PasswordInput, PasswordStrength
│       │       ├── media/    # ImageCropper, ImageEditModal, AssetPickerModal, FileEditModal
│       │       ├── modals/   # ModalBase, ConfirmModal
│       │       ├── select/   # SimpleSelect, SearchSelect + specialized selects
│       │       ├── tabs/     # TabBar (used standalone and by PageToolbar)
│       │       └── toolbar/  # PageToolbar — shared responsive shell (see Toolbar & Responsive Layout)
│       ├── features/     # One folder per domain: its components, state and logic
│       │   ├── ai-export/       # AI Export menu, options, snapshot client and prompt templates
│       │   ├── allocation/      # Allocation view: controller, filters, tiles, matrix and table
│       │   ├── assets/          # Asset cards, forms, modals, merge and browse helpers
│       │   ├── auth/            # LoginCard, RegisterCard, ForgotPasswordCard
│       │   ├── backup/          # Instance backup (admins): Backup tab, job and download card
│       │   ├── brokers/         # Broker cards, forms, import, sharing and the FIFO lots views (lots/) with their store
│       │   ├── changelog/       # Bundled CHANGELOG.md and its translations, split into chapters; the «What's new» modal and its store
│       │   ├── dashboard/       # Dashboard panels and charts, view store and date-range controller
│       │   ├── email/           # Email tab, address verification, password-reset and shared-link emails
│       │   ├── files/           # Files table and grid, preview modal and file-set badges
│       │   ├── fx/              # FX cards, table, pair and sync modals, fxStoreRegistry (rate series per pair), fxCardInversionStore
│       │   ├── instance/        # Instance config, profile helpers (selfHostedConfirmed, managedConfirmed), notices and blocked-instance page
│       │   ├── legal/           # Legal notice of the instance: LegalNotice (full) and LegalLinks (one line)
│       │   ├── live-updates/    # Activity-aware polling of live prices and its "Updates paused" pill
│       │   ├── onboarding/      # Welcome setup, intro tour and contextual guides
│       │   ├── plugin-settings/ # Plugins tab, Configure dialog and form for plugin-declared settings
│       │   ├── portfolio-view/  # Portfolio page: toolbar, banners, Overview, Positions, Allocation, Transactions and Risk tabs
│       │   ├── price-refresh/   # Price refresh helpers (priceRefresh, onPricesCaughtUp)
│       │   ├── risk/            # Risk panels, levels, stores and request logic
│       │   ├── security/        # CSP notice and image error fallback
│       │   ├── settings/        # Settings tab registry and tabs (Profile, Preferences, Plugins, About, and for administrators Global Settings, Users, Backup, Email, Security)
│       │   ├── signals/         # Signal Library: chart signals, backend renderer, signalCatalogStore (catalog per domain)
│       │   ├── support/         # Donation popup, social share, support links and donationsVisible()
│       │   ├── tools/           # Tools hub, tool host and registry, PAC allocator and Portfolio Rebalancer tools, shared components/
│       │   ├── transactions/    # Transactions table, forms, import, bulk, events, txStore, transactionTypeStore
│       │   └── update-check/    # New-release check and its modals (update available, ask an admin)
│       ├── i18n/         # Internationalization (EN, IT, FR, ES)
│       ├── stores/       # Store Client System (State Management)
│       │   ├── app/          # auth, clientSession, settings, globalSettings, themeStore, language, privacyStore, toastStore, …
│       │   ├── core/         # EntityStore, EditBuffer, TimeSeriesStore
│       │   ├── reference/    # brokerStore, assetStore, currencyStore, countryStore, sectorStore, fxRoutesStore
│       │   ├── portfolio/    # portfolioStore (report cache), portfolioMutation
│       │   ├── files/        # imagePreviewCache
│       │   ├── assetPriceStoreRegistry.ts     # Registry: price series per asset and currency
│       │   ├── dateRangeStore.svelte.ts       # Date range shared by the pages
│       │   ├── chartSettingsStore.svelte.ts   # Chart aesthetics and signal configs (localStorage)
│       │   └── currencyGraphStore.ts          # FX currency graph (session cache)
│       ├── types/        # TypeScript type definitions
│       └── utils/        # Utilities (urlFilters, chartUtils, …)
│           ├── files/        # imageCrop.ts, upload.ts
│           └── layout/       # responsiveLayout.svelte.ts, labelShrink.ts, dropdownPosition.ts
├── e2e/                  # Playwright E2E tests
└── static/               # Static assets
```

## ⚡ Svelte 5 Runes

New components use Svelte 5's **Runes** for reactivity, but a minority of older components use no
rune at all, so Svelte compiles them in **legacy** mode (`export let` props, `$:` statements). The
one consequence to know: in a legacy component, a function call inside a template expression
compiles into `$.untrack(…)`, so runes state read inside that function is not tracked — that is
why the Brokers page stopped following the privacy toggle (R20). Render such a value through a
runes child (e.g. `lib/components/ui/display/CurrencyAmount.svelte`) or migrate the component; see
[Legacy components freeze masked output](state/app-state.md#privacy-legacy-freeze).

### 🔑 Key Runes Used

- **`$state`**: Declares reactive state.
  ```typescript
  let count = $state(0);
  ```
- **`$derived`**: Declares derived state (automatically updates when dependencies change).
  ```typescript
  let double = $derived(count * 2);
  ```
- **`$effect`**: Side effects (runs when dependencies change).
  ```typescript
  $effect(() => {
      console.log(count);
  });
  ```
- **`$props`**: Declares component props.
  ```typescript
  let { title, active = false } = $props();
  ```

## 📚 Documentation Sections

- [Components](components/index.md) - Reusable UI components
- [FX Chain Algorithm](fx-chain-algorithm.md) - DFS pathfinding for currency conversion chains
- [Pages](pages/index.md) - Application pages and routing
- [Onboarding Guides](onboarding.md) - Welcome setup, intro tour and contextual guides
- [Store Client System](state/index.md) - Stores and reactive state
- [Internationalization](i18n.md) - Multi-language support
- [Styling](styling.md) - Tailwind CSS and theming

---

## 🏗️ Build & Development

Frontend tasks are managed via `dev.py front`:

```bash
# Start Vite dev server with Hot Module Replacement
./dev.py front dev

# Build for production (output in frontend/build/)
./dev.py front build

# Build with source maps for debugging
./dev.py front build --debug

# Type-check with svelte-check
./dev.py front check

# Preview production build locally
./dev.py front preview
```

| Command | Description |
|---------|-------------|
| `front dev` | Starts the Vite dev server at `localhost:5173` |
| `front build` | Production build with minification and tree-shaking |
| `front build --debug` | Build with source maps (useful for debugging deployed code) |
| `front format` | Formats the frontend with Prettier (`--check` only verifies, writes nothing) |
| `front check` | Runs `svelte-check` for TypeScript and Svelte diagnostics |
| `front preview` | Serves the production build locally for testing |

!!! tip "Development workflow"

    Run `./dev.py server` in one terminal and `./dev.py front dev` in another. The Vite config defines no proxy, so the dev server does not forward `/api` calls to the backend on its own.

## 🔗 Quick Links

| Topic                                    | Description                                        |
|------------------------------------------|----------------------------------------------------|
| [DataTable](components/core-ui/data-table/index.md) | Advanced table with sorting, filtering, pagination |
| [Toolbar & Responsive Layout](components/core-ui/toolbar.md) | `PageToolbar` shell, threshold-driven tiers, per-page tuning |
| [FX Chain Algorithm](fx-chain-algorithm.md) | DFS + graphology for multi-step FX routes       |
| [Authentication](components/features/auth/index.md) | LoginCard, RegisterCard, ForgotPasswordCard        |
| [Settings](components/features/settings/index.md)   | User preferences, profile, and global settings     |
| [File Upload](components/core-ui/file-upload.md) | File uploader, image crop, asset picker            |
