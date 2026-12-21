# 🌐 The Email API (`api/v1/email.py`) {: #api }

`backend/app/api/v1/email.py` is a router with `prefix="/email"` and the tag `Email`, which `api/v1/router.py` mounts
under `/api/v1`; its models, all `StrictModel`, are in `backend/app/schemas/email.py`. One more route, outside this
router, publishes whether email is usable: [`email` in `GET /api/v1/system/instance`](#instance-email).

| Route | Who | Does |
|-------|-----|------|
| [`GET /email/status`](#api-status) | Administrators | The state of email, its checks, budget and links |
| [`POST /email/test`](#api-test) | Administrators | A test email to oneself |
| [`POST /email/links`](#api-links) | Administrators | Emails an invitation or a reset link just created |
| [`POST /email/password-reset`](#api-password-reset) | Anyone | «Forgot password» |
| [`POST /email/email-change/check`](#api-email-change-check) | Anyone | What a change link's page shows |
| [`POST /email/email-change/confirm`](#api-email-change-confirm) | Anyone | Spends a change link |
| [`POST /email/verification/confirm`](#api-verification-confirm) | Anyone | Spends a verification link |
| [`POST /email/verification/resend`](#api-verification-resend) | Anyone, with the account's password | Sends the verification link again |

The administrators' routes depend on `require_admin` (`backend/app/api/v1/settings.py`): 401 without a session, 403
for an account that is not an administrator. Then the email configuration is not read, and nothing is sent or spent.

Every `detail` object of a refusal has a fixed English `message`; the interface translates the codes. A body that fails
validation gets FastAPI's own 422.

---

## 📊 `GET /api/v1/email/status` {: #api-status }

A plain `def`: reading the configuration may read the password file, so FastAPI runs the route in its thread pool, not
on the event loop. Every call evaluates `EMAIL_CONFIG_CHECKS` and `email_config_state()` afresh; it opens no connection
and resolves no name. It answers an `EmailStatusResponse`:

| Field | Value |
|-------|-------|
| `state` | `off` (no host), `ready` (usable) or `invalid` (a value cannot be used: email stays off) |
| `problem`, `variable` | `invalid` only: the code and the variable at fault, as in [Email Off, Usable or Unusable](configuration.md#config-state); `null` otherwise |
| `checks` | The three checks of `EMAIL_CONFIG_CHECKS`, in that order, each an `EmailCheckRead`: `check_id`, `severity`, `i18n_key`, `detail` |
| `budget` | `ready` only: an `EmailBudgetRead` from `budget_status()`, which spends nothing — `max_per_hour`, `remaining`, and `retry_after_seconds`, the limiter's `retry_after` rounded up, 0 while an email fits |
| `links` | Every state: an `EmailLinksRead` from [`links_state()`](flows.md#links) — `ready`, `base` (`LIBREFOLIO_PUBLIC_URL`, the base of every emailed link, which the Email tab checks from the browser) and `problem` (`PUBLIC_URL_MISSING` or `PUBLIC_URL_INVALID`) |

`EmailCheckRead` is a `ConfigCheck` without its `summary`, because the English log line of the plain-text warning names
the SMTP host. No state returns the host, the port, the user, the sender, the Reply-To, the password or the path of a
password file.

---

## 📮 `POST /api/v1/email/test` {: #api-test }

An `async def` without a body. It calls `flows.send_test_email(session, admin, instance=request.url.netloc)`: the test
email goes to the administrator's own address, in their language. It names the instance by the host the request was
sent to, port included (behind a reverse proxy, the `Host` header it forwards): a label in the text, never a link.
Like any [`send_email()`](delivery.md#send-email), it spends one unit of the budget once the configuration and the
address pass.

| Status | Body | When | Budget |
|--------|------|------|--------|
| 200 | `EmailTestResponse`: `language` (`en`, `it`, `fr` or `es`) and `message`, `Test email sent` | The server accepted the message | Spent |
| 409 | `detail`: `error_code` `EMAIL_UNAVAILABLE`, `problem` | `EmailUnavailableError`: `problem` is `EMAIL_NOT_CONFIGURED` without a host, else the code of the configuration problem | Not spent; no connection |
| 422 | `detail`: `error_code` `EMAIL_RECIPIENT_INVALID` | The administrator's stored address is not exactly one address: the `EmailRecipientError` of `compose_message()`, caught by name (another `ValueError` is a 500) | Not spent; no connection |
| 429 | `detail`: `error_code` `EMAIL_RATE_LIMITED`, `retry_after`; the `Retry-After` header | `EmailRateLimitedError`: `retry_after` and `Retry-After` are the same whole number of seconds, at least 1 | Not spent; no connection |
| 502 | `detail`: `error_code` `EMAIL_DELIVERY_FAILED`, `smtp_code` | `EmailDeliveryError`: `smtp_code` is the [`SmtpErrorCode`](delivery.md#transport) | Spent |

- The rows follow the order of the checks in `send_email()`: an unusable configuration answers 409 even for an address
  that is not one address.
- No answer carries the server's own words, which reach only the log, masked ([What Is Logged](delivery.md#logs)).
- After a 200 the route logs `Test email sent by an administrator`, with `admin_id` and `language`.

---

## ✉️ `POST /api/v1/email/links` {: #api-links }

An `async def`. The body is an `EmailLinkRequest`: `purpose` (`invite` or `password_reset`), `token` (as the creating
route answered it, 1 to 512 characters, never logged), and for an invitation only `to` (an `EmailStr`) and `language`
(`en`, `it`, `fr` or `es`). It calls [`send_link_email()`](flows.md#flow-link) and answers an `EmailLinkResponse`:
`purpose`, `to` (where the email went) and `language`.

| Status | `detail` | When |
|--------|----------|------|
| 409 | `error_code` `EMAIL_UNAVAILABLE`, `problem` | Email is off or unusable |
| 409 | `error_code` `EMAIL_LINKS_UNAVAILABLE`, `problem` | `LIBREFOLIO_PUBLIC_URL` is missing, or cannot start a link ([Links](flows.md#links)) |
| 409 | `error_code` `EMAIL_LINK_INVALID`, `status` | The token is not a live link of that purpose: `expired`, `consumed`, `revoked` or `unknown` |
| 409 | `error_code` `EMAIL_ACCOUNT_INACTIVE` | A password-reset link of an account that is not active |
| 422 | `error_code` `EMAIL_RECIPIENT_REQUIRED` | An invitation without `to` and without an address written in it |
| 422 | `error_code` `EMAIL_RECIPIENT_NOT_ALLOWED` | A `to` for a password-reset link |
| 422 | `error_code` `EMAIL_RECIPIENT_INVALID` | The address the email would go to, written in the invitation or the account's, is not exactly one address |
| 429 | `error_code` `EMAIL_RATE_LIMITED`, `retry_after`; the `Retry-After` header | The hourly budget is spent |
| 502 | `error_code` `EMAIL_DELIVERY_FAILED`, `smtp_code` | The SMTP server did not take the message |

A `to` that is not an email address fails the validation of the body first, with FastAPI's own 422.

---

## 🔑 `POST /api/v1/email/password-reset` {: #api-password-reset }

An `async def`, without a session. The body is a `PasswordResetEmailRequest`: `identifier`, a username or an email
address, 1 to 254 characters. It runs [the admission](flows.md#flow-forgot) with `rate_limit_address(request)`, queues
`forgotten_password_work()` as a background task on the request's engine (`session.bind`), and answers 202
`PasswordResetEmailAccepted`. Its `message` is the same for everyone: *If an active account matches, its owner gets an
email with a link to choose a new password*.

| Status | `detail` | When |
|--------|----------|------|
| 202 | — | Admitted: the work runs after the answer |
| 409 | `error_code` `EMAIL_UNAVAILABLE` | Email is off or unusable; no `problem`, unlike the administrators' routes |
| 409 | `error_code` `EMAIL_LINKS_UNAVAILABLE` | `LIBREFOLIO_PUBLIC_URL` is missing, or cannot start a link; no `problem` either |
| 429 | `error_code` `EMAIL_RATE_LIMITED`, `retry_after`; the `Retry-After` header | Past the limit per address or per identifier, or the hourly budget spent |

None of them depends on the accounts. `EMAIL_UNAVAILABLE` and `EMAIL_LINKS_UNAVAILABLE` say nothing that
`GET /system/instance` does not publish already (`email.links`, false whenever email is unavailable).

---

## 🔎 `POST /api/v1/email/email-change/check` {: #api-email-change-check }

The page of a change link (`/confirm-email-change`) asks this on opening (`check_email_change_link()`). The body is an
`EmailChangeConfirmRequest` (`token`). The link is neither spent nor revoked, and the answer names no account.

- **200** `EmailChangeCheckResponse`: `status` is `ready`, `signin` or `other_account`, read from the session of the
  request without demanding it.
- **`new_email`**: only with `ready`, the address the click would confirm, as a double check; with `signin` and
  `other_account` the field is absent.
- **A link that no longer works** answers as its click would: 400 `TOKEN_INVALID` with its `status`, whoever asks, and
  no address.

---

## 🔀 `POST /api/v1/email/email-change/confirm` {: #api-email-change-confirm }

Two flows share the route and the page `/confirm-email-change`; `email_change.link_flow()` decides on the link:

- a token issued by the account itself is the [Profile flow](email-change.md#flow-profile-email-change): the address
  moves, every **other** session of the account ends, and the session that confirmed gets a new cookie;
- any other (the host's link, an unknown token) is the owner's of a managed instance
  (`instance_owner.confirm_email_change()`, which needs no session): the address moves and every session of the owner
  ends.

The body is an `EmailChangeConfirmRequest` (`token`); a 200 is an `EmailChangeConfirmResponse`: the `username` and
`session_kept` (`true` for a Profile link, `false` for the owner's).

| Status | `detail` | When |
|--------|----------|------|
| 200 | — | The address moved, verified; the emails of a completed change queued (`by_host` false for a Profile link) |
| 400 | `error_code` `TOKEN_INVALID`, `status` | A dead link: `expired`, `consumed`, `revoked` or `unknown`, to anyone. `revoked` also when a condition failed at the click (the address taken meanwhile, the account inactive or protected) |
| 403 | `error_code` `EMAIL_CHANGE_SIGN_IN_REQUIRED` | A live Profile link clicked without the session of its account: none, or one no longer valid. Nothing is written and the link stays valid |
| 403 | `error_code` `EMAIL_CHANGE_OTHER_ACCOUNT` | A live Profile link clicked with another account's session: it never says whose link it is. Nothing is written and the link stays valid |

The session is read without demanding it: `get_current_user()` inside a `try/except HTTPException`, so its rules are
the ones every route applies. The refusals are 403, not 401, on purpose: on a link page a 401 means a blocked instance.

---

## 🔓 `POST /api/v1/email/verification/confirm` {: #api-verification-confirm }

An `async def`, without a session: the link proves that its reader received the email. The page of the link calls it
only on the owner's click, never when it opens ([Verification Frontend](verification-frontend.md)). The body is an
`EmailVerificationConfirmRequest`: `token`, 1 to 256 characters, read from the fragment of the link.

The route calls [`confirm_email()`](verification-links.md#verification-confirm) and answers 200
`EmailVerificationConfirmResponse`: the `username` of the account, for the sign-in, which names it in its confirmation.

| Status | `detail` | When |
|--------|----------|------|
| 200 | — | The account is active, its address verified, its other verification links revoked |
| 400 | `error_code` `TOKEN_INVALID`, `status` | Not a live verification link: `expired`, `consumed`, `revoked` or `unknown`. `revoked` also for a link emailed to an address the account no longer has, which is revoked then, and for a link whose email did not go out, which is left as it is: the account keeps waiting |

An expired link is not the end: signing in offers to send a new one ([`/verification/resend`](#api-verification-resend)).

---

## 🔁 `POST /api/v1/email/verification/resend` {: #api-verification-resend }

An `async def`, without a session: the credentials of the sign-in stand in for one. The body is an
`EmailVerificationResendRequest`: `username`, the username or the email address as at sign-in, 1 to 254 characters,
and `password`, 1 to 1024. The route calls [`resend_verification()`](verification-links.md#verification-resend) with
`rate_limit_address(request)` for the per-address limits, its own and the sign-in's, and answers 200
`EmailVerificationResendResponse`: the `language` of the email.

| Status | `detail` | When |
|--------|----------|------|
| 200 | — | A new link went to the account's address; the older ones stop working |
| 401 | `error_code` `INVALID_CREDENTIALS` | A wrong password or an unknown account: one answer for both, at the same cost, with the sign-in's status, counted as a failed sign-in ([Failed Sign-in Limit](../../architecture/security/passwords.md#login-limit)) |
| 403 | `error_code` `ACCOUNT_DISABLED` | An inactive account that does not wait: an administrator deactivated it |
| 409 | `error_code` `EMAIL_VERIFICATION_NOT_NEEDED` | The account is active: there is nothing to verify |
| 409 | `error_code` `EMAIL_UNAVAILABLE` | Email is off or unusable, or the instance is blocked |
| 409 | `error_code` `EMAIL_LINKS_UNAVAILABLE` | `LIBREFOLIO_PUBLIC_URL` is missing, or cannot start a link |
| 409 | `error_code` `USER_LIMIT_REACHED` | The account's link expired, and its place with it: the instance is full now |
| 422 | `error_code` `EMAIL_RECIPIENT_INVALID` | The account's address is not exactly one address |
| 429 | `error_code` `EMAIL_RATE_LIMITED`, `retry_after`; the `Retry-After` header | Past the per-address limit or the [limit on failed sign-ins](../../architecture/security/passwords.md#login-limit) (both before the password), a per-account limit, or the hourly budget |
| 502 | `error_code` `EMAIL_DELIVERY_FAILED` | The SMTP server did not take the message: the new link lost its address, the account still waits, and a new request may follow at once |

- Only the 401 and the two 429s before the password can answer someone without the account's password.
- Like [`/password-reset`](#api-password-reset)'s, the two `…_UNAVAILABLE` answers carry no `problem`, and the 502
  carries no `smtp_code`: whoever asks is not an administrator.
- **A 401 without `INVALID_CREDENTIALS`** is the [instance block](../../architecture/security/instance-block.md#instance-block)'s:
  like `/verification/confirm`, the route is public and stays outside `ALLOWED_WHEN_BLOCKED`, so on a blocked instance
  the block answers first. A caller without a session gets the 401 of `get_current_user`, a plain string; a signed-in
  one gets the 423 `instance_blocked`. The web app reads both as the block
  ([Verification Frontend](verification-frontend.md)).

---

## 🌍 `email` in `GET /api/v1/system/instance` {: #instance-email }

The public configuration of the instance, which answers without a session
([Public instance configuration](../../architecture/settings/public_instance.md#public-instance-configuration)), has an `email` field:
an `EmailInstanceConfig` (`backend/app/schemas/email.py`) with two booleans, of which the answer carries `links` only.
`get_instance_config()`
(`backend/app/api/v1/system/instance.py`) fills it with [`email_instance_config()`](flows.md#links), through
`asyncio.to_thread`: the read may open the password file.

- **`available`**, kept in the process, off the answer (`Field(exclude=True)`: no page reads it, `links` already says
  what a page needs): a server is set, every variable can be used, and the hosting provider does not block the instance
  ([`sending_blocked()`](delivery.md#send-email)); with the instance not blocked, that is the state `ready` of
  [`GET /api/v1/email/status`](#api-status). Usable, not delivered: nothing is sent and no server is contacted to
  tell, so a server that refuses the login still counts as available.
- **`links`**: `available`, and `LIBREFOLIO_PUBLIC_URL` a usable base ([Links](flows.md#links)): emails with a link can
  go out. The server never checks that this address reaches the instance; only the Email tab does, from the
  administrator's browser.
- **Nothing more**: the answer is the same for whoever asks and never holds the configuration, the address or the
  budget. An unusable value read here is logged like any other read, at most once per process for the same reason.
- **Off by default**: both booleans default to `False`, and `InstanceConfigResponse` declares the field with
  `default_factory=EmailInstanceConfig`, so it is optional in the schema: an answer built without it says that nothing
  can be sent.

The condition `email.links` decides four things:

- whether the share dialogs offer «Send by email» (`sendByEmailVisible()`, [Send by Email](frontend.md#send-by-email));
- whether the sign-in's **Forgot Password?** card shows the «forgot password» form
  ([The «Forgot Password» Form](frontend.md#forgot-form));
- whether the Global Settings tab lets the switch of email verification turn on
  ([Verification Frontend](verification-frontend.md));
- on the server, through `email_change.verification_mode()`, whether a change of address from Profile waits for a link
  ([A Change Asked from Profile](email-change.md#flow-profile-email-change)).
