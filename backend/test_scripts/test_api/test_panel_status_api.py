"""
The hosting panel's status route, ``GET /api/v1/panel/status`` (LibreFolio 1.3, workstream H, lot H-61, checkpoint 1,
R1): contract §4, with §2 for its access and §3 for the blocked instance.

Under test: ``backend/app/api/v1/panel.py`` (``get_panel_status``, included by ``api/v1/router.py`` with the prefix
``/panel``), its answer ``PanelStatusResponse`` (``backend/app/schemas/hosting_panel.py``), and its dependency
``panel_access(PanelScope.STATUS)`` (``services/platform/hosting_panel/access.py``) as the route meets it. The contract:

- Off: with no ``LIBREFOLIO_PANEL_STATUS_TOKEN`` (nor its ``_FILE``; empty or blank counts as unset) the route answers
  ``404 {"detail": "Not Found"}``, as a path that does not exist, whatever the request carries, the token of a scope
  that is on included (Q3). A's function is never called.
- On: a request without the status token gets the scope's own 401, whole, ``{"detail": {"code":
  "panel_status_unauthorized", "message": "A valid panel status token is required"}}`` with ``WWW-Authenticate:
  Bearer``: no ``Authorization``, a token of nobody, the wake-up's or the backup's token (Q2: a token of its own), the
  status token in another scheme or in the query string. A's function is never called.
- With ``Authorization: Bearer <the status token>``: 200 with exactly ``admin_setup`` (the ``value`` of the state
  ``admin_setup_status`` reads: ``none``, ``pending``, ``done`` or ``expired``) and ``setup_expires_at``: the expiry of
  a ``pending`` setup, in ISO 8601 with the UTC offset, and null for the three other states even when the status holds
  a date (Q10). A's function is called once, with the request's own database session and a ``now`` keyword: the moment
  of the request, in UTC.
- No personal data: a status read from the row of an account never shows its username or its email, in the answer or
  in a line the request writes.
- Blocked (``LIBREFOLIO_BLOCKED=1``): the route is allowed (``ALLOWED_WHEN_BLOCKED``, pinned by
  ``test_instance_block.py``) and answers on its own terms only: 200 with its token, a session or not; without it, the
  scope's 401, never the 423 of the block, even to a signed-in caller the block refuses elsewhere.
- OpenAPI: the 200 is ``PanelStatusResponse``, with exactly ``admin_setup``, an enum of the four states, and
  ``setup_expires_at``, a date-time or null, and no other property; the responses documented are exactly 200, 401,
  404, 429 and 503. The route's only tag is «Hosting panel», its one security scheme ``PanelStatusToken``, an HTTP
  bearer of its own.

Not here: «not a visit» (§3, Q5), which waits for workstream Z's answer; the limiter, the log line and the 503 of an
unusable token, which belong to the dependency (§2) and hold for its three scopes alike.

How. The app of ``backend/app/main.py`` runs in this process through ``httpx.ASGITransport`` (its lifespan does not
run). ``admin_setup_status``, A's function (``services/accounts/bootstrap_admin_service.py``, not written yet), is
replaced in the route's module by a recording stand-in that answers objects shaped like A's ``AdminSetupStatus``:
``state``, a ``StrEnum`` with A's four values, and ``setup_expires_at``. So the route must read the state by its value,
as the contract says (``status.state.value``), never by the identity of A's members. Every request of a test gets one
database session, on an in-memory database with the ORM schema (``dependency_overrides`` of ``get_session_generator``,
through monkeypatch): the stand-in tells by identity that it got the request's own; the blocked case signs in an account
of that database with a session cookie this process mints, as a login would. The tokens and the block are environment
variables, read at each request and set through monkeypatch. Every request counts on an activity record
(``activity.ACTIVITY``) and a panel attempts limiter (``access.PANEL_ATTEMPTS``, ``SlidingWindowLimiter(20, 600)`` on a
clock that never moves) of the test's own, as the contract lets a test replace them: the process's record of sleep and
wake is never touched, and the refusals other files count in this process never turn an answer of this one into a 429.
Each request runs inside a log capture, so no line reaches a log file.

Isolation: pure. No server, no lane database, no network, no file outside ``tmp_path``: the in-memory database goes with
its engine, disposed at teardown, and every change to the process (variables, the route's function, the limiter, the activity
record, the dependency override, structlog's processors) is undone after each test.

H5-8 (R1-18 to R1-26): ``users_over_limit``, the ninth key, a boolean, ``over_limit_state(session) is not
None``; red until H5-8.

CLD-14 (last section, DC-1 to DC-5): ``data_changed_at``, the eleventh key: the instant of the «data changed» mark of the
data directory, aware and in UTC, or null when there is none to read; red until the route answers it. That the route
never moves the mark, on a real database: ``test_services/test_data_mark_outside.py`` (p7).

CLD-3d (SN-1 to SN-3): ``space_needed``, the twelfth key: the room each disk must still gain for the jobs
stopped for want of space, ``{volume_bytes, work_dir_bytes, measured_at}``, or null when no job lacks any. How the needs
are recorded: ``test_services/test_backup_space_needed.py``.

CLD-6 (OL-1 to OL-6): ``owner_link``, the thirteenth key: whether the owner's pending link (a new address to
confirm, or the password after a restore) was emailed and whether it expired, or null when none waits. What counts as
pending: ``test_services/test_owner_link.py``.

OC-1 to OC-5 (after it): ``owner_email_confirmed``, the fourteenth key: whether the owner opened a link sent to the address
the variable has now, or null when nothing can be said. The rule: ``test_services/test_owner_link.py``; on real restores:
``test_services/test_backup_owner_real.py``.

Red today: ``backend/app/api/v1/panel.py`` does not exist. R1-01 to R1-05 fail on their first step, installing the
stand-in in the route's module; R1-06 and R1-07 on the OpenAPI document, which has no ``GET /api/v1/panel/status``.
"""

from __future__ import annotations

import importlib
import json
import re
import secrets
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from pathlib import Path
from types import ModuleType
from typing import Any
from uuid import uuid4

import httpx
import pytest
import pytest_asyncio
from fastapi import FastAPI
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from structlog.contextvars import merge_contextvars
from structlog.testing import capture_logs

from backend.app.api.v1.auth import SESSION_COOKIE_NAME
from backend.app.config import API_V1_PREFIX, get_data_dir, is_test_mode
from backend.app.config.platform import instance_blocked
from backend.app.db.base import SQLModel  # imports every model: the in-memory database gets the whole ORM schema
from backend.app.db.models import AccountTokenPurpose, User, UserSettings
from backend.app.db.session import get_session_generator
from backend.app.logging_config import get_logger
from backend.app.services.accounts import instance_owner, registration_service, token_service, user_limit_service, user_service
from backend.app.services.accounts.auth_service import create_jwt_token
from backend.app.services.accounts.token_service import DEFAULT_TTL
from backend.app.services.email import delivery, flows
from backend.app.services.email.messages import EmailContent
from backend.app.services.platform import data_mark
from backend.app.services.platform.instance_backup import apply as restore_apply
from backend.app.services.platform.instance_backup import space_needed
from backend.app.services.platform.sleep_wake import activity as activity_module
from backend.app.utils.datetime_utils import utcnow
from backend.app.utils.runtime.rate_window import SlidingWindowLimiter
from backend.test_scripts.test_utils import print_section, print_success

STATUS_PATH = f"{API_V1_PREFIX}/panel/status"
#: The «data changed» mark, the file of the data directory the route reads (``services/platform/data_mark.py``).
MARK_FILE = "data_changed.json"
#: A route outside ALLOWED_WHEN_BLOCKED: on a blocked instance a signed-in caller gets the 423 of the block there.
REFUSED_PATH = f"{API_V1_PREFIX}/brokers"

#: The modules R1 adds, imported by the tests that need them, and their files for the red message.
ROUTE_MODULE = "backend.app.api.v1.panel"
ACCESS_MODULE = "backend.app.services.platform.hosting_panel.access"
_MODULE_FILES = {ROUTE_MODULE: "backend/app/api/v1/panel.py", ACCESS_MODULE: "backend/app/services/platform/hosting_panel/access.py"}

#: The tokens of the three scopes of the hosting panel (contract §1, ``config/sleep_wake.py``, ``config/backup.py``);
#: ``env_secret`` also reads ``<variable>_FILE``.
STATUS_TOKEN_VARIABLE = "LIBREFOLIO_PANEL_STATUS_TOKEN"
WAKE_TOKEN_VARIABLE = "LIBREFOLIO_WAKE_TOKEN"
BACKUP_TOKEN_VARIABLE = "LIBREFOLIO_BACKUP_DOWNLOAD_TOKEN"
SECRET_FILE_SUFFIX = "_FILE"
BLOCKED_VARIABLE = "LIBREFOLIO_BLOCKED"
DELETION_DATE_VARIABLE = "LIBREFOLIO_DELETION_DATE"
MAX_USERS_VARIABLE = "LIBREFOLIO_MAX_USERS"

#: The route's answers, whole: off, and without its token; and the block's answer to a signed-in caller elsewhere.
OFF_ANSWER = {"detail": "Not Found"}
UNAUTHORIZED_ANSWER = {"detail": {"code": "panel_status_unauthorized", "message": "A valid panel status token is required"}}
BLOCKED_ANSWER = {"detail": {"code": "instance_blocked", "message": "This instance is blocked by its hosting provider"}}

#: The keys of the answer, exactly, and the four states of the initial administrator's setup (A's ``AdminSetupState``).
#: H-62 (contract L3 §6) adds ``mode`` (normal or awaiting_restore) and ``restore`` (null without a restore recorded):
#: red until H-62.
#: H5-1 adds the counts of the places taken, ``users_used`` and ``users_limit`` (and nothing that names a user): red
#: until H5-1.
#: H5-4 adds ``owner_email_change`` (pending, blocked or null, never an address): the seventh key, red until H5-4.
#: H5-7 adds ``instance_key`` (``ok`` or ``mismatch``, required, never an impression of the check value): the eighth key,
#: red until H5-7. Its own cases are in ``test_instance_key_check_api.py``.
#: H5-8 adds ``users_over_limit`` (a boolean, required, declared right after ``instance_key``: whether the active accounts
#: outnumber ``LIBREFOLIO_MAX_USERS``, never who): the ninth key, red until H5-8. Its cases are the last section.
#: CL-9 (checkpoint 1 of workstream H) adds ``owner_language`` (``en``, ``it``, ``fr``, ``es`` or null: the owner's language, never anything else of the
#: account): the tenth key, additive, red until CL-9. Its own cases are their section.
#: CLD-14 adds ``data_changed_at`` (an aware UTC datetime or null, always in the answer: when the data last changed): the
#: eleventh key, red until CLD-14. Its own cases are their section.
#: CLD-3d adds ``space_needed`` (an object or null, always in the answer: the room the jobs stopped for want of space still
#: need, per disk): the twelfth key, red until CLD-3d. Its own cases are their section.
#: CLD-6 adds ``owner_link`` (an object or null, always in the answer: the state of the owner's pending link, never the link
#: nor an address): the thirteenth key, red until CLD-6. Its own cases are their section.
#: ``owner_email_confirmed`` (true, false or null, always in the answer, never the address): the fourteenth key. Its own
#: cases are the last section.
ANSWER_KEYS = {"admin_setup", "setup_expires_at", "mode", "restore", "users_used", "users_limit", "owner_email_change", "instance_key", "users_over_limit", "owner_language", "data_changed_at", "space_needed", "owner_link", "owner_email_confirmed"}
SETUP_STATES = ("none", "pending", "done", "expired")

#: The OpenAPI document: the route's responses, exactly; its one tag; the scheme of its token.
#: D7 (contract L3 §10 option A, replacing H-62's Q7): a restore state that cannot be read is a 200 with ``restore.state
#: == "unreadable"``, so the route documents no 500 ``restore_state_unreadable`` any more: either no 500 at all, or one
#: that does not name that code. Red until D7.
DOCUMENTED_RESPONSES = {"200", "401", "404", "429", "503"}
OPTIONAL_RESPONSES = {"500"}
GONE_CODE = "restore_state_unreadable"
HOSTING_PANEL_TAG = "Hosting panel"
STATUS_SCHEME = "PanelStatusToken"

#: The panel's attempts limiter as the contract builds it (``PANEL_ATTEMPT_LIMIT``, ``PANEL_ATTEMPT_WINDOW_SECONDS``), on
#: a clock that never moves: nothing a test counts leaves the window, and nothing depends on how long a test takes.
ATTEMPT_LIMIT = 20
ATTEMPT_WINDOW_SECONDS = 600
FROZEN_CLOCK_SECONDS = 1_000_000.0

#: The expiry A gives a pending setup: an aware UTC instant, its microseconds included, as a stored link carries one.
SETUP_EXPIRES_AT = datetime(2026, 10, 23, 9, 41, 27, 125000, tzinfo=UTC)
#: A date the stand-in holds for a state that has none, which A never gives: the route must not hand it out.
STRAY_DATE = datetime(2026, 10, 17, 6, 5, 0, tzinfo=UTC)
#: The answer to the token while the setup waits, ``setup_expires_at`` read as an instant (``_status_answer``).
#: H-62: outside the «awaiting restore» mode and without a restore recorded, ``mode`` normal and ``restore`` null.
#: H5-1: an instance without accounts and without a limit: no place taken (``users_used`` 0), ``users_limit`` null.
#: H5-4: and no change of the owner's address waiting (``owner_email_change`` null).
#: H5-7: and no instance key to compare (no key, no check file, in this test's data directory): ``instance_key`` ``ok``.
#: H5-8: and no limit, so the accounts cannot outnumber it: ``users_over_limit`` false.
#: CLD-14: and no mark in this test's data directory (``in_process`` checks it): ``data_changed_at`` null.
#: CLD-3d: and no job stopped for want of space: ``space_needed`` null.
#: CLD-6: and no link the owner is expected to open: ``owner_link`` null.
#: And no owner whose address could be confirmed: ``owner_email_confirmed`` null.
PENDING_ANSWER = {
    "admin_setup": "pending",
    "setup_expires_at": SETUP_EXPIRES_AT,
    "mode": "normal",
    "restore": None,
    "users_used": 0,
    "users_limit": None,
    "owner_email_change": None,
    "instance_key": "ok",
    "users_over_limit": False,
    "owner_language": None,
    "data_changed_at": None,
    "space_needed": None,
    "owner_link": None,
    "owner_email_confirmed": None,
}

#: Logged through a logger of this file inside the capture first: a capture that sees nothing proves nothing.
LOG_CANARY = "R1-04 canary: a line written inside the capture reaches it"

TIMEOUT = 30
logger = get_logger(__name__)


# =============================================================================
# A's function, replaced: stand-ins shaped like AdminSetupState and AdminSetupStatus
# =============================================================================


class SetupStateStandIn(StrEnum):
    """Stand-in of A's ``AdminSetupState``: the same four values."""

    NONE = "none"
    PENDING = "pending"
    DONE = "done"
    EXPIRED = "expired"


@dataclass(frozen=True)
class SetupStatusStandIn:
    """Stand-in of A's ``AdminSetupStatus``: the same two attributes."""

    state: SetupStateStandIn
    setup_expires_at: datetime | None = None


@dataclass(frozen=True)
class RowBackedStatusStandIn(SetupStatusStandIn):
    """A status read from the row of an account, which it still holds: the row, its username and its email."""

    account: User | None = None
    username: str | None = None
    email: str | None = None


#: The default of the stand-in's ``now``: tells «not given» from any value the route could pass.
_NOT_GIVEN = object()


@dataclass(frozen=True)
class ReaderCall:
    """One call of the stand-in: the session and the ``now`` it got."""

    session: Any
    now: Any


class SetupStatusReader:
    """The stand-in of ``admin_setup_status(session, *, now=None)``: records each call, then answers ``answer``, or
    what ``answer`` builds from the session it gets when it is a coroutine function."""

    def __init__(self, answer: SetupStatusStandIn | Callable[[Any], Awaitable[SetupStatusStandIn]]) -> None:
        self._answer = answer
        self.calls: list[ReaderCall] = []
        self.answers: list[SetupStatusStandIn] = []

    async def __call__(self, session: Any, *, now: Any = _NOT_GIVEN) -> SetupStatusStandIn:
        self.calls.append(ReaderCall(session, now))
        answer = await self._answer(session) if callable(self._answer) else self._answer
        self.answers.append(answer)
        return answer


