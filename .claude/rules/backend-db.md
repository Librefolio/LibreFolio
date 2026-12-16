---
paths:
  - "backend/app/db/**"
  - "backend/alembic/**"
---

# Database & Alembic Reference

## ORM: SQLModel (SQLAlchemy 2.x async)

All models are in the package `backend/app/db/models/`, one module per domain (`enums`, `users`, `settings`, `brokers`, `assets`, `transactions`, `market_data`, `listeners`); import every name from the package. A new model goes in the module of its domain and in the package's `__init__.py`. Session management in `session.py`.

### Models

Verified against the real schema on 2026-09-22 (`backend/data/prod`, revision
`004_release_1_2_0_schema`): 14 tables, columns/indexes/FK matching SQLModel metadata
exactly. **Table names are plural** — a lookup for `asset` or `transaction` finds nothing.

| Model | Table | Key Fields |
|-------|-------|------------|
| `User` | `users` | username, email, hashed_password, **is_superuser**, is_active, login_count, donation_popup_last_shown_at, donation_popup_logins_since_shown |
| `UserSettings` | `user_settings` | user_id (FK), base_currency, language, avatar_url, ui_preferences (JSON text: theme, chart_line_shape; an absent key follows its global default) |
| `UserOnboardingProgress` | `user_onboarding_progress` | user_id, flow, status, version, completed_at, skipped_at |
| `UserOnboardingStepProgress` | `user_onboarding_step_progress` | user_id, flow, step_id, status, version, completed_at, skipped_at |
| `GlobalSetting` | `global_settings` | key, value, value_type, description, updated_by_user_id |
| `Broker` | `brokers` | name, description, portal_url, icon_url, default_import_plugin, allow_cash_overdraft, allow_asset_shorting, is_active, opened_at |
| `BrokerUserAccess` | `broker_user_access` | broker_id, user_id, role, share_percentage |
| `Asset` | `assets` | display_name, currency, asset_type, **is_benchmark**, quote_base_quantity, active, user_url, identifier_* (one column per `IdentifierType`) |
| `Transaction` | `transactions` | broker_id, asset_id, type, date, quantity, **amount**, currency, related_transaction_id (pairs), parent_transaction_id (a FEE or TAX to its parent, one-way), tags, cost_basis_override, cost_basis_currency, asset_event_id |
| `PriceHistory` | `price_history` | asset_id, date, open, high, low, close, volume, currency, source_plugin_key, fetched_at |
| `AssetEvent` | `asset_events` | asset_id, date, type, value, currency, provider_assignment_id, notes |
| `FxRate` | `fx_rates` | base, quote, date, rate, **source** |
| `FxConversionRoute` | `fx_conversion_routes` | base, quote, priority, chain_steps |
| `AssetProviderAssignment` | `asset_provider_assignments` | asset_id, provider_code, identifier, identifier_type, provider_params, last_fetch_at |
| `AssetProfileUpdate` | `asset_profile_updates` | asset_id, key (a voice of the profile catalogue, no CHECK), value (JSON text, NULL = left empty), source (enricher code, `user`, `legacy`), user_id, read_on (the day it is true from), source_date — one row per change; a row of a source is never updated, a row by hand is corrected in place (PF-M1) |
| `AssetEnrichers` | `asset_enrichers` | asset_id (PK), config (JSON: ordered enricher bindings), state (JSON: last read per enricher), updated_at |

Two traps this table used to set: a transaction carries a signed **`amount`**, not
`price` + `fees` (unified transactions), and a user's role is the boolean
`is_superuser` — `UserRole` is a *different* thing (per-broker access).

### Enums

| Enum | Values |
|------|--------|
| `AssetType` | base: STOCK, ETF, BOND, CRYPTO, FUND, CROWDFUND, HOLD, COMMODITY, REAL_ESTATE, INDEX, OTHER<br>ETF subtypes: ETF_STOCK, ETF_BOND, ETF_COMMODITY, ETF_REAL_ESTATE, ETF_CRYPTO, ETF_MONETARY<br>CROWDFUND subtypes: CROWDFUND_REAL_ESTATE |
| `TransactionType` | BUY, SELL, DIVIDEND, INTEREST, DEPOSIT, WITHDRAWAL, FEE, TAX, ADJUSTMENT, TRANSFER, FX_CONVERSION, CASH_TRANSFER |
| `AssetEventType` | DIVIDEND, INTEREST, PRICE_ADJUSTMENT, SPLIT, MATURITY_SETTLEMENT |
| `IdentifierType` | ISIN, TICKER, CUSIP, SEDOL, FIGI, UUID, OTHER — each one owns an `identifier_*` column in `assets` |
| `UserRole` | OWNER, EDITOR, VIEWER — **per-broker access**, not the global user role |
| `OnboardingFlow` | 15 values: welcome, intro_tour, then the page/entity guides for transactions, brokers, FX and assets |
| `OnboardingStatus` | pending, completed, skipped |

