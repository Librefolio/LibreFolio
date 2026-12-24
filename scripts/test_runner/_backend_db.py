"""
Database tests: create, validate, populate, fx_rates, brim, referential integrity, etc.
"""

import shutil
import sys

from backend.app.utils.runtime.migration_lock import MigrationLockBusy, migration_lock
from backend.test_scripts.test_db_config import get_test_data_dir, get_test_db_path, setup_test_database
from scripts.cli_base import pipenv_prefix

from . import _common
from ._common import (
    _build_pytest_cmd,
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


def db_create(verbose: bool = False) -> bool:
    """Create fresh database."""
    from ._server import database_file_owned_exclusively

    with database_file_owned_exclusively("creating a clean test database"):
        return _db_create_body(verbose)


def _reset_test_file_store() -> None:
    """Drop the file stores that belong to the database being replaced.

    A broker's uploaded reports live on disk, keyed by the broker's *id* —
    ``broker_reports/uploaded/broker_21/…`` — while the broker row itself lives in
    the database. Recreating the database therefore renumbers the owners of files
    that nobody deleted, and the two halves of one dataset drift apart.

    Measured on this machine before the fix: 28 brokers in the database, 308 broker
    directories on disk, 6490 files, 182 copies of the same ``generic_simple.csv``.
    Every directory numbered 1-28 was a *previous* run's broker silently
    impersonating a current one, so the import wizard listed files whose owner had
    been someone else. Tests that pick "the first file called X" then get a
    different file depending on how many runs preceded them — a shared-state
    landmine that only fires in long runs, which is the hardest kind to diagnose.

    The stores are rebuilt by ``db populate`` (``--with-reports`` / ``--with-static``)
    and the default avatars re-copy themselves at startup, so clearing costs nothing.
    """
    test_data_dir = get_test_data_dir()
    for name in ("broker_reports", "custom-uploads"):
        target = test_data_dir / name

        # Never let a path bug reach outside the test data directory.
        if not target.resolve().is_relative_to(test_data_dir.resolve()):
            print_error(f"Refusing to clear {target}: outside the test data directory")
            continue

        if not target.exists():
            continue

        file_count = sum(1 for p in target.rglob("*") if p.is_file())
        shutil.rmtree(target)
        print_success(f"Test file store cleared: {name} ({file_count} file(s))")

    # The attempts the lane's server counted (services/platform/attempt_store.py) name accounts of the database being
    # replaced: left there, one run's limits would refuse the next run's requests.
    for suffix in ("", "-wal", "-shm"):
        (test_data_dir / f"attempt_limits.sqlite3{suffix}").unlink(missing_ok=True)


def _db_create_body(verbose: bool = False) -> bool:
    print_section("Database Creation")

    setup_test_database()

    test_db_path = get_test_db_path()
    print_info(f"This test operates on: {test_db_path}")
    print_info("The backend server is NOT used in this test")

    # The precondition is checked *before* the destructive step, not by the
    # migration that follows it. `dev.py db upgrade` refuses to run while a
    # server holds the test port — correct, but by then the file would already be
    # gone, and the run would continue against a database with no tables.
    # Measured on `all-backend`: 13 failures and 116 `no such table: users`
    # errors, none of which named the cause. The caller now steps the shared
    # backend aside, so this guard should no longer fire — it stays because the
    # order it enforces (check, then destroy) is the point.
    from scripts.cli_base import check_server_running, get_test_server_port

    if not check_server_running("creating a clean test database", port=get_test_server_port()):
        print_error("Test database creation aborted — the database was left untouched")
        return False

    # The lock of the migrations: never delete the file under a server that is creating it. Released before
    # ``dev.py db upgrade`` below, which takes it itself: held here, the two would wait for each other for ever.
    try:
        with migration_lock(test_db_path, wait=False):
            if test_db_path.exists():
                print_warning(f"Removing existing test database: {test_db_path}")
                test_db_path.unlink()
                print_success("Test database removed")
            else:
                print_info("No existing test database found")
    except MigrationLockBusy:
        print_error("Nothing deleted: another LibreFolio process is creating or migrating this database")
        return False

    # The files on disk are keyed by database ids, so they are part of the database
    # being replaced — not a separate cache that may outlive it.
    _reset_test_file_store()

    print("\nCreating fresh test database from migrations...")
    success = run_command([sys.executable, "dev.py", "db", "upgrade", str(test_db_path)], "Create database via Alembic migrations", verbose=verbose)

    if success:
        if test_db_path.exists():
            print_success(f"Test database created successfully: {test_db_path}")
            print_info(f"Database file size: {test_db_path.stat().st_size} bytes")
        else:
            print_error(f"Test database file not found at: {test_db_path}")
            print_error("Migration succeeded but database file was not created")
            success = False
    else:
        print_error("Test database creation failed")

    return success


def db_validate(verbose: bool = False, test_names: list = None) -> bool:
    """Validate database schema."""
    print_section("Database Schema Validation")
    print_info(f"This test operates on: {get_test_db_path()}")
    print_info("The backend server is NOT used in this test")
    print_info("Testing: Tables, Foreign Keys, Constraints, Indexes, Enums")

    cmd = _build_pytest_cmd("backend/test_scripts/test_db/db_schema_validate.py", test_names)
    cmd.insert(cmd.index("-v"), "-s")
    return run_command(cmd, "Schema validation", verbose=verbose)


def db_populate(verbose: bool = False, force: bool = False, clean: bool = False, with_static: bool = False, with_reports: bool = False) -> bool:
    """Populate database with mock data for testing."""
    print_section("Database Mock Data Population")
    print_info(f"This test operates on: {get_test_db_path()}")
    print_info("The backend server is NOT used in this test")
    print_info("⚠️  Populating MOCK DATA for testing purposes")

    if force:
        print_warning("--force flag detected: Will DELETE existing data")
    cmd = [*pipenv_prefix(), "python", "-m", "backend.test_scripts.test_db.populate_mock_data"]
    if force:
        cmd.append("--force")
    if clean:
        cmd.append("--clean")
    if with_static:
        cmd.append("--with-static")
    if with_reports:
        cmd.append("--with-reports")

    success = run_command(cmd, "Mock data population", verbose=verbose)

    if not success and not verbose:
        print_warning("\n💡 Hint: Database might already contain data")
        print_info("   Run with -v to see detailed error:")
        print_info("     dev.py test -v db populate")
        print_info("   Or use --force to delete and recreate:")
        print_info("     dev.py test db populate --force")

    return success


def db_fx_rates(verbose: bool = False, test_names: list = None) -> bool:
    """Test FX rates persistence in database."""
    print_section("DB Test: FX Rates Persistence")
    print_info(f"This test operates on: {get_test_db_path()} (test database)")
    print_info("Testing: Fetch rates, Persist to DB, Overwrite, Idempotency, Constraints")

    cmd = _build_pytest_cmd("backend/test_scripts/test_db/test_fx_rates_persistence.py", test_names)
    return run_command(cmd, "FX rates persistence tests", verbose=verbose)


def db_brim(verbose: bool = False, test_names: list = None) -> bool:
    """Test BRIM database operations."""
    print_section("DB Test: BRIM Asset Search & Duplicate Detection")
    print_info(f"This test operates on: {get_test_db_path()} (test database)")
    print_info("Testing: Asset candidate search, duplicate detection")
    print_info("Tests: ISIN/ticker search, confidence levels, auto-selection")

    cmd = _build_pytest_cmd("backend/test_scripts/test_db/test_brim_db.py", test_names)
    return run_command(cmd, "BRIM database tests", verbose=verbose)


def db_brim_bulk(verbose: bool = False, test_names: list = None) -> bool:
    """Test that the bulk candidate search agrees with the per-asset one."""
    print_section("DB Test: BRIM Bulk Candidate Search")
    print_info(f"This test operates on: {get_test_db_path()} (test database)")
    print_info("Testing: bulk vs per-asset equivalence, dual-ISIN bonds, '%' in names")

    cmd = _build_pytest_cmd("backend/test_scripts/test_db/test_brim_bulk_candidates.py", test_names)
    return run_command(cmd, "BRIM bulk candidate tests", verbose=verbose)


def db_populate_reset(verbose: bool = False, test_names: list = None) -> bool:
    """Test that populate --force leaves no BRIM files of a database it deleted."""
    print_section("DB Test: Populate Resets Broker Reports")
    print_info("This test works in temporary directories only: the test database and data dir are not touched")
    print_info("Testing: reset_broker_reports — the data-dir guard, what is emptied and what is kept")

    cmd = _build_pytest_cmd("backend/test_scripts/test_db/test_populate_reset.py", test_names)
    return run_command(cmd, "Populate reset tests", verbose=verbose)


def db_demo_year(verbose: bool = False, test_names: list = None) -> bool:
    """Test the year of operations the populate writes for the user «Demo»."""
    print_section("DB Test: Demo Year")
    print_info("This test works on temporary databases only: the test database is not touched")
    print_info("Testing: the rules of the year for every day, the rows of the others unchanged, what the Dashboard shows")

    cmd = _build_pytest_cmd("backend/test_scripts/test_db/test_demo_year.py", test_names)
    return run_command(cmd, "Demo year tests", verbose=verbose)


def db_autoincrement_schema(verbose: bool = False, test_names: list = None) -> bool:
    """Test that a fresh schema gives AUTOINCREMENT exactly to the census tables."""
    print_section("DB Test: AUTOINCREMENT Schema")
    print_info("This test works on temporary databases only: the test database is not touched")
    print_info("Testing: alembic upgrade head, the models and create_all agree on the AUTOINCREMENT census")

    cmd = _build_pytest_cmd("backend/test_scripts/test_db/test_autoincrement_schema.py", test_names)
    return run_command(cmd, "AUTOINCREMENT schema tests", verbose=verbose)


def db_post_migration_event_types(verbose: bool = False, test_names: list = None) -> bool:
    """Test the post-migration fix event_types, and the row-count changes a fix declares, on temporary databases at head (E1c)."""
    print_section("DB Test: Post-Migration Fix — Event Types")
    print_info("This test works on temporary databases only: the test database is not touched")
    print_info("Testing: declared row-count changes checked exactly, event types corrected when trimming and upper-casing makes them valid, deleted otherwise with their transactions unlinked, outcome and checks, dry run and its warning, one log line per row, rollback")

    cmd = _build_pytest_cmd("backend/test_scripts/test_db/test_post_migration_event_types.py", test_names)
    return run_command(cmd, "Post-migration event types tests", verbose=verbose)


def db_post_migration(verbose: bool = False, test_names: list = None) -> bool:
    """Test the post-migration fixes on temporary databases (a 1.1 install upgraded to head)."""
    print_section("DB Test: Post-Migration Fixes")
    print_info("This test works on temporary databases and data dirs only: the test database is not touched")
    print_info("Testing: detection, backup, AUTOINCREMENT conversion, orphan broker folders, rollback, dry run, offline script, concurrent runs, duration in the log, lock file (no link followed, created 0o600)")

    cmd = _build_pytest_cmd("backend/test_scripts/test_db/test_post_migration.py", test_names)
    return run_command(cmd, "Post-migration fix tests", verbose=verbose)


def db_bootstrap_race(verbose: bool = False, test_names: list = None) -> bool:
    """Test two processes bootstrapping one new database together (two uvicorn workers at startup, train 4 of 1.5)."""
    print_section("DB Test: Bootstrap Race")
    print_info("This test works on a temporary data directory only: the test database is not touched")
    print_info("Testing: two processes on an empty data dir both end without an error, Alembic runs once, one revision (the head), the lock beside the database created 0o600")

    cmd = _build_pytest_cmd("backend/test_scripts/test_db/test_database_bootstrap_concurrency.py", test_names)
    return run_command(cmd, "Bootstrap race tests", verbose=verbose)


def db_bootstrap_half_made(verbose: bool = False, test_names: list = None) -> bool:
    """Test the start after a first start killed while it created the tables (release 1.5)."""
    print_section("DB Test: Bootstrap Half Made")
    print_info("This test works on temporary data directories only: the test database is not touched")
    print_info("Testing: an empty alembic_version and no row but the app's own settings are made again; any other row keeps the database byte for byte; a real SIGKILL in migration 001; an orphaned Alembic keeps the lock, no other child does")

    cmd = _build_pytest_cmd("backend/test_scripts/test_db/test_database_bootstrap_half_made.py", test_names)
    return run_command(cmd, "Bootstrap half made tests", verbose=verbose)


def db_commands_migration_lock(verbose: bool = False, test_names: list = None) -> bool:
    """Test that the commands that write the schema take the lock a server's start takes (release 1.5)."""
    print_section("DB Test: Commands Migration Lock")
    print_info("This test works on temporary data directories only: the test database is not touched")
    print_info("Testing: with the lock taken, dev.py db upgrade waits, downgrade, create-clean and the runner's own creation refuse; Alembic inherits it; a symbolic link in its place; Ctrl+C while it waits")

    cmd = _build_pytest_cmd("backend/test_scripts/test_db/test_db_commands_migration_lock.py", test_names)
    return run_command(cmd, "Commands migration lock tests", verbose=verbose)


def db_migration_refusal_report(verbose: bool = False, test_names: list = None) -> bool:
    """Test what an operator reads last when the upgrade refuses or fails: at the server's start and at alembic upgrade."""
    print_section("DB Test: Upgrade Refusal Report")
    print_info("This test works on temporary data directories only: the test database is not touched")
    print_info("Testing: a refused start and a refused upgrade end on why, what to type and the guide; a newer database and a locked file say their reason, no command; no e-mail address")

    cmd = _build_pytest_cmd("backend/test_scripts/test_db/test_migration_refusal_report.py", test_names)
    return run_command(cmd, "Upgrade refusal report tests", verbose=verbose)


def db_integrity_check(verbose: bool = False, test_names: list = None) -> bool:
    """Test dev.py db check --integrity on temporary databases (B6-1, B-56)."""
    print_section("DB Test: Database Integrity Check")
    print_info("This test works on temporary databases only: the test database is not touched")
    print_info("Testing: integrity, foreign keys, text that is not UTF-8 by table and rowid (never the content), the revision, exit codes, read-only, the dev.py wiring")

    cmd = _build_pytest_cmd("backend/test_scripts/test_db/test_db_integrity_check.py", test_names)
    return run_command(cmd, "Database integrity check tests", verbose=verbose)


def db_commands_right_database(verbose: bool = False, test_names: list = None) -> bool:
    """Test that dev.py db without a path names, checks and replaces the database its commands open (release 1.5)."""
    print_section("DB Test: Commands Right Database")
    print_info("This test works on temporary data directories only: the test database is not touched")
    print_info("Testing: dev.py db check, currencies, current, migrate, upgrade, downgrade and create-clean with LIBREFOLIO_TEST_MODE on and off, in the shell and in .env: the database printed, the server's port looked at, the other database left alone")

    cmd = _build_pytest_cmd("backend/test_scripts/test_db/test_db_commands_right_database.py", test_names)
    return run_command(cmd, "Commands right database tests", verbose=verbose)


def db_post_migration_orphan_pairs(verbose: bool = False, test_names: list = None) -> bool:
    """Test the post-migration fix orphan_pair_halves on temporary databases at head (N1b-2)."""
    print_section("DB Test: Post-Migration Fix — Orphan Pair Halves")
    print_info("This test works on temporary databases only: the test database is not touched")
    print_info("Testing: lone halves converted as a split leaves them, giving TRANSFER legs and unreadable rows left, outcome and checks, dry run and its warning, one log line per row, rollback")

    cmd = _build_pytest_cmd("backend/test_scripts/test_db/test_post_migration_orphan_pairs.py", test_names)
    return run_command(cmd, "Post-migration orphan pair halves tests", verbose=verbose)


def db_migration_005(verbose: bool = False, test_names: list = None) -> bool:
    """Test migration 005_release_1_3_0_schema, the 1.3 migrations in one (H-57), on temporary databases only."""
    print_section("DB Test: Migration 005 (release 1.3 schema)")
    print_info("This test works on temporary databases only: the test database is not touched")
    print_info("Testing: equal to the retired chain's frozen schema; 1.2 data upgraded; duplicate addresses stop it before the email index, and set-email works; 13 redundant indexes gone, every UNIQUE refusing; models = migration; downgrade; idempotence")

    cmd = _build_pytest_cmd("backend/test_scripts/test_db/test_migration_005_release_1_3.py", test_names)
    return run_command(cmd, "Migration 005 tests", verbose=verbose)


def db_migration_006_asset_profile(verbose: bool = False, test_names: list = None) -> bool:
    """Test the asset_profile step of migration 006_release_1_4_0_schema (project 68, lot A2), on temporary databases only."""
    print_section("DB Test: Migration 006, step asset_profile")
    print_info("This test works on temporary databases only: the test database is not touched")
    print_info(
        "Testing: asset_profile_updates and asset_enrichers as the contract states them; FKs at work; 1.3 data kept; models = migration; downgrade; idempotence; the profile reads use the index; no redundant index; A4: the legacy copy of classification_params and its downgrade; step drop_classification_params (D7b): the column dropped after the copy, added back last on the way down"
    )

    cmd = _build_pytest_cmd("backend/test_scripts/test_db/test_migration_006_asset_profile.py", test_names)
    return run_command(cmd, "Migration 006 asset profile tests", verbose=verbose)


def db_migration_006_call_counters(verbose: bool = False, test_names: list = None) -> bool:
    """Test the plugin_call_counters step of migration 006_release_1_4_0_schema (project 76, lot U1), on temporary databases only."""
    print_section("DB Test: Migration 006, step plugin_call_counters")
    print_info("This test works on temporary databases only: the test database is not touched")
    print_info("Testing: plugin_call_counters as the contract states it (composite key, no FK/CHECK/extra index, no AUTOINCREMENT); 1.3 data kept; models = migration; downgrade and up again; idempotence; no redundant index")

    cmd = _build_pytest_cmd("backend/test_scripts/test_db/test_migration_006_call_counters.py", test_names)
    return run_command(cmd, "Migration 006 call counters tests", verbose=verbose)


def db_migration_006_charge_links(verbose: bool = False, test_names: list = None) -> bool:
    """Test the charge_links step of migration 006_release_1_4_0_schema (project 66, lot R1), on temporary databases only."""
    print_section("DB Test: Migration 006, step charge_links")
    print_info("This test works on temporary databases only: the test database is not touched")
    print_info("Testing: transactions.parent_transaction_id (INTEGER NULL, deferred self FK, partial index idx_transactions_parent) as the contract states it; deferred FK at work; 1.3 data kept, all parents NULL; models = migration; downgrade and up again; idempotence; no redundant index")

    cmd = _build_pytest_cmd("backend/test_scripts/test_db/test_migration_006_charge_links.py", test_names)
    return run_command(cmd, "Migration 006 charge links tests", verbose=verbose)


def db_migration_006_broker_profile(verbose: bool = False, test_names: list = None) -> bool:
    """Test the broker operating profile step of 006_release_1_4_0_schema (project 67, P1), on temporary databases only."""
    print_section("DB Test: Migration 006 — broker operating profile")
    print_info("This test works on temporary databases only: the test database is not touched")
    print_info("Testing: a 1.3 database gets brokers.operating_profile TEXT NULL and keeps every broker row; run again, nothing changes; a column already there; downgrade; models = migration")

    cmd = _build_pytest_cmd("backend/test_scripts/test_db/test_migration_006_broker_profile.py", test_names)
    return run_command(cmd, "Migration 006 broker profile tests", verbose=verbose)


def db_migration_007_adjusted_close(verbose: bool = False, test_names: list = None) -> bool:
    """Test the drop_adjusted_close step of 007_release_1_5_0_schema, on temporary databases only."""
    print_section("DB Test: Migration 007 — drop price_history.adjusted_close")
    print_info("This test works on temporary databases only: the test database is not touched")
    print_info("Testing: a 1.4 database loses price_history.adjusted_close and keeps every price row; run again, nothing changes; downgrade adds it back empty and last; models = migration")

    cmd = _build_pytest_cmd("backend/test_scripts/test_db/test_migration_007_adjusted_close.py", test_names)
    return run_command(cmd, "Migration 007 adjusted close tests", verbose=verbose)


def db_migration_007_token_sent_at(verbose: bool = False, test_names: list = None) -> bool:
    """Test the account_token_sent_at step of 007_release_1_5_0_schema, on temporary databases only."""
    print_section("DB Test: Migration 007 — account_tokens.sent_at")
    print_info("This test works on temporary databases only: the test database is not touched")
    print_info("Testing: a 1.4 database gets account_tokens.sent_at DATETIME NULL and keeps every token row; run again, nothing changes; downgrade drops it; models = migration")

    cmd = _build_pytest_cmd("backend/test_scripts/test_db/test_migration_007_token_sent_at.py", test_names)
    return run_command(cmd, "Migration 007 token sent_at tests", verbose=verbose)


def db_migration_007_user_identities(verbose: bool = False, test_names: list = None) -> bool:
    """Test the user_identities step of 007_release_1_5_0_schema, on temporary databases only."""
    print_section("DB Test: Migration 007 — user_identities")
    print_info("This test works on temporary databases only: the test database is not touched")
    print_info("Testing: a 1.4 database gets the empty table and keeps every account; one identity per account, one link per provider, gone with the account; run again, nothing changes; downgrade drops it; models = migration")

    cmd = _build_pytest_cmd("backend/test_scripts/test_db/test_migration_007_user_identities.py", test_names)
    return run_command(cmd, "Migration 007 user identities tests", verbose=verbose)


def db_migration_007_seen_admin_notices(verbose: bool = False, test_names: list = None) -> bool:
    """Test the seen_admin_notices step of 007_release_1_5_0_schema, on temporary databases only."""
    print_section("DB Test: Migration 007 — users.seen_admin_notices")
    print_info("This test works on temporary databases only: the test database is not touched")
    print_info("Testing: a 1.4 database gets users.seen_admin_notices TEXT NULL and keeps every account; run again, nothing changes; downgrade drops it; models = migration")

    cmd = _build_pytest_cmd("backend/test_scripts/test_db/test_migration_007_seen_admin_notices.py", test_names)
    return run_command(cmd, "Migration 007 seen_admin_notices tests", verbose=verbose)


def db_models_match_migrations(verbose: bool = False, test_names: list = None) -> bool:
    """Test that create_all builds every table as alembic upgrade head does, on temporary databases only."""
    print_section("DB Test: Models = migrations, every table")
    print_info("This test works on temporary databases only: the test database is not touched")
    print_info("Testing: every table built by create_all and by upgrade head alike: columns, types, foreign keys with ON DELETE, indexes, unique column sets, CHECKs, server defaults")

    cmd = _build_pytest_cmd("backend/test_scripts/test_db/test_models_match_migrations.py", test_names)
    return run_command(cmd, "Models match migrations tests", verbose=verbose)


def db_session_pragmas(verbose: bool = False, test_names: list = None) -> bool:
    """Test the pragmas every SQLAlchemy engine's connection gets (set_sqlite_pragma, H-51): trusted_schema off first, the schema reset last."""
    print_section("DB Test: Session Pragmas (trusted_schema off)")
    print_info("This test works on temporary databases only: the test database is not touched")
    print_info("Testing: trusted_schema 0 on sync and async connections, an archive's DEFAULT calling SQLAlchemy's Python regexp or floor refused at the insert and a CHECK calling regexp at the first statement, built-ins and top-level SQL unchanged, the other pragmas as before")
    cmd = _build_pytest_cmd("backend/test_scripts/test_db/test_session_pragmas.py", test_names)
    return run_command(cmd, "Session pragma tests", verbose=verbose)


def db_numeric_truncation(verbose: bool = False, test_names: list = None) -> bool:
    """Test Numeric column truncation behavior."""
    print_section("DB Test: Numeric Column Truncation")
    print_info("Testing all Numeric columns in database")
    print_info("Tests: Helper functions, DB truncation, No false updates")

    cmd = _build_pytest_cmd("backend/test_scripts/test_db/test_numeric_truncation.py", test_names)
    return run_command(cmd, "Numeric truncation tests", verbose=verbose)


def db_test_referential_integrity(verbose: bool = False, test_names: list = None) -> bool:
    """Test ALL database referential integrity constraints."""
    print_section("DB Test: Referential Integrity (CASCADE, RESTRICT, UNIQUE, CHECK)")
    print_info("Comprehensive test suite for ALL foreign key behaviors and constraints")
    print_info("Tests: CASCADE (7), Transaction↔CashMovement (3), UNIQUE (4), CHECK (4)")

    cmd = _build_pytest_cmd("backend/test_scripts/test_db/test_db_referential_integrity.py", test_names)
    cmd.insert(cmd.index("-v"), "-s")
    return run_command(cmd, "Database referential integrity tests", verbose=verbose)


def db_model_validators(verbose: bool = False, test_names: list = None) -> bool:
    """Test Pydantic/SQLModel field validators on DB models."""
    print_section("DB Test: Model Validators")
    print_info("Testing: Currency validation, ISIN/ticker normalization, FxRoute properties")
    cmd = _build_pytest_cmd("backend/test_scripts/test_db/test_model_validators.py", test_names)
    return run_command(cmd, "Model validator tests", verbose=verbose)


def db_asset_merge(verbose: bool = False, test_names: list = None) -> bool:
    """Test folding one asset into another (duplicate repair)."""
    print_section("DB Test: Asset Merge")
    print_info("Testing: transaction/price/event migration, identifier union, FK traps (RESTRICT, CASCADE)")
    cmd = _build_pytest_cmd("backend/test_scripts/test_db/test_asset_merge.py", test_names)
    return run_command(cmd, "Asset merge tests", verbose=verbose)


def db_all(verbose: bool = False) -> bool:
    """Run all database tests in sequence."""
    from ._registry import TEST_REGISTRY

    db_order = [
        "post-migration-event-types",  # temporary databases only: needs none of the steps below
        "session-pragmas",  # temporary databases only too
        "bootstrap-race",  # a temporary data directory only
        "bootstrap-half-made",  # temporary data directories only
        "commands-migration-lock",  # temporary data directories only
        "migration-refusal-report",  # temporary data directories only
        "create",
        "validate",
        "numeric-truncation",
        "populate",
        "populate-reset",
        "demo-year",  # temporary databases only
        "autoincrement-schema",
        "post-migration",
        "post-migration-orphan-pairs",
        "integrity-check",
        "commands-right-database",  # temporary data directories only
        "migration-005",
        "migration-006-asset-profile",
        "migration-006-call-counters",
        "migration-006-charge-links",
        "migration-006-broker-profile",
        "migration-007-adjusted-close",
        "migration-007-token-sent-at",
        "migration-007-seen-admin-notices",
        "migration-007-user-identities",
        "models-match-migrations",
        "referential-integrity",
        "fx-rates",
        "brim",
        "brim-bulk",
        "asset-merge",
        "model-validators",
    ]

    tests = []
    for action in db_order:
        if action in TEST_REGISTRY["db"]:
            info = TEST_REGISTRY["db"][action]
            func = info["func"]
            name = info.get("name", action)
            if action == "populate":
                tests.append((name, lambda v=verbose: db_populate(verbose=v, force=True)))
            else:
                tests.append((name, lambda f=func, v=verbose: f(verbose=v)))

    return _run_test_suite(
        suite_name="Database Tests",
        tests=tests,
        verbose=verbose,
        info_msgs=[
            "Testing the database layer (SQLite file)",
            "Backend server is NOT required for these tests",
            f"Target: {get_test_db_path()}",
        ],
        summary_title="Database Test Summary",
        resume=_common._RESUME_MODE,
    )


def populate_registry(registry: dict) -> None:
    """Register all database test entries."""
    cat = make_category(
        help_text="Database layer tests (schema, constraints, persistence)",
        description="""
Database Layer Tests

Tests for the SQLite database layer:
  • Create database from migrations
  • Validate schema (tables, FKs, constraints, indexes)
  • Populate with mock data
  • FX rates persistence
  • BRIM asset search & duplicate detection
  • Asset merge (duplicate repair)
  • Referential integrity (CASCADE, RESTRICT, UNIQUE, CHECK)

Note: No backend server required. Tests operate directly on test DB.
""",
    )
    add_test(cat, "create", db_create, test_names=False, name="Create Database", desc="Create fresh test database from migrations", prereq="None")
    add_test(cat, "validate", db_validate, name="Validate Schema", desc="Check tables, foreign keys, constraints, indexes", prereq="Database created")
    add_test(cat, "populate", db_populate, test_names=False, name="Populate Mock Data", desc="Insert test data (use --force to recreate)", prereq="Database created", note="Use --force --clean for fresh state")
    add_test(cat, "fx-rates", db_fx_rates, name="FX Rates Persistence", desc="Test rate fetching and DB persistence", prereq="Database created")
    add_test(cat, "brim", db_brim, name="BRIM DB Tests", desc="Asset candidate search, duplicate detection", prereq="Database populated")
    add_test(cat, "brim-bulk", db_brim_bulk, name="BRIM Bulk Candidates", desc="Bulk candidate search matches the per-asset one", prereq="Database created", tests="4 equivalence tests")
    add_test(cat, "populate-reset", db_populate_reset, name="Populate Resets Broker Reports", desc="populate --force empties broker_reports under the deleted DB's data dir, nothing else", prereq="None (temporary directories)")
    add_test(cat, "demo-year", db_demo_year, name="Demo Year", desc="The year of operations of the user «Demo»: its rules whatever the day, the other users' rows unchanged, the figures the Dashboard shows", prereq="None (temporary databases)")
    add_test(cat, "autoincrement-schema", db_autoincrement_schema, name="AUTOINCREMENT Schema", desc="A fresh schema, the models and create_all give AUTOINCREMENT exactly to the census tables", prereq="None (temporary databases)")
    add_test(
        cat,
        "post-migration-event-types",
        db_post_migration_event_types,
        name="Post-Migration Event Types",
        desc="event_types: asset event types corrected when trimming and upper-casing makes them valid, deleted otherwise with their transactions unlinked; declared row-count changes checked exactly; dry run, log lines, rollback",
        prereq="None (temporary databases)",
    )
    add_test(
        cat,
        "post-migration",
        db_post_migration,
        name="Post-Migration Fixes",
        desc='Ordered fixes after alembic upgrade head: AUTOINCREMENT conversion, orphan broker folders, rollback; the run lock refuses a symlink and is created 0o600; B-36 (17): table names a database brings quoted (x"y, a" WHERE 1 --): the pending fix applied, its row counts holding them, no OperationalError',
        prereq="None (temporary databases)",
    )
    add_test(
        cat,
        "bootstrap-race",
        db_bootstrap_race,
        name="Bootstrap Race",
        desc="Two processes call ensure_database_exists on one empty data dir together (two workers at startup): both end without an error, alembic upgrade head runs once, one revision (the head), <db>.migrate.lock beside the database, 0o600",
        prereq="None (temporary data directory)",
        isolation="pure",
    )
    add_test(
        cat,
        "bootstrap-half-made",
        db_bootstrap_half_made,
        name="Bootstrap Half Made",
        desc="The start after a first start killed in migration 001: a half-made database holding no row but the app's own settings is made again, any other is left byte for byte with a reason in the log; a real SIGKILL; the lock stays with an orphaned Alembic and with no other child",
        prereq="None (temporary data directories)",
        isolation="pure",
    )
    add_test(
        cat,
        "commands-migration-lock",
        db_commands_migration_lock,
        name="Commands Migration Lock",
        desc="dev.py db upgrade waits for the lock of a server that starts, downgrade and create-clean refuse without touching a byte and say what to run again, the runner's creation refuses too; their Alembic keeps the lock when dev.py is killed; each works and frees it otherwise",
        prereq="None (temporary data directories)",
        isolation="pure",
    )
    add_test(
        cat,
        "migration-refusal-report",
        db_migration_refusal_report,
        name="Upgrade Refusal Report",
        desc="A start and an alembic upgrade that fail end on plain lines: did not start, why, what to type, the guide; other failures give their short reason and no command; no e-mail address",
        prereq="None (temporary data directories)",
        isolation="pure",
    )
    add_test(
        cat,
        "integrity-check",
        db_integrity_check,
        name="Database Integrity Check",
        desc="db check --integrity: integrity_check, foreign_key_check, text that is not UTF-8 named by table and rowid, the Alembic revision; exit 0/1/2; the file untouched",
        prereq="None (temporary databases)",
        isolation="pure",
    )
    add_test(
        cat,
        "commands-right-database",
        db_commands_right_database,
        name="Commands Right Database",
        desc="dev.py db without a path, LIBREFOLIO_TEST_MODE on or off, the shell winning over .env: the database printed is the one the command opens, the server's port looked at is that database's, and the other database is never touched (create-clean deleted the production one)",
        prereq="None (temporary data directories)",
        isolation="pure",
    )
    add_test(
        cat,
        "post-migration-orphan-pairs",
        db_post_migration_orphan_pairs,
        name="Post-Migration Orphan Pair Halves",
        desc="orphan_pair_halves: the lone halves older broker deletions left become standalone rows; giving TRANSFER legs and unreadable rows left; dry run, log lines, rollback",
        prereq="None (temporary databases)",
    )
    # PURE: every database is a private file under tmp_path. Alembic runs in-process with -x sqlalchemy.url= pointing at
    # it, and a connect listener refuses any other file while it runs: no lane database, no server, nothing shared.
    add_test(
        cat,
        "migration-005",
        db_migration_005,
        name="Migration 005 Release 1.3 Schema",
        desc="005_release_1_3_0_schema (H-57: the unreleased 1.3 migrations in one, variant V4): equal to the schema the retired chain left (frozen); 1.2 data upgraded; duplicate addresses stop it before the unique index, as the retired 009 did, and the remedy works; the 13 redundant indexes gone, every UNIQUE still refusing; models = migration; downgrade; idempotence",
        prereq="None (temporary databases)",
        isolation="pure",
    )
    # PURE: as migration-005, every database is a private file under tmp_path, Alembic in-process on it alone.
    add_test(
        cat,
        "migration-006-asset-profile",
        db_migration_006_asset_profile,
        name="Migration 006 Asset Profile",
        desc="006_release_1_4_0_schema, step asset_profile (project 68, A2): asset_profile_updates and asset_enrichers with their columns, FKs (CASCADE, SET NULL) and the one index; a populated 1.3 database keeps its rows; models = migration; downgrade and up again; idempotence; the profile reads search through the index; no redundant index; step asset_profile_legacy_copy (A4): classification_params copied as legacy rows (description, geography, sector; JSON numbers and strings; the voices today's rules refuse skipped, the others kept), read_on the upgrade day in scheduler_timezone (UTC without a valid one), one created_at, nothing added when run again, downgrade rebuilds the column from the last rows; step drop_classification_params (D7b): no column at 006, the model neither, the copy before the drop; back at 005 the column last, TEXT, nullable",
        prereq="None (temporary databases)",
        isolation="pure",
    )
    # PURE: as migration-006-asset-profile, every database is a private file under tmp_path, Alembic in-process on it alone.
    add_test(
        cat,
        "migration-006-call-counters",
        db_migration_006_call_counters,
        name="Migration 006 Call Counters",
        desc="006_release_1_4_0_schema, step plugin_call_counters (project 76, U1): the table with its columns, the composite primary key (family, plugin_code), no FK, CHECK, extra index or AUTOINCREMENT; a populated 1.3 database keeps its rows; models = migration; downgrade and up again; the upgrade run again, finding the table, and the downgrade finding it gone all complete; no redundant index",
        prereq="None (temporary databases)",
        isolation="pure",
    )
    # PURE: as migration-006-call-counters, every database is a private file under tmp_path, Alembic in-process on it alone.
    add_test(
        cat,
        "migration-006-charge-links",
        db_migration_006_charge_links,
        name="Migration 006 Charge Links",
        desc="006_release_1_4_0_schema, step charge_links (project 66, R1): transactions.parent_transaction_id INTEGER NULL with a self foreign key (NO ACTION, DEFERRABLE INITIALLY DEFERRED: a missing parent or a parent deleted under a child fails at commit, parent and child deleted together commit) and the partial index idx_transactions_parent searched by IN lookups; idx_transactions_related unchanged; a populated 1.3 database keeps its rows, every transaction without a parent; models = migration; downgrade and up again; the upgrade run again, finding the column without the index, and the downgrade finding it gone all complete; no redundant index",
        prereq="None (temporary databases)",
        isolation="pure",
    )
    # PURE: as migration-006-charge-links, every database is a private file under tmp_path, Alembic in-process on it alone.
    add_test(
        cat,
        "migration-006-broker-profile",
        db_migration_006_broker_profile,
        name="Migration 006 Broker Operating Profile",
        desc="006_release_1_4_0_schema, step «broker operating profile» (project 67, P1): a 1.3 database gets brokers.operating_profile TEXT NULL with every broker row kept; idempotent; a column already there; downgrade drops it and keeps the rows; models = migration",
        prereq="None (temporary databases)",
        isolation="pure",
    )
    # PURE: as migration-006-broker-profile, every database is a private file under tmp_path, Alembic in-process on it alone.
    add_test(
        cat,
        "migration-007-adjusted-close",
        db_migration_007_adjusted_close,
        name="Migration 007 Drop Adjusted Close",
        desc="007_release_1_5_0_schema, step drop_adjusted_close: a 1.4 database loses price_history.adjusted_close with every price row kept; idempotent; downgrade adds it back empty and last; models = migration",
        prereq="None (temporary databases)",
        isolation="pure",
    )
    # PURE: as migration-007-adjusted-close, every database is a private file under tmp_path, Alembic in-process on it alone.
    add_test(
        cat,
        "migration-007-token-sent-at",
        db_migration_007_token_sent_at,
        name="Migration 007 Token sent_at",
        desc="007_release_1_5_0_schema, step account_token_sent_at (OD-C6): a 1.4 database gets account_tokens.sent_at, DATETIME, nullable and empty, with every token row kept; idempotent; downgrade drops it; models = migration",
        prereq="None (temporary databases)",
        isolation="pure",
    )
    # PURE: as migration-007-adjusted-close, every database is a private file under tmp_path, Alembic in-process on it alone.
    add_test(
        cat,
        "migration-007-user-identities",
        db_migration_007_user_identities,
        name="Migration 007 User identities",
        desc="007_release_1_5_0_schema, step user_identities (OD-1): a 1.4 database gets the empty table with every account kept; (issuer, subject) and (user_id, issuer) unique, deleted with the account, both lookups on the constraints' indexes; idempotent; downgrade drops it; models = migration",
        prereq="None (temporary databases)",
        isolation="pure",
    )
    # PURE: as migration-007-adjusted-close, every database is a private file under tmp_path, Alembic in-process on it alone.
    add_test(
        cat,
        "migration-007-seen-admin-notices",
        db_migration_007_seen_admin_notices,
        name="Migration 007 Seen admin notices",
        desc="007_release_1_5_0_schema, step seen_admin_notices (CF-7e): a 1.4 database gets users.seen_admin_notices, TEXT, nullable and empty, with every account kept; idempotent; downgrade drops it; models = migration",
        prereq="None (temporary databases)",
        isolation="pure",
    )
    # PURE: two private files under tmp_path, one by Alembic in-process on it alone, one by create_all.
    add_test(
        cat,
        "models-match-migrations",
        db_models_match_migrations,
        name="Models Match Migrations",
        desc="Every table built by create_all as by alembic upgrade head: columns and nullability, declared types, foreign keys with ON DELETE, indexes, unique column sets, CHECK texts, server defaults; the migrations are the truth",
        prereq="None (temporary databases)",
        isolation="pure",
    )
    add_test(
        cat,
        "session-pragmas",
        db_session_pragmas,
        name="Session Pragmas",
        desc="H-51: set_sqlite_pragma (db/session.py, every SQLAlchemy engine of the process) turns trusted_schema off first and resets the schema last (writable_schema=RESET, read again once SQLAlchemy has registered its Python regexp and floor): an archive's DEFAULT calling regexp or floor refused at the insert, a CHECK calling regexp at the first statement, instead of running them; built-ins in the schema (lower() of ux_users_email_lower), a database at the head and top-level SQL unchanged; foreign_keys, WAL and busy_timeout as before; sync and async engines",
        prereq="None (temporary databases)",
        isolation="pure",
    )
    add_test(cat, "asset-merge", db_asset_merge, name="Asset Merge", desc="Fold a duplicate asset into another (FK migration policies)", prereq="Database created", tests="12 merge tests")
    add_test(cat, "numeric-truncation", db_numeric_truncation, name="Numeric Truncation", desc="Test Numeric column precision behavior", prereq="Database created")
    add_test(cat, "referential-integrity", db_test_referential_integrity, name="Referential Integrity", desc="CASCADE, RESTRICT, UNIQUE, CHECK constraints", prereq="Database populated", tests="17 integrity tests")
    add_test(cat, "model-validators", db_model_validators, name="Model Validators", desc="Pydantic/SQLModel field validators", prereq="None")
    add_test(cat, "all", db_all, test_names=False, name="All DB Tests", desc="Run all database tests in order")
    registry["db"] = cat
