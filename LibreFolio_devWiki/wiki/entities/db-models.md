---
title: "Database models"
category: entity
type: module
tags: [backend, db, models, sqlmodel, orm]
related: [decisions/scheduled-investment-redesign, concepts/daily-point-policy, concepts/single-migration-strategy]
---

# Database Models

## Role
All SQLModel ORM models for LibreFolio live in `backend/app/db/models/`. They define the database schema (SQLite via SQLAlchemy 2.x async), validation constraints, and relationships. Session management is in `backend/app/db/session.py`.

## Location
`backend/app/db/models/`

## Models

> 2026-11-07 lint: tables, columns and enums realigned with the mapped models of `backend/app/db/models/` (17
> tables). The earlier table carried a V1 field list (`role` on `User`, `TRANSFER_IN`/`TRANSFER_OUT`/`SPLIT`, a
> `provider_code` on FX rows, singular table names) that the code no longer has.

| Model | Table | Key Fields |
|-------|-------|-----------|
| `User` | `users` | `id, username, email, hashed_password, is_active, is_superuser (administrator), is_instance_owner, session_version, email_verified_at, created_at` |
| `UserSettings` | `user_settings` | `user_id (FK), base_currency, language, theme, avatar_url` |
| `GlobalSetting` | `global_settings` | `key, value, value_type, description, updated_by_user_id` |
| `Broker` | `brokers` | `id, name, description, portal_url, icon_url, default_import_plugin, allow_cash_overdraft, allow_asset_shorting, is_active, opened_at, operating_profile` — `operating_profile` (1.4) is a JSON text, [[decisions/broker-operating-profile-json-document]] |
| `BrokerUserAccess` | `broker_user_access` | `broker_id, user_id, role (UserRole: OWNER/EDITOR/VIEWER), share_percentage` |
| `Asset` | `assets` | `id, display_name, currency, icon_url, asset_type (AssetType), quote_base_quantity, active, is_benchmark, user_url, identifier_isin, identifier_ticker, identifier_cusip, identifier_sedol, identifier_figi, identifier_uuid, identifier_other` |
| `AssetProfileUpdate` | `asset_profile_updates` | `id, asset_id, key, value, source, user_id, read_on, source_date, created_at` — the profile's history of steps (1.4, [[entities/asset-profile-enrichers]]); `classification_params` left `assets` in 1.4 |
| `AssetEnrichers` | `asset_enrichers` | `asset_id (PK), config, state, updated_at` — the user's ordered enrichers and the reads' state |
| `Transaction` | `transactions` | `id, broker_id, asset_id, type (TransactionType), date, quantity, amount, currency, related_transaction_id, parent_transaction_id, tags, description, cost_basis_override, cost_basis_currency, asset_event_id` |
| `PriceHistory` | `price_history` | `id, asset_id, date, open, high, low, close, volume, currency, source_plugin_key, fetched_at` |
| `AssetEvent` | `asset_events` | `id, asset_id, date, type (AssetEventType), value, currency, notes, provider_assignment_id (FK→asset_provider_assignments, nullable)` |
| `FxRate` | `fx_rates` | `id, date, base, quote, rate, source, fetched_at` |
| `FxConversionRoute` | `fx_conversion_routes` | `id, base, quote, priority, chain_steps (JSON)` |
| `AssetProviderAssignment` | `asset_provider_assignments` | `id, asset_id (FK), provider_code, identifier (nullable), identifier_type, provider_params (JSON), last_fetch_at` |
| `AccountToken` | `account_tokens` | `purpose, token_hash, user_id, email, grants_admin, expires_at, consumed_at, revoked_at, sent_at` (single-use links: invitation, reset, setup, address change; `sent_at` since 1.5) |
| `PluginSystemSetting` / `PluginUserSetting` | `plugin_system_settings` / `plugin_user_settings` | `family, plugin_code, field_key, value_json, secret_ciphertext, key_id` |
| `PluginCallCounter` | `plugin_call_counters` | `family, plugin_code` (primary key), `<window>_since` and `<window>_count` for minute, hour, day, week, month, `updated_at` (1.4, [[decisions/plugin-call-counters-calendar-windows]]) |
| `UserOnboardingProgress` / `UserOnboardingStepProgress` | `user_onboarding_progress` / `user_onboarding_step_progress` | `user_id, flow, (step_id), status, version` |

## Enums

