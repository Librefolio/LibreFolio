"""CLD-14 — the «data changed» mark: ``backend/app/services/platform/data_mark.py``.

A hosting provider compares ``data_changed_at`` with the ``created_at`` of its last backup: the copy is fresh if and only
if ``data_changed_at <= created_at``. A spurious move costs one extra backup, a missed move loses data: where the listener
cannot tell (unknown rowcount, ``RETURNING``, unknown column) it moves.

The contract pinned here:

1. **The mark.** ``<data dir>/data_changed.json``, ``{"data_changed_at": <ISO 8601 UTC with offset>}``.
   ``read_mark`` answers aware UTC, or ``None`` for a missing, unreadable or garbled file, and never raises.
   ``mark_changed`` writes now through a temporary file and a rename, never goes backwards, never raises, and removes the
   file when it cannot write it. ``mark_start`` does the same for a data directory that exists (a missing, garbled or
   older mark ends fresh; one in the future stays); a missing data directory gets nothing.
2. **The listener**, on SQLAlchemy's ``Session``: ORM flushes and insert/update/delete statements run through
   ``session.execute``. Only the outermost commit writes, with a time taken after it; a rollback drops the pending
   change; a failed savepoint keeps an earlier one; a statement that changes no row does not count; only a session bound
   to ``<dir>/sqlite/app.db`` moves the mark, in that ``<dir>``; it never makes a write fail.
3. **The classification**, by table and column names (the module imports no model): counted tables, not counted tables
   and partly counted ones.
4. ``note_change(session)`` for the changes the listener cannot tell; consumed by the commit, dropped by a rollback.
5. What the app does by itself (a login, the startup steps of a later start of a managed instance, the weekly profile
   read, a price refresh, a whole run of the scheduler with its FX sync, the wake-up) does not move it.
6. **The start.** ``get_async_engine()`` calls ``mark_start`` when it creates the engine, once per process: every start of
   a process that opens the database moves the mark, so a process killed between a commit and the write of the mark is
   covered by the next start. A command line run that never creates that async engine leaves it alone: ``backup pending``,
   and ``backup create``, which reads the database through the sync engine and ``sqlite3``.

How «moved» is read: the mark is set to ``OLD`` (2001) before the action. Moved: the file holds a moment at or after one
taken just before the action. Not moved: the file's bytes are unchanged — and then, as a barrier, a counted write on the
same database must move it, so a session the listener does not see cannot pass for a quiet one.

Pure: every database is a SQLite file of this test under ``tmp_path`` (``create_all``, or the small one of the backup CLI
tests for the command line cases, whose child gets a data directory of ``tmp_path``), never the lane's; the configured
data directory is another folder of ``tmp_path``; no server, no network, no email, no clock wait.

Not pinned (the contract does not say): a ``RETURNING`` statement that matches no row;
delete statements on ``account_tokens``; insert and update statements on ``asset_events`` and insert statements on
``asset_profile_updates``; a change made only inside a savepoint that is then rolled back; ``note_change`` rolled back
before the session began a transaction; a savepoint released when no ``BEGIN`` preceded it (pysqlite commits it).
"""

from __future__ import annotations

import contextlib
import importlib
import json
import os
import sqlite3
import subprocess
import sys
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import closing
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
import pytest_asyncio
from sqlalchemy import create_engine, delete, false, insert, select, update
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool
from sqlmodel import Session as SQLModelSession

from backend.app.api.v1.system import wake
from backend.app.config import PROJECT_ROOT
from backend.app.db import session as db_session
from backend.app.db.base import SQLModel  # imports every model, and backend.app.db.session with its PRAGMA listener
from backend.app.db.models import (
    AccountToken,
    AccountTokenPurpose,
    Asset,
    AssetEnrichers,
    AssetEvent,
    AssetEventType,
    AssetProfileUpdate,
    AssetProviderAssignment,
    AssetType,
    Broker,
    BrokerUserAccess,
    FxConversionRoute,
    FxRate,
    GlobalSetting,
    OnboardingFlow,
    PluginCallCounter,
    PluginSystemSetting,
    PluginUserSetting,
    PriceHistory,
    ProviderInputType,
    Transaction,
    TransactionType,
    User,
    UserIdentity,
    UserOnboardingProgress,
    UserOnboardingStepProgress,
    UserRole,
    UserSettings,
)
from backend.app.schemas.common import DateRangeModel
from backend.app.schemas.refresh import FARefreshItem, SyncStatus
from backend.app.services.accounts import account_links, auth_service, bootstrap_admin_service, donation_popup_service, instance_owner, token_service, user_service, whats_new_service
from backend.app.services.accounts.settings_service import get_or_create_user_settings, initialize_global_settings
from backend.app.services.assets.manager import AssetSourceManager
from backend.app.services.assets.profile import store
from backend.app.services.assets.registry import AssetProviderRegistry
from backend.app.services.enrichers import bindings, refresh
from backend.app.services.enrichers.registry import EnricherRegistry
from backend.app.services.fx.registry import FXProviderRegistry
from backend.app.services.platform import app_lifespan
from backend.app.services.platform.lifecycle import run_startup_steps
from backend.app.services.platform.scheduler import scheduler
from backend.app.services.platform.scheduler import state as scheduler_state
from backend.app.services.platform.sleep_wake import activity as activity_module
from backend.app.utils.runtime.cache import clear_cache
from backend.test_scripts.test_utilities import test_backup_cli as cli

MODULE = "backend.app.services.platform.data_mark"
MARK_FILE = "data_changed.json"
OLD = datetime(2001, 2, 3, 4, 5, 6, tzinfo=UTC)
OLD_BYTES = json.dumps({"data_changed_at": OLD.isoformat()}).encode()
FUTURE = datetime(2999, 1, 1, tzinfo=UTC)
CREATED = datetime(2025, 1, 1, tzinfo=UTC)
DAY = date(2025, 1, 2)
ISSUER = "https://auth.casa.example"

#: The classification of the contract, written here a second time on purpose: a table or a column that changes side must
#: be changed in both places.
COUNTED = frozenset({"brokers", "broker_user_access", "transactions", "assets", "fx_conversion_routes", "global_settings", "plugin_system_settings", "plugin_user_settings", "user_settings"})
NOT_COUNTED = frozenset({"price_history", "fx_rates", "user_onboarding_progress", "user_onboarding_step_progress", "plugin_call_counters"})
PARTLY = frozenset({"users", "asset_provider_assignments", "asset_enrichers", "account_tokens", "asset_events", "asset_profile_updates", "user_identities"})
IGNORED = {
    "users": frozenset({"login_count", "donation_popup_last_shown_at", "donation_popup_logins_since_shown", "last_seen_version", "session_version", "updated_at", "seen_admin_notices"}),
    "asset_provider_assignments": frozenset({"last_fetch_at", "updated_at"}),
    "asset_enrichers": frozenset({"state", "updated_at"}),
    "user_identities": frozenset({"last_login_at"}),
}

#: Columns of ``IGNORED`` that no model maps: the app can only write them with a statement on the table.
UNMAPPED = frozenset({("users", "seen_admin_notices")})

#: Variables of the shell that started the run that would change what the app writes by itself.
_INHERITED = (
    "LIBREFOLIO_DATA_DIR",
    "LIBREFOLIO_PROFILE",
    "LIBREFOLIO_PUBLIC_URL",
    "LIBREFOLIO_REGISTRATION",
    "LIBREFOLIO_MAX_USERS",
    "LIBREFOLIO_BLOCKED",
    "LIBREFOLIO_DISABLE_DONATION_POPUP",
    "LIBREFOLIO_DISABLE_WHATS_NEW",
    "LIBREFOLIO_DEFAULT_TIMEZONE",
)


def _module() -> ModuleType:
    """The module under test, imported by each test so that each one says its own red."""
    try:
        return importlib.import_module(MODULE)
    except ModuleNotFoundError as missing:
        if missing.name != MODULE:
            raise
        pytest.fail(f"red until CLD-14: {MODULE} does not exist yet", pytrace=False)


def _mark_start() -> Callable[..., None]:
    """``data_mark.mark_start``, fetched by each test so that its absence says its own red."""
    mark = _module()
    if not hasattr(mark, "mark_start"):
        pytest.fail(f"red until {MODULE}.mark_start exists", pytrace=False)
    return mark.mark_start


def _unique(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:10]}"


# =============================================================================
# THE CONFIGURED DIRECTORY, A PRIVATE DATABASE, AND THE MARK
# =============================================================================


