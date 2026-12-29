"""EX-P5 (release 1.5) — AI Exports of one process are built one at a time, inside their own requests.

An export is one long Python calculation, so several together only share one CPU and all end late. These tests pin the
queue: who starts and when, what frees a place, that a waiting request keeps no database connection, and that an export
that never ends does not stop the others. The order is read from events the owned component sets, never from the clock.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator, Awaitable, Callable
from datetime import date
from pathlib import Path

import pytest
import pytest_asyncio
from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool
from sqlmodel import SQLModel
from sqlmodel.ext.asyncio.session import AsyncSession as SqlModelSession
from structlog.contextvars import merge_contextvars
from structlog.testing import capture_logs

from backend.app.api.server_errors import install_server_error_handler
from backend.app.api.v1.ai_export import get_ai_export_snapshot_service, router
from backend.app.api.v1.auth import get_current_user
from backend.app.db.models import Broker, BrokerUserAccess, User, UserRole
from backend.app.schemas.ai_export_runtime import (
    AI_EXPORT_CATALOG_VERSION,
    AiExportDatasetSelection,
    AiExportDetailLevel,
    AiExportPortfolioSnapshotRequest,
)
from backend.app.services.ai_export import turns
from backend.app.services.ai_export.analyses.spec import AnalysisRegistry
from backend.app.services.ai_export.catalog_visibility import CatalogVisibility
from backend.app.services.ai_export.components.registry import ComponentRegistry
from backend.app.services.ai_export.components.spec import ComponentSpec
from backend.app.services.ai_export.components.types import ALL_DETAIL_LEVELS, Domain, PeriodBehavior
from backend.app.services.ai_export.datasets.spec import DatasetRegistry, DatasetSpec
from backend.app.services.ai_export.runtime_service import AiExportSnapshotService, AiExportSnapshotSourceError, AiExportVersionMismatchError
from backend.app.services.platform.request_id import RequestIdMiddleware
from backend.app.services.platform.sleep_wake.activity import Activity, ActivityMiddleware

#: A guard against a hang, never an expected duration.
GUARD_SECONDS = 20


def _running() -> bool:
    """Whether an export has the turn."""
    return turns._current().lock.locked()


def _waiting() -> int:
    """The requests waiting for their turn."""
    return turns._current().waiting


class _Payload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    value: int


class _Builds:
    """The owned component's builds: each one says it started and ends only when the test lets it."""

    def __init__(self) -> None:
        self.started: list[int] = []
        self.ended: list[int] = []
        self._changed = asyncio.Condition()
        self._gates: dict[int, asyncio.Future[Exception | None]] = {}

    async def build(self, context, dependencies) -> _Payload:  # noqa: ARG002
        number = len(self.started) + 1
        self._gates[number] = asyncio.get_running_loop().create_future()
        self.started.append(number)
        async with self._changed:
            self._changed.notify_all()
        failure = await self._gates[number]
        self.ended.append(number)
        if failure is not None:
            raise failure
        return _Payload(value=number)

    def let_end(self, number: int, failure: Exception | None = None) -> None:
        self._gates[number].set_result(failure)

    async def wait_started(self, count: int) -> None:
        async with asyncio.timeout(GUARD_SECONDS), self._changed:
            await self._changed.wait_for(lambda: len(self.started) >= count)


async def _until(condition: Callable[[], bool]) -> None:
    """Give the loop its turns until ``condition`` holds."""
    async with asyncio.timeout(GUARD_SECONDS):
        while not condition():
            await asyncio.sleep(0.005)


@pytest.fixture(autouse=True)
def _own_queue():
    turns._turns.clear()
    yield
    turns._turns.clear()


@pytest_asyncio.fixture
async def engine(tmp_path: Path) -> AsyncIterator[AsyncEngine]:
    """The app's own shape (one connection per session, none kept), on a database of this test."""
    database = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'queue.db'}", poolclass=NullPool)
    async with database.begin() as connection:
        await connection.run_sync(SQLModel.metadata.create_all)
    async with AsyncSession(database) as session:
        user = User(username="queue-owner", email="queue-owner@test.example.com", hashed_password="x")
        broker = Broker(name="Queue broker")
        session.add_all([user, broker])
        await session.flush()
        session.add(BrokerUserAccess(user_id=user.id, broker_id=broker.id, role=UserRole.OWNER, share_percentage=1))
        await session.commit()
    yield database
    await database.dispose()


