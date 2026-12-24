"""The «data changed» mark of an instance (CLD-14): when something a backup would lose last changed.

``<data dir>/data_changed.json`` holds one UTC instant. A hosting provider's copy is fresh while this instant is not
later than the ``created_at`` of its backup job. So every doubt has one answer: a move too many costs one backup, a
move missed loses data. The file is no part of a backup, and a restore does not swap it.

Importing this module registers listeners on SQLAlchemy's ``Session`` (``db/session.py`` imports it, so every process
that reaches the database has them). A transaction that changed counted data moves the mark once it has **committed**,
and only the outermost one: what a failed or rolled back transaction wrote never happened. Every process also moves it
when it first opens the database (``mark_start``), whatever it then does. They see ORM flushes and the
insert, update and delete statements a session executes; a write on ``session.connection()``, raw ``sqlite3`` or
Alembic is not seen. What a statement cannot tell, its caller says with ``note_change``; a change outside the database
(a file) is written at once with ``mark_changed``.

Tables and columns are classified by name, so that this module imports no model: a new one is classified here, and a
test fails until it is. Nothing here ever fails a write.

The file is written synchronously, also on the event loop: a commit listener cannot ``await``. That is safe: a few
dozen bytes on the local data volume, with no ``fsync``, under a lock the writers hold for that one write only.
"""

from __future__ import annotations

import contextlib
import json
import os
import threading
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import event, inspect
from sqlalchemy.orm import Session

from backend.app.config import get_data_dir
from backend.app.logging_config import get_logger
from backend.app.utils.datetime_utils import parse_utc_instant

try:
    import fcntl
except ImportError:  # Windows: the workers of a server write one after the other in practice; the rename stays atomic
    fcntl = None  # type: ignore[assignment]

logger = get_logger(__name__)

MARK_FILE = "data_changed.json"
_KEY = "data_changed_at"
#: A file of its own: the data directory itself already holds the serving lock of the restore, shared and for good.
_LOCK_FILE = ".data_changed.lock"
#: The flag, in ``Session.info``, of a transaction that changed counted data.
_PENDING = "librefolio_data_changed"
#: The threads of one process take turns too: explicit calls come from worker threads, and they share the temporary file.
_WRITERS = threading.Lock()

#: Every change of a row counts.
COUNTED_TABLES = frozenset({"brokers", "broker_user_access", "transactions", "assets", "fx_conversion_routes", "global_settings", "plugin_system_settings", "plugin_user_settings", "user_settings"})
#: What the sources give again, or what says nothing about the user's data.
NOT_COUNTED_TABLES = frozenset({"price_history", "fx_rates", "user_onboarding_progress", "user_onboarding_step_progress", "plugin_call_counters"})
#: Some changes count: by column (``IGNORED_COLUMNS``) or by row (``_row_counts``, ``_statement_counts``).
PARTLY_COUNTED_TABLES = frozenset({"users", "asset_provider_assignments", "asset_enrichers", "account_tokens", "asset_events", "asset_profile_updates", "user_identities"})

COUNTED_COLUMNS: dict[str, frozenset[str]] = {
    "users": frozenset({"id", "username", "email", "hashed_password", "is_active", "is_superuser", "email_verified_at", "is_instance_owner", "created_at"}),
    "asset_provider_assignments": frozenset({"id", "asset_id", "provider_code", "identifier", "identifier_type", "provider_params", "created_at"}),
    "asset_enrichers": frozenset({"asset_id", "config"}),
    "user_identities": frozenset({"id", "user_id", "issuer", "subject", "created_at"}),
}
#: An update of these columns alone does not count: sign-ins and what they count, the sessions, what the account already
#: saw, the reads of the sources.
IGNORED_COLUMNS: dict[str, frozenset[str]] = {
    "users": frozenset({"login_count", "donation_popup_last_shown_at", "donation_popup_logins_since_shown", "last_seen_version", "session_version", "updated_at", "seen_admin_notices"}),
    "asset_provider_assignments": frozenset({"last_fetch_at", "updated_at"}),
    "asset_enrichers": frozenset({"state", "updated_at"}),
    "user_identities": frozenset({"last_login_at"}),
}


# =============================================================================
# The file
# =============================================================================


def read_mark(data_dir: Path | None = None) -> datetime | None:
    """The instant of the mark, aware and in UTC (one without a zone read as UTC, ``parse_utc_instant``); ``None`` when
    there is none to read. Never raises."""
    try:
        text = ((data_dir or get_data_dir()) / MARK_FILE).read_text(encoding="utf-8")
        return parse_utc_instant(json.loads(text)[_KEY])
    except (OSError, ValueError, TypeError, KeyError):
        return None


