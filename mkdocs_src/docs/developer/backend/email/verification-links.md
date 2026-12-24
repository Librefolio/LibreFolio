# 📨 Verification Links

How `verification.py` emails a verification link, confirms it, and sends it again from the sign-in, with its limits
and its log events. The rules of the wait and the hooks in the accounts services are in
[Email Verification](verification.md).

---

## 📨 Emailing a Link {: #verification-email }

`_issue_and_send()` emails the account a new link, for `registration_email_work()` and `resend_verification()`, in this
order:

1. **Can it go?** Email usable ([`require_email()`](flows.md#flows)), links ready (`require_links()`), the hourly
   budget peeked, then the recipient's mailbox (`VERIFICATION_BY_MAILBOX`, peeked on the address through
   [`mailbox_budget_key()`](limits.md#mailbox-key)): past either, `EmailRateLimitedError` with the wait. Nothing is
   created when the email cannot go.
2. **Revoke, then issue.** The account's verification tokens are revoked, the hold included. That first write takes
   SQLite's write lock, so what follows sees every request that wrote before it. When it revokes nothing, the account
   no longer waits and the transaction rolls back (below). Otherwise a new token is issued that carries the account's
   address.
3. **The per-account limits**, counted again inside the write transaction, the new link included
   (`_emailed_in_last_hour()`): with more than 3 in the last hour, or more than one in the last 5 minutes, the
   transaction rolls back, the revocations with it, and it raises `EmailRateLimitedError` with a wait of 300 seconds.
   Of two requests that passed the first count together, the second stops here (SQLite writes one at a time).
4. **A place**, with `needs_place` only — «send the link again» for an account whose link has expired, which holds no
   place. The user limit is counted again in the same transaction, the new link included, as `register_user()` counts
   it: over the limit, the transaction rolls back with `VerificationUserLimitError`.
5. **The client address**, for «send the link again» only (`count_address`; a registration was counted at its answer):
   a unit of `delivery.ADDRESS_BUDGET` (`address_budget_hit()`). Refused — another request took the last unit since the
   first look — the transaction rolls back with `EmailRateLimitedError`. The unit stays spent if the email then fails.
6. **The commit**, before the email.
7. **The email**: `build_verification()` in the [account's language](flows.md#flows), with the link from
   [`email_link()`](flows.md#links), what is left of its lifetime (`link_ttl()`) and the instance's name
   (`LinksState.instance`), and no username ([No Stranger's Text](messages.md#no-strangers-text)). Then
   `send_email()` to the account's address, as stored; once the email went out, a hit on `VERIFICATION_BY_MAILBOX` and
   the `Verification link emailed` event.
8. **A failure** after the commit (the language, the link, the message or `send_email()`, whatever the exception):
   the email did not go as far as LibreFolio knows. The token just committed loses its address (`email` set to `NULL`,
   committed), and the exception goes on to the caller.

**The account stopped waiting** (step 2): its link was confirmed, or an administrator activated or deactivated it
meanwhile, and a new link would make it wait again. The rollback raises `EmailVerificationNotNeededError` for an active
account and `VerificationAccountDisabledError` for an inactive one, and nothing is sent.

### 🧷 A Failed Email Leaves a Hold

The token stays as a hold, rather than being revoked as a forgotten password's link is: the account needs an unspent
token to keep waiting, and keeps it, with its place while the token is live.

- The link cannot be confirmed: `confirm_email()` refuses a token without `email`, without revoking it
  ([Confirming a Link](#verification-confirm)).
- It counts neither against the per-account limits, which count only tokens with an address, nor against the mailbox,
  which counts only emails that went out: «send the link again» works at once.
- The same holds after a failed background email, which `registration_email_work()` logs.
- A registration's email refused by the mailbox's limit leaves the hold in place: the account waits, and its owner asks
  for the link again later. The answer had said `sending`: it could not know.

---

## 🔓 Confirming a Link {: #verification-confirm }

`confirm_email()` spends a link for [`POST /email/verification/confirm`](api.md#api-verification-confirm), in this
order:

1. The token inspected for the purpose `email_verification` (`token_service.inspect_token()`): any status but `valid`
   raises `EmailVerificationLinkInvalidError`, its `code` the status, `expired`, `consumed`, `revoked` or `unknown`. A
   token whose account no longer exists is `unknown`.
2. A token without `email` — a hold, or a link whose email did not go out as far as LibreFolio knows — is refused with
   `revoked` but not revoked, and nothing is written: it may be the account's only unspent token, and revoking it would
   end the wait. The account keeps waiting and «send the link again» works.
3. A token emailed to an address the account no longer has (compared with `user_service.same_email()`) is revoked and
   committed, and the refusal is `revoked`.
4. `consume_token()`: a link that another request spent meanwhile rolls back as `consumed`.
5. The account active, `email_verified_at` set, its other verification tokens revoked; the commit, then the
   `Email verified` event.

!!! info "Why a link whose email «did not go out» can arrive at all"

    When the connection is lost, or the [20 s timeout](delivery.md#transport) runs out, after the message was sent
    (`DATA`) but before the server's answer, `deliver()` reports a failure while the server may have queued the
    message. The email then arrives with a link that LibreFolio counts as never sent.

---

## 🔁 Sending the Link Again {: #verification-resend }

`resend_verification()` is the sign-in's «send the link again», for
[`POST /email/verification/resend`](api.md#api-verification-resend), in this order:

1. **The per-address counter**, only looked at (`address_budget_peek()`), before the password: a full one refuses at
   once with the longest wait of this counter and the instance's budget. A try costs it nothing, so wrong passwords
   cannot use up the registrations or the forgotten passwords of a network. A request without a client address skips
   it.
2. **The [limit on failed sign-ins](../../architecture/security/passwords.md#login-limit)**: when
   `login_throttle.refusal(identifier, address)` refuses, on the sign-in's own two counts, the request gets
   `EmailRateLimitedError` with that wait, before the password is checked.
3. **The account and its password**: the account looked up as the sign-in does (`get_user_by_username_or_email()`),
   the password checked with `verify_password_or_dummy()` in a worker thread, the attempt counted before it
   (`login_throttle.check_password()`): attempts sent together that find the limit full get step 2's answer. An unknown
   account costs a dummy hash; both a wrong password and an unknown account stay counted, log
   `Verification resend refused: wrong credentials`, and raise `VerificationCredentialsError`. The right password
   is given back, and forgets the identifier's failures from that address (`record_success()`).
4. **Does it wait?** An active account raises `EmailVerificationNotNeededError`; an inactive one that does not wait,
   `VerificationAccountDisabledError`.
5. **Email usable** (`require_email()`) and links ready (`require_links()`).
6. **The per-account limits**, on the links already emailed: `EmailRateLimitedError` with the wait.
7. **A place**: without a live link, the account's place went with its link. If the instance is full now
   (`user_usage()`), it raises `VerificationUserLimitError`, and [emailing the link](#verification-email) counts again
   inside its write (`needs_place`).
8. **[Emailing a link](#verification-email)**; its step 5 spends the unit of the address's counter.

### 🚦 The Limits

| Limit | Counted on | Past it |
|-------|------------|---------|
| `delivery.ADDRESS_BUDGET`: `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` emails an hour, 20 by default, one count for registrations, «send the link again» and «forgot password» | The [client address](limits.md#client-address-key) (below) | 429 `EMAIL_RATE_LIMITED`; for a registration, no email queued and the answer says `held` |
| The limit on failed sign-ins: 10 failures every 15 minutes per identifier from one client address, 50 per client address (`login_throttle`) | The sign-in's own counts, shared both ways: the identifier as typed, A–Z folded, from the client address, and the client address, through `client_rate_key()`. Only a wrong password or an unknown account counts | 429 `EMAIL_RATE_LIMITED`, before the password |
| One email every 5 minutes, 3 an hour (`VERIFICATION_EMAIL_MIN_INTERVAL`, `VERIFICATION_EMAILS_PER_HOUR`) | The account's verification tokens that carry an address, created in the last hour: never a hold, so never a link whose email did not go out. Counted first, then again inside the write transaction | 429 `EMAIL_RATE_LIMITED`, with the wait |
| `VERIFICATION_BY_MAILBOX`: 3 emails an hour | The recipient's address through [`mailbox_budget_key()`](limits.md#mailbox-key), whatever account gives it: the registration's email and «send the link again» alike. Peeked before anything is created, hit only once the email went out | 429 for «send the link again», with the wait; for a registration, no email (`Verification email: not sent`) after an answer that said `sending` |
| The hourly budget of the instance | `budget_status()`, peeked before anything is created; the email spends its unit | 429 `EMAIL_RATE_LIMITED` |
| A place under `LIBREFOLIO_MAX_USERS` | Only when the account's link has expired: a live link keeps the place. Counted before, then again inside the write transaction | 409 `USER_LIMIT_REACHED` |

**The per-address counter**, in detail:

- A resend only peeks it at the start, and hits it in `_issue_and_send()` once every check has admitted the email,
  just before the commit. A refusal there rolls everything back; an email the SMTP server then refuses stays counted.
- A registration hits it only when its email may go (`registration_email_verdict()`, the instance's budget peeked too).
- The refusal of a resend says the longest wait of this count and of the instance's budget, when that one is spent too.

`delivery.ADDRESS_BUDGET` and `VERIFICATION_BY_MAILBOX` are `StoredWindowLimiter`s, like
the «forgot password» limiters ([A Forgotten Password](flows.md#flow-forgot-limits)), with the same consequences and
the same [proxy rules](limits.md#client-address-key). The per-account limits and the place read the database.

---

## 📝 What Is Logged {: #verification-logs }

| Event | Level | Fields |
|-------|-------|--------|
| `Registration waits for email verification` | `info` | `user_id`: `hold_for_verification()` |
| `Verification email held: address limit or instance budget reached` | `info` | `user_id`, `by_address`, `by_instance`: `POST /auth/register` (`api/v1/auth.py`); the account waits without its email, and the answer says `verification_email: "held"` |
| `Verification link emailed` | `info` | `user_id`, `token_id`, `language`: after `Email sent` |
| `Verification email: the account no longer waits, nothing sent` | `info` | `user_id`: `registration_email_work()`, for an account whose status changed meanwhile, or that no longer exists, whether its first check or the first write of `_issue_and_send()` finds it |
| `Verification email: not sent` | `warning` | `user_id`, `reason` (the exception's class), `code`: a refusal or a failed delivery in `registration_email_work()`; a waiting account keeps waiting, and the only sign of it is this line |
| `Verification email: the request failed` | `error` | `user_id`, `error` (the exception's class), and no traceback: a database error would print its SQL parameters |
| `Email verified` | `info` | `user_id`, `token_id` |
| `Email verification refused: the link's email did not go out` | `info` | `user_id`, `token_id`: a token without `email`, refused but not revoked; the account keeps waiting |
| `Email verification refused: the link was sent to another address` | `info` | `user_id`, `token_id`: the link is revoked |
| `Login refused: email not verified` | `info` | `user_id`: the login route (`api/v1/auth.py`), for a waiting account that gave the right password |
| `Verification resend refused: wrong credentials` | `warning` | None: for a wrong password or an unknown account. Logged as the login logs its failures, without the identifier, so that what watches those sees these too |

- No event holds a token, an address or an identifier.
- The `User registered` event of the accounts services has `waits_for_email`, true when the new account waits for its
  link.
- Of the refusals of «send the link again», only the wrong credentials leave an event; the answer says the others.
- The email itself leaves `Email sent` or `Email not sent` ([What Is Logged](delivery.md#logs)), and `token_service`
  logs each token it issues, consumes or revokes.
