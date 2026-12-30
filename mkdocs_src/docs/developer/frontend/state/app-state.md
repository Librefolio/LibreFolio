# 📱 App & UI State

The **App & UI State** stores hold the global user experience: authentication, preferences, localization, shell
navigation, and the public configuration, notices and block state of the instance. Store paths are relative to
`frontend/src/lib/`.

## 📚 Sub-pages

- 🏢 **[Instance configuration](app-state/instance-config.md)** — `GET /system/instance`, read once per page load, and
  the profile helpers.
- 📢 **[Instance notices](app-state/instance-notices.md)** — the registry of messages above every page of the shell.
- 🔒 **[Instance block](app-state/instance-block.md)** — the flag a `423` turns on, and the block page.
- 🙈 **[Privacy masking](app-state/privacy-masking.md)** — the «hide amounts» flag and the contract for code that
  renders money.
- ⏳ **[Page busy](app-state/page-busy.md)** — the requests the page's Refresh button waits for.

---

## 🗂️ Stores

| Store | File | Purpose |
|:------|:-----|:--------|
| **Auth** | `stores/app/auth.ts` | The session state: the current user (`null` when signed out) and the loading, error and initialized flags, through `login()`, `logout()` and `checkAuth()` (`GET /auth/me`). The session is the HttpOnly `session` cookie: the frontend never sees the token. The user is the backend's `AuthUserResponse`; its `whats_new` is `{since, release}` while changelog chapters wait to be seen after an update, `null` otherwise. |
| **Settings** | `stores/app/settings.ts` | User preferences (language, theme, base currency, avatar), synced with the backend. |
| **Global Settings** | `stores/app/globalSettings.ts` | Application-wide settings (admin-only writes), such as max upload sizes, loaded by the app bootstrap. Nothing reads the registration mode from it: the login page asks the instance configuration, which holds the mode in force, `LIBREFOLIO_REGISTRATION` included. |
| **Language** | `stores/app/language.ts` | The interface language. `currentLanguage.set()` also sets the `svelte-i18n` locale and saves the choice in this browser (`librefolio-locale`), which the next load starts from. It is set explicitly (see [Authentication flow](#auth-flow)). |
| **Interface locale** | `stores/app/uiLocale.ts` | The locale every figure is written in: the interface language, plus the browser's region when the browser's primary tag is in that language. Derived from Language. `uiLocale()` for runes code and as the default of every figure formatter; `uiLocaleStore` (`$uiLocaleStore`) in a legacy template. See [Numbers, amounts and dates](../i18n/numbers-and-dates.md#ui-locale). |
| **Theme** | `stores/app/themeStore.ts` | Dark/light mode toggling and system-preference detection. |
| **Privacy** | `stores/app/privacyStore.svelte.ts` | Device-local «hide amounts» flag, read inside the currency formatters. See [Privacy masking](app-state/privacy-masking.md#privacy-masking). |
| **Navigation** | `stores/app/navigationStore.ts` | The sidebar state (open/closed) and active page tracking. |
| **Toasts** | `stores/app/toastStore.svelte.ts` | Svelte 5 runes store for global notification messages. |
| **Page busy** | `stores/app/pageBusy.svelte.ts` | The «big» requests the page on screen has in flight, which its Refresh button waits for (`busy`). Reset on a route change and when the client session ends. See [Page busy](#page-busy). |
| **Instance configuration** | `$lib/features/instance/instanceConfig.svelte.ts` | The public configuration of the instance (`GET /api/v1/system/instance`), read once per page load, before the sign-in. See [Instance configuration](app-state/instance-config.md#instance-config). |
| **Instance notices** | `$lib/features/instance/instanceNotices.svelte.ts` | The messages about the instance that features register, shown above every page of the app shell. See [Instance notices](app-state/instance-notices.md#instance-notices). |
| **Instance block** | `$lib/features/instance/instanceBlockState.ts`, `$lib/features/instance/instanceBlock.svelte.ts` | Whether the hosting provider blocked the instance: the API client marks the plain module, the `(app)` layout reads the reactive face and shows the block page. See [Instance block](app-state/instance-block.md#instance-block). |
| **What's new** | `$lib/features/changelog/whatsNewStore.svelte.ts` | Whether the «What's new» window is due: the user's `whats_new` names released chapters of the bundled changelog, and the window was not closed on this page load. `dismiss()` hides it and posts `POST /auth/whats-new/seen`. See [What's new](../onboarding/deferred-popups.md#whats-new). |
| **Changelog window** | `$lib/features/changelog/changelogModalStore.svelte.ts` | Whether the app's one changelog window is open. The Sidebar mounts the only `ChangelogModal`, bound to `changelogModal.open`, and closes it when it unmounts; the sidebar's version and Settings → About open it with `show()`, its close calls `close()`. |
| **Chart Settings** | `stores/chartSettingsStore.svelte.ts` | Chart preferences of the FX and Assets pages: line colouring, area fill, grid lines, stale-data gradient, axis scales, the asset Calendar Return window, overlay signals. Kept per user in `localStorage` (`lf_{userId}_chartSettingsStore`), in two scopes, `fx` and `assets`, each with global settings and per-item overrides (pair slug, `asset-{id}`). |
| **Date Range** | `stores/dateRangeStore.svelte.ts` | The date range (start, end) and the badge it was chosen with, shared by the Dashboard, the broker detail page, and the Assets and FX pages, list and detail. Each page holds it through `$lib/features/dashboard/dateRangeController.svelte.ts` (the Dashboard and the broker detail page inside `PortfolioView`): the resolved dates, the picker's «min» while «All» waits for its first day, «All» itself, and `widen`, the period a save of a detail page's data editor widens, kept on that page only. |

- **Changelog chapters** come from `localizedChangelog`, whose cache of loaded translations is a `SvelteMap`: a window
  waiting for a language sees the load that fills it, its own or another's.
- **Chart Settings**: applying a scope's global settings clears that scope's per-item overrides. The line shape is the
  exception to browser storage: a user preference the server keeps in the user settings, with the administrator's
  default, read from the settings store. The chart period lives in Date Range.
- **Date Range** lives in `sessionStorage` (`librefolio_dateRange`), so it belongs to the browser tab and survives a
  reload. It falls back to the last three months when the account changes.
    - **A badge ends today.** The store keeps the choice (`PeriodChoice` of `ui/date/datePresets.ts`: a preset, or an
      amount and a unit) beside the dates, and works them out again when the day changes. Dates picked by hand have no
      choice and never move.
    - **When.** On a page load, on a page opened next, on the page's Refresh (`rollToToday`), and while the page is open:
      `followToday`, which each page calls in `onMount`, listens to `utils/dayWatch.ts` (local midnight, a look at the
      clock every minute, the tab seen again, the window's focus). A date half typed is never replaced. The static
      demo does not move while it is open: its day is the recording's.
    - **The URL.** On a full page load, `start` and `end` in the URL win, except when they are the stored badge's own
      dates: then the badge holds, moves on, and the layout writes the new dates in the address.

---

## 📐 Architecture & Flow {: #architecture }

Once the auth check succeeds, the `(app)` layout's `appBootstrap.load()` loads the stores in parallel (see
[Onboarding Guides](../onboarding/login-to-first-guide.md#layout-gate)). Nothing listens to the settings store: language and theme are set
explicitly. Writes (dotted) go through the components: a component sends the change to the API and, once it succeeds,
copies the saved values into the store with `setDirect()`. Of the settings stores, only
`userSettings.updateUiPreference()` writes to the API itself, for the interface preferences.

```mermaid
---
config:
  layout: elk
---
graph TD
    API["🐍 Backend API"]
    
    Auth["🔐 authStore (Manages Login)"]
    Boot["🚪 (app)/+layout.svelte<br>appBootstrap.load(), in parallel"]
    Settings["⚙️ settingsStore (User Preferences)"]
    Onboarding["🧭 onboarding (Guide Progress)"]
    Global["🌍 globalSettingsStore (App Config)"]
    
    Lang["🗣️ languageStore"]
    Theme["🎨 themeStore"]
    
    UI["💻 Frontend UI Components"]

    API -->|Session / User Data| Auth
    Auth -->|"checkAuth() succeeded"| Boot
    Boot -->|"userSettings.load()"| Settings
    Boot -->|"onboarding.load(onboardingApi)"| Onboarding
    Boot -->|"globalSettings.load()"| Global
    Auth -->|"Login: setDirect(user_settings)"| Settings
    Auth -->|"Login: currentLanguage.set()"| Lang
    Auth -->|"Login: applyTheme()"| Theme
    
    UI -.->|"PUT /settings/user<br>first Welcome: POST /settings/onboarding/welcome/complete"| API
    UI -.->|"PATCH /settings/global/bulk (admin)"| API
    UI -.->|"setDirect() once the write succeeds"| Settings
    UI -.->|"setDirect() once the write succeeds"| Global

    UI -->|"currentLanguage.set(): after the write<br>(Preferences, Welcome) or header button"| Lang
    UI -->|"applyTheme(): after the write<br>(Preferences) or header button"| Theme

    Lang -->|Updates text| UI
    Theme -->|Updates CSS vars| UI
    Global -->|Enforces limits| UI
```

### 🔐 Authentication flow {: #auth-flow }

1. **Mount**: on app load, `auth.checkAuth()` verifies the existing cookie with the backend.
2. **Bootstrap**: if authenticated, the `(app)` layout runs `appBootstrap.load()`: `userSettings.load()`,
   `onboarding.load(onboardingApi)` and `globalSettings.load()` in parallel. Before them, as soon as it knows the user,
   it starts the [open-registration warning](../components/features/auth/after-login.md#open-registration-notice) (its dependency
   `startOpenRegistrationNotice`, see [Onboarding Guides](../onboarding/login-to-first-guide.md#layout-gate)).
3. **Login**: the auth store loads nothing. It copies the login response's `user_settings` into the store with
   `setDirect()` and applies their language and theme (`currentLanguage.set()`, `applyTheme()`).
4. **Language and theme** are also set by the Preferences tab after its write, by the Welcome page after **Continue**
   (the language only), and, for this browser only, by the header buttons.
5. **Write first**: no settings screen updates the store before the server answers. The Preferences tab sends
   `PUT /api/v1/settings/user` (one field per request) and, once it succeeds, applies the language or theme and calls
   `userSettings.setDirect()`; a failed write leaves the store as it was and shows an error toast.
6. The Profile tab (avatar) and the Welcome page also write first; Welcome only previews a new language (the
   svelte-i18n `locale`) until **Continue** saves it. `setDirect()` never calls the API: it sets the store and its
   per-user `localStorage` cache (`lf_{userId}_user_settings`).
7. **Header buttons**: the theme and language buttons change only this browser (`librefolio-theme`,
   `librefolio-locale`) and save nothing to the account.
8. **After a reload**: language and theme come from this browser's `librefolio-locale` and `librefolio-theme`, so a
   change made on another device shows here only at the next login.

---

## ⏳ Page busy {: #page-busy }

The Refresh button of each page waits only for the requests the page tracks in `pageBusy`, never for a background
reload. The store, the API, the button contract and the tests: [Page busy](app-state/page-busy.md#page-busy).

### 📍 Where `track` and `join` go {: #page-busy-triggers }

On the trigger (first load, Refresh, a change of period or filter, a panel), never inside a load function shared with
background reloads: [Where `track` and `join` go](app-state/page-busy.md#page-busy-triggers).