@pytest.fixture
def open_connections(engine: AsyncEngine) -> set[int]:
    """The database connections open now."""
    opened: set[int] = set()
    event.listen(engine.sync_engine, "connect", lambda connection, record: opened.add(id(record)))
    event.listen(engine.sync_engine, "close", lambda connection, record: opened.discard(id(record)))
    return opened


@pytest_asyncio.fixture
async def builds() -> _Builds:
    return _Builds()


def _service(session: AsyncSession, builds: _Builds) -> AiExportSnapshotService:
    component = ComponentSpec(
        component_id="portfolio.summary",
        version=1,
        domains=frozenset({Domain.PORTFOLIO}),
        output_model=_Payload,
        builder=builds.build,
        period_behavior=PeriodBehavior.WINDOWED,
    )
    components = ComponentRegistry((component,))
    dataset = DatasetSpec(
        dataset_id="portfolio.overview_and_history",
        version=1,
        domain=Domain.PORTFOLIO,
        display_i18n_key="aiExport.dataset.portfolio.overview_and_history.display",
        description_i18n_key="aiExport.dataset.portfolio.overview_and_history.description",
        icon="database",
        applicability_code="always_applicable",
        applicable_pages=(Domain.PORTFOLIO.value,),
        required_component_ids=("portfolio.summary",),
        optional_component_ids=(),
        section_order=("portfolio.summary",),
        technical_requirements=(),
        period_semantics=PeriodBehavior.WINDOWED,
        supported_detail_levels=ALL_DETAIL_LEVELS,
        visibility=CatalogVisibility.PUBLIC,
    )
    datasets = DatasetRegistry((dataset,), component_registry=components)
    return AiExportSnapshotService(session, component_registry=components, dataset_registry=datasets, analysis_registry=AnalysisRegistry((), dataset_registry=datasets))


def _request(**changes) -> AiExportPortfolioSnapshotRequest:
    values = {
        "domain": "portfolio",
        "selection": AiExportDatasetSelection(kind="dataset", id="portfolio.overview_and_history", version=1),
        "detail_level": AiExportDetailLevel.STANDARD,
        "period": {"start": date(2026, 1, 1), "end": date(2026, 3, 31)},
        "target_currency": "EUR",
        "expected_catalog_version": AI_EXPORT_CATALOG_VERSION,
    }
    return AiExportPortfolioSnapshotRequest(**(values | changes))


@pytest_asyncio.fixture
async def export(engine: AsyncEngine, builds: _Builds) -> AsyncIterator[Callable[..., asyncio.Task]]:
    """Start one export as a request does: its own session, already used to read the user."""
    tasks: list[asyncio.Task] = []

    async def _run(client_left: Callable[[], Awaitable[None]] | None, request: AiExportPortfolioSnapshotRequest):
        async with SqlModelSession(engine, expire_on_commit=False) as session:
            user = await session.get(User, 1)
            return await _service(session, builds).build_snapshot(user.id, request, client_left=client_left)

    def _start(client_left: Callable[[], Awaitable[None]] | None = None, **changes) -> asyncio.Task:
        tasks.append(asyncio.create_task(_run(client_left, _request(**changes))))
        return tasks[-1]

    yield _start
    for task in tasks:
        task.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)


async def _value(task: asyncio.Task) -> int:
    async with asyncio.timeout(GUARD_SECONDS):
        return (await task).sections[0].payload["value"]


@pytest.mark.asyncio
async def test_the_second_export_starts_when_the_first_ends(export, builds):
    first, second = export(), export()
    await builds.wait_started(1)
    await _until(lambda: _waiting() == 1)
    assert builds.started == [1]

    builds.let_end(1)
    await builds.wait_started(2)
    assert builds.ended == [1], "the second export started before the first ended"
    builds.let_end(2)
    assert sorted([await _value(first), await _value(second)]) == [1, 2]
    assert _waiting() == 0


@pytest.mark.asyncio
async def test_the_waiting_exports_start_in_their_order(export, builds):
    tasks = []
    for waiting in range(3):
        tasks.append(export())
        await builds.wait_started(1)
        await _until(lambda expected=waiting: _waiting() == expected)
    for number in (1, 2, 3):
        await builds.wait_started(number)
        builds.let_end(number)
    assert [await _value(task) for task in tasks] == [1, 2, 3]


