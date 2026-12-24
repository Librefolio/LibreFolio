# 🗄️ Database Layer Tests (`db`)

These tests work directly on SQLite database files to check the schema, its constraints and the data they hold.
They do **not** need the backend server.

## 🔑 What is tested

- **Schema**: every table, column, constraint and index exists as the SQLModel models define it.
- **Integrity**: `CHECK` constraints, foreign keys, `CASCADE`/`RESTRICT` and `UNIQUE` are enforced.
- **Persistence**: create, read, update and delete on models such as `Asset` and `Transaction`.
- **Migrations**: the Alembic migrations (the 005 release schema and the steps of 006) and the fixes run after them.
- **Tooling**: the `populate` action, `db check --integrity` and the session pragmas.

## 🧩 Actions

Every action is run as `./dev.py test db <action>`. The registry is in `scripts/test_runner/_backend_db.py` (`populate_registry`).

| Action | What it covers |
|--------|----------------|
| `create` | Creates a fresh test database from the migrations |
| `validate` | Checks tables, foreign keys, constraints and indexes |
| `populate` | Inserts mock data; flags `--force`, `--clean`, `--with-static`, `--with-reports` |
| `fx-rates` | FX rate fetching and persistence |
| `brim` | BRIM asset candidate search and duplicate detection |
| `brim-bulk` | Bulk candidate search matches the per-asset one |
| `populate-reset` | `populate --force` empties `broker_reports` under the deleted database's data dir, nothing else |
| `demo-year` | The year of operations of the mock user "Demo": its rules on every day, the other users' rows unchanged, the figures the Dashboard shows |
| `autoincrement-schema` | A fresh schema, the models and `create_all` give AUTOINCREMENT exactly to the census tables (`AUTOINCREMENT_TABLES` in `backend/app/db/post_migration/autoincrement.py`) |
| `post-migration-event-types` | Post-migration fix for `event_types` (corrected or deleted rows, dry run, rollback) |
| `post-migration` | Ordered fixes after `alembic upgrade head` (AUTOINCREMENT conversion, orphan broker folders, run lock) |
| `post-migration-orphan-pairs` | Lone halves of broker pairs become standalone rows (dry run, rollback) |
| `integrity-check` | `db check --integrity`: integrity and foreign key checks, non-UTF-8 text, Alembic revision, exit codes |
| `migration-005` | The `005_release_1_3_0_schema` migration: upgrade, downgrade, idempotence, models equal to migration |
| `migration-006-asset-profile` | Migration 006, asset profile step |
| `migration-006-call-counters` | Migration 006, plugin call counters step |
| `migration-006-charge-links` | Migration 006, charge links step (`transactions.parent_transaction_id`) |
| `migration-006-broker-profile` | Migration 006, broker operating profile step (`brokers.operating_profile`) |
| `migration-007-adjusted-close` | Migration 007, drop of `price_history.adjusted_close` |
| `migration-007-token-sent-at` | Migration 007, `account_tokens.sent_at` |
| `migration-007-user-identities` | Migration 007, table `user_identities` |
| `models-match-migrations` | `create_all` builds every table as the migrations do: types, foreign keys with `ON DELETE`, CHECKs, server defaults |
| `session-pragmas` | SQLite session pragmas set on every engine (`db/session.py`) |
| `asset-merge` | Folds a duplicate asset into another (FK migration policies) |
| `numeric-truncation` | Numeric column precision behavior |
| `referential-integrity` | CASCADE, RESTRICT, UNIQUE and CHECK constraints |
| `model-validators` | Pydantic/SQLModel field validators |
| `all` | Runs all database tests in order |

The migration, post-migration, `integrity-check`, `session-pragmas`, `populate-reset`, `demo-year` and `autoincrement-schema` tests
use private temporary databases or folders, so they need no prepared database.

## 🚀 Running

```bash
./dev.py test db all
./dev.py test db validate
./dev.py test db populate --force --clean
```