def _module(name: str) -> ModuleType:
    """The new module ``name``, imported by the test that needs it: before R1 it does not exist, and the rest of this
    file must still be collected."""
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError as error:
        if error.name is None or not (name == error.name or name.startswith(f"{error.name}.")):
            raise
    pytest.fail(f"R1: {_MODULE_FILES[name]} is missing")


def _given(module: ModuleType, name: str) -> Any:
    """``module.name``, the test failing when the module does not give it."""
    if not hasattr(module, name):
        pytest.fail(f"R1: {module.__name__} gives no {name}")
    return getattr(module, name)


def _frozen_clock() -> float:
    return FROZEN_CLOCK_SECONDS


def _install_route(monkeypatch: pytest.MonkeyPatch, answer: SetupStatusStandIn | Callable[[Any], Awaitable[SetupStatusStandIn]]) -> SetupStatusReader:
    """Until the test ends, in this process: the route module's ``admin_setup_status`` is a recording stand-in answering
    ``answer``, and the panel's attempts limiter a new one of the test's own, as the contract lets a test replace it
    (``monkeypatch.setattr(access, "PANEL_ATTEMPTS", ...)``), so the refusals other tests counted in this process never
    turn an answer of this one into a 429. Returns the stand-in."""
    route = _module(ROUTE_MODULE)
    _given(route, "admin_setup_status")
    access = _module(ACCESS_MODULE)
    _given(access, "PANEL_ATTEMPTS")
    monkeypatch.setattr(access, "PANEL_ATTEMPTS", SlidingWindowLimiter(ATTEMPT_LIMIT, ATTEMPT_WINDOW_SECONDS, clock=_frozen_clock))
    reader = SetupStatusReader(answer)
    monkeypatch.setattr(route, "admin_setup_status", reader)
    return reader


# =============================================================================
# The tokens, the requests, the answers
# =============================================================================


def _token() -> str:
    """A token of this test: 64 hex characters, as ``openssl rand -hex 32`` writes one."""
    return secrets.token_hex(32)


@dataclass(frozen=True)
class PanelTokens:
    """A token of this test for each scope of the hosting panel, all different."""

    status: str
    wake: str
    backup: str

    @classmethod
    def new(cls) -> PanelTokens:
        return cls(status=_token(), wake=_token(), backup=_token())


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _no_panel_variables(monkeypatch: pytest.MonkeyPatch) -> None:
    """No token of the hosting panel (neither the variable nor its ``_FILE``) and no block, in this process, until the
    test sets them: nothing comes from the runner's environment."""
    for variable in (STATUS_TOKEN_VARIABLE, WAKE_TOKEN_VARIABLE, BACKUP_TOKEN_VARIABLE):
        monkeypatch.delenv(variable, raising=False)
        monkeypatch.delenv(variable + SECRET_FILE_SUFFIX, raising=False)
    monkeypatch.delenv(BLOCKED_VARIABLE, raising=False)
    monkeypatch.delenv(DELETION_DATE_VARIABLE, raising=False)
    # H-62: neither is the «awaiting restore» mode on
    monkeypatch.delenv("LIBREFOLIO_AWAIT_RESTORE", raising=False)
    # H5-1: nor a limit of users: ``users_limit`` is null until a test sets it
    monkeypatch.delenv(MAX_USERS_VARIABLE, raising=False)
    # H5-4: nor a variable naming the owner's address: ``owner_email_change`` is null until a test stands in for the function
    monkeypatch.delenv("LIBREFOLIO_ADMIN_EMAIL", raising=False)
    # H5-7: nor an instance key (nothing to compare in this test's empty data directory): ``instance_key`` is ``ok``
    for variable in ("LIBREFOLIO_INSTANCE_KEY", "LIBREFOLIO_INSTANCE_KEY_FILE", "LIBREFOLIO_INSTANCE_KEY_ACCEPT"):
        monkeypatch.delenv(variable, raising=False)


async def _request(app: FastAPI, method: str, path: str, headers: dict[str, str] | None = None) -> httpx.Response:
    """``method`` ``path`` on the app in process, from a client of its own: only ``headers`` decide what is sent."""
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://librefolio.test") as client:
        return await client.request(method, path, headers=headers or {}, timeout=TIMEOUT)


async def _send(app: FastAPI, method: str, path: str, headers: dict[str, str] | None = None) -> httpx.Response:
    """``_request`` inside a log capture: no line the request writes reaches a log file."""
    with capture_logs(processors=[merge_contextvars]):
        return await _request(app, method, path, headers)


def _answer(response: httpx.Response) -> tuple[int, Any]:
    """What a client is told: the status and the JSON body (the text when it is not JSON)."""
    try:
        return response.status_code, response.json()
    except ValueError:
        return response.status_code, response.text


def _utc_instant(value: Any) -> datetime | None:
    """An API timestamp in ISO 8601 with an explicit UTC offset (``Z`` or ``+00:00``) as an aware datetime; None for
    anything else, a naive timestamp included: a browser would read it in its own time zone."""
    if not isinstance(value, str):
        return None
    try:
        moment = datetime.fromisoformat(value)
    except ValueError:
        return None
    return moment if moment.utcoffset() == timedelta(0) else None


def _status_answer(response: httpx.Response) -> tuple[int, Any]:
    """``_answer``, with a ``setup_expires_at`` written in ISO 8601 with the UTC offset read as that instant, so that an
    answer compares whole against a datetime. Any other text stays as written: it never passes for an instant or null."""
    status, body = _answer(response)
    if isinstance(body, dict) and isinstance(body.get("setup_expires_at"), str):
        instant = _utc_instant(body["setup_expires_at"])
        if instant is not None:
            body = {**body, "setup_expires_at": instant}
    return status, body


def _request_moment_problem(now: Any, before: datetime, after: datetime) -> str | None:
    """Why ``now`` is not the moment of the request in UTC (an aware datetime with the UTC offset, between ``before``
    and ``after``); None when it is."""
    if now is _NOT_GIVEN:
        return "no now keyword"
    if not isinstance(now, datetime) or now.utcoffset() != timedelta(0):
        return f"not an aware datetime in UTC: {now!r}"
    if not before <= now <= after:
        return f"{now.isoformat()} is not the request's moment, between {before.isoformat()} and {after.isoformat()}"
    return None


def _everything_shown(response: httpx.Response) -> str:
    """Everything an answer shows its client: the status, every header and the body."""
    headers = "\n".join(f"{name}: {value}" for name, value in response.headers.multi_items())
    return f"{response.status_code}\n{headers}\n{response.text}"


async def _signed_in(session: AsyncSession) -> dict[str, str]:
    """An active account of the in-memory database, and the Cookie header of a session this process mints for it, as a
    login would: the app in process signs and reads its sessions with the same secret."""
    username = f"r1_{uuid4().hex[:12]}"
    account = User(username=username, email=f"{username}@example.com", hashed_password="not-a-password-hash")
    session.add(account)
    await session.commit()
    with capture_logs():
        token = create_jwt_token(account.id, 1, account.session_version)
    return {"Cookie": f"{SESSION_COOKIE_NAME}={token}"}


# =============================================================================
# The app in process
# =============================================================================


@pytest.fixture(scope="module")
def app() -> FastAPI:
    """The app the server runs, in this process. Test mode, so that importing it never reaches the production data
    directory; its requests never reach the lane's database either (``in_process``)."""
    assert is_test_mode(), "Precondition: test mode, so that the app in process never reaches the production data directory"
    from backend.app.main import app as main_app  # noqa: PLC0415 — the server's own app, imported by the fixture that needs it

    return main_app


@dataclass(frozen=True)
class InProcess:
    """The app in process, and the database session every request of the test gets."""

    app: FastAPI
    session: AsyncSession


@pytest_asyncio.fixture
async def in_process(app: FastAPI, monkeypatch: pytest.MonkeyPatch, tmp_path) -> AsyncIterator[InProcess]:
    """The real app, for this test: no panel token and no block until the test sets them; an activity record of its own
    (``current_activity()`` reads ``ACTIVITY`` at each request), so the process's record of sleep and wake is never
    touched; and every request's database session replaced (``dependency_overrides``, through monkeypatch) by one
    session on an in-memory database with the ORM schema, never the lane's database. The session is closed and the
    engine disposed on the way out."""
    _no_panel_variables(monkeypatch)
    # H-62: the route reads the restore of the data directory; an empty one of the test's own, so ``restore`` is null
    monkeypatch.setenv("LIBREFOLIO_TEST_DATA_DIR", str(tmp_path / "data"))
    # CLD-14: and no mark of the data either, so ``data_changed_at`` is null until a test writes one
    assert get_data_dir() == (tmp_path / "data").resolve() and not (tmp_path / "data" / MARK_FILE).exists(), f"Precondition: an own data directory without a mark, not {get_data_dir()}"
    assert not instance_blocked(), "Precondition: the instance is not blocked until a test blocks it"
    monkeypatch.setattr(activity_module, "ACTIVITY", activity_module.Activity())
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    try:
        async with engine.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)
        async with AsyncSession(engine, expire_on_commit=False) as session:
            monkeypatch.setitem(app.dependency_overrides, get_session_generator, lambda: session)
            yield InProcess(app, session)
    finally:
        await engine.dispose()


# =============================================================================
# R1-01 — off without its token
# =============================================================================


# red today: backend/app/api/v1/panel.py is missing
@pytest.mark.asyncio
@pytest.mark.parametrize("value", [None, "", "   "], ids=["unset", "empty", "blank"])
async def test_the_route_answers_404_and_reads_nothing_while_its_token_is_off(in_process, monkeypatch, value):
    """R1-01 (§4, §2 step 1, Q3): without ``LIBREFOLIO_PANEL_STATUS_TOKEN`` (unset, empty or blank, which counts as
    unset) the route answers ``404 {"detail": "Not Found"}`` whole, as a path that does not exist, to a request without
    ``Authorization``, with a token of nobody, and with the wake-up's or the backup's token while those scopes are on: a
    scope is off on its own. A's function is never called. Barrier: the token set, the same app answers its request 200
    through the stand-in, so the 404 comes from the token being off, never from a route that is missing."""
    print_section("R1-01: GET /panel/status while its token is off")
    reader = _install_route(monkeypatch, SetupStatusStandIn(SetupStateStandIn.PENDING, SETUP_EXPIRES_AT))
    tokens = PanelTokens.new()
    monkeypatch.setenv(WAKE_TOKEN_VARIABLE, tokens.wake)
    monkeypatch.setenv(BACKUP_TOKEN_VARIABLE, tokens.backup)
    if value is not None:
        monkeypatch.setenv(STATUS_TOKEN_VARIABLE, value)
    requests = {"no Authorization": None, "a token of nobody": _bearer(_token()), "the wake-up's token": _bearer(tokens.wake), "the backup's token": _bearer(tokens.backup)}

    answers = {label: _answer(await _send(in_process.app, "GET", STATUS_PATH, headers)) for label, headers in requests.items()}
    read_while_off = list(reader.calls)
    monkeypatch.setenv(STATUS_TOKEN_VARIABLE, tokens.status)
    control = await _send(in_process.app, "GET", STATUS_PATH, _bearer(tokens.status))

    assert _status_answer(control) == (200, PENDING_ANSWER), f"Barrier: with its token set, GET {STATUS_PATH} answers the token 200 through the stand-in: {control.status_code} {control.text}"
    assert len(reader.calls) == 1, f"Barrier: the request with the token reached the stand-in of admin_setup_status once: {reader.calls}"
    assert answers == dict.fromkeys(answers, (404, OFF_ANSWER)), f"{STATUS_TOKEN_VARIABLE}={value!r}: the route is off and answers 404 Not Found, as a path that does not exist, whatever the request carries: {answers}"
    assert read_while_off == [], f"admin_setup_status must never be called while the route is off: {read_while_off}"
    print_success(f"{STATUS_TOKEN_VARIABLE}={value!r}: 404 Not Found to every request, the setup never read; 200 once the token is set")


# =============================================================================
# R1-02 — the scope's own 401 without the status token
# =============================================================================

#: A request that does not present the status token as the contract wants it, ``Authorization: Bearer <token>``.
REFUSED_CASES = ["no-authorization", "token-of-nobody", "wake-token", "backup-token", "status-token-as-basic", "status-token-in-query"]


def _refused_request(case: str, tokens: PanelTokens) -> tuple[str, dict[str, str] | None]:
    """The path and the headers of the request ``case``."""
    requests: dict[str, tuple[str, dict[str, str] | None]] = {
        "no-authorization": (STATUS_PATH, None),
        "token-of-nobody": (STATUS_PATH, _bearer(_token())),
        "wake-token": (STATUS_PATH, _bearer(tokens.wake)),
        "backup-token": (STATUS_PATH, _bearer(tokens.backup)),
        "status-token-as-basic": (STATUS_PATH, {"Authorization": f"Basic {tokens.status}"}),
        "status-token-in-query": (f"{STATUS_PATH}?token={tokens.status}", None),
    }
    return requests[case]


# red today: backend/app/api/v1/panel.py is missing
@pytest.mark.asyncio
@pytest.mark.parametrize("case", REFUSED_CASES)
async def test_a_request_without_the_status_token_gets_the_scopes_own_401_and_reads_nothing(in_process, monkeypatch, case):
    """R1-02 (§2 step 3, Q2): the three scopes on, each with a token of its own, a request that does not present the
    status token in ``Authorization: Bearer`` gets the scope's own 401, whole, ``panel_status_unauthorized``, with
    ``WWW-Authenticate: Bearer``: no ``Authorization``, a token of nobody, the wake-up's token, the backup's token, the
    status token in the Basic scheme, the status token in the query string. A's function is never called. Barrier: the
    status token's request, right after, answers 200 through the stand-in."""
    print_section(f"R1-02: GET /panel/status without the status token ({case})")
    reader = _install_route(monkeypatch, SetupStatusStandIn(SetupStateStandIn.PENDING, SETUP_EXPIRES_AT))
    tokens = PanelTokens.new()
    monkeypatch.setenv(STATUS_TOKEN_VARIABLE, tokens.status)
    monkeypatch.setenv(WAKE_TOKEN_VARIABLE, tokens.wake)
    monkeypatch.setenv(BACKUP_TOKEN_VARIABLE, tokens.backup)
    path, headers = _refused_request(case, tokens)

    refused = await _send(in_process.app, "GET", path, headers)
    read_when_refused = list(reader.calls)
    accepted = await _send(in_process.app, "GET", STATUS_PATH, _bearer(tokens.status))

    assert _status_answer(accepted) == (200, PENDING_ANSWER), f"Barrier: GET {STATUS_PATH} with the status token answers 200 through the stand-in: {accepted.status_code} {accepted.text}"
    assert len(reader.calls) == 1, f"Barrier: the request with the status token reached the stand-in of admin_setup_status once: {reader.calls}"
    assert _answer(refused) == (401, UNAUTHORIZED_ANSWER), f"{case}: the route answers the status scope's own 401, whole: {refused.status_code} {refused.text}"
    assert refused.headers.get_list("www-authenticate") == ["Bearer"], f"{case}: the 401 asks for a bearer token: {refused.headers.get_list('www-authenticate')}"
    assert read_when_refused == [], f"{case}: admin_setup_status must never be called without the status token: {read_when_refused}"
    print_success(f"{case}: 401 panel_status_unauthorized with WWW-Authenticate: Bearer, the setup never read")


# =============================================================================
# R1-03 — the answer: the setup's state, and the expiry of a pending setup only
# =============================================================================


