"""The database at startup: created or migrated to the head revision, then the repairs that cannot be migrations.

Owner: workstream H (platform). Moved out of ``main.py`` as it was (CP2b). The head revision now comes from
``readiness.alembic_head_revision()``, the one reader of it; the warning it used to log when the head cannot be read is
logged here. ``app_lifespan.py`` runs both functions at startup; the test scripts call ``ensure_database_exists()``.
"""

import contextlib
import os
import sqlite3
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

try:
    import fcntl
except ImportError:  # pragma: no cover - not POSIX
    fcntl = None  # type: ignore[assignment]

from backend.app.config import PROJECT_ROOT, get_data_dir, get_settings
from backend.app.db.post_migration import configured_sqlite_path, run_post_migration_fixes
from backend.app.logging_config import get_logger
from backend.app.schemas.settings import GLOBAL_SETTINGS_DEFAULTS
from backend.app.services.platform.readiness import alembic_head_revision
from backend.app.utils.runtime.upgrade_report import NOT_STARTED, body_of, compose, failure_body, print_when_the_process_ends, split_report

logger = get_logger(__name__)

#: What to do by hand with a database without a revision that this module may not rebuild.
_BY_HAND = "Stop the server. New install: move the database file elsewhere, with its -wal and -shm files if there are any, then start again. Otherwise restore a backup."


def ensure_database_exists():
    """
    Ensure database exists and is migrated.

    Creates the schema from scratch when the DB file is missing/empty/corrupted,
    AND applies any pending migrations when an existing DB is behind the latest
    revision (e.g. a released install upgraded over an existing data volume, or a
    dev DB opened after a new migration was added). `alembic upgrade head` only
    runs when there is actually something to do. A database whose first creation
    was interrupted, and that holds nothing but the app's own default settings, is
    emptied and created again (``_empty_if_half_made``).

    One process at a time: the check and the migration run under ``<db file name>.migrate.lock`` beside the database
    (``_migration_lock``), so that several uvicorn workers starting together on a new database do not migrate it twice.

    This function is used by:
    - Backend server on startup (via lifespan) — covers both `./dev.py server`
      and the Docker image, since both launch the app.
    - Test scripts (db_schema_validate, populate_db)
    """
    # Get settings at call time to respect test mode
    settings = get_settings()

    # Extract database path from DATABASE_URL
    db_url = settings.DATABASE_URL
    if db_url.startswith("sqlite:///"):
        db_path_str = db_url.replace("sqlite:///", "")

        # Handle relative paths
        if not db_path_str.startswith("/"):
            # Relative path - resolve from project root
            db_path = PROJECT_ROOT / db_path_str
        else:
            db_path = Path(db_path_str)

        # Several workers start together (uvicorn --workers N), each running this at startup: one migrates, the others
        # wait for it, then read the revision again, find the head and migrate nothing.
        db_path.parent.mkdir(parents=True, exist_ok=True)
        with _migration_lock(db_path) as lock_fd:
            _bring_to_head(db_path, lock_fd)