| Enum | Values |
|------|--------|
| `AssetType` | `STOCK, ETF, BOND, CRYPTO, FUND, CROWDFUND, HOLD, COMMODITY, REAL_ESTATE, INDEX, OTHER` + subtypes `ETF_STOCK, ETF_BOND, ETF_COMMODITY, ETF_REAL_ESTATE, ETF_CRYPTO, ETF_MONETARY, CROWDFUND_REAL_ESTATE` (`CROWDFUND` was `CROWDFUND_LOAN` until 2026-07-06; see [[decisions/asset-type-two-level-taxonomy]]) |
| `AssetEventType` | `DIVIDEND, INTEREST, PRICE_ADJUSTMENT, SPLIT, MATURITY_SETTLEMENT` |
| `TransactionType` | `DEPOSIT, WITHDRAWAL, BUY, SELL, DIVIDEND, INTEREST, REWARD, FEE, TAX, ADJUSTMENT, TRANSFER, FX_CONVERSION, CASH_TRANSFER` (REWARD since 1.4, [[decisions/reward-income-in-kind]]) |
| `UserRole` | `OWNER, EDITOR, VIEWER` — the broker sharing role; an administrator is `User.is_superuser` |
| `IdentifierType` | `ISIN, TICKER, CUSIP, SEDOL, FIGI, UUID, OTHER` |
| `ProviderInputType` | `TICKER, ISIN, URL, AUTO_GENERATED` |

## Design Notes
- **Decimal columns**: `RealDecimal`, declared per column — e.g. `Transaction.amount` `(18, 6)`, `Transaction.quantity`
  `(22, 10)`, `PriceHistory.close` `(24, 12)`, `FxRate.rate` `(24, 10)`. SQLite keeps a double: the column reads back the
  decimal written, at most 15 significant digits, and since 1.5 the scale is no limit
  ([[decisions/numbers-limited-by-significant-digits]]). Only the owner's share of a broker is a plain `Numeric(7, 6)`
- **Daily-point policy**: `UniqueConstraint(asset_id, date)` on `PriceHistory`; `UniqueConstraint(date, base, quote)` on `FxRate`
- **Currency validation**: all currency fields validated via `Currency.validate_code()` (ISO 4217 + crypto dictionary)
- **`AssetEvent.provider_assignment_id`**: nullable FK with `ON DELETE CASCADE` — `NULL` = manually entered event; non-NULL = auto-generated by provider
- **`Asset.identifier_*` columns**: one column per `IdentifierType` for direct search without JOIN on assignment table
- **`AssetProviderAssignment.identifier`**: nullable — not required for `AUTO_GENERATED` provider input type (e.g. ScheduledInvestment)
- **Foreign keys**: enforced with `PRAGMA foreign_keys=ON`
- **Timestamps**: UTC via `utcnow()` helper
- **`Transaction.parent_transaction_id`** (1.4, project 66): a FEE or TAX points at the transaction it belongs to;
  nullable, deferred foreign key with no action, a partial index `idx_transactions_parent`. `related_transaction_id`
  stays the link of the three pairs — [[decisions/linked-charges-child-to-parent]].
- **`UtcDateTime`** (1.4, lane 58): timestamp columns read back aware UTC and refuse a naive datetime —
  [[decisions/utc-datetime-column-refuses-naive]].

## History
- 1.5 (`007_release_1_5_0_schema.py`, three steps): `price_history.adjusted_close` dropped, `account_tokens.sent_at` and
  `users.seen_admin_notices` added. The last is **not** mapped by the `User` model on purpose
  ([[decisions/admin-notices-one-dot-per-occurrence]]).
- 1.5: the models follow the migrations, and a test compares the two schemas —
  [[problems/tests-on-create-all-prove-a-schema-no-install-has]].
- `AssetEvent` table added in Phase 6 Step 3 Round 12 (April 2026) — part of [[decisions/scheduled-investment-redesign]]
- `AssetProviderAssignment.identifier` made nullable in same phase
- `Asset.identifier_*` columns added for search optimization (Phase 6)
- 1.4 (`006_release_1_4_0_schema.py`, one file, six steps): `asset_profile_updates` and `asset_enrichers` (project
  68), the legacy profile copy and the drop of `assets.classification_params`, `plugin_call_counters` (project 76),
  `transactions.parent_transaction_id` (project 66), `brokers.operating_profile` (project 67).

## Source files

| Role | Path |
|------|------|
| All ORM models | `backend/app/db/models/` |
| Column type and digit limits | `backend/app/db/real_decimal.py`, `backend/app/db/precision.py` |
| Session management | `backend/app/db/session.py` |
| Alembic migrations | `backend/alembic/versions/001_initial.py` … `backend/alembic/versions/007_release_1_5_0_schema.py` (one per release, [[concepts/single-migration-strategy]]) |