@contextlib.contextmanager
def _locked(folder: Path) -> Iterator[None]:
    """The processes of one data directory take turns, so that an older instant never replaces a newer one."""
    if fcntl is None:
        yield
        return
    fd = os.open(folder / _LOCK_FILE, os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def mark_changed(data_dir: Path | None = None) -> None:
    """The data changed now: written at once, atomically, never backwards. Never raises.

    When it cannot be written the mark is removed: no mark tells the provider to make a new copy, a stale one would
    tell it that the last copy is still good.
    """
    folder = data_dir or get_data_dir()
    temp = folder / f"{MARK_FILE}.{os.getpid()}.tmp"
    try:
        with _WRITERS, _locked(folder):
            now = datetime.now(UTC)
            current = read_mark(folder)
            if current is None or current < now:
                temp.write_text(json.dumps({_KEY: now.isoformat()}), encoding="utf-8")
                os.replace(temp, folder / MARK_FILE)
    except Exception as exc:  # noqa: BLE001 — isolation boundary: the mark never fails the write that moved it
        logger.error("The data-changed mark could not be written: it is removed, so that a new backup is made", exc_info=exc)
        for path in (temp, folder / MARK_FILE):
            with contextlib.suppress(OSError):
                path.unlink(missing_ok=True)


def mark_start(data_dir: Path | None = None) -> None:
    """A process opened the database: the mark takes this instant; a directory that does not exist gets nothing.

    Every start counts, because a process killed between a commit and the write of the mark leaves the old instant
    behind: the next start covers what it wrote.
    """
    folder = data_dir or get_data_dir()
    if folder.is_dir():
        mark_changed(folder)


def note_change(session: Any) -> None:
    """This session's transaction changed counted data in a way the listeners cannot tell: its commit moves the mark."""
    session.info[_PENDING] = True


# =============================================================================
# What counts
# =============================================================================


def _row_counts(session: Session, row: Any, change: str) -> bool:
    """Whether a flushed object counts; ``change`` is ``added``, ``changed`` or ``deleted``."""
    state = inspect(row)
    table = state.mapper.local_table.name
    if table in NOT_COUNTED_TABLES:
        return False
    if change == "changed":
        columns = {prop.columns[0].name for prop in state.mapper.column_attrs if state.attrs[prop.key].history.has_changes()}
        if not columns - IGNORED_COLUMNS.get(table, frozenset()):
            return False
    if table == "account_tokens":
        return str(getattr(row.purpose, "value", row.purpose)) == "invite"
    if table == "asset_events":  # a provider's event comes again; a deletion through the ORM is a user's
        return change == "deleted" or row.provider_assignment_id is None
    if table == "asset_profile_updates":  # the sources' rows are read again
        return change == "deleted" or row.user_id is not None
    return True


def _updated_columns(statement: Any, parameters: Any) -> set[str]:
    """The columns an update statement sets: of ``values()``, and of the parameters it is executed with."""
    names = {str(getattr(key, "name", key)) for key in (getattr(statement, "_values", None) or {})}
    rows = parameters if isinstance(parameters, (list, tuple)) else [parameters or {}]
    columns = set(statement.table.c.keys())
    for row in rows:
        names |= set(row) & columns
    return names


def _statement_counts(statement: Any, parameters: Any) -> bool:
    """Whether an insert, update or delete statement that changed rows counts. An unknown shape or table counts."""
    table = getattr(getattr(statement, "table", None), "name", None)
    if table in NOT_COUNTED_TABLES or table == "account_tokens":  # an invite revoked says so itself (note_change)
        return False
    if table == "asset_events":  # the statements that delete events clear what a source or a currency change replaces
        return not statement.is_delete
    if table == "asset_profile_updates":  # «forget» is a delete; the updates move rows with their asset, merged
        return not statement.is_update
    if table in IGNORED_COLUMNS and statement.is_update:
        columns = _updated_columns(statement, parameters)
        return not columns or bool(columns - IGNORED_COLUMNS[table])
    return True


# =============================================================================
# The listeners
# =============================================================================


@event.listens_for(Session, "after_flush")
def _after_flush(session: Session, _flush_context: Any) -> None:
    if session.info.get(_PENDING):
        return
    try:
        changes = (("added", session.new), ("changed", session.dirty), ("deleted", session.deleted))
        if any(_row_counts(session, row, change) for change, rows in changes for row in rows):
            session.info[_PENDING] = True
    except Exception as exc:  # noqa: BLE001 — isolation boundary: a doubt moves the mark, it never fails the flush
        logger.warning("A flushed change could not be classified: the data-changed mark moves", exc_info=exc)
        session.info[_PENDING] = True


@event.listens_for(Session, "do_orm_execute")
def _do_orm_execute(execution: Any) -> Any:
    if not (execution.is_insert or execution.is_update or execution.is_delete):
        return None
    result = execution.invoke_statement()
    try:
        statement = execution.statement
        # With RETURNING, or without a row count, how many rows changed is not known: they count.
        touched = bool(getattr(statement, "_returning", ())) or getattr(result, "rowcount", -1) != 0
        if touched and _statement_counts(statement, execution.parameters):
            execution.session.info[_PENDING] = True
    except Exception as exc:  # noqa: BLE001 — isolation boundary, as above
        logger.warning("A statement could not be classified: the data-changed mark moves", exc_info=exc)
        execution.session.info[_PENDING] = True
    return result


def _data_folder(session: Session) -> Path | None:
    """The data directory of the database the session writes: ``<dir>/sqlite/app.db`` gives ``<dir>``; else ``None``."""
    database = session.get_bind().engine.url.database
    path = Path(database) if database else None
    if path is None or path.name != "app.db" or path.parent.name != "sqlite":
        return None
    return path.parent.parent


@event.listens_for(Session, "after_commit")
def _after_commit(session: Session) -> None:
    if session.in_nested_transaction():  # a savepoint released: the outer transaction may still be rolled back
        return
    if not session.info.pop(_PENDING, False):
        return
    try:
        folder = _data_folder(session)
        if folder is not None:
            mark_changed(folder)
    except Exception as exc:  # noqa: BLE001 — isolation boundary: the data is committed, the request goes on
        logger.error("The data-changed mark could not be moved", exc_info=exc)


@event.listens_for(Session, "after_transaction_end")
def _after_transaction_end(session: Session, transaction: Any) -> None:
    if transaction.parent is None:  # the outermost one: a rollback drops the flag, a failed savepoint does not
        session.info.pop(_PENDING, None)
