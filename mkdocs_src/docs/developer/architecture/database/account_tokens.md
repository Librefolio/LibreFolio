# 🎟️ Account Tokens

Table `account_tokens`: one row per single-use account link. How tokens are issued, checked, spent and revoked is in
[Single-use Account Tokens](../security/account-tokens.md#account-tokens); this page is the table.

## 📐 ER Diagram

```mermaid
erDiagram
    USER |o--o{ ACCOUNT_TOKEN : "has tokens (user_id)"
    USER |o--o{ ACCOUNT_TOKEN : "created (created_by_user_id)"
    USER |o--o{ ACCOUNT_TOKEN : "consumed (consumed_by_user_id)"

    ACCOUNT_TOKEN {
        int id PK
        string purpose "invite, password_reset, email_verification, admin_setup, email_change"
        string token_hash UK "SHA-256, 64 hex characters"
        int user_id FK "nullable, ON DELETE CASCADE"
        string email "nullable"
        bool grants_admin "default false"
        int created_by_user_id FK "nullable, ON DELETE SET NULL"
        datetime created_at
        datetime expires_at
        datetime consumed_at "nullable"
        datetime revoked_at "nullable"
        int consumed_by_user_id FK "nullable, ON DELETE SET NULL"
    }
```

## 🎟️ `ACCOUNT_TOKEN` {: #account-token }

Each row is an invitation, a password-reset link, an email verification, the setup link of the initial administrator
or an email-change link. It holds the SHA-256 of the token, never the token itself. The table comes from step 2 of
[`005_release_1_3_0_schema`](migrations.md#migration-005), `sent_at` from
[`007_release_1_5_0_schema`](migrations.md#migration-007).

- 🎯 **`purpose`** (`VARCHAR(32)`): an `AccountTokenPurpose` value, enforced by `CHECK` (`ck_account_tokens_purpose`).
  A token is looked up by hash *and* purpose, so a token of one purpose is never accepted for another.
- 🔐 **`token_hash`** (`VARCHAR(64)`): the SHA-256 of the token, 64 lowercase hex characters, `UNIQUE`
  (`uq_account_tokens_token_hash`). Its unique index serves the lookups.
- 👤 **`user_id`** (nullable): the account the token acts on. `NULL` for an invitation: its account does not exist yet.
- ✉️ **`email`** (nullable): an address stored with the token.
- 🛡️ **`grants_admin`** (`BOOLEAN NOT NULL`, default false): whether an invitation grants the administrator role.
  Only an invitation may set it: `issue_token()` refuses it for the other purposes.
- ⏳ **`created_at`** and **`expires_at`** (`NOT NULL`), **`consumed_at`** and **`revoked_at`** (nullable): a token
  is valid while it is neither consumed nor revoked and `expires_at` has not been reached.
- 📤 **`sent_at`** (nullable): when the link was emailed. Only the links of a managed instance's owner write it
  ([The Owner's Link](../access_control/admin_api.md#owner-link)), those of «forgot password» included; empty on any
  other token, it says nothing.
- 🧾 **`created_by_user_id`** and **`consumed_by_user_id`** (nullable): who issued the token and who spent it.

Ending a token sets `consumed_at` or `revoked_at`, or both when a setup link is retired
([Revocation](../security/account-tokens.md#account-token-revocation)); the row stays.

### 🔗 Foreign keys

The three foreign keys reference `users.id`:

| Column | `ON DELETE` | Why |
|--------|-------------|-----|
| `user_id` | `CASCADE` | The token acts on that account: when the account is deleted, its tokens go with it |
| `created_by_user_id` | `SET NULL` | It only records who issued the token: deleting that account keeps the token and forgets the name |
| `consumed_by_user_id` | `SET NULL` | It only records who spent the token, likewise |

### 📇 Indexes and ids

- `ix_account_tokens_purpose_expires_at` on `(purpose, expires_at)`.
- `ix_account_tokens_user_id` on `user_id`, used by the revocation of an account's tokens and by the cascade when the
  account is deleted.
- The model declares the indexes and constraints in `__table_args__`, under the same names as the migration.

The id is a plain `INTEGER PRIMARY KEY`, without `AUTOINCREMENT`: it is not one of the tables whose ids leave the
backend ([`autoincrement`](post_migration.md#autoincrement)). The service never deletes a token, so token ids are not
handed out twice, with one exception: the cascade from a deleted account. If its tokens include the newest ones, the
next tokens issued get their ids again. An invitation is never among them, as it belongs to no account.

## 🧭 How Each Purpose Uses the Table

The rules behind the purposes are in
[Registration, Invitations and the Admin API](../access_control/index.md#registration) and
[The Initial Administrator](../access_control/initial_admin.md#initial-admin).

### ✉️ `invite`

- **`user_id`** `NULL`. **`email`**: what the administrator wrote, if anything: a note, never compared with the
  address of the new account.
- **`grants_admin`**: whether the account it opens is an administrator.
- **`created_by_user_id`**: the administrator who created it; `NULL` from the command line.
- **Issuing.** While live, it takes a place of the user limit (`user_usage()` counts the live invitations).
- **Consumed** by the registration that creates the account: `consumed_at` and `consumed_by_user_id` (that account),
  in the same transaction.
- **Revoked** by `DELETE /api/v1/users/account-links/{link_id}`.

### 🔑 `password_reset`

- **`user_id`**: the account whose password the link resets. **`email`** `NULL`, **`grants_admin`** false.
- **`created_by_user_id`**: the administrator who created it; `NULL` from the command line.
- **Issuing** first revokes the account's live reset links.
- **Consumed** by `POST /api/v1/auth/password-reset`. `consumed_by_user_id` stays `NULL`, as the account is `user_id`.
- **Revoked** on the account's other live reset links when a new one is issued or one is spent, and by
  `DELETE /api/v1/users/account-links/{link_id}`.
- **The owner of a managed instance.** Their link after a restore carries the owner's address in `email`; so does
  [the row that was never a link](../security/account-tokens.md#unproved-address), born expired and revoked.

### 🛠️ `admin_setup`

- **`user_id`**: the administrator waiting for its setup. **`email`** `NULL`, **`grants_admin`** false,
  **`created_by_user_id`** `NULL`: the startup or the command line issues it.
- **Issuing.** The startup that creates the administrator issues it, with the token of
  `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` or a generated one.
- **Reissuing.** A new value of that variable and `./dev.py user setup-link` first revoke the earlier setup links,
  then read «waiting» again under the write lock that revocation took: an account set up in the meantime gets no new
  link.
- **Consumed** by `POST /api/v1/auth/setup`, `consumed_by_user_id` set to the account, in the commit that activates it.

**Retired links** get `consumed_at` alone (`consumed_by_user_id` stays `NULL`) on every setup link not yet consumed,
when:

- the account was set up another way;
- a link is presented while the account is already active, or once another of its setup links was consumed (the one
  presented included);
- an account that does not wait for its setup is deactivated.

The cancellation of the waiting administrator's link never consumes: its links stay unconsumed, so it still waits.

**`revoked_at`** is set:

- on the earlier setup links, expired ones included, when a new one is issued;
- on the other ones when one is spent;
- on those neither consumed nor revoked, expired ones included, when the account's address really changes;
- on the same when the administrator waiting for its setup is deactivated, which cancels its link
  (`PATCH /api/v1/users/{user_id}` with `is_active: false`, refused for a protected account, or
  `./dev.py user deactivate`);
- on every one not consumed, unless already set, when the setup links are retired.

### 📧 `email_verification` and `email_change`

Both act on an account (`user_id`). `email`, when set, holds the address the link was emailed to; for an email
change, the new address. Their rules: [Single-use Account Tokens](../security/account-tokens.md#account-tokens),
[Email Verification](../../backend/email/verification.md#verification) and [Changing the Email](../security/sessions.md#email-change).
