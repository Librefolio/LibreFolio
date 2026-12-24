# 🔗 Links That Carry a Token

Every [single-use account token](account-tokens.md#account-tokens) reaches its user as a link. This page says what
protects those links, then follows the setup link of the initial administrator through its whole life.

## 🔗 Links in Use: Invitations, Password Resets, Email Verification and the Setup Link {: #account-token-links }

Every purpose has callers: invitations, password-reset links, email verification, email-change links and the setup
link of the initial administrator. Their own rules are elsewhere:

| Link | Its rules |
|------|-----------|
| Invitation, password reset | Who may register, the user limit, each endpoint's answers: [Registration, Invitations and the Admin API](../access_control/index.md#registration) |
| Email verification | [Email Verification](../../backend/email/verification.md#verification) |
| Email change | [Changing the Email](sessions.md#email-change), [A Change Asked from Profile](../../backend/email/email-change.md#flow-profile-email-change) |
| Setup link | [The Initial Administrator](../access_control/initial_admin.md#initial-admin) |

What protects their tokens follows.

### 🧑‍💼 Issuing and Spending {: #issuing-and-spending-links }

- **Only an administrator, or whoever runs the server, issues a link it can see.** `POST /api/v1/users/invites` and
  `POST /api/v1/users/{user_id}/password-reset-link` require an administrator; `./dev.py user invite` and
  `./dev.py user reset-link` run on the server. The token is in that response, or printed by that command, once. A
  lost link is replaced with a new one.
- **The setup link has no route that issues it.** The startup issues it, from the variables the operator set on the
  server, and `./dev.py user setup-link` replaces it.
- **«Forgot password» sends its link only by email**, to the account's own address and within its limits: nobody sees
  that token but the mailbox ([A Forgotten Password](../../backend/email/flows.md#flow-forgot)).
- **Only the newest reset link of an account works.** Issuing one revokes the account's live reset links, and spending
  one revokes any other. A password change, an email change and `./dev.py user reset` also revoke them
  ([Session Revocation](sessions.md#session-revocation)).
- **Only the newest setup link works.** A setup link re-armed by a new `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`, or issued
  by `setup-link`, revokes the earlier ones, and the setup revokes any other. A setup link left live beside a consumed
  one sets nothing ([The Setup Link's Lifecycle](#setup-link-lifecycle)).
- **A setup link works only while its account waits for it.** An activation or a new password, by any way but the
  link, retires the account's setup links in the same commit, and a new address revokes them. A deactivation revokes
  those of the waiting administrator and retires those of any other account
  ([every case](account-tokens.md#account-token-revocation)).
- **A verification link is never shown, only emailed, to the account's own address.** Registration issues a token
  without an address (the «hold»), whose text never leaves the server. The link goes by email, built from
  `LIBREFOLIO_PUBLIC_URL`; «send the link again» asks for the account's password first.
- **Each new verification link revokes the account's others**, and spending one activates the account in the same
  commit. `confirm_email()` refuses a token without an address, and revokes one emailed to an address the account no
  longer has.
- **Spending is atomic with its effect.**
    - An invitation is consumed in the transaction that creates its account; if the account cannot be created, the
      invitation stays unspent.
    - A reset link, in the commit that sets the new password, raises the session version and revokes the other links.
      It does the same when it [links the account to the sign-in provider](sign-in-provider.md#provider-reset-link).
    - A setup link, in the commit that sets the password, activates the account, raises the session version and
      revokes the other setup links. One presented for an account already active, or one of whose other setup links
      was consumed, is refused, and every setup link of that account retired.
- **The links of a managed instance's owner are only emailed.** The confirmation of a new address and the password link
  of a restore are in no log and no output; `./dev.py user owner-link` replaces one that did not go
  ([The Owner's Link](../access_control/admin_api.md#owner-link)).

### 🕵️ What a Guesser Learns {: #what-a-guesser-learns }

- **Inspecting tells a guesser nothing.** `POST /api/v1/auth/tokens/inspect` is public and writes nothing. Only a
  valid token gets details: the expiry, plus the role and email of an invitation or the username of a reset or setup
  link. Any other token gets its status alone; a token presented for another purpose is `unknown`.
- **Anonymous answers say nothing about the users but whether there is one.** The `409` `USER_LIMIT_REACHED` of
  `POST /auth/register` carries no count and no billing link.
- **Counts go only to who may see them.** The administrator's routes add `limit`, `used` and `billing_url`. The
  hosting panel's `GET /panel/status`, behind its token, adds `users_used`, `users_limit` and `users_over_limit` (a
  yes or no), no billing link.
- **`GET /system/instance` publishes about accounts only** the registration mode, whether a variable locks it, whether
  the instance has no account yet ([The First-Account Flag](endpoints.md#first-account-open)), and the
  [password rules](passwords.md#password-rules), the same on every instance.

### 🧭 The Token in the Address Bar and in the Log {: #token-in-address-bar }

- **The token rides in the fragment, never in the query string.** `token_path()` builds `/invite#token=…`,
  `/reset-password#token=…`, `/verify-email#token=…`, `/setup#token=…` and `/confirm-email-change#token=…`.
- **Why the fragment.** A browser never sends the fragment to the server, nor puts it in a `Referer`. So the token
  stays out of the server's access log and of every proxy's log on the way; in the query string it would be in all of
  them.
- **The page reads it with JavaScript** (`location.hash`); a `token` in the query string is not read at all.
- **A token given through `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`** holds only the unreserved characters of a URL, so the
  hosting panel builds the very same link itself, with nothing to encode.
- **The link pages hide and keep the token.** `/invite`, `/reset-password`, `/verify-email`, `/setup` and
  `/confirm-email-change` read the token when they mount, then put the bare path in the address bar
  (`replaceState`): the token stays out of the history and of a bookmark, and in memory only.
- **They listen to `hashchange`.** A link pasted into a tab already on the page changes only the fragment and loads
  nothing, so the page reads the new token there.
- **They declare `<meta name="referrer" content="no-referrer">`**: a link followed from them sends no `Referer` at
  all. Their components: [Authentication Components](../../frontend/components/features/auth/link-pages.md#link-pages).
- **`/verify-email` does not inspect its token first** and spends it only on its owner's click, so that a mail filter
  opening the link in a browser of its own verifies nothing
  ([In the Frontend](../../backend/email/verification-frontend.md#verification-frontend)).
- **A `401` never takes a link page to the sign-in.** The API client's response interceptor sends a `401` to the
  sign-in from any page but `/` and the link pages, matched on the exact path (a trailing slash allowed). Their calls
  are public: a `401` there is the [instance block](instance-block.md#instance-block) refusing an anonymous caller.
- **The page answers that `401` itself**, since the sign-in would lose the token, already out of the address bar:
  `/setup` and `/invite` say that the instance is blocked
  ([A 401 on a Link Page](../../frontend/components/features/auth/link-pages.md#link-page-401)).

### 📜 The Setup Link in the Log {: #setup-link-in-log }

The setup link is the one link written in the log, once, by design. When the server generated its token,
`deliver_setup_link()` writes the link at `WARNING` right after the account is created, then emails it when email
works: a scripted install without email still gets its link.

- Restarts never write it again. The link works once and for 72 hours, and `./dev.py user setup-link` replaces it.
- A token from `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` is stored only as its hash, never logged nor emailed, and no error
  holds it: `AdminBootstrapConfigError` names the variable only.

!!! warning "Whoever reads the log before the setup can take the administrator account"

    Keep the log private until the link is spent, or give the token through `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`.

## ♻️ The Setup Link's Lifecycle {: #setup-link-lifecycle }

No setup link left behind sets its account up again, and deactivating the
[initial administrator](../access_control/initial_admin.md#initial-admin) while it waits cancels the link handed over. Two words,
as the code uses them:

- **Revoke** (`revoke_tokens()`): the link stops working (`revoked_at`). The waiting administrator keeps waiting, for
  a new link.
- **Retire** (`retire_tokens()`): revoked and counted as used (`consumed_at` too). The account stops counting as
  waiting (`pending_admin_filter()`), so no new link is issued for it.

```mermaid
flowchart LR
    W(("waiting"))
    W -->|"cancel or new address: revoke"| W
    W -->|"setup-link or new bootstrap token"| W
    W -->|"POST /auth/setup"| S["set up"]
    W -->|"activation or new password: retire"| S
    W -->|"DELETE /users/id"| X["deleted"]
```

Every change and the links it ends: [What Ends a Setup Link](account-tokens.md#setup-link-changes).

### 🔒 Issuing Under the Write Lock {: #setup-link-issue-lock }

Two paths issue a setup link: `issue_setup_link()`, behind `./dev.py user setup-link`, and a start re-armed by a
`LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` never stored (`_keep_pending_admin()`). Both find the waiting administrator by a
read, and a setup could commit between that read and their write. The new link would then be live on an account
already set up, able to set its password again.

So both first revoke the earlier setup links with one `UPDATE`, which takes SQLite's write lock («Several workers» in
[The Initial Administrator](../access_control/initial_admin.md#initial-admin)). Then they read «waiting» again under that lock
(`registration_service.is_pending_admin()`), where no setup can commit any more. An account set up in the meantime
gets nothing, and the transaction is rolled back:

| Path | Answer | Log (INFO) |
|------|--------|------------|
| `issue_setup_link()` | Returns `None`; the command prints `❌ No administrator account is waiting for its setup link` and exits with `1` | *No setup link issued: the initial administrator was set up meanwhile* |
| The start | `ignored`: no link is stored, logged or emailed | *LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN not re-armed: the initial administrator was set up meanwhile* |

«Waiting» is read on what the database holds under the lock, not on what the `UPDATE` changed. A rival that only
revoked the links, as a new address does, leaves the account waiting, and the link is issued. So `revoke_tokens()`
always runs its `UPDATE`, even when no live token can match: skipping the write when there is none would give the
lock up.

### ⛔ Spending Refused Once the Account Is Set Up {: #setup-link-spend-refused }

`complete_admin_setup()` spends the link first (`consume_token()`, which takes the write lock too), then refuses it in
two cases, with the same `400` `TOKEN_INVALID` as a link that is not valid:

- the account is already active;
- another setup link of the account was already consumed (`_setup_spent_before()`): the setup done through it, or the
  links retired.

A stray live link — left by the race above, or in older data — so sets no password. On a refusal:

- the spending is rolled back, and the account's setup links not consumed are retired, the one presented included;
- a WARNING is logged with the `user_id`: *Setup link refused and retired: the account is already active*, or *Setup
  link refused and retired: the account was set up before*;
- bcrypt never runs: both refusals come before it.

Only a consumed sibling counts: a link re-armed after a revoked or an expired one still sets the account up.

### 🚫 Deactivating Is the Cancellation {: #setup-link-cancellation }

A deactivation ends the account's setup links in its own transaction, through `user_service._end_setup_links()`. It
runs behind `set_user_active(…, False)` (`./dev.py user deactivate`) and `update_user_status()`
(`PATCH /api/v1/users/{user_id}` with `is_active: false`, plus `cancel_setup: true` from the Users tab). Whether the
account waits is read before anything changes, under the write lock.

**The initial administrator waiting for its setup**, inactive already: its setup links are **revoked**.

- This is the **Cancel setup link** of the Users tab
  ([UserRow](../../frontend/components/features/settings/users.md#userrow)): whoever holds the link can no longer set the
  account up.
- The account keeps waiting, still `pending_setup` and holding its place, for a new link from
  `./dev.py user setup-link` or from a new `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`.
- A cancellation that revokes a link logs the WARNING *Setup link of the initial administrator revoked: its setup was
  cancelled; ./dev.py user setup-link gives a new one* (`user_id`).

**The same token at a restart re-arms nothing**, its value being stored already (`_token_known()`). The start finds
no live link and answers `expired`, with a WARNING:

- *The initial administrator's setup link was withdrawn (cancelled, or its address changed)*, when the account's latest
  setup link (by `created_at`, then `id`) is revoked and never consumed; otherwise it says *has expired*;
- then its remedy, `run ./dev.py user setup-link`, followed by `, or set a new LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` when
  the variable is set.

**Any other account**: its setup links not consumed are **retired**, so that none sets it up again. Without this, an
account with a stray live setup link and no consumed one would start waiting once deactivated: inactive, with a setup
link, none consumed. `update_user_status()` retires directly the links of an account it deactivates while active,
which cannot be waiting.

### 🛡️ Protection, Demotion and Deletion {: #setup-link-protection }

- **A [protected account](../access_control/admin_api.md#account-protection) refuses the cancellation** on the administrator API
  as it refuses a deactivation. `update_account()` reads «waiting» once, and asks the hook about a cancellation
  (`is_active: false` on the waiting administrator) as about a deactivation or a demotion, before any other refusal.
- **The answer is `409` `ACCOUNT_PROTECTED`**, and nothing changes: the link handed over keeps working. The Users tab
  turns **Cancel setup link** off for such an account, with the reason `protected`.
- **The command line stays above protection**, as for every protected action.
- **The waiting administrator keeps its role until its setup**: its demotion is refused (`409` `PENDING_SETUP`;
  `./dev.py user demote` stops with an error).
- **Its deletion needs no demotion first**: `DELETE /api/v1/users/{user_id}` is the hard cancellation, its setup links
  going with it by the cascade of `account_tokens.user_id`. The routes and their answers:
  [The Initial Administrator](../access_control/initial_admin.md#initial-admin).

### ⏱️ A Setup Completed Meanwhile {: #setup-link-completed-meanwhile }

Each of these decisions reads «waiting», and the setup can complete between that read and the write: from a Users tab
loaded before it, or in the same millisecond. Read stale:

- the cancellation, sent as a deactivation's body, would deactivate the new owner;
- a deletion would remove an active administrator never demoted;
- on a new instance, where the waiting administrator is the only account, `./dev.py user demote` would remove the only
  administrator, and `./dev.py user deactivate` would end the new owner's sessions without deactivating it.

The cure is the write lock first, as for issuing:

- **`update_user_status()`, `set_user_active()` and `set_user_admin()`** take SQLite's write lock and read the account
  again (`user_service.refreshed_under_lock()`: `backend.app.db.session.begin_writes()`, then `session.refresh()`).
  Only then do they decide: a deactivation or a demotion, the last active administrator, «waiting».
- **An account deleted meanwhile** is not found. On a new instance, the command line's two refuse the administrator
  just set up as the last active one, nothing changed.
- **The Users tab cancels with `{is_active: false, cancel_setup: true}`**: the cancellation and nothing else. An
  account that no longer waits answers `409` `SETUP_COMPLETED`, rolled back, with an INFO line.
- **A plain `{is_active: false}` keeps its meaning**: a deactivation decided on the account as the lock finds it, its
  answer matching the database.
- **`DELETE /api/v1/users/{user_id}`** reads under the lock, on the account read again, whether it is an administrator
  and whether it still waits; this also catches a promotion. A setup completed in the meantime makes it `409`
  `DEMOTE_FIRST`, nothing deleted.

The answers of each route: [A setup completed meanwhile](../access_control/setup_link.md#setup-completed-meanwhile); every path
decided this way: [Decided under the write lock](../access_control/admin_api.md#decided-under-the-lock).

### 🧪 Tests {: #setup-link-tests }

- `./dev.py test services admin-bootstrap`: A42-001 to A42-006, A43-001 to A43-005, A50-001 to A50-004 (the WARNING
  of a start after a cancellation, an address change or an expiry), A51-007 and A51-008 (`user deactivate` and
  `user demote` while the setup completes).
- `./dev.py test api admin-setup`: SETUP-016 to SETUP-018.
- `./dev.py test api users-admin`: UADM-072 to UADM-079 (UADM-079: the cancellation of a protected waiting
  administrator refused, its link still working) and A51-001 to A51-006 (the setup completed while the Users tab
  acts).
- The Users tab's side, UTAB-55 to UTAB-62, UPS-12 to UPS-23, AERR-13 and AERR-14:
  [Users Tab and Account Deletion Tests](../../frontend/components/features/settings/users-tests.md#users-tests).
