# 🛠️ The Administrator API

What an administrator can do to the other accounts over HTTP, how each change is decided under SQLite's write lock,
which accounts are protected, and how the owner of a managed instance changes its address.

---

## 🛠️ Routes {: #admin-user-api }

The routes are in `backend/app/api/v1/users.py`, under `/api/v1/users`. Every one is behind `require_admin` (`401`
without a valid session, `403` *Admin access required* for a regular account), except `GET /users/search`, which any
signed-in user may call: it fills the user pickers, without email addresses, except the administrators' with
`admins=true` (the hint that points a regular user to an administrator). The public half of the
[address probe](../security/address-probe.md#address-probe) is in `auth.py`.

The static paths (`/users/search`, `/users/invites`, `/users/account-links`, `/users/over-limit`,
`/users/address-probe`) are declared before `/users/{user_id}`, so none is read as a user id.

| Route | Body | Does | Answers |
|-------|------|------|---------|
| `GET /users` | — | Every account, oldest first ([fields](#the-account-list)) | `200` |
| `PATCH /users/{user_id}` | `{is_active?, is_superuser?, cancel_setup?}` | `update_user_status()` ([below](#changing-an-account)) | `200` with the account; see the refusals |
| `GET /users/{user_id}/deletion-preview` | — | `preview_user_deletion()`, writes nothing | `200` `AccountDeletionPreviewRead`; `404` |
| `DELETE /users/{user_id}` | — | `delete_account()`: [Deleting an Account](account_deletion.md#admin-account-deletion) | `204`; `404`; `409`; `500` |
| `POST /users/{user_id}/password-reset-link` | — | A [reset link](reset_links.md#reset-links), shown once | `201` `{token, path, url, expires_at}`; `404` |
| `POST /users/{user_id}/sessions/revoke` | — | `end_sessions()`: every device is signed out at its next request | `204`; `404` |
| `POST /users/{user_id}/onboarding/reset` | optional `{flow}` | `reset_onboarding_progress()` ([below](#onboarding-reset)) | `204`; `404`; `422` for an unknown flow |
| `GET /users/account-links` | — | `account_links.list_links()` ([below](#account-links)) | `200` |
| `POST /users/invites` | `{grants_admin=false, email?}` | `create_invite()`, the link shown once ([Invitations](registration.md#invitations)) | `201` `{invite, token, path, url}`; `409` `REGISTRATION_DISABLED` or `USER_LIMIT_REACHED` |
| `DELETE /users/account-links/{link_id}` | — | `account_links.revoke_link()` ([below](#account-links)) | `204`; `404`; `409` `LINK_NOT_REVOCABLE` |
| `GET /users/over-limit`, `POST /users/over-limit/resolve` | — / `{keep_user_ids}` | [Over the limit](registration.md#over-the-limit) | |
| `POST /users/address-probe` | — | `issue_probe_nonce()` ([below](#address-probe-nonce)) | `200` `{nonce, expires_at}`; `503` `INSTANCE_KEY_UNAVAILABLE` |
| `GET /auth/address-probe?nonce=…` | — | Public: `verify_probe_nonce()` | `200` `{match}` |

- The `404` of the routes on one account also covers an account deleted since the route's first read
  ([Decided under the write lock](#decided-under-the-lock)).
- `path` is `token_path()`: the page, with the token in the fragment (`#token=…`, see
  [Links in Use](../security/account-token-links.md#account-token-links)). `url` is `LIBREFOLIO_PUBLIC_URL` followed by the path
  (`public_link()`), `null` when the variable is unset or invalid.

### 📋 The Account List {: #the-account-list }

Each account of `GET /users` carries `id`, `username`, `email`, `is_active`, `is_superuser`, `created_at`, and:

- `protected`: see [Protected Accounts](#account-protection).
- `holds_place`: inactive and waiting for its email verification with a live link, so its place is already counted
  (`place_holders()`, one query; see [Email Verification](../../backend/email/verification.md#verification)).
- `pending_verification`: inactive and waiting for its email verification, a link neither used nor revoked, live or
  expired, so the Users tab badges it (`email_verification.waiting_ids()`, one query). `holds_place` says whether it
  still holds a place.
- `pending_setup`: the [initial administrator](initial_admin.md#initial-admin) waiting for its setup
  (`registration_service.pending_admin_ids()`, one query; see [Places and the Users tab](setup_link.md#places-and-the-users-tab)).
- `pending_email_change`: a change of address asked from Profile waits for its link; the address is not the
  account's yet, and the link can be revoked among the account links (`email_change.pending_ids()`, one query).
- `avatar_url`: the avatar the account's user settings store, an uploaded image or an address; `null` without one or
  without a settings row (`user_service.avatar_urls()`, one query).

The list also carries `usage: {used, max_users, billing_url}` ([The User Limit](registration.md#user-limit)).

---

## ✏️ Changing an Account {: #changing-an-account }

`PATCH /users/{user_id}` runs `update_user_status()`, all or nothing. An omitted field, or a value equal to the
current one, changes nothing, with two exceptions for `is_active: false` on an account already inactive:

- one waiting for its email verification ends the wait, as `user deactivate` does: its links revoked, its place free;
- the initial administrator waiting for its setup has its setup links revoked: the
  [cancellation](setup_link.md#setup-cancel) of its link.

`cancel_setup: true` (default `false`) makes the request that cancellation and nothing else: an account that does not
wait for its setup is left as it is. Any other account deactivated has the setup links it never consumed retired.

- A deactivation or a demotion ends every session of the account.
- A change of `is_active` revokes the account's email-verification links and retires its setup links.
- The answer carries the same flags as the list: `holds_place`, `pending_verification` (from
  `awaiting_verification()`), `pending_setup`, `pending_email_change` and `avatar_url`. `holds_place` and `pending_verification` are `false` once a wait has ended; `pending_setup` stays `true`
  after a cancellation.

The refusals, in the order they are checked. The route checks the first five on its first read; `update_user_status()`
decides the last three under the [write lock](#decided-under-the-lock):

| Answer | When |
|--------|------|
| `422` | `cancel_setup: true` without `is_active: false` (`AdminUserUpdateRequest`) |
| `404` | No such account |
| `409` `ACCOUNT_PROTECTED` | A deactivation, a demotion or a cancellation of a [protected account](#account-protection) |
| `409` `PENDING_SETUP` | `is_superuser: false` or `is_active: true` on the initial administrator waiting for its setup (`is_pending_admin()`); nothing changed |
| `409` `USER_LIMIT_REACHED` | A reactivation over the limit, counted under the write lock, unless the account `holds_place` |
| `404` | The account was deleted since the route's first read |
| `409` `LAST_ADMIN` | The last active administrator deactivated or demoted |
| `409` `SETUP_COMPLETED` | `cancel_setup: true` on an account no longer waiting ([A setup completed meanwhile](setup_link.md#setup-completed-meanwhile)); nothing changed |

---

## 🧰 Other Routes on Accounts

### 🔁 Onboarding Reset {: #onboarding-reset }

`reset_onboarding_progress()` puts one flow, or every flow without `{flow}`, back to `pending`, steps included, with
`completed_at` and `skipped_at` cleared.

### 🔗 Account Links {: #account-links }

- **`GET /users/account-links`** lists every [account token](../security/account-tokens.md#account-tokens), of every purpose, newest
  first, except [the row that was never a link](../security/account-tokens.md#unproved-address). It never returns the
  token nor its hash.
- Each link carries `id`, `purpose`, `revocable`, `username`, `email`, `grants_admin`, `created_by_username`,
  `created_at`, `expires_at`, `revoked_at`.
- `state` is `revoked`, `used`, `expired` or `open`, read in that order, as `inspect_token()` does: a retired link
  reads `revoked`.
- `used_at` comes with `used_by_username`, the name of the account that spent it: `consumed_by_user_id`, or the link's
  own account for a purpose other than `invite`.
- **`DELETE /users/account-links/{link_id}`** stops an open link of a purpose in `REVOCABLE_PURPOSES` (`invite`,
  `password_reset`, `email_verification`) at once; an invitation frees its place. One conditional `UPDATE`: a link
  spent meanwhile is not revoked.
- An `email_change` link asked from Profile (created by its own account) is revocable too. `404` when no such link is
  open.
- **`409` `LINK_NOT_REVOCABLE`** answers an open `admin_setup` link ([cancelled from its account](setup_link.md#setup-cancel))
  and the owner's `email_change` link: the host's address drives it, and the next start issues it again.

### 📡 Address Probe Nonce {: #address-probe-nonce }

- `POST /users/address-probe` returns a signed nonce for the [address probe](../security/address-probe.md#address-probe), valid
  120 s and stored nowhere; a new one at every call. `503` `INSTANCE_KEY_UNAVAILABLE` when the
  [instance key](../security/secrets.md#instance-key) cannot be used.
- `GET /auth/address-probe?nonce=…` answers the same with or without a session: whether this instance issued the
  nonce. Readable from any origin (`Access-Control-Allow-Origin: *`). `{match: false}` for anything not issued here or
  expired, never `422`.

---

## 📜 Logs

Each change writes a structured log event with the id of the account or of the invitation, and the administrator's
(`admin_id`, or `created_by_user_id` for an invitation or a reset link). None carries the token or its hash:

*Invitation created*, *Account link revoked by an administrator*, *Account updated by an administrator*, *Account
deleted by an administrator*, *Password reset link created*, *Sessions ended by an administrator*, *Onboarding reset
by an administrator*.

---

## 🔒 Decided under the Write Lock {: #decided-under-the-lock }

A path that changes an account reads it, then takes SQLite's write lock and reads it again before its first write.

1. `user_service.refreshed_under_lock(session, user)` calls `backend.app.db.session.begin_writes()`, then selects the
   id.
2. When the account was deleted in between, it rolls back and answers `False`. The caller answers as for an account
   that does not exist: `404` *User not found* (the bare string of `_user_or_404()`), or `User '<username>' not found`
   on the command line.
3. Otherwise it refreshes the account: a setup completed or a promotion committed by another request since the first
   read is seen.

The refusals a route makes on its first read (`SELF_DELETION`, `ACCOUNT_PROTECTED`, `PENDING_SETUP`) write nothing.
What each path reads under the lock:

- `PATCH /users/{user_id}` (`update_user_status()`, `"NOT_FOUND"` for an account gone): the last-administrator rule,
  «waiting» for a [cancellation](setup_link.md#setup-completed-meanwhile), and the change;
- `DELETE /users/{user_id}`: whether the account is an administrator and whether it still waits for its setup, so one
  set up or promoted since the first read answers `409` `DEMOTE_FIRST`;
- `POST /users/{user_id}/password-reset-link`, `/sessions/revoke` and `/onboarding/reset`: whether the account exists;
- `DELETE /api/v1/auth/users/me`: the other active administrators, so of the last two deleting their own accounts at
  once, the second gets `400` `LAST_ADMIN`;
- `./dev.py user activate`, `deactivate`, `promote` and `demote` (`set_user_active()`, `set_user_admin()`): the
  last-administrator guard, then «waiting».

The [user limit](registration.md#user-limit) is counted under the lock too: the `PATCH` reactivating an account takes
it before `user_usage()`, and `create_invite()` before its count. A refusal rolls back and lets the lock go.

```mermaid
sequenceDiagram
    participant R as Route
    participant DB as SQLite
    participant X as Other request
    R->>DB: read account
    X->>DB: commit (setup done)
    R->>DB: begin_writes() + read again
    DB-->>R: account as committed
    R->>DB: decide, write, commit
```

---

## 🛡️ Protected Accounts {: #account-protection }

`user_service.account_protection(user) -> Optional[str]` gives the reason why nobody may delete, deactivate or demote an
account, or `None`. It is the hook for the owner of a managed instance, the administrator who pays for it
(`PAYING_ADMINISTRATOR`). On any other profile it returns `None` for every account.

On a managed instance (`LIBREFOLIO_PROFILE=managed`):

- the account recorded as the instance owner (`users.is_instance_owner`) is protected by that mark alone, whatever its
  address and whatever the variable says;
- once the startup step `owner-sync` has read the owner (`user_service.note_recorded_owner()`), the mark decides alone
  when an owner is recorded: an account holding the address of a variable changed in conflict is a stranger, never
  protected;
- when the step recorded nobody, the account with the address of `LIBREFOLIO_ADMIN_EMAIL` (A–Z case aside) is protected
  only while it is an active administrator, the criterion by which the step records an owner;
- before the step has run (a command, a test), the address alone protects.

Where the hook acts:

- `GET /users` reflects it in `protected` (`AdminUserRead`), as do the accounts `PATCH` returns.
- `DELETE /users/{user_id}`, and a `PATCH /users/{user_id}` that deactivates, demotes, or cancels the setup link of the
  waiting initial administrator, answer `409` `ACCOUNT_PROTECTED` with that `reason`. The `PATCH` checks it first
  (`update_account()` asks the hook about `cancel` as about a deactivation or a demotion).
- Promoting or reactivating a protected account is not refused.
- The command line stays above protection: `./dev.py user deactivate`, `user demote` and the other user commands never
  read the hook, as the operator of the server may do what the administrator API refuses.

---

## 📬 The Owner's Address {: #owner-email-change }

The protected owner cannot change its address from the app: `PUT /auth/profile` answers `409 ACCOUNT_PROTECTED`. The
change starts at the host, and `backend/app/services/accounts/instance_owner.py` runs it.

### 🔄 At Startup: `startup_owner_sync()`

The startup step `owner-sync` runs right after `restore-commit` (which revokes every live one-time link after a restore,
and would kill a link issued before it). It is skipped while the instance serves no data, and acts only on a managed
instance with a usable variable.

| Situation | What it does |
|-----------|--------------|
| A waiting initial administrator (`pending_admin`) | Nothing: `bootstrap_admin_service` makes it follow the variable |
| No owner recorded | Records the account with the variable's address, only if it is an active administrator; otherwise logs an error and records nobody |
| The owner has the variable's address | Nothing; stale links revoked |
| Another account holds the address | `blocked`: an error line, no change |
| A live `email_change` link already carries the address | `waiting`: nothing resent |
| Otherwise | Revokes the owner's older links and issues a new one (below) |

- **The new link** lasts 7 days, with `email` set to the new address. It is issued under
  SQLite's write lock, so two workers issue one.
- It is emailed to the **new** address in a background task (`build_email_change_confirmation()`). When the
  email does not go, one warning gives the `reason`, never the link ([The Owner's Link](#owner-link)).
- **`owner_change_status(session)`** answers `"pending"`, `"blocked"` or `None` for the security checks and the hosting
  panel. It only reads, and never returns an address.

### ✅ The Confirmation

`POST /email/email-change/confirm` (`confirm_owner_email_change`, no session) calls `confirm_email_change()`, which
spends the link and, in the same transaction:

1. checks that the instance is managed, that the token's account is the recorded owner, that the token's address is
   still the variable's, and that no other account holds it;
2. sets the address (verified), ends the owner's sessions, and revokes its other change links and its reset links.

A link that no longer matches is revoked and answers `TOKEN_INVALID` `revoked`. The notice to the old address is
`flows.email_changed_work`, as for the profile.

The same route serves the changes a user asks for from Profile; `email_change.link_flow()` tells the two flows apart by
`created_by_user_id`. A Profile link confirms only with the session of its account; without it, `403`
`EMAIL_CHANGE_SIGN_IN_REQUIRED` ([A Change Asked from Profile](../../backend/email/email-change.md#flow-profile-email-change)).

### ✉️ The Owner's Link {: #owner-link }

Two links are the owner's: the confirmation above, and the password link `assign_owner_and_send_reset()` or
`create_owner_and_send_reset()` issues after a restore (none when it keeps the owner's password). Either opens the
owner's account, so neither is ever logged, printed or returned: it reaches the owner by email only.

- **`account_tokens.sent_at`** is written by whoever emails the link, once the email went. An email that went whose mark
  cannot be written still counts as sent in the answer; the failure is logged.
- **`resend_owner_link(session)`**, behind `./dev.py user owner-link`, sends the pending link again.
- **`owner_link_status(session)`** gives its purpose, whether it was sent, its expiry and whether it expired. It is `None`
  exactly when there is no link to send again.

Both read the pending link the same way (`_pending_link()`):

1. the last link for the variable's address, while the change is `pending`, even expired or refused. A `blocked` change
   has none;
2. otherwise the last password link marked with the owner's address, neither used nor revoked, even expired. An ordinary
   «forgot password» link carries no address, so it is never the pending one.

`None` after a restore does not mean that the owner chose a password. A «forgot password» request goes through
`create_password_reset()`, which revokes the restore's link, expired or not. If its email then fails, the new link is
revoked too: no link is left, and `resend_owner_link()` answers `no_pending_link`.

A link issued before the `sent_at` column existed has it empty, so it reads as not sent until it is used or replaced.

```mermaid
flowchart TD
    A["resend_owner_link()"] --> B{"Managed, an owner,<br>a pending link?"}
    B -->|"no"| R3["Not sent: the old link<br>is not touched"]
    B -->|"yes"| C{"Not blocked, email usable,<br>public URL, budget left?"}
    C -->|"no"| R3
    C -->|"yes"| D["Under the write lock: read again,<br>revoke, issue for 7 days,<br>compose the email, commit"]
    D --> E{"Email accepted?"}
    E -->|"yes"| R0["Sent: sent_at written"]
    E -->|"no"| R5["Not sent: the old link<br>no longer works"]
```

What can be known without sending is checked before the revocation, so a fault seen in time costs nothing. The email is
composed before the commit for the same reason. The command and the server share the hourly budget ([The Stored Limiter](../../backend/email/limits.md#attempt-store)).

The words of an SMTP server that quotes the link back are masked
([What Is Logged](../../backend/email/delivery.md#logs)), and the `repr` of `IssuedToken` and `EmailContent` leaves the
token and the body out.

### 📬 The Address Confirmed {: #owner-email-confirmed }

`owner_email_confirmed(session)` tells the hosting panel whether the owner proved that they read the mailbox of
`LIBREFOLIO_ADMIN_EMAIL`. It only reads the stored links and never returns an address.

**A link of the host** is one it issued to the recorded owner for that address: purpose `email_change` or
`password_reset`, no `created_by_user_id`, the variable's address in `email`. One revoked still counts as issued, never
as used. A restore that keeps the owner's password leaves
[a row in its place](../security/account-tokens.md#unproved-address), never opened: `False`.

**A «forgot password» link can only turn the answer into `True`.** `user_service.emailed_on_request()` tells it from the
others: a `password_reset` with no creator and no address, but with `sent_at`.

- Only `forgotten_password_work()` writes `sent_at` on such a link: for the recorded owner of a managed instance, once
  the email went.
- A link of `user reset-link` has no `sent_at`; an administrator's has a creator. Neither counts, even if the app then
  emails it.
- It stores no address and needs none. Every change of `users.email` revokes the account's live reset links, so a link
  that can be used went to the address of that moment. A test lists the places that write `users.email`.
- It counts only while its use is the last writing of the address: its `consumed_at` equals `email_verified_at`, which
  the use wrote. A clock set back since changes nothing.

```mermaid
flowchart TD
    A{"Managed, a usable variable,<br>a recorded owner?"} -->|"no"| N["None"]
    A -->|"yes"| B{"The owner's address<br>is the variable's?"}
    B -->|"no"| F["False"]
    B -->|"yes"| C{"A link of the host emailed and used,<br>not before the address was written?<br>Or a «forgot password» link,<br>at that very instant?"}
    C -->|"yes"| T["True"]
    C -->|"no"| D{"A link of the host opened<br>without sent_at?"}
    D -->|"yes"| N
    D -->|"no"| E{"Any link of the host?"}
    E -->|"yes"| F
    E -->|"no"| N
```

- **`users.email_verified_at` is the clock.** The click writes it and the link's `consumed_at` with the same instant; an
  address written by a command leaves it empty. So «not before» fails for an address rewritten later. A «forgot
  password» link writes it when it is used (`spend_password_reset()`); a reset link that does not count leaves it alone.
- **Without `sent_at` nothing is certain**: the host may have handed the link over, as the log did before the column
  existed.
- **The route adds the restore.** `_owner_email_confirmed()` in `backend/app/api/v1/panel.py` answers `None` while a
  restore is under way, cannot be read or still owes the owner their account. It reads the restore before the links.

**An opened link is the proof, so only two places delete one**: `_neutralise_tokens()`, when an account is handed to the
owner, and [the commit of a restore](../security/account-tokens.md#restore-revokes-links). A test searches the code for
any other deletion. Cleaning up old links must keep the owner's opened ones, or `True` becomes `None`.

---

## 🧪 Tests

| Command | File | Covers |
|---------|------|--------|
| `./dev.py test api users-admin` | `backend/test_scripts/test_api/test_users_admin_api.py` | The administrator API, its guards and its logs; the deletion and its preview; in process: the protection hook replaced, the log event, an injected failure; `avatar_url` (UADM-AV-01 to 04) and `pending_verification` (UADM-VER-01 to 05) in `GET /users` and in the `PATCH` answer; `TestDecidedUnderTheWriteLock` (UADM-LOCK-01 to 15) |
| `./dev.py test api account-deletion` | `backend/test_scripts/test_api/test_account_deletion_api.py` | The own deletion and its preview over HTTP; its `TestDecidedUnderTheWriteLock` (ACCDEL-LOCK-01 to 03) |
| `./dev.py test services admin-bootstrap` | `backend/test_scripts/test_services/test_admin_bootstrap.py` | The user CLI read under the lock (LOCK-CLI-01, LOCK-CLI-02) |
| `./dev.py test services owner-link`, `./dev.py test utils user-cli-owner-link` | `test_owner_link.py`, `test_user_cli_owner_link.py` | The owner's link: in no log, sent again, its state, which one confirms the address, a «forgot password» one included, and the places that write `users.email`; the command's exit codes and JSON line |
| `./dev.py test services owner-email-change`, `./dev.py test api owner-email-change`, `./dev.py test db migration-005` | — | The owner's address |

The lock tests run without threads: a rival commits on another connection right before the code's first write. The
address probe has its own tests, listed in [Address Probe](../security/address-probe.md#address-probe).