# red today: backend/app/api/v1/panel.py is missing
@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("state", "held", "answered"),
    [
        pytest.param("pending", SETUP_EXPIRES_AT, SETUP_EXPIRES_AT, id="pending-with-its-expiry"),
        pytest.param("none", STRAY_DATE, None, id="none-holding-a-date"),
        pytest.param("done", STRAY_DATE, None, id="done-holding-a-date"),
        pytest.param("expired", STRAY_DATE, None, id="expired-holding-a-date"),
    ],
)
async def test_the_status_answers_the_setup_state_and_the_expiry_of_a_pending_setup_only(in_process, monkeypatch, state, held, answered):
    """R1-03 (§4, Q10): with its token, the route answers 200 with exactly ``admin_setup`` and ``setup_expires_at``:
    ``admin_setup`` the value of the state A's function reads, ``setup_expires_at`` the expiry it gives, in ISO 8601 with
    the UTC offset (the very instant), for ``pending`` only; null for ``none``, ``done`` and ``expired``, even when the
    status holds a date. A's function is called once, with the request's own database session (the very object every
    dependency of the request got) and a ``now`` keyword: an aware UTC datetime taken during the request."""
    print_section(f"R1-03: GET /panel/status, the setup {state}")
    reader = _install_route(monkeypatch, SetupStatusStandIn(SetupStateStandIn(state), held))
    token = _token()
    monkeypatch.setenv(STATUS_TOKEN_VARIABLE, token)

    before = datetime.now(UTC)
    response = await _send(in_process.app, "GET", STATUS_PATH, _bearer(token))
    after = datetime.now(UTC)

    status, body = _status_answer(response)
    assert status == 200, f"GET {STATUS_PATH} with its token answers 200: {response.status_code} {response.text}"
    assert isinstance(body, dict) and set(body) == ANSWER_KEYS, f"the answer holds exactly {sorted(ANSWER_KEYS)}: {response.text}"
    assert body == {
        "admin_setup": state,
        "setup_expires_at": answered,
        "mode": "normal",
        "restore": None,
        "users_used": 0,
        "users_limit": None,
        "owner_email_change": None,
        "instance_key": "ok",
        "users_over_limit": False,
        "owner_language": None,
        "data_changed_at": None,
        "space_needed": None,
        "owner_link": None,
        "owner_email_confirmed": None,
    }, f"the setup {state}, its status holding {held.isoformat()}: expected admin_setup {state!r} and setup_expires_at {answered.isoformat() if answered else None} (ISO 8601 with the UTC offset, for pending only), got {response.text}"
    assert len(reader.calls) == 1, f"admin_setup_status is called once per request: {reader.calls}"
    call = reader.calls[0]
    assert call.session is in_process.session, f"admin_setup_status gets the request's own database session (get_session_generator), got {call.session!r}"
    problem = _request_moment_problem(call.now, before, after)
    assert problem is None, f"admin_setup_status gets now=, the moment of the request in UTC: {problem}"
    print_success(f"{state}: 200 {response.text}, the setup read once with the request's session and its moment")


# =============================================================================
# R1-04 — no personal data
# =============================================================================


# red today: backend/app/api/v1/panel.py is missing
@pytest.mark.asyncio
@pytest.mark.parametrize("state", SETUP_STATES)
async def test_the_status_never_shows_the_account_it_was_read_from(in_process, monkeypatch, state):
    """R1-04 (§4): no personal data. The stand-in reads the row of an account of the request's database, the waiting
    initial administrator, whose username and email are canaries of this test, and answers a status that holds the row,
    its username and its email. Neither canary is in the answer (status, headers, body) nor in a line the request writes.
    Barriers: the route got the status holding both canaries; the capture sees a line of this file written inside it."""
    print_section(f"R1-04: GET /panel/status shows no personal data ({state})")
    username, email = f"r1-canary-{uuid4().hex[:12]}", f"r1-canary-{uuid4().hex[:12]}@canary.example"
    account = User(username=username, email=email, hashed_password="not-a-password-hash", is_active=False, is_superuser=True)
    in_process.session.add(account)
    await in_process.session.commit()
    account_id = account.id

    async def read_from_the_row(session: Any) -> SetupStatusStandIn:
        row = await session.get(User, account_id)
        return RowBackedStatusStandIn(SetupStateStandIn(state), SETUP_EXPIRES_AT, account=row, username=row.username, email=row.email)

    reader = _install_route(monkeypatch, read_from_the_row)
    token = _token()
    monkeypatch.setenv(STATUS_TOKEN_VARIABLE, token)

    with capture_logs(processors=[merge_contextvars]) as events:
        logger.info(LOG_CANARY)
        response = await _request(in_process.app, "GET", STATUS_PATH, _bearer(token))

    held = [(getattr(answer, "username", None), getattr(answer, "email", None)) for answer in reader.answers]
    assert response.status_code == 200, f"Barrier: GET {STATUS_PATH} with its token answers 200: {response.status_code} {response.text}"
    assert held == [(username, email)], f"Barrier: the route got one status holding the account's username and email: {held}"
    assert any(event.get("event") == LOG_CANARY for event in events), f"Barrier: a line written inside the capture reaches it, so what it holds proves something: {events!r}"
    shown = _everything_shown(response)
    assert [canary for canary in (username, email) if canary in shown] == [], f"the answer shows the account's username or email: {shown}"
    logged = repr(events)
    assert [canary for canary in (username, email) if canary in logged] == [], f"a line of the request holds the account's username or email: {logged}"
    print_success(f"{state}: neither the username nor the email in the answer or in a line")


# =============================================================================
# R1-05 — a blocked instance
# =============================================================================


# red today: backend/app/api/v1/panel.py is missing
@pytest.mark.asyncio
async def test_on_a_blocked_instance_the_status_answers_its_token_and_its_own_401_never_the_423(in_process, monkeypatch):
    """R1-05 (§3, §4): ``LIBREFOLIO_BLOCKED=1``. The route is in ALLOWED_WHEN_BLOCKED, and wants its token, never a
    session: with the token it answers 200 as on any instance, with a session or without; without the token it answers
    the scope's own 401, whole, with ``WWW-Authenticate: Bearer``, to a caller without a session and to a signed-in one
    alike, never the 423 of the block. A's function is reached by the two requests with the token only. Barrier: the
    same signed-in caller gets the 423 of the block on a refused route, so the block is on and the session valid."""
    print_section("R1-05: GET /panel/status on a blocked instance")
    reader = _install_route(monkeypatch, SetupStatusStandIn(SetupStateStandIn.PENDING, SETUP_EXPIRES_AT))
    token = _token()
    monkeypatch.setenv(STATUS_TOKEN_VARIABLE, token)
    signed_in = await _signed_in(in_process.session)
    monkeypatch.setenv(BLOCKED_VARIABLE, "1")
    assert instance_blocked(), f"Precondition: {BLOCKED_VARIABLE}=1 blocks the instance"
    requests = {
        "the token": _bearer(token),
        "the token and a session": {**signed_in, **_bearer(token)},
        "no credential": None,
        "a session without the token": signed_in,
    }

    refused_elsewhere = await _send(in_process.app, "GET", REFUSED_PATH, signed_in)
    responses = {label: await _send(in_process.app, "GET", STATUS_PATH, headers) for label, headers in requests.items()}

    assert _answer(refused_elsewhere) == (423, BLOCKED_ANSWER), f"Barrier: the block is on and refuses this signed-in caller outside the list, GET {REFUSED_PATH} answers 423: {refused_elsewhere.status_code} {refused_elsewhere.text}"
    answers = {label: _status_answer(response) for label, response in responses.items()}
    # the signed-in account is an active one of the database: one place taken
    pending_with_one_user = {**PENDING_ANSWER, "users_used": 1}
    expected = {"the token": (200, pending_with_one_user), "the token and a session": (200, pending_with_one_user), "no credential": (401, UNAUTHORIZED_ANSWER), "a session without the token": (401, UNAUTHORIZED_ANSWER)}
    assert answers == expected, f"on a blocked instance GET {STATUS_PATH} answers its token 200 and anyone else the scope's own 401, never the 423 of the block: {answers}"
    challenges = {label: responses[label].headers.get_list("www-authenticate") for label in ("no credential", "a session without the token")}
    assert challenges == dict.fromkeys(challenges, ["Bearer"]), f"each 401 asks for a bearer token: {challenges}"
    assert len(reader.calls) == 2, f"admin_setup_status is reached by the two requests with the token, and by no other: {reader.calls}"
    print_success("blocked: 200 with the token, a session or not; the scope's 401 without it, never 423")


# =============================================================================
# R1-06, R1-07 — the OpenAPI document
# =============================================================================


def _status_operation(document: dict[str, Any]) -> dict[str, Any]:
    """The OpenAPI operation of ``GET /api/v1/panel/status``; the test fails when the document has none."""
    paths = document.get("paths", {})
    operation = paths.get(STATUS_PATH, {}).get("get")
    assert isinstance(operation, dict), f"R1: the OpenAPI document has no GET {STATUS_PATH}; its panel paths: {sorted(path for path in paths if '/panel' in path)}"
    return operation


def _resolved(schema: dict[str, Any], document: dict[str, Any]) -> dict[str, Any]:
    """``schema``, or the component its ``$ref`` names."""
    reference = schema.get("$ref")
    if not isinstance(reference, str):
        return schema
    return document.get("components", {}).get("schemas", {}).get(reference.rsplit("/", 1)[-1], {})


# red today: the OpenAPI document has no GET /api/v1/panel/status
def test_openapi_documents_the_status_answer_and_its_five_responses(app):
    """R1-06 (§4): the 200 of ``GET /api/v1/panel/status`` is ``PanelStatusResponse``, with exactly its six properties and
    no other (``extra="forbid"``): ``admin_setup``, required, a string enum of the four states, ``setup_expires_at``, a
    date-time or null, ``mode``, ``restore`` and (H5-1) the two counts, pinned in R1-08. The responses documented are 200, 401, 404, 429 and 503; D7: a 500 only if it does not name
    ``restore_state_unreadable`` (an unreadable restore state is a 200 now)."""
    print_section("R1-06: GET /panel/status in the OpenAPI document")
    document = app.openapi()
    operation = _status_operation(document)
    responses = operation.get("responses", {})
    assert DOCUMENTED_RESPONSES <= set(responses) <= DOCUMENTED_RESPONSES | OPTIONAL_RESPONSES, f"the route documents the responses {sorted(DOCUMENTED_RESPONSES)}, a 500 at most beside them: {sorted(responses)}"
    gone = (responses.get("500") or {}).get("description", "")
    assert GONE_CODE not in gone, f"D7: an unreadable restore state is a 200 now, the route's 500 must not document {GONE_CODE}: {gone!r}"

    schema = responses["200"].get("content", {}).get("application/json", {}).get("schema")
    assert schema == {"$ref": "#/components/schemas/PanelStatusResponse"}, f"the 200 of GET {STATUS_PATH} is PanelStatusResponse: {schema}"
    component = document.get("components", {}).get("schemas", {}).get("PanelStatusResponse", {})
    properties = component.get("properties", {})
    assert set(properties) == ANSWER_KEYS, f"PanelStatusResponse has exactly the properties {sorted(ANSWER_KEYS)} (H5-1: the two counts of the places): {component}"
    assert component.get("additionalProperties") is False, f"PanelStatusResponse forbids any other property (extra='forbid'): {component}"
    assert "admin_setup" in component.get("required", []), f"admin_setup is always in the answer: {component}"
    admin_setup = _resolved(properties["admin_setup"], document)
    assert (admin_setup.get("type"), sorted(admin_setup.get("enum", []))) == ("string", sorted(SETUP_STATES)), f"admin_setup is a string enum of the four states {list(SETUP_STATES)}: {admin_setup}"
    variants = properties["setup_expires_at"].get("anyOf", [])
    assert len(variants) == 2 and {"type": "string", "format": "date-time"} in variants and {"type": "null"} in variants, f"setup_expires_at is a date-time or null: {properties['setup_expires_at']}"
    print_success("PanelStatusResponse: admin_setup (four states), setup_expires_at (date-time or null); 200, 401, 404, 429, 503")


# red today: the OpenAPI document has no GET /api/v1/panel/status
def test_openapi_lists_the_status_route_under_the_hosting_panel_with_a_token_of_its_own(app):
    """R1-07 (§2, §3, Q2): the route's only tag is «Hosting panel», and its one security requirement is the scheme
    ``PanelStatusToken``, an HTTP bearer of its own: neither the backup's ``BackupPanelToken`` nor the wake-up's
    ``WakeToken``."""
    document = app.openapi()
    operation = _status_operation(document)
    scheme = document.get("components", {}).get("securitySchemes", {}).get(STATUS_SCHEME, {})

    assert operation.get("tags") == [HOSTING_PANEL_TAG], f"GET {STATUS_PATH} has the one tag {HOSTING_PANEL_TAG!r}: {operation.get('tags')}"
    assert operation.get("security") == [{STATUS_SCHEME: []}], f"GET {STATUS_PATH} asks for the status scope's own scheme {STATUS_SCHEME}: {operation.get('security')}"
    assert (scheme.get("type"), scheme.get("scheme")) == ("http", "bearer"), f"{STATUS_SCHEME} is an HTTP bearer scheme: {scheme}"
    print_success(f"GET {STATUS_PATH}: tag {HOSTING_PANEL_TAG!r}, scheme {STATUS_SCHEME} (bearer)")


# =============================================================================
# R1-08 .. R1-12 — H5-1: the counts of the places taken, and nothing that names a user
# =============================================================================

#: The two counts H5-1 adds to the answer: ``users_used`` (``registration_service.user_usage(session).used``) and
#: ``users_limit`` (``config.accounts.max_users()``, ``LIBREFOLIO_MAX_USERS``). Red until H5-1: the route answers neither.
COUNT_KEYS = ("users_used", "users_limit")
INVITE = AccountTokenPurpose.INVITE
VERIFICATION = AccountTokenPurpose.EMAIL_VERIFICATION
ADMIN_SETUP = AccountTokenPurpose.ADMIN_SETUP


async def _account(session: AsyncSession, *, active: bool = True, email: str | None = None) -> User:
    """An account of the in-memory database, with a username of its own."""
    username = f"h51_{uuid4().hex[:12]}"
    account = User(username=username, email=email or f"{username}@example.com", hashed_password="not-a-password-hash", is_active=active)
    session.add(account)
    await session.commit()
    return account


async def _token_of(session: AsyncSession, purpose: AccountTokenPurpose, *, state: str = "live", **arguments: Any) -> None:
    """A token of ``purpose`` in ``state``: ``live``, ``expired``, ``revoked`` or ``consumed``."""
    moment = utcnow()
    created = moment - DEFAULT_TTL[purpose] - timedelta(hours=1) if state == "expired" else moment - timedelta(minutes=5)
    issued = await token_service.issue_token(session, purpose, now=created, **arguments)
    if state == "consumed":
        assert await token_service.consume_token(session, issued.token, purpose, now=moment) is not None, "setup: the token was not consumed"
    elif state == "revoked":
        assert await token_service.revoke_tokens(session, token_id=issued.record.id, now=moment) == 1, "setup: the token was not revoked"
    await session.commit()


async def _seed(session: AsyncSession, *, active: int = 0, invitations: int = 0, waiting_verification: int = 0, waiting_setup: int = 0) -> None:
    """The places taken, by what each one is: active accounts, live invitations, inactive accounts with a live
    verification link, inactive accounts with a setup link none of which was used."""
    for _ in range(active):
        await _account(session)
    for _ in range(invitations):
        await _token_of(session, INVITE)
    for _ in range(waiting_verification):
        await _token_of(session, VERIFICATION, user_id=(await _account(session, active=False)).id)
    for _ in range(waiting_setup):
        await _token_of(session, ADMIN_SETUP, user_id=(await _account(session, active=False)).id)


async def _seed_places_that_do_not_count(session: AsyncSession) -> None:
    """What holds no place: an inactive account without a link, a spent or expired or withdrawn invitation, an inactive
    account whose verification link expired or was withdrawn, one whose setup link was consumed."""
    await _account(session, active=False)
    for state in ("expired", "revoked", "consumed"):
        await _token_of(session, INVITE, state=state)
    for state in ("expired", "revoked"):
        await _token_of(session, VERIFICATION, state=state, user_id=(await _account(session, active=False)).id)
    await _token_of(session, ADMIN_SETUP, state="consumed", user_id=(await _account(session, active=False)).id)


async def _once_only(session: AsyncSession) -> None:
    """Accounts that hold one place, whatever they wait for: an active account with a live verification link, and a
    waiting account with two live links."""
    await _token_of(session, VERIFICATION, user_id=(await _account(session)).id)
    waiting = await _account(session, active=False)
    await _token_of(session, VERIFICATION, user_id=waiting.id)
    await _token_of(session, VERIFICATION, user_id=waiting.id)


async def _status_body(instance: InProcess, monkeypatch: pytest.MonkeyPatch) -> tuple[httpx.Response, dict[str, Any]]:
    """``GET /panel/status`` with the status token, the setup read through the stand-in (none): the response and its JSON
    body, the test failing when the answer is not a 200 with a JSON object."""
    _install_route(monkeypatch, SetupStatusStandIn(SetupStateStandIn.NONE))
    token = _token()
    monkeypatch.setenv(STATUS_TOKEN_VARIABLE, token)
    response = await _send(instance.app, "GET", STATUS_PATH, _bearer(token))
    status, body = _answer(response)
    assert status == 200 and isinstance(body, dict), f"GET {STATUS_PATH} with its token answers 200 with an object: {response.status_code} {response.text}"
    return response, body