@pytest.mark.asyncio
async def test_a_failed_export_lets_the_next_one_start(export, builds):
    first, second = export(), None
    await builds.wait_started(1)
    second = export()
    await _until(lambda: _waiting() == 1)
    builds.let_end(1, RuntimeError("the owned component failed"))
    with pytest.raises(AiExportSnapshotSourceError):
        await first
    await builds.wait_started(2)
    builds.let_end(2)
    assert await _value(second) == 2


@pytest.mark.asyncio
async def test_a_cancelled_export_lets_the_next_one_start(export, builds):
    first = export()
    await builds.wait_started(1)
    second = export()
    await _until(lambda: _waiting() == 1)
    first.cancel()
    await builds.wait_started(2)
    builds.let_end(2)
    assert await _value(second) == 2
    assert first.cancelled()


@pytest.mark.asyncio
async def test_a_request_cancelled_while_waiting_frees_its_place(export, builds):
    first = export()
    await builds.wait_started(1)
    second = export()
    await _until(lambda: _waiting() == 1)
    third = export()
    await _until(lambda: _waiting() == 2)
    second.cancel()
    await _until(lambda: _waiting() == 1)
    builds.let_end(1)
    await builds.wait_started(2)
    builds.let_end(2)
    assert await _value(first) == 1
    assert await _value(third) == 2


@pytest.mark.asyncio
async def test_a_waiting_export_whose_page_closed_never_starts(export, builds):
    first = export()
    await builds.wait_started(1)
    closed = asyncio.Event()

    async def page_closed() -> None:
        await closed.wait()

    second = export(page_closed)
    await _until(lambda: _waiting() == 1)
    closed.set()
    async with asyncio.timeout(GUARD_SECONDS):
        with pytest.raises(turns.ExportClientLeftError):
            await second
    assert _waiting() == 0, "the place stayed taken while the first export still ran"
    builds.let_end(1)
    assert await _value(first) == 1

    third = export()
    await builds.wait_started(2)
    builds.let_end(2)
    assert await _value(third) == 2
    assert builds.started == [1, 2]


@pytest.mark.asyncio
async def test_an_export_whose_page_closes_while_it_is_built_stops_and_the_next_one_starts(export, builds, open_connections):
    closed = asyncio.Event()

    async def page_closed() -> None:
        await closed.wait()

    first = export(page_closed)
    await builds.wait_started(1)
    second = export()
    await _until(lambda: _waiting() == 1)
    closed.set()
    async with asyncio.timeout(GUARD_SECONDS):
        with pytest.raises(turns.ExportClientLeftError):
            await first
    await builds.wait_started(2)
    assert builds.ended == [], "nobody waited for the first one to end"
    assert len(open_connections) == 1, "the first one gave its connection back"
    builds.let_end(2)
    assert await _value(second) == 2


@pytest.mark.asyncio
async def test_an_export_that_ended_as_its_page_closed_is_answered():
    """Both in one step of the loop: the answer is there, and it costs nothing to give it."""
    ended = asyncio.Event()

    async def build() -> str:
        await ended.wait()
        return "built"

    first = asyncio.create_task(turns.build_in_turn(build, client_left=ended.wait))
    await _until(_running)
    ended.set()
    async with asyncio.timeout(GUARD_SECONDS):
        assert await first == "built"


@pytest.mark.asyncio
async def test_a_waiting_export_holds_no_database_connection(export, builds, open_connections):
    first = export()
    await builds.wait_started(1)
    alone = len(open_connections)
    assert alone == 1, "premise: the running export holds its own connection"
    second = export()
    await _until(lambda: _waiting() == 1)
    await _until(lambda: len(open_connections) == alone)
    builds.let_end(1)
    await builds.wait_started(2)
    builds.let_end(2)
    assert [await _value(first), await _value(second)] == [1, 2]


@pytest.mark.asyncio
async def test_an_export_that_never_ends_leaves_its_turn(export, builds, monkeypatch):
    monkeypatch.setattr(turns, "MAX_BUILD_SECONDS", 0.2)
    first = export()
    await builds.wait_started(1)
    monkeypatch.setattr(turns, "MAX_BUILD_SECONDS", GUARD_SECONDS)
    second = export()
    async with asyncio.timeout(GUARD_SECONDS):
        with pytest.raises(turns.ExportTimedOutError):
            await first
    await builds.wait_started(2)
    builds.let_end(2)
    assert await _value(second) == 2


