"""
Backend API endpoint tests and E2E tests.
"""

import sqlite3
from contextlib import closing

from backend.test_scripts.test_db_config import get_test_db_path

from . import _common
from ._backend_db import db_populate
from ._common import (
    _build_pytest_cmd,
    _get_category_tests_for_all,
    _run_test_suite,
    add_test,
    make_category,
    print_error,
    print_info,
    print_section,
    print_success,
    print_warning,
    run_command,
)


def api_fx(verbose: bool = False, test_names: list = None) -> bool:
    """Run FX API endpoint tests."""
    print_section("FX API Endpoint Tests")
    print_info("Testing REST API endpoints for FX functionality")
    print_info("Tests: Currency conversion, providers, pair sources CRUD")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_fx_api.py", test_names)
    return run_command(cmd, "FX API tests", verbose=verbose)


def api_fx_compress_errors(verbose: bool = False, test_names: list = None) -> bool:
    """Run tests for _compress_convert_errors utility in FX API."""
    print_section("FX Compress Errors Tests")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_fx_compress_errors.py", test_names)
    return run_command(cmd, "FX compress errors tests", verbose=verbose)


def api_preview_cache(verbose: bool = False, test_names: list = None) -> bool:
    """Run tests for PreviewCache in uploads API."""
    print_section("Preview Cache Tests")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_preview_cache.py", test_names)
    return run_command(cmd, "Preview cache tests", verbose=verbose)


def api_uploads_resize_image(verbose: bool = False, test_names: list = None) -> bool:
    """Run tests for the image preview of the uploads API (_resize_image)."""
    print_section("Uploads Resize Image Tests")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_uploads_resize_image.py", test_names)
    return run_command(cmd, "Uploads resize image tests", verbose=verbose)


def api_fx_unit(verbose: bool = False, test_names: list = None) -> bool:
    """Run direct unit tests for FX API handlers (no live server/network)."""
    print_section("FX API Unit Tests")
    print_info("Testing happy-path/main-branch coverage in backend/app/api/v1/fx/")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_fx_api_unit.py", test_names)
    return run_command(cmd, "FX API unit tests", verbose=verbose)


def api_fx_convert_sampling(verbose: bool = False, test_names: list = None) -> bool:
    """Run Z-29fx: POST /fx/currencies/convert sampled for a compact chart (handler in process, no server)."""
    print_section("FX Convert Sampling Tests")
    print_info("Testing max_points/resolution/sample_like on conversions, samples and their bounds, reduced and aligned signals")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_fx_convert_sampling.py", test_names)
    return run_command(cmd, "FX convert sampling tests", verbose=verbose)


def api_fx_sync(verbose: bool = False, test_names: list = None) -> bool:
    """Run FX Sync API endpoint tests."""
    print_section("FX Sync API Endpoint Tests")
    print_info("Testing FX rate synchronization endpoints")
    print_info("Tests: GET /fx/currencies/sync with all scenarios")
    print_info("Tests: Error handling (FXServiceError), auto-config mode, provider validation")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_fx_sync.py", test_names)
    return run_command(cmd, "FX Sync API tests", verbose=verbose)


def api_assets_price(verbose: bool = False, test_names: list = None) -> bool:
    """Run Assets Price API endpoint tests."""
    print_section("Assets Price API Endpoint Tests")
    print_info("Testing asset price management endpoints")
    print_info("Tests: POST /assets/prices (bulk upsert)")
    print_info("Tests: DELETE /assets/prices (bulk delete)")
    print_info("Tests: POST /assets/prices/query (bulk read from DB)")
    print_info("Tests: POST /assets/prices/sync (from providers)")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_assets_prices.py", test_names)
    return run_command(cmd, "Assets Price API tests", verbose=verbose)


def api_period_changes(verbose: bool = False, test_names: list = None) -> bool:
    """Run the MF-P2 period-change route tests."""
    print_section("Period Changes API Tests (MF-P2)")
    print_info("Tests: POST /assets/prices/period-changes, POST /fx/currencies/period-changes")
    print_info("Tests: 401 without a session, 422 for base == quote, answer shape, the pages' numbers")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_period_changes_api.py", test_names)
    return run_command(cmd, "Period changes API tests", verbose=verbose)


def api_reward_values(verbose: bool = False, test_names: list = None) -> bool:
    """Run the 79 STK-4b reward-value route tests."""
    print_section("Reward Values API Tests (79 STK-4b)")
    print_info("Tests: POST /assets/prices/reward-values — the close of that very day ÷ quote base, NO_PRICE_THAT_DAY on a gap, NO_HISTORY, request order")
    print_info("Tests: 1 001 items 422 bulk_too_many_items, 401 without a session")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_reward_values_api.py", test_names)
    return run_command(cmd, "Reward values API tests", verbose=verbose)


def api_signal_catalogs(verbose: bool = False, test_names: list = None) -> bool:
    """Run static Asset/FX signal catalog API tests."""
    print_section("Signal Catalog API Tests")
    print_info("Testing authenticated static Asset 22 / FX 9 catalogs without DB/history lookup")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_signal_catalogs.py", test_names)
    return run_command(cmd, "Signal catalog API tests", verbose=verbose)


def api_asset_signals(verbose: bool = False, test_names: list = None) -> bool:
    """Run Asset signal query API tests."""
    print_section("Asset Signal API Tests")
    print_info("Testing legacy, signal-only, isolation, annotations and structural validation")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_asset_signals_api.py", test_names)
    return run_command(cmd, "Asset signal API tests", verbose=verbose)


def api_fx_signals(verbose: bool = False, test_names: list = None) -> bool:
    """Run grouped FX signal conversion tests."""
    print_section("FX Signal API Tests")
    print_info("Testing combined bulk conversion, identity/rate mapping, grouping and legacy daily output")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_fx_signals_api.py", test_names)
    return run_command(cmd, "FX signal API tests", verbose=verbose)


def api_signal_request_validation(verbose: bool = False, test_names: list = None) -> bool:
    """Run signal request validation API tests."""
    print_section("Signal Request Validation API Tests")
    print_info("Testing request validation for Asset and FX signal endpoints")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_signal_request_validation_api.py", test_names)
    return run_command(cmd, "Signal request validation API tests", verbose=verbose)


def api_signal_preview(verbose: bool = False, test_names: list = None) -> bool:
    """Run signal preview API tests (synthetic-data indicator compute)."""
    print_section("Signal Preview API Tests")
    print_info("Testing authenticated backend indicator compute on caller-supplied synthetic points")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_signal_preview_api.py", test_names)
    return run_command(cmd, "Signal preview API tests", verbose=verbose)


def api_ai_export(verbose: bool = False, test_names: list = None) -> bool:
    """Run AI Export API tests."""
    print_section("AI Export API Tests")
    print_info("Testing catalog, snapshot, authorization, and typed problem contracts")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_ai_export_api.py", test_names)
    return run_command(cmd, "AI Export API tests", verbose=verbose)


def api_ai_export_unpriced_asset(verbose: bool = False, test_names: list = None) -> bool:
    """Run the AI Export snapshot tests of a held asset with no price series (E-AI503), in-process on a private database."""
    print_section("AI Export API Tests: held asset without a price series")
    print_info("Testing POST /ai-export/snapshot when a held asset of any type has no stored price, or prices in mixed currencies")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_ai_export_unpriced_asset.py", test_names)
    return run_command(cmd, "AI Export unpriced asset API tests", verbose=verbose)


def api_tools(verbose: bool = False, test_names: list = None) -> bool:
    """Run Tool platform API tests."""
    print_section("Tools API Tests")
    print_info("Testing authenticated catalog, compute, diagnostics, and transport contracts")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_tools_api.py", test_names)
    return run_command(cmd, "Tools API tests", verbose=verbose)


def api_pac_planner_tool(verbose: bool = False, test_names: list = None) -> bool:
    """Run the PAC planner Tool through the live compute endpoint."""
    print_section("PAC Planner Tool API Tests")
    print_info("Testing pac_allocator/plan end to end: plan, needs_input, stale identity, repeats, withdrawn inputs")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_pac_planner_tool_api.py", test_names)
    return run_command(cmd, "PAC planner Tool API tests", verbose=verbose)


def api_risk(verbose: bool = False, test_names: list = None) -> bool:
    """Run deterministic risk catalog, query, and populated-DB tests."""
    print_section("Risk Analysis API Tests")
    print_info("Testing auth, contracts, error isolation, and real broker analytics")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_risk_api.py", test_names)
    return run_command(cmd, "Risk Analysis API tests", verbose=verbose)


def api_assets_provider(verbose: bool = False, test_names: list = None) -> bool:
    """Run Assets Provider API endpoint tests."""
    print_section("Assets Provider API Endpoint Tests")
    print_info("Testing provider assignment endpoints")
    print_info("Tests: GET /assets/provider/assignments")
    print_info("Tests: POST /assets/provider (edge cases)")
    print_info("Tests: DELETE /assets/provider (edge cases)")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_assets_provider.py", test_names)
    return run_command(cmd, "Assets Provider API tests", verbose=verbose)


def api_parametric_provider_semantics(verbose: bool = False, test_names: list = None) -> bool:
    """Run parametric-provider removal/switch semantics tests."""
    print_section("Parametric Provider Semantics Tests")
    print_info("Removal: prices and manual events survive, generated events cascade away")
    print_info("Switch: the invented series is discarded, the manual event is not")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_parametric_provider_semantics.py", test_names)
    return run_command(cmd, "Parametric provider semantics tests", verbose=verbose)


def api_assets_metadata(verbose: bool = False, test_names: list = None) -> bool:
    """Run the asset bulk read API tests (GET /assets)."""
    print_section("Assets Metadata API Endpoint Tests")
    print_info("Testing GET /assets, the bulk read in request order")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_assets_metadata.py", test_names)
    return run_command(cmd, "Assets Metadata API tests", verbose=verbose)


def api_assets_events(verbose: bool = False, test_names: list = None) -> bool:
    """Run Assets Events API endpoint tests."""
    print_section("Assets Events API Endpoint Tests")
    print_info("Testing REST API endpoints for asset event management")
    print_info("Tests: POST /assets/events (bulk upsert manual)")
    print_info("Tests: DELETE /assets/events/{id} (delete by PK)")
    print_info("Tests: POST /assets/events/query (bulk query)")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_assets_events.py", test_names)
    return run_command(cmd, "Assets Events API tests", verbose=verbose)


def api_events_target_currency(verbose: bool = False, test_names: list = None) -> bool:
    """Run Events target_currency (E.8) FX conversion tests."""
    print_section("Events target_currency (E.8) Tests")
    print_info("Testing FX conversion pass on POST /assets/events/query")
    print_info("Covers: original_value, fx_rate_date, fx_days_back, errors[] non-fatal")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_events_target_currency.py", test_names)
    return run_command(cmd, "Events target_currency (E.8) tests", verbose=verbose)


def api_assets_crud(verbose: bool = False, test_names: list = None) -> bool:
    """Run Assets CRUD API endpoint tests."""
    print_section("Assets CRUD API Endpoint Tests")
    print_info("Testing REST API endpoints for asset CRUD operations")
    print_info("Tests: Create assets, list/filter assets, delete assets")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_assets_crud.py", test_names)
    return run_command(cmd, "Assets CRUD API tests", verbose=verbose)


def api_asset_merge(verbose: bool = False, test_names: list = None) -> bool:
    """Run Asset Merge API endpoint tests (P3 — asset identity)."""
    print_section("Asset Merge API Endpoint Tests")
    print_info("Testing POST /assets/merge: dry-run preview, execution, identifier union, refusals")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_asset_merge_api.py", test_names)
    return run_command(cmd, "Asset Merge API tests", verbose=verbose)


def api_utilities(verbose: bool = False, test_names: list = None) -> bool:
    """Run Utilities API endpoint tests."""
    print_section("Utilities API Endpoint Tests")
    print_info("Testing REST API endpoints for frontend utilities")
    print_info("Tests: GET /utilities/sectors, GET /utilities/countries/normalize")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_utilities.py", test_names)
    return run_command(cmd, "Utilities API tests", verbose=verbose)


def api_utilities_currency_suggest(verbose: bool = False, test_names: list = None) -> bool:
    """E-19b1: GET /utilities/currencies/suggest, what a stored currency value stands for."""
    print_section("Utilities API: Currency Suggestion (E-19b1)")
    print_info("Tests: GET /utilities/currencies/suggest?value= -> {canonical, suggestion, candidates}; public; value of 1 to 200 characters")
    print_info("Note: Server will be automatically started and stopped by test")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_currency_suggest_api.py", test_names)
    return run_command(cmd, "Currency suggestion API tests", verbose=verbose)


def api_system(verbose: bool = False, test_names: list = None) -> bool:
    """Test system API."""
    print_section("System API Tests")
    print_info("Testing: system.py utility functions (parse_pipfile, deps)")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_system_api.py", test_names)
    return run_command(cmd, "System API tests", verbose=verbose)


def api_instance_config_legal(verbose: bool = False, test_names: list = None) -> bool:
    """Test the legal block of GET /system/instance (A9, F09): in-process, the OpenAPI document, one live read."""
    print_section("Instance Configuration: Legal Links (A9)")
    print_info("Testing GET /api/v1/system/instance legal, LegalInstanceConfig, the OpenAPI document")
    print_info("In-process on private databases; one anonymous read on the lane's server, which sets neither variable")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_instance_config_legal_api.py", test_names)
    return run_command(cmd, "Instance configuration legal tests", verbose=verbose)


def api_system_wake(verbose: bool = False, test_names: list = None) -> bool:
    """Test the scheduled wake-up (POST /system/wake-sync) and its token, in an app of the test (no server reached)."""
    print_section("System API: the scheduled wake-up")
    print_info("Testing: LIBREFOLIO_WAKE_TOKEN(_FILE) → 404 off, 503 unusable, 401 without it; with it, one run at a time (409), a streamed 200 (spaces, then the run's report), a run left to end when its client goes (in-process app, run_due_jobs replaced)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_system_wake.py", test_names)
    return run_command(cmd, "System API wake-up tests", verbose=verbose)


def api_system_price_refresh(verbose: bool = False, test_names: list = None) -> bool:
    """Test «Aggiornamento prezzi…» (GET /system/price-refresh): 401 and a valid answer on the lane, the chosen states in-process (lot Z5)."""
    print_section("System API: the price refresh status")
    print_info(
        "Testing: GET /system/price-refresh → 401 without a session; any signed-in user 200 with state, reason, job, since, last_finished_at, last_refreshed; idle, starting, running, idle after a refreshed catch-up (in-process app, PRICE_REFRESH driven by the test); PriceRefreshResponse; OpenAPI"
    )
    print_info("Tests: PRAPI-001..008")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_system_price_refresh.py", test_names)
    return run_command(cmd, "System API price refresh tests", verbose=verbose)


def api_instance_block(verbose: bool = False, test_names: list = None) -> bool:
    """Test the instance block (workstream H, CP6): refuse_when_blocked, ALLOWED_WHEN_BLOCKED, GET /system/block."""
    print_section("Instance Block Tests")
    print_info("Testing: api/v1/instance_block.py and GET /system/block, blocked in process only (never the lane's backend)")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_instance_block.py", test_names)
    return run_command(cmd, "Instance block tests", verbose=verbose)


def api_http_compression(verbose: bool = False, test_names: list = None) -> bool:
    """Test HTTP compression (GZipMiddleware) on the live backend."""
    print_section("HTTP Compression Tests")
    print_info("Testing: GZipMiddleware in main.py on API JSON, SvelteKit chunks, SPA fallback, PNG, SSE")
    print_info("Tests: gzip + Vary, small bodies untouched, immutable Cache-Control/ETag (304), Range (206), PNG/SSE never encoded")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_http_compression_api.py", test_names)
    return run_command(cmd, "HTTP compression tests", verbose=verbose)


def api_backup(verbose: bool = False, test_names: list = None) -> bool:
    """Test backup API."""
    print_section("Backup API Tests")
    print_info("Testing: instance backup jobs (start, poll, download, delete; admin only) and the /backup route order")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_backup_api.py", test_names)
    return run_command(cmd, "Backup API tests", verbose=verbose)


def api_backup_instance_errors(verbose: bool = False, test_names: list = None) -> bool:
    """Test what POST /backup/instance answers when the run cannot start, in an app of the test (no server reached)."""
    print_section("Backup API: start errors")
    print_info("Testing: POST /backup/instance → backup_folder_unusable, backup_failed, backup_busy (in-process app, jobs.start_backup replaced)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_backup_instance_errors.py", test_names)
    return run_command(cmd, "Backup API start error tests", verbose=verbose)


def api_backup_panel(verbose: bool = False, test_names: list = None) -> bool:
    """Test the hosting panel's backup routes (/backup/panel/jobs) and their token, in an app of the test (no server reached)."""
    print_section("Backup API: the hosting panel's token")
    print_info("Testing: LIBREFOLIO_BACKUP_DOWNLOAD_TOKEN(_FILE) → 404 off, 503 unusable (short, not visible ASCII), 401 without it; with it, the panel's own jobs only (in-process app, jobs replaced)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_backup_panel.py", test_names)
    return run_command(cmd, "Backup API panel token tests", verbose=verbose)


def api_backup_list(verbose: bool = False, test_names: list = None) -> bool:
    """Test the list of the kept instance backups (GET /backup/instance/jobs) and the unchanged hosting panel routes, in an app of the test."""
    print_section("Backup API: the list of kept backups")
    print_info(
        "Testing: GET /backup/instance/jobs (admins only, origin, SHA-256, encrypted/sealed, newest first, never a running or failed job), the move of a finished backup into backups/<kept name>/, the id after the move, the panel routes unchanged, OpenAPI InstanceBackupList/InstanceBackupEntry"
    )
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_backup_list_api.py", test_names)
    return run_command(cmd, "Backup API list tests", verbose=verbose)


def api_backup_storage(verbose: bool = False, test_names: list = None) -> bool:
    """Test the storage bar's numbers (GET /backup/instance/storage) and the unchanged panel routes and status, in an app of the test."""
    print_section("Backup API: the storage")
    print_info(
        "Testing: GET /backup/instance/storage (admins only, the eleven fields, the parts of the planted files, the limit from the row and the variable, a failing measure is never a 500, a plain def outside the blocked-instance lists, OpenAPI InstanceStorage), no new panel route, GET /panel/status unchanged"
    )
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_backup_storage_api.py", test_names)
    return run_command(cmd, "Backup API storage tests", verbose=verbose)


