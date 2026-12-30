# 👤 Users & Access Control

The accounts, their preferences, the instance-wide settings and the sharing of brokers between users. Three related
groups of tables have their own page:

- 🎟️ **[Account Tokens](account_tokens.md)** — single-use links: invitations, password resets, email verification,
  setup and email-change links
- 🧩 **[Plugin Tables](plugin_tables.md)** — the stored values of the plugin settings, and the plugins' call counters
- 🧭 **[Onboarding Progress](onboarding_tables.md)** — which guided flows and steps each user went through

## 📐 ER Diagram

```mermaid
erDiagram
    USER ||--|| USER_SETTINGS : "has preferences"
    USER ||--o{ BROKER_USER_ACCESS : "has access"
    BROKER ||--o{ BROKER_USER_ACCESS : "granted to"
    USER |o--o{ GLOBAL_SETTING : "last wrote (updated_by_user_id)"
    USER ||--o{ USER_ONBOARDING_PROGRESS : "tracks flows"
    USER |o--o{ ACCOUNT_TOKEN : "has tokens"
    USER ||--o{ USER_IDENTITY : "signs in from a provider"
    USER ||--o{ PLUGIN_USER_SETTING : "has plugin settings"

    USER {
        int id PK
        string username UK
        string email UK
        string hashed_password
        bool is_superuser
        bool is_active
        int session_version
        datetime email_verified_at "nullable"
        string last_seen_version "nullable"
        string seen_admin_notices "nullable"
        bool is_instance_owner
        int login_count
    }

    USER_IDENTITY {
        int id PK
        int user_id FK
        string issuer "the provider"
        string subject "the person there"
        datetime created_at
        datetime last_login_at "nullable"
    }

    USER_SETTINGS {
        int user_id FK
        string language
        string base_currency
        string ui_preferences "JSON: theme, chart_line_shape"
        string avatar_url
    }

    BROKER_USER_ACCESS {
        int user_id FK
        int broker_id FK
        enum role "OWNER, EDITOR, VIEWER"
        decimal share_percentage "fraction, 0 to 1"
    }

    GLOBAL_SETTING {
        string key PK
        string value
        string value_type
        string description
        int updated_by_user_id FK "nullable"
    }
```

## 👤 `USER` {: #user }

Table `users`: the core identity. `id` has `AUTOINCREMENT`, since it leaves the backend
([Post-migration Fixes](post_migration.md)).

