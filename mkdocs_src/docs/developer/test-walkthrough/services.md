# ⚙️ Backend Services Tests (`services`)

These tests verify the business logic encapsulated in the service layer. They run against the real shared test database (`setup_test_database()` / `initialize_test_database()`, real `AsyncSession` objects); only external providers and the clock are replaced (e.g. `MockProvider`, `unittest.mock.patch`).

## 🎯 Purpose

To ensure that complex business rules (e.g., BRIM import contracts, asset profile handling, scheduled investment calculations) are implemented correctly.

## 🔑 Key Tests

- **BRIM contracts** (`test_brim_*.py`): the parse pool, parse settings, field contract, error codes, linked charges and versioning, checked against fake plugins. Parsing of the sample files of each registered broker lives in the `external` category (`test_external/test_brim_providers.py` and the per-broker `test_brim_*.py`), not here.
- **Asset Profile** (`test_asset_profile_*.py`): catalogue, freshness, store and `AssetCRUDService.merge_assets` (merging one asset into another).
- **Asset Source**: Provider registration, assignment validation, price fetching.
- **Asset Source Refresh**: Price refresh orchestration (bulk, single, mixed, skipped/failed outcomes), resume start dates and the fetch cache. Event upsert and `provider_assignment_id` guards are in `test_asset_source_upsert_guards.py` and `test_asset_event_store.py`.
- **Asset Sync Counts**: Verify `points_added`, `points_changed`, `points_unchanged` counters after sync operations.
- **Synthetic Yield**: Scheduled Investment engine — simple/compound interest, `generate_interest` auto-events, `MATURITY_SETTLEMENT`, late interest with grace period.
- **Synthetic Yield Integration**: Full integration tests with multi-period schedules, maturation frequencies, coupon resets, late interest compounding.
- **Other areas**: the category holds about 400 files, among them AI Export components, accounts, FX, PAC, backup/restore, scheduler, risk, enrichers, signals, email, provider plugins and transactions.

## 🚀 Running

```bash
./dev.py test services
```