# red today: the answer has no users_used and no users_limit
@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("seeding", "used"),
    [
        pytest.param({}, 0, id="no-user"),
        pytest.param({"active": 3}, 3, id="active-accounts"),
        pytest.param({"invitations": 2}, 2, id="live-invitations"),
        pytest.param({"waiting_verification": 2}, 2, id="accounts-waiting-for-their-email-verification"),
        pytest.param({"waiting_setup": 1}, 1, id="the-account-waiting-for-its-setup"),
        pytest.param({"active": 2, "invitations": 3, "waiting_verification": 2, "waiting_setup": 1}, 8, id="all-of-them-together"),
    ],
)
async def test_the_status_counts_the_places_taken(in_process, monkeypatch, seeding, used):
    """R1-08 (H5-1): ``users_used`` is ``registration_service.user_usage(session).used``: the active accounts, the live
    invitations, and the inactive accounts that wait for their email verification (a live link) or for the initial
    administrator's setup (a link none of which was used). Barrier: what the service itself counts on the same session
    equals the expected figure, so the seeding is what the case says."""
    print_section(f"R1-08: users_used with {seeding or 'no user'}")
    await _seed(in_process.session, **seeding)
    assert (await registration_service.user_usage(in_process.session)).used == used, f"Barrier: user_usage counts {used} places for {seeding}"

    response, body = await _status_body(in_process, monkeypatch)

    assert body.get("users_used") == used and isinstance(body.get("users_used"), int), f"users_used is the {used} places user_usage counts, an integer: {response.text}"
    print_success(f"{seeding or 'no user'}: users_used {used}")


# red today: the answer has no users_used
@pytest.mark.asyncio
async def test_the_status_counts_each_account_and_only_the_places_that_hold_one(in_process, monkeypatch):
    """R1-08b (H5-1): an account counts once whatever it waits for (an active account with a live verification link; a
    waiting account with two live links), and what holds no place does not count (an inactive account without a link, an
    invitation expired, withdrawn or spent, a verification link expired or withdrawn, a setup link consumed). One active
    account beside them: ``users_used`` 3. Barrier: ``user_usage`` says 3 on the same session."""
    print_section("R1-08b: each account once, the places that hold none not at all")
    await _account(in_process.session)
    await _once_only(in_process.session)
    await _seed_places_that_do_not_count(in_process.session)
    assert (await registration_service.user_usage(in_process.session)).used == 3, "Barrier: user_usage counts 3 places"

    response, body = await _status_body(in_process, monkeypatch)

    assert body.get("users_used") == 3, f"users_used counts each account once and no place that holds none: {response.text}"
    print_success("users_used 3: once each, nothing for what holds no place")


# red today: the answer has no users_limit
@pytest.mark.asyncio
@pytest.mark.parametrize(("variable", "limit"), [(None, None), ("5", 5)], ids=["unset", "five"])
async def test_the_status_gives_the_limit_of_users_or_null(in_process, monkeypatch, variable, limit):
    """R1-09 (H5-1): ``users_limit`` is ``config.accounts.max_users()``: null while ``LIBREFOLIO_MAX_USERS`` is unset, the
    number with ``LIBREFOLIO_MAX_USERS=5``, an integer. The count beside it (two active accounts) does not move with the
    limit."""
    print_section(f"R1-09: users_limit with {MAX_USERS_VARIABLE}={variable!r}")
    await _seed(in_process.session, active=2)
    if variable is not None:
        monkeypatch.setenv(MAX_USERS_VARIABLE, variable)

    response, body = await _status_body(in_process, monkeypatch)

    assert "users_limit" in body and body["users_limit"] == limit, f"{MAX_USERS_VARIABLE}={variable!r}: users_limit is {limit!r}: {response.text}"
    assert limit is None or (isinstance(body["users_limit"], int) and not isinstance(body["users_limit"], bool)), f"users_limit is an integer: {response.text}"
    assert body.get("users_used") == 2, f"users_used does not depend on the limit: {response.text}"
    print_success(f"{MAX_USERS_VARIABLE}={variable!r}: users_limit {limit!r}")


# red today: the answer has no counts, so the barrier holding them fails
@pytest.mark.asyncio
async def test_the_status_never_shows_the_username_or_email_of_a_user(in_process, monkeypatch):
    """R1-10 (H5-1): counts only. Accounts of every kind the count reads (an active one, one waiting for its email
    verification, the one waiting for its setup) and an invitation addressed to an email carry canary usernames and
    emails of this test; no canary is anywhere in the answer, status, headers and raw body alike. Barriers: the four
    places are counted (``users_used`` 4), so the canaries are in the rows the count read, and the two keys are in the
    answer."""
    print_section("R1-10: GET /panel/status shows no username and no email")
    canaries: list[str] = []

    async def canary_account(active: bool) -> User:
        marker = f"h51-canary-{uuid4().hex[:12]}"
        account = await _account(in_process.session, active=active, email=f"{marker}@canary.example")
        account.username = marker
        in_process.session.add(account)
        await in_process.session.commit()
        canaries.extend((account.username, account.email))
        return account

    await canary_account(active=True)
    await _token_of(in_process.session, VERIFICATION, user_id=(await canary_account(active=False)).id)
    await _token_of(in_process.session, ADMIN_SETUP, user_id=(await canary_account(active=False)).id)
    invited = f"h51-canary-{uuid4().hex[:12]}@canary.example"
    canaries.append(invited)
    await _token_of(in_process.session, INVITE, email=invited)
    assert (await registration_service.user_usage(in_process.session)).used == 4, "Barrier: the four places are counted"

    response, body = await _status_body(in_process, monkeypatch)

    assert body.get("users_used") == 4 and set(COUNT_KEYS) <= set(body), f"Barrier: the answer carries the counts of the four places: {response.text}"
    shown = _everything_shown(response)
    assert [canary for canary in canaries if canary in shown] == [], f"the answer shows a username or an email: {shown}"
    print_success("four places counted, none of the eight canaries in the answer")


# red today: PanelStatusResponse has neither property
def test_openapi_documents_the_two_counts_as_integers(app):
    """R1-11 (H5-1): in the document, ``PanelStatusResponse`` has the properties ``users_used``, an integer with a minimum
    of 0, and ``users_limit``, an integer with a minimum of 1 or null, and no other property (``additionalProperties: false``): the answer
    holds exactly ``ANSWER_KEYS``."""
    print_section("R1-11: PanelStatusResponse in the OpenAPI document, the two counts")
    document = app.openapi()
    component = document.get("components", {}).get("schemas", {}).get("PanelStatusResponse", {})
    properties = component.get("properties", {})

    assert set(properties) == ANSWER_KEYS, f"PanelStatusResponse has exactly the properties {sorted(ANSWER_KEYS)}: {sorted(properties)}"
    assert component.get("additionalProperties") is False, f"PanelStatusResponse forbids any other property: {component}"
    used = _resolved(properties.get("users_used", {}), document)
    assert (used.get("type"), used.get("minimum")) == ("integer", 0), f"users_used is an integer with a minimum of 0: {used}"
    variants = properties.get("users_limit", {}).get("anyOf", [])
    integer_variants = [variant for variant in variants if variant.get("type") == "integer"]
    assert len(variants) == 2 and {"type": "null"} in variants and len(integer_variants) == 1, f"users_limit is an integer or null: {properties.get('users_limit')}"
    assert integer_variants[0].get("minimum") == 1, f"users_limit, when a number, is at least 1 (LIBREFOLIO_MAX_USERS): {integer_variants[0]}"
    print_success("users_used: integer, minimum 0; users_limit: integer (minimum 1) or null; no other property")


# red today: the answer has no counts in either case
@pytest.mark.asyncio
@pytest.mark.parametrize("case", ["awaiting-restore", "restore-unreadable"])
async def test_the_counts_are_in_the_answer_while_awaiting_restore_and_with_an_unreadable_restore(in_process, monkeypatch, case):
    """R1-12 (H5-1): the answer carries both keys in the awaiting-restore mode and when the state of the restore cannot be
    read (200 with ``restore.state`` ``unreadable``, D7), with the figures of the database (two active accounts, the
    limit 7). Barrier: the mode or the restore says what the case claims."""
    print_section(f"R1-12: the counts while {case}")
    await _seed(in_process.session, active=2)
    monkeypatch.setenv(MAX_USERS_VARIABLE, "7")
    if case == "awaiting-restore":
        monkeypatch.setenv("LIBREFOLIO_AWAIT_RESTORE", "1")
    else:

        def unreadable(_root: Any) -> Any:
            raise restore_apply.RestoreStateUnreadableError("invalid")

        monkeypatch.setattr(restore_apply, "read_restore", unreadable)

    response, body = await _status_body(in_process, monkeypatch)

    if case == "awaiting-restore":
        assert body.get("mode") == "awaiting_restore", f"Barrier: the mode is awaiting_restore: {response.text}"
    else:
        assert (body.get("restore") or {}).get("state") == "unreadable", f"Barrier: the restore is unreadable: {response.text}"
    assert set(body) == ANSWER_KEYS, f"{case}: the answer holds exactly {sorted(ANSWER_KEYS)}: {response.text}"
    assert (body["users_used"], body["users_limit"]) == (2, 7), f"{case}: users_used 2 and users_limit 7: {response.text}"
    print_success(f"{case}: users_used 2, users_limit 7")


# =============================================================================
# R1-13 .. R1-17 — H5-4: the change of the owner's address, as ``owner_email_change``
# =============================================================================

#: The key H5-4 adds (``Literal["pending", "blocked"] | None``, default null) and the function that fills it, read through the
#: module so that a test can stand in for it: ``instance_owner.owner_change_status(session)``.
OWNER_KEY = "owner_email_change"
OWNER_STATES = (None, "pending", "blocked")
#: Sentinel addresses and names: the fake knows them, the answer must not.
OWNER_CANARIES = ("h54-old-owner-canary@canary.example", "h54-new-owner-canary@canary.example", "h54-owner-username-canary")


@dataclass
class OwnerChangeStandIn:
    """The stand-in of ``instance_owner.owner_change_status(session)``: records the sessions it gets, answers ``answer``, and
    holds sentinel addresses and a name in its own state, which the route has no way to read."""

    answer: Any
    sessions: list[Any]
    holds: tuple[str, ...] = OWNER_CANARIES

    async def __call__(self, session: Any) -> Any:
        self.sessions.append(session)
        return self.answer


def _stand_in_for_owner_change(monkeypatch: pytest.MonkeyPatch, answer: Any) -> OwnerChangeStandIn:
    """Until the test ends, ``instance_owner.owner_change_status`` is the recording stand-in answering ``answer``. The route
    must call it through the module (``instance_owner.owner_change_status``), or this patch never reaches it."""
    stand_in = OwnerChangeStandIn(answer, [])
    monkeypatch.setattr(instance_owner, "owner_change_status", stand_in)
    return stand_in


# red today: the answer has no owner_email_change
@pytest.mark.asyncio
@pytest.mark.parametrize("state", OWNER_STATES, ids=["none", "pending", "blocked"])
async def test_the_status_gives_the_state_of_the_owners_email_change(in_process, monkeypatch, state):
    """R1-13 (H5-4): ``owner_email_change`` is what ``instance_owner.owner_change_status(session)`` answers: null for None,
    ``pending``, ``blocked``; the function is called once, with the request's own database session. Barrier: the stand-in was
    called (the patch reached the route's call)."""
    print_section(f"R1-13: owner_email_change {state!r}")
    stand_in = _stand_in_for_owner_change(monkeypatch, state)

    response, body = await _status_body(in_process, monkeypatch)

    assert OWNER_KEY in body, f"the answer always carries {OWNER_KEY}: {response.text}"
    assert body[OWNER_KEY] == state, f"owner_change_status answered {state!r}: {OWNER_KEY} says the same: {response.text}"
    assert len(stand_in.sessions) == 1 and stand_in.sessions[0] is in_process.session, f"owner_change_status is called once per request, with the request's own session: {stand_in.sessions!r}"
    print_success(f"owner_email_change {state!r}")


# red today: the answer has no owner_email_change
@pytest.mark.asyncio
async def test_the_owner_key_is_present_in_every_mode_and_the_answer_keeps_its_fourteen_keys(in_process, monkeypatch):
    """R1-14 (H5-4): the key is in the answer whatever the instance does: the default (nothing waits, real function on an empty
    database: null), the awaiting-restore mode, and an unreadable restore; the answer holds exactly ``ANSWER_KEYS``, fourteen keys (H5-8, CL-9, CLD-14, CLD-3d, CLD-6)."""
    print_section("R1-14: owner_email_change always present, fourteen keys")
    assert len(ANSWER_KEYS) == 14, "Barrier: ANSWER_KEYS is the fourteen keys of the contract (H5-8, CL-9, CLD-14, CLD-3d, CLD-6)"

    response, body = await _status_body(in_process, monkeypatch)
    assert set(body) == ANSWER_KEYS and body[OWNER_KEY] is None, f"default: exactly the fourteen keys, {OWNER_KEY} null (an empty database, no managed profile): {response.text}"

    monkeypatch.setenv("LIBREFOLIO_AWAIT_RESTORE", "1")
    response, body = await _status_body(in_process, monkeypatch)
    assert body.get("mode") == "awaiting_restore", f"Barrier: the mode is awaiting_restore: {response.text}"
    assert set(body) == ANSWER_KEYS and body[OWNER_KEY] is None, f"awaiting restore: exactly the fourteen keys: {response.text}"

    def unreadable(_root: Any) -> Any:
        raise restore_apply.RestoreStateUnreadableError("invalid")

    monkeypatch.delenv("LIBREFOLIO_AWAIT_RESTORE")
    monkeypatch.setattr(restore_apply, "read_restore", unreadable)
    response, body = await _status_body(in_process, monkeypatch)
    assert (body.get("restore") or {}).get("state") == "unreadable", f"Barrier: the restore is unreadable: {response.text}"
    assert set(body) == ANSWER_KEYS and body[OWNER_KEY] is None, f"unreadable restore: exactly the fourteen keys: {response.text}"
    print_success("fourteen keys in every mode")


# red today: the answer has no owner_email_change, so the barrier on it fails
@pytest.mark.asyncio
@pytest.mark.parametrize("state", ["pending", "blocked"])
async def test_the_status_never_shows_an_address_or_a_username_of_the_owner(in_process, monkeypatch, state):
    """R1-15 (H5-4): the state only. The stand-in holds sentinel addresses and a user name; neither is anywhere in the answer
    (status, headers, raw body), and the value of the key is the bare word. Barriers: the key says ``state`` (so the answer was
    built from the function), and the stand-in was called."""
    print_section(f"R1-15: no address with owner_email_change {state!r}")
    stand_in = _stand_in_for_owner_change(monkeypatch, state)

    response, body = await _status_body(in_process, monkeypatch)

    assert body.get(OWNER_KEY) == state and stand_in.sessions, f"Barrier: the answer carries {OWNER_KEY} {state!r} from the function: {response.text}"
    shown = _everything_shown(response)
    assert [canary for canary in OWNER_CANARIES if canary in shown] == [], f"the answer shows an address or a name of the owner: {shown}"
    assert "@" not in response.text, f"no address of any kind in the body: {response.text}"
    print_success(f"{state}: no sentinel in the answer")