@contextlib.contextmanager
def _migration_lock(db_path: Path) -> Iterator[int | None]:
    """Hold an exclusive lock on ``<db file name>.migrate.lock``, beside the database, until the block ends.

    Taken before the database is read, so the second worker reads it only once the first has migrated it. The file stays
    on disk: deleting it while another worker waits on it would let a third lock a new file at once. Opened with
    ``O_NOFOLLOW`` and created ``0o600``, as the post-migration lock (Z-28): a symbolic link in its place raises
    ``OSError`` before anything runs. Without ``fcntl`` (not POSIX) the workers are not serialised.

    Yields the descriptor, for the Alembic process to inherit: a server killed outright leaves that process migrating,
    and the next start must wait for it, not work on the database under it. No other child gets it (Python opens
    descriptors close-on-exec). ``None`` without ``fcntl``.
    """
    if fcntl is None:  # pragma: no cover - not POSIX
        yield None
        return
    lock_path = db_path.with_name(f"{db_path.name}.migrate.lock")
    fd = os.open(lock_path, os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            logger.info("Waiting for another process to finish creating or migrating the database", lock=str(lock_path))
            fcntl.flock(fd, fcntl.LOCK_EX)
        try:
            yield fd
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
    finally:
        os.close(fd)


def _quoted(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def _why_not_empty(conn: sqlite3.Connection, tables: list[str]) -> tuple[str, str] | None:
    """``None`` when ``tables`` hold only what the app writes by itself, else a reason code and the table it was found in.

    What the app writes by itself: the default settings, which a start seeds even in a half-made database. A setting
    with another value or type, one this version does not know or one an account saved is somebody's.
    """
    for table in tables:
        if table != "global_settings" and conn.execute(f"SELECT EXISTS (SELECT 1 FROM {_quoted(table)})").fetchall() != [(0,)]:
            return "rows", table
    if "global_settings" in tables:
        for key, value, value_type, saved_by in conn.execute("SELECT key, value, value_type, updated_by_user_id FROM global_settings").fetchall():
            default = GLOBAL_SETTINGS_DEFAULTS.get(key)
            if default is None or (value, value_type) != (default["value"], default["type"]) or saved_by is not None:
                return "settings_changed", "global_settings"
    return None


def _empty_if_half_made(db_path: Path) -> bool:
    """Drop everything from a database whose first creation was interrupted, if nothing can be lost; True when dropped.

    ``001_initial`` creates its tables one by one, each saved at once, and the revision is written after them: a process
    killed in between leaves some tables and an ``alembic_version`` without a row. Alembic cannot go on from there
    (``001`` is released, so frozen, and its ``CREATE TABLE`` meets the tables already made).

    Only when ``alembic_version`` exists and is empty, and ``_why_not_empty`` finds nothing. The check and the drops are
    one write transaction: no row can come in between, and a process killed here leaves the database as it was. The file
    stays, so a link or a mounted file keeps its place. Whatever cannot be read leaves the database untouched.
    """
    reason: tuple[str, str] | None
    cause: Exception | None = None
    try:
        with contextlib.closing(sqlite3.connect(str(db_path), isolation_level=None)) as conn:
            conn.execute("PRAGMA foreign_keys=OFF")  # a drop must not look at the rows of other tables
            conn.execute("BEGIN IMMEDIATE")
            objects = conn.execute("SELECT type, name FROM sqlite_master").fetchall()
            tables = [name for kind, name in objects if kind == "table"]
            if "alembic_version" not in tables:
                conn.execute("ROLLBACK")
                logger.warning("Database has tables but no alembic_version row; leaving schema as-is", db_path=str(db_path))
                return False
            reason = _why_not_empty(conn, tables)
            if reason is None:
                for kind in ("view", "table"):  # indexes and triggers go with their table or view
                    for name in (name for of, name in objects if of == kind and not name.startswith("sqlite_")):
                        conn.execute(f"DROP {kind.upper()} {_quoted(name)}")
                conn.execute("COMMIT")
                logger.warning(
                    "Database creation was interrupted and nothing was saved in it; creating it again",
                    db_path=str(db_path),
                    dropped_tables=len(tables),
                )
                return True
            conn.execute("ROLLBACK")
    except (sqlite3.Error, UnicodeError) as error:  # the connection's close rolls the transaction back
        reason, cause = ("unreadable", type(error).__name__), error
    logger.warning(
        "Database has tables but no revision and may hold data; leaving it as it is",
        db_path=str(db_path),
        reason=reason[0],
        found=reason[1],
        what_to_do=_BY_HAND,
        exc_info=cause,
    )
    return False


def _bring_to_head(db_path: Path, lock_fd: int | None) -> None:  # noqa: C901 — sequential DB bootstrap state checks, flag-based
    """Create the schema of a missing, empty, half-made or corrupted database, or apply the migrations it lacks; nothing at head.

    ``lock_fd``: the migration lock, which the Alembic process inherits (``_migration_lock``).
    """
    needs_migration = False  # DB must be created from scratch (missing/empty/no-tables/corrupt)
    pending_migration = False  # DB exists with a schema but is behind the latest revision
    without_revision = False  # DB has tables but no revision: half made, or not ours

    if not db_path.exists():
        logger.warning("Database file not found, running migrations", db_path=str(db_path))
        needs_migration = True
    elif db_path.stat().st_size == 0:
        logger.warning("Database file is empty (0 bytes), running migrations", db_path=str(db_path))
        needs_migration = True
    else:
        # Check if database has tables using SQLite directly

        try:
            # closing() rather than a bare connect: the close used to sit at the
            # end of the try, so the corruption branch below — the one branch
            # that is *expected* to fire — skipped it and leaked a handle to the
            # very file it was about to rebuild.
            with contextlib.closing(sqlite3.connect(str(db_path))) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT count(*) FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
                table_count = cursor.fetchone()[0]

                if table_count == 0:
                    logger.warning("Database has no tables, running migrations", db_path=str(db_path))
                    needs_migration = True
                else:
                    # DB already has a schema. Compare its current Alembic revision
                    # against the head revision in the migration scripts: if they
                    # differ, migrations were added since this DB was last opened and
                    # must be applied now. Skipping this is exactly what let a stale
                    # DB (still at 001 while 002 was pending) reach the app and crash
                    # on the first query touching a changed column.
                    try:
                        cursor.execute("SELECT version_num FROM alembic_version LIMIT 1")
                        row = cursor.fetchone()
                        db_rev = row[0] if row else None
                    except sqlite3.DatabaseError:
                        db_rev = None  # no alembic_version table

                    head_rev = alembic_head_revision()
                    if head_rev is None:
                        logger.warning("Could not determine Alembic head revision")
                    if head_rev is not None and db_rev is not None and db_rev != head_rev:
                        logger.warning(
                            "Database schema is behind head, applying pending migrations",
                            db_path=str(db_path),
                            db_revision=db_rev,
                            head_revision=head_rev,
                        )
                        pending_migration = True
                    elif db_rev is None:
                        without_revision = True
                    else:
                        logger.info(
                            f"Database initialized with {table_count} tables (schema up to date)",
                            db_path=str(db_path),
                        )

        except sqlite3.DatabaseError as e:
            logger.warning(f"Database appears corrupted, running migrations: {e}", db_path=str(db_path))
            needs_migration = True

        if without_revision:
            needs_migration = _empty_if_half_made(db_path)

    if needs_migration or pending_migration:
        # Run Alembic migrations (idempotent upgrade to head)
        try:
            alembic_ini = PROJECT_ROOT / "backend" / "alembic.ini"

            logger.info("Running Alembic migrations (upgrade head)...")
            result = subprocess.run(
                ["alembic", "-c", str(alembic_ini), "upgrade", "head"],
                cwd=PROJECT_ROOT,
                capture_output=True,
                text=True,
                pass_fds=() if lock_fd is None else (lock_fd,),
            )

            if result.returncode == 0:
                logger.info("Database schema is up to date")
            else:
                output, body = split_report(result.stderr)
                logger.error("Failed to apply database migrations", stderr=output)
                # An upgrade that failed before its own report: the last line it wrote is all there is.
                last_line = output.strip().rpartition("\n")[2]
                print_when_the_process_ends(compose(NOT_STARTED, body or failure_body(last_line)))
                sys.exit(1)

        except Exception as e:
            logger.exception("Error applying database migrations", error=str(e))
            print_when_the_process_ends(compose(NOT_STARTED, body_of(e)))
            sys.exit(1)


def run_post_migration_fixes_at_startup():
    """Run the post-migration fixes on the configured SQLite database and data dir.

    The repairs that cannot be Alembic migrations (``backend.app.db.post_migration``), right
    after them. Returns their report, or ``None`` when the run itself failed. Never raises:
    a repair that cannot run leaves the database as it was, and the server starts anyway.
    Plan ``34_accountAndIdReuse`` §2.3.
    """
    try:
        db_path = configured_sqlite_path()
        if db_path is None:
            return None
        report = run_post_migration_fixes(db_path, get_data_dir())
    except Exception as exc:  # noqa: BLE001 — startup never blocks on a repair
        logger.warning("Post-migration fixes could not run; starting normally", error=str(exc))
        return None
    if report.failed:
        logger.warning("Post-migration fixes failed; starting normally", outcomes=report.outcomes, backup=str(report.backup_path) if report.backup_path else None, errors=report.errors)
    return report
