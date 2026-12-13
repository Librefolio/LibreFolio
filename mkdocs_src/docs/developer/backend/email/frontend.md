# 🖥️ Email in the Frontend

The frontend of email lives in `frontend/src/lib/features/email/`, its texts in
`frontend/src/lib/features/email/i18n/`. This page covers the Email tab of the settings and the two components that put
the emailed links in front of people: «Send by email» and the «forgot password» form. The verification page and notice
are in [Verification Frontend](verification-frontend.md).

| File | Role |
|------|------|
| `emailApi.ts` | The seam over the generated client for the Email tab, and the shared readers of a refusal |
| `emailLinks.ts` | The check of the links' base from the browser |
| `emailText.ts` | Every code to a whole i18n key, every state to whole classes of the theme roles |
| `publicUrlExample.ts` | The example value of the two `LIBREFOLIO_PUBLIC_URL` check messages |
| `EmailSettingsTab.svelte` | The tab body, in Svelte 5 runes |
| `sendLinkApi.ts`, `SendLinkByEmail.svelte` | «Send by email» ([below](#send-by-email)) |
| `forgotPasswordApi.ts`, `forgotCooldown.ts`, `ForgotPasswordEmailForm.svelte` | The «forgot password» form ([below](#forgot-form)) |
| `verificationApi.ts`, `VerifyEmailCard.svelte`, `VerificationNotice.svelte` | Email verification ([Verification Frontend](verification-frontend.md)) |
| `emailChangeApi.ts`, `EmailChangeCard.svelte` | The page of an email change link, `/confirm-email-change` ([The Email Link Pages](../../frontend/components/features/auth/link-pages.md#link-pages-email)) |

---

## 🖥️ The Email Tab {: #email-tab }

The tab shows the state of email to an administrator, checks the links' base from the browser and sends the test
email. Its modules are described [below](#email-tab-modules).

### 👁️ What the Tab Does

- **On mount** it reads `GET /email/status`; a failure shows `email.loadError`, above the last state read if there is
  one. Only the latest read writes: an older answer never replaces a newer one. `data-busy` (and `aria-busy`) is
  `true` while a request runs, the status or the test email.
- **The state**: a badge (`email.state.*`), then the explanation for `off`; for `invalid`, the message of the problem
  with its `{variable}` and the reminder to restart; for `ready`, the budget — `email.budget.remaining`, or
  `email.budget.spent` with the minutes to wait when none is left.
- **The checks**: one line for each check that is not `ok`, except `email.smtp`, whose problem the state already
  explains. That leaves the plain-text warning and the `email.links` notice, `info` or `warning`.
- **The test email**, in `ready` only. The button is disabled while any request runs, the status read again included,
  so one click sends one email. The outcome shows below it, `role="status"` or `role="alert"`, rendered from the
  stored outcome so that it follows a change of language; then the tab reads the status again, so the budget follows.
- **Its events**: each test outcome is also an app event, through `notify()` without a toast since the outcome is
  already on screen: `email.test.sent` with the `language`, or `email.test.failed` with the failure fields.
- **The guide**: the header's `DocsLink` (`email-docs`) opens `admin/email/`, the administrator's guide.

### 🔗 The Check of the Links' Base

When the state is `ready` and `links.ready`, the block `email-links` (`data-base`) shows `email.links.base` with the
base (`email-links-base`), then the line of the check (`email-links-probe`, `aria-live="polite"`, `data-outcome` set to
`checking` or the outcome). Without a base — email `off` or `invalid`, or `links` not ready — nothing is shown or
checked.

- **Check again**: a warning outcome adds **Check again** (`email-links-recheck`), which runs the check once more.
- **Once per base**: the status read again after a test email keeps the same base, and nothing is checked again.
- **The latest check writes**: a generation counter drops an older check when «Check again», a new base or leaving the
  tab overtakes it.
- **Its events**: each finished check is notified as `email.links.checked` with `{outcome}`, without a toast.
- **Its busy state**: the block has its own `data-busy` and `aria-busy` while the check runs; the tab's `data-busy`
  covers the status and the test email only.

### 🧪 Test Hooks

A `data-testid` on each part (`email-tab`, `email-state`, `email-problem`, `email-budget`, `email-check`,
`email-links`, `email-links-base`, `email-links-probe`, `email-links-recheck`, `email-test-button`,
`email-test-outcome`…) and the values a test checks as `data-*` attributes: `data-state`, `data-problem`,
`data-variable`, `data-remaining`, `data-max`, `data-check-id`, `data-severity`, `data-base`, `data-outcome`.

### 🌍 Its Texts

The texts are a subsystem source of the frontend catalogue ([The Sources](../../frontend/i18n/catalogue.md#sources)): its
`prefixes.txt` owns `email`, and the four languages hold the same keys. They cover:

- the tab, the states, the ten problem codes and `unknown`, the budget, the test email and its errors;
- the messages of the three checks (`email.checks.*`, the `i18n_key` values of `checks.py`);
- the base of the links and the outcomes of its check (`email.links.*`);
- the seven `SmtpErrorCode` values (`email.smtpErrors.*`);
- the page and the notice of email verification (`email.verification.*`), «Send by email» (`email.sendLink.*`) and the
  «forgot password» form (`email.forgot.*`).

The emails' own texts stay in the backend catalogue ([The Catalogue](messages.md#catalogue)).

### 🗂️ The Registry Entry

`SETTINGS_TABS`, the [tab registry](../../frontend/components/features/settings/tab-registry.md#tab-registry) of the Settings page,
registers the tab:

```ts
{id: 'email', labelKey: 'email.tab.label', icon: Mail, path: SETTINGS_TAB_PATHS.email, order: 130, component: EmailSettingsTab, visible: (ctx) => ctx.isSuperuser, group: 'administration'},
```

- **Its address** is `/settings/admin/email` (`settingsPaths.ts`); `?tab=email` is read too, and turned into that
  address.
- **`group`** puts it in the «Administration» group, on the right of the bar on a wide screen: the tab is in the
  group's second bar, where order 130 puts it after Global Settings (100), Users (110) and Backup (120).
- **`visible`** keeps it for administrators: a regular user never sees it.

## 🧩 The Modules of the Tab {: #email-tab-modules }

The [Email Tab](#email-tab) reads and writes through four modules.

- **`emailApi.ts`**: the seam over the client that `./dev.py api sync` generates. `fetchEmailStatus()` and
  `sendTestEmail()` call `get_email_status_api_v1_email_status_get` and `send_test_api_v1_email_test_post`.
  `issueProbeNonce()` asks for a nonce of the address check (`issue_address_probe_api_v1_users_address_probe_post`,
  `POST /users/address-probe`, administrators only).
- **`fetchEmailStatus()`** narrows the answer into `EmailStatus`, its six keys present: the generated type of an
  optional field is wider than its runtime schema (`string | null` also admits an array). So `problem` and `variable`
  become a string or `null`, `checks` a list, `budget` an object or `null`.
- **`links`** becomes an `EmailLinks` (`linksOf()`): ready only with a `base`, never a `base` when not ready, not ready
  when absent.
- **`readTestFailure()`** reads the `detail` of a refused test — from the `AxiosError` the generated client rejects
  with, or from an `ApiError` — into `{errorCode, problem, smtpCode, retryAfter}`; `errorCode` is `UNKNOWN` without a
  `detail` object, after a network error for one.
- **The shared readers** `refusalBody()`, `refusalStatus()` (the HTTP status, `undefined` without an answer),
  `refusalDetail()` (the `detail` object, `null` for a plain-text `detail` or none) and `retryAfterOf()` (a finite
  `retry_after`) are exported for the other seams of the folder.
- **`emailLinks.ts`**: `probeEmailLinks(base, {pageProtocol, issueNonce, fetchImpl?, timeoutMs?})` never throws and
  gives a `LinksOutcome`: `invalid` when `normalizeBase()` refuses the base, and `insecure` when the page is `https:`
  and the base `http:` (a browser blocks that mixed content), both before any request.
- **Otherwise** it runs `checkAddress()` and maps its verdict: `match` to `match`, `mismatch` to `otherInstance`,
  `unverifiable` to `unreachable`. That helper (`settings/users/addressProbe.ts`) is imported as it is, never copied;
  its nonce, its CORS simple request and its 8-second timeout are in
  [LinkShare](../../frontend/components/features/settings/account-links.md#linkshare) and
  [Address Probe](../../architecture/security/address-probe.md#address-probe).
- **`emailText.ts`** maps every code to a whole i18n key and every state to whole classes of the theme roles
  (`*-lf-*`), as string literals that the i18n audit and the colour gates can see: `STATE_LABEL_KEYS`,
  `STATE_BADGE_CLASSES`, `NOTICE_CLASSES`, `OUTCOME_CLASSES`.
- **Its helpers**: `problemKey()` falls back to `email.problems.unknown` (only the maps' own entries count: a code such
  as `constructor` finds nothing); `minutesUntil()` gives whole minutes, at least 1; `testFailureMessage()` falls back
  to `email.smtpErrors.SEND_FAILED` for an unknown `smtp_code` and to `email.test.errors.generic` for any other failure.
- **For the check of the links**: `LINKS_PROBE_KEYS` (each `LinksProbeState` to its `email.links.probe.*` key),
  `LINKS_PROBE_CLASSES` (a running check and a match as a line of text, any other outcome as a warning notice) and
  `linksProbeWarns()`, true for an outcome that is neither running nor a match.
- **`publicUrlExample.ts`**: `checkMessageValues()` adds an `example` to the messages `email.checks.links.missing` and
  `.invalid` — the address the administrator is using now (`window.location.origin`), as the value to set. It is a
  suggestion in the text, never saved. The Email tab and the Security tab both render the checks with it.

---

## 📮 Links by Email in the Interface {: #link-actions }

Two components put the emailed links in front of people: «Send by email» in the share dialogs of the Users tab, for an
administrator ([`POST /email/links`](api.md#api-links)), and the «forgot password» form of the sign-in, for anyone
([`POST /email/password-reset`](api.md#api-password-reset)). The accounts components host them:

- **«Send by email»**: `{id: 'send-by-email', component: SendLinkByEmail, visible: () => sendByEmailVisible()}` in
  `LINK_SHARE_ACTIONS` ([Link-Share Actions Registry](../../frontend/components/features/settings/account-links.md#link-share-actions)):
  both share dialogs draw it under the link while `email.links` is true. `SendLinkByEmail` imports only a type from the
  registry, so the two modules form no cycle.
- **The «forgot password» form**: `ForgotPasswordCard` calls `instanceConfig.load()` on mount and, while `email.links`
  of `GET /system/instance` is true, shows `ForgotPasswordEmailForm` in place of its warning
  (`forgot-email-unavailable`) ([ForgotPasswordCard](../../frontend/components/features/auth/sign-in-cards.md#forgotpasswordcard)).
- **Below the form**: on a self-hosted instance the box of server commands stays, in a panel closed by default; on a
  managed one `forgot-ask-admin` takes its place.
- **A failed read**: when the request fails before any answer (`instanceConfig.failed`, never `loaded`), `email.links`
  is unknown, and the card shows only `forgot-ask-admin`, the advice that holds in both profiles.

## 📧 Send by Email {: #send-by-email }

| File | Role |
|------|------|
| `sendLinkApi.ts` | `tokenFromLink(link)`: the `token` parameter of the link's `#token=` fragment, `null` without one. `sendByEmailVisible()`: whether `email.links` of the instance configuration (read through `instanceConfig`) is true. `sendLinkByEmail({purpose, token, to, language})` calls `send_link_api_v1_email_links_post`, with `to` and `language` only when they are given, and gives `{to, language}` |
| `SendLinkByEmail.svelte` | The action, with the props of the link-share registry: `{link, purpose, context}` (`LinkShareActionProps`) |

`readLinkSendFailure(error)` gives a `LinkSendFailure`, `{errorCode, smtpCode, retryAfter}`. A 422 without a `detail`
object is the request's own validation, and the only field an administrator types is the address: it reads as
`EMAIL_RECIPIENT_INVALID`, so the specific text shows. Any other failure without one (no answer) is `UNKNOWN`.

- **Only the token travels.** The component takes the token out of the link the dialog shows and sends it alone: the
  email's link is built by the backend from `LIBREFOLIO_PUBLIC_URL` ([Links](flows.md#links)), whatever address the
  dialog shows, and a line above the button says so (`email.sendLink.publicUrlHint`). Without a token in the link, the
  button stays disabled.
- **The recipient.** An invitation goes to the address in the field, filled with the one the dialog knows
  (`context.email`, the address written in the invitation) and editable; left empty, the backend uses the address
  written in the invitation. A reset link has no field: a line says that it goes to the account's address, and no `to`
  is sent.
- **The language selector.** An invitation has a selector under the address, the app's `SimpleSelect` labelled
  `email.sendLink.languageLabel` (also its `ariaLabel`). Its first option, the default, is the instance's language
  (`email.sendLink.languageInstance`, value `''`), then the four languages of `LANGUAGE_OPTIONS`, each by its native
  name with its flag.
- **What is sent.** On the default no `language` key is sent, so the backend writes in the instance's default
  language; a language chosen is sent as its code. Only the email's language: it does not become the language of the
  account the invitation creates, which would need the token to carry it. A reset link has no selector and never sends a language
  ([A Link an Administrator Emails](flows.md#flow-link)).
- **The outcome** is rendered from the stored outcome, so it follows a change of language: `email.sendLink.sent` with
  the address the email went to and the language it was written in, from the answer (not from the choice), by its
  native name (`LOCALE_NAMES`; a code the interface does not know, as it is).
- **A failure** is `linkSendFailureMessage()`: a text for each `error_code` of [`POST /email/links`](api.md#api-links);
  for `EMAIL_DELIVERY_FAILED` the `email.smtpErrors.*` text of the `smtp_code` (`SEND_FAILED` for an unknown one),
  except `RECIPIENT_REFUSED`, which has its own `email.sendLink.errors.RECIPIENT_REFUSED` (the refused address is the
  invitee's or the account's, not the administrator's); `email.sendLink.errors.generic` for anything else.
- **Its events**: each outcome is an app event through `notify()`, without a toast: `email.link.sent` with `purpose`
  and `language`, or `email.link.sendFailed` with `purpose` and the failure fields.
- **Test hooks**: `send-link-email` (`data-purpose`, `data-busy`, `aria-busy`), `send-link-email-to` (an invitation's
  field), `send-link-email-language` (its trigger `send-link-email-language-button`, its options
  `send-link-email-language-option-<code>`, the default one `send-link-email-language-option-instance`),
  `send-link-email-target` (a reset link's line), `send-link-email-button`, `send-link-email-outcome`
  (`aria-live="polite"`, `data-outcome` `sent` or `failed`, and on `sent` `data-language`).

## 🔑 The «Forgot Password» Form {: #forgot-form }

| File | Role |
|------|------|
| `forgotPasswordApi.ts` | `requestPasswordResetEmail(identifier)` calls `request_password_reset_email_api_v1_email_password_reset_post`; `readForgotFailure(error)` gives a `ForgotFailure`, `{errorCode, retryAfter}`: `INVALID` for a 422, else the `error_code` of the `detail`, `UNKNOWN` without one |
| `forgotCooldown.ts` | The wait before the next request: `FORGOT_RESEND_WAIT_S`, 5 minutes, the server's `RESET_EMAIL_MIN_INTERVAL`; the deadline kept in `sessionStorage` |
| `ForgotPasswordEmailForm.svelte` | The form: a username or an email address, then a reset link by email if an active account matches |

- **The same answer for everyone.** The 202 never says whether an account matches, and the form shows it as
  information (`email.forgot.accepted`, in the colours of an `info` notice), never as «sent»: check the inbox and the
  spam folder, the link works for 30 minutes.
- **The wait.** After an accepted request the button waits 5 minutes, with a visible countdown in its label
  (`email.forgot.wait`), the same for every identifier: the server drops in silence a second reset email within 5
  minutes, and the wait never tells the accounts apart.
- **The wait survives a reload**: its deadline is in `sessionStorage`. Storage that cannot be used (a private window,
  blocked site data) only loses that. `FORGOT_RESEND_WAIT_S` and `RESET_EMAIL_MIN_INTERVAL` change together.
- **A refusal**: `forgotFailureMessage()` gives `unavailable` for `EMAIL_UNAVAILABLE` and `EMAIL_LINKS_UNAVAILABLE`,
  `EMAIL_RATE_LIMITED` with the minutes, and `generic` for anything else.
- **The field**: the identifier is trimmed and at most 254 characters long; the button is disabled while it is empty
  or while the wait runs, and busy while the request runs.
- **Its events**: each outcome is an app event through `notify()`, without a toast: `email.forgot.accepted`, or
  `email.forgot.refused` with the failure fields.
- **Test hooks**: `forgot-email-form` (`data-busy`, `aria-busy`), `forgot-email-identifier`, `forgot-email-submit`,
  `forgot-email-countdown` (`data-seconds`, while the wait runs), `forgot-email-outcome` (`aria-live="polite"`,
  `data-outcome` `accepted` or `failed`).