# red today: PanelStatusResponse has no such property
def test_openapi_documents_owner_email_change_as_pending_blocked_or_null(app):
    """R1-16 (H5-4): in the document, ``PanelStatusResponse.owner_email_change`` is the enum ``pending`` / ``blocked`` or null
    (an ``anyOf`` of the two), not required, with a description; ``additionalProperties`` stays false and the properties are
    exactly ``ANSWER_KEYS``."""
    print_section("R1-16: owner_email_change in the OpenAPI document")
    document = app.openapi()
    component = document.get("components", {}).get("schemas", {}).get("PanelStatusResponse", {})
    properties = component.get("properties", {})

    assert set(properties) == ANSWER_KEYS, f"PanelStatusResponse has exactly the properties {sorted(ANSWER_KEYS)}: {sorted(properties)}"
    assert component.get("additionalProperties") is False, f"PanelStatusResponse forbids any other property: {component}"
    schema = properties[OWNER_KEY]
    variants = schema.get("anyOf", [])
    enums = [_resolved(variant, document) for variant in variants if variant != {"type": "null"}]
    assert len(variants) == 2 and {"type": "null"} in variants and len(enums) == 1, f"{OWNER_KEY} is an enum or null: {schema}"
    assert (enums[0].get("type"), sorted(enums[0].get("enum", []))) == ("string", ["blocked", "pending"]), f"{OWNER_KEY} is pending or blocked when it is not null: {enums[0]}"
    assert OWNER_KEY not in component.get("required", []), f"{OWNER_KEY} has a default (null), so it is not required: {component.get('required')}"
    assert schema.get("default") is None and schema.get("description"), f"{OWNER_KEY} defaults to null and is described: {schema}"
    print_success("owner_email_change: pending | blocked | null, default null")


# red today: the answer has no owner_email_change
@pytest.mark.asyncio
async def test_the_owner_change_does_not_change_the_other_answers_or_the_refusals(in_process, monkeypatch):
    """R1-17 (H5-4): a ``blocked`` change moves nothing else: the setup, mode, restore and counts are what they were, and the
    answer to a request without the token is still the scope's own 401, whole (the function is not even called for it)."""
    print_section("R1-17: the owner change touches nothing else")
    stand_in = _stand_in_for_owner_change(monkeypatch, "blocked")
    response, body = await _status_body(in_process, monkeypatch)
    assert body == {
        "admin_setup": "none",
        "setup_expires_at": None,
        "mode": "normal",
        "restore": None,
        "users_used": 0,
        "users_limit": None,
        OWNER_KEY: "blocked",
        "instance_key": "ok",
        "users_over_limit": False,
        "owner_language": None,
        "data_changed_at": None,
        "space_needed": None,
        "owner_link": None,
        "owner_email_confirmed": None,
    }, f"the whole answer, blocked change (fourteen keys): {response.text}"

    calls = len(stand_in.sessions)
    refused = await _send(in_process.app, "GET", STATUS_PATH, None)
    assert _answer(refused) == (401, UNAUTHORIZED_ANSWER), f"without the token the 401 is unchanged: {refused.status_code} {refused.text}"
    assert len(stand_in.sessions) == calls, "a refused request does not read the owner's change"
    print_success("answer whole; 401 unchanged")


# =============================================================================
# R1-18 .. R1-26 — H5-8: ``users_over_limit``, whether the active accounts outnumber the limit, never who
# =============================================================================

#: The key H5-8 adds (a boolean, required, declared right after ``instance_key``). Its value is
#: ``await user_limit_service.over_limit_state(session) is not None``: the state exists only while the ACTIVE accounts
#: outnumber the valid limit ``LIBREFOLIO_MAX_USERS`` (strictly); live invitations and accounts waiting for their
#: verification or their setup are places, not users, and do not count; no limit is never a state. Read again at every
#: request, nothing stored. Red until H5-8: the answer has no ``users_over_limit``.
OVER_KEY = "users_over_limit"


async def _over(instance: InProcess, monkeypatch: pytest.MonkeyPatch) -> tuple[httpx.Response, Any]:
    """The answer to the status request and its ``users_over_limit`` (a missing key reads as ``"<missing>"``, never as false)."""
    response, body = await _status_body(instance, monkeypatch)
    return response, body.get(OVER_KEY, "<missing>")


# red today: the answer has no users_over_limit
@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("seeding", "limit", "over"),
    [
        pytest.param({"active": 4}, None, False, id="no-limit-never-over-however-many-accounts"),
        pytest.param({"active": 2}, "3", False, id="active-below-the-limit"),
        pytest.param({"active": 3}, "3", False, id="active-equal-to-the-limit-is-not-over"),
        pytest.param({"active": 4}, "3", True, id="active-above-the-limit"),
    ],
)
async def test_the_status_says_whether_the_active_accounts_outnumber_the_limit(in_process, monkeypatch, seeding, limit, over):
    """R1-18 (H5-8): ``users_over_limit`` is false with no limit, with the active accounts below the limit and equal to it,
    true only strictly above it, always a boolean (``True`` / ``False``, never null). Barrier: what the service itself
    says on the same session is the expected state, so the seeding is what the case says."""
    print_section(f"R1-18: users_over_limit with {seeding} and {MAX_USERS_VARIABLE}={limit!r}")
    await _seed(in_process.session, **seeding)
    if limit is not None:
        monkeypatch.setenv(MAX_USERS_VARIABLE, limit)
    assert (await user_limit_service.over_limit_state(in_process.session) is not None) is over, f"Barrier: over_limit_state agrees the case is {'over' if over else 'not over'} the limit"

    response, value = await _over(in_process, monkeypatch)

    assert value is over, f"{seeding} active against {MAX_USERS_VARIABLE}={limit!r}: users_over_limit is {over!r}, a boolean: {response.text}"
    print_success(f"{seeding} / {limit!r}: users_over_limit {over}")


# red today: the answer has no users_over_limit
@pytest.mark.asyncio
async def test_only_active_accounts_decide_the_places_that_wait_do_not(in_process, monkeypatch):
    """R1-19 (H5-8): the limit is 2 and two accounts are active. Beside them live invitations, accounts waiting for their
    email verification and the account waiting for its setup take places (``users_used`` 8, far above the limit) and are
    not users: ``users_over_limit`` stays false. Barriers: ``users_used`` is 8 and the limit 2, and the service says
    there is no state."""
    print_section("R1-19: invitations and waiting accounts do not make the instance over the limit")
    await _seed(in_process.session, active=2, invitations=3, waiting_verification=2, waiting_setup=1)
    monkeypatch.setenv(MAX_USERS_VARIABLE, "2")
    assert (await registration_service.user_usage(in_process.session)).used == 8 and await user_limit_service.over_limit_state(in_process.session) is None, "Barrier: eight places taken, two of them users, no state"

    response, body = await _status_body(in_process, monkeypatch)

    assert (body.get("users_used"), body.get("users_limit")) == (8, 2), f"Barrier: eight places against a limit of 2: {response.text}"
    assert body.get(OVER_KEY) is False, f"places that wait are not users: users_over_limit is false with two active accounts and a limit of 2: {response.text}"
    print_success("8 places, 2 active, limit 2: not over")


# red today: the answer has no users_over_limit
@pytest.mark.asyncio
async def test_a_deactivated_account_does_not_count(in_process, monkeypatch):
    """R1-20 (H5-8): the limit is 2. Three active accounts: over. One of them deactivated (the account stays, with no
    link): the two left do not outnumber the limit, at the next request. Inactive accounts added beside them change
    nothing. Barrier: the first answer is true, so the second one's false comes from the deactivation."""
    print_section("R1-20: a deactivated account does not count")
    accounts = [await _account(in_process.session) for _ in range(3)]
    monkeypatch.setenv(MAX_USERS_VARIABLE, "2")

    _, before = await _over(in_process, monkeypatch)
    accounts[0].is_active = False
    in_process.session.add(accounts[0])
    await in_process.session.commit()
    for _ in range(3):
        await _account(in_process.session, active=False)
    response, after = await _over(in_process, monkeypatch)

    assert before is True, f"Barrier: three active accounts against a limit of 2 is over: {before!r}"
    assert after is False, f"one account deactivated and three inactive ones added: two active accounts, a limit of 2, not over: {response.text}"
    print_success("3 active: over; 1 deactivated, 3 inactive added: not over")


# red today: the answer has no users_over_limit
@pytest.mark.asyncio
async def test_the_answer_follows_the_limit_and_the_accounts_at_the_next_request(in_process, monkeypatch):
    """R1-21 (H5-8): nothing is stored, the state is read again at each request. Three active accounts: limit 2 → true;
    limit raised to 3 → false; lowered to 1 → true; the limit removed → false; limit 2 again → true; one more account
    keeps it true while a limit of 4 clears it. Every answer is read in the same process with the same session."""
    print_section("R1-21: users_over_limit is recomputed at each request")
    await _seed(in_process.session, active=3)
    steps = [("2", True), ("3", False), ("1", True), (None, False), ("2", True)]
    seen = []

    for limit, expected in steps:
        if limit is None:
            monkeypatch.delenv(MAX_USERS_VARIABLE)
        else:
            monkeypatch.setenv(MAX_USERS_VARIABLE, limit)
        _, value = await _over(in_process, monkeypatch)
        seen.append((limit, value, expected))
    await _account(in_process.session)
    monkeypatch.setenv(MAX_USERS_VARIABLE, "3")
    _, with_a_fourth = await _over(in_process, monkeypatch)
    monkeypatch.setenv(MAX_USERS_VARIABLE, "4")
    _, room_again = await _over(in_process, monkeypatch)

    assert [(limit, value) for limit, value, _ in seen] == [(limit, expected) for limit, _, expected in seen], f"users_over_limit at each request, limit by limit (three accounts): {seen}"
    assert (with_a_fourth, room_again) == (True, False), f"a fourth account against a limit of 3 is over, against 4 is not: {with_a_fourth!r}, {room_again!r}"
    print_success("limit and accounts changed between requests: the answer follows at the next one")


# red today: the answer has no users_over_limit
@pytest.mark.asyncio
@pytest.mark.parametrize("answer", [None, "state"], ids=["no-state", "a-state"])
async def test_the_value_is_whether_over_limit_state_is_not_none(in_process, monkeypatch, answer):
    """R1-22 (H5-8): ``users_over_limit`` is ``await user_limit_service.over_limit_state(session) is not None``, the function
    called through the module, once per request, with the request's own database session: a stand-in answering None gives
    false, one answering a state gives true, whatever the real accounts and limit are (none here). Barrier: the stand-in was
    called, so the patch reached the route's call."""
    print_section(f"R1-22: users_over_limit from over_limit_state ({answer!r})")
    sessions: list[Any] = []
    state = user_limit_service.OverLimitState(active=9, max_users=2, live_invites=0, waiting_accounts=0) if answer else None

    async def stand_in(session: Any) -> Any:
        sessions.append(session)
        return state

    monkeypatch.setattr(user_limit_service, "over_limit_state", stand_in)

    response, value = await _over(in_process, monkeypatch)

    assert len(sessions) >= 1 and all(session is in_process.session for session in sessions), f"Barrier: over_limit_state is called with the request's own session: {sessions!r}"
    assert value is (state is not None), f"over_limit_state answered {state!r}: users_over_limit is {state is not None}: {response.text}"
    print_success(f"over_limit_state {state!r}: users_over_limit {state is not None}")


# red today: the answer has no users_over_limit
@pytest.mark.asyncio
async def test_the_status_never_says_who_is_over_the_limit(in_process, monkeypatch):
    """R1-23 (H5-8): one yes or no. Accounts over the limit carry canary usernames and emails of this test (and so does an
    invitation); none is anywhere in the answer (status, headers, raw body). Barriers: the key is true and the service
    sees the state, so the canaries are in the rows the state was read from."""
    print_section("R1-23: users_over_limit names nobody")
    canaries: list[str] = []
    for _ in range(3):
        marker = f"h58-canary-{uuid4().hex[:12]}"
        account = await _account(in_process.session, email=f"{marker}@canary.example")
        account.username = marker
        in_process.session.add(account)
        canaries.extend((marker, account.email))
    invited = f"h58-canary-{uuid4().hex[:12]}@canary.example"
    canaries.append(invited)
    await in_process.session.commit()
    await _token_of(in_process.session, INVITE, email=invited)
    monkeypatch.setenv(MAX_USERS_VARIABLE, "2")
    assert await user_limit_service.over_limit_state(in_process.session) is not None, "Barrier: three active accounts against a limit of 2"

    response, value = await _over(in_process, monkeypatch)

    assert value is True, f"Barrier: the answer says the instance is over the limit: {response.text}"
    shown = _everything_shown(response)
    assert [canary for canary in canaries if canary in shown] == [], f"the answer shows a username or an email: {shown}"
    assert "@" not in response.text, f"no address of any kind in the body: {response.text}"
    print_success("over the limit: true, none of the eight canaries in the answer")


# red today: the answer has no users_over_limit
@pytest.mark.asyncio
@pytest.mark.parametrize("case", ["blocked", "awaiting-restore", "restore-unreadable"])
async def test_users_over_limit_answers_on_a_blocked_awaiting_or_unreadable_restore_instance(in_process, monkeypatch, case):
    """R1-24 (H5-8): the key is in the answer, with the figure of the database, when the instance is blocked
    (``LIBREFOLIO_BLOCKED=1``), awaiting its restore, or has a restore state that cannot be read (200 with
    ``restore.state`` ``unreadable``), as the other fields are: here three active accounts against a limit of 2, true.
    Barrier: the block, the mode or the restore says what the case claims."""
    print_section(f"R1-24: users_over_limit while {case}")
    await _seed(in_process.session, active=3)
    monkeypatch.setenv(MAX_USERS_VARIABLE, "2")
    if case == "blocked":
        monkeypatch.setenv(BLOCKED_VARIABLE, "1")
        assert instance_blocked(), f"Precondition: {BLOCKED_VARIABLE}=1 blocks the instance"
    elif case == "awaiting-restore":
        monkeypatch.setenv("LIBREFOLIO_AWAIT_RESTORE", "1")
    else:

        def unreadable(_root: Any) -> Any:
            raise restore_apply.RestoreStateUnreadableError("invalid")

        monkeypatch.setattr(restore_apply, "read_restore", unreadable)

    response, body = await _status_body(in_process, monkeypatch)

    if case == "awaiting-restore":
        assert body.get("mode") == "awaiting_restore", f"Barrier: the mode is awaiting_restore: {response.text}"
    elif case == "restore-unreadable":
        assert (body.get("restore") or {}).get("state") == "unreadable", f"Barrier: the restore is unreadable: {response.text}"
    assert set(body) == ANSWER_KEYS, f"{case}: the answer holds exactly {sorted(ANSWER_KEYS)}: {response.text}"
    assert body[OVER_KEY] is True, f"{case}: three active accounts against a limit of 2: users_over_limit is true: {response.text}"
    print_success(f"{case}: users_over_limit true")


# red today: PanelStatusResponse has no such property
def test_openapi_documents_users_over_limit_as_a_required_boolean_after_instance_key(app):
    """R1-25 (H5-8): in the document, ``PanelStatusResponse.users_over_limit`` is a boolean, required (no default, so the
    generated client reads it as always there), declared right after ``instance_key`` (CL-9: ``owner_language`` follows it, the tenth property; where CLD-14 declares ``data_changed_at`` is not pinned);
    ``additionalProperties`` stays false and the properties are exactly ``ANSWER_KEYS``."""
    print_section("R1-25: users_over_limit in the OpenAPI document")
    document = app.openapi()
    component = document.get("components", {}).get("schemas", {}).get("PanelStatusResponse", {})
    properties = component.get("properties", {})

    assert set(properties) == ANSWER_KEYS, f"PanelStatusResponse has exactly the properties {sorted(ANSWER_KEYS)}: {sorted(properties)}"
    assert component.get("additionalProperties") is False, f"PanelStatusResponse forbids any other property: {component}"
    schema = _resolved(properties.get(OVER_KEY, {}), document)
    assert schema.get("type") == "boolean" and "default" not in schema, f"{OVER_KEY} is a boolean without a default: {schema}"
    assert OVER_KEY in component.get("required", []), f"{OVER_KEY} is always in the answer, so it is required: {component.get('required')}"
    assert schema.get("description"), f"{OVER_KEY} is described: {schema}"
    order = list(properties)
    assert order[order.index("instance_key") + 1] == OVER_KEY, f"{OVER_KEY} is declared right after instance_key: {order}"
    assert set(order[order.index("instance_key") + 1 :]) - {DATA_CHANGED_KEY, "space_needed", LINK_KEY, CONFIRMED_KEY} == {
        OVER_KEY,
        OWNER_LANGUAGE_KEY,
    }, f"CL-9: after instance_key only {OVER_KEY}, {OWNER_LANGUAGE_KEY} and, wherever they are, {DATA_CHANGED_KEY}, space_needed (CLD-3d), {LINK_KEY} (CLD-6) and {CONFIRMED_KEY}: {order}"
    print_success("users_over_limit: boolean, required, right after instance_key")


