# 🖥️ Front-Utility Tests

Frontend tests for the components and flows the whole application shares: sign-in, settings, files, layout, the
documentation site, the security headers. Most are Playwright specs; three actions run Vitest files.

## 🔍 What's Tested

The actions of the category, by area. `./dev.py test front-utility --help` gives each one's full description.

| Area | Actions |
|------|---------|
| Sign-in and accounts | `auth` (login, register, logout, language change), `auth-links` (the `/invite` and `/reset-password` pages), `auth-oidc` and `auth-oidc-round` (sign-in through a provider), `app-start-auth`, `email-verification`, `forgot-password-email`, `profile-email-change`, `sso-account` (Settings with a provider) |
| Settings | `settings` (user preferences, global settings), `settings-addresses`, `settings-filter-menu`, `ui-preferences`, `scheduler` |
| Settings › Administration | `admin-users`, `registration-mode`, `security-tab`, `email-tab`, `email-send-link`, `backup` |
| Settings › Plugins | `plugin-settings`, `plugin-calls-layout`, `plugin-call-limits` |
| Files | `files` (page, tabs, URL filters), `files-backup`, `files-storage`, `files-destructive`, `files-uploader`, `files-pdf-offline`, `image-crop` (`ImageEditModal`, `AssetPicker`, `FileGrid`, avatar) |
| Layout and pages | `header-scroll`, `document-title`, `page-back-arrow`, `unknown-address`, `connection-security`, `changelog-locale`, `whats-new`, `legal-managed` |
| Look and phone widths | `theme-roles`, `toolbar-width-sweep`, `datatable-mobile`, `datatable-resize`, `phone-no-hscroll`, `press-no-select`, `button-lab` |
| Components | `select` (`SimpleSelect`, `SearchSelect`, keyboard navigation), `tooltip`, `support-copy-and-go`, `utilities` (currencies, countries, sectors API) |
| Charts | `chart-line-shape`, `chart-comparison-axis`, `chart-tooltip-days` |
| Tools | `pac-allocator-real`, `pac-phone-layout`, `rebalancer-invest-only`, `rebalancer-limits-banner`, `rebalancer-phone-layout` |
| Onboarding | `onboarding-tour`, `onboarding-guides` |
| Documentation site | `docs-offline-math`, `docs-offline-mermaid`, `docs-diagram-zoom`, `docs-diagram-colours`, `docs-search-language`, `docs-shared-nav` |
| Security headers | `page-policy`, `api-docs`, `csp-collector`, `cloud-smoke` |
| Test tooling | `login-reuse`, `js-coverage-sink` |
| Vitest | `core-unit`, `component-unit`, `onboarding-component-unit` |

The sections below describe the actions that other pages link to.

## 👥 Users Tab (`admin-users`) {: #admin-users }

`settings/admin-users.spec.ts` drives the **Users** tab of Settings › Administration on the lane's real backend.

- `e2e_test_admin` acts through the page, and only on what the test itself created: accounts it registers and
  invitation addresses of its own.
- After each test, red or green, every invitation still pending with one of those addresses is revoked, and every
  account still there deletes itself.
- Each action is checked on what the page publishes (`data-*` attributes and the app events of `notify()`), then
  read back on the server.

| Case | What it checks |
|------|----------------|
| AUSR-E-01 | An administrator has the tab, and it settles (`data-busy="false"`); a regular member has none, and `?tab=users` opens Profile |
| AUSR-E-02 | The administrator's own row: `data-self="true"`, a link to Profile, no action |
| AUSR-E-03 | Deactivate, confirmed, then reactivate |
| AUSR-E-04 | Promote, confirmed; **Delete** off (`demote-first`) while the account is an administrator; demote, confirmed |
| AUSR-E-05 | A password-reset link: issued from its dialog, shown with its expiry, its token live for that very account |
| AUSR-E-06 | An invitation with an e-mail: its link and live token, listed once **Done**, then revoked, confirmed, after which its token reads `revoked` |
| AUSR-E-07 | The address check of a link, once edited: `match` on the lane's other loopback origin (`localhost` for `127.0.0.1`, or the reverse), the probe image drawn 1×1; `unverifiable` on a closed port; `invalid` for an `ftp://` address, with the copy off; `mismatch` from a stubbed stranger; `idle` back on the prefilled address |
| AUSR-E-08 | A deletion: deactivating instead is offered, the preview lists the account's broker with its one transaction, only the username typed exactly enables the button; then the account and its broker are gone |
| AUSR-E-09 | Sign out everywhere, confirmed: the account's open session gets `401`, and the account stays active |
| AUSR-E-10 | Restart the guides, confirmed: every guide the account had skipped is pending again |
| AUSR-E-11 | A password-reset link listed open for its account; revoked from its row, it moves to the closed links (folded by default) as revoked, and stops working |