- **`username`** is unique, compared exactly.
- **`email`** is unique regardless of A–Z case (see [Email case](#email-case) below).
- **`hashed_password`** is a `bcrypt` hash, or the marker `!oidc` for an account without a password, born from an external
  sign-in provider. Only `auth_service.has_password()` reads it: no password opens the marker, and a sign-in attempt on it
  costs the same `bcrypt` check as on any account.
- **`is_superuser`** is the administrator role. The per-broker role is another thing: `broker_user_access.role`.

### ✅ Checks of the service, not of the table

`user_service` checks three things before it writes an account, `./dev.py user create` included:

- a new username holds no `@`;
- a new username has 3 to 50 characters, whatever the way it is written;
- a new email address is not another account's username, A–Z case aside (`user_service.address_is_a_username()`, a
  comparison of `lower(username)` that no index serves: an instance has few accounts).

SQLite does not enforce the column's `VARCHAR(50)`. See
[Which Account an Identifier Names](../security/sign-in.md#sign-in-identifier).

??? info "Data from an earlier version"

    A username written before these checks keeps its `@` or its length: no migration changes it.

### 👑 The first account

- **Registration.** The first account registered through `POST /api/v1/auth/register` becomes a superuser, whatever the
  registration mode: registration accepts it while `users` is empty, an inactive account counting as a row
  (`first_account_open()`). A later one gets the role of its invitation (`grants_admin`), or a regular account.
- **Command line.** `./dev.py user create` makes a superuser unless given `--role user`
  ([Superusers and the User CLI](../access_control/superusers.md#superusers),
  [Registration, Invitations and the Admin API](../access_control/index.md#registration)).
- **`LIBREFOLIO_ADMIN_EMAIL`.** The startup creates the first row itself: a superuser with `is_active` false, whose
  `hashed_password` is the hash of a random secret nobody knows, until its setup link is spent
  ([The Initial Administrator](../access_control/initial_admin.md#initial-admin)).

## 📋 Account State Columns

| Column | Type | Meaning |
|--------|------|---------|
| `session_version` | `INTEGER NOT NULL DEFAULT 0` | The session generation of the account ([below](#session-version)) |
| `email_verified_at` | `DATETIME`, nullable | When the address was verified ([below](#email-verified-at)) |
| `last_seen_version` | `VARCHAR(40)`, nullable | The release whose changelog the user last saw ([below](#last-seen-version)) |
| `is_instance_owner` | `BOOLEAN NOT NULL DEFAULT 0` | The account that owns a managed instance ([below](#instance-owner)) |
| `login_count` | `INTEGER NOT NULL` | Successful sign-ins, counted on every one |
| `donation_popup_last_shown_at`, `donation_popup_logins_since_shown` | nullable `DATETIME`, `INTEGER NOT NULL` | When the support popup was last offered, and the sign-ins since (`services/accounts/donation_popup_service.py`) |
| `seen_admin_notices` | `TEXT`, nullable | The administrator's notices the account saw ([below](#seen-admin-notices)) |

The first four come from step 1 of [`005_release_1_3_0_schema`](migrations.md#migration-005), `seen_admin_notices` from
[`007_release_1_5_0_schema`](migrations.md#migration-007).

### 🔄 `session_version` {: #session-version }

Each session cookie carries the version it was issued at (the JWT's `sv` claim). `get_current_user()` refuses, on
every request, a cookie whose version is not the account's. See [Session Revocation](../security/sessions.md#session-revocation).

A new account starts at the time of its creation, in milliseconds
([The version of a new account](../security/sessions.md#new-account-version)). The column's default, `0`, is for the
accounts that the upgrade finds.

`user_service.end_sessions()` raises it by one, ending every older session of the account, on:

- a password change or reset (a reset link included);
- an email change;
- a deactivation or a demotion, from the CLI or the administrator API;
- an administrator signing the account out everywhere;
- the initial administrator spending its setup link.

The first start after a [restore](../security/backup-restore.md#backup-restore) gives every account the restore time in
milliseconds instead, or one more than the largest version either database held when the clock is behind it. That is
a time, not a counter; a later `end_sessions()` still raises it by one.

### ✅ `email_verified_at` {: #email-verified-at }

Set when something vouches for the account's address: `confirm_email()`, on the page of a verification link
([Email Verification](../../backend/email/verification.md#verification)), the sign-in provider that verified it, or the
confirmation link of a new address.

- For the owner of a managed instance it is also the clock of
  [The Address Confirmed](../access_control/admin_api.md#owner-email-confirmed): the host's assignment, a confirmed
  address and a used «forgot password» link write it.
- It is a record, not a gate: nothing reads it to let an account in. Whether an account waits for its verification
  is decided in the logic (an inactive account holding an unspent verification token).
- An email change without such a link sets it back to `NULL`, in the commit of the new address
  (`user_service.update_profile()`): the verification was of the old address
  ([Changing the Email](../security/sessions.md#email-change)).
- It stays `NULL` (not verified, which is true) for the first account, the accounts created from the command line or
  while verification was off, and an account an administrator activated by hand.

### 📰 `last_seen_version` {: #last-seen-version }

A base release `X.Y.Z` (`whats_new_service.release_of()`). See [What's new](../../frontend/onboarding/deferred-popups.md#whats-new).

- `user_service.create_user()` writes the running release, so a new account has nothing to catch up on.
- `POST /api/v1/auth/whats-new/seen` writes it when the user closes the «What's new» window: the server's own running
  release, never a value from the client, and never lower than the column holds.
- `NULL` is an account created while the running version named no release (`unknown`, or a checkout with no tag): it
  sees the running release's chapter once.

??? info "Accounts from an earlier version"

    The accounts that existed before migration `005` hold `email_verified_at` and `last_seen_version` `NULL`, with no
    backfill. `last_seen_version` stays `NULL` until the user closes the «What's new» window once.

### 🟠 `seen_admin_notices` {: #seen-admin-notices }

JSON, `{notice id: event}`: which occurrence of each
[administrator's notice](../security/configuration-checks.md#admin-notices-seen) this account already saw.

- Read and written by `services/platform/admin_notices.py` alone, which treats a value it cannot read as nothing seen.
- `NULL` until the first notice is seen. It is not part of the «my data» export: it is the state of the interface.
- A column of the table that the `User` model does not map. `./dev.py user set-email`, the remedy named by the refusal
  of [migration `005`](migrations.md#migration-005), reads accounts with `select(User)` on a database that has no later
  column. A column added to `users` after 1.3 stays out of the mapper the same way.

### 👑 `is_instance_owner` {: #instance-owner }

The account that owns a managed instance: the paying administrator. It exists because the address of
`LIBREFOLIO_ADMIN_EMAIL` cannot identify the owner once the host has changed it.

- **At most one row holds `1`**: the partial unique index
  `ux_users_instance_owner ON users (is_instance_owner) WHERE is_instance_owner = 1`, read by
  `SELECT id FROM users WHERE is_instance_owner = 1` (`SEARCH users USING COVERING INDEX ux_users_instance_owner`).
- **Written** by the managed bootstrap that creates the initial administrator and by the startup step `owner-sync`
  (`services/accounts/instance_owner.py`), never in another profile.
- **Read** by `user_service.account_protection()` and by `instance_owner`.
- **Hidden.** It is in no API schema, and in no setting: a global setting is readable by every signed-in user and
  editable by any administrator. See [The Owner's Address](../access_control/admin_api.md#owner-email-change).

## 🔡 Email Case {: #email-case }

`alice@example.com` and `Alice@Example.com` are one address, which only one account can hold.

- **The index.** Beside the `UNIQUE` constraint on `email`, which compares the address as written, the unique index
  `ux_users_email_lower` on `lower(email)` enforces it. The model declares it after the `User` class
  (`backend/app/db/models/users.py`), so `create_all` builds it too.
- **A–Z only.** SQLite's built-in `lower()` folds A–Z and nothing else: `Émile@example.com` and `émile@example.com`
  are two different addresses, a documented limit.
- **In Python.** `user_service.email_fold()` is the same fold, and `same_email()` compares two addresses with it.
- **Lookups.** `get_user_by_email()` and the email half of `get_user_by_username_or_email()` (tried first, and only
  for an identifier holding `@`) compare `lower(email)`. So sign-in, «forgot password» and the duplicate checks of
  `create_user()` and `update_profile()` find an address whatever its case; the username half stays exact.
- **Stored form.** The stored email keeps the form last written: changing its case alone is no email change
  ([Changing the Email](../security/sessions.md#email-change)).

How the migration builds the index on a database with duplicates: [Step 6](migrations.md#migration-005).

## 🪪 `USER_IDENTITY` {: #user-identities }

Table `user_identities`: one row links an account to a person of an external sign-in provider (OpenID Connect). It comes
from [`007_release_1_5_0_schema`](migrations.md#migration-007).

- **`issuer`** is the provider's address exactly as its tokens write it, **`subject`** the person's id there. Both are
  compared character by character.
- **(`issuer`, `subject`) is unique**: one identity opens one account.
- **(`user_id`, `issuer`) is unique**: an account holds one link per provider. A link to a provider that is no longer the
  configured one stays in the table and opens nothing.
- **`last_login_at`** is empty until somebody signs in through the link: linking does not write it.
- The links are deleted with their account.

A link created, changed or removed counts as a change of the instance's data (`services/platform/data_mark.py`);
`last_login_at` alone does not.

## ⚙️ `USER_SETTINGS`

Table `user_settings`, one-to-one with `users`: display language, base currency (`base_currency`), avatar URL, and
the interface preferences (`ui_preferences`).

- **`ui_preferences`** is a nullable JSON column holding `theme` (`light`, `dark` or `auto`) and `chart_line_shape`.
  It is read and written only through `settings_service`.
- **Fallback.** When a setting is not defined here, a `ui_preferences` key is absent, or the column is `NULL`, the
  system uses the matching `GLOBAL_SETTING` (`default_theme`, `default_chart_line_shape`).

## 🌍 `GLOBAL_SETTING` {: #global-setting }

Table `global_settings`: system-wide configuration managed by the administrator, one row per `key`. It holds settings
such as `session_ttl_hours`, `max_file_upload_mb`, `registration_mode` (who may create an account: `open`, `invite`
or `disabled`), and the defaults of the user preferences.

- **Seeding.** At startup, the `global-settings` step creates only the rows that are missing, each with its default
  from `GLOBAL_SETTINGS_DEFAULTS`. For `registration_mode`, the default is `invite`.
- **Initial administrator.** The startup step that creates the
  [initial administrator](../access_control/initial_admin.md#initial-admin) also writes `registration_mode` = `invite`, in the same
  transaction, with `updated_by_user_id` `NULL`.
- **Upgraded installs** keep the registration they had: steps 3 and 5 of
  [`005_release_1_3_0_schema`](migrations.md#migration-005) write `registration_mode` from the older setting.

## 🔑 `BROKER_USER_ACCESS` {: #broker-user-access }

Table `broker_user_access`: the many-to-many link between users and brokers, `UNIQUE (user_id, broker_id)`.

- 🛡️ **`role`**: `OWNER`, `EDITOR` or `VIEWER`. See [Access Control (RBAC)](../access_control/index.md) for the full
  permission matrix.
- 📊 **`share_percentage`**: the ownership fraction, `NUMERIC(7, 6)` from 0 to 1 (`CHECK`
  `ck_broker_user_access_share_percentage`), used for the aggregated portfolio. The API exchanges the fraction as it
  is; the frontend shows a percentage. The backend keeps the sum over a broker's users at most 1 on every add and
  update; it may be less (a co-owner who is not in the system).

!!! example "A joint account"

    Two spouses own one broker: each has `OWNER` and `share_percentage` `0.5`. Their accountant has `VIEWER` and `0`.

## 🔗 Related Documentation

- 👥 [Users & Roles (Architecture)](../users_and_brokers.md) — authentication flow, session management, user roles
- 🔐 [Access Control (RBAC)](../access_control/index.md) — permission matrix for Owner/Editor/Viewer
- ⚙️ [Settings System](../settings/index.md) — global vs user settings, fallback logic
- ✉️ [Registration, Invitations and the Admin API](../access_control/index.md#registration) — who may register, the user
  limit, invitations and reset links
