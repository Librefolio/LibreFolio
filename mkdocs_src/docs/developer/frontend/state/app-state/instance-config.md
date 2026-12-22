# 🏢 Instance configuration {: #instance-config }

`instanceConfig` (`lib/features/instance/instanceConfig.svelte.ts`, Svelte 5 runes) holds the public configuration of
the instance: the answer of `GET /api/v1/system/instance`, the same for whoever asks and readable without a session
(backend side: [Public instance configuration](../../../architecture/settings/public_instance.md#public-instance-configuration)).
Paths are relative to `frontend/src/`.

```ts
import {instanceConfig} from '$lib/features/instance/instanceConfig.svelte';
import {managedConfirmed, selfHostedConfirmed} from '$lib/features/instance/profile';

await instanceConfig.load();
instanceConfig.config.profile; // 'selfhosted' | 'managed': never compared by hand (the gate), see the helpers
selfHostedConfirmed(); // true once the server answered on this page load, and said 'selfhosted'
managedConfirmed(); // the same for 'managed'; both false until the answer
instanceConfig.config.accounts.registration_mode; // 'open' | 'invite' | 'disabled'
instanceConfig.config.accounts.registration_locked; // true while LIBREFOLIO_REGISTRATION pins it
instanceConfig.config.accounts.first_account_open; // true while the instance has no account (optional: absent reads as false)
instanceConfig.config.accounts.password_rules; // [{code, value}]: the password rules (optional: absent or empty, PasswordStrength assumes DEFAULT_PASSWORD_RULES)
instanceConfig.config.legal?.terms_url; // the terms of service of the instance, or null (optional: absent until the answer)
instanceConfig.config.client_log_level; // 'error' | 'debug': how much the console says about failed API calls (optional: absent reads as 'error')
```

---

## 🔄 Loading {: #loading }

- **When.** The `(app)` layout calls `void instanceConfig.load()` at the top of its `onMount`, before the auth check,
  and does not wait. Pages outside the layout call it too: `LoginCard` and
  [`AuthPageFrame`](../../components/features/auth/link-cards.md#authpageframe-and-authcard) on mount (so every sign-in page has
  it, `/verify-email` included), and the `/invite` page, which waits for it with the inspection of its link
  ([Account Link Pages](../../components/features/auth/link-pages.md#link-pages)).
- **One request per page load.** Concurrent and later calls share the same request; `load({force: true})` asks again,
  and `fetchConfig` replaces the API call (tests). After saving `registration_mode`, `GlobalSettingsTab` and
  `UsersTab` force it through `refreshRegistrationConfig()` (`lib/features/settings/registrationMode.ts`).
- **Never blocking.** `config` is always the configuration in force: `DEFAULT_INSTANCE_CONFIG` until the server
  answers, then its last answer. A failed request changes nothing but `failed`, and the next `load()` retries. Only
  the latest request writes its answer (a generation counter), so a forced reload outruns an older one.
- **Getters**: `config`; `loaded`, true once the server answered on this page load; `failed`, true when the last
  request failed.
- **Type**: `InstanceConfig` is `z.infer<typeof schemas.InstanceConfigResponse>` from the generated client, so a field
  added to the backend response appears after `./dev.py api sync`.

**The default** is a self-hosted instance where anyone may register,
`{profile: 'selfhosted', accounts: {registration_mode: 'open', registration_locked: false}}`, without the optional
`first_account_open` and `password_rules`. `PasswordStrength` then checks `DEFAULT_PASSWORD_RULES`
(`lib/features/auth/passwordRules.ts`: at least 8 characters, an upper case, a lower case, a digit, a special sign).

---

## 👤 Readers of `accounts` {: #readers-accounts }

| Reader | What it reads |
|:-------|:--------------|
| `LoginCard` | **Register here** once the request settled (`loaded` or `failed`), while `registration_mode` is `open` or `first_account_open` is true. A failed request keeps the default `open`; a registration the server refuses gets its own message |
| `/invite` page | `closed` while `registration_mode` is `disabled` |
| `GlobalSettingsTab` | The select locked, showing the mode in force, while `registration_locked` |
| `UsersTab` | No invitation while `registration_mode` is `disabled`; a reason naming the variable while `registration_locked` |
| [Open-registration warning](../../components/features/auth/after-login.md#open-registration-notice) | `registration_mode` and `registration_locked`, only once `loaded`: the default says `open`, and an invite-only instance would show the warning until the answer |
| [`PasswordStrength`](../../components/features/auth/passwords.md#passwordstrength) | The checklist and its `valid` from `password_rules` (`DEFAULT_PASSWORD_RULES` while absent or empty) |

`PasswordStrength` does not load the configuration: the page around it does. `/reset-password` and `/setup` ask for it
on mount without waiting, so the checklist switches to the server's rules when they arrive and a slow request never
delays the form.

---

## 🏷️ Readers of `profile` {: #readers-profile }

The helpers of `lib/features/instance/profile.ts` are the one place that tests the profile:

- `selfHostedConfirmed()` is true once the server answered on this page load (`loaded`) and said `selfhosted`;
  `managedConfirmed()` is the same for `managed`.
- Until the answer both are false, although `DEFAULT_INSTANCE_CONFIG` says `selfhosted`. A reload that fails after an
  answer leaves that answer confirmed.
- What a hosting provider's customers must not get waits for `selfHostedConfirmed()`: a managed instance never shows
  it while its answer is in flight, nor after a request that failed before any answer. What only a managed instance
  shows waits for `managedConfirmed()`.
- They are reactive (read them in a template or a `$derived`) and live in their own module rather than on the store:
  they read only `loaded` and `config`, so test files that replace the store with `vi.mock` keep working.

| Reader | Rule |
|:-------|:-----|
| `donationsVisible()` (`lib/features/support/donations.svelte.ts`) | Returns `selfHostedConfirmed()`: the one rule of the coffee links. `Header` (`header-donate-link`), `HelpMenu` (`help-donate-link` and its divider), [`AuthPageFrame`](../../components/features/auth/link-cards.md#authpageframe-and-authcard) (`auth-donate-link`) and `SupportActions` (the coffee and the «Or share» divider, in the [About tab](../../components/features/settings/about.md#abouttab) and the donation popup) draw the coffee only while it is true; the share buttons stay |
| `checkForNewerRelease()` (`lib/features/update-check/updateCheck.ts`) | The administrators' check at sign-in awaits `instanceConfig.load({force: true})`, then returns `null` unless `selfHostedConfirmed()` with `update_check_enabled` on, with no request and no cache write ([Container Image Check](../../../architecture/security/deployment.md#container-image-check)) |
| [`ForgotPasswordCard`](../../components/features/auth/sign-in-cards.md#forgotpasswordcard) | `forgot-ask-admin` while `managedConfirmed()`; the server commands once the answer is in and is not `managed`; neither while pending. A request that failed before any answer (`failed` true, `loaded` false) draws `forgot-ask-admin` and no command (test FPM-08), reading `loaded` and `failed` itself |
| `AssetSearchAutocomplete` | The GitHub fallback of «Let us know» only while `selfHostedConfirmed()` ([Asset Search & Link-Finder](../../../backend/assets/search_link_finder.md)) |
| `ChangelogModal` | **Check for updates** (`changelog-check-update`) only while `selfHostedConfirmed()`; with `update_check_enabled` off, only for administrators |
| `/setup` page, `PluginSettingsForm`, `BackupCleanupPanel` | Pass `managedConfirmed()` to what they show: the unusable-link notice (`setupLinkNotice`), a plugin card's problem (`cardProblem`), the cleanup panel |

The donation popup never comes on a managed instance: the backend decides it
([Deferred popups](../../onboarding/deferred-popups.md#deferred-popups)). The static offline page (`frontend/static/offline.html`,
served by the service worker when a navigation fails) reads no configuration: its coffee link shows on every instance.

### 🚧 The profile gate {: #profile-gate }

`frontend/src/instanceProfile.gate.test.ts` keeps `profile.ts` the only source that compares a profile with
`'selfhosted'` or `'managed'`:

- It parses every product `.ts` and `.svelte` file under `src` (TypeScript's syntax tree for a module, Svelte's for a
  component: scripts and every markup expression), skipping tests, mocks and the generated API clients.
- It fails on `===`, `!==`, `==` or `!=` between a `profile` (member or variable) and one of the two values, in either
  order, and on a `case` of a `switch` on it. Call a helper, or add one to `profile.ts`.
- Its forms are a floor: it does not follow an alias, a constant holding the value, or a lookup keyed by the profile.

**Tests.** `./dev.py test front-utility core-unit` runs `profile.test.ts` (PRF-01…08: both helpers false before any
request, in flight and after a failed first request; true for the profile answered, kept after a failed reload,
following a reload that answers the other one; reactive inside an effect), the gate, `donations.test.ts` and
`updateCheck.managed.test.ts`. `./dev.py test front-utility component-unit` runs `Header.managed.test.ts`,
`HelpMenu.managed.test.ts`, `SupportActions.managed.test.ts` and `ChangelogModal.managed.test.ts`, with those of
`AuthPageFrame` and `ForgotPasswordCard` ([Authentication Components](../../components/features/auth/index.md)): each before
the answer, once it says `selfhosted` and once it says `managed`.

---

## 📜 Other fields {: #other-fields }

- **`legal`**: `LegalNotice` and `LegalLinks` ([Settings Components](../../components/features/settings/about.md#legal-notice))
  draw each link only while its address is set. The default has no `legal`: until the answer, the notice shows
  without links.
- **`client_log_level`**: read by the store itself. Each answer that lands calls
  `setApiConsoleLevel(client_log_level ?? 'error')` (`lib/api/apiErrorConsole.ts`); a failed or superseded request
  sets nothing, so the level is `error` until the first answer
  ([The Browser Console](../../../architecture/security/logs-and-output.md#browser-console)).
- **`support_url`, `email`, `restore_interrupted`**: read by their features (`CheckHelp`, `sendLinkApi.ts`,
  `AwaitingRestoreGate`).
