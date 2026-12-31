# 🔗 Account Link Pages {: #link-pages }

Five routes open the single-use links of the accounts. Three share the inspection flow below: the invitation and the
password reset, which an administrator issues from the API or the command line
([Registration, Invitations and the Admin API](../../../../architecture/access_control/index.md#registration)), and the setup
link of the [initial administrator](../../../../architecture/access_control/initial_admin.md#initial-admin), which the startup issues
and `./dev.py user setup-link` replaces. The other two, [`/verify-email` and `/confirm-email-change`](#link-pages-email),
are the links of the email flows.

The cards these pages draw are on [Link page cards](link-cards.md).

---

## 🗺️ The three inspected links

| | `/invite#token=…` | `/reset-password#token=…` | `/setup#token=…` |
|---|---|---|---|
| Route | `routes/invite/+page.svelte` | `routes/reset-password/+page.svelte` | `routes/setup/+page.svelte` |
| Page `data-testid` | `invite-page` | `reset-password-page` | `setup-page` |
| Token inspected as | `invite` | `password_reset` | `admin_setup` |
| Valid link | `RegisterCard` in [invitation mode](sign-in-cards.md#registercard): `inviteToken`, then `initialEmail` and `grantsAdmin` from the inspection. While the mode in force is `disabled`, the page shows `closed`: the server would refuse the invitation | `ResetPasswordCard` for the `username` of the inspection | [`SetupCard`](link-cards.md#setupcard) for the `username` of the inspection. The registration mode plays no part: setting up the administrator is not a registration |
| Success | The [message of `RegisterCard`](sign-in-cards.md#registercard), with its tone, goes to `setAuthFlash()` | `ondone`: `setAuthFlash()` with `auth.resetPassword.done` | `ondone`: the setup answered like a login, session cookie included; the page awaits `auth.checkAuth()`, so the auth store holds the administrator, and leaves no flash |
| Then | `goto('/')`: the login page shows the message in `login-success` | The same | `goto('/dashboard')`: the `(app)` layout's bootstrap and gate take over, Welcome first ([From login to the first guide](../../../onboarding/login-to-first-guide.md#layout-gate)) |

All five link pages are outside the `(app)` group: they need no session, and none runs an auth check on mount
(`/setup` runs one once its setup has signed the administrator in). They are not prerendered, so the backend serves
them through the SPA fallback (`200.html`).

- **The instance configuration.** `/invite` loads it (`instanceConfig.load()`) in parallel with the inspection, to know
  whether the mode is `disabled`; a valid invitation opens the form in mode `invite`, which is exactly what that mode
  asks for.
- `/reset-password` and `/setup` ask for it on mount without waiting: only the rules of
  [`PasswordStrength`](passwords.md#passwordstrength) depend on it, and they follow the answer when it arrives.

```mermaid
flowchart TD
    Open["Link opened: token in the fragment"] --> Take["takeLinkToken()"]
    Take -->|"no token, or blank"| Missing["LinkStatusCard: missing"]
    Take --> Inspect["inspectLinkToken()<br>POST /auth/tokens/inspect"]
    Inspect -->|"request failed"| Error["LinkStatusCard: error, Retry"]
    Inspect -->|"not valid"| Status["LinkStatusCard: expired, consumed,<br>revoked or unknown"]
    Inspect -->|"invitation, registration disabled"| Closed["LinkStatusCard: closed"]
    Inspect -->|"valid"| Form["RegisterCard, ResetPasswordCard<br>or SetupCard"]
    Form -->|"/invite, /reset-password"| Flash["setAuthFlash(), goto /"]
    Form -->|"/setup, signed in"| Enter["auth.checkAuth(), goto /dashboard"]
```

## 🤝 What the pages share

`/verify-email` and `/confirm-email-change` take the token the same way ([below](#link-pages-email)).

- **The token.** `onMount` calls `takeLinkToken(new URL(window.location.href), replaceAddress)`: the token comes from
  the fragment, the address bar gets the bare path at once, and the page keeps the token in memory only. Why the
  fragment: [Links in Use](../../../../architecture/security/account-token-links.md#account-token-links).
- **A link pasted into a tab already on the page** changes only the fragment and loads nothing. The page listens to
  `hashchange`, takes the new token the same way and checks it again; the listener goes with the page.
- **No referrer.** `<svelte:head>` adds `<meta name="referrer" content="no-referrer">`: a link followed from the page
  sends no `Referer`.
- **The frame.** `AnimatedBackground`, then [`AuthPageFrame`](link-cards.md#authpageframe-and-authcard) with the page's
  test id, around either the form or a [`LinkStatusCard`](link-cards.md#linkstatuscard), whose **Retry** runs the
  page's check again.
- **A link that stops working before the form is sent** (used meanwhile, or replaced by a newer link) makes
  `ResetPasswordCard` or `SetupCard` call `oninvalid`, and the page shows `unknown`.
- **A `401` stays on the page**: the API client does not send it to the sign-in page, which would lose the token. See
  [A 401 on a link page](#link-page-401).

### 🆕 Where a new link comes from {: #new-link-hint }

Under the message of a dead link, `/invite` and `/reset-password` keep
`LinkStatusCard`'s default line, `auth.link.askAdmin`. `/setup` passes the `hintKey` and `supportHref` of
`setupLinkNotice()` (`expiredSetupNotice.ts`), since no administrator exists yet to ask:

| Instance | Link | Line | Support link |
|---|---|---|---|
| Self-hosted | any dead link | `auth.setup.newLinkHint`: ask the hosting provider, or run `dev.py user setup-link` | — |
| Managed | `consumed` | `auth.setup.usedManagedHint`: sign in, or use **Forgot Password?** | — |
| Managed | `expired` | `auth.setup.expiredManagedHint`: a new link arrives by itself, or ask support | ✅ |
| Managed | `revoked`, `unknown`, `missing` | `auth.setup.newLinkManagedHint`: ask support | ✅ |

- The support link (`link-status-support`) goes to the instance's `support_url`, when it has one.
- A managed instance never shows the command: nobody there can run it. So there is no line until the server has said
  which instance this is; if that request fails, the line is the self-hosted one, which also names the hosting provider.

---

## 📧 The email link pages {: #link-pages-email }

`/verify-email#token=…` (`routes/verify-email/+page.svelte`, `verify-email-page`) and `/confirm-email-change#token=…`
(`routes/confirm-email-change/+page.svelte`, `email-change-page`) do not use `inspectLinkToken()` or `LinkStatusCard`.
Both read the token with `takeLinkToken()`, listen to `hashchange`, add the no-referrer meta and sit in
`AuthPageFrame` with their own card; only the owner's click spends the token.

| | `/verify-email` | `/confirm-email-change` |
|---|---|---|
| Card | `VerifyEmailCard` | `EmailChangeCard` |
| On opening | Nothing is asked: a link is `ready`, none is `missing` | `POST /email/email-change/check` (`checkEmailChangeLink()`), which spends nothing: `ready` (with the new address), `signin`, `otheraccount`, or a dead link's status |
| The click | `confirmEmailVerification(token)`; then `setAuthFlash()` with `email.verification.verified` and `goto('/')` | `confirmOwnerEmailChange(token)`; if the answer says `sessionKept`, a toast and `goto` to the Profile tab, otherwise `setAuthFlash()` with `email.emailChange.changed` and `goto('/')` |
| A kept token | None | For `signin` and `otheraccount` the token waits in this tab's `sessionStorage` (`lf-email-change-link`) while the user signs in again, and is read once on return when the address has no `#token` |

Backend side of both: [Email Verification](../../../../backend/email/verification-frontend.md#verification-frontend) and
[the change-check endpoint](../../../../backend/email/api.md#api-email-change-check).

---

## 🚧 A 401 on a link page {: #link-page-401 }

The response interceptor of `lib/api/zodios-client.ts` sends a `401` to the sign-in page, carrying the page to come
back to (`goto(loginUrl(pathname + search))`), except in three cases:

- on `/`, where the sign-in already is, and where a failed sign-in answers `401` too;
- on the anonymous pages of a link: `isLinkPage()` is true when `window.location.pathname` is exactly `/setup`,
  `/invite`, `/reset-password`, `/verify-email` or `/confirm-email-change` (`LINK_PAGES`), with or without a trailing
  slash. The query plays no part (`/setup?lang=it` stays); `/setup/extra`, `/invites` or `/setup-something` still go
  to the sign-in;
- after a sign-out the user asked for (`isSignOutRequested()`): the requests still in flight answer `401`, and the
  sign-out opens the plain login itself.

The calls of a link page are public, so a `401` there is the
[instance block](../../../../architecture/security/instance-block.md#instance-block) refusing an anonymous caller, and the sign-in
would lose the token, already out of the address bar. The page handles the answer itself:

- `SetupCard` shows `setup-blocked`;
- `RegisterCard` on `/invite` shows `auth.instanceBlocked` ([Registration errors](sign-in-cards.md#registration-errors));
- `/verify-email` shows its own failure, with **Retry**.

The `423` `instance_blocked` handling holds on those pages too: it turns
[`instanceBlock`](../../../state/app-state/instance-block.md#instance-block) on.
