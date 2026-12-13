# 🧩 Helper Modules {: #auth-modules }

The plain TypeScript modules of `lib/features/auth/`, used by the cards and the link pages. Their tests are listed on
the [overview](index.md).

| Module | Exports | Role |
|---|---|---|
| `linkToken.ts` | `takeLinkToken(url, replace)`, `inspectLinkToken(token, purpose)`; types `LinkPurpose`, `InspectedLinkPurpose`, `LinkInspection`, `LinkPageStatus` | Reads and inspects a link's token (details below) |
| `addressBar.ts` | `replaceAddress(path)` | Puts `path` in the address bar with SvelteKit's `replaceState`, which keeps the router in step; before the router has started, `history.replaceState` |
| `authFlash.ts` | `setAuthFlash(message, tone?)`, `takeAuthFlash()`, `takeAuthFlashTone()`; type `AuthFlashTone` | A message for the login page, with a tone (`success` by default, or `warning`). Each `take…` returns its value once, then `''` or `success`. Memory only: a reload of the login page shows nothing |
| `registrationErrors.ts` | `describeRegistrationError(error)`; type `RegistrationErrorText` | See [Registration errors](sign-in-cards.md#registration-errors) |
| `expiredSetupNotice.ts` | `setupLinkNotice(status, managed, supportUrl)`; type `SetupLinkNotice` (`{hintKey, supportHref}`) | What `/setup` shows under a dead link ([Where a new link comes from](link-pages.md#new-link-hint)); the support link is a `mailto:` or an http(s) address from `support_url` |
| `emailCase.ts` | `emailFold(address)`, `sameEmail(first, second)` | Email addresses compared as the server compares them: A–Z folded to a–z, every other character as written, nothing trimmed |
| `localHost.ts` | `isLocalHost(hostname)` | Whether the browser reached the instance through a local host: see [The local hosts](after-login.md#local-hosts) |
| `openRegistrationNotice.svelte.ts` | `OPEN_REGISTRATION_NOTICE_ID`, `openRegistrationNoticeFor(state)`, `startOpenRegistrationNotice(dependencies?)`; types `OpenRegistrationNoticeState`, `OpenRegistrationNoticeDependencies` | The [open-registration warning](after-login.md#open-registration-notice): the pure decision and the watcher the app bootstrap starts |
| `passwordRules.ts` | `PasswordRule` (`{code, value?}`), `DEFAULT_PASSWORD_RULES`, `RULE_UI_KEYS`, `ruleMet(rule, password)`, `unmetRules(password, rules)` | The app's half of the [password rules](../../../../architecture/security/passwords.md#password-rules) (details below) |

---

## 🎟️ linkToken.ts

- **`takeLinkToken(url, replace)`** returns the `token` parameter of the fragment, `null` when there is none or it is
  blank, and calls `replace(url.pathname)` once whenever the fragment has a `token` parameter. A `token` in the query
  string is not read.
- **`inspectLinkToken(token, purpose)`** calls `POST /auth/tokens/inspect`.
- **`LinkPurpose`** is `invite` or `password_reset`, the links an administrator shares (`LinkShare`, the email
  sender). `inspectLinkToken` takes an **`InspectedLinkPurpose`**, which adds `admin_setup`, the setup link of the
  initial administrator.

---

## 🔐 passwordRules.ts

Pure: no store, no request.

- **`DEFAULT_PASSWORD_RULES`**: `min_length` 8, `uppercase`, `lowercase`, `digit`, `special`. They hold until the
  server answers.
- **`RULE_UI_KEYS`** maps each code the app knows to its i18n key: `min_length` → `minLength`, `uppercase` →
  `hasUppercase`, `lowercase` → `hasLowercase`, `digit` → `hasNumber`, `special` → `hasSpecial`.
- **`ruleMet(rule, password)`** checks with the server's classes — `\p{Lu}`, `\p{Ll}`, `\p{Nd}`, a symbol
  `[^\p{L}\p{N}\s]`, the length in code points — and returns `null` for a code it does not know.
- **`unmetRules(password, rules)`** gives the known codes a password misses, in the order of `rules`.

`PasswordStrength` draws them: see [PasswordStrength](passwords.md#passwordstrength).