def api_backup_cleanup_settings(verbose: bool = False, test_names: list = None) -> bool:
    """Test the two global settings of the backups' cleanup through GET /settings/global and PATCH /settings/global/bulk, on the lane's server."""
    print_section("Backup API: the cleanup settings")
    print_info("Testing: backup_cleanup_max_mb and backup_cleanup_max_days exist (int, 0 = off on a self-hosted lane), accepted 0..1048576 and 0..3650 to their edges, 422 naming the key past them, all or nothing; the original values restored")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_backup_cleanup_settings_api.py", test_names)
    return run_command(cmd, "Backup API cleanup settings tests", verbose=verbose)


def api_storage_limit(verbose: bool = False, test_names: list = None) -> bool:
    """Test the space limit applied (lot C8): uploads, broker reports and a backup by hand refused past it, on the lane's server."""
    print_section("API: the space limit")
    print_info("Testing: POST /uploads, POST /brokers/import/upload and POST /backup/instance answer 507 storage_limit_exceeded with the numbers past the limit; accepted with none; a broker is still created; the original limit put back")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_storage_limit_api.py", test_names)
    return run_command(cmd, "Storage limit API tests", verbose=verbose)


def api_backup_restore(verbose: bool = False, test_names: list = None) -> bool:
    """Test the check of a backup archive before a restore (/backup/restore), in an app of the test (no server reached)."""
    print_section("Backup API: the restore check")
    print_info("Testing: PUT /backup/restore/upload (limit, space, links), POST/GET/DELETE /backup/restore/stage (report, refusals, one at a time, interrupted, prune) on real archives under tmp_path")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_backup_restore.py", test_names)
    return run_command(cmd, "Backup API restore check tests", verbose=verbose)


def api_backup_restore_apply(verbose: bool = False, test_names: list = None) -> bool:
    """Test the confirmed restore through the API (/backup/restore, lot B3), in an app of the test (no server reached)."""
    print_section("Backup API: the restore confirmed")
    print_info("Testing: POST /backup/restore/stage/{id}/confirm, GET /backup/restore/status, DELETE /backup/restore/pending, POST /backup/restore/restart (the signal recorded, never sent); the copy of an active restore kept by DELETE /stage and prune")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_backup_restore_apply.py", test_names)
    return run_command(cmd, "Backup API restore confirmation tests", verbose=verbose)


def api_backup_secure(verbose: bool = False, test_names: list = None) -> bool:
    """Test the secure backup through the API (lot B4): a password at the creation, the options, and the check of an envelope."""
    print_section("Backup API: the secure backup")
    print_info("Testing: POST /backup/instance with a password, GET /backup/instance/options, PUT /backup/restore/upload (kind), POST /backup/restore/stage with a password; no echo of a password")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_backup_secure_api.py", test_names)
    return run_command(cmd, "Backup API secure backup tests", verbose=verbose)


def api_no_echo_route(verbose: bool = False, test_names: list = None) -> bool:
    """Test the route class whose 422 never repeats the body, shared by the routes that receive a secret."""
    print_section("API: 422 without echo")
    print_info("Testing: backend/app/api/no_echo.py (NoInputEchoRoute), on an app of the test; the routers that use it")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_no_echo_route.py", test_names)
    return run_command(cmd, "422 without echo tests", verbose=verbose)


def api_transactions(verbose: bool = False, test_names: list = None) -> bool:
    """Run Transactions API endpoint tests."""
    print_section("Transactions API Endpoint Tests")
    print_info("Testing REST API endpoints for transaction management")
    print_info("Tests: POST /transactions (bulk create), GET /transactions (query)")
    print_info("Tests: GET /transactions/{id}, PATCH /transactions, DELETE /transactions")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_transactions_api.py", test_names)
    return run_command(cmd, "Transactions API tests", verbose=verbose)


def api_transactions_validate(verbose: bool = False, test_names: list = None) -> bool:
    """Run POST /transactions/validate dry-run tests."""
    print_section("Transactions Validate (C.1) API Tests")
    print_info("Testing POST /transactions/validate — dry-run mixed batch")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_transactions_validate.py", test_names)
    return run_command(cmd, "Transactions validate tests", verbose=verbose)


def api_tx_balance_walk(verbose: bool = False, test_names: list = None) -> bool:
    """Run transaction balance walk tests (same-day, cascade, end-of-day)."""
    print_section("Transaction Balance Walk Tests")
    print_info("Testing end-of-day balance validation, same-day ordering, cascading edits/deletes")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_tx_balance_walk.py", test_names)
    return run_command(cmd, "Balance walk tests", verbose=verbose)


def api_broker_overdraft_off_refused(verbose: bool = False, test_names: list = None) -> bool:
    """Run the broker overdraft-flag-off tests (PATCH refused over a negative cash, flag not stored)."""
    print_section("Broker Overdraft Off Refused Tests")
    print_info("Testing PATCH /brokers/{id} allow_cash_overdraft=false over a negative cash: refused, stored flag unchanged")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_broker_overdraft_off_refused.py", test_names)
    return run_command(cmd, "Broker overdraft off refused tests", verbose=verbose)


def api_batch_split_promote(verbose: bool = False, test_names: list = None) -> bool:
    """Run batch split, promote, and promote-suggest pipeline tests."""
    print_section("Batch Split/Promote Pipeline Tests")
    print_info("Testing splits[] and promotes[] in unified batch")
    print_info("Tests: Split TRANSFER/CASH_TRANSFER, Promote saved+saved/new+new/saved+new")
    print_info("Tests: POST /transactions/promote-suggest bulk candidate search")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_transactions_batch_split_promote.py", test_names)
    return run_command(cmd, "Batch split/promote tests", verbose=verbose)


def api_transactions_charges(verbose: bool = False, test_names: list = None) -> bool:
    """Run the linked charges API tests (project 66, lot R3)."""
    print_section("Linked Charges API Tests")
    print_info("Testing: ref / parent_ref / parent_transaction_id on creates, parent_transaction_id and charges_count on reads")
    print_info("Tests: the parent_ids and without_parent filters, /validate writes nothing, a parent of another user is not found, charge_role in /transactions/types")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_transactions_charges_api.py", test_names)
    return run_command(cmd, "Linked charges API tests", verbose=verbose)


def api_transactions_clear_notes(verbose: bool = False, test_names: list = None) -> bool:
    """Run the tests of a note and tags emptied by an update (1.5, FM-14)."""
    print_section("Transaction Clear Notes API Tests")
    print_info("Testing POST /transactions/commit updates with description null and tags [], read back with GET /transactions")
    print_info("Tests: null and [] clear, a missing key does not; a pair is emptied on both rows or not at all")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_transactions_clear_notes_api.py", test_names)
    return run_command(cmd, "Transaction clear notes API tests", verbose=verbose)


def api_transactions_wac_inline(verbose: bool = False, test_names: list = None) -> bool:
    """Run WAC inline validate/commit tests (P16-P28)."""
    print_section("WAC Inline Validate/Commit Tests")
    print_info("Testing cost_basis_mode='auto'/'auto-detail' in /validate and /commit")
    print_info("Tests: P16-P28 (TRANSFER auto, ADJUSTMENT auto, source detection, intra-batch)")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_wac_inline.py", test_names)
    return run_command(cmd, "WAC inline tests", verbose=verbose)


def api_assets_patch_fields(verbose: bool = False, test_names: list = None) -> bool:
    """Run asset PATCH fields tests."""
    print_section("Assets Patch Fields Tests")
    print_info("Testing PATCH /assets field-level updates, all or nothing batches, assetNameTaken")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_assets_patch_fields.py", test_names)
    return run_command(cmd, "Assets patch fields tests", verbose=verbose)


def api_assets_enrichers(verbose: bool = False, test_names: list = None) -> bool:
    """Run the enrichers and profile of an asset through the asset routes (project 68, lot B3)."""
    print_section("Assets Enrichers (project 68 B3) API Tests")
    print_info("Testing GET /assets/enrichers; enrichers and profile on POST/PATCH /assets and POST /assets/validate; enrichers on GET /assets")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_assets_enrichers.py", test_names)
    return run_command(cmd, "Assets enrichers tests", verbose=verbose)


def api_assets_profile_read(verbose: bool = False, test_names: list = None) -> bool:
    """Run reading the profile from the enrichers through the routes (project 68, lots B5a and B5b)."""
    print_section("Assets Profile Read (project 68 B5a) API Tests")
    print_info("Testing POST /assets/profile/ask and POST /assets/profile/refresh with mockenrich")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_assets_profile_read.py", test_names)
    return run_command(cmd, "Assets profile read tests", verbose=verbose)


def api_assets_profile(verbose: bool = False, test_names: list = None) -> bool:
    """Run reading and forgetting the asset profile through the routes (project 68, lot D1)."""
    print_section("Assets Profile (project 68 D1) API Tests")
    print_info("Testing GET /assets/profile/catalogue, POST /assets/profile/query and DELETE /assets/profile")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_assets_profile.py", test_names)
    return run_command(cmd, "Assets profile tests", verbose=verbose)


def api_assets_coupons(verbose: bool = False, test_names: list = None) -> bool:
    """Run the coupon calendar of a list of assets through the route (PF-C2)."""
    print_section("Assets Coupons (PF-C2) API Tests")
    print_info("Testing POST /assets/coupons/query")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_assets_coupons.py", test_names)
    return run_command(cmd, "Assets coupons tests", verbose=verbose)


def api_assets_validate(verbose: bool = False, test_names: list = None) -> bool:
    """Run POST /assets/validate (dry run of the asset PATCH) tests."""
    print_section("Assets Validate (lane 65 B4) API Tests")
    print_info("Testing POST /assets/validate: never writes, a currency change keeps prices and events, same issues and warnings as PATCH")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_assets_validate.py", test_names)
    return run_command(cmd, "Assets validate tests", verbose=verbose)


def api_ohlc_sentinel(verbose: bool = False, test_names: list = None) -> bool:
    """Run OHLC sentinel semantics tests."""
    print_section("OHLC Sentinel (F.4) API Tests")
    print_info("Testing F.4 merge rules on POST /assets/prices: None/'clear'/value (N92: -1 is a negative number, refused)")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_ohlc_sentinel.py", test_names)
    return run_command(cmd, "OHLC sentinel tests", verbose=verbose)


def api_current_price_persistence(verbose: bool = False, test_names: list = None) -> bool:
    """Run /assets/prices/current side-effect persistence tests."""
    print_section("Current Price Persistence (F.2/F.3) API Tests")
    print_info("Testing side-effect: /current endpoint upserts today's OHLC via mockprov")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_current_price_persistence.py", test_names)
    return run_command(cmd, "Current price persistence tests", verbose=verbose)


def api_prices_currency_coherence(verbose: bool = False, test_names: list = None) -> bool:
    """Run currency-mismatch hard-reject tests."""
    print_section("Prices Currency Coherence (I.2) API Tests")
    print_info("Testing the hard reject on FAPricePoint.currency != asset.currency: 422 price_currency_mismatch, the whole upload (X-R71)")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_prices_currency_coherence.py", test_names)
    return run_command(cmd, "Prices currency coherence tests", verbose=verbose)


def api_asset_currency_change(verbose: bool = False, test_names: list = None) -> bool:
    """Run asset currency-change flow tests."""
    print_section("Asset Currency Change (N68) API Tests")
    print_info("Testing PATCH /assets currency change: never blocked, prices + non-split events removed, SPLITs and their transactions kept, mixed batch with a missing asset saves nothing")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_asset_currency_change.py", test_names)
    return run_command(cmd, "Asset currency change tests", verbose=verbose)


def api_asset_prices_export(verbose: bool = False, test_names: list = None) -> bool:
    """Run asset prices export + CSV round-trip tests."""
    print_section("Asset Prices Export + CSV Round-Trip (I.4 + I-bis #5) API Tests")
    print_info("Testing GET /backup/asset/{id}/prices (CSV/JSON) + round-trip re-import")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_asset_prices_export.py", test_names)
    return run_command(cmd, "Asset prices export tests", verbose=verbose)


def api_prices_sync_delta(verbose: bool = False, test_names: list = None) -> bool:
    """Run sync delta payload tests."""
    print_section("Prices Sync Delta (I-bis #24) API Tests")
    print_info("Testing FARefreshResult.changed_points: populated/None/cap/idempotent")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_prices_sync_delta.py", test_names)
    return run_command(cmd, "Prices sync delta tests", verbose=verbose)


def api_market_data_wipe(verbose: bool = False, test_names: list = None) -> bool:
    """Run market-data wipe endpoint tests."""
    print_section("Market-Data Wipe (R3-3) API Tests")
    print_info("Testing GET /assets/{id}/market-data/summary + the currency PATCH wipe (N68: SPLITs survive, splits_kept)")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_market_data_wipe.py", test_names)
    return run_command(cmd, "Market-data wipe tests", verbose=verbose)


def api_event_reconciliation(verbose: bool = False, test_names: list = None) -> bool:
    """Run GET /transactions/event-reconciliation tests (N68)."""
    print_section("Event Reconciliation (N68) API Tests")
    print_info("Testing GET /transactions/event-reconciliation: unique/none/several candidates, roles, filters, order, read-only, link flow")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_event_reconciliation_api.py", test_names)
    return run_command(cmd, "Event reconciliation tests", verbose=verbose)


def api_event_value_basis(verbose: bool = False, test_names: list = None) -> bool:
    """Run POST /transactions/event-value-basis tests (PF-E1)."""
    print_section("Event Value Basis (PF-E1) API Tests")
    print_info("Testing POST /transactions/event-value-basis and the held_quantity/quote_base_quantity of the reconciliation rows")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_event_value_basis_api.py", test_names)
    return run_command(cmd, "Event value basis tests", verbose=verbose)


def api_backup_export_extras(verbose: bool = False, test_names: list = None) -> bool:
    """Run backup export tests for events + fx_rates endpoints."""
    print_section("Backup Export Extras (events + FX) API Tests")
    print_info("Testing GET /backup/asset/{id}/events and /backup/fx/{base}/{quote}/rates")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_backup_export_extras.py", test_names)
    return run_command(cmd, "Backup export extras tests", verbose=verbose)


def api_my_data(verbose: bool = False, test_names: list = None) -> bool:
    """Run the API tests of «Download my data»: GET /my-data/export and /my-data/export/status, in-process."""
    print_section("My Data API Tests")
    print_info("Testing GET /my-data/export and /my-data/export/status on a private SQLite; the lane's backend is never called")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_my_data_api.py", test_names)
    return run_command(cmd, "My data API tests", verbose=verbose)


def api_uploads_serve_file(verbose: bool = False, test_names: list = None) -> bool:
    """Run /uploads/file/{id} preview / download / MIME branch tests."""
    print_section("Uploads Serve-File API Tests (G-batch7)")
    print_info("Testing GET /uploads/file/{id}: plain, text+image preview, download flag")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_uploads_serve_file.py", test_names)
    return run_command(cmd, "Uploads serve-file tests", verbose=verbose)


def api_uploads_file_disposition(verbose: bool = False, test_names: list = None) -> bool:
    """Run /uploads/file/{id} inline-vs-attachment disposition tests (H6-2)."""
    print_section("Uploads File Disposition API Tests (H6-2)")
    print_info("Testing GET /uploads/file/{id}: inline for safe types, attachment otherwise, nosniff, download flag")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_uploads_file_disposition.py", test_names)
    return run_command(cmd, "Uploads file disposition tests", verbose=verbose)


def api_brokers(verbose: bool = False, test_names: list = None) -> bool:
    """Run Brokers API endpoint tests."""
    print_section("Brokers API Endpoint Tests")
    print_info("Testing REST API endpoints for broker management")
    print_info("Tests: POST /brokers (create), GET /brokers (list)")
    print_info("Tests: GET /brokers/{id}, PATCH /brokers, DELETE /brokers")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_brokers_api.py", test_names)
    return run_command(cmd, "Brokers API tests", verbose=verbose)


def api_brim(verbose: bool = False, test_names: list = None) -> bool:
    """Run BRIM API endpoint tests."""
    print_section("BRIM API Endpoint Tests")
    print_info("Testing REST API endpoints for broker report import")
    print_info("Tests: POST /import/upload, GET /import/files, POST /import/files/{id}/parse")
    print_info("Tests: File storage, parse response, duplicate detection, E2E import flow")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_brim_api.py", test_names)
    return run_command(cmd, "BRIM API tests", verbose=verbose)


def api_brim_scalable(verbose: bool = False, test_names: list = None) -> bool:
    """Run the Scalable Capital BRIM API flow tests."""
    print_section("BRIM Scalable API Tests")
    print_info("Testing the Scalable Capital plugins end to end: broker account and overnight account")
    print_info("Tests: upload, parse, commit, promote-suggest, promote, re-import as duplicates, one-broker cash")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_brim_scalable_api.py", test_names)
    return run_command(cmd, "BRIM Scalable API tests", verbose=verbose)


def api_brim_date_order(verbose: bool = False, test_names: list = None) -> bool:
    """Run the generic CSV date_order API flow tests."""
    print_section("BRIM Date Order API Tests")
    print_info("Testing the user's own date_order end to end: plugin settings catalogue, parse, parse_is_stale")
    print_info("Tests: the card is offered, a file parsed over the defaults is current, a changed value makes it stale until parsed again, no fingerprint served")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_brim_date_order_api.py", test_names)
    return run_command(cmd, "BRIM date order API tests", verbose=verbose)


def search2prices_test(verbose: bool = False, test_names: list = None) -> bool:
    """Run E2E API tests: Search → Create → Assign → Metadata → Prices."""
    print_section("E2E API Test search-to-prices")
    print_info("Testing complete end-to-end flow via API")
    print_info("Tests: Search → Create Asset → Assign Provider → Refresh Metadata → Refresh Prices")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_e2e/test_search_to_prices.py", test_names)
    return run_command(cmd, "E2E API tests", verbose=verbose)


def api_auth(verbose: bool = False, test_names: list = None) -> bool:
    """Run Authentication API endpoint tests."""
    print_section("Authentication API Tests")
    print_info("Testing REST API endpoints for authentication")
    print_info("Tests: POST /auth/register, POST /auth/login, POST /auth/logout, GET /auth/me")
    print_info("Tests: Session cookies, password validation, duplicate detection")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_auth_api.py", test_names)
    return run_command(cmd, "Auth API tests", verbose=verbose)


def api_admin_setup(verbose: bool = False, test_names: list = None) -> bool:
    """Run the API tests of the initial administrator's setup link (F02): POST /auth/setup, tokens/inspect admin_setup."""
    print_section("Initial Administrator Setup API Tests")
    print_info("Testing POST /auth/setup and POST /auth/tokens/inspect with purpose admin_setup")
    print_info("In-process on private databases for every case with a waiting administrator; on the lane's server only refusals that write nothing")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_admin_setup_api.py", test_names)
    return run_command(cmd, "Initial administrator setup API tests", verbose=verbose)