@pytest.fixture(autouse=True)
def configured(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The data directory the configuration names, for this test only: never the lane's. The app's engines are emptied,
    so a ``get_async_engine()`` reached by a test opens ``<this folder>/sqlite/app.db``."""
    root = (tmp_path / "configured").resolve()
    (root / "sqlite").mkdir(parents=True)
    for name in _INHERITED:
        monkeypatch.delenv(name, raising=False)
    for name in list(os.environ):
        if name.startswith(("LIBREFOLIO_ADMIN_", "LIBREFOLIO_SMTP_")):
            monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("LIBREFOLIO_TEST_MODE", "1")
    monkeypatch.setenv("LIBREFOLIO_TEST_DATA_DIR", str(root))
    monkeypatch.setattr(db_session, "async_engine", None)
    monkeypatch.setattr(db_session, "sync_engine", None)
    return root


@dataclass
class Db:
    """One data directory and an engine on its ``sqlite/app.db``."""

    root: Path
    engine: AsyncEngine

    @property
    def path(self) -> Path:
        return self.root / "sqlite" / "app.db"

    @property
    def mark_file(self) -> Path:
        return self.root / MARK_FILE

    def session(self) -> AsyncSession:
        return AsyncSession(self.engine, expire_on_commit=False)

    def rows(self, sql: str, *params: object) -> list[tuple]:
        """What another connection reads: only what is on disk."""
        with closing(sqlite3.connect(self.path)) as connection:
            return connection.execute(sql, params).fetchall()


def _sqlite_engine(path: Path) -> AsyncEngine:
    return create_async_engine(f"sqlite+aiosqlite:///{path}", poolclass=NullPool)


async def _create_schema(engine: AsyncEngine) -> None:
    async with engine.begin() as connection:  # a Connection, not a Session: the listener never sees the DDL
        await connection.run_sync(SQLModel.metadata.create_all)


@pytest_asyncio.fixture
async def db(tmp_path: Path) -> AsyncIterator[Db]:
    """A data directory of its own, not the configured one, with an empty database."""
    root = (tmp_path / "instance").resolve()
    (root / "sqlite").mkdir(parents=True)
    engine = _sqlite_engine(root / "sqlite" / "app.db")
    try:
        await _create_schema(engine)
        yield Db(root, engine)
    finally:
        await engine.dispose()


@pytest_asyncio.fixture
async def app_db(configured: Path) -> AsyncIterator[Db]:
    """The configured data directory, its database opened by the app's own ``get_async_engine``."""
    engine = db_session.get_async_engine()
    try:
        await _create_schema(engine)
        yield Db(configured, engine)
    finally:
        await engine.dispose()


def _set_old(root: Path) -> None:
    (root / MARK_FILE).write_bytes(OLD_BYTES)


def _stamp(root: Path) -> datetime:
    """The moment the mark holds, parsed here: not through ``read_mark``."""
    payload = json.loads((root / MARK_FILE).read_text(encoding="utf-8"))
    moment = datetime.fromisoformat(payload["data_changed_at"])
    assert moment.utcoffset() == timedelta(0), f"ISO 8601 UTC with its offset: {payload}"
    return moment


def _assert_moved(root: Path, since: datetime) -> None:
    assert (root / MARK_FILE).exists(), f"no mark in {root}"
    moment = _stamp(root)
    assert moment >= since, f"the mark did not move: {moment.isoformat()} is before {since.isoformat()}"


@contextlib.asynccontextmanager
async def _moves(database: Db) -> AsyncIterator[None]:
    _set_old(database.root)
    since = datetime.now(UTC)
    yield
    _assert_moved(database.root, since)


@contextlib.asynccontextmanager
async def _stays(database: Db) -> AsyncIterator[None]:
    """The block leaves the mark alone; then a counted write on the same database moves it (the presence barrier)."""
    _set_old(database.root)
    yield
    assert database.mark_file.read_bytes() == OLD_BYTES, f"the mark moved: {database.mark_file.read_text()}"
    since = datetime.now(UTC)
    async with database.session() as session:
        session.add(GlobalSetting(key=_unique("barrier"), value="1", value_type="int"))
        await session.commit()
    _assert_moved(database.root, since)


# =============================================================================
# THE SEEDED WORLD
# =============================================================================


@dataclass(frozen=True)
class World:
    db: Db
    admin_id: int  # has settings
    user_id: int  # no settings, holds the password-reset link
    spare_user_id: int  # nothing refers to it
    broker_id: int
    spare_broker_id: int  # nothing refers to it
    asset_id: int  # assignment, enrichers, events, profile rows
    bare_asset_id: int  # nothing refers to it
    assignment_id: int
    manual_event_id: int
    provider_event_id: int
    user_row_id: int
    source_row_id: int
    invite_id: int
    reset_id: int
    reset_token: str
    invite_token: str
    identity_id: int  # the link of ``user_id`` to a sign-in provider


def _user(prefix: str, **fields: Any) -> User:
    name = _unique(prefix)
    return User(username=name, email=f"{name}@example.com", hashed_password="not-a-hash", created_at=CREATED, **fields)


def _event(asset_id: int, assignment_id: int | None = None) -> AssetEvent:
    return AssetEvent(asset_id=asset_id, date=DAY, type=AssetEventType.DIVIDEND, value=Decimal("1"), currency="EUR", provider_assignment_id=assignment_id)


def _profile_row(asset_id: int, *, user_id: int | None, key: str = "description") -> AssetProfileUpdate:
    return AssetProfileUpdate(asset_id=asset_id, key=key, value=json.dumps(_unique("text")), source="user" if user_id is not None else "mockenrich", user_id=user_id, read_on=DAY)


async def _seed(database: Db) -> World:
    async with database.session() as session:
        await initialize_global_settings(session)
        admin, user, spare_user = _user("admin", is_superuser=True), _user("user"), _user("spare")
        broker, spare_broker = Broker(name=_unique("broker")), Broker(name=_unique("spare_broker"))
        asset = Asset(display_name=_unique("asset"), currency="USD", asset_type=AssetType.ETF)
        bare = Asset(display_name=_unique("bare"), currency="EUR", asset_type=AssetType.STOCK)
        session.add_all([admin, user, spare_user, broker, spare_broker, asset, bare])
        await session.flush()
        assignment = AssetProviderAssignment(asset_id=asset.id, provider_code="mockprov", identifier="MOCK", identifier_type=ProviderInputType.TICKER)
        session.add(assignment)
        await session.flush()
        manual, provider = _event(asset.id), _event(asset.id, assignment.id)
        user_row, source_row = _profile_row(asset.id, user_id=admin.id), _profile_row(asset.id, user_id=None, key="distribution_policy")
        enrichers = AssetEnrichers(asset_id=asset.id, config='{"mockenrich":{"identifier_type":"ISIN","identifier":"IE00MOCK0001"}}', state="{}")
        identity = UserIdentity(user_id=user.id, issuer=ISSUER, subject=_unique("subject"), created_at=CREATED)
        session.add_all([UserSettings(user_id=admin.id), identity, enrichers, manual, provider, user_row, source_row])
        invite = await token_service.issue_token(session, AccountTokenPurpose.INVITE, email=f"{_unique('invited')}@example.com", created_by_user_id=admin.id)
        reset = await token_service.issue_token(session, AccountTokenPurpose.PASSWORD_RESET, user_id=user.id)
        await session.commit()
    # Barrier: the listener sees this database, or every «does not move» below would pass by itself
    assert database.mark_file.exists(), "seeding brokers, assets and users left no mark"
    return World(
        db=database,
        admin_id=admin.id,
        user_id=user.id,
        spare_user_id=spare_user.id,
        broker_id=broker.id,
        spare_broker_id=spare_broker.id,
        asset_id=asset.id,
        bare_asset_id=bare.id,
        assignment_id=assignment.id,
        manual_event_id=manual.id,
        provider_event_id=provider.id,
        user_row_id=user_row.id,
        source_row_id=source_row.id,
        invite_id=invite.record.id,
        reset_id=reset.record.id,
        reset_token=reset.token,
        invite_token=invite.token,
        identity_id=identity.id,
    )


Action = Callable[[AsyncSession, World], Awaitable[None]]


async def _one_row(session: AsyncSession, statement: Any, *args: Any) -> None:
    """Run a statement that must change exactly one row: a case that matched nothing would prove nothing."""
    result = await session.execute(statement, *args)
    assert result.rowcount == 1, f"barrier: the statement matched {result.rowcount} rows"


# =============================================================================
# 1. CLASSIFICATION AND STRUCTURE
# =============================================================================


def test_every_table_is_classified_exactly_once() -> None:
    mark = _module()
    sets = [mark.COUNTED_TABLES, mark.NOT_COUNTED_TABLES, mark.PARTLY_COUNTED_TABLES]
    assert all(isinstance(tables, frozenset) for tables in sets)
    listed = [table for tables in sets for table in tables]
    assert len(listed) == len(set(listed)), "a table is in two sets"
    tables = set(SQLModel.metadata.tables)
    assert set(listed) == tables, f"not classified: {tables - set(listed)}; not a table: {set(listed) - tables}"


def test_each_table_is_on_the_side_the_contract_says() -> None:
    mark = _module()
    assert mark.COUNTED_TABLES == COUNTED
    assert mark.NOT_COUNTED_TABLES == NOT_COUNTED
    assert mark.PARTLY_COUNTED_TABLES == PARTLY


@pytest.mark.parametrize("table", sorted(IGNORED))
def test_the_column_maps_cover_the_models_columns(table: str) -> None:
    mark = _module()
    assert set(mark.COUNTED_COLUMNS) == set(mark.IGNORED_COLUMNS) == set(IGNORED)
    columns = {column.name for column in SQLModel.metadata.tables[table].columns}
    counted, ignored = mark.COUNTED_COLUMNS[table], mark.IGNORED_COLUMNS[table]
    assert not counted & ignored, f"both counted and ignored: {counted & ignored}"
    assert counted | ignored == columns, f"not classified: {columns - counted - ignored}; not a column: {(counted | ignored) - columns}"
    assert ignored == IGNORED[table]


def _fresh_interpreter(code: str) -> list[str]:
    result = subprocess.run([sys.executable, "-c", code], cwd=PROJECT_ROOT, capture_output=True, text=True, timeout=120, check=False)
    assert result.returncode == 0, result.stderr[-3000:]
    return result.stdout.split()


def test_importing_the_session_module_registers_the_listener() -> None:
    _module()
    assert _fresh_interpreter(f"import sys, backend.app.db.session; print({MODULE!r} in sys.modules)")[-1] == "True"


def test_the_module_imports_no_model() -> None:
    _module()
    assert _fresh_interpreter(f"import sys, {MODULE}; print('backend.app.db.models' in sys.modules)")[-1] == "False"


# =============================================================================
# 2. THE MARK ITSELF
# =============================================================================


def test_the_file_name() -> None:
    assert _module().MARK_FILE == MARK_FILE


def test_read_mark_of_a_missing_file_or_directory_is_none(tmp_path: Path) -> None:
    mark = _module()
    assert mark.read_mark(tmp_path) is None
    assert mark.read_mark(tmp_path / "nowhere") is None


@pytest.mark.parametrize(
    "content",
    [b"", b"not json", b"[]", b"{}", b'{"data_changed_at": null}', b'{"data_changed_at": 5}', b'{"data_changed_at": "yesterday"}', b'"2001-01-01T00:00:00+00:00"', b"\xff\xfe\x00", b'{"data_changed_at": "0001-01-01T00:00:00+01:00"}'],
    ids=["empty", "not-json", "a-list", "no-key", "null", "a-number", "not-a-date", "a-bare-string", "not-utf8", "before-year-one-in-utc"],
)
def test_read_mark_of_a_garbled_file_is_none(tmp_path: Path, content: bytes) -> None:
    mark = _module()
    (tmp_path / MARK_FILE).write_bytes(content)
    assert mark.read_mark(tmp_path) is None


def test_read_mark_of_an_unreadable_file_is_none(tmp_path: Path) -> None:
    mark = _module()
    (tmp_path / MARK_FILE).mkdir()  # a folder in its place: opening it raises OSError
    assert mark.read_mark(tmp_path) is None


def test_read_mark_reads_an_instant_without_a_zone_as_utc(tmp_path: Path) -> None:
    """The backend writes UTC: a stored instant without a zone is read as UTC, as every other reader does (D0-bis H2-17)."""
    mark = _module()
    (tmp_path / MARK_FILE).write_text(json.dumps({"data_changed_at": "2001-02-03T04:05:06"}), encoding="utf-8")
    assert mark.read_mark(tmp_path) == datetime(2001, 2, 3, 4, 5, 6, tzinfo=UTC)


def test_read_mark_answers_aware_utc(tmp_path: Path) -> None:
    mark = _module()
    (tmp_path / MARK_FILE).write_text(json.dumps({"data_changed_at": "2001-02-03T06:05:06+02:00"}), encoding="utf-8")
    moment = mark.read_mark(tmp_path)
    assert moment == OLD and moment.utcoffset() == timedelta(0)


def test_mark_changed_writes_now_and_leaves_no_temporary_file(tmp_path: Path) -> None:
    mark = _module()
    since = datetime.now(UTC)
    mark.mark_changed(tmp_path)
    _assert_moved(tmp_path, since)
    assert mark.read_mark(tmp_path) == _stamp(tmp_path)
    # The lock file of the writers stays; a temporary file never does
    assert {path.name for path in tmp_path.iterdir()} - {"configured", ".data_changed.lock"} == {MARK_FILE}


def test_mark_changed_never_moves_backwards(tmp_path: Path) -> None:
    mark = _module()
    (tmp_path / MARK_FILE).write_text(json.dumps({"data_changed_at": FUTURE.isoformat()}), encoding="utf-8")
    mark.mark_changed(tmp_path)
    assert mark.read_mark(tmp_path) == FUTURE


def test_mark_changed_replaces_a_garbled_mark(tmp_path: Path) -> None:
    mark = _module()
    (tmp_path / MARK_FILE).write_bytes(b"not json")
    since = datetime.now(UTC)
    mark.mark_changed(tmp_path)
    _assert_moved(tmp_path, since)


def test_mark_changed_replaces_the_file_by_a_rename_in_the_same_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    mark = _module()
    _set_old(tmp_path)
    renames: list[tuple[Path, Path]] = []
    for name in ("replace", "rename"):
        real = getattr(os, name)

        def spy(source: Any, target: Any, *args: Any, _real: Callable[..., None] = real, **kwargs: Any) -> None:
            renames.append((Path(source), Path(target)))
            _real(source, target, *args, **kwargs)

        monkeypatch.setattr(os, name, spy)
    since = datetime.now(UTC)
    mark.mark_changed(tmp_path)
    monkeypatch.undo()
    _assert_moved(tmp_path, since)
    into_place = [source for source, target in renames if target == tmp_path / MARK_FILE]
    assert len(into_place) == 1 and into_place[0].parent == tmp_path and into_place[0].name != MARK_FILE, f"not written atomically: {renames}"


def _break_renames(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(*_args: object, **_kwargs: object) -> None:
        raise OSError("no space left on device (test)")

    for owner, name in ((os, "replace"), (os, "rename"), (Path, "replace"), (Path, "rename")):
        monkeypatch.setattr(owner, name, refuse)


def test_a_write_that_fails_removes_the_mark(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    mark = _module()
    _set_old(tmp_path)
    with monkeypatch.context() as patched:
        _break_renames(patched)
        mark.mark_changed(tmp_path)
    assert not (tmp_path / MARK_FILE).exists(), "an old mark left after a failed write reads as «the copy is fresh»"
    assert mark.read_mark(tmp_path) is None


@pytest.mark.parametrize("case", ["missing-directory", "a-file-for-directory", "a-folder-for-mark"])
def test_mark_changed_and_mark_start_never_raise(tmp_path: Path, case: str) -> None:
    mark_start = _mark_start()
    mark = _module()
    target = tmp_path / "data"
    if case == "a-file-for-directory":
        target.write_bytes(b"x")
    elif case == "a-folder-for-mark":
        (target / MARK_FILE).mkdir(parents=True)
    mark.mark_changed(target)
    mark_start(target)


def test_without_a_directory_the_configured_one_is_used(configured: Path) -> None:
    mark_start = _mark_start()
    mark = _module()
    since = datetime.now(UTC)
    mark_start()
    _assert_moved(configured, since)
    assert mark.read_mark() == _stamp(configured)
    _set_old(configured)
    since = datetime.now(UTC)
    mark.mark_changed()
    _assert_moved(configured, since)


@pytest.mark.parametrize("before", [None, b"not json", OLD_BYTES], ids=["missing", "garbled", "older"])
def test_mark_start_moves_the_mark_to_now(tmp_path: Path, before: bytes | None) -> None:
    mark_start = _mark_start()
    if before is not None:
        (tmp_path / MARK_FILE).write_bytes(before)
    since = datetime.now(UTC)
    mark_start(tmp_path)
    _assert_moved(tmp_path, since)


def test_mark_start_never_moves_backwards(tmp_path: Path) -> None:
    mark_start = _mark_start()
    (tmp_path / MARK_FILE).write_text(json.dumps({"data_changed_at": FUTURE.isoformat()}), encoding="utf-8")
    mark_start(tmp_path)
    assert _stamp(tmp_path) == FUTURE


def test_mark_start_of_a_missing_data_directory_does_nothing(tmp_path: Path) -> None:
    mark_start = _mark_start()
    mark_start(tmp_path / "nowhere")
    assert not (tmp_path / "nowhere").exists()


@pytest.mark.asyncio
async def test_each_process_moves_the_mark_once_when_it_creates_the_engine(configured: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _module()
    since = datetime.now(UTC)
    first = db_session.get_async_engine()
    _assert_moved(configured, since)

    _set_old(configured)
    assert db_session.get_async_engine() is first, "barrier: the same process, the same engine"
    assert (configured / MARK_FILE).read_bytes() == OLD_BYTES, "a later call of the same process moved the mark"

    monkeypatch.setattr(db_session, "async_engine", None)  # another start: a new process has no engine yet
    since = datetime.now(UTC)
    second = db_session.get_async_engine()
    assert second is not first, "barrier: the engine was built again"
    _assert_moved(configured, since)
    await first.dispose()
    await second.dispose()


# =============================================================================
# 3. WHAT MOVES IT
# =============================================================================


async def _orm_add_broker(session: AsyncSession, world: World) -> None:
    session.add(Broker(name=_unique("added")))


async def _orm_delete_broker(session: AsyncSession, world: World) -> None:
    await session.delete(await session.get(Broker, world.spare_broker_id))


async def _orm_change_broker(session: AsyncSession, world: World) -> None:
    (await session.get(Broker, world.broker_id)).name = _unique("renamed")


async def _update_statement(session: AsyncSession, world: World) -> None:
    await _one_row(session, update(Broker).where(Broker.id == world.broker_id).values(name=_unique("renamed")))


async def _core_update_statement(session: AsyncSession, world: World) -> None:
    table = Broker.__table__
    await _one_row(session, table.update().where(table.c.id == world.broker_id).values(name=_unique("renamed")))


async def _delete_statement(session: AsyncSession, world: World) -> None:
    await _one_row(session, delete(Broker).where(Broker.id == world.spare_broker_id))


async def _insert_statement(session: AsyncSession, world: World) -> None:
    await session.execute(insert(Broker).values(name=_unique("inserted")))


async def _core_insert_statement(session: AsyncSession, world: World) -> None:
    await session.execute(Broker.__table__.insert().values(name=_unique("inserted")))


async def _many_rows_insert(session: AsyncSession, world: World) -> None:
    # An ORM bulk insert gives no rowcount: the listener cannot tell, so it moves
    await session.execute(insert(Broker), [{"name": _unique("many")}, {"name": _unique("many")}])


async def _bulk_update_by_primary_key(session: AsyncSession, world: World) -> None:
    await session.execute(update(Broker), [{"id": world.broker_id, "name": _unique("renamed")}])


async def _update_returning(session: AsyncSession, world: World) -> None:
    result = await session.execute(update(Broker).where(Broker.id == world.broker_id).values(name=_unique("renamed")).returning(Broker.id))
    assert result.scalar_one() == world.broker_id


async def _delete_returning(session: AsyncSession, world: World) -> None:
    result = await session.execute(delete(Broker).where(Broker.id == world.spare_broker_id).returning(Broker.id))
    assert result.scalar_one() == world.spare_broker_id


async def _upsert_global_setting(session: AsyncSession, world: World) -> None:
    statement = sqlite_insert(GlobalSetting).values(key="registration_mode", value="disabled", value_type="string")
    await session.execute(statement.on_conflict_do_update(index_elements=["key"], set_={"value": "disabled"}))


async def _change_user_settings(session: AsyncSession, world: World) -> None:
    settings = (await session.execute(select(UserSettings).where(UserSettings.user_id == world.admin_id))).scalar_one()
    settings.base_currency = "CHF"


async def _add_user(session: AsyncSession, world: World) -> None:
    session.add(_user("added"))


async def _delete_user(session: AsyncSession, world: World) -> None:
    await session.delete(await session.get(User, world.spare_user_id))


def _new_email() -> str:
    return f"{_unique('new')}@example.com"


async def _email_by_orm_object(session: AsyncSession, world: World) -> None:
    (await session.get(User, world.user_id)).email = _new_email()


async def _email_by_orm_update(session: AsyncSession, world: World) -> None:
    await _one_row(session, update(User).where(User.id == world.user_id).values(email=_new_email()))


async def _email_by_core_update(session: AsyncSession, world: World) -> None:
    users = User.__table__
    await _one_row(session, users.update().where(users.c.id == world.user_id).values(email=_new_email()))


async def _email_keyed_by_attribute(session: AsyncSession, world: World) -> None:
    await _one_row(session, update(User).where(User.id == world.user_id).values({User.email: _new_email()}))


async def _email_keyed_by_column(session: AsyncSession, world: World) -> None:
    users = User.__table__
    await _one_row(session, users.update().where(users.c.id == world.user_id).values({users.c.email: _new_email()}))


async def _email_as_execute_parameter(session: AsyncSession, world: World) -> None:
    users = User.__table__
    await _one_row(session, users.update().where(users.c.id == world.user_id), {"email": _new_email()})


async def _email_by_bulk_primary_key(session: AsyncSession, world: World) -> None:
    await session.execute(update(User), [{"id": world.user_id, "email": _new_email()}])


async def _email_with_ignored_columns(session: AsyncSession, world: World) -> None:
    await _one_row(session, update(User).where(User.id == world.user_id).values(email=_new_email(), login_count=9))


async def _add_assignment(session: AsyncSession, world: World) -> None:
    session.add(AssetProviderAssignment(asset_id=world.bare_asset_id, provider_code="mockprov", identifier="MOCK2", identifier_type=ProviderInputType.TICKER))


async def _delete_assignment(session: AsyncSession, world: World) -> None:
    await session.delete(await session.get(AssetProviderAssignment, world.assignment_id))


async def _change_assignment_provider(session: AsyncSession, world: World) -> None:
    (await session.get(AssetProviderAssignment, world.assignment_id)).provider_code = "yfinance"


async def _add_enrichers(session: AsyncSession, world: World) -> None:
    await bindings.save_config(session, world.bare_asset_id, {"mockenrich": {"identifier_type": "ISIN", "identifier": "IE00MOCK0002"}})


async def _save_enrichers_config(session: AsyncSession, world: World) -> None:
    await bindings.save_config(session, world.asset_id, {"mockenrich": {"identifier_type": "ISIN", "identifier": "IE00MOCK0003"}})


async def _delete_enrichers(session: AsyncSession, world: World) -> None:
    await _one_row(session, delete(AssetEnrichers).where(AssetEnrichers.asset_id == world.asset_id))


async def _add_manual_event(session: AsyncSession, world: World) -> None:
    session.add(_event(world.asset_id))


async def _add_manual_and_provider_events(session: AsyncSession, world: World) -> None:
    session.add_all([_event(world.asset_id, world.assignment_id), _event(world.asset_id)])


async def _change_manual_event(session: AsyncSession, world: World) -> None:
    (await session.get(AssetEvent, world.manual_event_id)).value = Decimal("2")


async def _delete_manual_event(session: AsyncSession, world: World) -> None:
    await session.delete(await session.get(AssetEvent, world.manual_event_id))


async def _delete_provider_event_by_hand(session: AsyncSession, world: World) -> None:
    await session.delete(await session.get(AssetEvent, world.provider_event_id))


async def _add_user_profile_row(session: AsyncSession, world: World) -> None:
    session.add(_profile_row(world.asset_id, user_id=world.admin_id, key="ter"))


async def _write_user_profile_value(session: AsyncSession, world: World) -> None:
    written = await store.write_values(session, world.asset_id, [store.ProfileWrite(key="ter", value="0.0033", source="user", user_id=world.admin_id)], today=DAY)
    assert written, "barrier: a row was written"


async def _change_user_profile_row(session: AsyncSession, world: World) -> None:
    (await session.get(AssetProfileUpdate, world.user_row_id)).value = json.dumps("changed")


async def _forget_user_profile_row(session: AsyncSession, world: World) -> None:
    assert await store.forget_updates(session, world.asset_id, [world.user_row_id]) == 1


async def _forget_source_profile_row(session: AsyncSession, world: World) -> None:
    assert await store.forget_updates(session, world.asset_id, [world.source_row_id]) == 1


async def _issue_invite(session: AsyncSession, world: World) -> None:
    await token_service.issue_token(session, AccountTokenPurpose.INVITE, email=_new_email(), created_by_user_id=world.admin_id)


async def _change_invite(session: AsyncSession, world: World) -> None:
    (await session.get(AccountToken, world.invite_id)).email = _new_email()


async def _revoke_invite(session: AsyncSession, world: World) -> None:
    assert await account_links.revoke_link(session, world.invite_id) == "revoked"


async def _link_an_identity(session: AsyncSession, world: World) -> None:
    session.add(UserIdentity(user_id=world.admin_id, issuer=ISSUER, subject=_unique("subject")))


async def _replace_an_identity(session: AsyncSession, world: World) -> None:
    (await session.get(UserIdentity, world.identity_id)).subject = _unique("subject")


async def _unlink_an_identity(session: AsyncSession, world: World) -> None:
    await session.delete(await session.get(UserIdentity, world.identity_id))


async def _unlink_by_statement(session: AsyncSession, world: World) -> None:
    await _one_row(session, delete(UserIdentity).where(UserIdentity.user_id == world.user_id))


async def _note_change_alone(session: AsyncSession, world: World) -> None:
    _module().note_change(session)


async def _note_change_after_a_read(session: AsyncSession, world: World) -> None:
    await session.execute(select(Broker.id))
    _module().note_change(session)


MOVING: list[Action] = [
    _orm_add_broker,
    _orm_delete_broker,
    _orm_change_broker,
    _update_statement,
    _core_update_statement,
    _delete_statement,
    _insert_statement,
    _core_insert_statement,
    _many_rows_insert,
    _bulk_update_by_primary_key,
    _update_returning,
    _delete_returning,
    _upsert_global_setting,
    _change_user_settings,
    _add_user,
    _delete_user,
    _email_by_orm_object,
    _email_by_orm_update,
    _email_by_core_update,
    _email_keyed_by_attribute,
    _email_keyed_by_column,
    _email_as_execute_parameter,
    _email_by_bulk_primary_key,
    _email_with_ignored_columns,
    _add_assignment,
    _delete_assignment,
    _change_assignment_provider,
    _add_enrichers,
    _save_enrichers_config,
    _delete_enrichers,
    _add_manual_event,
    _add_manual_and_provider_events,
    _change_manual_event,
    _delete_manual_event,
    _delete_provider_event_by_hand,
    _add_user_profile_row,
    _write_user_profile_value,
    _change_user_profile_row,
    _forget_user_profile_row,
    _forget_source_profile_row,
    _issue_invite,
    _change_invite,
    _revoke_invite,
    _link_an_identity,
    _replace_an_identity,
    _unlink_an_identity,
    _unlink_by_statement,
    _note_change_alone,
    _note_change_after_a_read,
]


@pytest.mark.asyncio
@pytest.mark.parametrize("action", MOVING, ids=lambda action: action.__name__.lstrip("_"))
async def test_a_committed_change_moves_the_mark(db: Db, configured: Path, action: Action) -> None:
    _module()
    world = await _seed(db)
    async with _moves(db):
        async with db.session() as session:
            await action(session, world)
            await session.commit()
    assert not (configured / MARK_FILE).exists(), "the mark goes beside the database, not in the configured directory"


#: A row of each counted table, built from the seeded world.
COUNTED_ROWS: dict[str, Callable[[World], Any]] = {
    "brokers": lambda world: Broker(name=_unique("counted")),
    "broker_user_access": lambda world: BrokerUserAccess(user_id=world.user_id, broker_id=world.spare_broker_id, role=UserRole.VIEWER),
    "transactions": lambda world: Transaction(broker_id=world.broker_id, type=TransactionType.DEPOSIT, date=DAY, amount=Decimal("100"), currency="EUR"),
    "assets": lambda world: Asset(display_name=_unique("counted"), currency="EUR", asset_type=AssetType.STOCK),
    "fx_conversion_routes": lambda world: FxConversionRoute(base="EUR", quote="USD", chain_steps="[]"),
    "global_settings": lambda world: GlobalSetting(key=_unique("counted"), value="1", value_type="int"),
    "plugin_system_settings": lambda world: PluginSystemSetting(family="asset", plugin_code="mockprov", field_key=_unique("f"), value_json="1"),
    "plugin_user_settings": lambda world: PluginUserSetting(user_id=world.user_id, family="asset", plugin_code="mockprov", field_key=_unique("f"), value_json="1"),
    "user_settings": lambda world: UserSettings(user_id=world.user_id),
}


@pytest.mark.asyncio
@pytest.mark.parametrize("table", sorted(COUNTED))
async def test_any_row_of_a_counted_table_moves_the_mark(db: Db, table: str) -> None:
    _module()
    world = await _seed(db)
    row = COUNTED_ROWS[table](world)
    assert row.__tablename__ == table
    async with _moves(db):
        async with db.session() as session:
            session.add(row)
            await session.commit()
    model = type(row)
    async with _moves(db):
        async with db.session() as session:
            key = model.key if model is GlobalSetting else model.id
            await _one_row(session, delete(model).where(key == (row.key if model is GlobalSetting else row.id)))
            await session.commit()


#: For each partly counted table with columns, a new value of every counted column but the primary key.
COLUMN_CHANGES: dict[str, dict[str, Callable[[World], Any]]] = {
    "users": {
        "username": lambda world: _unique("renamed"),
        "email": lambda world: _new_email(),
        "hashed_password": lambda world: "another-hash",
        "is_active": lambda world: False,
        "is_superuser": lambda world: True,
        "email_verified_at": lambda world: CREATED,
        "is_instance_owner": lambda world: True,
        "created_at": lambda world: OLD,
    },
    "asset_provider_assignments": {
        "asset_id": lambda world: world.bare_asset_id,
        "provider_code": lambda world: "yfinance",
        "identifier": lambda world: "OTHER",
        "identifier_type": lambda world: ProviderInputType.ISIN,
        "provider_params": lambda world: '{"a":1}',
        "created_at": lambda world: OLD,
    },
    "asset_enrichers": {"config": lambda world: "{}"},
    "user_identities": {
        "user_id": lambda world: world.spare_user_id,
        "issuer": lambda world: "https://login.other.example",
        "subject": lambda world: _unique("subject"),
        "created_at": lambda world: OLD,
    },
}


def _key_of(table_name: str, world: World) -> tuple[str, int]:
    return {"users": ("id", world.user_id), "asset_provider_assignments": ("id", world.assignment_id), "asset_enrichers": ("asset_id", world.asset_id), "user_identities": ("id", world.identity_id)}[table_name]


async def _update_column(session: AsyncSession, world: World, table_name: str, column: str, value: Any) -> None:
    table = SQLModel.metadata.tables[table_name]
    key, identity = _key_of(table_name, world)
    await _one_row(session, table.update().where(table.c[key] == identity).values({column: value}))


@pytest.mark.asyncio
@pytest.mark.parametrize(("table", "column"), [(table, column) for table, changes in sorted(COLUMN_CHANGES.items()) for column in sorted(changes)])
async def test_each_counted_column_moves_the_mark(db: Db, table: str, column: str) -> None:
    mark = _module()
    key = _key_of(table, World(**dict.fromkeys(World.__dataclass_fields__, 0)))[0]
    assert set(COLUMN_CHANGES[table]) == mark.COUNTED_COLUMNS[table] - {key}, "barrier: a case for every counted column"
    world = await _seed(db)
    async with _moves(db):
        async with db.session() as session:
            await _update_column(session, world, table, column, COLUMN_CHANGES[table][column](world))
            await session.commit()


@pytest.mark.asyncio
async def test_a_column_in_neither_map_moves_the_mark(db: Db, monkeypatch: pytest.MonkeyPatch) -> None:
    """A column added to the model and not classified yet: it is not in the ignored ones, so it moves."""
    mark = _module()
    world = await _seed(db)
    monkeypatch.setitem(mark.COUNTED_COLUMNS, "users", mark.COUNTED_COLUMNS["users"] - {"email"})
    async with _moves(db):
        async with db.session() as session:
            await _email_by_core_update(session, world)
            await session.commit()


@pytest.mark.asyncio
@pytest.mark.parametrize("session_class", [Session, SQLModelSession], ids=["sqlalchemy", "sqlmodel"])
@pytest.mark.parametrize("how", ["add", "note_change"])
async def test_a_sync_session_moves_the_mark(db: Db, session_class: type[Session], how: str) -> None:
    mark = _module()
    engine = create_engine(f"sqlite:///{db.path}", poolclass=NullPool)
    try:
        async with _moves(db):
            with session_class(engine) as session:
                if how == "add":
                    session.add(Broker(name=_unique("sync")))
                else:
                    mark.note_change(session)
                assert db.mark_file.read_bytes() == OLD_BYTES, "written before the commit"
                session.commit()
    finally:
        engine.dispose()


# =============================================================================
# 4. WHAT DOES NOT MOVE IT
# =============================================================================


async def _login(session: AsyncSession, world: World) -> None:
    user = await session.get(User, world.user_id)
    assert not donation_popup_service.record_login_and_maybe_show_popup(user, now=CREATED + timedelta(days=1))
    session.add(user)


async def _login_that_shows_the_popup(session: AsyncSession, world: World) -> None:
    user = await session.get(User, world.user_id)
    assert donation_popup_service.record_login_and_maybe_show_popup(user, now=CREATED + timedelta(days=90)), "barrier: the popup's columns were written"
    session.add(user)


async def _whats_new_seen(session: AsyncSession, world: World) -> None:
    user = await session.get(User, world.user_id)
    assert await whats_new_service.mark_seen(session, user) == "9.9.9"


async def _end_sessions(session: AsyncSession, world: World) -> None:
    user = await session.get(User, world.user_id)
    await user_service.end_sessions(session, user)
    assert user.session_version == 1


async def _owner_lock(session: AsyncSession, world: World) -> None:
    users = User.__table__
    await _one_row(session, users.update().where(users.c.id == world.user_id).values(updated_at=users.c.updated_at))


async def _begin_writes(session: AsyncSession, world: World) -> None:
    for model in (Broker, Asset, User, AssetEnrichers):
        await db_session.begin_writes(session, model)


async def _update_an_empty_list(session: AsyncSession, world: World) -> None:
    await session.execute(update(Asset).where(Asset.id.in_([])).values(display_name="nobody"))


async def _update_nothing(session: AsyncSession, world: World) -> None:
    await session.execute(update(Broker).where(Broker.id == -1).values(name="nobody"))
    table = Asset.__table__
    await session.execute(table.update().where(table.c.id == -1).values(display_name="nobody"))


async def _delete_nothing(session: AsyncSession, world: World) -> None:
    await session.execute(delete(Broker).where(Broker.id == -1))
    await session.execute(delete(Asset).where(false()))
    await session.execute(Transaction.__table__.delete().where(Transaction.__table__.c.id == -1))


async def _insert_that_conflicts(session: AsyncSession, world: World) -> None:
    statement = sqlite_insert(GlobalSetting).values(key="registration_mode", value="open", value_type="string")
    await session.execute(statement.on_conflict_do_nothing(index_elements=["key"]))


async def _settings_that_exist(session: AsyncSession, world: World) -> None:
    await get_or_create_user_settings(world.admin_id, session)


async def _global_settings_that_exist(session: AsyncSession, world: World) -> None:
    assert await initialize_global_settings(session) == 0


async def _only_read(session: AsyncSession, world: World) -> None:
    assert (await session.execute(select(Broker))).scalars().all()


async def _flush_without_a_net_change(session: AsyncSession, world: World) -> None:
    user = await session.get(User, world.user_id)
    user.email = str(user.email)
    setting = await session.get(GlobalSetting, "registration_mode")
    setting.value = str(setting.value)
    session.add_all([user, setting])


async def _enricher_state(session: AsyncSession, world: World) -> None:
    await bindings.update_state(session, world.asset_id, {"mockenrich": {"status": "ok"}})


async def _assignment_last_fetch(session: AsyncSession, world: World) -> None:
    (await session.get(AssetProviderAssignment, world.assignment_id)).last_fetch_at = datetime.now(UTC)


async def _add_provider_event(session: AsyncSession, world: World) -> None:
    session.add(_event(world.asset_id, world.assignment_id))


async def _change_provider_event(session: AsyncSession, world: World) -> None:
    (await session.get(AssetEvent, world.provider_event_id)).value = Decimal("2")


async def _bulk_delete_provider_events(session: AsyncSession, world: World) -> None:
    await _one_row(session, delete(AssetEvent).where(AssetEvent.id == world.provider_event_id))


async def _add_source_profile_row(session: AsyncSession, world: World) -> None:
    session.add(_profile_row(world.asset_id, user_id=None, key="ter"))


async def _write_source_profile_value(session: AsyncSession, world: World) -> None:
    written = await store.write_values(session, world.asset_id, [store.ProfileWrite(key="ter", value="0.0044", source="mockenrich")], today=DAY)
    assert written, "barrier: a row was written"


async def _change_source_profile_row(session: AsyncSession, world: World) -> None:
    (await session.get(AssetProfileUpdate, world.source_row_id)).value = json.dumps("changed")


async def _bulk_update_profile_rows(session: AsyncSession, world: World) -> None:
    await _one_row(session, update(AssetProfileUpdate).where(AssetProfileUpdate.id == world.user_row_id).values(asset_id=world.bare_asset_id))


async def _delete_no_profile_row(session: AsyncSession, world: World) -> None:
    await session.execute(delete(AssetProfileUpdate).where(AssetProfileUpdate.id == -1))


async def _issue_other_links(session: AsyncSession, world: World) -> None:
    for purpose in (AccountTokenPurpose.PASSWORD_RESET, AccountTokenPurpose.EMAIL_VERIFICATION, AccountTokenPurpose.ADMIN_SETUP, AccountTokenPurpose.EMAIL_CHANGE):
        await token_service.issue_token(session, purpose, user_id=world.user_id)


async def _change_reset_link(session: AsyncSession, world: World) -> None:
    (await session.get(AccountToken, world.reset_id)).consumed_at = datetime.now(UTC)


async def _revoke_reset_link(session: AsyncSession, world: World) -> None:
    assert await account_links.revoke_link(session, world.reset_id) == "revoked"


async def _revoke_unknown_link(session: AsyncSession, world: World) -> None:
    assert await account_links.revoke_link(session, 987_654) == "not_found"


async def _consume_reset_link(session: AsyncSession, world: World) -> None:
    assert await token_service.consume_token(session, world.reset_token, AccountTokenPurpose.PASSWORD_RESET) is not None


async def _bulk_statements_on_invites(session: AsyncSession, world: World) -> None:
    assert await token_service.consume_token(session, world.invite_token, AccountTokenPurpose.INVITE) is not None
    await _one_row(session, update(AccountToken).where(AccountToken.id == world.invite_id).values(revoked_at=datetime.now(UTC)))


async def _sign_in_from_the_provider(session: AsyncSession, world: World) -> None:
    (await session.get(UserIdentity, world.identity_id)).last_login_at = datetime.now(UTC)


async def _sign_in_from_the_provider_by_statement(session: AsyncSession, world: World) -> None:
    await _one_row(session, update(UserIdentity).where(UserIdentity.id == world.identity_id).values(last_login_at=datetime.now(UTC)))


QUIET: list[Action] = [
    _login,
    _login_that_shows_the_popup,
    _whats_new_seen,
    _end_sessions,
    _owner_lock,
    _begin_writes,
    _update_an_empty_list,
    _update_nothing,
    _delete_nothing,
    _insert_that_conflicts,
    _settings_that_exist,
    _global_settings_that_exist,
    _only_read,
    _flush_without_a_net_change,
    _enricher_state,
    _assignment_last_fetch,
    _add_provider_event,
    _change_provider_event,
    _bulk_delete_provider_events,
    _add_source_profile_row,
    _write_source_profile_value,
    _change_source_profile_row,
    _bulk_update_profile_rows,
    _delete_no_profile_row,
    _issue_other_links,
    _change_reset_link,
    _revoke_reset_link,
    _revoke_unknown_link,
    _consume_reset_link,
    _bulk_statements_on_invites,
    _sign_in_from_the_provider,
    _sign_in_from_the_provider_by_statement,
]

#: The quiet actions that leave every row as it was. Every other one must change a row, or its quiet proves nothing.
WRITES_NOTHING: frozenset[Action] = frozenset(
    {
        _owner_lock,  # rewrites the value the row holds
        _begin_writes,
        _update_an_empty_list,
        _update_nothing,
        _delete_nothing,
        _insert_that_conflicts,
        _settings_that_exist,
        _global_settings_that_exist,
        _only_read,
        _flush_without_a_net_change,
        _delete_no_profile_row,
        _revoke_unknown_link,
    }
)


def _snapshot(database: Db) -> dict[str, list[tuple]]:
    """Every row of every table, as another connection reads it."""
    return {table: database.rows(f'SELECT * FROM "{table}" ORDER BY rowid') for table in SQLModel.metadata.tables}


@pytest.mark.asyncio
@pytest.mark.parametrize("action", QUIET, ids=lambda action: action.__name__.lstrip("_"))
async def test_this_does_not_move_the_mark(db: Db, monkeypatch: pytest.MonkeyPatch, action: Action) -> None:
    _module()
    monkeypatch.setattr(whats_new_service, "current_release", lambda: "9.9.9")
    world = await _seed(db)
    async with _stays(db):
        before = _snapshot(db)
        async with db.session() as session:
            await action(session, world)
            await session.commit()
        after = _snapshot(db)
        changed = [table for table in before if before[table] != after[table]]
        assert bool(changed) == (action not in WRITES_NOTHING), f"barrier: rows changed in {changed or 'no table'}"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("table", "column", "form"),
    [(table, column, form) for table, columns in sorted(IGNORED.items()) for column in sorted(columns) for form in ("orm-object", "orm-update", "core-update") if form == "core-update" or (table, column) not in UNMAPPED],
)
async def test_an_update_of_ignored_columns_does_not_move_the_mark(db: Db, table: str, column: str, form: str) -> None:
    _module()
    world = await _seed(db)
    value: Any = {"login_count": 7, "donation_popup_logins_since_shown": 7, "session_version": 7, "last_seen_version": "9.9.9", "seen_admin_notices": '{"storage.near_limit":"over"}', "state": '{"mockenrich":{}}'}.get(column, datetime.now(UTC))
    model = {"users": User, "asset_provider_assignments": AssetProviderAssignment, "asset_enrichers": AssetEnrichers, "user_identities": UserIdentity}[table]
    key, identity = _key_of(table, world)

    def stored() -> list[tuple]:
        return db.rows(f"SELECT {column} FROM {table} WHERE {key} = ?", identity)

    async with _stays(db):
        before = stored()
        async with db.session() as session:
            if form == "orm-object":
                row = await session.get(model, identity)
                setattr(row, column, value)
            elif form == "orm-update":
                await _one_row(session, update(model).where(getattr(model, key) == identity).values({column: value}))
            else:
                await _update_column(session, world, table, column, value)
            await session.commit()
        assert stored() != before, f"barrier: {table}.{column} was not written"


#: A row of each table that is not counted.
NOT_COUNTED_ROWS: dict[str, Callable[[World], Any]] = {
    "price_history": lambda world: PriceHistory(asset_id=world.asset_id, date=DAY, close=Decimal("1"), currency="EUR", source_plugin_key="provider:mockprov"),
    "fx_rates": lambda world: FxRate(date=DAY, base="EUR", quote="USD", rate=Decimal("1.1")),
    "user_onboarding_progress": lambda world: UserOnboardingProgress(user_id=world.user_id, flow=OnboardingFlow.WELCOME),
    "user_onboarding_step_progress": lambda world: UserOnboardingStepProgress(user_id=world.user_id, flow=OnboardingFlow.IMPORT_GUIDE, step_id="step"),
    "plugin_call_counters": lambda world: PluginCallCounter(
        family="asset",
        plugin_code="mockprov",
        **{f"{window}_since": 0 for window in ("minute", "hour", "day", "week", "month")},
        **{f"{window}_count": 1 for window in ("minute", "hour", "day", "week", "month")},
    ),
}


@pytest.mark.asyncio
@pytest.mark.parametrize("table", sorted(NOT_COUNTED))
async def test_no_write_on_a_table_not_counted_moves_the_mark(db: Db, table: str) -> None:
    _module()
    world = await _seed(db)
    row = NOT_COUNTED_ROWS[table](world)
    assert row.__tablename__ == table
    target = SQLModel.metadata.tables[table]
    async with _stays(db):
        async with db.session() as session:
            session.add(row)
            await session.commit()
            stored = dict((await session.execute(select(target))).mappings().one())
            column = next(column for column in target.columns if not column.primary_key)
            await _one_row(session, target.update().values({column.name: stored[column.name]}))
            await session.commit()
            await _one_row(session, target.delete())
            await session.commit()
            await session.execute(target.insert().values(stored))
            await session.commit()
        assert db.rows(f"SELECT COUNT(*) FROM {table}") == [(1,)]


# =============================================================================
# 5. THE TRANSACTION
# =============================================================================


@pytest.mark.asyncio
@pytest.mark.parametrize("how", ["flush", "statement", "note_change"])
async def test_nothing_is_written_before_the_commit(db: Db, how: str) -> None:
    mark = _module()
    world = await _seed(db)
    async with db.session() as session:
        async with _moves(db):
            if how == "flush":
                session.add(Broker(name=_unique("pending")))
                await session.flush()
            elif how == "statement":
                await _update_statement(session, world)
            else:
                await session.execute(select(Broker.id))
                mark.note_change(session)
            assert db.mark_file.read_bytes() == OLD_BYTES, "written before the commit"
            await session.commit()


@pytest.mark.asyncio
async def test_the_time_is_taken_after_the_commit(db: Db) -> None:
    """A backup made between the flush and the commit does not hold the row: the mark must be later than that backup."""
    _module()
    _set_old(db.root)
    async with db.session() as session:
        session.add(Broker(name=_unique("late")))
        await session.flush()
        backup_taken_at = datetime.now(UTC)
        await session.commit()
    _assert_moved(db.root, backup_taken_at)


@pytest.mark.asyncio
async def test_a_commit_consumes_the_change(db: Db) -> None:
    _module()
    world = await _seed(db)
    async with db.session() as session:
        async with _moves(db):
            await _orm_add_broker(session, world)
            await session.commit()
        async with _stays(db):
            await _add_provider_event(session, world)
            await session.commit()


@pytest.mark.asyncio
@pytest.mark.parametrize("how", ["flush", "statement", "note_change"])
async def test_a_rollback_drops_the_change(db: Db, how: str) -> None:
    mark = _module()
    world = await _seed(db)
    async with db.session() as session:
        async with _stays(db):
            await db_session.begin_writes(session, Broker)
            if how == "flush":
                session.add(Broker(name=_unique("dropped")))
                await session.flush()
            elif how == "statement":
                await session.execute(update(Broker).where(Broker.id == world.broker_id).values(name=_unique("dropped")))
            else:
                mark.note_change(session)
            await session.rollback()
            # The same session goes on with a change that does not count: nothing of the dropped one is left
            session.add(_event(world.asset_id, world.assignment_id))
            await session.commit()
        async with _moves(db):  # and it still sees the next one
            await _orm_add_broker(session, world)
            await session.commit()


@pytest.mark.asyncio
async def test_a_savepoint_released_waits_for_the_outer_commit(db: Db) -> None:
    _module()
    async with db.session() as session:
        async with _moves(db):
            await db_session.begin_writes(session, Broker)
            async with session.begin_nested():
                session.add(Broker(name=_unique("nested")))
            assert db.mark_file.read_bytes() == OLD_BYTES, "written at the release of the savepoint"
            await session.commit()


@pytest.mark.asyncio
async def test_a_savepoint_released_then_the_outer_rollback_moves_nothing(db: Db) -> None:
    _module()
    name = _unique("released")
    world = await _seed(db)
    async with db.session() as session:
        async with _stays(db):
            # begin_writes first: without a BEGIN pysqlite commits at the release, and the row would stay
            await db_session.begin_writes(session, Broker)
            async with session.begin_nested():
                session.add(Broker(name=name))
            await session.rollback()
            assert db.rows("SELECT COUNT(*) FROM brokers WHERE name = ?", name) == [(0,)], "barrier: the rollback undid the row"
            session.add(_event(world.asset_id, world.assignment_id))
            await session.commit()


class _Refused(Exception):
    pass


@pytest.mark.asyncio
@pytest.mark.parametrize("inside", ["counted", "not_counted", "database_error"])
@pytest.mark.parametrize("earlier", ["flushed_add", "pending_add", "statement", "note_change"])
async def test_a_failed_savepoint_keeps_the_earlier_change(db: Db, earlier: str, inside: str) -> None:
    mark = _module()
    world = await _seed(db)
    async with db.session() as session:
        taken = (await session.get(Broker, world.broker_id)).name
        async with _moves(db):
            await db_session.begin_writes(session, Broker)
            if earlier == "flushed_add":
                session.add(Broker(name=_unique("kept")))
                await session.flush()
            elif earlier == "pending_add":
                session.add(Broker(name=_unique("kept")))
            elif earlier == "statement":
                await _update_statement(session, world)
            else:
                mark.note_change(session)
            with pytest.raises((_Refused, IntegrityError)):
                async with session.begin_nested():
                    if inside == "database_error":
                        session.add(Broker(name=taken))
                        await session.flush()
                    session.add(Broker(name=_unique("undone")) if inside == "counted" else _event(world.asset_id, world.assignment_id))
                    await session.flush()
                    raise _Refused
            await session.commit()


# =============================================================================
# 6. WHICH DATABASE
# =============================================================================


async def _write_and_note(mark: ModuleType, engine: AsyncEngine) -> None:
    async with AsyncSession(engine) as session:
        session.add(Broker(name=_unique("elsewhere")))
        mark.note_change(session)
        await session.commit()


@pytest.mark.asyncio
async def test_a_database_in_memory_moves_no_mark(db: Db, configured: Path, tmp_path: Path) -> None:
    mark = _module()
    _set_old(configured)
    memory = create_async_engine("sqlite+aiosqlite://")
    try:
        await _create_schema(memory)
        await _write_and_note(mark, memory)
    finally:
        await memory.dispose()
    assert (configured / MARK_FILE).read_bytes() == OLD_BYTES
    assert list(tmp_path.rglob(MARK_FILE)) == [configured / MARK_FILE]
    async with _moves(db):  # barrier: the same writes on a real app.db do move it
        await _write_and_note(mark, db.engine)


@pytest.mark.asyncio
@pytest.mark.parametrize("relative", ["sqlite/other.db", "app.db", "database/app.db", "sqlite/app.db.bak"])
async def test_a_database_file_elsewhere_moves_no_mark(db: Db, configured: Path, tmp_path: Path, relative: str) -> None:
    mark = _module()
    _set_old(configured)
    path = tmp_path / "other" / relative
    path.parent.mkdir(parents=True)
    other = _sqlite_engine(path)
    try:
        await _create_schema(other)
        await _write_and_note(mark, other)
    finally:
        await other.dispose()
    assert (configured / MARK_FILE).read_bytes() == OLD_BYTES
    assert list(tmp_path.rglob(MARK_FILE)) == [configured / MARK_FILE]
    async with _moves(db):
        await _write_and_note(mark, db.engine)


@pytest.mark.asyncio
@pytest.mark.parametrize("removal_fails_too", [False, True], ids=["the-old-mark-goes", "nothing-can-be-touched"])
async def test_the_listener_never_makes_a_write_fail(db: Db, monkeypatch: pytest.MonkeyPatch, removal_fails_too: bool) -> None:
    mark = _module()
    _set_old(db.root)
    name = _unique("committed")
    async with db.session() as session:
        session.add(Broker(name=name))
        with monkeypatch.context() as patched:
            _break_renames(patched)
            if removal_fails_too:

                def refuse(*_args: object, **_kwargs: object) -> None:
                    raise PermissionError("read-only folder (test)")

                for owner, attribute in ((os, "unlink"), (os, "remove"), (Path, "unlink")):
                    patched.setattr(owner, attribute, refuse)
            await session.commit()
    assert db.rows("SELECT COUNT(*) FROM brokers WHERE name = ?", name) == [(1,)]
    if not removal_fails_too:
        assert mark.read_mark(db.root) is None


# =============================================================================
# 7. WHAT THE APP DOES BY ITSELF
# =============================================================================

#: The startup steps that write through a session, or could.
STARTUP_WRITERS = ("lone-transfer-legs", "global-settings", "admin-bootstrap", "restore-owner", "owner-sync")
SETUP_TOKEN = "cld14-setup-token-0123456789abcdefghijklmnop"


@contextlib.asynccontextmanager
async def _new_process(root: Path, monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[Db]:
    """What a new process does first: it has no engine yet, and creating one moves the mark."""
    monkeypatch.setattr(db_session, "async_engine", None)
    _set_old(root)
    since = datetime.now(UTC)
    engine = db_session.get_async_engine()
    try:
        _assert_moved(root, since)
        yield Db(root, engine)
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_each_later_start_of_a_managed_instance_moves_the_mark_and_its_startup_steps_write_nothing(app_db: Db, monkeypatch: pytest.MonkeyPatch) -> None:
    """The variables give the setup token, so no link is generated and no email is scheduled."""
    _module()
    monkeypatch.setenv("LIBREFOLIO_PROFILE", "managed")
    monkeypatch.setenv("LIBREFOLIO_ADMIN_EMAIL", "owner@example.com")
    monkeypatch.setenv("LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN", SETUP_TOKEN)
    monkeypatch.setattr(auth_service, "BCRYPT_ROUNDS", 4)
    # Process-wide state the steps write: put back at teardown
    monkeypatch.setattr(user_service, "_recorded_owner", user_service._recorded_owner)
    monkeypatch.setattr(instance_owner, "_startup_state", instance_owner._startup_state)
    steps = [step for step in app_lifespan.STARTUP_STEPS if step.name in STARTUP_WRITERS]
    assert [step.name for step in steps] == list(STARTUP_WRITERS), "barrier: the startup steps this test runs"

    async def later_start() -> tuple[str, str]:
        """The startup steps, then the two that report what they did: they ran to their end, they did not give up."""
        await run_startup_steps(steps)
        return (await bootstrap_admin_service.startup_admin_bootstrap()).action, (await instance_owner.startup_owner_sync()).action

    async with _moves(app_db):  # the first start creates the administrator
        await run_startup_steps(steps)
    assert app_db.rows("SELECT is_active, is_instance_owner FROM users") == [(0, 1)]

    async with _new_process(app_db.root, monkeypatch) as start, _stays(start):  # the next one, the setup still pending
        assert await later_start() == (bootstrap_admin_service.BootstrapAction.PENDING, instance_owner.OwnerSyncAction.PENDING_ADMIN)

    async with _moves(app_db):
        async with app_db.session() as session:
            assert await bootstrap_admin_service.complete_admin_setup(session, SETUP_TOKEN, "Setup-Pass-2026!") is not None

    for _ in range(2):  # a running instance: every start from now on
        async with _new_process(app_db.root, monkeypatch) as start, _stays(start):
            assert await later_start() == (bootstrap_admin_service.BootstrapAction.IGNORED, instance_owner.OwnerSyncAction.UNCHANGED)
    assert app_db.rows("SELECT is_active, is_instance_owner FROM users") == [(1, 1)]


def _assets_table(database: Db) -> list[tuple]:
    return database.rows("SELECT * FROM assets ORDER BY id")


@pytest.fixture
def fresh_read_cache() -> Any:
    clear_cache("enricher_read")
    yield
    clear_cache("enricher_read")


@pytest.mark.asyncio
async def test_the_weekly_profile_read_does_not_move_the_mark(app_db: Db, fresh_read_cache: None) -> None:
    _module()
    EnricherRegistry.auto_discover()
    world = await _seed(app_db)
    assets = _assets_table(app_db)
    async with _stays(app_db):
        async with app_db.session() as session:
            (first,) = await refresh.refresh_assets(session, [world.asset_id])
            assert first.error is None and first.written, f"barrier: the read wrote the profile: {first}"
            (second,) = await refresh.refresh_assets(session, [world.asset_id])
            assert second.error is None, second
        assert _assets_table(app_db) == assets, "the profile read wrote in assets"
    assert app_db.rows("SELECT COUNT(*) > 0 FROM asset_profile_updates WHERE source = 'mockenrich' AND asset_id = ?", world.asset_id) == [(1,)]
    assert app_db.rows("SELECT state != '{}' FROM asset_enrichers WHERE asset_id = ?", world.asset_id) == [(1,)]


@pytest.mark.asyncio
async def test_a_live_price_read_does_not_move_the_mark(app_db: Db) -> None:
    _module()
    AssetProviderRegistry.auto_discover()
    world = await _seed(app_db)
    assets = _assets_table(app_db)
    async with _stays(app_db):
        async with app_db.session() as session:
            (item,) = await AssetSourceManager.get_current_prices_bulk([world.asset_id], session)
        assert item.source and item.source.startswith("provider:"), f"barrier: a live quote, not a fallback: {item}"
        assert app_db.rows("SELECT COUNT(*) FROM price_history WHERE asset_id = ?", world.asset_id) == [(1,)], "barrier: today's row was written"
        assert _assets_table(app_db) == assets, "the price read wrote in assets"


@pytest.mark.asyncio
async def test_a_price_history_refresh_does_not_move_the_mark(app_db: Db) -> None:
    _module()
    AssetProviderRegistry.auto_discover()
    world = await _seed(app_db)
    assets = _assets_table(app_db)
    request = FARefreshItem(asset_id=world.asset_id, date_range=DateRangeModel(start=date(2025, 1, 1), end=date(2025, 1, 3)))
    async with _stays(app_db):
        async with app_db.session() as session:
            response = await AssetSourceManager.bulk_refresh_prices([request], session)
        assert [result.status for result in response.results] == [SyncStatus.OK], f"barrier: the refresh ran: {response}"
        assert app_db.rows("SELECT COUNT(*) FROM price_history WHERE asset_id = ?", world.asset_id) == [(3,)]
        assert app_db.rows("SELECT last_fetch_at IS NOT NULL FROM asset_provider_assignments WHERE id = ?", world.assignment_id) == [(1,)]
        assert _assets_table(app_db) == assets, "the price refresh wrote in assets"


def _all_jobs_due(monkeypatch: pytest.MonkeyPatch) -> None:
    """The scheduler's saved state holds a retry whose time has come for each job, so the three are due whatever the clock
    says. No switch keeps them off, the clock is not waited for, and the run's process-wide records are this test's own."""
    past = (datetime.now(UTC) - timedelta(minutes=1)).isoformat()
    scheduler_state.save_state(scheduler_state.SchedulerState(**{name: scheduler_state.JobState(retry_at=past) for name in scheduler.JOB_NAMES}))
    for name in ("LIBREFOLIO_NO_SCHEDULER", "LIBREFOLIO_AWAIT_RESTORE", "LIBREFOLIO_INSTANCE_KEY", "LIBREFOLIO_INSTANCE_KEY_FILE", "LIBREFOLIO_INSTANCE_KEY_ACCEPT"):
        monkeypatch.delenv(name, raising=False)

    async def settled() -> None:
        return None

    monkeypatch.setattr(scheduler, "settle_clock", settled)
    monkeypatch.setattr(scheduler, "PRICE_REFRESH", scheduler.PriceRefreshTracker())
    monkeypatch.setattr(scheduler, "_last_backup_cleanup", None)
    monkeypatch.setattr(activity_module, "ACTIVITY", activity_module.Activity())


@pytest.mark.asyncio
@pytest.mark.parametrize("entry", ["scheduled", "wake-up"])
async def test_a_run_of_every_scheduler_job_does_not_move_the_mark(app_db: Db, monkeypatch: pytest.MonkeyPatch, fresh_read_cache: None, entry: str) -> None:
    """A tick's run, and the run ``POST /system/wake-sync`` starts, with nobody around: the current price, the history sync
    of the asset and of an FX route of the mock provider, and the profile read all write, and the mark stays."""
    _module()
    for registry in (AssetProviderRegistry, EnricherRegistry, FXProviderRegistry):
        registry.auto_discover()
    world = await _seed(app_db)
    async with app_db.session() as session:  # a user's change, made before the mark is watched
        session.add(FxConversionRoute(base="EUR", quote="USD", chain_steps=json.dumps([{"from": "EUR", "to": "USD", "provider": "MOCKFX"}])))
        await session.commit()
    _all_jobs_due(monkeypatch)
    assets = _assets_table(app_db)
    source_rows = "SELECT COUNT(*) FROM asset_profile_updates WHERE source = 'mockenrich' AND user_id IS NULL"
    ((seeded_rows,),) = app_db.rows(source_rows)

    async with _stays(app_db):
        report = await (scheduler.run_due_jobs("tick") if entry == "scheduled" else wake._wake_run())
        ran = [(job.name, job.status) for job in report.jobs]
        assert (report.status, ran) == ("ok", [(name, "ok") for name in scheduler.JOB_NAMES]), f"barrier: every job ran and succeeded: {report}"
        assert app_db.rows("SELECT COUNT(*) > 1 FROM price_history WHERE asset_id = ?", world.asset_id) == [(1,)], "barrier: today's price and the history were written"
        assert app_db.rows("SELECT COUNT(*) > 1 FROM fx_rates WHERE base = 'EUR' AND quote = 'USD' AND source = 'MOCKFX'") == [(1,)], "barrier: the FX sync wrote the route's rates"
        assert app_db.rows("SELECT last_fetch_at IS NOT NULL FROM asset_provider_assignments WHERE id = ?", world.assignment_id) == [(1,)], "barrier: the history sync read the asset"
        assert app_db.rows("SELECT state != '{}' FROM asset_enrichers WHERE asset_id = ?", world.asset_id) == [(1,)], "barrier: the profile read saved its state"
        ((read_rows,),) = app_db.rows(source_rows)
        assert read_rows > seeded_rows, f"barrier: the profile read wrote rows: {seeded_rows} before, {read_rows} after"
        assert _assets_table(app_db) == assets, "the run wrote in assets"


# =============================================================================
# 8. THE COMMAND LINE
# =============================================================================


@pytest.mark.parametrize("command", ["create", "pending"])
def test_a_backup_command_leaves_the_mark_alone(tmp_path: Path, command: str) -> None:
    """``python scripts/backup_cli.py`` in a process of its own, on a production data directory of this test: neither
    command creates the app's async engine, so neither is a start."""
    data = cli.make_data_dir(tmp_path / "cli-instance").resolve()
    _set_old(data)
    done = cli.script(command, env=cli.child_env(data), cwd=tmp_path)
    said = f"exit {done.returncode}\n{done.stdout[-cli.TAIL :]}{done.stderr[-cli.TAIL :]}"
    assert done.returncode == 0, said
    # Barrier: the command did its work on this data directory, so an unchanged mark is not a command that gave up
    if command == "create":
        assert len(list((data / "backups").glob("*/*.zip"))) == 1, f"barrier: no archive was written: {said}"
    else:
        assert "no restore" in done.stdout.lower(), f"barrier: pending did not answer: {said}"
    assert (data / MARK_FILE).read_bytes() == OLD_BYTES, f"the mark moved: {(data / MARK_FILE).read_text()}"
