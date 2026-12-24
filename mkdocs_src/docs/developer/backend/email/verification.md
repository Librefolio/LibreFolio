# ✅ Email Verification (`verification.py`) {: #verification }

With the global setting `require_email_verification` on, an account created by signing up cannot sign in until its
owner confirms the address from the link of a verification email. `backend/app/services/email/verification.py` holds
the email side of the feature — the wait, the emailed link, its confirmation, «send the link again» — and its module
docstring is the contract. Every link comes from [`email_link()`](flows.md#links), so from `LIBREFOLIO_PUBLIC_URL`
alone.

This page covers the rules, the hooks in the accounts services and the functions. Emailing, confirming and sending a
link again are in [Verification Links](verification-links.md); the pages and the notice in
[Verification Frontend](verification-frontend.md).

```mermaid
stateDiagram-v2
    [*] --> Waiting: hold_for_verification()
    Waiting --> Waiting: link emailed or sent again
    Waiting --> Active: confirm_email()
    Waiting --> Active: administrator reactivates
    Waiting --> Deactivated: administrator changes status
    Active --> [*]
```

---

## 📐 The Rules

- **Every account but the first** verifies its address, the ones opened by an invitation included:
  `hold_for_verification()` skips only the instance's first account.
- **The safe side**: with the option on and no email with a link possible (email off or not working, no usable
  `LIBREFOLIO_PUBLIC_URL`, a blocked instance), registration is refused with 409, rather than creating an account that
  would wait for a link nobody can send.
- **A waiting account takes a place** under `LIBREFOLIO_MAX_USERS` while its link is live
  ([The User Limit](../../architecture/access_control/registration.md#user-limit)). Once the link has expired the place is free
  again, and «send the link again» needs one.
- **«Send the link again» asks for the username (or the email address) and the password**, checked as the sign-in
  checks them.
- **Turning the option off** leaves the waiting accounts waiting: only `hold_for_verification()` reads the option, at
  registration, so their links and «send the link again» keep working.

---

## 🔗 The Hooks in the Accounts Services

### 📝 Registration {: #verification-registration }

`open_account()`, the half of `register_user()` that writes, calls `hold_for_verification()` once the account, and the invitation it spends, are written
(imported inside the function: `email` imports the accounts services). Its `RegistrationError` rolls the whole
registration back, the invitation included, and `POST /auth/register` answers it with 409
`EMAIL_VERIFICATION_UNAVAILABLE` (`_REGISTRATION_REFUSALS`).

Otherwise the answer (`AuthRegisterResponse`) carries:

| Field | Value |
|-------|-------|
| `verification_required` | `false` by default; `true` when the account waits. The `User registered` event then has `waits_for_email` |
| `verification_email` | `Literal["sending", "held"] | None`, `null` by default: the state of the sending of the email, never an address. `null` while `verification_required` is false (the option off, or the instance's first account) |
| `verification_retry_after_seconds` | `null` unless `"held"`: the longest wait of the counters that held it, rounded up, at least 1 |

Before it queues the email, the route asks [`registration_email_verdict()`](#verification-functions) with
`rate_limit_address(http_request)` ([the client's address](limits.md#client-address-key)):

- **Allowed**: the route queues `registration_email_work()` on the request's engine (`session.bind`), and the answer
  says `"sending"`, which means *queued*, not *delivered*. What then stops the email (the mailbox's limit
  `VERIFICATION_BY_MAILBOX`, the hourly budget, an SMTP failure, links no longer available) is only logged, as
  `Verification email: not sent`.
- **Held**: past `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` emails an hour (20 by default) from the same client address,
  or with the hourly budget of the instance spent, the account is created and waits all the same (201,
  `verification_required: true`), but no email is queued. The answer says `"held"`, and the route logs `Verification email held: address limit or instance budget
  reached`. The owner asks for the link again from the sign-in, under the
  [limits of «send the link again»](verification-links.md#verification-resend).
- **The mailbox limit is not read before answering**: an answer that varied with it would tell anyone who registers
  with another person's address whether that mailbox just received emails.

The English `message` changes only in its middle piece, followed by ` (Admin)` for a superuser, an invited
administrator held included. The frontend reads the two fields, never the message:

| `verification_email` | `message` |
|----------------------|-----------|
| `null` | «Registration successful» |
| `"sending"` | «Registration successful: check your email to activate the account» |
| `"held"` | «Registration successful: the activation email is held (too many registrations from this address); sign in to ask for a new link» |

### 🎟️ The User Limit and the Users List

- **The user limit**: `user_usage()` also counts, once each, the inactive accounts holding a live verification token
  (`_live_verifications()`: not consumed, not revoked, not expired). Such an account already holds its place
  ([`holds_place()`](#verification-functions)).
- **Reactivation**: `PATCH /users/{id}` reactivates such an account on a full instance without 409
  `USER_LIMIT_REACHED`, and `user activate` without the limit warning. Once its link has expired, it needs a free place
  like any deactivated account.
- **`holds_place`**: `GET /users` gives each account its `holds_place` (`place_holders()`, one query for the list), and
  so does the answer of `PATCH /users/{id}`. `UserRow` keeps **Reactivate** usable on a full instance for an account
  that holds its place.
- **`pending_verification`**: `GET /users` gives each account its `pending_verification`
  (`AdminUserRead.pending_verification`, `false` by default) from `waiting_ids()`; the answer of `PATCH /users/{id}`
  gives it from `awaiting_verification()`, the criterion of the sign-in's 403.
- **Waiting is not `holds_place`**: it tells a waiting account from a deactivated one. Once the link expires the
  account still waits, but holds no place. An account deactivated while it waits has its links revoked, and stops
  waiting.

### 🚪 Sign-in, Status and the Option

- **The login**: with the right password, a waiting account gets 403 `EMAIL_NOT_VERIFIED` and the event
  `Login refused: email not verified` (`user_id`); an account an administrator deactivated gets `ACCOUNT_DISABLED`.
- **Status changes**: `update_user_status()` (the administrator API) revokes the account's verification tokens when it
  changes `is_active`; `set_user_active()` (`user activate`, `user deactivate`) whenever it runs.
- **Deactivating a waiting account**: a `PATCH` with `is_active: false` on a waiting account, inactive already, ends
  the wait as `user deactivate` does: its links are revoked, its place is free, and the answer says
  `holds_place: false`. On an inactive account that does not wait, it changes nothing.
- **In the Users tab** there is no **Deactivate** for an inactive account: an administrator turns a waiting account
  away with **Delete**.
- **The option**: `update_global_settings()` checks an off-to-on change of `require_email_verification` with
  `ensure_verification_can_be_enabled()` (`_refuse_what_cannot_turn_on()`). A refusal is
  `GlobalSettingUnavailableError`, which `PATCH /api/v1/settings/global/bulk` answers with 409
  `EMAIL_VERIFICATION_UNAVAILABLE` and the `key`, saving none of the items.
- **A save of the stored value** is not checked, so a bulk save keeps working while email is down.

---

## ⏳ The Wait and Its Tokens {: #verification-waiting }

An account **waits** when it is inactive and holds an email-verification token that is neither consumed nor revoked,
live or expired (`awaiting_verification()`): the wait has no column of its own. Every change of status an
administrator makes revokes those tokens (`update_user_status()`, `set_user_active()`), so a deactivated account never
waits, and an old link never wakes it up. `users.email_verified_at` records when a link was confirmed (`NULL` for an
account that never confirmed one).

| Token | Created by | `email` | Role |
|-------|------------|---------|------|
| The hold | `hold_for_verification()`, inside the registration's transaction | `NULL` | Marks the wait and, while live, holds the account's place. Its text never leaves the server: the function keeps nothing of it, and `confirm_email()` refuses a token without `email`, without revoking it |
| An emailed link | [`_issue_and_send()`](verification-links.md#verification-email), after the registration's answer or for «send the link again» | The account's address | Replaces the account's other verification tokens, the hold included, and goes by email. It keeps the wait and, while live, the place. The per-account limits count these tokens alone |

An emailed link whose email does not go loses its address and stays as a hold
([Emailing a Link](verification-links.md#verification-email)). Both last 24 hours, the default lifetime of the
`email_verification` purpose, and the link is `/verify-email#token=…`
([Single-use Account Tokens](../../architecture/security/account-tokens.md#account-tokens)).

---

## 🧩 The Functions {: #verification-functions }

| Function | What it does |
|----------|--------------|
| `async verification_required(session)` | Whether the global setting `require_email_verification` is on (`REQUIRE_EMAIL_VERIFICATION` of the settings registry, off by default) |
| `async links_can_go()` | Whether an email with a link can go out now: the instance not blocked ([`sending_blocked()`](delivery.md#send-email)), email usable (`email_config_state()`, read in a worker thread) and `LIBREFOLIO_PUBLIC_URL` ready ([`links_state()`](flows.md#links)) |
| `async ensure_verification_can_be_enabled()` | `EmailVerificationUnavailableError` (code `EMAIL_VERIFICATION_UNAVAILABLE`) unless `links_can_go()`: the guard of the option |
| `async awaiting_verification(session, user)` | Whether the account waits: inactive, with an unspent verification token |
| `async holds_place(session, user, *, now=None)` | Whether an inactive account already holds a place under `LIBREFOLIO_MAX_USERS`: it waits with a live link, which `user_usage()` counts |
| `async place_holders(session, *, now=None)` | The ids of every account `holds_place()` would say yes to, in one query: the `holds_place` of each account in `GET /users` |
| `async waiting_ids(session)` | The ids of every account `awaiting_verification()` would say yes to, in one query: the `pending_verification` of each account in `GET /users` |
| `async registration_email_verdict(address)` | Whether a registration from the client `address` may send its verification email now (below) |
| `async hold_for_verification(session, user, *, first, now=None)` | Inside `register_user()`'s transaction, once the account is written (below) |
| `async registration_email_work(user_id, *, engine=None, now=None)` | The verification email of a registration, after the answer, with a session of its own (below) |
| `async confirm_email(session, token, *, now=None)` | Spends a link and returns the account: [Confirming a Link](verification-links.md#verification-confirm) |
| `async resend_verification(session, *, identifier, password, address, now=None)` | «Send the link again», returning the email's language: [Sending the Link Again](verification-links.md#verification-resend) |

**`registration_email_verdict()`** returns a `RegistrationEmailVerdict` (`allowed`, `retry_after`, `by_address`,
`by_instance`) from two counters:

- the client address's, `delivery.ADDRESS_BUDGET` (`LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` an hour, 20 by default,
  through `client_rate_key()`; none for a request without an address);
- the instance's hourly budget (`LIBREFOLIO_SMTP_MAX_PER_HOUR`, peeked with `budget_status()`, only while email is
  usable).

Both are peeked first; the address's hit is recorded only when both admit, so a refused registration spends nothing.
The peeks and the hit are one decision (`one_decision()`): no other request takes the last unit in between.
When either refuses, `retry_after` is the longest wait of the counters that refuse.

The limit is read from the
environment at every call (`address_budget_limit()`) and passed to `hit(key, limit=…)`, as `send_email()` does: a
value that cannot be used does not raise, the default applies, since `email_config_state()` has turned email off and
reported it. So there is one limiter, nothing is read at import, and a test sets the variable
instead of reloading a module.

**`hold_for_verification()`** returns `False` for the instance's first account or with the option off. Otherwise,
unless `links_can_go()`, it raises `RegistrationError("EMAIL_VERIFICATION_UNAVAILABLE")` (imported inside the
function, since `registration_service` is its caller); else the account becomes inactive and gets the hold (flushed,
not committed), and it returns `True`.

**`registration_email_work()`** sends nothing when the account no longer waits (an administrator changed its status
meanwhile). It never raises: a refusal or a failure is logged, the account keeps waiting, and «send the link again»
works, at once after a failed email.

### ❌ Its Refusals

Every refusal is an `EmailError` with its `code`:

| Class | `code` |
|-------|--------|
| `EmailVerificationUnavailableError` | `EMAIL_VERIFICATION_UNAVAILABLE` |
| `EmailVerificationLinkInvalidError` | The token's status |
| `EmailVerificationNotNeededError` | `EMAIL_VERIFICATION_NOT_NEEDED` |
| `VerificationCredentialsError` | `INVALID_CREDENTIALS` |
| `VerificationAccountDisabledError` | `ACCOUNT_DISABLED` |
| `VerificationUserLimitError` | `USER_LIMIT_REACHED` |