A subtype answers *which base type does this instrument hold?*, so the second level is the
set of base types, not a parallel taxonomy; ETF and CROWDFUND are the two families that
have one, and their plain values stay the residual. `INDEX` forbids transactions; every other
value is behaviourally inert in the backend. `AssetType` also feeds the `asset_class`
buckets of stress scenarios, where **a type missing from `bucket_shocks` is shocked by
zero silently** — hence the dedicated coverage test.

### Conventions

- **Decimal columns** (C-97): amounts and event values `RealDecimal(18, 6)` (W-B60); quantities `RealDecimal(22, 10)`;
  prices and the per-unit cost basis `RealDecimal(24, 12)` (`db/real_decimal.py`: the SQLite REAL read back as
  the decimal written, at most 15 significant digits; reading never raises — a stored ±inf reads `None` — and a
  value a double cannot hold is refused on write); the volume `RealDecimal(24, 0)` and FX rates `RealDecimal(24, 10)` (W-B63).
  The scale in the DDL limits nothing: every value keeps every decimal place within 15 significant digits
  (developer decision, 15/12/2026), down to `1E-100`. A value typed or read from a file over its column's limit is
  refused, never rounded (`db/precision.decimal_limit_issue`: 15 significant digits, and the digits before the
  decimal point, `max_integer_digits` — 15 for a quantity and a transaction amount, decision N63, otherwise
  precision − scale); a value LibreFolio or a plugin computes is rounded half-even at its 15th significant digit
  (`db/precision.round_computed_value`); provider prices, event values and FX rates are truncated at the 15th
  significant digit (`truncate_priceHistory`, `truncate_fx_rate`), and one no column can keep is skipped
  (`storable_value`, `storable_price`, `storable_fx_rate`, W-B58).
  Never sum these columns in SQL: `SUM` adds the stored doubles — sum in Python with
  `financial_math` (`position_quantities`, `native_balances`)
- **Timestamps**: UTC via `utcnow()` helper, stored without an offset; every `datetime` field declares
  `sa_type=UtcDateTime` (`db/utc_datetime.py`): the text on disk is the plain column's, a value read back is **aware**
  UTC, and a naive datetime is refused on write (`ValueError`). Never declare a field as the plain `DateTime` (a test
  pins it). `ensure_utc()` is for values from outside the database. See the developer docs, Database Schema,
  `mkdocs_src/docs/developer/architecture/database/column_types.md#timestamps` «Timestamps»
- **Daily-point policy**: one record per day for prices and FX rates
- **Foreign keys**: enforced with `PRAGMA foreign_keys=ON`
- **Models = migrations**: every real install is created by the migrations, so a model declares what they create:
  the declared type (an enum with `sa_type=Enum(X, length=…)`), `ON DELETE` (`Field(foreign_key=…, ondelete=…)`), every
  CHECK, and the server default (`sa_column_kwargs={"server_default": text("0")}`). The test suites build their
  databases with `create_all`: a drift tests them against a schema no install has. `db models-match-migrations`
  compares every table both ways and goes red on any drift
- **Currency validation**: via `Currency.validate_code()` from schemas

## Alembic Migrations

### The rule: one migration per release

Released installs carry real data, so a migration inside a released tag is **frozen**: never edit it, never remove
it. Between one release and the next there is exactly **one** migration file, `00N_release_<x_y_z>_schema.py`
(`CLAUDE.md`, developer decision 19/10/2026, confirmed 24/10/2026). During the cycle every schema change **edits that
file**, with working `upgrade()` **and** `downgrade()`, tested as an upgrade from the previous release's head on a
populated DB. The cycle's first schema change creates the file; every later one edits it.

```bash
./dev.py db migrate "describe change"   # draft only: autogenerate, then move the ops into the release's file
./dev.py db upgrade                      # apply pending migrations (runs on user installs too)
./dev.py db downgrade                    # one step back = the whole previous release's schema
```

`db migrate` is a drafting tool: its output is folded into the release's file, never kept as a second revision.
`./dev.py db create-clean` rebuilds a DB from scratch (every migration up to head) for **fresh installs and test runs**
only, never to evolve an existing schema.

### Naming: `00N_<target release or scope>`

`./dev.py db migrate` generates a random hex revision id and a slugified filename. **Rename both**
before committing, while the migration is still unreleased:

```
001_initial.py                  002_identifier_other_json_list.py
003_scheduler_timezone.py       004_release_1_2_0_schema.py
005_release_1_3_0_schema.py     006_release_1_4_0_schema.py
```

(`ls backend/alembic/versions` is the live list.)

- **Zero-padded sequential prefix** (`00N_`) so the chain reads in order on disk.
- After the prefix, either the **target release version** it ships in
  (`004_release_1_2_0_schema` → v1.2.0, `005_release_1_3_0_schema` → v1.3.0) or the **functional scope** when the migration is a
  single self-contained change (`003_scheduler_timezone`).