@pytest.mark.asyncio
async def test_a_stuck_export_that_refuses_to_stop_still_leaves_its_turn(monkeypatch):
    """A calculation that does not end when cancelled is left behind: the turn does not wait for it."""
    monkeypatch.setattr(turns, "MAX_BUILD_SECONDS", 0.05)
    release = asyncio.Event()

    async def stubborn() -> None:
        while not release.is_set():
            try:
                await release.wait()
            except asyncio.CancelledError:
                continue

    first = asyncio.create_task(turns.build_in_turn(stubborn))
    try:
        async with asyncio.timeout(GUARD_SECONDS):
            await _until(lambda: _running())
            monkeypatch.setattr(turns, "MAX_BUILD_SECONDS", GUARD_SECONDS)

            async def quick() -> str:
                return "done"

            assert await turns.build_in_turn(quick) == "done"
            assert not first.done(), "the request keeps its session until its calculation really stopped"
    finally:
        release.set()
    with pytest.raises(turns.ExportTimedOutError):
        await first


@pytest.mark.asyncio
async def test_a_request_nobody_waits_for_any_more_leaves_the_queue(export, builds, monkeypatch):
    """Behind a proxy the closed page may never be told: past the page's own wait the place is freed."""
    first = export()
    await builds.wait_started(1)
    monkeypatch.setattr(turns, "MAX_WAIT_SECONDS", 0.05)
    async with asyncio.timeout(GUARD_SECONDS):
        with pytest.raises(turns.ExportTimedOutError):
            await export()
    assert _waiting() == 0
    builds.let_end(1)
    assert await _value(first) == 1


@pytest.mark.asyncio
async def test_a_refused_request_is_answered_without_waiting(export, builds):
    export()
    await builds.wait_started(1)
    async with asyncio.timeout(GUARD_SECONDS):
        with pytest.raises(AiExportVersionMismatchError):
            await export(expected_catalog_version="another-catalog" if isinstance(AI_EXPORT_CATALOG_VERSION, str) else AI_EXPORT_CATALOG_VERSION + 1)


@pytest.mark.asyncio
@pytest.mark.parametrize("steps", range(9))
async def test_whoever_arrives_while_the_turn_passes_on_waits_like_the_others(steps):
    """Between an export that ends and the next one that starts the turn is free for a few steps of the loop."""
    ends = [asyncio.Event() for _ in range(3)]
    order: list[int] = []
    gave_back: list[int] = []

    def start(number: int) -> asyncio.Task:
        async def build() -> None:
            order.append(number)
            await ends[number].wait()

        async def give_back() -> None:
            gave_back.append(number)

        return asyncio.create_task(turns.build_in_turn(build, before_wait=give_back))

    tasks = [start(0)]
    await _until(lambda: order == [0])
    tasks.append(start(1))
    await _until(lambda: gave_back == [1])
    ends[0].set()
    for _ in range(steps):
        await asyncio.sleep(0)
    tasks.append(start(2))
    await _until(lambda: order == [0, 1] and gave_back == [1, 2])
    ends[1].set()
    ends[2].set()
    async with asyncio.timeout(GUARD_SECONDS):
        await asyncio.gather(*tasks)
    assert order == [0, 1, 2]


@pytest.mark.asyncio
@pytest.mark.parametrize("steps", range(9))
async def test_a_turn_given_to_a_request_that_is_leaving_is_not_lost(steps):
    ended = asyncio.Event()

    async def first_build() -> None:
        await ended.wait()

    async def page_closed() -> None:
        await ended.wait()
        for _ in range(steps):
            await asyncio.sleep(0)

    async def quick() -> str:
        return "built"

    first = asyncio.create_task(turns.build_in_turn(first_build))
    await _until(_running)
    leaving = asyncio.create_task(turns.build_in_turn(quick, client_left=page_closed))
    await _until(lambda: _waiting() == 1)
    ended.set()
    async with asyncio.timeout(GUARD_SECONDS):
        await asyncio.gather(first, leaving, return_exceptions=True)
        assert await turns.build_in_turn(quick) == "built"


