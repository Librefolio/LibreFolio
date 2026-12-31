# 🔁 Sessions and the Email Address

## 🔁 Session Revocation {: #session-revocation }

Each account has a session generation, `users.session_version`, which starts at [the time of its
creation](#new-account-version), and each session cookie carries the generation it was issued at, the `sv` claim.
Raising the account's version ends every session issued before it, on every device, at its next request.

There is no session store: the check compares one integer column of the user row that `get_current_user()` already
loads on every request.

### 🧩 The token and the check {: #session-version-check }

- **The token.** `create_jwt_token(user_id, ttl_hours, session_version)`
  (`backend/app/services/accounts/auth_service.py`) writes `sub` (the user id, as a string), `sv`, `iat` and `exp`, and
  `origin` for a session from the sign-in provider ([Short Sessions](sign-in.md#short-sessions)).
- **Decoding.** `decode_jwt_token()` returns `SessionClaims` (user id, session version, expiry and origin of the sign-in), or `None` for a token that is
  expired or badly signed, has no numeric `sub`, or whose `sv` is not an integer — a boolean included: `true` is not
  version 1.
- **The check.** `get_current_user()` (`backend/app/api/v1/auth.py`) checks the account first (*User not found*,
  *User account is disabled*). Then it refuses a token whose version differs from the account's, behind or ahead,
  with `401` *Session expired or invalid*: the answer to any invalid token, so nothing tells the holder why.
- While an account is deactivated, its cookies get *User account is disabled* first.
- **The re-issued cookie.** Login, password change, email change (one [synchronised from the
  provider](sign-in-provider.md#provider-link) too) and the setup of the initial administrator set a cookie at the
  account's current version. It lasts `session_ttl_hours` (24 hours when the setting cannot be read), but for a session
  a password would not open again: that one keeps its expiry.
- **Two helpers.** `issue_session_cookie()` is for a sign-in. A change uses `renew_session_cookie()`, which keeps the
  origin of the sign-in and decides the expiry ([Short Sessions](sign-in.md#short-sessions)).
- That cookie has the same name and attributes as the login cookie, so the browser replaces the old cookie instead of
  keeping both.

!!! note "A request in flight during a password or email change"

    A request the same device sent with its old cookie, and that reaches the server after the change is committed,
    gets `401`. The frontend's 401 interceptor (`frontend/src/lib/api/zodios-client.ts`) sends it to the login page
    (from any page but `/` and the anonymous pages of a link:
    [A 401 on a Link Page](../../frontend/components/features/auth/link-pages.md#link-page-401)), where the new cookie signs it
    straight back in. The race is benign, and the code does not try to close it.

??? info "Data from an earlier version"

    A cookie issued before session versions existed has no `sv`: it counts as session version `0`, the value the
    upgrade gives the accounts it finds. Nobody is signed out by the upgrade, and the first raise of an account's
    version ends those cookies like any other.

### 📋 What ends the sessions {: #what-ends-sessions }

`await user_service.end_sessions(session, user)` (`backend/app/services/accounts/user_service.py`) raises the version
by one, in the caller's transaction, and does not commit: the caller commits it with the change that asks for it.

| Change | Entry point | Sessions ended |
|--------|-------------|----------------|
| Password change | `POST /api/v1/auth/change-password` (`PasswordChangeModal`, Profile tab) | Every other session: the same response sets a new cookie at the new version, so the device that made the change stays signed in |
| Email change | `user_service.move_email()` (see below) | From the Profile tab: every other session, with a new cookie as for a password change. From the command line or the link: all of them |
| Owner's email change | A link of the instance owner's address change, spent by `POST /api/v1/email/email-change/confirm` → `instance_owner.confirm_email_change()` | All of them |
| Owner assignment | `instance_owner.assign_owner_and_send_reset()`, after a restore or the preparer of a backup; `instance_owner.assign_owner_keeping_password()`, after a restore that keeps the owner's password | All of them |
| Owner's account created | `instance_owner.create_owner_and_send_reset()`, after a restore with no account to take | None to end: the account is new |
| User limit | `user_service.deactivate_for_limit()`: an account deactivated because the user limit was lowered | All of them |
| Password reset | `./dev.py user reset` → `user_service.reset_password()`; a [reset link](../access_control/reset_links.md#reset-links) spent by `POST /api/v1/auth/password-reset` → `user_service.complete_password_reset()` | All of them |
| Deactivation | `./dev.py user deactivate` → `user_service.set_user_active(…, False)`; `PATCH /api/v1/users/{user_id}` with `is_active: false` → `user_service.update_user_status()` | All of them: a later activation does not bring them back |
| Demotion | `./dev.py user demote` → `user_service.set_user_admin(…, False)`; `PATCH /api/v1/users/{user_id}` with `is_superuser: false` → `user_service.update_user_status()` | All of them |
| Sign-out by an administrator | `POST /api/v1/users/{user_id}/sessions/revoke` | All of them |
| Setup of the initial administrator | A [setup link](../access_control/initial_admin.md#initial-admin) spent by `POST /api/v1/auth/setup` → `bootstrap_admin_service.complete_admin_setup()` | All of them (an account waiting for its setup has none); the same response sets a new cookie, which signs the administrator in |

- **Email change.** `move_email()` is reached three ways: with email links off, `PUT /api/v1/auth/profile` with a new
  `email` and the right `current_password` (Profile tab) → `user_service.update_profile()`; `./dev.py user set-email`
  → the same function; with email links working, the confirmation link of the new address
  (`email_change.confirm_profile_change()`). See [Changing the Email](#email-change).
- **The link ends all sessions**, because it is spent from the new address, not from a session.
- **Owner assignment.** The account gets the owner's address. Its password becomes unusable until the owner chooses one
  with the link; when the owner proved it at the confirmation of the restore, it stays and no link is sent.

### ➕ One increment in SQL {: #session-version-increment }

`end_sessions()` runs one Core statement on the session's own connection (`await session.connection()`):

```sql
UPDATE users SET session_version = session_version + 1 WHERE id = :id RETURNING session_version
```

It then sets the returned value on the object with `set_committed_value()`.

**Why in SQL.** Two requests can load the same account before either commits: the user changing the password, which
re-issues the device's cookie at the new version, and an administrator's «sign out everywhere». Adding one to the
object's own copy would store v+1 twice, and the cookie re-issued between them would survive. In SQL, the two raise
the version by two.

- **Core, not an ORM `update(User)`**, which would autoflush first. Nothing is flushed or refreshed: a field the
  caller already changed, such as a new hash, stays pending for the caller's commit, neither written early nor lost.
- **The version alone does not mark the object changed**: it is set as committed, since the statement already wrote it
  in the transaction.
- After the caller's commit the object still holds it (the request's session keeps its objects,
  `expire_on_commit=False`), so the cookie that `change-password` re-issues carries the new version.
- **The twelve call sites** await it with their own session: seven in `user_service` (`reset_password()`,
  `complete_password_reset()`, `update_user_status()`, `deactivate_for_limit()`, `set_user_active()`,
  `set_user_admin()`, `move_email()`), the `change-password` route, `revoke_account_sessions()` in
  `backend/app/api/v1/users.py`, `complete_admin_setup()` in `bootstrap_admin_service.py` and two in
  `instance_owner.py`.
- A call in the shape `end_sessions(user)` fails at once with a `TypeError`.

### 🙅 What leaves the version alone {: #version-unchanged }

Activation, promotion and logout leave the version alone. So does every refused operation:

- a new password that misses a [password rule](passwords.md#password-rules), wherever it is chosen;
- on `change-password`, a wrong current password, or a new password equal to it;
- on `PUT /auth/profile`, a missing or wrong current password, or an address or a username already taken;
- an unknown user; the last active administrator; *already an admin* or *not an admin*;
- the demotion of the initial administrator waiting for its setup
  ([The Setup Link's Lifecycle](account-token-links.md#setup-link-lifecycle)), and a cancellation of its setup link
  refused with `SETUP_COMPLETED`;
- a reset or setup link that is not valid, a link refused because its account was set up before included.

Nor do these, which change nothing that grants access: issuing a reset or setup link (it ends nothing until it is
spent), a `PATCH` whose values equal the current ones, and a profile change that changes no email (a new username, or
the stored email sent again, as written or in another A–Z case).

### 🔗 Reset links revoked with the change {: #reset-links-revoked }

The password change, an email change and `./dev.py user reset` also revoke the account's live
[reset links](../access_control/reset_links.md#reset-links), whoever issued them, in the commit of the change. Otherwise whoever
reads the mailbox — the old one, after an email change — could ask for a link through «forgot password» before the
change and spend it after, within its 30 minutes.

- The call is `token_service.revoke_tokens(…, purpose=AccountTokenPurpose.PASSWORD_RESET)`, as issuing and spending a
  link do.
- No other purpose is revoked: invitations and email-verification links stay. The account's setup links follow their
  own rule, retired by the new password and revoked by the new address
  ([Revocation](account-tokens.md#account-token-revocation)).
- Nothing is revoked for a refused change, the same address in another A–Z case, or a username alone.
- What it revokes is logged as *Account tokens revoked* (`count`, `user_id`, `purpose`), with no address.

### 🆕 The version of a new account {: #new-account-version }

Every account of the app is created by `user_service.create_user()`: registration, an invitation, the sign-in provider,
the command line, the initial administrator and the owner created after a restore. Its version is
`first_session_version()`: the time in milliseconds, or one more than the largest version of the database when the
clock is behind it.

- **The scale of a restore's value** (below), so versions only go up, whichever of the two gave them.
- **A time, not a counter**: `end_sessions()` still adds one.

`test_session_version.py` keeps `create_user()` the only place that creates an account.

### ♻️ After a restore {: #restore-session-version }

A restore sets the version of every account at once, without `end_sessions()`. The first start on a restored backup
([Restoring a Backup](backup-restore.md#backup-restore)), in its step `restore-commit`, gives every account of the
restored database the same version, through `sqlite3`: `max(R, A + 1, B + 1)`.

| Term | Meaning |
|------|---------|
| `R` | The restore time, in milliseconds |
| `A` | The largest version in the restored database |
| `B` | The largest version in the database of before, read by the start that applied the restore before it removed that database (`session_version_before` of the state); `0` when it cannot be read or holds no account, as on a new installation |

**Why a time.** `JWT_SECRET` is not in the backup and a restore does not change it, so where it is configured a cookie
issued before the restore keeps a valid signature. In the restored database an account's id and version can match
such a cookie, issued by the database of before or by one an earlier restore replaced. A time is above every version a
counter reaches in any of them.

- With a clock that is right the value is `R`, which a later `end_sessions()` still raises by one. The `max` only
  matters when the clock is behind a stored value.
- The value is recorded in the restore's state (`session_version`).
- Code: `_close_the_way_in()` in `backend/app/services/platform/instance_backup/apply.py`.

!!! example "A restore with a right clock"

    The database of before holds versions up to 7, the backup up to 3, and the restore runs at
    `R = 1,700,000,000,000`. Every account gets version 1,700,000,000,000: no cookie of either history carries it. A
    password change afterwards raises that account to 1,700,000,000,001.

### 🧪 Tests of session revocation {: #session-revocation-tests }

- `./dev.py test services session-version` (`backend/test_scripts/test_services/test_session_version.py`,
  in-process): the token, the check, the command-line callers and the refusals.
- Same file, contract 5: `end_sessions()` a coroutine function of `(session, user)`; its increment in the caller's
  transaction at once, committed by the caller only (a fresh connection still reads the old version, a rollback
  leaves it there); a field set before it left pending; two requests that loaded the account before either committed
  raising the version by two, the cookie re-issued between them refused.
- Same file, contract 7: the live reset links revoked by `reset_password()` and by a real address change in
  `update_profile()`; the account's setup link retired by the first and revoked by the second; every other link left
  as it was.
- `./dev.py test api session-revocation` (`backend/test_scripts/test_api/test_session_revocation_api.py`): the password
  change over HTTP, with two devices and a second account; REVOKE-003 to REVOKE-007, an administrator's reset link
  revoked by a password or an address change, kept by the own address in other A–Z capitals and by a refused change.
- The administrator API and the reset links: `./dev.py test api users-admin` and `./dev.py test api registration`.
- The restore's version: `./dev.py test services backup-apply` (the clock behind, a restore on top of another, then a
  password change that adds one, through the helper of contract 5, `_end_sessions_of()`).
- The email change has its own tests: see [Changing the Email](#email-change).

## ✉️ Changing the Email {: #email-change }

An account's email is a way into it: a password-reset link sent to that address lets whoever reads it choose the
password. With self-service «forgot password» ([A Forgotten Password](../../backend/email/flows.md#flow-forgot)), a moment
inside someone else's session — an XSS, a stolen cookie, a computer left unlocked — would become a permanent takeover:
change the email, ask for a reset, choose the password.

So an email change asks for the current password and ends the account's other sessions. No other route changes an
account's email. On the server, `./dev.py user set-email` does, through the same `user_service.update_profile()` and
without a password ([Command-Line Tools](../../../admin/cli_tools/index.md), «Change the Email Address of an Account»).

```mermaid
flowchart TD
    A["PUT /auth/profile<br/>new email"] --> B{"Protected<br/>account?"}
    B -- yes --> R1["409 ACCOUNT_PROTECTED"]
    B -- no --> C{"current_password<br/>sent?"}
    C -- no --> R2["400 CURRENT_PASSWORD_REQUIRED"]
    C -- yes --> D{"Past the sign-in<br/>limit?"}
    D -- yes --> R3["429 TOO_MANY_ATTEMPTS"]
    D -- no --> E{"Password<br/>right?"}
    E -- no --> R4["400 CURRENT_PASSWORD_INVALID<br/>failure counted"]
    E -- yes --> F{"Email links<br/>working?"}
    F -- yes --> G["pending: link to the new address,<br/>notice to the old one"]
    F -- no --> H["applied: address moved,<br/>other sessions ended, new cookie"]
```

### 🔎 What counts as an email change {: #email-change-definition }

- **Another address.** An `email` in the body that differs from the stored one, compared regardless of A–Z case with
  `user_service.same_email()`, in the route and in `user_service.update_profile()` alike (see
  [`USER`](../database/users_access.md#user)).
- **Not a change.** A username-only change, or the stored email sent again, needs no password, and a
  `current_password` sent beside it is not checked.
- **The stored email in another A–Z case** is the same address, so only its stored form changes: `email_verified_at`
  stays, no session ends, no cookie is set.
- **Letters outside A–Z** compare as written: `Émile@example.com` and `émile@example.com` are two different addresses,
  and changing one into the other is an email change.

### 🔐 The password, checked first {: #email-change-password }

- **The body.** `UpdateProfileRequest` (`backend/app/schemas/auth.py`) has an optional `current_password` of at least
  one character: an empty string is refused with `422`.
- **Checked first.** The route (`update_profile()` in `backend/app/api/v1/auth.py`) checks the password before
  anything else, uniqueness included, so whoever lacks it cannot probe which addresses are registered.
- Only the [failed sign-in limit](passwords.md#login-limit) comes before, and past it refuses with `429` without
  checking the password.
- A wrong current password counts toward that limit under the account's username, as on the password change.
- bcrypt runs in a worker thread (`asyncio.to_thread(verify_password, …)`), as for the password change.

### ⏳ Email links working: the address waits {: #email-change-pending }

When `email_change.verification_mode()` is `"verified"` (email usable and links ready), the route does not change the
address once the password is right. `_ask_for_email_change()` answers `email_change: "pending"`, with the account
unchanged, no session ended and no new cookie.

- A link of 24 hours (token purpose `email_change`, page `/confirm-email-change`) goes to the new address, and a notice
  to the old one.
- The address moves only when the link is spent: `email_change.confirm_profile_change()` →
  `user_service.move_email()`, the address verified, all sessions ended.
- A new `username` sent beside it is saved first.
- The pending change is read through `email_change.pending()`, cancelled by `DELETE /api/v1/auth/profile/email-change`
  (`204` always) and sent again by `POST /api/v1/auth/profile/email-change/resend` (no password).
- `POST /api/v1/auth/change-password` revokes a pending change (`user_service.revoke_pending_email_change()`).

### ⚡ Email links off: the change applies at once {: #email-change-immediate }

With links off (`"immediate"`), the answer says `email_change: "applied"`.

- **The sessions.** `user_service.update_profile()` reaches `end_sessions()` through `move_email()`, revokes the
  account's live reset links ([Reset links revoked with the change](#reset-links-revoked)) and sets
  `users.email_verified_at` back to `NULL`, all in the commit of the new address. The new address is not verified, and
  in this mode no flow verifies it.
- **The cookie.** The route then sets a new session cookie through `issue_session_cookie()`, as `change-password`
  does: the device that made the change carries on, and every other session gets `401` at its next request.
- A username-only change ends no session, nor does a refused one.

### 📨 The notice and the log {: #email-change-notice }

- **The notice.** After a change of address, the route queues `email_changed_work()` with the address read before the
  change. After the answer, two short emails go out, the old address first
  ([An Email Address Changes](../../backend/email/email-change.md#flow-email-changed)).
- The old address gets a notice that shows nothing of the new one; the new address a confirmation that it is now the
  account's address, showing nothing of the old one.
- The same function runs when the link of a pending change is spent (`POST /api/v1/email/email-change/confirm`). It
  changes neither the answer nor the cookie; with email off, nothing is sent.
- **The log.** Neither the route nor `user_service.update_profile()` writes an address, because no address goes in any
  log. *Profile updated* and *User profile updated* carry `user_id`, `username` and `email_changed`, true only when the
  address changed.

### 📮 Answers of `PUT /auth/profile` {: #email-change-answers }

| Answer | `detail` | When |
|--------|----------|------|
| `409` | `{"error_code": "ACCOUNT_PROTECTED", "message": …}` | An email change on the protected account (the paying administrator of a managed instance): refused before the password is asked or anything is validated |
| `400` | `{"error_code": "CURRENT_PASSWORD_REQUIRED", "message": …}` | An email change without `current_password`, left out or `null` |
| `429` | `{"error_code": "TOO_MANY_ATTEMPTS", "message": …}`, with `Retry-After` | An email change with a `current_password`, while the account's username or the request's address is past the [failed sign-in limit](passwords.md#login-limit): the password is not checked |
| `400` | `{"error_code": "CURRENT_PASSWORD_INVALID", "message": …}` | A wrong `current_password` (note 1) |
| `400` | `{"error_code": "USERNAME_INVALID", "message": …}` | A new `username` holding `@` (note 2) |
| `400` | *Email already registered* or *Username already taken*, plain strings, without the service's code (`EMAIL_TAKEN`, `USERNAME_TAKEN`) | The password was right, or not needed, but the address or the name is taken (note 3) |
| `422` | Validation errors | An empty `current_password`, an invalid `email`, a `username` outside 3–50 characters |
| `429` / `409` / `502` | `EMAIL_RATE_LIMITED` (with `Retry-After`); `EMAIL_UNAVAILABLE` or `EMAIL_LINKS_UNAVAILABLE`; `EMAIL_DELIVERY_FAILED` | Only with email links working, when the link is asked (note 4) |
| `200` | — | With links working, an email change answers `email_change: "pending"` and writes nothing else. Otherwise the change is committed: after an email change, the answer sets the new `session` cookie, and the log has *Email changed, other sessions ended* (`user_id`) |

Every refusal writes nothing.

1. **Wrong `current_password`.** The failure counts toward the [failed sign-in limit](passwords.md#login-limit) under
   the account's username, and the warning *Email change refused: wrong current password* goes to the log with
   `user_id`.
2. **`USERNAME_INVALID`** follows [rule 1](sign-in.md#sign-in-identifier); the name the account already has is not
   checked again. It comes after the password when the email changes too. The route answers the code of the service's
   refusal, never its wording ([Refusals with a code](sign-in.md#username-refusal-codes)); a length outside 3–50 never
   gets here, the `422` comes first.
3. **Taken.** The address belongs to another account, or is another account's username, in any A–Z case
   ([rule 2](sign-in.md#sign-in-identifier)); or the name belongs to another account, compared exactly.
4. **Sending the link.** A sending limit, email turned off meanwhile, or a server that refuses the message. Nothing
   waits; a new `username` stays saved.

The [Profile tab](../../frontend/components/features/settings/profile.md#profiletab) asks for the password in the email row;
the user's side is [Profile](../../../user/settings/profile/index.md), section «Changing Your Email».

### 🧪 Tests of the email change {: #email-change-tests }

- `./dev.py test api profile` (`backend/test_scripts/test_api/test_profile_api.py`, PROF-010 to PROF-022, in-process):
  the refusals, the taken address not revealed without the password, the sessions with two devices, the
  username-only and same-email guards, the own address and another account's in another A–Z case, no address in the
  route's log.
- `./dev.py test services user-profile` (`backend/test_scripts/test_services/test_user_profile.py`):
  `TestUpdateProfileEmailVerification` for `email_verified_at`; UPROF-001 and UPROF-002, no address in the service's
  log.
- `./dev.py test services email-case` (`backend/test_scripts/test_services/test_email_case.py`): the A–Z rule on the
  service, the index and the lookups.
- The tab: `./dev.py test front-utility component-unit` (`tabs/ProfileTab.test.ts`) and
  `./dev.py test front-utility settings` (`frontend/e2e/settings.spec.ts`, its «A6e» block).
