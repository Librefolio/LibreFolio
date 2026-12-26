---
title: "Domain: LAYOUT & SETTINGS"
category: domain
features: [F-004, F-005, F-006, F-007, F-008, F-101, F-104, F-105, F-109, F-117]
status: stable
mkdocs: "developer/frontend/styling.md"
---

# Domain: LAYOUT & SETTINGS

> The foundational UX layer — the persistent shell, theming, language, and application configuration that frames every other domain.

## What it does

Every authenticated page in LibreFolio lives inside the same persistent shell: a collapsible sidebar listing the six main sections (Brokers, FX, Assets, Transactions, Files, Settings), a top header with the theme toggle and language selector, and a footer with the live price ticker. The shell is the first thing a user sees after logging in and the last thing they see before logging out. It enforces authentication: unauthenticated users are silently redirected to the login page before any page content loads.

Language and theme are user-level preferences, persisted both in the backend (`UserSettings`) and in `localStorage` for immediate startup without a round trip. The system supports four languages (EN, IT, FR, ES) with 840+ keys per language, all managed via the `dev.py i18n` CLI. Theme choices are dark, light, or auto (follows OS preference), implemented with Svelte 5 runes in `themeStore.svelte.ts`.

> 2026-11-07 lint: three facts have moved. (1) The sidebar now lists Dashboard, Brokers, Transactions, Tools, Assets,
> FX, Files and Settings (`frontend/src/lib/components/layout/Sidebar.svelte`), and the footer ticker is gone:
> `LiveTicker.svelte` was deleted in `cd7b24bb4` (2026-08-05). (2) The theme lives in
> `frontend/src/lib/stores/app/themeStore.ts`, a plain module (`applyTheme`, `getStoredThemePreference`,
> `initThemeListener`; localStorage key `librefolio-theme`); no `themeStore.svelte.ts` exists in the history. (3) The
> catalogue `frontend/src/lib/i18n/{en,it,fr,es}.json` is generated from `base/` plus one folder per subsystem and per
> plugin ([[concepts/brim-texts-translated-by-code]]); «840+ keys» is the 2026-05 count.

Global settings are a distinct concept from user settings: they are admin-managed, stored in a key-value table (`GlobalSetting`), and govern application-wide behaviour — session TTL, portfolio base currency, scheduler parameters, and future feature flags. Non-admin users can read the subset of global settings that affect their experience (e.g. base currency) but cannot modify them.

## Feature cluster