# red today: the answer has no users_over_limit
@pytest.mark.asyncio
async def test_the_refusals_are_unchanged_by_the_over_limit_key(in_process, monkeypatch):
    """R1-26 (H5-8): over the limit, a request without the token still gets the scope's own 401, whole, and the function that
    reads the state is not even called for it. Barrier: the request with the token, right after, says true."""
    print_section("R1-26: the 401 is unchanged on an instance over the limit")
    await _seed(in_process.session, active=3)
    monkeypatch.setenv(MAX_USERS_VARIABLE, "2")
    calls: list[Any] = []
    real = user_limit_service.over_limit_state

    async def recording(session: Any) -> Any:
        calls.append(session)
        return await real(session)

    monkeypatch.setattr(user_limit_service, "over_limit_state", recording)
    _install_route(monkeypatch, SetupStatusStandIn(SetupStateStandIn.NONE))
    token = _token()
    monkeypatch.setenv(STATUS_TOKEN_VARIABLE, token)

    refused = await _send(in_process.app, "GET", STATUS_PATH, None)
    read_when_refused = list(calls)
    accepted = await _send(in_process.app, "GET", STATUS_PATH, _bearer(token))

    assert _answer(accepted)[1].get(OVER_KEY) is True, f"Barrier: with the token the answer says true: {accepted.text}"
    assert _answer(refused) == (401, UNAUTHORIZED_ANSWER), f"without the token the 401 is unchanged: {refused.status_code} {refused.text}"
    assert read_when_refused == [], f"a refused request does not read the state of the limit: {read_when_refused}"
    print_success("401 unchanged, the state not read for it")


# =============================================================================
# CL-1 — an unusable LIBREFOLIO_MAX_USERS is no limit and never a 500 (workstream H, checkpoint 1)
# =============================================================================


# red today: the answer is a 500 (users_limit 0 against the schema's minimum of 1)
@pytest.mark.asyncio
@pytest.mark.parametrize("value", ["0", "abc", "-3"], ids=["zero", "word", "negative"])
async def test_an_unusable_limit_of_users_answers_200_with_no_limit(in_process, monkeypatch, value):
    """CL-1b: ``LIBREFOLIO_MAX_USERS`` that the instance cannot read (``0``, a word, a negative number; the startup audit refuses it, but a
    panel that asks a running instance must still be answered): ``GET /panel/status`` answers 200, ``users_limit`` is null (there is no
    usable limit) and ``users_over_limit`` is false, with two active accounts that a limit of 0 would have outnumbered. Never a 500. The
    answer holds exactly ``ANSWER_KEYS``. Barrier: the same request with ``LIBREFOLIO_MAX_USERS=5`` says the limit 5, so the null comes
    from the value."""
    print_section(f"CL-1b: users_limit with {MAX_USERS_VARIABLE}={value!r}")
    await _seed(in_process.session, active=2)
    monkeypatch.setenv(MAX_USERS_VARIABLE, "5")
    _, control = await _status_body(in_process, monkeypatch)
    assert control.get("users_limit") == 5, f"Barrier: with a usable limit the answer says it: {control}"
    monkeypatch.setenv(MAX_USERS_VARIABLE, value)

    try:
        response, body = await _status_body(in_process, monkeypatch)
    except Exception as error:  # noqa: BLE001 — the in-process transport re-raises what the server would turn into a 500
        pytest.fail(f"red until CL-1: GET {STATUS_PATH} with {MAX_USERS_VARIABLE}={value!r} fails instead of answering 200 (a 500 on the wire): {error!r}", pytrace=False)

    assert set(body) == ANSWER_KEYS, f"{MAX_USERS_VARIABLE}={value!r}: the answer holds exactly {sorted(ANSWER_KEYS)}: {response.text}"
    assert body["users_limit"] is None, f"{MAX_USERS_VARIABLE}={value!r} is no usable limit: users_limit is null: {response.text}"
    assert body["users_over_limit"] is False, f"{MAX_USERS_VARIABLE}={value!r}: with no usable limit the accounts cannot outnumber it: {response.text}"
    assert isinstance(body["users_used"], int) and not isinstance(body["users_used"], bool) and body["users_used"] >= 0, f"users_used is still a count: {response.text}"
    print_success(f"{value!r}: 200, users_limit null, users_over_limit false")


# =============================================================================
# CL-6 — restore.reason "owner_assignment": a committed restore that still waits for its owner
# =============================================================================

#: A restore of this stage, committed or not, as a confirmation and the starts after it leave it on disk (the file the
#: panel's route reads from the test's own data directory). ``owner_user_id`` is the account of the backup the restore names
#: for the owner; ``owner_outcome`` what the first start did with it.
RESTORE_STAGE_ID = "0123456789abcdef0123456789abcdef"
RESTORE_BACKUP_CREATED_AT = datetime(2026, 10, 23, 3, 0, 12, tzinfo=UTC)
RESTORE_FINISHED_AT = datetime(2026, 10, 23, 3, 30, tzinfo=UTC)
OWNER_ASSIGNMENT = "owner_assignment"


def _write_restore_state(status: str, *, owner_user_id: int | None = None, owner_outcome: str | None = None, reason: str | None = None) -> None:
    """The restore state file of the test's data directory, in phase ``status`` (``committed`` or ``rolled_back``)."""
    from backend.app.config import get_data_dir  # noqa: PLC0415 — resolved after the fixture pointed the data directory at tmp_path
    from backend.app.services.platform.instance_backup.paths import restore_state_path  # noqa: PLC0415

    root = get_data_dir()
    fields: dict[str, Any] = {}
    if status == "committed":
        fields.update(applied_at=RESTORE_FINISHED_AT - timedelta(minutes=5), finished_at=RESTORE_FINISHED_AT, session_version=int(RESTORE_FINISHED_AT.timestamp() * 1000))
    if status == "rolled_back":
        fields.update(finished_at=RESTORE_FINISHED_AT)
    state = restore_apply.RestoreState(
        status=status,
        stage_id=RESTORE_STAGE_ID,
        data_dir=str(root.resolve()),
        confirmed_at=datetime(2026, 10, 23, 2, 0, tzinfo=UTC),
        confirmed_by="cl6_confirmer",
        backup_created_at=RESTORE_BACKUP_CREATED_AT,
        backup_app_version="v1.3.0",
        action="same",
        owner_user_id=owner_user_id,
        owner_outcome=owner_outcome,
        reason=reason,
        **fields,
    )
    path = restore_state_path(root)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    path.write_text(state.model_dump_json(), encoding="utf-8")
    path.chmod(0o600)


# red today: the committed restore with a pending or refused owner answers reason null
@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("owner_user_id", "owner_outcome", "problem", "reason", "refusal"),
    [
        pytest.param(7, None, "pending", OWNER_ASSIGNMENT, "pending", id="owner-pending"),
        pytest.param(7, "error:EMAIL_TAKEN", "EMAIL_TAKEN", OWNER_ASSIGNMENT, "email_taken", id="owner-refused-email-taken"),
        pytest.param(7, "error:USER_NOT_FOUND", "USER_NOT_FOUND", OWNER_ASSIGNMENT, "user_not_found", id="owner-refused-user-not-found"),
        pytest.param(7, "error:NOT_MANAGED", "NOT_MANAGED", OWNER_ASSIGNMENT, "not_managed", id="owner-refused-not-managed"),
        pytest.param(7, "error:OWNER_EMAIL_NOT_SET", "OWNER_EMAIL_NOT_SET", OWNER_ASSIGNMENT, "owner_email_not_set", id="owner-refused-email-not-set"),
        pytest.param(7, "error:A_CODE_OF_TOMORROW", "A_CODE_OF_TOMORROW", OWNER_ASSIGNMENT, "unknown", id="owner-refused-by-a-code-not-known"),
        pytest.param(7, "sent", None, None, None, id="owner-assigned-sent"),
        pytest.param(7, "link_only", None, None, None, id="owner-assigned-link-only"),
        pytest.param(None, None, None, None, None, id="restore-names-no-owner"),
        pytest.param(None, "none", None, None, None, id="nobody-could-be-picked"),
    ],
)
async def test_a_committed_restore_says_owner_assignment_while_the_owner_has_no_account(in_process, monkeypatch, owner_user_id, owner_outcome, problem, reason, refusal):
    """CL-6a: ``restore`` of the panel's status for a committed restore: ``state`` ``committed`` and ``reason`` ``owner_assignment`` while
    ``apply.owner_assignment_problem`` is not None (the owner is ``pending``, or the first start refused them with ``error:<CODE>``); the
    reason stays what the state file says (null for a plain committed restore) when the owner was assigned (``sent``, ``link_only``) or the
    restore names nobody. Barrier: ``owner_assignment_problem`` itself says what the case claims; the other fields of the summary are the
    state file's. ``owner_refusal`` (request 161) says why, in one word: the refusal, ``pending``, or null; the instance is not
    managed here, so it never says ``no_account``."""
    print_section(f"CL-6a: committed restore, owner_user_id {owner_user_id!r}, outcome {owner_outcome!r}")
    _write_restore_state("committed", owner_user_id=owner_user_id, owner_outcome=owner_outcome)
    from backend.app.config import get_data_dir  # noqa: PLC0415

    assert restore_apply.owner_assignment_problem(get_data_dir()) == problem, f"Barrier: owner_assignment_problem says {problem!r} for this state file"

    response, body = await _status_body(in_process, monkeypatch)

    summary = body.get("restore")
    assert isinstance(summary, dict), f"Barrier: the answer carries the restore: {response.text}"
    assert summary.get("state") == "committed", f"a committed restore stays committed: {response.text}"
    assert summary.get("reason") == reason, f"owner {owner_outcome!r} for owner_user_id {owner_user_id!r}: restore.reason is {reason!r}: {response.text}"
    assert summary.get("owner_refusal", "<missing>") == refusal, f"restore.owner_refusal is {refusal!r}, always there: {response.text}"
    assert summary.get("stage_id") == RESTORE_STAGE_ID and summary.get("waiting") is None, f"the rest of the summary is the state file's: {response.text}"
    print_success(f"reason {reason!r}")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("profile", "status", "marked", "refusal"),
    [
        pytest.param("managed", "committed", False, "no_account", id="nobody-recorded"),
        pytest.param("managed", "committed", True, None, id="an-owner-recorded-since"),
        pytest.param("managed", "rolled_back", False, None, id="rolled-back"),
        pytest.param("selfhosted", "committed", False, None, id="not-managed"),
    ],
)
async def test_an_instance_that_serves_without_an_owner_says_no_account(in_process, monkeypatch, profile, status, marked, refusal):
    """Request 161: ``owner_refusal`` ``no_account`` on a managed instance whose restore is committed (the outcome ``none``, which
    the state file keeps for ever) while its database marks no owner; null once an owner is recorded. The instance serves:
    ``reason`` never says ``owner_assignment``."""
    print_section(f"161: owner_refusal {refusal!r}, {profile}, {status}")
    in_process.session.add(User(username="someone161", email="someone161@example.com", hashed_password="x", is_superuser=True, is_active=True, is_instance_owner=marked))
    await in_process.session.commit()
    monkeypatch.setenv("LIBREFOLIO_PROFILE", profile)
    _write_restore_state(status, owner_outcome="none" if status == "committed" else None)

    response, body = await _status_body(in_process, monkeypatch)

    summary = body.get("restore") or {}
    assert summary.get("owner_refusal", "<missing>") == refusal, f"restore.owner_refusal is {refusal!r}: {response.text}"
    assert summary.get("reason") is None, f"the instance serves: no reason: {response.text}"
    print_success(f"{refusal!r}")


# guard: green today and to stay green
@pytest.mark.asyncio
async def test_a_rolled_back_restore_keeps_its_own_reason_whatever_its_owner(in_process, monkeypatch):
    """CL-6b: a restore that rolled back says ``rolled_back`` and its own reason (``first_start_failed``), even when it names an owner that never got an account: ``owner_assignment`` is for a committed restore only. Guard, green today and to stay green."""
    print_section("CL-6b: rolled_back keeps its reason")
    _write_restore_state("rolled_back", owner_user_id=7, owner_outcome=None, reason="first_start_failed")

    response, body = await _status_body(in_process, monkeypatch)

    summary = body.get("restore") or {}
    assert (summary.get("state"), summary.get("reason")) == ("rolled_back", "first_start_failed"), f"a rolled back restore keeps its own reason: {response.text}"
    print_success("rolled_back / first_start_failed")


def _enum_values(schema: dict[str, Any], document: dict[str, Any]) -> set[str]:
    """Every string a schema (or any variant of its ``anyOf``) lists in an ``enum``, references followed."""
    schema = _resolved(schema, document)
    values = {value for value in schema.get("enum", []) if isinstance(value, str)}
    for variant in schema.get("anyOf", []):
        values |= _enum_values(variant, document)
    return values


# red today: owner_assignment is not among the reasons
def test_openapi_lists_owner_assignment_among_the_restore_reasons(app):
    """CL-6c: ``PanelRestoreSummary.reason`` in the document lists ``owner_assignment`` beside the four reasons a rollback gives, and stays nullable (a plain committed restore has none). Barrier: the four old reasons are there."""
    print_section("CL-6c: PanelRestoreSummary.reason in the OpenAPI document")
    document = app.openapi()
    component = document.get("components", {}).get("schemas", {}).get("PanelRestoreSummary", {})
    reason = component.get("properties", {}).get("reason", {})

    values = _enum_values(reason, document)

    assert {"first_start_failed", "swap_interrupted", "swap_failed", "stage_missing", "stage_expired", "allowed_backups_not_enough"} <= values, f"Barrier: the reasons of a rollback are documented: {reason}"
    assert OWNER_ASSIGNMENT in values, f"PanelRestoreSummary.reason lists {OWNER_ASSIGNMENT!r}: {sorted(values)}"
    assert any(variant == {"type": "null"} for variant in reason.get("anyOf", [])) or reason.get("default") is None, f"reason stays nullable: {reason}"
    print_success(f"reasons: {sorted(values)}")


def test_openapi_lists_the_words_of_the_owner_s_refusal(app):
    """Request 161: ``PanelRestoreSummary.owner_refusal`` in the document: a closed list of words, nullable."""
    document = app.openapi()
    refusal = document["components"]["schemas"]["PanelRestoreSummary"]["properties"].get("owner_refusal", {})

    assert _enum_values(refusal, document) == {"email_taken", "user_not_found", "not_managed", "owner_email_not_set", "pending", "no_account", "unknown"}, refusal
    assert {"type": "null"} in refusal.get("anyOf", []), f"nullable: {refusal}"
    print_success("owner_refusal documented")


# =============================================================================
# CL-9 — owner_language: the owner's language, and nothing else of the account
# =============================================================================

#: The key CL-9 adds (``Literal["en", "it", "fr", "es"] | None``, default null): ``UserSettings.language`` of the user with
#: ``is_instance_owner`` true; null without an owner, without a settings row for them, or with a language outside the four.
OWNER_LANGUAGE_KEY = "owner_language"
OWNER_LANGUAGES = ("en", "it", "fr", "es")


async def _user_with_language(session: AsyncSession, *, owner: bool, language: str | None, marker: str | None = None) -> User:
    """An active administrator account of the in-memory database (a non-owner one is the bait of a lookup by «first administrator»), the instance owner or not, with a ``user_settings`` row saying ``language`` (written as a row, the API's choices not applied) or none when ``language`` is None."""
    username = marker or f"cl9_{uuid4().hex[:12]}"
    account = User(username=username, email=f"{username}@canary.example", hashed_password="not-a-password-hash", is_active=True, is_superuser=True, is_instance_owner=owner)
    session.add(account)
    await session.commit()
    if language is not None:
        session.add(UserSettings(user_id=account.id, language=language))
        await session.commit()
    return account


# red today: the answer has no owner_language
@pytest.mark.asyncio
@pytest.mark.parametrize("language", OWNER_LANGUAGES)
async def test_the_status_gives_the_language_of_the_owner(in_process, monkeypatch, language):
    """CL-9a: ``owner_language`` is ``UserSettings.language`` of the instance owner when it is one of ``en``, ``it``, ``fr``, ``es``. A
    non-owner administrator beside them with another of the four does not leak. The answer shows neither the owner's username nor their
    email (canaries of this test). Barrier: the owner's account is the one flagged, the other is not."""
    print_section(f"CL-9a: owner_language {language!r}")
    other = next(candidate for candidate in OWNER_LANGUAGES if candidate != language)
    marker = f"cl9-canary-{uuid4().hex[:12]}"
    owner = await _user_with_language(in_process.session, owner=True, language=language, marker=marker)
    stranger = await _user_with_language(in_process.session, owner=False, language=other)
    assert (owner.is_instance_owner, stranger.is_instance_owner) == (True, False), "Barrier: only the first account is the owner"

    response, body = await _status_body(in_process, monkeypatch)

    assert body.get(OWNER_LANGUAGE_KEY, "<missing>") == language, f"the owner's language is {language!r}, not the other account's {other!r}: {response.text}"
    shown = _everything_shown(response)
    assert marker not in shown and owner.email not in shown, f"nothing else of the owner's account is shown: {shown}"
    print_success(f"owner_language {language!r}")


