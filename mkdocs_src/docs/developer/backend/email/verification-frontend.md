# 🖥️ Email Verification in the Frontend

The frontend of [email verification](verification.md): the page of a verification link, `/verify-email`, and the
sign-in's notice for an account that waits, with the hooks in the accounts components. The page shares its token
handling with the other link pages ([Account Link Pages](../../frontend/components/features/auth/link-pages.md#link-pages)).

---

## 🖥️ In the Frontend {: #verification-frontend }

| File | Role |
|------|------|
| `features/email/verificationApi.ts` | The seam over the generated client, shared by the page and the notice |
| `features/email/emailApi.ts` | The readers of a refusal that `verificationApi.ts` shares with `readTestFailure()` ([The Email Tab](frontend.md#email-tab)) |
| `features/email/emailText.ts` | `VerifyPageStatus`, `VERIFY_PAGE_KEYS` and `resendFailureMessage()` |
| `features/email/VerifyEmailCard.svelte` | What the page of a link shows: the button that confirms the address, the wait, why the link cannot be used, a blocked instance, or a check that failed, and the way back to the sign-in (never in `ready`) |
| `features/email/VerificationNotice.svelte` | The sign-in's notice for an account that waits: «verify your email», and «Send the link again» |
| `routes/verify-email/+page.svelte` | The page of the link, `/verify-email#token=…` |

### 🔌 `verificationApi.ts`

- **`confirmEmailVerification(token)`** calls `confirm_email_verification_api_v1_email_verification_confirm_post` and
  gives `{username}`.
- **`readLinkRefusal(error)`** gives the status of a 400 `TOKEN_INVALID` (`expired`, `consumed`, `revoked`, and
  `unknown` for any other); `blocked` while the hosting provider blocks the instance; `null` for any other failure (no
  answer, a server error), which may be tried again.
- **`blocked`** is the 423 `instance_blocked` of a signed-in browser, recognised by `isInstanceBlockedError()`, or the
  401 of an anonymous one: the only 401 of this public route, which stays outside `ALLOWED_WHEN_BLOCKED`.
- **`resendEmailVerification(username, password)`** calls
  `resend_email_verification_api_v1_email_verification_resend_post` and gives the email's language.
- **`readResendFailure(error)`** gives a `ResendFailure`, `{errorCode, retryAfter}`: `INVALID_CREDENTIALS` for the
  route's own 401, whose `detail` carries that code; `INSTANCE_BLOCKED` for any other 401 or the 423
  `instance_blocked`; else the `error_code` of the `detail`, `UNKNOWN` without one.

### 🔤 `emailText.ts`

- **`VerifyPageStatus`** has nine statuses: `ready`, `checking`, the four refusals of a link, `blocked`, `missing` and
  `error`. `VERIFY_PAGE_KEYS` maps each to its whole `email.verification.page.*` key.
- **`resendFailureMessage()`** gives a key of `email.verification.resendErrors.*` of its own for
  `INVALID_CREDENTIALS`, `EMAIL_RATE_LIMITED` (with the minutes, `minutesUntil()`), `EMAIL_VERIFICATION_NOT_NEEDED`,
  `USER_LIMIT_REACHED` and `ACCOUNT_DISABLED`.
- **One text for every 429**, whether the per-address limit, the limit on failed sign-ins, a per-account limit or the
  hourly budget.
- **`INSTANCE_BLOCKED`** reads `auth.instanceBlocked` of the `auth` source, so the sentence has one home; `unavailable`
  covers `EMAIL_UNAVAILABLE`, `EMAIL_LINKS_UNAVAILABLE`, `EMAIL_DELIVERY_FAILED` and `EMAIL_RECIPIENT_INVALID`;
  `generic` anything else.

---

## 🔓 The `/verify-email` Page

1. **On mount** the page takes the token out of the address bar, with `takeLinkToken()` and `replaceAddress()`
   ([Account Link Pages](../../frontend/components/features/auth/link-pages.md#link-pages)), keeps it in memory and shows
   `ready`.
2. **In `ready`** it shows `email.verification.page.ready`, the button **Confirm my email address**
   (`email.verification.page.confirm`, the words of the email's button) and, under it,
   `email.verification.page.notSignedUp`, for whoever did not sign up. It asks the server nothing about the link, and
   the card has no way back to the sign-in: whoever did not sign up closes the page.
3. **The click** spends the link: `confirm()` shows `checking`, with nothing left to click (a double click cannot spend
   twice), and calls `POST /email/verification/confirm`.
4. **Verified**: the page hands `email.verification.verified`, with the username, to the sign-in (`setAuthFlash()`)
   and goes to `/`.

**Why a click**: the mail filters that scan the links of a message (Microsoft Defender Safe Links, Proofpoint,
Mimecast) open each one in a sandboxed browser that runs scripts. A page that spent its token on load would verify the
address in place of its owner, and the owner's own click would then find the link used. Opening the page spends
nothing ([`POST /email/verification/confirm`](api.md#api-verification-confirm)).

### 🚧 The Other Statuses

- **No token**: `missing`, with no button.
- **A refused link**: its status, after the click.
- **A blocked instance**: `blocked`, without **Retry**. The block stopped the request before the route, so the link is
  untouched and works again once the instance is unblocked. The anonymous 401 reaches the page because the interceptor
  does not redirect a 401 on a link page ([A 401 on a Link Page](../../frontend/components/features/auth/link-pages.md#link-page-401)).
- **Any other failure**: `error`, with **Retry**, which is `confirm()` again, on the token the page kept.
- **A link pasted into a tab already on the page** changes only the fragment: a `hashchange` listener reads it and
  brings the page back to `ready`, waiting for a click too. A fragment without a token changes nothing.
- **A late answer**: a generation counter, raised by every link read and every click, lets only the latest one write.
  The answer about an older link, arriving late, is dropped, and the page stays in `ready` for the new link.
- **Referrer**: like the other link pages, it sets `<meta name="referrer" content="no-referrer">`.

**`VerifyEmailCard`** sits on `AuthCard`, not on `LinkStatusCard`: that card sends the reader of a dead link to an
administrator (`auth.link.askAdmin`), while a dead verification link is fixed by signing in, which offers a new one. No
text of the page names an administrator.

---

## 🔁 The Sign-in's Notice

`VerificationNotice` takes the `username` and the `password` typed in the sign-in form and sends the link again with
them.

- **When it shows**: `LoginCard` shows it instead of its error line when the login answers 403 `EMAIL_NOT_VERIFIED`.
  The auth store's `loginErrorKey()` maps that answer to `email.verification.loginRequired` (a member of
  `AuthErrorKey`), and `LoginCard` passes the form's `username` and `password`.
- **Its button** is disabled while the request runs, and without a username or a password.
- **The outcome** is rendered from the stored outcome, so it follows a change of language. Each one is an app event
  through `notify()`, without a toast: `email.verification.resent` with the `language`, or
  `email.verification.resendFailed` with the failure fields.
- **On a blocked instance** the sign-in still answers (`auth.login` is in `ALLOWED_WHEN_BLOCKED`), so the notice shows.
  «Send the link again» then gets the block's 401, which reaches the notice: the sign-in is `/`, where the interceptor
  does not redirect a 401.
- **The block** reads as `INSTANCE_BLOCKED`, never as wrong credentials. It refuses the request before the route, so
  nothing is counted or sent; the button stays enabled, and a click after the unblock works.

---

## 🧩 Hooks in the Accounts Components

- **`RegisterCard`** returns to the sign-in, the message in its usual box (`login-success`):
    - with `email.verification.registeredHeld` when the answer says `verification_required` and `verification_email`
      is `'held'`;
    - with `email.verification.registered` for any other answer that says `verification_required`, one without
      `verification_email` included (read as «sending»);
    - with `auth.accountCreated` without verification.
- **`describeRegistrationError()`** turns 409 `EMAIL_VERIFICATION_UNAVAILABLE` into
  `email.verification.signUpUnavailable`.
- **`GlobalSettingsTab.svelte`** disables the switch while its saved value is off and `email.links` of
  `GET /system/instance` is false, with the hint `email.verification.settingNeedsEmail`. Once saved on, it can go off
  and on again until the next save. A 409 `EMAIL_VERIFICATION_UNAVAILABLE` shows as
  `email.verification.settingUnavailable`. `PLACEHOLDER_KEYS` is empty: the switch has no «coming soon» badge.
- **`UserRow`** turns **Reactivate** off on a full instance only for an account without `holds_place`
  (`AdminAccount.holds_place`).
- **The waiting badge**: `UserRow` shows `users-badge-pending-verification`, **Waiting for verification**
  (`settings.usersTab.badges.pendingVerification`), in place of **Deactivated** (`users-badge-inactive`) when
  `AdminAccount.pending_verification` is true, the account inactive and not `pending_setup` (the setup's wait wins).
  The badge stays once the link has expired.
- **Its hints**: the badge has a hover hint, and the opened panel the hint `users-pending-verification-hint`, both
  `settings.usersTab.pendingVerificationHint` (the `settings` i18n source). The row publishes `data-pending-verification` with that derived state.
  The actions are those of any inactive account; the command line's `user list` marks nothing.

---

## 🧪 Test Hooks and Texts

- **The page**: `verify-email-page` (the page's `AuthPageFrame`), `verify-email-status` (the card, with
  `data-status`), `verify-email-message` (`aria-live="polite"`), `verify-email-confirm` and `verify-email-hint` (on
  `ready` only, and the button only with an `onconfirm`), `verify-email-retry` (on `error` only),
  `verify-email-goto-login` (in every status but `ready` and `checking`).
- **The notice**: `email-verification-notice` (with `data-busy` and `aria-busy`), `email-verification-resend`,
  `email-verification-outcome` (`aria-live="polite"`, `data-outcome` `sent` or `failed`).
- **The texts** are in the `email` i18n source, under `email.verification.*`: the page's (`page.*`, `verified`), the
  notice's (`loginRequired`, `resend`, `resending`, `resent`, `resendErrors.*`), and those of the accounts components
  (`registered`, `registeredHeld`, `signUpUnavailable`, `settingNeedsEmail`, `settingUnavailable`). For a blocked
  instance, the notice borrows `auth.instanceBlocked` from the `auth` source.