| Code | Feature | Layer | Role in domain | Status |
|------|---------|-------|----------------|--------|
| [[F-004]] | App Shell & Navigation (sidebar, header) | frontend | core — persistent container for all pages | implemented |
| [[F-005]] | User Settings (language, theme) | fullstack | core — per-user preferences persisted | implemented |
| [[F-006]] | Global Settings (admin-managed app config) | fullstack | core — app-wide config: base currency, session TTL, scheduler | implemented |
| [[F-007]] | Theme System (dark/light/auto) | frontend | support — CSS variables, Svelte 5 runes, localStorage | implemented |
| [[F-008]] | i18n System (EN/IT/FR/ES, 840+ keys) | frontend | core — all UI strings translated, 4 languages | implemented |
| [[F-101]] | Global Privacy Mode (hide values) | frontend | support — masks amounts at the formatter, device-scoped | documented |
| [[F-104]] | Recommend LibreFolio (social share) | frontend | support — share card in About and in the donation popup | documented |
| [[F-105]] | Guided onboarding (Welcome, intro tour, contextual guides) | fullstack | core — first-run setup and guides; the layout gate redirects to Welcome | documented |
| [[F-109]] | In-app changelog (localized by chapter) | frontend | support — the bundled CHANGELOG in a modal, from the sidebar's version and the About tab | documented |
| [[F-117]] | Download my data (a ZIP of the user's own data) | fullstack | support — a button in the Profile settings (1.5) | documented |

## Architecture at a glance

```mermaid
graph TD
    Login -->|auth guard| Shell[App Shell<br/>+layout.svelte]
    Shell --> Sidebar[Sidebar.svelte]
    Shell --> Header[Header.svelte]
    Shell --> PageSlot[Page content slot]
    Header --> ThemeToggle[themeStore.svelte.ts<br/>dark/light/auto]
    Header --> LangSelector[LanguageSelector.svelte]
    LangSelector --> i18n[svelte-i18n<br/>en/it/fr/es.json]
    LangSelector -->|PUT /settings/user| UserSettings[(UserSettings DB)]
    ThemeToggle -->|localStorage| Browser
    AdminSettings[Admin settings page] -->|PATCH /settings/global/bulk| GlobalSettings[(GlobalSetting DB)]
    GlobalSettings -->|read at startup| BackendConfig[JWT TTL, base currency,<br/>scheduler params]
```

## Key decisions that shaped this domain

- [[decisions/i18n-key-rationalization]] — intentional key duplication between namespaces is accepted when it improves clarity; the audit tool flags duplicates but does not enforce deduplication.
- [[decisions/sveltekit-over-react]] — the SvelteKit v4 rewrite (Phase 0) established this shell architecture; earlier versions used React + MUI, which had heavier theming complexity.
- Svelte 5 runes in `themeStore.svelte.ts` — the theme store is one of the first files migrated to `$state`/`$derived`; this decision established the `*.svelte.ts` pattern for all new rune-based stores.
  *2026-11-07 lint: not borne out by the code — the theme store is `themeStore.ts`, plain functions without runes (see
  the note above); the `*.svelte.ts` pattern is real elsewhere ([[concepts/svelte5-runes]]).*
- [[decisions/onboarding-versioned-progress-per-flow]] and [[decisions/automatic-popups-wait-for-guides]] — since
  1.2 the shell also hosts the onboarding: one versioned progress row per user and flow, and a popup lane that holds
  the donation and update prompts while a guide or a modal is on screen ([[F-105]]).
- The Settings tabs come from a registry (`settingsTabs.ts`, release 1.3, workstream A, lot A3, 15/10): the page
  names no tab, so a workstream adds its tab with one entry (`id`, `order`, `visible(ctx)`, `props(ctx)`,
  `alignEnd`), and an admin-only tab is hidden from everyone else. How-to in the developer page
  `frontend/components/features/settings/tab-registry.md#tab-registry`.
- Since 1.5 each user downloads their own data from the settings ([[decisions/download-my-data-reimportable-files]]), and
  a global setting switches the automatic update check off ([[decisions/update-check-asked-by-the-server]]).
- What the whole app looks like, since 1.5: [[decisions/numbers-limited-by-significant-digits]],
  [[concepts/compact-numbers-in-tables-full-in-copy]], [[decisions/arrow-replaces-the-sign]],
  [[decisions/chart-details-box-pinned-on-click]], [[decisions/admin-notices-one-dot-per-occurrence]] and
  [[concepts/page-busy-refresh-button]].
- How floating panels, charts and pages are built: [[concepts/one-placement-engine-for-floating-panels]],
  [[concepts/one-echarts-host-and-one-echarts-module]], [[concepts/page-logic-in-state-factories]],
  [[concepts/large-modal-split-into-state-modules]], [[decisions/first-load-weight-lazy-parts]].

## Known problems / limitations

- [[problems/flag-emoji-windows]] — flag emoji (language selector, currencies) print as letter pairs on Windows, whose emoji font has no flags; resolved by the global flags-only face `'LF Flags'` (`static/lf-flags.css`), which leads every font stack: Apple flags on Apple devices, the self-hosted Noto flags subset elsewhere. ECharts text is not covered yet.
- [[problems/liveticker-header-crash]] — LiveTicker in `Header.svelte` caused a crash on navigation in early versions; resolved by lifecycle guard. *2026-11-07 lint: the component itself was removed in `cd7b24bb4` (2026-08-05).*

## What comes next

- [[F-092]] Default Language/Currency for New Users — admin sets a system default that pre-fills new user preferences; small addition to the Global Settings page. *Delivered (`e11c096fd`, 2026-07-17) and documented in `admin/settings` (lint 2026-10-12).*
- No major structural changes planned — this domain is intentionally stable as the foundation for all other domains.

## Where this comes from

- Release 1.4: [[sources/project85-77-ui-standards-2026-12]] (buttons, selection bar, row menu, labels).
- Release 1.5: [[sources/release-1-5-privacy]], [[sources/release15-frontend-2026-12]].
- Texts: [[sources/kb-08-i18n-duplicates]], [[sources/phase06-step6-i18n-polish]].
- Small features of 2026-06: [[sources/independent-batch-2026-06-01]] (log levels, candlesticks, image cache).

## Source files

| Role | Path |
|------|------|
| Primary mkdocs | `mkdocs_src/docs/developer/frontend/styling.md` |
| i18n mkdocs | `mkdocs_src/docs/developer/frontend/i18n/index.md` |
| Settings mkdocs | `mkdocs_src/docs/developer/architecture/settings/index.md` |
| App layout | `frontend/src/routes/(app)/+layout.svelte` |
| Header | `frontend/src/lib/components/layout/Header.svelte` |
| Sidebar | `frontend/src/lib/components/layout/Sidebar.svelte` |
| Theme store | `frontend/src/lib/stores/app/themeStore.ts` |
| Language store | `frontend/src/lib/stores/app/language.ts` |
| i18n translations | `frontend/src/lib/i18n/base/{en,it,fr,es}.json` |
| Settings page (runtime of the tab registry) | `frontend/src/routes/(app)/settings/[...path]/+page.svelte` |
| Settings tab registry | `frontend/src/lib/features/settings/settingsTabs.ts` |
| Settings components mkdocs | `mkdocs_src/docs/developer/frontend/components/features/settings/index.md` |
| Global settings API | `backend/app/api/v1/settings.py` |
| Global settings service | `backend/app/services/accounts/global_settings_service.py` |
| Onboarding engine | `frontend/src/lib/features/onboarding/onboardingGuide.svelte.ts` |
| Popup lane | `frontend/src/lib/features/onboarding/components/DeferredAppPopups.svelte` |