# red today: the answer has no owner_language
@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("case", "owner", "stranger"),
    [
        pytest.param("no-owner-at-all", None, None, id="no-account"),
        pytest.param("no-owner-but-a-user-with-a-language", None, "it", id="no-owner-another-account-has-a-language"),
        pytest.param("owner-without-settings", ("none",), "fr", id="owner-without-a-settings-row"),
        pytest.param("owner-with-an-unsupported-language", ("de",), "fr", id="owner-with-an-unsupported-language"),
        pytest.param("owner-with-an-empty-language", ("",), "fr", id="owner-with-an-empty-language"),
    ],
)
async def test_the_language_of_the_owner_is_null_when_there_is_nothing_to_tell(in_process, monkeypatch, case, owner, stranger):
    """CL-9b: ``owner_language`` is null, never absent and never another account's, when there is no owner, when the owner has no
    ``user_settings`` row, and when the stored language is not one of the four. ``stranger`` is a non-owner account with that language (None:
    no such account). Barrier: the key is in the answer (a missing key reads as ``<missing>``, not null)."""
    print_section(f"CL-9b: owner_language null, {case}")
    if owner is not None:
        await _user_with_language(in_process.session, owner=True, language=None if owner == ("none",) else owner[0])
    if stranger is not None:
        await _user_with_language(in_process.session, owner=False, language=stranger)

    response, body = await _status_body(in_process, monkeypatch)

    assert body.get(OWNER_LANGUAGE_KEY, "<missing>") is None, f"{case}: owner_language is null: {response.text}"
    print_success(f"{case}: null")


# red today: the answer has no owner_language
@pytest.mark.asyncio
async def test_the_language_of_the_owner_follows_their_settings_at_the_next_request(in_process, monkeypatch):
    """CL-9c: nothing is stored: the owner changes their language in their settings and the next request tells the new one. Barrier: the first answer is the first language."""
    print_section("CL-9c: owner_language is read at each request")
    owner = await _user_with_language(in_process.session, owner=True, language="it")
    _, first = await _status_body(in_process, monkeypatch)
    await in_process.session.execute(update(UserSettings).where(UserSettings.user_id == owner.id).values(language="es"))
    await in_process.session.commit()

    _, second = await _status_body(in_process, monkeypatch)

    assert first.get(OWNER_LANGUAGE_KEY, "<missing>") == "it", f"Barrier: first answer it: {first}"
    assert second.get(OWNER_LANGUAGE_KEY, "<missing>") == "es", f"the owner chose es: the next answer says it: {second}"
    print_success("it, then es")


# red today: PanelStatusResponse has no such property
def test_openapi_documents_owner_language_as_a_nullable_enum_of_the_four_languages(app):
    """CL-9d: in the document, ``PanelStatusResponse.owner_language`` is the enum ``en`` / ``it`` / ``fr`` / ``es`` or null (an ``anyOf`` of the two), described, with a default of null (so not required); ``additionalProperties`` stays false and the properties are exactly ``ANSWER_KEYS``."""
    print_section("CL-9d: owner_language in the OpenAPI document")
    document = app.openapi()
    component = document.get("components", {}).get("schemas", {}).get("PanelStatusResponse", {})
    properties = component.get("properties", {})

    assert set(properties) == ANSWER_KEYS, f"PanelStatusResponse has exactly the properties {sorted(ANSWER_KEYS)}: {sorted(properties)}"
    assert component.get("additionalProperties") is False, f"PanelStatusResponse forbids any other property: {component}"
    schema = properties[OWNER_LANGUAGE_KEY]
    variants = schema.get("anyOf", [])
    enums = [_resolved(variant, document) for variant in variants if variant != {"type": "null"}]
    assert len(variants) == 2 and {"type": "null"} in variants and len(enums) == 1, f"{OWNER_LANGUAGE_KEY} is an enum or null: {schema}"
    assert (enums[0].get("type"), sorted(enums[0].get("enum", []))) == ("string", sorted(OWNER_LANGUAGES)), f"{OWNER_LANGUAGE_KEY} is one of the four languages when it is not null: {enums[0]}"
    assert OWNER_LANGUAGE_KEY not in component.get("required", []), f"{OWNER_LANGUAGE_KEY} defaults to null, so it is not required: {component.get('required')}"
    assert schema.get("default") is None and schema.get("description"), f"{OWNER_LANGUAGE_KEY} defaults to null and is described: {schema}"
    print_success("owner_language: en | it | fr | es | null")


# =============================================================================
# CLD-14 — data_changed_at: when the instance's data last changed
# =============================================================================

#: The key CLD-14 adds (``datetime | None``, always in the answer): the instant of the mark of the data directory, aware and
#: in UTC, or null when there is no mark to read. The provider's copy is fresh if and only if ``data_changed_at`` is not
#: later than the ``created_at`` of its backup job; null means «take a new one».
DATA_CHANGED_KEY = "data_changed_at"
#: An instant no request could take for its own, with microseconds.
MARKED = datetime(2026, 10, 20, 8, 15, 30, 123456, tzinfo=UTC)
LATER = MARKED + timedelta(days=3, microseconds=1)


def _mark_file() -> Path:
    """The mark of the data directory the route reads: this test's own (``in_process``)."""
    return get_data_dir() / MARK_FILE


def _mark_bytes() -> bytes | None:
    return _mark_file().read_bytes() if _mark_file().is_file() else None


def _write_mark(text: str) -> None:
    _mark_file().parent.mkdir(parents=True, exist_ok=True)
    _mark_file().write_text(text, encoding="utf-8")


def _mark_of(moment: str) -> str:
    return json.dumps({DATA_CHANGED_KEY: moment})


async def _data_changed_at(instance: InProcess, monkeypatch: pytest.MonkeyPatch) -> Any:
    """``data_changed_at`` of an answer to the status token; the test fails when the answer has no such key."""
    response, body = await _status_body(instance, monkeypatch)
    assert DATA_CHANGED_KEY in body, f"the answer always holds {DATA_CHANGED_KEY}: {response.text}"
    return body[DATA_CHANGED_KEY]


def _nothing(_path: Path) -> None:
    """No data directory at all, as ``in_process`` leaves it."""


#: What leaves the route no mark to read, each arranged at the path of the mark.
NO_MARK: dict[str, Callable[[Path], object]] = {
    "no-data-directory": _nothing,
    "no-mark-file": lambda path: path.parent.mkdir(parents=True),
    "empty-file": lambda path: _write_mark(""),
    "not-json": lambda path: _write_mark("yesterday"),
    "not-an-object": lambda path: _write_mark("[]"),
    "another-key": lambda path: _write_mark(json.dumps({"changed_at": MARKED.isoformat()})),
    "not-a-date": lambda path: _write_mark(_mark_of("yesterday")),
    "a-folder": lambda path: path.mkdir(parents=True),
}


@pytest.mark.asyncio
@pytest.mark.parametrize("case", list(NO_MARK))
async def test_data_changed_at_is_null_when_there_is_no_mark_to_read(in_process, monkeypatch, case):
    """DC-1 (CLD-14): no data directory, no mark, a mark that is garbled or no file: 200 with ``data_changed_at`` null, never
    a missing key and never an error; and the request leaves what is there as it was. Barrier: ``read_mark`` itself reads
    nothing there."""
    print_section(f"DC-1: data_changed_at, {case}")
    NO_MARK[case](_mark_file())
    assert data_mark.read_mark() is None, f"Barrier: there is no mark to read ({case})"
    before = (_mark_bytes(), _mark_file().exists())

    value = await _data_changed_at(in_process, monkeypatch)

    assert value is None, f"{case}: no readable mark, so {DATA_CHANGED_KEY} is null, not {value!r}"
    assert (_mark_bytes(), _mark_file().exists()) == before, f"{case}: a request of the status writes no mark"
    print_success(f"{case}: null")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "written",
    [
        pytest.param("2026-10-20T08:15:30.123456+00:00", id="utc"),
        pytest.param("2026-10-20T10:15:30.123456+02:00", id="another-offset"),
        pytest.param(None, id="by-mark-changed"),
    ],
)
async def test_data_changed_at_is_the_instant_of_the_mark_in_utc(in_process, monkeypatch, written):
    """DC-2 (CLD-14): the answer is the very instant the mark holds, to the microsecond, in ISO 8601 with a UTC offset,
    whatever offset the file writes; also the mark ``mark_changed`` itself writes. Barrier: ``read_mark`` reads that instant."""
    print_section(f"DC-2: data_changed_at, {written or 'written by mark_changed'}")
    if written is None:
        _mark_file().parent.mkdir(parents=True)
        data_mark.mark_changed()
        expected = data_mark.read_mark()
    else:
        _write_mark(_mark_of(written))
        expected = MARKED
    assert expected is not None and data_mark.read_mark() == expected, f"Barrier: the mark reads {expected}: {data_mark.read_mark()}"

    value = await _data_changed_at(in_process, monkeypatch)

    assert _utc_instant(value) == expected, f"{DATA_CHANGED_KEY} is the mark's instant {expected.isoformat()} with a UTC offset, not {value!r}"
    print_success(f"{value}")


@pytest.mark.asyncio
async def test_data_changed_at_follows_the_mark_at_the_next_request(in_process, monkeypatch):
    """DC-3 (CLD-14): read at every request, nothing remembered: a mark that moves, then goes, shows in the next answer."""
    print_section("DC-3: data_changed_at at the next request")
    answers = []
    for moment in (MARKED, LATER):
        _write_mark(_mark_of(moment.isoformat()))
        answers.append(_utc_instant(await _data_changed_at(in_process, monkeypatch)))
    _mark_file().unlink()
    answers.append(await _data_changed_at(in_process, monkeypatch))

    assert answers == [MARKED, LATER, None], f"each answer is the mark of that moment: {answers}"
    print_success("first mark, second mark, null")


@pytest.mark.asyncio
@pytest.mark.parametrize("case", ["normal", "blocked", "awaiting-restore", "restore-unreadable"])
async def test_data_changed_at_is_answered_in_every_mode(in_process, monkeypatch, case):
    """DC-4 (CLD-14): blocked, awaiting its restore, or with a restore state that cannot be read, the status answers the mark
    as ever, and null without one. Barrier: the block, the mode or the restore says what the case claims."""
    print_section(f"DC-4: data_changed_at while {case}")
    if case == "blocked":
        monkeypatch.setenv(BLOCKED_VARIABLE, "1")
        assert instance_blocked(), f"Precondition: {BLOCKED_VARIABLE}=1 blocks the instance"
    elif case == "awaiting-restore":
        monkeypatch.setenv("LIBREFOLIO_AWAIT_RESTORE", "1")
    elif case == "restore-unreadable":

        def unreadable(_root: Any) -> Any:
            raise restore_apply.RestoreStateUnreadableError("invalid")

        monkeypatch.setattr(restore_apply, "read_restore", unreadable)
    _write_mark(_mark_of(MARKED.isoformat()))

    response, body = await _status_body(in_process, monkeypatch)

    if case == "awaiting-restore":
        assert body.get("mode") == "awaiting_restore", f"Barrier: the mode is awaiting_restore: {response.text}"
    elif case == "restore-unreadable":
        assert (body.get("restore") or {}).get("state") == "unreadable", f"Barrier: the restore is unreadable: {response.text}"
    assert DATA_CHANGED_KEY in body, f"{case}: the answer always holds {DATA_CHANGED_KEY}: {response.text}"
    assert _utc_instant(body[DATA_CHANGED_KEY]) == MARKED, f"{case}: {DATA_CHANGED_KEY} is the mark's instant {MARKED.isoformat()}: {response.text}"
    _mark_file().unlink()
    value = await _data_changed_at(in_process, monkeypatch)
    assert value is None, f"{case}: without a mark {DATA_CHANGED_KEY} is null, not {value!r}"
    print_success(f"{case}: the mark, then null")


#: What the description of the key must say, for a provider that reads only the document.
FRESHNESS_RULE = {
    "the backup job's created_at": r"created_at",
    "that the copy is fresh while the mark is not later than it": r"<=|≤|not later than|no later than|not after|at or before",
    "what null means": r"\bnull\b",
}


def test_openapi_documents_data_changed_at_as_a_nullable_date_time_with_its_freshness_rule(app):
    """DC-5 (CLD-14): in the document, ``PanelStatusResponse.data_changed_at`` is a date-time or null, described with the
    rule of freshness against the backup job's ``created_at`` and what null means; ``additionalProperties`` stays false."""
    print_section("DC-5: data_changed_at in the OpenAPI document")
    component = app.openapi().get("components", {}).get("schemas", {}).get("PanelStatusResponse", {})
    properties = component.get("properties", {})

    assert DATA_CHANGED_KEY in properties, f"PanelStatusResponse has no {DATA_CHANGED_KEY}: {sorted(properties)}"
    assert component.get("additionalProperties") is False, f"PanelStatusResponse forbids any other property: {component}"
    schema = properties[DATA_CHANGED_KEY]
    variants = schema.get("anyOf", [])
    assert len(variants) == 2 and {"type": "string", "format": "date-time"} in variants and {"type": "null"} in variants, f"{DATA_CHANGED_KEY} is a date-time or null: {schema}"
    description = schema.get("description") or ""
    missing = [said for said, pattern in FRESHNESS_RULE.items() if not re.search(pattern, description)]
    assert missing == [], f"the description of {DATA_CHANGED_KEY} does not say {missing}: {description!r}"
    print_success("data_changed_at: date-time | null, with the rule of freshness")


# =============================================================================
# CLD-3d — space_needed: the room the jobs stopped for want of space still need
# =============================================================================

SPACE_KEY = "space_needed"
SPACE_KEYS = {"volume_bytes", "work_dir_bytes", "measured_at"}
MEASURED = datetime(2026, 12, 22, 9, 30, 0, 250000, tzinfo=UTC)


@pytest.mark.asyncio
async def test_space_needed_is_null_while_no_job_lacks_room(in_process, monkeypatch):
    """SN-1 (CLD-3d): nothing recorded: ``space_needed`` null, and the request writes nothing."""
    print_section("SN-1: space_needed null")
    response, body = await _status_body(in_process, monkeypatch)
    assert SPACE_KEY in body and body[SPACE_KEY] is None, f"no job stopped for want of space: {SPACE_KEY} null: {response.text}"
    assert not space_needed.needs_path(get_data_dir()).exists(), "a request of the status writes no need"
    print_success("null")


@pytest.mark.asyncio
async def test_space_needed_is_the_room_each_disk_still_lacks(in_process, monkeypatch):
    """SN-2 (CLD-3d): the needs recorded give, per disk, the bytes still missing and when they were measured, in UTC."""
    print_section("SN-2: space_needed per disk")
    monkeypatch.setattr(space_needed, "_free", lambda data_dir, disk: 0)
    monkeypatch.setattr(space_needed, "_same_disk", lambda data_dir: False)
    get_data_dir().mkdir(parents=True, exist_ok=True)
    space_needed.record(get_data_dir(), "backup", "work_dir", 5_000_000, now=MEASURED - timedelta(minutes=5))
    space_needed.record(get_data_dir(), "backup", "volume", 2_000_000, now=MEASURED)
    response, body = await _status_body(in_process, monkeypatch)
    need = body.get(SPACE_KEY)
    assert isinstance(need, dict) and set(need) == SPACE_KEYS, f"{SPACE_KEY} holds exactly {sorted(SPACE_KEYS)}: {response.text}"
    assert (need["volume_bytes"], need["work_dir_bytes"]) == (2_000_000, 5_000_000), f"the bytes each disk lacks: {response.text}"
    assert _utc_instant(need["measured_at"]) == MEASURED, f"measured_at is the latest measure, in UTC: {response.text}"
    print_success("volume 2 MB, work folder 5 MB")


