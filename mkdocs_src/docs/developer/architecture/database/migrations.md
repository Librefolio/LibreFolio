# 🧬 Migrations {: #migrations }

Schema changes ship as Alembic revisions in `backend/alembic/versions/`, one per release. This page lists the chain
and what each release's migration does. How to write one: [Database Migrations](../patterns/alembic.md).

## 🚀 How the Server Migrates

At startup, the `database` step of the [lifespan](../overview/startup.md#server-startup) runs `ensure_database_exists()`
(`backend/app/services/platform/database_bootstrap.py`):

1. A missing, empty or table-less database is built from scratch.
2. Otherwise, when the revision stored in `alembic_version` is not the head of the scripts, it runs
   `alembic upgrade head`.
3. With an `alembic_version` that holds no row, the first creation was interrupted: `001_initial` saves each table as it
   makes it, and the revision comes after. The database is emptied and created again, but only when nothing can be
   lost (`_empty_if_half_made()`).

**Nothing can be lost** when the only rows are settings the app seeds by itself: a key of `GLOBAL_SETTINGS_DEFAULTS`, at
its default value and type, saved by no account. Otherwise the database stays as it is, with a warning that carries
`what_to_do` and a `reason`: `rows` (another table has some), `settings_changed` or `unreadable`. A database with tables but no
`alembic_version` table also stays as it is, with a warning of its own.

**One process at a time.** All of this runs under the lock `app.db.migrate.lock`, beside the database
(`migration_lock()` in `backend/app/utils/runtime/migration_lock.py`). The Alembic process inherits it: if the server is
killed while Alembic runs, the next start logs that it is waiting, and goes on when Alembic ends.

`./dev.py db upgrade`, `db downgrade`, `db create-clean` and the test runner, when it deletes the test database, take the
same lock. `db upgrade` waits for it; the others refuse and change nothing.

The head comes from `alembic_head_revision()` (`backend/app/services/platform/readiness.py`), the reader
[`GET /system/ready`](../security/endpoints.md#system-info-and-readiness) uses too. Right after this step come the repairs that
cannot be revisions: [Post-migration Fixes](post_migration.md).

## ⛓️ The Chain

The chain is linear: each revision names the one before it.

```mermaid
flowchart LR
    A[001_initial] --> B[002_identifier_other_json_list]
    B --> C[5b1333fa6b07]
    C --> D[004_release_1_2_0_schema]
    D --> E[005_release_1_3_0_schema]
    E --> F[006_release_1_4_0_schema]
    F --> G[007_release_1_5_0_schema]
```

| File | Revision id | Change |
|------|-------------|--------|
| `001_initial.py` | `001_initial` | Squashed baseline: the 12 original tables with their indexes and constraints. `005` drops 13 of these indexes; the file stays as released |
| `002_identifier_other_json_list.py` | `002_identifier_other_json_list` | Data only: `assets.identifier_other` becomes a JSON list |
| `003_scheduler_timezone.py` | `5b1333fa6b07` | Data only: the stored scheduler sync times move from UTC to `scheduler_timezone` wall-clock time |
| `004_release_1_2_0_schema.py` | `004_release_1_2_0_schema` | `assets.is_benchmark` and the two [onboarding progress tables](onboarding_tables.md) |
| `005_release_1_3_0_schema.py` | `005_release_1_3_0_schema` | Release 1.3 in eight steps: see [below](#migration-005) |
| `006_release_1_4_0_schema.py` | `006_release_1_4_0_schema` | Release 1.4: see [below](#migration-006) |
| `007_release_1_5_0_schema.py` | `007_release_1_5_0_schema` | Release 1.5: see [below](#migration-007) |

!!! warning "The revision id is the contract, not the filename"

    `003_scheduler_timezone.py` carries the revision id `5b1333fa6b07`: released databases store that id in
    `alembic_version`, and changing it would orphan them. Alembic resolves revisions by id, never by path, so the
    file name only sorts the files.

    Chain a new migration from the head's revision id (`down_revision`), never from a filename, and keep the graph
    linear. Two revisions with the same `down_revision` create two heads, and `alembic upgrade head` refuses to choose
    between them.

!!! warning "Retired revision ids"

    These ids belong to no released tag, and no code handles them: `005_accounts_invites`,
    `006_registration_mode`, `007_plugin_settings`, `008_registration_invite_default`,
    `009_email_unique_ignoring_case`, `010_provider_reported_currency`, `011_provider_exchange_timezone` and
    `006_owner_email_change`.

    - The first five and the last are steps 1 to 6 of `005_release_1_3_0_schema`
      ([One Migration per Release](../patterns/alembic.md#one-migration-per-release)).
    - `010` is not kept: `asset_provider_assignments` has no `reported_currency` column. `011` is not part of `005`
      either.
    - A database stamped with one of them comes from an unreleased build. The server does not start on it
      (`alembic upgrade head` cannot locate the revision, the `database` step logs *Failed to apply database
      migrations* and exits), and a backup archive at one is refused as from a newer LibreFolio
      ([Restoring a Backup](../security/backup-restore.md#backup-restore)).
    - A developer brings such a database forward by hand, with the `sqlite3` procedure of the developer journal
      («Procedura manuale»).

## 📦 `005_release_1_3_0_schema` {: #migration-005 }

Eight steps. Each checks before it acts, so a run that stopped half way can run again.

| Step | Change |
|------|--------|
| 1 | Four [`users`](users_access.md#user) columns: `session_version`, `email_verified_at`, `last_seen_version`, `is_instance_owner`, and the partial unique index `ux_users_instance_owner` |
| 2 | The [`account_tokens`](account_tokens.md#account-token) table, with its two indexes and `ck_account_tokens_purpose` (`invite`, `password_reset`, `email_verification`, `admin_setup`, `email_change`) |
| 3 | Data only: the global setting `enable_registration` becomes [`registration_mode`](users_access.md#global-setting) |
| 4 | The [`plugin_system_settings`](plugin_tables.md#plugin-system-setting) and [`plugin_user_settings`](plugin_tables.md#plugin-user-setting) tables, created empty |
| 5 | Data only: `registration_mode` = `open` where the row is missing and `users` holds an account |
| 6 | The unique index `ux_users_email_lower` on `lower(email)`, after a check that stops the upgrade when two accounts share an address |
| 7 | 13 indexes of `001_initial` that no query needs, dropped with `DROP INDEX IF EXISTS` ([Indexes: Only the Ones a Query Uses](../patterns/alembic.md#indexes)) |
| 8 | `user_settings.ui_preferences`, a nullable `TEXT` of JSON: each row's `theme` is copied into it as `{"theme": <value>}`, then the `theme` column is dropped |

### ➕ Step 1: the `users` columns

The columns are added with plain `ALTER TABLE users ADD COLUMN`, never with a batch. A batch rebuilds `users` (copy,
drop the original, rename), and with `foreign_keys=ON` dropping the original fires the `ON DELETE` actions of every
table that references it. The downgrade removes them with `DROP COLUMN`, which rewrites the table in place and fires
no foreign-key action.

Every account the upgrade finds gets `is_instance_owner` = `0` and `email_verified_at` `NULL`, with no backfill. The
owner is recorded later by the startup sync.

### 🔁 Steps 3 and 5: `registration_mode`

**Step 3** converts the row `enable_registration` (`bool`) to `registration_mode` (`value_type` `str`):

- `open` when the old value, lower-cased, was `true`, `1`, `yes` or `on` (what the settings service read as true);
  `disabled` otherwise, so an odd value stays closed;
- the row's `updated_at` and `updated_by_user_id` are kept, and the old row is deleted;
- a `registration_mode` already there is kept as it is.

**Step 5** keeps the registration an upgraded install had. Release 1.2 reads a missing row as open, so where
`registration_mode` is missing and `users` holds at least one row, active or not, it inserts `open`: `value_type`
`str`, the registry's description (a copy frozen in the migration), `updated_at` the time of the upgrade,
`updated_by_user_id` `NULL`.

- The migration runs at the `database` step, before the `global-settings` step could seed the new default.
- A row that is there is never touched, whatever its value.
- A database without accounts gets nothing: it is a new install, and the seeding gives it `invite`.

The downgrade writes `enable_registration` = `true` for `open`, and `false` for `invite` and `disabled`, since the old
setting had no middle ground.

### 🔡 Step 6: email addresses unique whatever their case

Before the index, the upgrade groups the accounts by `lower(email)`. If two accounts share an address apart from case,
it stops with a `RuntimeError`:

- it names them as `#id 'username'`, never by address (no address in a log);
- it gives the remedy: `./dev.py user set-email <username> <address>` on all but one account of each group
  ([Command-Line Tools](../../../admin/cli_tools/index.md), «Two Accounts with the Same Email Address»);
- no account is changed, and accounts are never merged.

The database stays at `004_release_1_2_0_schema`, yet it holds what `set-email` needs. pysqlite opens a transaction
only before the first data change, so the DDL of steps 1 and 2 is committed as it runs. The first data change (step 3,
or step 5 when there is no `enable_registration` row) opens the transaction that the stop rolls back, with everything
after it. The next start runs `005` again from the top.

### ↩️ The downgrade

It goes back step by step:

- `user_settings` is rebuilt from its `001` statement, with `theme` read back from the JSON (`light` when there is
  none);
- the 13 indexes come back with their `001` definitions;
- `enable_registration` comes back (step 3 above).

The tokens, the plugin settings, the values of the new columns and every interface preference but the theme are
lost.

Tests:

- `./dev.py test db migration-005` (`backend/test_scripts/test_db/test_migration_005_release_1_3.py`), on temporary
  databases: the new tables and columns on a new database and on an upgraded 1.2 install, both directions of steps 3
  and 5, the stop of step 6 with the `set-email` remedy, a downgrade that cascades into no other table, and an
  upgrade interrupted half way;
- the same suite checks that `SQLModel.metadata.create_all` builds `users`, `account_tokens` and the two plugin tables
  as the migration does. Its in-process Alembic harness is `backend/test_scripts/test_db/alembic_harness.py`;
- `./dev.py test services email-case` (`backend/test_scripts/test_services/test_email_case.py`) covers the fold, the
  index and the lookups.

## 📦 `006_release_1_4_0_schema` {: #migration-006 }

Release 1.4, inside the v1.4.0 tag: frozen. Each step has its own `_upgrade_<step>` and `_downgrade_<step>`, a section
of the file's docstring, and a check before it acts.

| Step | Change |
|------|--------|
| `asset_profile` | The tables `asset_profile_updates` (one row per change of a voice of an asset's profile, `CASCADE` with its asset, the author `SET NULL`) and `asset_enrichers` (one row per asset, its enrichers' `config` and `state`), with the index `ix_asset_profile_updates_asset_key_read_on` |
| `asset_profile_legacy_copy` | Data only: each asset's `classification_params` (description, geography, sector) becomes the first `legacy` rows of its profile |
| `drop_classification_params` | `assets.classification_params` is dropped after that copy: what the copy could not read is lost with it |
| `plugin_call_counters` | The table [`plugin_call_counters`](plugin_tables.md#plugin-call-counter), created empty |
| `charge_links` | The column [`transactions.parent_transaction_id`](brokers_transactions.md#transactions), the one-way link of a FEE or a TAX to its parent, NULL on every existing row, with the partial index `idx_transactions_parent` |
| `broker_operating_profile` | The nullable `TEXT` column `brokers.operating_profile`, the broker's operating profile as JSON, NULL on every existing broker |

The downgrade goes back step by step. The operating profiles, the charge links, the call counters and the profile are
lost. `classification_params` is added back empty and last among the columns of `assets`, then rebuilt from the last
row of each voice.

## 📦 `007_release_1_5_0_schema` {: #migration-007 }

The release being prepared: every schema change of 1.5 edits this file, built as 006 is.

| Step | Change |
|------|--------|
| `drop_adjusted_close` | `price_history.adjusted_close` is dropped: no provider wrote it and nothing read it |
| `account_token_sent_at` | `account_tokens.sent_at` is added, nullable and empty: when the link of a managed instance's owner was emailed |
| `seen_admin_notices` | `users.seen_admin_notices` is added, nullable and empty: the [administrator's notices](../security/configuration-checks.md#admin-notices-seen) the account saw |
| `user_identities` | The table `user_identities` is created, empty: the [links](users_access.md#user-identities) between an account and a person of an external sign-in provider |

The downgrade adds `adjusted_close` back, empty and last among the columns of `price_history`, and drops `sent_at`,
`seen_admin_notices` and the table `user_identities`.

!!! warning "A development database does not get a step added later"

    Alembic never runs a revision again. A database that reached `007_release_1_5_0_schema` before a step was added to
    the file does not get that step: rebuild it (`./dev.py db create-clean`) or bring it forward by hand.
