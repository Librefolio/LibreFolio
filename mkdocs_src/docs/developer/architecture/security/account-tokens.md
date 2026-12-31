# 🎟️ Single-use Account Tokens {: #account-tokens }

Invitations, password-reset links, email verification, email-change links and the setup link of the
[initial administrator](../access_control/initial_admin.md#initial-admin) all hand someone a secret inside a URL.
`backend/app/services/accounts/token_service.py` issues, checks, spends and revokes these tokens, with the same
guarantees for every purpose. How each link is used: [Links in Use](account-token-links.md#account-token-links) and
[Email Verification](../../backend/email/verification.md#verification).

```mermaid
flowchart LR
    I["issue_token()"] --> V(("valid"))
    V -->|"consume_token()"| C["consumed"]
    V -->|"revoke_tokens()"| R["revoked"]
    V -->|"expires_at reached"| E["expired"]
    E -->|"revoke_tokens()"| R
    V -->|"retire_tokens()"| T["retired: reads revoked"]
    E -->|"retire_tokens()"| T
    R -->|"retire_tokens()"| T
```

## 🎲 Generation and Storage {: #generation-and-storage }

- `issue_token()` draws a new token with `secrets.token_urlsafe(32)`: 32 random bytes (256 bits), written as 43
  URL-safe characters.
- One caller gives its own token (`token=`): the initial administrator's setup link, with the value of
  `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`. The configuration has checked its format (32 to 200 unreserved URL characters).
  It is stored like a drawn one, by its hash; an empty one is a `ValueError`.
- The plaintext is returned once, in `IssuedToken.token`, beside the new row (`IssuedToken.record`).
- The database keeps only `hash_token(token)` — the SHA-256 of the UTF-8 token, 64 lowercase hex characters — in
  `account_tokens.token_hash`, which is unique. A lost link cannot be rebuilt: it is replaced by a new token.
- A fast hash is enough: unlike a password, 256 random bits are out of reach of guessing. Being deterministic, the
  hash is also the lookup key: `inspect_token()` and `consume_token()` hash the token they receive and search
  `token_hash`.
- A token given through `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` is as random as the hosting panel makes it: the
  configuration checks only its length and characters. The administrator manual makes it with `openssl rand -hex 32`,
  256 bits.

## 🎯 Purposes, Lifetimes and Links {: #purposes-lifetimes-and-links }

Each token serves one `AccountTokenPurpose`, stored in `purpose`. Every lookup matches the hash **and** the
purpose: a token presented for another purpose is `unknown`, like a token never issued. A reset link is never an
invitation.

| Purpose | Default lifetime (`DEFAULT_TTL`) | `user_id` | `grants_admin` | Link (`token_path()`) |
|---------|----------------------------------|-----------|----------------|-----------------------|
| `invite` | 7 days | Refused: the account does not exist yet | Allowed | `/invite#token=…` |
| `password_reset` | 30 minutes | Required | Refused | `/reset-password#token=…` |
| `email_verification` | 24 hours | Required | Refused | `/verify-email#token=…` |
| `admin_setup` | 72 hours | Required | Refused | `/setup#token=…` |
| `email_change` | 7 days; 24 hours for a change asked from the profile (passed as `ttl`) | Required (the owner, or the account that asks from its profile) | Refused | `/confirm-email-change#token=…` |

- `expires_at` is `created_at` plus the lifetime; a `ttl` argument replaces the default.
- `issue_token()` raises `ValueError` before writing anything: on a refused or missing `user_id`, on a refused
  `grants_admin`, on a lifetime that is not positive.
- `token_path(purpose, token)` returns the link as a path with the token in the fragment, never in the query string
  (why: [Links in Use](account-token-links.md#account-token-links)).

## 🚦 Checking and Spending a Token {: #checking-and-spending-a-token }

`inspect_token(session, token, purpose)` returns a `TokenInspection` — a `TokenStatus` and the row — and writes
nothing. The status is `unknown` (with no row), `revoked`, `consumed`, `expired` or `valid`, checked in that order:
a revoked token that has also expired reports `revoked`.

A token expires at `expires_at` exactly; it is valid until the microsecond before.

`consume_token(session, token, purpose, consumed_by_user_id=…)` spends a token with one conditional `UPDATE`, which
amounts to:

```sql
UPDATE account_tokens
SET consumed_at = :now, consumed_by_user_id = :consumer
WHERE token_hash = :hash AND purpose = :purpose
  AND consumed_at IS NULL AND revoked_at IS NULL
  AND expires_at > :now
```

- When the statement changes exactly one row, `consume_token()` returns that row, read again from the database.
- Otherwise it returns `None` and nothing changed; `inspect_token()` tells why.
- The check and the write are one statement, with no gap between them: of two requests racing for the same link,
  only the one whose `UPDATE` changes the row gets it.

## 🚫 Revocation {: #account-token-revocation }

Two ways end a token before it is spent:

| Function | What it does | Used when |
|----------|--------------|-----------|
| `revoke_tokens()` | Sets `revoked_at` | The link must stop working, but what it was for may still happen through a new link |
| `retire_tokens()` | Sets `consumed_at`, and `revoked_at` unless already set | What the link was for was done another way: no new link is due |

**Revoke.** `revoke_tokens(session, token_id=…)` revokes one token; `revoke_tokens(session, user_id=…)` the tokens of
one account, optionally of one `purpose`. It touches the tokens neither consumed nor revoked, expired ones included,
and returns how many. Consumed and revoked tokens keep their timestamps.

- Without a `token_id` or a `user_id` it raises `ValueError` rather than revoke every token.
- An invitation has no `user_id`: it is revoked by its id.

**Retire.** `retire_tokens(session, user_id=…, purpose=…)` ends the tokens of one account and one purpose for good.
Every token not consumed — live, expired or revoked — gets `consumed_at` and, unless it had one, `revoked_at`, at
the same moment.

- An earlier revocation keeps its moment; `consumed_by_user_id` stays `NULL`, since nobody spent the link.
- It returns how many it retired; a second call finds none.
- A retired token reads `revoked`, since `inspect_token()` checks the revocation first, and `consume_token()` refuses
  it.

### 🧯 What Ends a Setup Link {: #setup-link-changes }

Only `admin_setup` tokens are retired, and there the difference matters. The initial administrator waits for its
setup while it is inactive and none of its setup links is consumed (`registration_service.pending_admin_filter()`).
A revoked link leaves it waiting, for a new link; a retired one ends the wait. So an account set up another way never
waits for its setup again, not even once deactivated.

Every account that holds a setup link follows these rules, waiting or not, in the transaction of the change. What each
rule guards against: [The Setup Link's Lifecycle](account-token-links.md#setup-link-lifecycle).

| Change | Entry points | Its setup links |
|--------|--------------|-----------------|
| An activation | `./dev.py user activate` → `user_service.set_user_active(…, True)`; `PATCH /api/v1/users/{user_id}` with `is_active: true` → `user_service.update_user_status()` (note 1) | Retired |
| A new password | `./dev.py user reset` → `user_service.reset_password()`; a spent [reset link](../access_control/reset_links.md#reset-links) → `user_service.complete_password_reset()`; `POST /api/v1/auth/change-password` | Retired |
| A setup link presented for an account already active, or one of whose other setup links was consumed | `POST /api/v1/auth/setup` → `bootstrap_admin_service.complete_admin_setup()`, which refuses it (`400` `TOKEN_INVALID`) | Every one not consumed retired, not only the one presented |
| Deactivating the initial administrator waiting for its setup: the cancellation of its link | `./dev.py user deactivate` → `user_service.set_user_active(…, False)`; `PATCH /api/v1/users/{user_id}` with `is_active: false` → `user_service.update_user_status()` (note 2) | Revoked, not retired: the account still waits, for a new link |
| Deactivating any other account | The same entry points | Retired |
| A new address, not the same one in another A–Z case | `LIBREFOLIO_ADMIN_EMAIL` at a start (`bootstrap_admin_service._follow_variables()`); `user_service.update_profile()`, behind `./dev.py user set-email` and `PUT /api/v1/auth/profile` | Revoked, not retired: they went to the old address, and the account waits for a link to the new one |
| The setup | A live setup link spent by `POST /api/v1/auth/setup` | That one consumed, the others revoked |
| A new setup link | `./dev.py user setup-link` (`issue_setup_link()`); a `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` never stored, at a start | The earlier ones revoked first; an account set up in the meantime gets no new link |

1. `./dev.py user activate` reaches the waiting administrator too; the `PATCH` never does, refused first with `409`
   `PENDING_SETUP`.
2. The `PATCH` is refused for a [protected account](../access_control/admin_api.md#account-protection). The Users tab adds
   `cancel_setup: true`, refused with `409` `SETUP_COMPLETED` when the account waits no more.

Logs:

- A retirement logs *Account tokens retired* (`count`, `user_id`, `purpose`).
- A refused setup adds a WARNING with the `user_id`: *Setup link refused and retired: the account is already active*,
  or *Setup link refused and retired: the account was set up before*.
- A cancellation logs the WARNING of [The Setup Link's Lifecycle](account-token-links.md#setup-link-lifecycle).

### 🔁 A Restore Revokes the Backup's Live Links {: #restore-revokes-links }

At the first start on a restored database ([Restoring a Backup](backup-restore.md#backup-restore)), the transaction
that sets the session versions ([Session Revocation](sessions.md#session-revocation)) also revokes its live links.
Without this, a link spent or revoked on the instance after the backup was taken would work a second time.

- Every row of `account_tokens` neither consumed nor revoked, whatever its purpose and expired or not, gets
  `revoked_at` = the restore time, written as SQLAlchemy writes it (UTC, without offset).
- The exception: a link this start issued before the commit — an id greater than the largest the database held when
  the restore was applied — stays live, such as the setup link of the first administrator of data without an account
  (`_close_the_way_in()` in `backend/app/services/platform/instance_backup/apply.py`).
- **The opened links that confirm an owner's address are deleted**, of any account: those the host issued, and any
  marked as emailed (`sent_at`). They are what
  [`owner_email_confirmed`](../access_control/admin_api.md#owner-email-confirmed) reads, and a backup is no proof of them.
  The same exception holds. Those of an owner the restore keeps (`owner_outcome: "kept"`) stay, as the password does.
- Links issued after the backup are not in the restored database at all.
- A restore that keeps the owner's password writes [a row that was never a link](#unproved-address).
- The count is logged as `links_revoked` of *Restore committed: every session ended, the backup's one-time links
  revoked*. When the restore keeps the owner's password (a restore from the hosting panel), the line reads *Restore
  committed: every session ended but the owner's, the backup's one-time links revoked*.

**An account waiting for its email verification** (inactive, with an unspent verification token:
`verification.awaiting_verification()`) loses its token with the others, hold included, and so stops waiting.

- The sign-in page's resend then answers `403` `ACCOUNT_DISABLED`, and nothing sends it a new link.
- An administrator activates it (`PATCH /users/{user_id}`; `email_verified_at` stays `NULL`), or deletes it so that its
  owner signs up again. Such an account never signed in, so it holds no data.
- The administrator gets one notice only, from the check's report (`scripts/backup_cli.py`): the invitations and links
  sent before the restore will have expired, and can be sent again.

### 📭 A Row That Was Never a Link {: #unproved-address }

An owner who [keeps the password of the backup](backup-restore.md#backup-restore-owner-password) gets no link, so no row
would say that nobody has shown yet that they read the owner's mailbox. `write_unproved_address()` (`token_service.py`)
writes one: a `password_reset` with the owner's address, whose plaintext is thrown away, born expired and revoked.

- **What it is for**: [`owner_email_confirmed`](../access_control/admin_api.md#owner-email-confirmed) answers `False`
  until the owner uses a link that came by email.
- **What leaves it out**: whatever lists or counts links, through the condition `ever_lived()` (`expires_at` after
  `created_at`): the list of `GET /users/account-links` and the per-account limits of «forgot password», so the
  owner can use it right after the restore.

## 🧾 Transactions and Logs {: #transactions-and-logs }

- **The service never commits.** `issue_token()` flushes, so the new row has its id; `consume_token()`,
  `revoke_tokens()` and `retire_tokens()` run their `UPDATE`s in the session's transaction.
- **The caller commits.** Spending an invitation and creating the account it opens share one transaction, and fail
  together. A rollback undoes an issue, a consumption, a revocation or a retirement.
- **The service never logs the plaintext token, nor its hash.** *Account token issued*, *Account token consumed* and
  *Account tokens revoked* carry the token id, the purpose and the user ids; *Account tokens retired* carries the
  count, the purpose and the user id.
- **One caller logs a link, by design**: the initial administrator's setup link, when the server generated its token,
  is written once in the log ([Links in Use](account-token-links.md#account-token-links)).

The table — columns, constraints, foreign-key actions — is described in
[`ACCOUNT_TOKEN`](../database/account_tokens.md#account-token).

**Tests.**

- `./dev.py test services account-tokens` (`backend/test_scripts/test_services/test_account_tokens.py`): this
  contract, two sessions consuming one token at once, a search of the logs and of every database column for the
  plaintext, and `retire_tokens()` (its contract 9).
- `./dev.py test services admin-bootstrap`, TOKEN-001 to TOKEN-005: a given token (`issue_token(token=)`).