def test_openapi_documents_space_needed_as_a_nullable_object_of_three_fields(app):
    """SN-3 (CLD-3d): in the document, ``space_needed`` is ``PanelSpaceNeeded`` or null; that object has exactly its three
    required fields and forbids any other; the description says what null means and that the limit is not counted."""
    print_section("SN-3: space_needed in the OpenAPI document")
    schemas = app.openapi().get("components", {}).get("schemas", {})
    schema = schemas.get("PanelStatusResponse", {}).get("properties", {}).get(SPACE_KEY, {})
    variants = schema.get("anyOf", [])
    assert {"type": "null"} in variants and {"$ref": "#/components/schemas/PanelSpaceNeeded"} in variants, f"{SPACE_KEY} is PanelSpaceNeeded or null: {schema}"
    description = schema.get("description") or ""
    assert re.search(r"(?i)\bnull\b", description) and "limit" in description, f"the description says what null means and that the limit is not counted: {description!r}"
    component = schemas.get("PanelSpaceNeeded", {})
    assert set(component.get("properties", {})) == SPACE_KEYS and set(component.get("required", [])) == SPACE_KEYS, f"PanelSpaceNeeded: {component}"
    assert component.get("additionalProperties") is False, f"PanelSpaceNeeded forbids any other property: {component}"
    print_success("PanelSpaceNeeded | null")


# =============================================================================
# CLD-6 — owner_link: whether the link the owner is expected to open was emailed, and whether it expired
# =============================================================================

LINK_KEY = "owner_link"
LINK_KEYS = {"purpose", "sent", "expires_at", "expired"}
LINK_OLD_EMAIL = "cld6-old-owner@canary.example"
LINK_NEW_EMAIL = "cld6-new-owner@canary.example"
LINK_USERNAME = "cld6-owner-username-canary"


async def _owner_with_a_link(session: AsyncSession, monkeypatch: pytest.MonkeyPatch, purpose: str, *, sent: bool, expired: bool) -> tuple[str, datetime]:
    """A managed instance whose owner has a pending link: a change of address the host started, or the password link of a
    restore. The plaintext token, which nothing may show, and the expiry stored."""
    monkeypatch.setenv("LIBREFOLIO_PROFILE", "managed")
    monkeypatch.setenv("LIBREFOLIO_ADMIN_EMAIL", LINK_NEW_EMAIL)
    changing = purpose == "email_change"
    owner = User(username=LINK_USERNAME, email=LINK_OLD_EMAIL if changing else LINK_NEW_EMAIL, hashed_password="x", is_superuser=True, is_active=True, is_instance_owner=True)
    session.add(owner)
    await session.commit()
    issued_at = utcnow() - (timedelta(days=8) if expired else timedelta(minutes=1))
    kind = AccountTokenPurpose.EMAIL_CHANGE if changing else AccountTokenPurpose.PASSWORD_RESET
    with capture_logs():
        issued = await token_service.issue_token(session, kind, user_id=owner.id, email=LINK_NEW_EMAIL, ttl=timedelta(days=7), now=issued_at)
    if sent:
        await token_service.mark_sent(session, issued.record.id, now=issued_at)
    await session.commit()
    return issued.token, issued_at + timedelta(days=7)


@pytest.mark.asyncio
async def test_owner_link_is_null_while_no_link_waits_for_the_owner(in_process, monkeypatch):
    """OL-1 (CLD-6): null on an instance that is not managed, and on a managed one whose owner has nothing to open."""
    print_section("OL-1: owner_link null")
    response, body = await _status_body(in_process, monkeypatch)
    assert LINK_KEY in body and body[LINK_KEY] is None, f"not managed: {LINK_KEY} null: {response.text}"

    monkeypatch.setenv("LIBREFOLIO_PROFILE", "managed")
    monkeypatch.setenv("LIBREFOLIO_ADMIN_EMAIL", LINK_NEW_EMAIL)
    in_process.session.add(User(username=LINK_USERNAME, email=LINK_NEW_EMAIL, hashed_password="x", is_superuser=True, is_active=True, is_instance_owner=True))
    await in_process.session.commit()
    response, body = await _status_body(in_process, monkeypatch)
    assert LINK_KEY in body and body[LINK_KEY] is None, f"managed, nothing pending: {LINK_KEY} null: {response.text}"
    print_success("null")


@pytest.mark.asyncio
@pytest.mark.parametrize("purpose", ["email_change", "reset"])
@pytest.mark.parametrize(("sent", "expired"), [(True, False), (False, False), (True, True), (False, True)], ids=["sent", "not-sent", "sent-expired", "not-sent-expired"])
async def test_owner_link_says_whether_the_link_was_sent_and_whether_it_expired(in_process, monkeypatch, purpose, sent, expired):
    """OL-2, OL-3 (CLD-6): for the two links of the owner, exactly the four fields, with the expiry stored, in UTC; and
    nothing in the answer or in the lines the request writes holds the token, an address or the owner's name."""
    print_section(f"OL-2: owner_link {purpose}, sent {sent}, expired {expired}")
    token, expires_at = await _owner_with_a_link(in_process.session, monkeypatch, purpose, sent=sent, expired=expired)
    with capture_logs(processors=[merge_contextvars]) as lines:
        response, body = await _status_body(in_process, monkeypatch)
    link = body.get(LINK_KEY)
    assert isinstance(link, dict) and set(link) == LINK_KEYS, f"{LINK_KEY} holds exactly {sorted(LINK_KEYS)}: {response.text}"
    assert (link["purpose"], link["sent"], link["expired"]) == (purpose, sent, expired), f"the state of the link: {response.text}"
    assert _utc_instant(link["expires_at"]) == expires_at, f"expires_at is the stored expiry, in UTC: {response.text}"
    shown = _everything_shown(response) + repr(lines)
    assert [secret for secret in (token, LINK_OLD_EMAIL, LINK_NEW_EMAIL, LINK_USERNAME) if secret in shown] == [], f"the link, an address or the name of the owner is shown: {shown}"
    print_success(f"{purpose}: sent {sent}, expired {expired}, nothing personal")


@pytest.mark.asyncio
async def test_owner_link_is_null_once_the_link_was_used(in_process, monkeypatch):
    """OL-4 (CLD-6): the password link of a restore, spent, waits for nobody: null at the next request."""
    print_section("OL-4: owner_link after the link was used")
    token, _expires_at = await _owner_with_a_link(in_process.session, monkeypatch, "reset", sent=True, expired=False)
    _response, body = await _status_body(in_process, monkeypatch)
    assert body.get(LINK_KEY), "Barrier: the link waits before it is used"
    with capture_logs():
        await token_service.consume_token(in_process.session, token, AccountTokenPurpose.PASSWORD_RESET)
    await in_process.session.commit()
    response, body = await _status_body(in_process, monkeypatch)
    assert LINK_KEY in body and body[LINK_KEY] is None, f"used: {LINK_KEY} null: {response.text}"
    print_success("null once used")


@pytest.mark.asyncio
async def test_owner_link_leaves_owner_email_change_as_it_was(in_process, monkeypatch):
    """OL-5 (CLD-6): beside the new field, ``owner_email_change`` still says ``pending`` for a change whose link expired."""
    print_section("OL-5: owner_email_change beside owner_link")
    await _owner_with_a_link(in_process.session, monkeypatch, "email_change", sent=False, expired=True)
    response, body = await _status_body(in_process, monkeypatch)
    assert body.get(OWNER_KEY) == "pending" and (body.get(LINK_KEY) or {}).get("expired") is True, f"pending, and its link expired: {response.text}"
    print_success("pending; link expired")


def test_openapi_documents_owner_link_as_a_nullable_object_of_four_fields(app):
    """OL-6 (CLD-6): in the document, ``owner_link`` is ``PanelOwnerLink`` or null; that object has exactly its four required
    fields and forbids any other; the description says what null means and names the command that sends the link again."""
    print_section("OL-6: owner_link in the OpenAPI document")
    schemas = app.openapi().get("components", {}).get("schemas", {})
    schema = schemas.get("PanelStatusResponse", {}).get("properties", {}).get(LINK_KEY, {})
    variants = schema.get("anyOf", [])
    assert {"type": "null"} in variants and {"$ref": "#/components/schemas/PanelOwnerLink"} in variants, f"{LINK_KEY} is PanelOwnerLink or null: {schema}"
    description = schema.get("description") or ""
    assert re.search(r"(?i)\bnull\b", description) and "user owner-link" in description, f"the description says what null means and names the command: {description!r}"
    component = schemas.get("PanelOwnerLink", {})
    assert set(component.get("properties", {})) == LINK_KEYS and set(component.get("required", [])) == LINK_KEYS, f"PanelOwnerLink: {component}"
    assert component.get("additionalProperties") is False, f"PanelOwnerLink forbids any other property: {component}"
    assert sorted(component["properties"]["purpose"].get("enum", [])) == ["email_change", "reset"], f"the two purposes: {component}"
    print_success("PanelOwnerLink | null")


# =============================================================================
# owner_email_confirmed: whether the owner opened a link sent to the address the variable has now
# =============================================================================

CONFIRMED_KEY = "owner_email_confirmed"


async def _open_the_link(session: AsyncSession, token: str) -> None:
    """The owner opens the password link of a restore."""
    with capture_logs():
        await token_service.consume_token(session, token, AccountTokenPurpose.PASSWORD_RESET)
    owner = (await session.execute(select(User).where(User.username == LINK_USERNAME))).scalar_one()
    owner.email_verified_at = utcnow() - timedelta(minutes=1)
    session.add(owner)
    await session.commit()


@pytest.mark.asyncio
@pytest.mark.parametrize(("purpose", "opened", "expected"), [("email_change", False, False), ("reset", False, False), ("reset", True, True)], ids=["asked", "not-opened", "opened"])
async def test_owner_email_confirmed_says_whether_the_owner_opened_the_link(in_process, monkeypatch, purpose, opened, expected):
    """OC-1: false while the address waits for a click, true once the emailed link was opened; nothing in the answer or in the
    lines the request writes holds the token, an address or the owner's name."""
    print_section(f"OC-1: owner_email_confirmed {expected}")
    token, _expires_at = await _owner_with_a_link(in_process.session, monkeypatch, purpose, sent=True, expired=False)
    if opened:
        await _open_the_link(in_process.session, token)
    with capture_logs(processors=[merge_contextvars]) as lines:
        response, body = await _status_body(in_process, monkeypatch)
    assert body.get(CONFIRMED_KEY) is expected, f"{CONFIRMED_KEY} {expected}: {response.text}"
    shown = _everything_shown(response) + repr(lines)
    assert [secret for secret in (token, LINK_OLD_EMAIL, LINK_NEW_EMAIL, LINK_USERNAME) if secret in shown] == [], f"the link, an address or the name of the owner is shown: {shown}"
    print_success(f"{expected}, nothing personal")


@pytest.mark.asyncio
async def test_owner_email_confirmed_is_null_when_the_email_of_the_link_is_not_recorded(in_process, monkeypatch):
    """OC-2: a link opened with no mark of its email may have reached the owner another way."""
    print_section("OC-2: owner_email_confirmed null without the mark of the email")
    token, _expires_at = await _owner_with_a_link(in_process.session, monkeypatch, "reset", sent=False, expired=False)
    await _open_the_link(in_process.session, token)
    response, body = await _status_body(in_process, monkeypatch)
    assert CONFIRMED_KEY in body and body[CONFIRMED_KEY] is None, f"{CONFIRMED_KEY} null: {response.text}"
    print_success("null")


@pytest.mark.asyncio
@pytest.mark.parametrize("why", ["unreadable", "owner-owed"])
async def test_owner_email_confirmed_is_null_while_the_restore_does_not_allow_an_answer(in_process, monkeypatch, why):
    """OC-3: beside a link that would confirm the address."""
    print_section(f"OC-3: owner_email_confirmed null, {why}")
    token, _expires_at = await _owner_with_a_link(in_process.session, monkeypatch, "reset", sent=True, expired=False)
    await _open_the_link(in_process.session, token)
    _response, body = await _status_body(in_process, monkeypatch)
    assert body.get(CONFIRMED_KEY) is True, "Barrier: confirmed without the restore"

    def unreadable(_root: Any) -> Any:
        raise restore_apply.RestoreStateUnreadableError("invalid")

    if why == "unreadable":
        monkeypatch.setattr(restore_apply, "read_restore", unreadable)
    else:
        monkeypatch.setattr(restore_apply, "owner_assignment_problem", lambda _root=None: "pending")
    response, body = await _status_body(in_process, monkeypatch)
    assert CONFIRMED_KEY in body and body[CONFIRMED_KEY] is None, f"{why}: {CONFIRMED_KEY} null: {response.text}"
    print_success("null")


@pytest.mark.asyncio
@pytest.mark.parametrize("back_in", ["restore-link", "forgotten-password"])
async def test_owner_email_confirmed_after_a_restore_whichever_link_brings_the_owner_back(in_process, monkeypatch, back_in):
    """OC-5: a restore hands the instance over and emails its link; the owner opens it, or asks «forgot password» and uses that
    one instead. The answer ends the same: true, and no link waits."""
    print_section(f"OC-5: owner_email_confirmed after a restore, {back_in}")
    session = in_process.session
    monkeypatch.setenv("LIBREFOLIO_PROFILE", "managed")
    monkeypatch.setenv("LIBREFOLIO_ADMIN_EMAIL", LINK_NEW_EMAIL)
    monkeypatch.setenv("LIBREFOLIO_SMTP_HOST", "smtp.canary.example")
    monkeypatch.setenv("LIBREFOLIO_SMTP_FROM", "LibreFolio <noreply@canary.example>")
    monkeypatch.setenv("LIBREFOLIO_PUBLIC_URL", "https://folio.canary.example")
    monkeypatch.setattr(user_service, "_recorded_owner", user_service._recorded_owner)
    monkeypatch.setattr(delivery, "INSTANCE_BUDGET", SlidingWindowLimiter(50, 3600, max_keys=1))
    monkeypatch.setattr(flows, "FORGOT_BY_MAILBOX", SlidingWindowLimiter(3, 3600, max_keys=10))
    tokens: list[str] = []

    async def send_email(content: EmailContent, *, to: str, user_id: int | None = None) -> None:
        assert to == LINK_NEW_EMAIL
        tokens.append(next(line for line in content.text.splitlines() if line.startswith("http")).split("token=", 1)[1].strip())

    monkeypatch.setattr(instance_owner, "send_email", send_email)
    monkeypatch.setattr(flows, "send_email", send_email)
    chosen = User(username=LINK_USERNAME, email=LINK_OLD_EMAIL, hashed_password="x", is_superuser=True, is_active=True)
    session.add(chosen)
    await session.commit()
    await instance_owner.assign_owner_and_send_reset(session, chosen.id, now=utcnow() - timedelta(minutes=10))
    _response, body = await _status_body(in_process, monkeypatch)
    assert body[CONFIRMED_KEY] is False and body[LINK_KEY]["purpose"] == "reset", f"Barrier: the restore's link waits: {body}"
    if back_in == "forgotten-password":
        await flows.forgotten_password_work(LINK_NEW_EMAIL, engine=session.bind)
        assert len(tokens) == 2, "Barrier: «forgot password» sent another link"
        _response, body = await _status_body(in_process, monkeypatch)
        assert (body[CONFIRMED_KEY], body[LINK_KEY]) == (False, None), f"asked, not used: {body}"
    assert await user_service.complete_password_reset(session, tokens[-1], "Chosen-Pass-2026!") is not None
    response, body = await _status_body(in_process, monkeypatch)
    assert (body[CONFIRMED_KEY], body[LINK_KEY]) == (True, None), f"back in with {back_in}: {response.text}"
    print_success("true, no link waits")


def test_openapi_documents_owner_email_confirmed_as_a_nullable_boolean(app):
    """OC-4: a boolean or null, null by default; the description says what each of the three means."""
    print_section("OC-4: owner_email_confirmed in the OpenAPI document")
    schema = app.openapi().get("components", {}).get("schemas", {}).get("PanelStatusResponse", {}).get("properties", {}).get(CONFIRMED_KEY, {})
    assert schema.get("anyOf") == [{"type": "boolean"}, {"type": "null"}] and schema.get("default") is None, f"a boolean or null: {schema}"
    description = schema.get("description") or ""
    assert all(re.search(rf"\b{word}:", description) for word in ("true", "false", "null")), f"the description says the three: {description!r}"
    print_success("boolean | null")
