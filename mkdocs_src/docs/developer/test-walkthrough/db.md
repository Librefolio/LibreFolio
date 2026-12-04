# 🗄️ Database Layer Tests (`db`)

These tests interact directly with the SQLite database file to verify its integrity and behavior. They do **not** require the backend server to be running.

## 🎯 Purpose

To ensure the database schema, constraints, and data persistence are working correctly.

## 🔑 Key Tests

- **Schema Validation**: Checks that all tables, columns, and constraints exist as defined in the SQLAlchemy models.
- **Data Integrity**: Verifies that `CHECK` constraints (e.g., positive quantities) and foreign keys are enforced.
- **Persistence**: Tests basic CRUD (Create, Read, Update, Delete) operations on models like `Asset`, `Transaction`, etc.

Beyond these, the category also covers the Alembic migrations (the 005 release schema and the 006 steps), the post-migration fixes, the populate action and the session pragmas. Each is a separate action you can run alone (see the table below).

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
| `autoincrement-schema` | A fresh schema, the models and `create_all` give AUTOINCREMENT exactly to the census tables |
| `post-migration-event-types` | Post-migration fix for `event_types` (corrected or deleted rows, dry run, rollback) |
| `post-migration` | Ordered fixes after `alembic upgrade head` (AUTOINCREMENT conversion, orphan broker folders, run lock) |
| `post-migration-orphan-pairs` | Lone halves of broker pairs become standalone rows (dry run, rollback) |
| `integrity-check` | `db check --integrity`: integrity and foreign key checks, non-UTF-8 text, Alembic revision, exit codes |
| `migration-005` | The `005_release_1_3_0_schema` migration: upgrade, downgrade, idempotence, models equal to migration |
| `migration-006-asset-profile` | Migration 006, asset profile step |
| `migration-006-call-counters` | Migration 006, plugin call counters step |
| `migration-006-charge-links` | Migration 006, charge links step (`transactions.parent_transaction_id`) |
| `migration-006-broker-profile` | Migration 006, broker operating profile step (`brokers.operating_profile`) |
| `session-pragmas` | SQLite session pragmas set on every engine (`db/session.py`) |
| `asset-merge` | Folds a duplicate asset into another (FK migration policies) |
| `numeric-truncation` | Numeric column precision behavior |
| `referential-integrity` | CASCADE, RESTRICT, UNIQUE and CHECK constraints |
| `model-validators` | Pydantic/SQLModel field validators |
| `all` | Runs all database tests in order |

The migration, post-migration, `integrity-check` and `session-pragmas` tests use private temporary databases, so they need no prepared database.

## 🚀 Running

```bash
./dev.py test db all
./dev.py test db validate
./dev.py test db populate --force --clean
```