**Prerequisites**: the test users (`e2e_test_admin` an administrator, `e2e_test_user` a regular member), and on the
lane `registration_mode` open and no user limit.

The usage line, the limit banner, the billing link, the refusals with their error codes and the copy itself are left
to the Vitest component tests: see
[Users Tab and Account Deletion Tests](../frontend/components/features/settings/users-tests.md#users-tests).

```bash
./dev.py test front-utility admin-users
```

## 🔗 Settings Addresses (`settings-addresses`) {: #settings-addresses }

`settings/settings-addresses.spec.ts` checks the addresses of the Settings tabs on the lane's real backend,
read-only: nothing is saved.

| Test | What it checks |
|------|----------------|
| Address and Back | `/settings/admin/backup` opens Backup inside «Administration»; Users writes `/settings/admin/users`, Preferences `/settings/preferences`; Back returns to Users |
| Unknown address | `/settings/nope-…` becomes `/settings`, Profile open |
| A `?tab=` address | The older form `/settings?tab=email` opens Email and becomes `/settings/admin/email` |
| «Open the settings» | A simulated 507 `storage_limit_exceeded` on an upload from Files offers the button; it opens `/settings/admin/global?setting=storage_limit_mb`, the limit's row highlighted and in view, the field read-only until the lock is opened by hand |
| A member | `/settings/admin/users` becomes `/settings`, Profile open, no «Administration» |

**Prerequisites**: the test users, and `LIBREFOLIO_STORAGE_LIMIT_MB` unset on the lane.

The logic itself, case by case, is pinned by Vitest (`routes/(app)/settings/[...path]/page.tabs.test.ts`,
`settingsTabs.test.ts`, `GlobalSettingsTab.test.ts`).

```bash
./dev.py test front-utility settings-addresses
```

## 🧩 Plugins Tab (`plugin-settings`) {: #plugin-settings }

`settings/plugin-settings.spec.ts` drives **Settings › Plugins** and **Configure** on the lane's real backend.

- **Desktop only**: its member and administrator tests write `mockprov` fields, one account each, which a second
  Playwright project would share. The phone and tablet layouts are checked by resizing the desktop page.
- **What it reads**: test ids, `data-*` and `aria-*` attributes, the app events of `notify()` and the API, never a
  translated text.
- **How it reaches `mockprov`**: the test-only provider is never listed by the tab. A test reaches it the way a user
  reaches a provider already assigned: from the edit dialog of an asset of its own, assigned `mockprov` over the API.

| Test | What it checks |
|------|----------------|
| Read only, as a member and as an administrator | `?tab=plugins` selects the tab and its read settles (`data-busy`); the price family lists justETF and Borsa Italiana, configured, each personal select on its default and editable; opened and closed with Escape, nothing saved; `mockprov` never listed |
| The options | `preferred_currency`: `all`, `EUR`, `USD`, `CHF`, `GBP`; `preferred_language`: `all`, `it`, `en` |
| The menu | A family shows its plugins alone, its count the forms shown; on a phone the «Category» dropdown does the same |
| The search | «swiss» finds the SNB by its description, «gecko daily limit» the CoinGecko account alone; the counts follow |
| The address | `?family=fx&q=swiss` opens the page filtered; each choice is a step of the history, Back returns |
| The «Calls» boxes | Five in a row on desktop, three and two at 768 px beside the menu, one per row on a phone |
| A member, through **Configure** | The four instance fields read only (`adminOnly`), the instance secret only set or unset; `results_limit` and a personal secret saved, then read back, the API never returning the secret |
| A member, the write | The `PATCH` sends the number as a number and the secret only in `secret_value`; `pluginSettings.saved` names the fields, never a value; then **Use the default** and **Clear**, saved, back to the default and unset |
| An administrator, through **Configure** | `mockprov`'s instance `api_key` saved and never shown again (**Replace** opens an empty field, then cancelled), then cleared |
| The shared settings group | The dialog shows the `mock` group's form below `mockprov`'s, with an «in group» row; Settings › Plugins lists neither |
| Search in the asset dialog | On a simulated stream (`page.route`), justETF reported `NOT_CONFIGURED` gets its «to configure» row and a 👑 result brings the legend; the row's **Configure** opens justETF's settings over the asset dialog, closed without saving |

Every `mockprov` field a test may write is recorded before its Save. After each test, whatever happened, the account
that wrote it clears it over the API; then the asset is deleted.

**Prerequisites**:

- the test users (`e2e_test_user` a member, `e2e_test_admin` an administrator);
- no environment variable sets a `mockprov` field on the lane (`LIBREFOLIO_MOCKPROV_API_KEY`,
  `LIBREFOLIO_PLUGIN_ASSET_MOCKPROV_*`);
- the justETF and Borsa Italiana search preferences of both users on their default.

The tab's rules without a browser are in the Vitest files listed in
[Plugin Settings › Tests](../architecture/patterns/plugin_settings/tests.md#tests).

```bash
./dev.py test front-utility plugin-settings
```

## 🛡️ CSP Collector (`csp-collector`) {: #csp-collector }

`layout/csp-collector.spec.ts` tests the enforced Content-Security-Policy of the lane and the
[CSP collector](e2e.md#csp-collector) that every spec carries. It runs on any lane, with service workers blocked so
that every document goes through the spec's own routes.

- **Read, never assumed**: the lane's profile (`GET /api/v1/system/instance`) and its frame protection
  (`X-Frame-Options`, or `frame-ancestors` with the listed origins). The same tests run on a self-hosted and on a managed lane, each held to its own half of the
  policy table.
- **Computed by the spec itself**: the policy a page must carry, from its own reading of the build (the hashes of the
  inline scripts, with its own HTML reader and Node's `crypto`), nothing of the backend's computation.
- **Added by the spec**: no policy on the app's pages. Only its synthetic documents, which never reach the server,
  are served under a report-only policy of its own.

| Test | What it checks |
|------|----------------|
| The pure logic | `cspCollectorEnabled` (off only with `E2E_CSP_COLLECTOR=0`), `isKnown` and `loadBaseline` of `e2e/fixtures/csp.ts`, on synthetic input, without a page |
| Matching | An entry knows a violation by its directive and blocked URI, on any line; by the path of the blocked address, whatever its origin and query; by its exact `sample` when it names one |
| The baseline's form | Every entry has its own `id`, a directive, exactly one of `blockedURI` and `blockedPath`, a `sample` only when not empty, a reason, an owner, no other key |
| The real baseline | It knows cheetah-grid's global probe by its exact sample, and nothing else: the address check of a link and an `eval` of other code stay unknown |
| The spec's own reading | The text of every inline script of any type (none in a comment, a `<title>` or a `<style>`), its `sha256` source (against CSP Level 2's published example), every inline event-handler attribute |
| The spec's own policy check | The parsing of a policy, the policies it accepts and the ones it refuses (a second field, a `default-src`, a missing, extra or out-of-order hash, `unsafe-inline`) |
| The lane's headers | Every page of the build and an SPA route carry one enforced policy, equal to the spec's own; a documentation page gets only the three directives that touch no script; a JSON answer gets none, or `frame-ancestors` alone; the report-only field wherever the lane sends one |
| A synthetic document | Served under its own report-only `script-src 'self'`: its inline script recorded once, field for field as the page saw it, and run all the same; unknown, and the test passes (`cspFailOnUnknown: false`) |
| Two documents in a row | A navigation: the violations of both recorded, the binding and the listener back with each document |
| An unknown violation | With `cspFailOnUnknown` at its default, the test fails at teardown: an expected failure (`test.fail()`), which Playwright reports passed only if it did fail |
| The sign-in page | `/` under the lane's policy reports no violation at all, as the page and the collector both saw it |
| The control | A script of the lane's origin probes the global object as cheetah-grid does: blocked, recorded with that probe's exact sample, known by `cheetah-grid-global-probe` alone, and the app's notice stays silent. The silence above was measured |
| The offline page | `/offline.html` loads with no violation, its script allowed by its hash; no page of the build has an inline event-handler attribute; its retry button loads it again, with no violation either |
| An injected script | A `<script>` added to the sign-in page's HTML, as a proxy would, does not run; the collector records an enforced `script-src-elem` violation; the app says so once, on the console and in the tab's `sessionStorage` |
| The kill switch | Runs only in a run started with `E2E_CSP_COLLECTOR=0`, where the tests that use the collector skip: no binding in the page, nothing recorded, nothing failed |

**Prerequisites**: populated DB and test users.

```bash
./dev.py test front-utility csp-collector
E2E_CSP_COLLECTOR=0 ./dev.py test front-utility csp-collector   # the run where the kill-switch test runs
```

## ☁️ Cloud Smoke (`cloud-smoke`) {: #cloud-smoke }

The main pages and the surfaces the managed profile's policies touch (the PDF preview, forms, frames), on a managed
lane: frame protection and the report-only policy for real, with the [CSP collector](e2e.md#csp-collector) failing on
any violation `e2e/csp-baseline.json` does not know.

**The specs**: thirteen, `CLOUD_SMOKE_SPECS` in `scripts/test_runner/_frontend_utility.py`, on desktop only (each
`<name>.spec.ts` under `frontend/e2e/`):

- `auth`, `files`;
- `layout/page-policy`, `layout/csp-collector`;
- `portfolio/dashboard`, `portfolio/risk-analysis`, `assets/asset-modal`, `brokers/brokers`;
- `transactions/transactions-table`, `transactions/tx-brim-import`;
- `settings/security-tab`, `settings/admin-users`, `ai-export/ai-export-panel`.

`layout/legal-and-managed` is not in the list: it has its own action (`legal-managed`) and runs on both kinds of
lane. Its tests of the lane's own answer (LGM-E-01, LGM-E-03) read the lane's profile first.

**Only when named.** Registered `named_only=True`, the action is left out of `front-utility all`, `all-frontend` and
`all`, their consolidated pass included (see [Registry Entry Shape](runner_architecture/registry.md#registry-entry-shape)).

**Only on a managed lane.** It refuses to start unless the lane's `LIBREFOLIO_PROFILE` is `managed`, with an error
that says to add `--lane-setting LIBREFOLIO_PROFILE=managed`. That flag belongs to `./dev.py test` and goes before
the category (see [Lane Settings](lanes.md#lane-settings)).

**Prerequisites**: that lane, a populated DB and the test users.

## 🔑 Sign-in Round (`auth-oidc-round`) {: #auth-oidc-round }

Whole sign-ins in a real browser, through the lane's own [fake provider](../architecture/security/sign-in-provider.md#fake-provider):

- an invitation opens an account and is spent; once its session ends, the login page says why, and the button brings
  the same person back;
- an administrator's link joins an existing account to the provider, which then signs it in;
- Profile links an account after its password, and unlinks it; an account without a password takes its new email address
  from the provider;
- a refusal at the provider comes back explained.

`auth-oidc` covers the login page of an instance with a provider on the default lane, with the instance's answer
replaced for that page; `sso-account` does the same for Profile, Users and Global Settings.

**Only when named, only on its own lane.** The action stops with an error, before any build, unless the lane's public
address and issuer are its own: a test never signs in through a real provider. The error writes out the settings to
add. It runs with one worker, since the fake provider keeps its key in one server process.

```bash
./dev.py test --test-port 6181 --data-dir /tmp/lane-o \
  --lane-setting LIBREFOLIO_PUBLIC_URL=http://localhost:6181 \
  --lane-setting LIBREFOLIO_OIDC_ISSUER=http://localhost:6181/test-lane/oidc \
  --lane-setting LIBREFOLIO_OIDC_CLIENT_ID=librefolio \
  front-utility auth-oidc-round
```

## 🚀 Running

```bash
# Run all front-utility tests
./dev.py test front-utility all

# List the units (actions), each with its description
./dev.py test front-utility --help

# List the Playwright tests of every unit, without running them (Vitest files are not listed)
./dev.py test front-utility all --list

# Run a single action
./dev.py test front-utility auth

# Run with visible browser
./dev.py test front-utility all --headed

# The cloud smoke: on any lane only when named (no "all" runs it); it needs a managed lane, whose flag goes before the category
./dev.py test --lane-setting LIBREFOLIO_PROFILE=managed front-utility cloud-smoke
```

## 📂 Test Location

The specs live under `frontend/e2e/`: at its root, and in `layout/`, `settings/`, `tools/` and `docs/`. The few
named on this page:

```text
frontend/e2e/
├── auth.spec.ts                  # Login, register, logout
├── auth-links.spec.ts            # Invitation and password-reset link pages
├── auth-oidc.spec.ts             # The login page with a sign-in provider
├── auth-oidc-round.spec.ts       # Whole sign-ins, on a lane with the fake provider
├── settings.spec.ts              # Settings tabs and profile
├── settings/
│   ├── admin-users.spec.ts       # The Users tab (administrators)
│   ├── sso-account.spec.ts       # Profile, Users, Global Settings with a provider
│   ├── settings-addresses.spec.ts # The addresses of the Settings tabs
│   └── plugin-settings.spec.ts   # Settings › Plugins and «Configure»
├── layout/
│   ├── csp-collector.spec.ts     # The enforced policy and the CSP collector
│   └── legal-and-managed.spec.ts # Legal notice, managed profile
├── files.spec.ts                 # File upload and management
├── select-components.spec.ts     # Dropdown and search select
└── image-crop.spec.ts            # Image editing modal
```