# ── Through the route ───────────────────────────────────────────────────────


class _Call:
    """One HTTP request driven by hand, so the test decides when the browser goes away."""

    def __init__(self, app) -> None:
        self.status: int | None = None
        self.body = b""
        self.left = asyncio.Event()
        self._sent_body = False
        self.task = asyncio.create_task(app(self._scope(), self._receive, self._send))

    @staticmethod
    def _scope() -> dict:
        path = "/api/v1/ai-export/snapshot"
        return {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": "POST",
            "path": path,
            "raw_path": path.encode(),
            "root_path": "",
            "scheme": "http",
            "query_string": b"",
            "headers": [(b"content-type", b"application/json")],
            "client": ("127.0.0.1", 1),
            "server": ("test", 80),
        }

    async def _receive(self) -> dict:
        if not self._sent_body:
            self._sent_body = True
            return {"type": "http.request", "body": _request().model_dump_json(exclude_unset=True).encode(), "more_body": False}
        await self.left.wait()
        return {"type": "http.disconnect"}

    async def _send(self, message: dict) -> None:
        if message["type"] == "http.response.start":
            self.status = message["status"]
        elif message["type"] == "http.response.body":
            self.body += message.get("body", b"")


def _app(engine: AsyncEngine, builds: _Builds) -> FastAPI:
    """The real route and service on the test's own database, with the app's own answer to a 5xx."""
    app = FastAPI()
    app.include_router(router, prefix="/api/v1")
    app.add_middleware(RequestIdMiddleware)
    install_server_error_handler(app)

    async def _user() -> User:
        return User(id=1, username="queue-owner", email="queue-owner@test.example.com", hashed_password="x")

    async def _with_session() -> AsyncIterator[AiExportSnapshotService]:
        async with SqlModelSession(engine, expire_on_commit=False) as session:
            yield _service(session, builds)

    app.dependency_overrides[get_current_user] = _user
    app.dependency_overrides[get_ai_export_snapshot_service] = _with_session
    return app


@pytest.mark.asyncio
async def test_the_route_waits_inside_the_request_and_drops_a_closed_page(engine, builds):
    activity = Activity()
    served = ActivityMiddleware(_app(engine, builds), activity=activity)

    first = _Call(served)
    await builds.wait_started(1)
    second = _Call(served)
    await _until(lambda: _waiting() == 1)
    assert activity.in_flight == 2, "a waiting export is a request in flight: the machine must not be put to sleep"

    second.left.set()
    async with asyncio.timeout(GUARD_SECONDS):
        await second.task
    assert second.status == 499
    assert activity.in_flight == 1
    assert _waiting() == 0

    builds.let_end(1)
    async with asyncio.timeout(GUARD_SECONDS):
        await first.task
    assert first.status == 200
    assert builds.started == [1]


@pytest.mark.asyncio
async def test_the_route_stops_the_export_of_a_page_that_closed(engine, builds):
    served = _app(engine, builds)
    first = _Call(served)
    await builds.wait_started(1)
    first.left.set()
    async with asyncio.timeout(GUARD_SECONDS):
        await first.task
    assert (first.status, builds.ended) == (499, [])

    second = _Call(served)
    await builds.wait_started(2)
    builds.let_end(2)
    async with asyncio.timeout(GUARD_SECONDS):
        await second.task
    assert second.status == 200


@pytest.mark.asyncio
async def test_the_route_answers_504_when_the_export_did_not_end_in_time(engine, builds, monkeypatch):
    monkeypatch.setattr(turns, "MAX_BUILD_SECONDS", 0.05)
    with capture_logs(processors=[merge_contextvars]) as events:
        call = _Call(_app(engine, builds))
        async with asyncio.timeout(GUARD_SECONDS):
            await call.task
    assert call.status == 504, call.body
    body = json.loads(call.body)
    assert set(body) == {"detail", "request_id", "error_type"}, "the shape aiExportTooSlow.test.ts reads as «took too long»"
    assert body["error_type"] == "ExportTimedOutError"
    lines = [line for line in events if line["log_level"] in ("warning", "error", "critical")]
    assert [line["log_level"] for line in lines] == ["warning"], "one line, and no error line of the 5xx handler"
    assert lines[0]["request_id"] == body["request_id"]
