# 🧱 Link Page Cards

The frame and the cards of the [account link pages](link-pages.md#link-pages): `AuthPageFrame` and `AuthCard`,
`LinkStatusCard` for a link that cannot be used, and the two password forms, `ResetPasswordCard` and `SetupCard`. All
in `lib/features/auth/`.

---

## 🧱 AuthPageFrame and AuthCard {: #authpageframe-and-authcard }

**`AuthPageFrame.svelte`** is the page around an access card: the bar at the top right, the container that centres
the card in a column, and the compact legal notice under the card. Props: `testId`, put on the container, and the
`children` snippet.

| Page | `testId` |
|---|---|
| Login (with the registration and **Forgot Password?** cards) | `login-page` |
| `/invite` | `invite-page` |
| `/reset-password` | `reset-password-page` |
| `/setup` | `setup-page` |
| `/verify-email` | `verify-email-page` |
| `/confirm-email-change` | `email-change-page` |

- **The background.** The page renders `AnimatedBackground` outside the frame, so it does not restart when the page
  swaps its loading state for the card.
- **The instance configuration.** The frame calls `instanceConfig.load()` on mount, not forced: the pages that load it
  share the request, and `/verify-email`, which does not, gets it too.
- **The bar** (`auth-page-controls`): the Buy Me a Coffee link (`auth-donate-link`) only while
  [`donationsVisible()`](../../../state/app-state/instance-config.md#instance-config) is true, once the server answered and said
  `selfhosted`; then `ThemeToggle`, `LanguageSelector` and `HelpMenu`, whose own coffee item follows the same rule.
- **The legal line** (`auth-legal-links`): [`LegalLinks`](../settings/about.md#legal-notice), centred under the card:
  the short disclaimer, then the instance's terms of service and privacy policy when it sets them.

**`AuthCard.svelte`** is the card: the brand header (logo and name), then the body. Props: `testId` and `children`;
any other attribute lands on the card, such as `LinkStatusCard`'s `data-status`. `LinkStatusCard`,
`ResetPasswordCard` and `SetupCard` are built on it; `LoginCard`, `RegisterCard` and `ForgotPasswordCard` write the
same frame by hand, with small spacing differences.

---

## 🚦 LinkStatusCard {: #linkstatuscard }

What a link page shows instead of its form. The card is `link-status`, with the status in `data-status`; the message
is `link-status-message`.

| Prop | Role |
|---|---|
| `status` | A `LinkPageStatus` (table below) |
| `onretry` | Optional: draws `link-status-retry` (`common.retry`), only with `error` |
| `hintKey` | Optional: the line under the message of a dead link, `link-status-hint`; default `auth.link.askAdmin`, `null` for no line |
| `supportHref` | Optional: draws a support link (`link-status-support`, `auth.setup.supportLink`) under the hint of a dead link; none, no link |

| `status` | When | Message | Hint |
|---|---|---|---|
| `checking` | The inspection is running | `common.loading` | — |
| `expired` | The link has expired | `auth.link.expired` | ✅ |
| `consumed` | The link was used | `auth.link.consumed` | ✅ |
| `revoked` | The link was withdrawn (list below) | `auth.link.revoked` | ✅ |
| `unknown` | An unknown token, a token of another purpose, or a reset or setup refused with `TOKEN_INVALID` | `auth.link.unknown` | ✅ |
| `missing` | No `token` in the fragment, or a blank one | `auth.link.missing` | ✅ |
| `closed` | A valid invitation while registration is `disabled` | `auth.registrationDisabled` | — |
| `error` | The inspection request failed | `auth.link.checkFailed` | — |

A link is `revoked` ([Revocation](../../../../architecture/security/account-tokens.md#account-token-revocation)) when:

- an administrator revoked the invitation;
- a newer reset or setup link replaced it;
- its account changed while waiting for its setup — set up another way, or given a new address — or was deactivated,
  which cancels its link;
- the setup that refused it retired it, its account being set up already.

The hint is drawn for the five statuses marked ✅ and no other, whatever the page passed; which `hintKey` each page
passes is in [Where a new link comes from](link-pages.md#new-link-hint). `link-status-goto-login` (`auth.backToLogin`)
is always there and goes to `/`.

---

## 🔑 ResetPasswordCard {: #resetpasswordcard }

The form of a reset link: the new password, twice, for one account.

- **Props**: `token`, `username`, `ondone`, `oninvalid`. `username` is shown in `reset-password-account` and carried
  by a hidden username field for password managers (see the [contract](passwords.md#password-manager-contract));
  `null` draws neither.
- **Test ids**: `reset-password-modal` (the card), `reset-password-form`, `reset-password-new`,
  `reset-password-confirm`, `reset-password-submit`, `reset-password-error`.
- **The rules are the app's own**: the card binds `PasswordStrength`'s `valid` (`bind:valid={rulesMet}`). While the
  rules are not met, or the two fields differ, the submit shows `auth.validation.passwordTooWeak` or
  `auth.validation.passwordsNoMatch` and sends nothing. The server applies the same
  [password rules](../../../../architecture/security/passwords.md#password-rules) before it reads the link.
- **The request**: `POST /api/v1/auth/password-reset` with `{token, new_password}`, the password exactly as typed.

| The answer | The card |
|---|---|
| Success | Calls `ondone` |
| `400` `TOKEN_INVALID` | Calls `oninvalid` |
| `400` `PASSWORD_TOO_WEAK`, or `422` | `auth.validation.passwordTooWeak` |
| Anything else | `auth.resetPassword.failed` |

---

## 👑 SetupCard {: #setupcard }

The form of the setup link of the [initial administrator](../../../../architecture/access_control/initial_admin.md#initial-admin):
the password of the account the link sets up, twice. Built like [`ResetPasswordCard`](#resetpasswordcard), on
`AuthCard`, with the same props, the same rules check and the same hidden username field.

- **Test ids**: `setup-card` (the card), `setup-form`, `setup-account`, `setup-new`, `setup-confirm`,
  `setup-submit`, `setup-error`, `setup-blocked`.
- **The request**: `POST /api/v1/auth/setup` (`setup_admin_api_v1_auth_setup_post`) with `{token, new_password}`, the password exactly as
  typed; the submit is disabled while it runs. A success answers like a login, session cookie included: the administrator is
  signed in.

| The answer | The card |
|---|---|
| Success | Calls `ondone` |
| `400` `TOKEN_INVALID`: the link was used, expired or revoked meanwhile; or its account is already active, another of its setup links was consumed, or the links were retired | Calls `oninvalid`; the page shows `unknown` |
| `400` `PASSWORD_TOO_WEAK`, or `422` | `auth.validation.passwordTooWeak` in `setup-error`, never the server's English |
| `401`, or `423` with `detail.code` `instance_blocked` (`isInstanceBlockedError()`): the [instance is blocked](../../../../architecture/security/instance-block.md#instance-block) — `401` without a session, `423` with another account's session | `auth.setup.blocked` in `setup-blocked`, and `setup-submit` disappears: every setup is refused until the hosting provider lifts the block. Neither callback runs |
| Anything else, a request that never reached the server and a `423` with another code included | `auth.setup.failed` in `setup-error`; the form stays, for another try |