def api_validation_errors(verbose: bool = False, test_names: list = None) -> bool:
    """Run the API tests of the 422 without the request's input (A-35): no password or token ever comes back."""
    print_section("Validation Errors API Tests")
    print_info("Testing that a 422 drops the input of every error, on the routes that carry a password or a token")
    print_info("In-process on a small app for the handler; on the lane's server only refusals, and seven accounts of its own")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_validation_errors_api.py", test_names)
    return run_command(cmd, "Validation errors API tests", verbose=verbose)


def api_login_throttle(verbose: bool = False, test_names: list = None) -> bool:
    """Run the API tests of the limit on failed sign-ins (F15) and of GET /security/checks, in-process."""
    print_section("Login Throttle API Tests")
    print_info("Testing the 429 TOO_MANY_ATTEMPTS of sign-in, change of password and change of address, and the Security checks")
    print_info("In-process on private databases, the limit turned on with limiters of its own: never the lane's server")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_login_throttle_api.py", test_names)
    return run_command(cmd, "Login throttle API tests", verbose=verbose)


def api_username_rules(verbose: bool = False, test_names: list = None) -> bool:
    """Run the API tests of A-21a, in-process: the @ in new usernames, addresses that are usernames, the sign-in's lookup."""
    print_section("Username Rules API Tests")
    print_info("Testing POST /auth/register, PUT /auth/profile and POST /auth/login under the rules of A-21a, workstream E's scenes")
    print_info("In-process on private databases with legacy accounts written as rows: never the lane's server")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_username_rules_api.py", test_names)
    return run_command(cmd, "Username rules API tests", verbose=verbose)


def api_whats_new(verbose: bool = False, test_names: list = None) -> bool:
    """Run the API tests of C-54, in-process: user.whats_new in the answers, POST /auth/whats-new/seen."""
    print_section("What's New API Tests")
    print_info("Testing user.whats_new in the answers of POST /auth/register, POST /auth/login, GET /auth/me and POST /auth/setup, and POST /auth/whats-new/seen")
    print_info("In-process on private databases, the running version patched, accounts written as rows: never the lane's server")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_whats_new_api.py", test_names)
    return run_command(cmd, "What's new API tests", verbose=verbose)


def api_security_checks(verbose: bool = False, test_names: list = None) -> bool:
    """Run the lane's tests of GET /security/checks: administrators only, the login limit off on the lane."""
    print_section("Security Checks API Tests")
    print_info("Testing GET /api/v1/security/checks on the lane's server: 200 admin, 403 member, 401 anonymous")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_security_checks_api.py", test_names)
    return run_command(cmd, "Security checks API tests", verbose=verbose)


def api_registration(verbose: bool = False, test_names: list = None) -> bool:
    """Run the registration API tests: modes, invitations, inspect, password reset, the public accounts block, the locked setting."""
    print_section("Registration API Tests")
    print_info("Testing POST /auth/register (invite_token), POST /auth/tokens/inspect, POST /auth/password-reset, GET /system/instance accounts, PATCH /settings/global/bulk lock")
    print_info("In-process on private databases where a mode, a variable or a limit is needed; on the lane's server only what changes nothing global")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_registration_api.py", test_names)
    return run_command(cmd, "Registration API tests", verbose=verbose)


def api_users_admin(verbose: bool = False, test_names: list = None) -> bool:
    """Run the users admin API tests: invitations, account links, accounts and usage, PATCH with its guards, reset links, sessions, onboarding reset, logs."""
    print_section("Users Admin API Tests")
    print_info("Testing POST /users/invites, GET /users/account-links, DELETE /users/account-links/{id}, GET /users, PATCH /users/{id}, POST /users/{id}/password-reset-link, /sessions/revoke, /onboarding/reset")
    print_info("In-process on private databases where a mode, a variable, a limit or the last administrator is needed; on the lane's server only the case's own accounts and tokens")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_users_admin_api.py", test_names)
    return run_command(cmd, "Users admin API tests", verbose=verbose)


def api_profile(verbose: bool = False, test_names: list = None) -> bool:
    """Run Profile Update API endpoint tests."""
    print_section("Profile Update API Tests")
    print_info("Testing REST API endpoints for profile updates")
    print_info("Tests: PUT /auth/profile")
    print_info("Tests: Username update, email update, validation, uniqueness")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_profile_api.py", test_names)
    return run_command(cmd, "Profile API tests", verbose=verbose)


