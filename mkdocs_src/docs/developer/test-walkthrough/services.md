# ⚙️ Backend Services Tests (`services`)

These tests check the business rules of the service layer: BRIM import contracts, asset profiles, price refresh,
scheduled investments and the rest. They run against the shared test database (`setup_test_database()` and
`initialize_test_database()` in `backend/test_scripts/test_db_config.py`, real `AsyncSession` objects). Only
external providers and the clock are replaced (the test-only `MockProvider` of `mockprov`, `unittest.mock.patch`).

## 🔑 What is tested

The category is the largest: about 385 test files in `backend/test_scripts/test_services/`, registered as some 310
actions. A few of them:

- **BRIM contracts** (`test_brim_*.py`): the parse pool, parse settings, field contract, error codes, linked charges
  and versioning, checked against fake plugins.
- **Asset profile** (`test_asset_profile_*.py`): catalogue, freshness, store, and `AssetCRUDService.merge_assets`
  (one asset merged into another).
- **Asset source**: provider registration, assignment validation, price fetching.
- **Asset source refresh**: bulk, single and mixed refreshes with their skipped and failed outcomes, resume start
  dates, the fetch cache.
- **Event upsert guards**: `provider_assignment_id` guards, in `test_asset_source_upsert_guards.py` and
  `test_asset_event_store.py`.
- **Asset sync counts**: `points_added`, `points_changed` and `points_unchanged` after a sync.
- **Synthetic yield**: the scheduled investment engine — simple and compound interest, `generate_interest`
  events, `MATURITY_SETTLEMENT`, late interest with a grace period.
- **Synthetic yield integration**: multi-period schedules, maturation frequencies, coupon resets, late interest
  compounding.
- **Other areas**: AI Export components, accounts, FX, PAC, backup and restore, scheduler, risk, enrichers,
  signals, email, provider plugins and transactions.

The parsing of each broker's sample files is not here: it is in the [`external`](external.md) category
(`test_external/test_brim_providers.py` and the per-broker `test_brim_*.py`).

## 🚀 Running

An action is required: `all` runs the whole category. `./dev.py test services --help` lists every action.

```bash
./dev.py test services all
./dev.py test services synthetic-yield
```