- The `revision` string inside the file equals the filename without `.py`.
- ⚠️ **Keep the id at 32 characters or fewer.** Alembic's own `alembic_version.version_num`
  is `VARCHAR(32)`, and on an engine that enforces length a longer id fails to stamp.
  `004_release_1_2_0_schema` is 24 — comfortable, but `005_release_1_3_0_taxonomy_rework`
  would be 33 and would not fit. Count before committing:
  `python -c "print(len('005_your_revision_id'))"`.

⚠️ **The revision id is the contract; the filename is not.** Alembic resolves revisions by id,
never by path, so a file can be renamed freely — this is *verified*: renaming
`5b1333fa6b07_scheduler_times_use_configured_timezone.py` to `003_scheduler_timezone.py` left
databases stamped `5b1333fa6b07` upgrading to head with a schema identical to a from-scratch
build. The **id**, once it appears in a published tag, is in users' `alembic_version` tables
and can never change or disappear. Before removing or consolidating any revision:

```bash
git cat-file -e <tag>:backend/alembic/versions/<file>   # is it inside a released tag?
```

Anything inside a released tag stays in the chain. Anything not released may be consolidated.

**One migration per release** (confirmed 24/10/2026). During the cycle a schema change edits the release's file
directly; branches developed in parallel each edit it and are merged into it at integration, never into a second
revision. Before a release, any unreleased migrations of the cycle are folded into one
`00N_release_<version>_schema`: 004 for 1.2, and `005_release_1_3_0_schema` for 1.3 (decision of 19/10/2026).
The folded file must give the same schema as the chain it replaces: freeze that schema before deleting
the chain, and test the new file against it (`test_migration_005_release_1_3.py`). A database stamped with a
retired id comes from an unreleased build only: it is brought forward by hand (the developer journal holds the
procedure), never by code in the app, and a backup at such an id is refused as from a newer LibreFolio.
When SQL lines by hand would be long or fragile (rebuilding a table to change a CHECK, say), the procedure may use a
repair script — **ask the developer first** (his decision, 28/10/2026). The script lives in the developer journal next
to its procedure (`repair_005_owner_columns.py`: standard library only, a copy of the file before it writes, one
transaction, an integrity check, a no-op when run again), and is run by hand on a file the developer names: never
imported by the app, never a `dev.py` command, never run at startup.

### One head, always — never `alembic merge`

Two migrations authored in parallel that declare the same `down_revision` produce **no Git
conflict** and a fork that only bites on a fresh install. Resolve it by re-parenting one onto
the other, not with a merge node.

This is not a style preference. `alembic_head_revision()` (`services/platform/readiness.py`,
read at startup by `database_bootstrap.ensure_database_exists()` and by `GET /system/ready`) calls
`ScriptDirectory.get_current_head()` (singular), which **raises `CommandError` on multiple
heads**; the caller swallows it and returns `None`, so the pending-migration check at startup
silently evaluates to false and **the server boots without migrating** — the exact failure the
check exists to prevent. A fork therefore disables auto-upgrade for every install while
leaving only a warning in the log, and `/system/ready` answering `migrations: unknown`.

`db_schema_validate.py` enforces `len(ScriptDirectory.get_heads()) == 1`.

### Indexes: only the ones a query uses

The developer's rule (19/10/2026), after an analysis found 13 indexes nobody needed (dropped by
`005_release_1_3_0_schema`; `001_initial.py` stays as released):

- **A `UNIQUE` constraint already creates its index** (`sqlite_autoindex_<table>_<n>`). Never add an `Index`,
  `index=True` or `CREATE INDEX` on the same columns. In a model, `Field(unique=True)` or a `UniqueConstraint`
  alone: `unique=True, index=True` makes `create_all` build a unique index where a migration writes the
  constraint, and a migration that wrote both left six duplicates in the 1.2 schema.
- **No index that is the left prefix of another.** `(broker_id, date, id)` already serves every query on
  `broker_id`, and SQLite's foreign-key checks on it.
- **Every new index has a query that uses it, proven with `EXPLAIN QUERY PLAN`**: name the query in the
  migration's docstring, with the plan line (`SEARCH <table> USING INDEX <name> (...)`). An index nobody reads
  costs space and every write.
- **The guard**: `./dev.py test db validate` (`db_schema_validate.py`) fails on an index equal to, or a left prefix of, another
  index of the same table, automatic ones included. A `UNIQUE` prefix of a longer index, a partial index and an
  expression index are not redundancy.

### Standard Commands

```bash
./dev.py db check                 # Verify the model CHECK constraints exist in the DB
./dev.py db current               # Show current revision
./dev.py db upgrade               # Apply pending migrations
./dev.py db downgrade             # Revert last migration
./dev.py db migrate "message"     # Create a new incremental migration
```

### Data Separation

| Environment | DB Path | Command |
|-------------|---------|---------|
| Production | `backend/data/prod/sqlite/app.db` | `./dev.py db create-clean` |
| Test | `backend/data/test/sqlite/app.db` | `./dev.py db create-clean --test` |

Completely isolated — different SQLite files, different data directories.

## Session Management

- `get_async_engine()` — singleton async engine
- `get_session_generator()` — FastAPI dependency yielding `AsyncSession`
- All DB operations use async SQLAlchemy sessions