def api_settings(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run settings API tests."""
    print_section("Settings API Tests")
    print_info("Testing REST API endpoints for user and global settings")
    print_info("Tests: GET/PUT /settings/user, GET/PUT /settings/global")
    print_info("Tests: Admin permissions, setting validation")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_settings_api.py", test_names)
    return run_command(cmd, "Settings API tests", verbose=verbose)


def api_settings_currency_strict(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run the E-19a settings currency tests: a user's base_currency strict, the 422 naming the code it stands for."""
    print_section("Settings Currency Strict API Tests (E-19a)")
    print_info("Tests: PUT /settings/user and the welcome flow refuse a non-ISO base_currency; an E-18 route's 422 names the ISO code")
    print_info("Note: Server will be automatically started and stopped by test")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_settings_currency_strict_api.py", test_names)
    return run_command(cmd, "Settings currency strict API tests", verbose=verbose)


def api_plugin_settings(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run the plugin settings API tests: catalogue, all-or-nothing writes, write-only secrets, isolation, delivery."""
    print_section("Plugin Settings API Tests")
    print_info("Testing GET /settings/plugins and PATCH /settings/plugins/bulk with the test double mockprov (MOCKFX read-only)")
    print_info("Tests: catalogue and roles, write-only secrets, 422 with every item, no input echo, isolation, delivery to the plugin, CASCADE and SET NULL, G2: the shared group mock (entry, used_by, write, echo)")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_plugin_settings_api.py", test_names)
    return run_command(cmd, "Plugin settings API tests", verbose=verbose)


def api_cache_admin(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run cache admin API tests."""
    print_section("Cache Admin API Tests")
    print_info("Testing REST API endpoints for cache administration")
    print_info("Tests: GET /settings/cache/status, POST /settings/cache/clear-all, POST /settings/cache/clear/{name}")
    print_info("Tests: CAPI-001..008 — auth levels, admin-only clears, functional clear verification")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_cache_admin_api.py", test_names)
    return run_command(cmd, "Cache Admin API tests", verbose=verbose)


def api_scheduler(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run scheduler API tests."""
    print_section("Scheduler API Tests")
    print_info("Testing REST API endpoints for scheduler state and log")
    print_info("Tests: GET /settings/scheduler/state, GET /settings/scheduler/log")
    print_info("Tests: SAPI-001..014 — admin-only access, structure, since filter, lot Z7b's deferred/retry/backoff fields")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_scheduler_api.py", test_names)
    return run_command(cmd, "Scheduler API tests", verbose=verbose)


def api_uploads(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run uploads API tests."""
    print_section("Uploads API Tests")
    print_info("Testing REST API endpoints for file uploads")
    print_info("Tests: POST /uploads, GET /uploads, DELETE /uploads/{id}")
    print_info("Tests: Download, plugin static assets")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_uploads_api.py", test_names)
    return run_command(cmd, "Uploads API tests", verbose=verbose)


def api_broker_access(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run broker access API tests."""
    print_section("Broker Access API Tests")
    print_info("Testing REST API endpoints for broker access management")
    print_info("Tests: GET/POST/PATCH/DELETE /brokers/{id}/access")
    print_info("Tests: Role hierarchy (OWNER > EDITOR > VIEWER)")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_broker_access_api.py", test_names)
    return run_command(cmd, "Broker Access API tests", verbose=verbose)


def api_account_deletion(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run account deletion API tests: the last-owner rule applied to every broker of the account."""
    print_section("Account Deletion API Tests")
    print_info("Testing DELETE /auth/users/me: brokers solely owned go with their transactions and files")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_account_deletion_api.py", test_names)
    return run_command(cmd, "Account deletion API tests", verbose=verbose)


def api_session_revocation(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run session revocation API tests: a password change ends every other session of the account."""
    print_section("Session Revocation API Tests")
    print_info("Testing POST /auth/change-password: session version +1, the device that changed it gets a new cookie")
    print_info("Tests: other devices and the old cookie refused, other accounts untouched, refusals end nothing")
    print_info("A-27: a password change or a real address change kills the account's live reset links; capitals only and refusals keep them")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_session_revocation_api.py", test_names)
    return run_command(cmd, "Session revocation API tests", verbose=verbose)


def api_address_probe(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run the address probe API tests: the administrator's nonce and the public, cross-origin check (A6a, D-A3)."""
    print_section("Address Probe API Tests")
    print_info("Testing POST /users/address-probe (admin) and GET /auth/address-probe (public): {nonce, expires_at}, exactly {match}")
    print_info("Tests: Access-Control-Allow-Origin * through the CORSMiddleware, Cache-Control no-store, forged/expired/foreign nonces false, cookies ignored, another instance in process")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_address_probe_api.py", test_names)
    return run_command(cmd, "Address probe API tests", verbose=verbose)


def api_icons(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run the served icons API tests: GET /icons/{token} on the lane's server, in test mode (PV-I2)."""
    print_section("Icons API Tests")
    print_info("Testing GET /api/v1/icons/{token}: 401 without a session, a generated PNG for a signed address, 404 for .invalid and for a forged token, never a 302")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_icons_api.py", test_names)
    return run_command(cmd, "Icons API tests", verbose=verbose)


def api_address_probe_image(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run the address probe image tests: GET /auth/address-probe.png, 1x1 for this instance's nonce, 2x1 otherwise (H-55 v2)."""
    print_section("Address Probe Image API Tests")
    print_info("Testing GET /auth/address-probe.png (public): a PNG, 1x1 or 2x1, no-store, no session; its own module; outside the blocked list")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_address_probe_image.py", test_names)
    return run_command(cmd, "Address probe image API tests", verbose=verbose)


def api_api_docs(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run the API documentation tests: our Swagger UI and ReDoc pages, pinned with SRI, off without the debug flag (H-55 R5)."""
    print_section("API Docs Tests")
    print_info("Testing /api/v1/docs, /api/v1/redoc and their start scripts; LIBREFOLIO_API_DOCS and test mode; main.py's wiring")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_api_docs.py", test_names)
    return run_command(cmd, "API docs tests", verbose=verbose)


def api_hosting_panel_routes(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run the hosting panel's route tests: the six routes under the single tag Hosting panel, their bearer schemes and documented answers (H-61)."""
    print_section("Hosting Panel Routes")
    print_info("Testing: the real app's route table and OpenAPI document: tag, endpoints, operation ids, BackupPanelToken/WakeToken/PanelStatusToken, 401/404/429/503")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_hosting_panel_routes.py", test_names)
    return run_command(cmd, "Hosting panel route tests", verbose=verbose)


def api_panel_restore(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run the hosting panel's restore route tests: /backup/panel/restore/* (H-62, contract L3 §5)."""
    print_section("Hosting Panel Restore API")
    print_info("Testing: the scope backup:restore (ticket only), the order of the refusals (credential, block, mode), upload, check, the panel's report (R1), confirm, restart, status, cancel, no echo; Needs B (Q1, Q2, Q4) apart")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_panel_restore_api.py", test_names)
    return run_command(cmd, "Hosting panel restore API tests", verbose=verbose)


def api_backup_users_limit(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Test a backup with more active accounts than LIBREFOLIO_MAX_USERS through the API: the report warns, the confirmation never refuses (lot B5-1k2)."""
    print_section("Backup API: users limit")
    print_info("Testing: GET /backup/restore/stage/{id} (users_active, users_limit, users_over_limit, the warning), POST .../confirm (202, body unchanged), the hosting panel's view (the warning, no numbers), OpenAPI")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_backup_users_limit_api.py", test_names)
    return run_command(cmd, "Backup API users limit tests", verbose=verbose)


def api_backup_users_limit_panel(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Test the hosting panel's side of a backup with more active accounts than LIBREFOLIO_MAX_USERS (lot B5-1k2)."""
    print_section("Backup API: users limit, hosting panel")
    print_info("Testing: the panel's stage report carries the warning users_over_limit and no number, its confirmation is accepted (panel_restore.py, H's, untouched)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_backup_users_limit_panel_api.py", test_names)
    return run_command(cmd, "Backup API users limit panel tests", verbose=verbose)


def api_backup_owner_channels(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run the tests of the owner of a restore confirmed by the hosting panel or from the command line (B5-1j)."""
    print_section("Restore Owner, Panel and Command Line API")
    print_info(
        "Testing: the panel's confirmation on a managed instance picks the account holding the owner's address (nobody found: 202, outcome none), 409 owner_conflict with advice, 409 restore_stage_outdated, self-hosted unchanged; the real restore guard for a restore of the command line or panel (423 owner_assignment while pending, served once recorded, an error keeps refusing, reset allowed)"
    )
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_backup_owner_channels_api.py", test_names)
    return run_command(cmd, "Restore owner, panel and command line API tests", verbose=verbose)


def api_backup_owner_kept(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run the tests of the hosting panel's confirmation that keeps the owner's password and sessions (B5-1l)."""
    print_section("Restore Owner Kept, Hosting Panel API")
    print_info(
        "Testing: the panel's confirmation on a managed instance where the backup marks exactly one account as its instance owner (an active administrator holding LIBREFOLIO_ADMIN_EMAIL): 202 with PanelRestoreStatus unchanged and restore.json recording that account and owner_outcome kept; the panel's status view says nothing of it; a second mark or an unmarked holder is B5-1j's pick without outcome; owner_conflict is still 409 first"
    )
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_backup_owner_kept_api.py", test_names)
    return run_command(cmd, "Restore owner kept, hosting panel API tests", verbose=verbose)


def api_backup_owner_kept_app(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run the tests of the administrators' route next to the restore that keeps the owner (B5-1l): the app never keeps."""
    print_section("Restore Owner Kept, Administrators' API")
    print_info("Testing: the check through the administrators' route counts the one marked account (owner_marks); the same copy confirmed with the owner chosen is 202 with no outcome (never kept) and the status view names nothing of the owner")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_backup_owner_kept_app_api.py", test_names)
    return run_command(cmd, "Restore owner kept, administrators' API tests", verbose=verbose)


def api_backup_owner_password(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run the tests of the owner chosen with their password through the administrators' routes (161-H1), and its limit."""
    print_section("Restore Owner chosen with their password, Administrators' API")
    print_info("Testing: POST /backup/restore/stage/{id}/confirm with owner_password, its refusals, the limit on wrong passwords shared with verify-password, has_password and may_use_password in the report")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_backup_owner_password_api.py", test_names)
    return run_command(cmd, "Restore owner password, administrators' API tests", verbose=verbose)


def api_await_restore_mode(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run the «awaiting restore» mode's API tests: refuse_when_awaiting_restore, its allowed set, ready/instance/wake/panel status (H-62, §6)."""
    print_section("Awaiting Restore Mode API")
    print_info("Testing: 423 instance_awaiting_restore for anyone outside the allowed set (pinned), mode in /system/ready and /system/instance, wake-sync awaiting_restore, both switches and R4, GET /panel/status mode and restore; Needs B (Q3) apart")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_await_restore_mode_api.py", test_names)
    return run_command(cmd, "Awaiting restore mode API tests", verbose=verbose)


def api_restore_interrupted(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run the interrupted restore's API tests: refuse_when_restore_interrupted, its allowed set, instance/wake/panel status (B-33, H)."""
    print_section("Restore Interrupted API")
    print_info(
        "Testing: 423 instance_restore_interrupted for anyone outside the allowed set (the mode's), the third router dependency, restore_interrupted in /system/instance, wake-sync restore_interrupted, GET /panel/status restore unreadable (D7), the panel's backup start 409 backup_restore_interrupted"
    )
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_restore_interrupted_api.py", test_names)
    return run_command(cmd, "Restore interrupted API tests", verbose=verbose)


def api_instance_key_check(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run the instance key check's API tests: the panel's status, its backup start, wake-sync, the Security list, the way back (H5-7, H)."""
    print_section("Instance Key Check API")
    print_info(
        "Testing: GET /panel/status instance_key ok|mismatch (nine keys since H5-8), POST /backup/panel/jobs 409 backup_instance_key_mismatch after the credential, wake-sync instance_key_mismatch, the instance keeps serving, /security/checks platform.instance_key_check, the state read at every request, the way back on real files"
    )
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_instance_key_check_api.py", test_names)
    return run_command(cmd, "Instance key check API tests", verbose=verbose)


def api_restore_owner_guard(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run the owner guard's API tests: 423 while the restored owner has no account, its recheck, the reason in /system/instance (H5-3, H)."""
    print_section("Restore Owner Guard API")
    print_info("Testing: 423 instance_restore_interrupted while the owner has no account (pending or a code), the allowed set, the recheck of a pending state through the dependency, restore_interrupted_reason in /system/instance, the panel's backup 409, wake-sync restore_interrupted")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_restore_owner_guard_api.py", test_names)
    return run_command(cmd, "Restore owner guard API tests", verbose=verbose)


def api_panel_status(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run the hosting panel's status route tests: GET /panel/status (H-61, R1)."""
    print_section("Hosting Panel Status API")
    print_info("Testing: GET /api/v1/panel/status: off 404, its own 401, the four setup states with the expiry of a pending one only, no personal data, a blocked instance, OpenAPI")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_panel_status_api.py", test_names)
    return run_command(cmd, "Hosting panel status API tests", verbose=verbose)


def api_panel_metrics(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run the hosting panel's figures route tests: GET /panel/metrics, a signed ticket of scope metrics only (CL-M1)."""
    print_section("Hosting Panel Metrics API")
    print_info("Testing: GET /api/v1/panel/metrics: off 404 without the panel's keys, no token opens it (panel_metrics_unauthorized), wrong scope, replay, 429 shared limiter, 503, blocked / awaiting restore / interrupted, the one log line, no user activity, a failing measure is a null in a 200")
    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_panel_metrics_api.py", test_names)
    return run_command(cmd, "Hosting panel metrics API tests", verbose=verbose)


def api_broker_multiuser(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run broker multi-user role tests."""
    print_section("Broker Multi-User Role Tests")
    print_info("Testing role-based permissions on broker operations")
    print_info("Tests: OWNER permissions, EDITOR permissions, VIEWER permissions")
    print_info("Tests: User isolation between different users")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_broker_multiuser_api.py", test_names)
    return run_command(cmd, "Broker Multi-User API tests", verbose=verbose)


def api_users_search(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run user search API tests."""
    print_section("User Search & Share Validation API Tests")
    print_info("Testing REST API endpoints for user search")
    print_info("Tests: GET /users/search, share_percentage sum validation")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_users_search.py", test_names)
    return run_command(cmd, "User Search API tests", verbose=verbose)


def api_portfolio(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run portfolio API tests."""
    print_section("Portfolio API Tests")
    print_info("Testing POST /portfolio/report plus GET asset-history and lots endpoints")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_portfolio_api.py", test_names)
    return run_command(cmd, "Portfolio API tests", verbose=verbose)


def api_portfolio_group_by(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run the group_by tests of POST /portfolio/report (project 74, the Dashboard's «Globale» view)."""
    print_section("Portfolio group_by API Tests")
    print_info("Testing POST /portfolio/report group_by=asset: holdings, holding groups, Performance rows and other effects summed over the brokers")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_portfolio_group_by_api.py", test_names)
    return run_command(cmd, "Portfolio group_by API tests", verbose=verbose)


def api_portfolio_allocation(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run the tests of POST /portfolio/allocation (lane 80, the «Allocazione» tab)."""
    print_section("Portfolio Allocation API Tests")
    print_info("Testing POST /portfolio/allocation: validation, the filtered view on the page's engine run, broker scope, ownership share")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_portfolio_allocation_api.py", test_names)
    return run_command(cmd, "Portfolio allocation API tests", verbose=verbose)


def api_lots_wac_history(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run the average-cost (WAC) history tests of the lots analysis."""
    print_section("Lots WAC History API Tests")
    print_info("Testing POST /api/v1/portfolio/lots/analysis BROKER_WAC_HISTORY: average-cost line, split rescale, SPLIT retype")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_lots_wac_history.py", test_names)
    return run_command(cmd, "Lots WAC history API tests", verbose=verbose)


def api_email(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run the email API tests: GET /email/status, POST /email/test, POST /email/links, POST /email/password-reset and the email part of GET /system/instance, in-process."""
    print_section("Email Administration API Tests")
    print_info("Testing GET /email/status and POST /email/test: admin only, state/checks/budget/links without the SMTP configuration, the test email in the admin's language, 409/429/502/422; GET /system/instance email.available/links")
    print_info("Testing POST /email/links (admin, links from LIBREFOLIO_PUBLIC_URL alone, 409/422/429/502) and POST /email/password-reset (anonymous, the same 202 for everyone, limits per address/identifier/budget, the background work)")
    print_info("In-process: the real auth and email routers and the instance route on a private SQLite, SMTP and public URL variables by monkeypatch, a fake SMTP server on 127.0.0.1; the lane's backend is never called")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_email_api.py", test_names)
    return run_command(cmd, "Email administration API tests", verbose=verbose)


def api_email_verification(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run the email verification API tests: POST /email/verification/confirm and POST /email/verification/resend, in-process."""
    print_section("Email Verification API Tests")
    print_info("Testing POST /email/verification/confirm (anonymous: 200 {username}, 400 TOKEN_INVALID with the token's status, 422) and POST /email/verification/resend (anonymous: 200 {language}, the login's 401/403, 409 without problem, 429 with Retry-After, 502, 422)")
    print_info("In-process: the real auth and email routers on a private SQLite, SMTP and public URL variables by monkeypatch, a fake SMTP server on 127.0.0.1; the lane's backend is never called")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_email_verification_api.py", test_names)
    return run_command(cmd, "Email verification API tests", verbose=verbose)


def api_profile_email_change(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run the API tests of the Profile routes of a verified change of address (project 71), in-process."""
    print_section("Profile Email Change API Tests")
    print_info("Testing PUT /auth/profile (pending with email on: no cookie, nothing changed; applied without links), DELETE /auth/profile/email-change, POST /auth/profile/email-change/resend, pending_email_change in the answer, /auth/me and the sign-in; 400, 409, 429, 502, 404")
    print_info("In-process: the real auth router on a private SQLite, the confirmation sent to an outbox, the background emails recorded; the lane's backend is never called")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_profile_email_change_api.py", test_names)
    return run_command(cmd, "Profile email change API tests", verbose=verbose)


def api_owner_email_change(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run the API tests of the owner's email-change confirmation: POST /email/email-change/confirm, in-process."""
    print_section("Owner Email Change API Tests")
    print_info(
        "Testing POST /email/email-change/confirm (anonymous: 200 {username}, the address moved and verified, sessions ended, the emails to the old and the new address scheduled (by_host); 400 TOKEN_INVALID with the token's status; revoked when the variable changed again, the address was taken, the profile is not managed or the account is not the owner; 422)"
    )
    print_info("In-process: the real auth and email routers on a private SQLite, profile and variables by monkeypatch; the lane's backend is never called")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_owner_email_change_api.py", test_names)
    return run_command(cmd, "Owner email change API tests", verbose=verbose)


def api_email_verification_hooks(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run the tests of the email-verification hooks in A's routes (lot E5b): register, login, users, settings, in-process."""
    print_section("Email Verification Hooks API Tests")
    print_info("Testing POST /auth/register (verification_required, 409 EMAIL_VERIFICATION_UNAVAILABLE), POST /auth/login (403 EMAIL_NOT_VERIFIED), GET/PATCH /users (holds_place, the limit), PATCH /settings/global/bulk (off → on needs an email with a link)")
    print_info("In-process: the real auth, users, settings and email routers on a private SQLite, SMTP and public URL variables by monkeypatch, a fake SMTP server on 127.0.0.1; the lane's backend is never called")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_email_verification_hooks_api.py", test_names)
    return run_command(cmd, "Email verification hooks API tests", verbose=verbose)


def api_email_change_notice(verbose: bool = False, test_names: list[str] | None = None) -> bool:
    """Run the tests of the email-change notice that A's PUT /auth/profile schedules (lot E4b, on A6e), in-process."""
    print_section("Email Change Notice API Tests")
    print_info("Testing PUT /auth/profile: an accepted email change answers as before (200, a new session cookie), then emails the old address, with nothing of the new address nor the username; nothing without a change of mailbox, on a refused change or with email off (an info line)")
    print_info("In-process: the real auth router on a private SQLite, SMTP variables by monkeypatch, a fake SMTP server on 127.0.0.1; the lane's backend is never called")

    cmd = _build_pytest_cmd("backend/test_scripts/test_api/test_email_change_notice_api.py", test_names)
    return run_command(cmd, "Email change notice API tests", verbose=verbose)


def _api_setup() -> bool:
    """Reseed the fixture data the API units assert against.

    The `services` category recreates the database empty (see services_all →
    db_create), so by the time this category runs in a full suite the fixture
    users seeded by `db populate` are gone. Tests that assert against real
    portfolio data (risk analytics) look up `e2e_test_user` and would fail with
    an opaque NoResultFound.
    """
    print_info("\n⚙️  Populating test database for API tests...")
    if db_populate(verbose=False, force=True):
        print_success("Test database populated\n")
        return True
    print_error("Failed to populate test database")
    print_warning("API tests needing fixture data (risk analytics) will fail")
    return False


#: The users the API units sign in as, seeded by ``db populate`` (``test_user_defs`` in
#: ``backend/test_scripts/test_db/populate_mock_data.py``).
API_FIXTURE_USERS = ("e2e_test_admin", "e2e_test_user")


def _api_fixture_users_missing() -> str | None:
    """Why one ``api`` action must reseed first: the lane's test database lacks a fixture user. None when it has them.

    The category's ``setup_needed`` (H-21, W-B54). It never writes the database file: opened ``mode=ro``, never
    created. On a WAL database SQLite may create the empty ``-wal``/``-shm`` companions, as any reader does; while
    the shared backend runs they exist already. A database that cannot be read counts as one to reseed.
    """
    db = get_test_db_path()
    if not db.is_file():
        return f"no test database at {db}"
    placeholders = ", ".join("?" * len(API_FIXTURE_USERS))
    try:
        with closing(sqlite3.connect(f"{db.as_uri()}?mode=ro", uri=True, timeout=5)) as conn:
            rows = conn.execute(f"SELECT username FROM users WHERE username IN ({placeholders})", API_FIXTURE_USERS).fetchall()
    except sqlite3.OperationalError as exc:
        if "no such table" not in str(exc):
            return f"the test database {db} cannot be read ({exc})"
        rows = []
    except sqlite3.Error as exc:
        return f"the test database {db} cannot be read ({exc})"
    found = {username for (username,) in rows}
    missing = [username for username in API_FIXTURE_USERS if username not in found]
    return f"the test database {db} has no fixture user {', '.join(missing)}" if missing else None


def api_test(verbose: bool = False) -> bool:
    """Run all API tests."""
    if _common.nothing_left_to_run("api"):
        return _common.consolidated_verdict("api")
    _common.run_category_setup("api")

    return _run_test_suite(
        suite_name="API Tests",
        tests=_get_category_tests_for_all("api", verbose),
        verbose=verbose,
        info_msgs=[
            "Testing REST API endpoints",
            "Note: Server will be automatically started/stopped by tests",
        ],
        combine_coverage=True,
        resume=_common._RESUME_MODE,
    )


def e2e_brim(verbose: bool = False, test_names: list = None) -> bool:
    """Run BRIM E2E tests."""
    print_section("E2E Test: BRIM Import Flow")
    print_info("Testing complete broker report import workflow")
    print_info("Tests: Upload → Parse → Asset Mapping → Duplicate Detection → Import")
    print_info("Note: Server will be automatically started and stopped by test")

    cmd = _build_pytest_cmd("backend/test_scripts/test_e2e/test_brim_e2e.py", test_names)
    return run_command(cmd, "BRIM E2E tests", verbose=verbose)


def e2e_planner_engine(verbose: bool = False, test_names: list = None) -> bool:
    """Run the planner engine E2E (lot T0 of project 67): a portfolio built through the API, planned through the Tool."""
    print_section("E2E: Planner Engine From the Portfolio")
    print_info("Testing: brokers, assets, prices, transactions → POST /portfolio/allocation-source → request → POST /tools/compute")
    print_info("Tests: PAC hand plan and in-process equality, the Broker profile issue, Rebalancer T4/T5/no holdings, a saved FX rate read")
    cmd = _build_pytest_cmd("backend/test_scripts/test_e2e/test_planner_engine_e2e.py", test_names)
    return run_command(cmd, "Planner engine E2E tests", verbose=verbose)


def e2e_backup_roundtrip(verbose: bool = False, test_names: list = None) -> bool:
    """Test the founder's acceptance of the instance backup: a populated instance backed up, restored on an empty one."""
    print_section("E2E: Backup and Restore Round Trip")
    print_info("Testing: jobs.run_backup, scripts/backup_cli.py restore --yes, then a start (pending-restore … restore-commit) in a fresh process")
    print_info("Tests: the same totals after the restore; an older backup upgraded; a newer one refused")
    cmd = _build_pytest_cmd("backend/test_scripts/test_e2e/test_backup_roundtrip.py", test_names)
    return run_command(cmd, "Backup round trip E2E tests", verbose=verbose)


def e2e_backup_restore_interrupted(verbose: bool = False, test_names: list = None) -> bool:
    """Test a restore applied in place whose start is killed half way: the safety backup and the way back (CLD-3c)."""
    print_section("E2E: Backup Restore Interrupted (CLD-3c)")
    print_info("Testing: replace.make_safety_backup, replace.replace_folder, replace.restore_from_safety_backup, a start killed with SIGKILL in a fresh process")
    print_info("Tests: committed and no safety backup left; killed after the first folder → rolled back as before; killed while the safety backup is made → untouched, retried")
    cmd = _build_pytest_cmd("backend/test_scripts/test_e2e/test_backup_restore_interrupted.py", test_names)
    return run_command(cmd, "Backup restore interrupted E2E tests", verbose=verbose)


def e2e_backup_restore_restarts(verbose: bool = False, test_names: list = None) -> bool:
    """Test that restore --yes restarts the running server, with one worker and with two, and says how it ended."""
    print_section("E2E: Backup Restore Restarts the Server")
    print_info("Testing: python -m backend.app.launcher on a Unix socket, scripts/backup_cli.py restore --yes in a process of its own")
    print_info("Tests: 1 and 2 workers → restarted in place, committed, exit 0, the archive's data served")
    cmd = _build_pytest_cmd("backend/test_scripts/test_e2e/test_backup_restore_restarts.py", test_names)
    return run_command(cmd, "Backup restore restarts E2E tests", verbose=verbose)


def e2e_backup_roundtrip_l3(verbose: bool = False, test_names: list = None) -> bool:
    """Test the sealed nightly backup restored through the hosting panel: two real servers on Unix sockets (contract L3)."""
    print_section("E2E: Sealed Backup Restored by the Panel (L3)")
    print_info("Testing: POST /backup/panel/jobs sealed (L3-2), sealed.read_sealed/open_password, the panel's restore routes and LIBREFOLIO_AWAIT_RESTORE (H-62)")
    print_info("Tests: sealed backup → awaiting-restore instance → upload, stage, confirm, restart → committed in a new process → out of the mode, same totals")
    cmd = _build_pytest_cmd("backend/test_scripts/test_e2e/test_backup_roundtrip_l3.py", test_names)
    return run_command(cmd, "Backup round trip L3 E2E tests", verbose=verbose)


def e2e_backup_restore_from_kept(verbose: bool = False, test_names: list = None) -> bool:
    """Test a real restore from a backup the server keeps, clear and secure, to the restart and the verified password (C9-B)."""
    print_section("E2E: Restore From a Kept Backup (C9-B)")
    print_info("Testing: POST /backup/restore/upload/from-backup, the check, verify-password and the avatar of the copy, confirm, restart")
    print_info("Tests: clear and secure backups kept → linked, checked, archive kept → verified password → restored → signs in")
    cmd = _build_pytest_cmd("backend/test_scripts/test_e2e/test_backup_restore_from_kept.py", test_names)
    return run_command(cmd, "Backup restore from kept E2E tests", verbose=verbose)


def e2e_backup_roundtrip_owner(verbose: bool = False, test_names: list = None) -> bool:
    """Test a backup restored from the app on a managed instance with the owner's choice: real servers on Unix sockets (B5-1f)."""
    print_section("E2E: Backup Restored on a Managed Instance, the Owner's Choice (B5-1f)")
    print_info("Testing: the restore from the app on LIBREFOLIO_PROFILE=managed across pending-restore, restore-commit, restore-owner, owner-sync")
    print_info("Tests: owner_choice required → restart → owner assigned, link in no log, sent by user owner-link, spent once; at most once; fail closed and recovered; no owner chosen clears the flag")
    cmd = _build_pytest_cmd("backend/test_scripts/test_e2e/test_backup_roundtrip_owner.py", test_names)
    return run_command(cmd, "Backup round trip owner E2E tests", verbose=verbose)


def e2e_backup_roundtrip_over_limit(verbose: bool = False, test_names: list = None) -> bool:
    """Test a backup with more active accounts than LIBREFOLIO_MAX_USERS restored and then met by the over-limit state: real servers on Unix sockets (B5-1k2)."""
    print_section("E2E: Backup With More Accounts Than the Plan Holds (B5-1k2)")
    print_info("Testing: the check's numbers and warning users_over_limit, the confirmation never refused, the restore of every account, then A5-7's over-limit state (423 user_limit_exceeded, GET /users/over-limit, POST /users/over-limit/resolve)")
    print_info("Tests: self-hosted app, managed app (the owner protected), self-hosted command line: nothing is removed, the others are deactivated by the administrator's choice")
    cmd = _build_pytest_cmd("backend/test_scripts/test_e2e/test_backup_roundtrip_over_limit.py", test_names)
    return run_command(cmd, "Backup round trip over-limit E2E tests", verbose=verbose)


def e2e_test(verbose: bool = False) -> bool:
    """Run all E2E tests."""
    if _common.nothing_left_to_run("e2e"):
        return _common.consolidated_verdict("e2e")
    return _run_test_suite(
        suite_name="E2E Tests",
        tests=_get_category_tests_for_all("e2e", verbose),
        verbose=verbose,
        header_msg="LibreFolio E2E Tests with API interaction",
        info_msgs=[
            "Testing E2E workflow using REST API endpoints",
            "Note: Server will be automatically started/stopped by tests",
        ],
        combine_coverage=True,
        resume=_common._RESUME_MODE,
    )


def populate_registry(registry: dict) -> None:
    """Register all API and E2E test entries."""
    # ── API category ──
    api = make_category(
        help_text="REST API endpoint tests (requires test server)",
        description="""
API Endpoint Tests

Tests for REST API endpoints (server auto-started):
  • FX, Assets, Transactions, Brokers, Auth, Settings, Uploads, System, Backup
""",
        setup=_api_setup,
        # One action alone reseeds only when the fixture users are missing (H-21).
        setup_needed=_api_fixture_users_missing,
        # Earned, not assumed: 50 of the 51 units ran concurrently on one shared
        # backend across two full runs with 4 workers — 579 tests, zero reds —
        # before this line was written. They are scoped because each creates its
        # own user and addresses its own rows by id. The two that are not say so
        # below, each with the run that proved it.
        default_isolation="write-scoped",
    )
    add_test(
        api,
        "fx",
        api_fx,
        name="FX API",
        desc="Conversion, providers, pair sources; X-R65 422 date_out_of_range on manual rates; X-R75: POST /fx/providers/routes?replace=true keeps exactly the posted routes of each pair named (the MANUAL item alone leaves the pair manual), a refused replace (400, 422) changes nothing, without replace the upsert as before",
    )
    add_test(api, "fx-compress-errors", api_fx_compress_errors, name="FX Compress Errors", desc="split_fx_issues, group_fx_issues, issue detail text")
    add_test(api, "preview-cache", api_preview_cache, name="Preview Cache", desc="PreviewCache in uploads API")
    # PURE: images in tmp_path, Pillow only; no database, no server, no network.
    add_test(
        api,
        "uploads-resize-image",
        api_uploads_resize_image,
        name="Uploads Resize Image",
        desc="_resize_image of ?img_preview=WxH: the preview is written in the format of the file (PNG, JPEG, MPO as JPEG, WebP, GIF, BMP, TIFF), the box and the aspect kept, a source already inside the box is not resized, a format Pillow cannot write falls back to PNG",
        isolation="pure",
    )
    add_test(api, "fx-unit", api_fx_unit, name="FX API Unit", desc="Direct handler unit tests, no live server")
    add_test(api, "fx-sync", api_fx_sync, name="FX Sync API", desc="FX rate synchronization endpoints")
    # PURE: the handler runs in process with convert_bulk replaced by a double; no database, no server.
    add_test(
        api,
        "fx-convert-sampling",
        api_fx_convert_sampling,
        name="FX Convert Sampling",
        desc="Z-29fx: max_points, resolution and sample_like on POST /fx/currencies/convert: the step from the fill's first day, the bucket results, samples with resolution and sample_bounds, request_index, sample_reference 422s, signals reduced and aligned (O1), the calendar rolling return in the FX domain, the day budget",
        isolation="pure",
    )
    add_test(api, "assets-price", api_assets_price, name="Assets Price API", desc="Bulk upsert, delete, query, sync; X-R65 422 date_out_of_range; X-R71 422 price_currency_mismatch; X-R29 POST /assets/prices/stored-count (stored and manual rows of a range, 1 001 items 422, 401 without a session)")
    # Write-scoped (the category default): own user, own asset (deleted), rates only on AWG/TMT, a pair no other test uses.
    add_test(api, "period-changes", api_period_changes, name="Period Changes API", desc="MF-P2: login, base == quote 422, answer shape, and the Assets/FX pages' numbers from the price query and the conversions; MF-P2b: list caps, ≤ 5 distinct as_of; X5-6: no 1900 floor")
    # Write-scoped (the category default): own user, own assets and their prices (deleted); the unknown asset is an id no lane holds.
    add_test(
        api,
        "reward-values",
        api_reward_values,
        name="Reward Values API (79 STK-4b)",
        desc="POST /assets/prices/reward-values: the close of that very day (a gap between two closes is NO_PRICE_THAT_DAY), ÷ the quote base, in the price's currency; NO_HISTORY for no stored price or no such asset; request order; 1 001 items 422; 401 without a session",
    )
    add_test(api, "signal-catalogs", api_signal_catalogs, name="Signal Catalogs", desc="Static authenticated Asset/FX signal definitions")
    add_test(api, "asset-signals", api_asset_signals, name="Asset Signals", desc="Price-query legacy, signal-only, annotations and isolation")
    add_test(api, "fx-signals", api_fx_signals, name="FX Signals", desc="Combined conversion, grouped signals, identity/rates and legacy output")
    add_test(api, "signal-request-validation", api_signal_request_validation, name="Signal Request Validation", desc="Asset/FX signal request validation contracts")
    add_test(api, "signal-preview", api_signal_preview, name="Signal Preview", desc="Backend indicator compute on synthetic points (global chart preview)")
    add_test(api, "ai-export", api_ai_export, name="AI Export API", desc="Catalog, snapshots, authorization, and typed problems")
    add_test(
        api,
        "ai-export-unpriced-asset",
        api_ai_export_unpriced_asset,
        name="AI Export Unpriced Asset API",
        desc="E-AI503, E-23: POST /ai-export/snapshot with a held asset of any type and no stored price, or prices stored only before the period, is 200, not 503: the asset is listed without a price series, with its reason (and its last stored price)",
        # PURE: the real AI Export router runs in-process on a private SQLite file under tmp_path, with the real snapshot
        # service, portfolio report and price query; the portfolio caches are emptied around each test: the lane's backend
        # is never called.
        isolation="pure",
    )
    add_test(api, "tools", api_tools, name="Tools API", desc="Catalog, bulk compute, diagnostics, and authorization")
    add_test(api, "pac-planner-tool", api_pac_planner_tool, name="PAC Planner Tool API", desc="pac_allocator and portfolio_rebalancer plan through the live compute endpoint")
    add_test(api, "risk", api_risk, name="Risk Analysis API", desc="Catalog, bulk query, isolation, and populated-DB analytics, and per-period asset eligibility")
    add_test(api, "assets-provider", api_assets_provider, name="Assets Provider API", desc="Provider assignment endpoints")
    add_test(
        api,
        "parametric-provider-semantics",
        api_parametric_provider_semantics,
        name="Parametric Provider Semantics",
        desc="What survives a provider removal and a switch away from a parametric provider",
    )
    add_test(api, "assets-metadata", api_assets_metadata, name="Assets Metadata API", desc="Bulk read of several assets, in request order")
    add_test(api, "assets-events", api_assets_events, name="Assets Events API", desc="Bulk upsert, delete, query")
    add_test(api, "events-target-currency", api_events_target_currency, name="Events Target Currency", desc="FX conversion on events query (E.8)")
    add_test(api, "assets-crud", api_assets_crud, name="Assets CRUD API", desc="Create, list, filter, delete assets, and held-now flags in the list")
    add_test(api, "asset-merge", api_asset_merge, name="Asset Merge API", desc="POST /assets/merge: dry-run, execution, identifier union, refusals")
    add_test(api, "utilities", api_utilities, name="Utilities API", desc="Sectors, countries")
    add_test(
        api,
        "utilities-currency-suggest",
        api_utilities_currency_suggest,
        name="Utilities API: Currency Suggestion (E-19b1)",
        desc="GET /utilities/currencies/suggest: canonical, the one ISO code a stored value stands for (978, EURO -> EUR), the candidates of an ambiguous one (VED, VES), none for a subunit; public; value of 1 to 200 characters, else 422",
    )
    add_test(api, "system", api_system, name="System API", desc="parse_pipfile, deps, info (public or full), connection, instance, ready (codes, database_revision, mode, app_version: required string last, the public info's, in the 200 and the 503, no session), route order")
    # Read-only on the lane (one anonymous GET); every case with a variable runs in-process on a private database.
    add_test(api, "instance-legal", api_instance_config_legal, name="Instance Configuration: Legal Links (A9)", desc="GET /system/instance legal {terms_url, privacy_url}: valid, unset, invalid (null, still 200), no secret; the schema and the OpenAPI document; live on the lane: both null")
    add_test(
        api,
        "system-wake",
        api_system_wake,
        name="System API Wake-up",
        desc="POST /system/wake-sync and LIBREFOLIO_WAKE_TOKEN(_FILE): wake_token() (variable or file, BOM and trailing line breaks dropped, variable wins, blank is unset, the panel token's rule value for value: anything but visible ASCII refused first, 31 characters refused, never the value, 32 taken, unreadable file); unset → 404 Not Found as a path that does not exist; unusable → 503 wake_unavailable and one error line naming the variable; missing or wrong token → 401 wake_unauthorized, WWW-Authenticate: Bearer; with it, run_due_jobs('wake') as a task, one at a time (token first, then 409 wake_in_progress until the run ends, a disconnect included, the run never cancelled); 200 application/json no-store streamed: a space at once, one per WAKE_KEEPALIVE_SECONDS, then WakeSyncResponse mirroring the RunReport, any status; a raising run → error, its class name only; started/finished/failed logged; D-W3 on the real scheduler: blocked, nothing past the switches, the run lock included; Z-11 (N71) on the real run_due_jobs: a worker that is not the leader answers ok with its jobs through the lock across processes, not_leader only without fcntl; OpenAPI (WakeToken, WakeSyncResponse, 401/404/409/503) and the composition; through the middleware stack in flight without presence, the first gzip chunk before the run ends; the token never in an answer or the log",
        # PURE: an app of the test holds the system router under /api/v1 (the middleware stack added where it is under
        # test), run_due_jobs is replaced on the wake module by a fake (the real one runs once, blocked, every collaborator
        # past its switches trapped) and the token variables are set with monkeypatch: no data directory, DB, server or
        # network is reached (the api category still starts the lane's backend around it).
        isolation="pure",
    )
    # Write-scoped (the category default), no exclusive_because: on the lane's server the module only reads the status, as
    # e2e_test_user, whose login counters (which no unit asserts) are the one write; the chosen states (starting, running,
    # idle after a refreshed catch-up) run in-process, an app of the test holding the system router, get_current_user
    # overridden and this pytest process's own PRICE_REFRESH driven and reset by the test, never the lane server's.
    add_test(
        api,
        "system-price-refresh",
        api_system_price_refresh,
        name="System API Price Refresh",
        desc="Lot Z5, «Aggiornamento prezzi…»: GET /system/price-refresh → 401 without a session; any signed-in user (e2e_test_user) 200, exactly state/reason/job/since/last_finished_at/last_refreshed with a valid state, whatever the lane's scheduler does; in-process: idle (all null, not refreshed), starting for wake with since, running for return with its job, idle after a refreshed catch-up with last_finished_at, datetimes ISO 8601 UTC; PriceRefreshResponse six fields, literals enforced (tick refused); OpenAPI, tag System, the 200 schema",
    )
    # H CP6: the block is set in the test process only (ASGI app + monkeypatch); the lane's backend stays unblocked, and
    # each test registers and deletes its own user, so the category's write-scoped holds.
    add_test(api, "instance-block", api_instance_block, name="Instance Block", desc="423 on a blocked instance but the allowed routes, 401 first for anonymous callers, GET /system/block, route guard")
    add_test(api, "backup", api_backup, name="Backup API", desc="Instance backup jobs (admin only): start, poll, download, delete, busy, job ids, removed placeholders; route order (C2)")
    add_test(
        api,
        "backup-instance-errors",
        api_backup_instance_errors,
        name="Backup API Start Errors",
        desc="POST /backup/instance when the run cannot start: a link or a file in place of backups/ or backups/.jobs (BackupPathError) → 500 backup_folder_unusable, any other OSError → 500 backup_failed, another run → 409 backup_busy, never the data directory's path or the system's words in the answer; a run that starts → 202 with its first state",
        # PURE: an app of the test holds instance_router, require_admin overridden and jobs.start_backup replaced: no
        # data directory, DB, server or network is reached (the api category still starts the lane's backend around it).
        isolation="pure",
    )
    add_test(
        api,
        "backup-panel",
        api_backup_panel,
        name="Backup API Panel Token",
        desc="The hosting panel's backup routes (/backup/panel/jobs) and LIBREFOLIO_BACKUP_DOWNLOAD_TOKEN(_FILE): backup_download_token() (variable or file, BOM and trailing line breaks dropped, variable wins, blank is unset, anything but visible ASCII refused first, 31 characters refused, never the value, 32 taken, unreadable file); unset → 404 Not Found as a path that does not exist; unusable → 503 backup_panel_unavailable and one error line naming the variable; missing or wrong token → 401 backup_panel_unauthorized, WWW-Authenticate: Bearer; with it, the panel's own jobs only (another origin answers as no job, archive never read, never deleted), the archive's exact bytes with no-store, the shared start errors; an administrator still sees every job; the token never in an answer or the log",
        # PURE: an app of the test holds backup_router under /api/v1 (require_admin overridden where called) and the four
        # functions of jobs replaced by a fake under tmp_path; the token variables are set with monkeypatch: no data
        # directory, DB, server or network is reached (the api category still starts the lane's backend around it).
        isolation="pure",
    )
    add_test(
        api,
        "backup-list",
        api_backup_list,
        name="Backup API Kept List",
        desc="Lot FB-24: GET /backup/instance/jobs lists the kept backups, newest first, admins only (401, 403), each with its origin, file_sha256 (the SHA-256 of the download), encrypted and sealed, never a running or failed job nor a loose file; a finished backup moves to backups/librefolio-backup-<date>-<origin>-<id[:8]>/ keeping its job id (GET, file, DELETE still answer, then 404 backup_job_not_found and the entry gone); the hosting panel's four routes unchanged from outside (202, done with file_name/file_size/file_sha256/sealed, the exact bytes, 204 then 404, a ui job 404, no origin in the view); OpenAPI InstanceBackupList of InstanceBackupEntry (job plus origin)",
        # PURE: an app of the test holds backup_router under /api/v1 (get_current_user overridden), a data directory copied from
        # the staging tests' alembic database under tmp_path is the process's own for the test and its backups run for real
        # under that directory's own run lock: no lane data directory, DB, server or network is reached (the api category still
        # starts the lane's backend around it).
        isolation="pure",
    )
    add_test(
        api,
        "backup-storage",
        api_backup_storage,
        name="Backup API Storage",
        desc="Lot FB-29: GET /backup/instance/storage for administrators only (401, 403), exactly the eleven fields of InstanceStorage, the five parts and their sum reflecting the files planted in a data directory (uploads, broker reports, a kept backup folder, the database, a log) read fresh at each request, limit_mb/limit_locked from the storage_limit_mb row (0 is null, unlocked) or from LIBREFOLIO_STORAGE_LIMIT_MB (wins and locks, an invalid one ignored), a measurement that raises is a 200 of zeros and null volume, the route a plain def and in none of the instance_block allowed lists, OpenAPI InstanceStorage with extra forbidden and no panel token; guards: no new route under /backup/panel, PanelStatusResponse keeps its ten keys and has no storage_* one",
        # PURE: an app of the test holds backup_router under /api/v1 (get_current_user overridden), the data directory is a folder
        # under tmp_path configured as the process's, the limit's row lives in a private SQLite file read through a synchronous
        # engine put in place of the process's: no lane data directory, DB, server or network is reached (the api category still
        # starts the lane's backend around it).
        isolation="pure",
    )
    add_test(
        api,
        "backup-cleanup-settings",
        api_backup_cleanup_settings,
        name="Backup Cleanup Settings API",
        desc="Lot FB-24: backup_cleanup_max_mb and backup_cleanup_max_days in GET /settings/global (int, 0 = off on a self-hosted lane) and PATCH /settings/global/bulk: 0..1048576 and 0..3650 accepted to their edges and read back, one past an edge, a negative number or a non-integer refused with 422 naming the key, the bulk all or nothing; the original values put back",
        exclusive_because="rewrites two global_settings rows (backup_cleanup_max_mb, backup_cleanup_max_days), one value for the whole instance: a concurrent unit reading them, or a backup applying the cleanup, would meet the value this one holds; it restores the originals in a finally",
    )
    add_test(
        api,
        "storage-limit",
        api_storage_limit,
        name="Storage Limit API",
        desc="Lot C8: with storage_limit_mb at 1 MB (the lane's database alone passes it) POST /uploads, POST /brokers/import/upload and POST /backup/instance answer 507 storage_limit_exceeded with exactly the numbers of the detail (limit_mb, used_bytes, required_bytes, required_mb, disk_missing_bytes) and store or start nothing; with 0 the same upload is accepted; with the limit on a broker is still created; the original limit is put back in a finally",
        exclusive_because="rewrites global_settings.storage_limit_mb, one value for the whole instance: while it is 1 MB every concurrent upload or backup of another unit is refused; it restores the original in a finally",
    )
    add_test(
        api,
        "backup-restore",
        api_backup_restore,
        name="Backup API Restore Check",
        desc="The check of an archive before a restore (/backup/restore, lot B2b): PUT /upload as a raw body (201 with its id and size, 0600, written in 1 MiB pieces off the event loop; LIBREFOLIO_BACKUP_MAX_UPLOAD_MB → 413 backup_too_large with limit_mb on the Content-Length before anything is created or at the piece past it with no partial left, none self-hosted, 500 managed, 503 when unreadable; 507 without room; 400 empty or incomplete; a newer upload replaces the older but the one a running check reads; a link or a file for .restore → 500 restore_folder_unusable); POST /stage → 202, GET → done with the report mapped from staging (same, upgrade with its migrations and warnings, no administrator) or failed with its code, the upload removed; 404 unknown ids, 422 a malformed upload id; one check at a time (409 restore_busy, 409 restore_stage_running); the end written before the lock is let go, a poll as a check ends never interrupted; restore_interrupted when nobody holds the lock; prune (ended checks after 24 h, a check left running ended, unrecorded uploads and copies only while no check runs, never through a link; a start with a link in place of a folder → 500, nothing pruned); done_bytes/total_bytes follow the unpacking; 500 backup_upload_failed on any other write failure; administrators only (403); not allowed when blocked; OpenAPI octet-stream; backup_max_upload_mb(); B-35: LIBREFOLIO_BACKUP_MAX_RESTORE_MB caps what an archive declares unpacked (whole MiB, only above refused; archives of an exact declared size, the head data directory and a file of zeros): over it the check ends failed unpacked_too_large with a 200 GET, nothing unpacked (0/0 bytes), the stage removed and the upload consumed, at or under it checked as before; managed unset = 8 × the upload limit (1 MB → 8 MiB: a byte past refused), an explicit 0 lifts it; unreadable (the variable, or managed through the upload limit's variable or H's table entry) → 503 backup_restore_unavailable, one error naming the variable, no value or path in the answer, no check started, the upload kept and startable once readable; OpenAPI 503 and RestoreErrorCode unpacked_too_large",
        # PURE: an app of the test holds backup_router under /api/v1 (get_current_user overridden), the data directory
        # of restore.py and restore_jobs.py is under tmp_path and the process's own one is a folder of the test that
        # must stay absent; the checks run in fake threads, on real archives built under tmp_path (two alembic upgrades
        # of new databases, in processes of their own, as test_backup_staging.py makes them): no lane data directory,
        # DB, server or network is reached (the api category still starts the lane's backend around it).
        isolation="pure",
    )
    add_test(
        api,
        "backup-secure",
        api_backup_secure,
        name="Backup API Secure Backup",
        desc="The secure backup through the API (lot B4): GET /backup/instance/options (the archive rules, admins only); POST /backup/instance with a password (password_too_weak 400 with its rules and no job; an .lfbk, encrypted; no body, {} or null a zip; a 422 never echoing the password); the panel never encrypting; PUT /backup/restore/upload kind; POST /backup/restore/stage with a password (password_required, wrong_password 400 keeping the upload, envelope_damaged 400, envelope_unsupported 409, a zip ignoring it); the report's encrypted and secret counts",
        # Write-scoped (the category default): SECURE-001 to 005 start real backups on the lane's server, as an
        # administrator the module registers and deletes; the others run in an app of the test under tmp_path.
        exclusive_because="starts real backups on the lane's server, which hold its one backup run lock: api backup, run beside it, would meet 409 backup_busy",
    )
    add_test(
        api,
        "no-echo-route",
        api_no_echo_route,
        name="422 Without Echo",
        desc="NoInputEchoRoute (api/no_echo.py): a 422 keeps type, loc, msg and ctx and never repeats the body (a missing field, an extra field, a value too long, beside a password); a valid body and an HTTPException pass unchanged; the plugin settings' router and the backup routers that receive a password use the one shared class",
        # PURE: an app of the test, in this process; the routers are only imported. No DB, no server reached.
        isolation="pure",
    )
    add_test(
        api,
        "backup-restore-apply",
        api_backup_restore_apply,
        name="Backup API Restore Confirmation",
        desc="The restore confirmed through /backup/restore (lot B3): POST /stage/{id}/confirm → 202 pending, .restore/restore.json 0600 with the report's backup and action, confirmed_by the administrator, the copy kept; every refusal (404 restore_stage_not_found, 409 restore_stage_running / restore_not_restorable / restore_stage_outdated / restore_already_pending, 410 restore_stage_expired, 500 restore_folder_unusable for a .restore link or file; checks/ or stage/ a link → 404), nothing written; GET /status none (nothing created), each phase, links never followed; DELETE /pending 204 or 404 restore_not_pending without creating the lock; POST /restart 202 then one SIGTERM to the server's root process through restart.send_signal after the answer, 409 without a pending restore; the copy of an active restore: DELETE /stage 409 restore_pending, prune keeps it however old (the CLI's unrecorded copy too); administrators only (403); none of the routes allowed when blocked; OpenAPI; lot B5c: the restart's one-time ticket (43 characters, only its hash on disk, 0600, no-store, replaced by a second restart, none on a 409), GET /outcome without a session, the ticket in X-Restore-Ticket only, every invalid ticket the same 404 restore_outcome_not_found, the outcome's three fields, read again until it expires, a final outcome included (decision N53), never logged, answered on a blocked instance (H's allow-list entry); B-17: DELETE /pending drops the copy and its check record, and the ticket; B-32: a state the file system cannot read (os.open refusing restore.json alone with EACCES or EIO, or its mode 000 unless root): GET /status, DELETE /pending, POST /restart and the confirmation of a fresh check 500 restore_state_unreadable, the reader's error logged, no path or system words in the answer, nothing written (state, copy, check record, ticket untouched; no ticket issued, no restart), the restore still pending once readable; GET /outcome still the one 404, its ticket kept (guard); OpenAPI names restore_state_unreadable in the four 500s; B-41: a ticket that does not open the outcome never makes it open the state file nor log that it cannot (every case of (i) the ticket alone decides, the state made unreadable); B5-1g: a backup with a pending administrator (inactive, an unused admin_setup link) and nobody holding the owner's address is 409 owner_conflict whatever the choice, 202 when another account holds the address; a backup with no active administrator (nobody holds the address; the only account a plain user or a disabled administrator holding it) is 409 restore_not_restorable on a managed instance whatever owner it names or none, the blocker named; lot L10: what a restore waiting for room needs, in the status with the backups to list and in the outcome without them, and the restart that carries the yes",
        # PURE: an app of the test holds backup_router under /api/v1 (get_current_user overridden), the data directory
        # of restore.py, restore_jobs.py and apply.py is under tmp_path and the process's own one is a folder of the
        # test that must stay absent; restart.send_signal and os.kill as restart sees them record and never signal;
        # real archives built under tmp_path as test_backup_staging.py builds them: no lane data directory, DB, server
        # or network is reached (the api category still starts the lane's backend around it).
        isolation="pure",
    )
    add_test(api, "transactions", api_transactions, name="Transactions API", desc="Bulk create, query, patch, delete")
    add_test(api, "transactions-validate", api_transactions_validate, name="Transactions Validate", desc="POST /transactions/validate dry-run")
    add_test(api, "tx-balance-walk", api_tx_balance_walk, name="TX Balance Walk", desc="Same-day ordering, cascade, end-of-day")
    add_test(api, "broker-overdraft-off-refused", api_broker_overdraft_off_refused, name="Broker Overdraft Off Refused", desc="PATCH allow_cash_overdraft=false over a negative cash is refused and the stored flag stays on (own user and broker)")
    add_test(api, "batch-split-promote", api_batch_split_promote, name="Batch Split/Promote", desc="Split/promote in unified batch + suggest")
    add_test(
        api,
        "transactions-charges",
        api_transactions_charges,
        name="Linked Charges",
        desc="Project 66 R3: charges linked to their parent in a batch (ref, parent_ref, parent_transaction_id), read back with parent_transaction_id and charges_count, the parent_ids and without_parent filters, /validate, another user's parent not found, charge_role in /transactions/types",
    )
    add_test(
        api,
        "transactions-clear-notes",
        api_transactions_clear_notes,
        name="Transaction Clear Notes",
        desc="FM-14: an update with description null and tags [] clears them, a missing key does not; one row of a linked pair emptied alone is refused, both rows together go",
    )
    add_test(api, "transactions-wac", api_transactions_wac_inline, name="WAC Cost Basis", desc="WAC inline validate/commit (P16-P28)")
    add_test(api, "assets-patch-fields", api_assets_patch_fields, name="Assets Patch Fields", desc="PATCH /assets field-level updates, all or nothing batches, assetNameTaken; POST/PATCH write the profile in the authenticated user's name")
    add_test(
        api,
        "assets-enrichers",
        api_assets_enrichers,
        name="Assets Enrichers",
        desc="Project 68 B3: GET /assets/enrichers (mockenrich, a default order for every type); enrichers on POST/PATCH /assets kept in the order sent with free keys, replaced, cleared by {} or null, absent unchanged, malformed 422, state answered by GET; profile on PATCH (user row by the caller, null empties, absent untouched, invalid value profileValueInvalid on profile.<voice> and nothing saved, the same on validate) and on POST (user rows, invalid item not created); B4: POST /assets/enrichers/recognize SSE (enricher_result found with the LEI, identifier_learned, done with found_order/default_order/identifiers; unknown ISIN not found; codes restricts; uncovered type; 422 empty identifiers), GET /assets/enrichers/{code}/search (400 no search, 404 unknown), POST /assets/enrichers/{code}/test (mockenrich answer, not found, 404, writes nothing); B5b: the enrichers sent bind codes never installed and the test route's asset is bound on the lane DB, so no background read runs beside the test; ENR-LINK: enrichers.page_urls on GET /assets (mockenrich's page, none for a code not installed or esma, {} when none, null without enrichers)",
    )
    add_test(
        api,
        "assets-profile-read",
        api_assets_profile_read,
        name="Assets Profile Read",
        desc="Project 68 B5a: POST /assets/profile/ask with asset_type+enrichers (mockenrich, unique ISIN: ter 0.0022, geography stored form, description, one ok outcome) and with asset_id (same, nothing written), keys restricts, 422 without asset_id or type+enrichers and with both; POST /assets/profile/refresh writes mockenrich rows without user, state ok on GET /assets, a second refresh writes nothing new, a missing asset answers error, MOCK_RATE_LIMITED outcome RATE_LIMITED with retry_after (assets bound on the lane DB, not by a route); B5b: POST /assets with enrichers and a committed PATCH that sets them read the assets in the background (state ok and mockenrich rows within a deadline), never /validate, a refused batch or a PATCH without enrichers (after a marker POST read to ok); profile {from: mockenrich, seen} warns profileSourceChanged on validate and PATCH and writes the row in mockenrich's name",
    )
    add_test(
        api,
        "assets-profile",
        api_assets_profile,
        name="Assets Profile",
        desc="Project 68 D1: GET /assets/profile/catalogue (every catalogue voice once, in order, every field); POST /assets/profile/query (steps date/through/value/source/update_id in a range, start min, one day; keys restricts, absent is every voice with rows; results in request order, a missing asset answers no voice; as_of aware UTC; unknown voice in keys or changes.key 422 PROFILE_VOICE_UNKNOWN; over MAX_BULK_ITEMS 422 bulk_too_many_items; changes: the panel keeps of a volatile voice the user row and the first source row after it, one voice lists every row, newest first with previous/has_previous, never filtered by the range); DELETE /assets/profile (forget the last row, the previous value holds; a row of another asset 404 PROFILE_UPDATES_NOT_FOUND, a row created after as_of 409 PROFILE_UPDATES_NEWER, all or nothing over the request, as_of required); rows seeded on the lane DB for the test's own assets, no enricher bound",
    )
    add_test(
        api,
        "assets-coupons",
        api_assets_coupons,
        name="Assets Coupons",
        desc="PF-C2: POST /assets/coupons/query (one call answers a calendar, the voices missing and Asset not found, in request order; reference is the last day of date_range (end, or start) else today, next_payment and days_from_reference counted from it, is_past judged on today; Decimals of the occurrences are JSON strings; empty asset_ids and over MAX_BULK_ITEMS 422); rows seeded on the lane DB for the test's own assets, no enricher bound",
    )
    add_test(api, "assets-validate", api_assets_validate, name="Assets Validate", desc="POST /assets/validate dry run of the all-or-nothing asset PATCH: never writes, a currency change keeps prices and events, same issues and warnings as PATCH")
    add_test(api, "ohlc-sentinel", api_ohlc_sentinel, name="OHLC Sentinel", desc="F.4 merge on POST /assets/prices (N92): null or absent keeps the stored value, 'clear' empties it, a number writes it; -1, any other text and a close not above 0 refused with 422, nothing written")
    add_test(api, "current-price-persistence", api_current_price_persistence, name="Current Price Persistence", desc="/current endpoint OHLC upsert")
    add_test(api, "prices-currency-coherence", api_prices_currency_coherence, name="Prices Currency Coherence", desc="Hard reject on currency mismatch; X-R71: 422 price_currency_mismatch (items per asset at fault, count), the whole upload refused, no asset written; an unknown asset still reported")
    add_test(
        api,
        "asset-currency-change",
        api_asset_currency_change,
        name="Asset Currency Change",
        desc="N68 policy A: the currency PATCH is never blocked; prices and non-split events go, their transactions are unlinked, SPLITs and their transactions stay; same currency and nothing-to-lose unchanged; mixed batch with a missing asset: 200, committed=false, nothing saved",
    )
    add_test(api, "asset-prices-export", api_asset_prices_export, name="Asset Prices Export", desc="CSV/JSON export + round-trip")
    add_test(api, "prices-sync-delta", api_prices_sync_delta, name="Prices Sync Delta", desc="changed_points payload")
    add_test(api, "market-data-wipe", api_market_data_wipe, name="Market Data Wipe", desc="Summary + currency-change wipe; N68: SPLITs survive, summary/wipe keys include splits_kept, never a 409")
    add_test(
        api,
        "event-reconciliation",
        api_event_reconciliation,
        name="Event Reconciliation",
        desc="N68: GET /transactions/event-reconciliation lists the caller's unlinked DIVIDEND/INTEREST/ADJUSTMENT on brokers where it is EDITOR+ with same-day candidates (unique/none/several), filters, newest first, read-only; link via commit updates",
    )
    add_test(
        api,
        "event-value-basis",
        api_event_value_basis,
        name="Event Value Basis",
        desc="PF-E1: POST /transactions/event-value-basis and the reconciliation rows give the quantity held at the broker at the start of the day (PF-D50) and the quote base; only brokers the caller can view",
    )
    add_test(api, "backup-export-extras", api_backup_export_extras, name="Backup Export Extras", desc="Events + FX rates export")
    add_test(
        api,
        "my-data",
        api_my_data,
        name="My Data API",
        desc="PV-X1, «Download my data», in-process: 401 signed out, the ZIP and its headers, 429 with the wait after a success and none after a failure, 403 as a script, no parameter names a user, a broker exported and imported back over HTTP, the README in the user's language",
    )
    add_test(api, "uploads-serve-file", api_uploads_serve_file, name="Uploads Serve File", desc="Preview, download, MIME")
    add_test(api, "uploads-file-disposition", api_uploads_file_disposition, name="Uploads File Disposition", desc="H6-2: inline for safe types, attachment otherwise, nosniff, download flag")
    add_test(api, "brokers", api_brokers, name="Brokers API", desc="CRUD broker endpoints")
    add_test(api, "brim", api_brim, name="BRIM API", desc="Upload, parse, import flow")
    add_test(api, "brim-date-order", api_brim_date_order, name="BRIM Date Order API", desc="W5-8 (CP12): the user's own date_order reaches the generic CSV parse, a change makes the file stale until parsed again, the fingerprint is never served")
    add_test(api, "brim-scalable", api_brim_scalable, name="BRIM Scalable API", desc="Scalable broker + overnight account: transfers merged and re-imported as duplicates, one-broker cash")
    add_test(api, "auth", api_auth, name="Auth API", desc="Register, login, logout, me", exclusive_because="rewrites global_settings.registration_mode, one row shared by every user: a concurrent unit would register against whatever value this one left behind")
    # Write-scoped, no exclusive_because: every case that needs another registration mode, an accounts variable or a
    # user limit runs in-process on a private database (the lane's server is another process, its row is shared); on the
    # lane's server only cases that leave the mode alone, each with its own account and tokens, deleted afterwards.
    add_test(api, "registration", api_registration, name="Registration API", desc="Register with invitations by mode, tokens/inspect, password-reset, instance accounts block, registration_mode locked by the variable")
    # Write-scoped, no exclusive_because: the mode, the limit, the public and billing URLs and «the last administrator» are
    # tested in-process on private databases; on the lane's server each case acts only on accounts it registers (its
    # administrator promoted through user_service) and on their tokens, never counts the lane, and deletes them afterwards.
    add_test(api, "admin-setup", api_admin_setup, name="Initial Administrator Setup API", desc="POST /auth/setup (password rules first, TOKEN_INVALID, the login's cookie), tokens/inspect admin_setup")
    add_test(
        api,
        "validation-errors",
        api_validation_errors,
        name="Validation Errors API",
        desc="A-35: every 422 keeps loc, msg, type and ctx and drops input, so no password or token comes back (login, register, change-password, password-reset, setup, tokens/inspect, profile, email resend); a non-finite number (1E+400, NaN) on a Decimal is a readable 422, not a 500; the OpenAPI schema unchanged",
    )
    add_test(
        api,
        "login-throttle",
        api_login_throttle,
        name="Login Throttle API",
        desc="F15 (A8a): 429 TOO_MANY_ATTEMPTS with an exact Retry-After before any password check, the same for an unknown identifier; the identifier locked from its address only (the right password from another signs in); per address; attempts sent together checked up to the limit at the four routes; change of password and of address under the account's username from that address; the switch; GET /security/checks admin-only, every check once, no secret in the body",
        # PURE: in-process apps on private SQLite files under tmp_path, limiters of their own on a fake clock; no lane DB,
        # no server.
        isolation="pure",
    )
    add_test(
        api,
        "username-rules",
        api_username_rules,
        name="Username Rules API",
        desc="A-21a over HTTP: register and profile refuse a new username with an @ (400 USERNAME_INVALID) and an address that is a legacy username (400 Email already registered); the sign-in reads an address first, then the exact legacy name (E's point c, both orders)",
        # PURE: in-process apps on private SQLite files under tmp_path, legacy accounts written as rows, limiters of their
        # own; no lane DB, no server reached (the api category still starts the lane's backend around it).
        isolation="pure",
    )
    add_test(
        api,
        "whats-new",
        api_whats_new,
        name="What's New API",
        desc="C-54 over HTTP: user.whats_new, {since, release} or null, in the answers of register, login, /auth/me and setup — a fresh account null, NULL or an older release pending at every /auth/me without marking it, LIBREFOLIO_DISABLE_WHATS_NEW null —; POST /auth/whats-new/seen 401 without a session, 204 writing the server's running release (never a client's), nobody else's, idempotent",
        # PURE: in-process apps on private SQLite files under tmp_path, the running version patched in this process,
        # accounts written as rows, limiters of their own; no lane DB, no server reached (the api category still starts
        # the lane's backend around it).
        isolation="pure",
    )
    add_test(
        api,
        "security-checks",
        api_security_checks,
        name="Security Checks API",
        desc="GET /api/v1/security/checks on the lane: an administrator sees accounts.login_limit as a warning (the lane's server runs with LIBREFOLIO_LOGIN_LIMIT=off) and the platform checks; a member 403, anonymous 401",
    )
    # Write-scoped, no exclusive_because: a waiting administrator exists only in-process on private databases; on the
    # lane's server only refusals that write nothing.
    add_test(api, "users-admin", api_users_admin, name="Users Admin API", desc="Invitations, account links (list, states, revoke), accounts and usage, PATCH with the last-admin and limit guards, reset links, sessions revoke, onboarding reset, token-free logs")
    add_test(api, "profile", api_profile, name="Profile API", desc="Username/email update")
    add_test(api, "settings", api_settings, name="Settings API", desc="User and global settings")
    add_test(api, "settings-currency-strict", api_settings_currency_strict, name="Settings Currency Strict API", desc="E-19a: base_currency strict on PUT /settings/user and the welcome flow; the 422 names the ISO code")
    add_test(
        api,
        "plugin-settings",
        api_plugin_settings,
        name="Plugin Settings API",
        desc="Catalogue and roles, write-only secrets, all-or-nothing 422 with every item, no input echo in FastAPI's 422, user isolation, delivery to mockprov, CASCADE and SET NULL, the shared test-only group mock (catalogue entry, used_by, admin write, delivery via lf-group-echo)",
        # The user fields are written by accounts the module registers and deletes; the system fields are not scopable.
        exclusive_because="writes and clears the instance-wide plugin settings of mockprov and of the shared group mock, whose values make the fingerprint in the cache keys of every mockprov call: a concurrent unit would see its mockprov values change and miss its cache entries mid-test",
    )
    add_test(
        api,
        "cache-admin",
        api_cache_admin,
        name="Cache Admin API",
        desc="Cache status/clear endpoints",
        exclusive_because="clears the process-wide cache registry (clear-all and clear/{name}): entries other units populated and may assert on (fx_provider_responses, search_results, upload_metadata) would vanish mid-run",
    )
    # Write-scoped (the category default), no exclusive_because: on the lane's server the module only reads the scheduler's
    # state and log, with the users it registers; the cases that need a chosen scheduler_state.json or scheduler log (lot
    # Z7c-2, SAPI-010..014) run in-process on the test's own tmp_path, never on the lane's files.
    add_test(api, "scheduler", api_scheduler, name="Scheduler API", desc="Scheduler state/log endpoints, admin-only auth; lot Z7b's deferred items, retry_at and failure backoff passed through, files and entries written before it at the defaults")
    add_test(api, "uploads", api_uploads, name="Uploads API", desc="Upload, list, download, delete")
    add_test(api, "broker-access", api_broker_access, name="Broker Access API", desc="Access management, roles")
    add_test(api, "account-deletion", api_account_deletion, name="Account Deletion API", desc="Last-owner rule on every broker of a deleted account, files after commit")
    # The category's write-scoped holds: each test registers its own two users, reads only their rows and deletes them;
    # a password change ends the sessions of that account alone.
    add_test(api, "session-revocation", api_session_revocation, name="Session Revocation API", desc="Password change: version +1, the device's cookie re-issued, other sessions 401, refusals end nothing; A-27: a password or address change kills the live reset links (REVOKE-003…007)")
    # Write-scoped (the category default), no exclusive_because: a nonce is stateless, nothing is stored and no setting or
    # global row is written; the one write is the login counters of e2e_test_admin / e2e_test_user, which no unit asserts.
    # The instance key is switched in this process only (monkeypatch), never while the lane's server is asked.
    add_test(api, "address-probe", api_address_probe, name="Address Probe API", desc="Admin nonce 401/403/200, public {match} with ACAO * and no-store, Origin from elsewhere through the CORSMiddleware, forged/expired/foreign nonces false, cookies ignored, another instance in process")
    # Write-scoped (the category default): its only rows are the user it registers and deletes. The test mode's icons are
    # drawn in memory: nothing is cached and nothing leaves the lane.
    add_test(
        api,
        "icons",
        api_icons,
        name="Icons API",
        desc="PV-I2: GET /icons/{token}: 401 without a session, a signed address gives a PNG with nosniff and a private day of cache, .invalid and a forged signature 404, never a 302; PV-I3: brokers, assets, settings, accesses and user search carry no icon or avatar address of another site, and keep the original when one is sent back; nor do the catalogues of the plugins (price sources, exchange rates, imports, enrichers, plugin settings)",
    )
    add_test(
        api,
        "address-probe-image",
        api_address_probe_image,
        name="Address Probe Image API",
        desc="H-55 v2: GET /auth/address-probe.png, a valid PNG 1x1 for a nonce this instance issued, 2x1 for forged, foreign, expired, empty, missing or too long, same status and type, no-store, no session; in address_probe_image.py, not auth.py; not allowed when blocked; the JSON probe unchanged",
    )
    add_test(
        api,
        "api-docs",
        api_api_docs,
        name="API Docs",
        desc="H-55 R5: /api/v1/docs, /api/v1/redoc and openapi.json only with LIBREFOLIO_API_DOCS or test mode (404 otherwise, Docker included); our pages, no inline script, the libraries from jsDelivr at an exact version with SRI and crossorigin, the start scripts served by the instance, out of the schema; main.py wiring; app.openapi() with openapi_url None; FB-23: with the static site installed after them, a browser navigation to the three addresses is a 302 to / and any other request a JSON 404",
        isolation="pure",
    )
    add_test(
        api,
        "hosting-panel-routes",
        api_hosting_panel_routes,
        name="Hosting Panel Routes",
        desc="H-61: the four backup panel routes, the wake-up and the status route carry the single tag Hosting panel, keep their endpoints and operation ids, ask for their own bearer scheme and document 429 beside 401, 404 and 503",
        isolation="pure",
    )
    add_test(
        api,
        "panel-status",
        api_panel_status,
        name="Hosting Panel Status API",
        desc="H-61 R1: GET /panel/status off 404 without a token, panel_status_unauthorized, the four states of the initial administrator's setup with the expiry of a pending one only, no personal data, answered on a blocked instance, its OpenAPI schema; the places taken and the limit, owner_email_change, instance_key (nine keys in all); H5-8 users_over_limit: true only while the ACTIVE accounts outnumber LIBREFOLIO_MAX_USERS (invitations and waiting accounts do not count, a deactivated one neither), recomputed at each request, never who, on a blocked, awaiting-restore or unreadable-restore instance, a required boolean right after instance_key in the OpenAPI; CL-1 an unusable LIBREFOLIO_MAX_USERS answers 200 with users_limit null; CL-6 restore.reason owner_assignment for a committed restore whose owner has no account (and the OpenAPI enum); CL-9 owner_language (the owner's language, null otherwise); CLD-6 owner_link: whether the owner's pending link (new address, or password after a restore) was emailed and expired, null when none waits, never the link nor an address; owner_email_confirmed: whether the owner opened a link sent to the address the variable has now, null while nothing can be said, a restore that still owes the owner included (fourteen keys in all); request 161 restore.owner_refusal: why the owner has no account (email_taken, user_not_found, not_managed, owner_email_not_set, pending, unknown; no_account when the managed instance serves with nobody recorded as its owner), reason unchanged, and its closed list in the OpenAPI",
        isolation="pure",
    )
    add_test(
        api,
        "panel-metrics",
        api_panel_metrics,
        name="Hosting Panel Metrics API",
        desc="CL-M1 (security): GET /panel/metrics with the ticket-only scope metrics: 404 without LIBREFOLIO_PANEL_PUBLIC_KEYS (no line, no count), 401 panel_metrics_unauthorized to no credential, any static token, garbage, a tampered signature, another scheme or a ticket in the query (counted), panel_ticket_wrong_scope for another scope's ticket and for the metrics ticket at every other panel route (not counted, the jti kept), replay, expired / not yet valid / wrong audience / too long-lived, 429 from the limiter shared with the other scopes even to a valid ticket, 503 panel_metrics_unavailable; 200 with the 17 keys (backups_mb and data_bytes among them) and the figures of an instance the test made, no name, email, path or ticket in it; the one Hosting panel request line without the ticket; not user activity; each failing measure a null in a 200; allowed on a blocked instance, while awaiting the restore and with an interrupted restore, the refusals of every day there, never a 423",
        # PURE: the app of main.py in this process (ASGI) from a public peer, the panel's keys and tickets of test_panel_restore_api.py, the data directory under tmp_path, an in-memory database the test owns, disk_usage stood in for, the limiter and the activity record the test's own: no lane server, DB or network is reached.
        isolation="pure",
    )
    add_test(
        api,
        "panel-restore",
        api_panel_restore,
        name="Hosting Panel Restore API",
        desc="H-62 (L3 §5): /backup/panel/restore/* with the ticket-only scope backup:restore: 404 without keys, 401 backup_restore_unauthorized to any L1 token (counted), wrong scope, replay, 429, 503 backup_restore_unavailable, then 423 instance_blocked, then 409 restore_mode_required, the same in every state; .lfbk only (400 restore_envelope_required), 413, R3 slow body; wrong_password keeps the upload; PanelRestoreStageReport (20 fields, administrators_count, no portfolio data); confirm via panel with the kid logged, restart once after the answer, status, cancel; no echo of the password; Needs B Q1/Q2/Q4 apart",
        # PURE: the app of main.py in this process (ASGI), the switches and the panel's variables by monkeypatch, the data
        # directory under tmp_path, the database session a stand-in that fails if reached, restart recorded, fake
        # threads; the archives from test_backup_staging.py's alembic databases under tmp_path: no lane server, DB or
        # network is reached (the api category still starts the lane's backend around it).
        isolation="pure",
    )
    add_test(
        api,
        "backup-users-limit",
        api_backup_users_limit,
        name="Backup Users Limit API",
        desc="Lot B5-1k2, a backup with more active accounts than LIBREFOLIO_MAX_USERS through the routes: the administrators' stage report (RestoreStageReport) carries users_active, users_limit, users_over_limit (exact keys) and the warning users_over_limit before credentials_from_backup, nothing about who; the confirmation is 202 with the body unchanged ({owner_user_id}), for a regular and a managed instance; the hosting panel's view (PanelRestoreStageReport, its twenty fields) carries the warning code and no number, and its confirmation is accepted; OpenAPI documents the three fields and the code in the warnings, and no new field in the confirmation's body",
        tests="Report users_* + warning → confirm 202 → panel view (code only) and confirm → OpenAPI",
        # PURE: an app of the test holds backup_router (get_current_user overridden) / the app of main.py for the panel, data
        # directories under tmp_path, real archives from the staging tests' alembic database; no lane server, DB or network is
        # reached (the api category still starts the lane's backend around it).
        isolation="pure",
    )
    add_test(
        api,
        "backup-users-limit-panel",
        api_backup_users_limit_panel,
        name="Backup Users Limit, Hosting Panel",
        desc="Lot B5-1k2: the hosting panel (H's panel_restore.py and PanelRestoreStageReport, untouched) and a sealed backup with more active accounts than LIBREFOLIO_MAX_USERS: the panel's stage report carries the warning users_over_limit in warnings (before credentials_from_backup) and NO number or account (its twenty fields are the same, users_active, users_limit and users_over_limit are not among them), its confirmation is 202 pending via the panel, also when the limit changed after the check (not restore_stage_outdated)",
        tests="Panel check of a backup over the limit → report: the code, no number → confirm 202",
        # PURE: the app of main.py in this process (ASGI), the panel's fixtures of test_panel_restore_api.py, data directories
        # under tmp_path; no lane server, DB or network is reached.
        isolation="pure",
    )
    add_test(
        api,
        "backup-owner-channels",
        api_backup_owner_channels,
        name="Restore Owner, Panel and CLI",
        desc="Lot B5-1j: the owner of a restore confirmed by the hosting panel (or the command line) on a managed instance with LIBREFOLIO_ADMIN_EMAIL set. Through the panel's confirm route (H's, untouched): a real check, then 202 with the state recording the account that holds the owner's address (the answer names no account or address); nobody found is still 202 with owner_outcome none; owner conflicts are 409 owner_conflict whose message says to make a new backup, nothing pending; a check made with another address is 409 restore_stage_outdated; self-hosted reads neither. The restore guard with the REAL hook and a state of the command line or panel: 423 while the owner is pending, served once the outcome is recorded, an error keeps refusing and the reset (backup pending --recover owner) is allowed; a restore where nobody was picked never keeps the instance from serving",
        tests="Panel confirm → owner picked / outcome none; 409 owner_conflict; 409 outdated; guard 423 for cli/panel",
        # PURE: the app of main.py in this process (ASGI) on a private database / the panel's fixtures of test_panel_restore_api.py,
        # data directories under tmp_path, real archives from the staging tests' alembic databases; no lane server, DB or network
        # is reached (the api category still starts the lane's backend around it).
        isolation="pure",
    )
    add_test(
        api,
        "backup-owner-kept",
        api_backup_owner_kept,
        name="Restore Owner Kept, Hosting Panel",
        desc="Lot B5-1l: the hosting panel's confirmation (H's route, untouched) on a managed instance with LIBREFOLIO_ADMIN_EMAIL set, for a backup that marks exactly ONE account as its instance owner (StagingReport.owner_marks 1) that is an active administrator holding the owner's address: 202 with PanelRestoreStatus exactly as ever (eleven fields, no account, no address, no word about an owner) and restore.json recording that account and owner_outcome kept; the panel's status view afterwards names nothing of it; GUARDS: a second mark, an unmarked holder or nobody marked is B5-1j's pick (the holder as the owner, no outcome, 202); owner_conflict is still 409 first",
        tests="Panel confirm of the copy the rule keeps → 202, kept in restore.json → status view silent; condition missing → B5-1j; owner_conflict 409",
        # PURE: the app of main.py in this process (ASGI), the panel's fixtures of test_panel_restore_api.py and the helpers of
        # test_backup_owner_channels_api.py, data directories under tmp_path, real archives from the staging tests' alembic
        # databases; no lane server, DB or network is reached (the api category still starts the lane's backend around it).
        isolation="pure",
    )
    add_test(
        api,
        "backup-owner-kept-app",
        api_backup_owner_kept_app,
        name="Restore Owner Kept, Administrators",
        desc="Lot B5-1l: the administrators' route (the app) next to the restore that keeps the owner: a real check of a backup with one marked administrator holding the owner's address counts the mark (owner_marks 1, the candidate marked); GUARD: the same copy confirmed with {owner_user_id: that account} is 202, a plain RestoreStatus (twelve fields), restore.json records the account chosen and NO outcome (never kept), and neither the confirmation nor the status view says a word of the owner, the outcome, an address or an id",
        tests="Real check counts the mark → app confirm with the owner chosen: 202, no outcome → status view silent",
        # PURE: an app of the test holds backup_router (get_current_user overridden), data directories under tmp_path, real
        # archives from the staging tests' alembic database; no lane server, DB or network is reached (the api category still
        # starts the lane's backend around it).
        isolation="pure",
    )
    add_test(
        api,
        "backup-owner-password",
        api_backup_owner_password,
        name="Restore Owner, their password",
        desc="Lot 161-H1, the administrators' routes on a managed instance: the confirmation with owner_password is 202 with the same RestoreStatus and restore.json records the proof; 400 owner_password_wrong, 409 owner_no_password, 403 owner_password_not_owner (the same answer for any password), 422 out of shape, none repeating the password; ten wrong ones per signed-in account and address in fifteen minutes, then 429 TOO_MANY_ATTEMPTS with Retry-After, the right one included; one count with verify-password, which nothing empties (a right password for another account, a sign-in, a new name); the address's limit counts too, the sign-in stays open; what is refused for another reason counts nothing; self-hosted: verify-password as before, a password at the confirmation refused; the report's has_password and may_use_password; the documented responses",
        tests="Confirm with the password → refusals → the limit, shared and never emptied → self-hosted as before → the report → the schema",
        # PURE: an app of the test holds backup_router (get_current_user overridden), data directories under tmp_path, real
        # archives from the staging tests' alembic database, fresh limiters on a fake clock; no lane server, DB or network is
        # reached (the api category still starts the lane's backend around it).
        isolation="pure",
    )
    add_test(
        api,
        "await-restore-mode",
        api_await_restore_mode,
        name="Awaiting Restore Mode API",
        desc="H-62 (L3 §6): LIBREFOLIO_AWAIT_RESTORE → 423 instance_awaiting_restore for anyone on every /api/v1 route but ALLOWED_WHEN_AWAITING_RESTORE (pinned by name and route), registration, setup, login and me included; the dependency right after refuse_when_blocked on every route; ready and instance say mode; wake-sync awaiting_restore with nothing past the switches; both switches 423; R4 the block at the first request; GET /panel/status mode and restore, an unreadable state as restore unreadable with its reason (D7); Needs B Q3 apart",
        # PURE: the app of main.py in this process (ASGI), every request's session on a private SQLite file under
        # tmp_path, the switches by monkeypatch, the data directory under tmp_path: the lane's backend and DB are never
        # reached.
        isolation="pure",
    )
    add_test(
        api,
        "restore-interrupted",
        api_restore_interrupted,
        name="Restore Interrupted API",
        desc="B-33 (H, 22/10): while restore_guard.restore_interrupted() every /api/v1 route but ALLOWED_WHEN_RESTORE_INTERRUPTED (= ALLOWED_WHEN_AWAITING_RESTORE, pinned by name and route) answers 423 instance_restore_interrupted to anyone, login, registration, setup, me and data included; refuse_when_restore_interrupted the third router dependency after block and mode; /system/instance restore_interrupted; wake-sync restore_interrupted with nothing past the switches; GET /panel/status still allowed (restore unreadable with its reason, D7); the panel's backup start 409 backup_restore_interrupted after its credential (D7), its poll, download and delete allowed",
        # PURE: the app of main.py in this process (ASGI), every request's session on a private SQLite file under
        # tmp_path, the interruption and the switches by monkeypatch: the lane's backend and DB are never reached.
        isolation="pure",
    )
    add_test(
        api,
        "instance-key-check",
        api_instance_key_check,
        name="Instance Key Check API",
        desc="H5-7 (H, D6): GET /panel/status holds instance_key ok|mismatch (eight keys, required, never the value) on a blocked, awaiting and interrupted instance too, from the check file or R1; POST /backup/panel/jobs on a mismatch is 409 backup_instance_key_mismatch with no job, after the credential, not over an awaiting restore, the poll/download/delete untouched, the dependency right after the credential; wake-sync answers instance_key_mismatch and runs nothing; users are still served and /system/instance is unchanged; /security/checks lists platform.instance_key_check; the state is read at every request; the way back: key A, B (409), A again (ok, 202, nothing stored) and the accept path",
        # PURE: the app of main.py in this process (ASGI), every request's session on a private SQLite file under tmp_path, real
        # check files in the data directory there, the keys by monkeypatch: the lane's backend and DB are never reached.
        isolation="pure",
    )
    add_test(
        api,
        "restore-owner-guard",
        api_restore_owner_guard,
        name="Restore Owner Guard API",
        desc="H5-3 (H): while restore_guard has an owner problem (pending, or the code of A's refusal) every /api/v1 route but the allowed set answers 423 instance_restore_interrupted to anyone, the panel's backup start 409 backup_restore_interrupted after its credential; refuse_when_restore_interrupted first awaits refresh_restore_state: a pending state asked again after OWNER_RECHECK_SECONDS (patched clock, fake hook) heals and serves, a code never does, nothing is asked when not due; on a real restore.json (H5-5) pending at the start then sent is served by the next request, pending then error:<CODE> keeps refusing; GET /system/instance restore_interrupted_reason (restore_state wins, owner_assignment, null); wake-sync restore_interrupted",
        # PURE: the app of main.py in this process (ASGI), every request's session on a private SQLite file under
        # tmp_path, the guard's variables, clock and B's hook by monkeypatch: the lane's backend and DB are never reached.
        isolation="pure",
    )
    add_test(api, "broker-multiuser", api_broker_multiuser, name="Broker Multi-User", desc="Role-based permissions")
    add_test(api, "users-search", api_users_search, name="User Search API", desc="User search, share validation")
    add_test(api, "portfolio", api_portfolio, name="Portfolio API", desc="Summary, history, asset-history, FIFO lots endpoints")
    add_test(api, "portfolio-group-by", api_portfolio_group_by, name="Portfolio group_by API", desc="POST /portfolio/report group_by=asset: an asset summed over its brokers (holdings, groups, Performance rows, other effects)")
    add_test(
        api,
        "portfolio-allocation",
        api_portfolio_allocation,
        name="Portfolio Allocation API",
        desc="POST /portfolio/allocation (lane 80): 401, 422 on an unknown dimension, on Liquidity as an excluded bucket, on an unknown field; «solo azioni» on a real book (the equity ETF in, bond and cash outside, base + outside + excluded = the report's net worth, names, matrix, history); geography (the cash with no country); broker scope, an unreadable broker gives an empty view, the owner's share and the whole broker",
    )
    add_test(api, "lots-wac-history", api_lots_wac_history, name="Lots WAC History API", desc="BROKER_WAC_HISTORY of the lots analysis (average-cost line, split)")
    add_test(
        api,
        "email",
        api_email,
        name="Email Administration API",
        desc="GET /email/status (admin: off/ready/invalid, three checks, hourly budget, links from LIBREFOLIO_PUBLIC_URL, never the SMTP configuration) and POST /email/test (to the admin's own address in their language; 409 off or unusable, 429 with Retry-After, 502 with the SMTP code, 422 not one address; no secret in an answer); POST /email/links (admin: invite/reset link built from LIBREFOLIO_PUBLIC_URL alone, never the request; 409 email/links/token, 409 an inactive account's reset link, 422 recipient, 429, 502; token never logged); POST /email/password-reset (anonymous, open as shipped since lot E4: same 202 for every identifier, 409 without the problem, 429 per address (an IPv6 client by its /64, a mapped IPv4 as the IPv4)/identifier/budget, the background work emails a live link, makes nothing when the configuration went away, revokes a link it could not send and never raises; a client without an address is limited per identifier only); a public URL no link can start from is invalid on every route; on a blocked instance sending refuses (409 INSTANCE_BLOCKED) and /system/instance offers no email; GET /system/instance email.available/links (public, never the configuration nor the public URL, read off the event loop, optional in the OpenAPI); forgot password behind a reverse proxy LibreFolio does not trust, on a local address (172.17.0.1, fd00::2; X-Forwarded-For, Forwarded or X-Real-IP), no count per address, while a public client's own forwarding header or a LAN client without one is still counted (E-13, N70)",
        # PURE: the real auth and email routers and the instance route run in-process on a private SQLite file under tmp_path, the
        # SMTP and LIBREFOLIO_PUBLIC_URL variables are set with monkeypatch in this process, the limiters are private on a fake clock
        # and the fake SMTP server listens on 127.0.0.1: the lane's backend is never called.
        isolation="pure",
    )
    add_test(
        api,
        "profile-email-change",
        api_profile_email_change,
        name="Profile Email Change API",
        desc="PUT /auth/profile with email on: 200 email_change pending, the address unchanged, no Set-Cookie, pending_email_change {email, expires_at} in the answer, /auth/me and the sign-in, the confirmation to the new address and the notice to the old one scheduled; without links (email off, SMTP without LIBREFOLIO_PUBLIC_URL) applied as before; a username alone null; a taken address 400 and a spent budget 429 (Retry-After) save no username; 502 EMAIL_DELIVERY_FAILED without smtp_code keeps the username and leaves nothing waiting; the owner 409 before the password; DELETE /auth/profile/email-change 204 twice; resend 429 / 200 / 409 EMAIL_TAKEN / 404 / 409 EMAIL_UNAVAILABLE; route names and models agreed with the web app",
        # PURE: the real auth router runs in-process on a private SQLite file under tmp_path; the confirmation goes to an
        # outbox, the background emails to recorders, the service's clock is the test's; the lane's backend is never called.
        isolation="pure",
    )
    add_test(
        api,
        "owner-email-change",
        api_owner_email_change,
        name="Owner Email Change API",
        desc="POST /email/email-change/confirm (anonymous, no cookie set: 200 {username}, the owner's address moved and verified, its sessions ended (the cookie of before refused), the old address no longer signs in and the new one does with the same password, its other change links and reset links revoked, the emails of the change scheduled once with both addresses and by_host, the owner protected by flag and address; 400 TOKEN_INVALID with expired/consumed/revoked/unknown, another purpose's token unknown and untouched, revoked when the host changed the variable again / another account took the address / not managed / not the owner / no address; 422 body); the whole flow from the startup sync's email to the click; no token or address in the logs; route name and models agreed with the web app",
        # PURE: the real auth and email routers run in-process on a private SQLite file under tmp_path; profile and variables
        # set with monkeypatch; email_changed_work replaced by a recorder; the lane's backend is never called.
        isolation="pure",
    )
    add_test(
        api,
        "email-verification",
        api_email_verification,
        name="Email Verification API",
        desc="POST /email/verification/confirm (anonymous, no cookie set: 200 {username} and the account signs in; 400 TOKEN_INVALID with expired/consumed/revoked/unknown, the hold refused as revoked and left live, a link emailed to another address revoked; 422 body) and POST /email/verification/resend (anonymous: 200 {language} and the verification email; 401 INVALID_CREDENTIALS (coded: any other 401 is the block's) and 403 byte for byte the login's; 409 NOT_NEEDED, EMAIL_UNAVAILABLE and EMAIL_LINKS_UNAVAILABLE without problem, USER_LIMIT_REACHED; 429 with Retry-After per address before the password, per account, per recipient mailbox, budget; 502 then resend at once; 422; an IPv6 /64 is one client, no address no count; accounts before the configuration); no token, password, identifier or address in the logs; the resend behind a reverse proxy LibreFolio does not trust, on a local address (172.17.0.1, fd00::2; X-Forwarded-For, Forwarded or X-Real-IP), no count per address, while a public client's own forwarding header or a LAN client without one is still counted (E-13, N70)",
        # PURE: the real auth and email routers run in-process on a private SQLite file under tmp_path, the SMTP, public URL,
        # block and user-limit variables are set with monkeypatch in this process, the limiters are private on a fake clock
        # and the fake SMTP server listens on 127.0.0.1: the lane's backend is never called.
        isolation="pure",
    )
    add_test(
        api,
        "email-verification-hooks",
        api_email_verification_hooks,
        name="Email Verification Hooks API",
        desc="With require_email_verification on: register 201 verification_required + inactive + the email from LIBREFOLIO_PUBLIC_URL, login 403 EMAIL_NOT_VERIFIED (wrong password the 401 of an unknown account), resend, click, login 200; the first account never waits; an invited one waits and spends its invitation; no email with a link → 409 EMAIL_VERIFICATION_UNAVAILABLE, nothing created, the invitation live; option off as before. A waiting account takes a place while its link is live (GET /users usage, holds_place, a registration refused when full), none once expired; PATCH /users reactivation on a full instance accepted while the link is live, refused once expired, the old link then revoked; PATCH is_active false on a waiting account ends the wait (its links revoked, its place freed, holds_place false); the PATCH answer and GET /users carry holds_place, true while the link is live and false once it expired; past LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS emails (20 by default; one count for registrations, resend and forgot password) from one client address, or with the instance's budget spent, the account waits without its email and the answer says verification_retry_after_seconds; a variable that cannot be used turns email off (register 409). Settings bulk: off → on 409 without email (nothing saved), 200 with email; on again or off always saved. The registration emails behind a reverse proxy LibreFolio does not trust, on a local address (172.17.0.1, fd00::2; X-Forwarded-For, Forwarded or X-Real-IP), no count per address, while a public client's own forwarding header or a LAN client without one is still counted (E-13, N70)",
        # PURE: the real auth, users, settings and email routers run in-process on a private SQLite file under tmp_path, the
        # option set in that file only, the SMTP, public URL and user-limit variables set with monkeypatch in this process,
        # the limiters private on a fake clock, the fake SMTP server on 127.0.0.1: the lane's backend is never called.
        isolation="pure",
    )
    add_test(
        api,
        "email-change-notice",
        api_email_change_notice,
        name="Email Change Notice API",
        desc="PUT /auth/profile (lot E4b, on A6e): an email change with the right current password answers as before (200, the new address, a new session cookie that signs in), then emails both addresses, the old one first (UA2), in the account's language: the notice with nothing of the new address nor the username, the confirmation with nothing of the old address nor the username, two budget units; the work queued once, after the complete answer, with the account's id, both addresses and the request's own engine; nothing for a username-only change, the stored address sent again, an empty body or the same mailbox in other letters; email off: the same answer and an info line; a refused change (no or wrong current password, the address taken) sends nothing; one address refused by the SMTP server (old or new): the answer unchanged, a warning naming the recipient side, the other email still sent; past 3 changes with emails in the hour for the account, the change still answers 200 with a new cookie and no email goes; E's log lines name neither address",
        # PURE: the real auth router runs in-process on a private SQLite file under tmp_path, the SMTP variables are set with
        # monkeypatch in this process, the hourly budget is private on a fake clock and the fake SMTP server listens on
        # 127.0.0.1: the lane's backend is never called.
        isolation="pure",
    )
    add_test(
        api,
        "http-compression",
        api_http_compression,
        name="HTTP Compression",
        desc="GZip Content-Encoding/Vary, immutable assets, 304/206, binaries untouched",
        # GETs on public resources and on the static build; the one write is the
        # throwaway user the SSE check needs for a session, deleted before it returns.
        isolation="write-scoped",
    )
    add_test(api, "all", api_test, test_names=False, name="All API Tests", desc="Run all API tests")
    registry["api"] = api

    # ── E2E category ──
    e2e = make_category(
        help_text="End-to-end API workflow tests",
        description="""
E2E API Tests

Complete workflow tests via REST API:
  • Search → Create → Assign → Metadata → Prices
  • BRIM import flow: Upload → Parse → Import
""",
    )
    add_test(e2e, "search-to-prices", search2prices_test, name="Search to Prices", desc="Full asset lifecycle flow", prereq="Database created", tests="Search → Create → Assign → Metadata → Prices")
    add_test(e2e, "brim-e2e", e2e_brim, name="BRIM E2E", desc="Test complete BRIM import flow", prereq="Database created", tests="Upload → Parse → Asset Mapping → Import")
    add_test(
        e2e,
        "planner-engine",
        e2e_planner_engine,
        name="Planner Engine E2E",
        desc="Lot T0 of project 67: a portfolio built through the API (broker, assets, prices, transactions), read back with POST /portfolio/allocation-source, composed into a request with what no endpoint gives yet written by hand (order modes, fees, routes, targets, strategy, fidelity), planned through POST /tools/compute with the identity and engine window of GET /tools/catalog: PAC hand plan and in-process equality; the Broker profile issue until P3; Rebalancer «Invest only» T4 (buy 195 of B, J = 1001/200), T5 (no operation, J = 2), no holdings (needs_input); T4 with a USD Asset valued at a saved EUR/USD rate read, never written; «Invest and sell» of a catalogue ETF, filed under the type the source gives",
        prereq="Database populated (the FX case reads a saved EUR/USD rate)",
        tests="Build → Source → Compose → Compute → Hand numbers and in-process plan",
        # WRITE-SCOPED: every test registers its own user, creates its own Broker and uuid-named Assets, their prices and
        # the Broker's transactions, addresses them by id and deletes them; the FX rate is only read (D13), never written.
        isolation="write-scoped",
    )
    add_test(
        e2e,
        "backup-roundtrip",
        e2e_backup_roundtrip,
        name="Backup Round Trip",
        desc="The founder's acceptance of F01: a populated instance (populate_mock_data in a data directory of the test, files of its own, a first start) backed up with jobs.run_backup, restored on an empty instance with backup_cli.py restore --yes, then a start in a fresh process (pending-restore … restore-commit): the same rows, files and portfolio reports of the official engine for every account with a broker (computed back to back), committed; an older backup upgraded through the check and committed at the head with the report's rows; a newer one refused (revision_unknown), the target untouched",
        tests="Populate → Backup → Restore --yes → Start → Same totals",
        # PURE: the source, the target and the archives are data directories under tmp_path, made by child processes in
        # test mode pointed at them (populate, alembic, the start); the lane's data directory, database and server are
        # never read nor written (the shared conftest's session fixture aside, as for every pure unit).
        isolation="pure",
    )
    add_test(
        e2e,
        "backup-restore-interrupted",
        e2e_backup_restore_interrupted,
        name="Backup Restore Interrupted",
        desc="CLD-3c: a restore applied in place onto an instance with data of its own (accounts, a broker, files), the archive the populated source of backup-roundtrip, confirmed with backup_cli.py restore --yes, then a start in a fresh process (work-folders … backup-leftovers). Committed, the archive's rows and files in place, no pre-restore backup left; a start killed by SIGKILL after the first folder replaced leaves it half replaced with its safety backup on disk, and the next start rolls it back from it (rolled_back, safety_backup_restored), the data as before, the safety backup gone; a start killed while the safety backup is written, or right after it is made, leaves the data untouched and the restore pending, and the next start applies it again and commits it, with no half-written archive and no safety backup left",
        tests="Restore --yes → Start (killed) → Start → Committed or rolled back, nothing left",
        # PURE: the source, the target, the archives and the work folders are under tmp_path, made by child processes in
        # test mode pointed at them (populate, alembic, the start, the killed start); the lane's data directory, database
        # and server are never read nor written (the shared conftest's session fixture aside, as for every pure unit).
        isolation="pure",
    )
    add_test(
        e2e,
        "backup-restore-restarts",
        e2e_backup_restore_restarts,
        name="Backup Restore Restarts",
        desc="restore --yes against the real server under the launcher, with one worker and with two: it restarts in place once, applies the restore and answers again with the archive's accounts, brokers and files; the command waits and exits 0; a stop still ends the launcher",
        tests="Server up → Restore --yes → Restarted in place → Committed → Exit 0",
        # PURE: data directories, work folders and archives under tmp_path; the server is a child of the test on a Unix
        # socket in a short folder under /tmp (never a TCP port), killed with its group at the end.
        isolation="pure",
    )
    add_test(
        e2e,
        "backup-roundtrip-l3",
        e2e_backup_roundtrip_l3,
        name="Backup Round Trip L3",
        desc="Contract L3 (lot B5): a populated instance served with LIBREFOLIO_BACKUP_RECIPIENTS makes a sealed backup for the hosting panel (a backup ticket): a .tar without the instance key, its download the job's SHA-256, read with read_sealed, its password opened by the test identity and checked against the envelope; an empty instance in LIBREFOLIO_AWAIT_RESTORE (the source's instance key) answers mode awaiting_restore, 423 instance_awaiting_restore, 409 backup_awaiting_restore; the panel uploads the envelope, checks it (R1: no administrators, differences or tables), confirms, restarts; a new process commits it; out of the mode the target has the source's rows, files, ledger totals and reports, and its administrator signs in; a backup ticket never opens the restore routes, and out of the mode they answer 409 restore_mode_required. RED until H-62",
        tests="Sealed backup → Await restore → Upload, Stage, Confirm, Restart → Committed → Same totals",
        # PURE: every data directory and archive under tmp_path, every server a child uvicorn of the test on a Unix socket
        # under /tmp (never a TCP port), in test mode on its own data directory; the lane's data directory, database and
        # server are never read nor written.
        isolation="pure",
    )
    add_test(
        e2e,
        "backup-restore-from-kept",
        e2e_backup_restore_from_kept,
        name="Backup Restore From Kept",
        desc="Lot C9-B: a real restore from a backup the server keeps, clear and secure, to the restart and the verified password. A populated instance (real uvicorn children on Unix sockets) makes a clear and a secure backup through POST /backup/instance and a sealed one through the panel, all listed by GET /backup/instance/jobs; then its administrator changes the password and creates a broker. POST /backup/restore/upload/from-backup links the kept archive (a hard link: link count 2, back to 1 after the check, SHA-256 unchanged); the check reports it restorable with the administrator, uploads_size and broker_reports_size; verify-password is true for the backup's password, false for today's and a wrong one, 404 restore_admin_not_found for an unknown or plain account; the avatar comes from the copy, 404 restore_avatar_not_found otherwise. The secure one asks its password (400 password_required, 400 wrong_password, upload kept), is confirmed and restarted: a new process commits it, the verified password signs in, today's and the old session do not, the later broker is gone. A sealed backup is 409 backup_sealed_unsupported, an unknown id 404 backup_job_not_found. No password in any log",
        tests="Kept clear/secure/sealed → from-backup → check → verify-password, avatar → confirm, restart → committed → signs in",
        # PURE: every data directory and archive under tmp_path, every server a child uvicorn of the test on a Unix socket
        # under /tmp (never a TCP port), in test mode on its own data directory; the lane's data directory, database and
        # server are never read nor written.
        isolation="pure",
    )
    add_test(
        e2e,
        "backup-roundtrip-owner",
        e2e_backup_roundtrip_owner,
        name="Backup Round Trip Owner",
        desc="Lot B5-1f: a backup uploaded and restored from the app on a managed instance (LIBREFOLIO_PROFILE=managed, LIBREFOLIO_ADMIN_EMAIL, no SMTP), real uvicorn children on Unix sockets across pending-restore, admin-bootstrap, restore-commit, restore-owner, owner-sync: the check offers owner_choice, a confirmation without an owner is 409 owner_choice_required, with the backup's administrator 202; the restart exits and a new process commits; the chosen account has the owner's address, is an active administrator and the only owner, its old password and a session of before are refused, the owner's link is in no log (link_only), the one user owner-link emails to a fake SMTP server is not in the status, the state file, the data directory or the logs, is spent once and the owner signs in; another start calls nothing again; an address change that A refuses (EMAIL_TAKEN) serves no data until backup pending --recover owner; B5-1j, the real CLI restore on the same managed instance picks the owner itself: Anna, the only flagged active administrator with an old address, holds LIBREFOLIO_ADMIN_EMAIL after the restart and is the only flagged account, her old password and old session are refused, her password-reset link is in no log and the one user owner-link emails spends once, and the CLI names her by username and prints no address; with a flag on an ordinary account, or two flagged administrators, nobody is picked: outcome none, the CLI gives ./dev.py user reassign-owner <username>, the instance serves, nobody is flagged, no account is closed and the warning names nobody",
        tests="Managed target → Upload, check, confirm (owner), restart → Committed → Owner link in no log, sent by user owner-link → Spent once; restart: nothing again; fail closed → recover; CLI restore: Anna picked, link in no log; nobody picked: outcome none",
        # PURE: every data directory and archive under tmp_path, every server a child uvicorn of the test on a Unix socket
        # under /tmp (never a TCP port), in test mode on its own data directory; the lane's data directory, database and
        # server are never read nor written.
        isolation="pure",
    )
    add_test(
        e2e,
        "backup-roundtrip-over-limit",
        e2e_backup_roundtrip_over_limit,
        name="Backup Round Trip Over Limit",
        desc="Lot B5-1k2, last piece: a backup of five active accounts (and a disabled one, eight brokers, twenty transactions) restored on an instance that accepts LIBREFOLIO_MAX_USERS=3, real uvicorn children on Unix sockets across pending-restore, restore-commit (and, managed, restore-owner): the check says users_active 5, users_limit 3, users_over_limit 2 and carries the warning users_over_limit before credentials_from_backup; the confirmation (no account in the body) is 202, never refused; after the start every account, broker, access and transaction is there and the ledger's control totals are the source's; then workstream A's over-limit state (A5-7): an administrator and a plain user sign in and a data route answers 423 user_limit_exceeded, GET /users/over-limit lists the five active accounts (numbers, brokers owned alone, protected) for the administrator only, the full backup's routes answer the administrator; POST /users/over-limit/resolve keeping three accounts is 200 and the others are deactivated (ACCOUNT_DISABLED) with nothing deleted and the same totals; on a managed instance the owner's password is closed (link_only), the owner is protected in the choice, a choice without the owner is 422 PROTECTED_MISSING and one with her works; the real CLI restore --yes of the same backup exits 0, leaves the restore pending with ONE warning line (5 active accounts, 3 accepted) that names nobody, and the next start commits all six accounts",
        tests="Self-hosted app: check 5/3/2 + warning → confirm 202 → restart → all data → 423 → choice → resolve; managed app: owner link_only, protected, PROTECTED_MISSING, resolve; CLI: confirmed with one warning line, committed with every account",
        # PURE: every data directory and archive under tmp_path, every server a child uvicorn of the test on a Unix socket
        # under /tmp (never a TCP port), in test mode on its own data directory; the lane's data directory, database and
        # server are never read nor written.
        isolation="pure",
    )
    add_test(e2e, "all", e2e_test, test_names=False, name="All E2E Tests", desc="Run all E2E tests")
    registry["e2e"] = e2e
