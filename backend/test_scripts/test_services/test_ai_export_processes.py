"""The AI Export computes the indicators of many assets in more processes, and its bytes do not change.

``components/technical_shared/series_processes.py`` decides how many processes, reads what the assets need and shares the
calculation out (``platform/calculation_pool.py``); ``assets/asset_series_job.py`` is what a process runs. The pool itself,
with its faults, is in ``test_calculation_pool.py``.

Isolation: PURE. A private SQLite file under ``tmp_path``, the report and the market holidays replaced; no lane database, no
server, no network. One chief and at most four helpers at a time, about 2 s to start; every test ends its own.

``LIBREFOLIO_AI_EXPORT_PROCESSES`` counts 1 in every pytest process (``conftest.py``), so the tests here say what they want
through ``allow``.
"""

from __future__ import annotations

import asyncio
import json
import multiprocessing
import os
import signal
import subprocess
import sys
import time
import traceback
from collections.abc import AsyncIterator, Callable
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

import psutil
import pytest
import pytest_asyncio
import structlog
from pydantic import BaseModel
from sqlalchemy import delete, insert, text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool
from structlog.testing import capture_logs

from backend.app.config import platform as platform_config
from backend.app.config.platform import ai_export_processes  # the real reader: the autouse fixture replaces the module's
from backend.app.db.base import SQLModel
from backend.app.db.models import Asset, AssetType, Broker, PriceHistory, Transaction, TransactionType
from backend.app.schemas.common import DateRangeModel
from backend.app.schemas.prices import FAPriceQueryItem, FAPriceQueryResult
from backend.app.services.ai_export import turns
from backend.app.services.ai_export.build_ahead import sections_built_ahead
from backend.app.services.ai_export.components.envelope import SectionEnvelope
from backend.app.services.ai_export.components.registry import ComponentRegistry
from backend.app.services.ai_export.components.spec import ComponentSpec
from backend.app.services.ai_export.components.technical_shared import asset_universe, series_processes
from backend.app.services.ai_export.components.technical_shared.asset_universe import PORTFOLIO_TECHNICAL_UNIVERSE_KWARGS, TechnicalUniverseBundle, load_asset_price_results, load_technical_universe_bundle
from backend.app.services.ai_export.components.technical_shared.bundles import build_asset_annotation_requests, build_asset_signal_requests
from backend.app.services.ai_export.components.types import BuildScope, DetailLevel, Domain, PeriodBehavior, ResourceKey
from backend.app.services.ai_export.composer import Composer
from backend.app.services.ai_export.dependencies import BuildContext, RequiredComponentBuildError, ResourceLoadError, build_bucket_plan_for_scope
from backend.app.services.assets import price_query
from backend.app.services.assets.manager import AssetSourceManager
from backend.app.services.platform import app_lifespan, calculation_pool
from backend.app.services.platform.calculation_chief import CalculationResult
from backend.app.services.platform.calculation_pool import shutdown_calculation_pool
from backend.app.services.platform.failure_report import cause_type
from backend.app.services.risk.quant.spawn_worker import SpawnWorkerPool
from backend.app.services.signals.registry import SignalPluginRegistry
from backend.app.utils.date_range_limits import BulkTooManyDaysError
from backend.app.utils.datetime_utils import utcnow
from backend.app.utils.runtime.errors import visible_causes
from backend.test_scripts.test_services import _series_jobs
from backend.test_scripts.test_services.test_ai_export_runtime_service import _dataset

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="the calculation is shared out on Linux only")

ROOT = Path(__file__).resolve().parents[3]
MB = 1024 * 1024
PATIENCE_SECONDS = 30.0
START, END = date(2025, 1, 6), date(2025, 3, 31)
FIRST_PRICE = date(2024, 1, 1)
#: Twelve: three helpers when the machine has room for them.
IDS = tuple(range(9600, 9612))


def _rows(asset_id: int) -> list[dict]:
    """Two years of invented bars, another series for each asset."""
    days = [FIRST_PRICE + timedelta(days=n) for n in range((END - FIRST_PRICE).days + 1)]
    fetched, rows = utcnow(), []
    for n, day in enumerate(day for day in days if day.weekday() < 5):
        close = Decimal(100) + Decimal((n * (asset_id % 13 + 3)) % 17) + Decimal(n) / Decimal(9)
        rows.append({"asset_id": asset_id, "date": day, "open": close - 1, "high": close + 2, "low": close - 2, "close": close, "volume": Decimal(1000 + 7 * n), "currency": "EUR", "source_plugin_key": "yfinance", "fetched_at": fetched})
    return rows


@pytest_asyncio.fixture
async def engine(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[AsyncEngine]:
    database = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'processes.db'}", poolclass=NullPool)
    async with database.begin() as connection:
        await connection.run_sync(SQLModel.metadata.create_all)
        await connection.execute(insert(Asset), [{"id": asset_id, "display_name": f"Processes {asset_id}", "currency": "EUR", "asset_type": AssetType.STOCK} for asset_id in IDS])
        await connection.execute(insert(PriceHistory), [row for asset_id in IDS for row in _rows(asset_id)])

    async def _holidays() -> frozenset[date]:
        return frozenset({date(2025, 1, 6), date(2024, 12, 25)})

    monkeypatch.setattr(price_query, "ensure_market_holidays", _holidays)
    yield database
    await database.dispose()


@pytest_asyncio.fixture
async def pool(monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[None]:
    """A pool of this test alone, on a machine with eight CPUs and room for everybody; its processes are ended after it."""
    monkeypatch.setattr(calculation_pool, "cpu_count_usable", lambda: 8)
    monkeypatch.setattr(calculation_pool, "one_core_only", lambda: False)
    monkeypatch.setattr(calculation_pool, "memory_free_bytes", lambda: 64 * 1024 * MB)
    monkeypatch.setattr(calculation_pool, "RESERVE_BYTES", 0)
    monkeypatch.setattr(calculation_pool, "_pool", None)
    yield
    await shutdown_calculation_pool()
    assert multiprocessing.active_children() == [], "the test left its chief alive"


@pytest.fixture
def allow(monkeypatch: pytest.MonkeyPatch) -> Callable[[int | None], None]:
    """What the instance's administrator asked for: None when nothing."""
    return lambda processes: monkeypatch.setattr(platform_config, "ai_export_processes", lambda: processes)


@pytest.fixture
def shared_out(monkeypatch: pytest.MonkeyPatch) -> list[CalculationResult]:
    """What the chief gave back, call by call."""
    given: list[CalculationResult] = []
    submit = SpawnWorkerPool.submit

    async def _submit(self, *arguments, **options):
        result = await submit(self, *arguments, **options)
        given.append(result.payload)
        return result

    monkeypatch.setattr(SpawnWorkerPool, "submit", _submit)
    return given


@pytest.fixture
def held(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The calculation waits, in each of its processes, until the test writes ``go`` in this folder."""
    folder = tmp_path / "held"
    folder.mkdir()
    monkeypatch.setenv(_series_jobs.FOLDER, str(folder))
    monkeypatch.setattr(series_processes, "SERIES_JOB", _series_jobs.HOLD)
    return folder


def _report(asset_ids: tuple[int, ...]) -> SimpleNamespace:
    """As much of the portfolio's report as the universe reads: its positions, in no order, one asset held twice."""
    legs = [*reversed(asset_ids), *asset_ids[:1]]
    positions = [SimpleNamespace(asset_id=asset_id, is_fully_sold=False, end_value=Decimal(100 + asset_id)) for asset_id in legs]
    return SimpleNamespace(summary=None, positions_contribution=SimpleNamespace(positions=positions))


def _context(session: AsyncSession, *, asset_id: int | None = None, registry: ComponentRegistry | None = None) -> BuildContext:
    scope = BuildScope(
        request_id="processes",
        user_id=1,
        domain=Domain.PORTFOLIO if asset_id is None else Domain.ASSET,
        detail_level=DetailLevel.STANDARD,
        period_start=START,
        period_end=END,
        target_currency="EUR",
        broker_scope=(1,),
        asset_id=asset_id,
    )
    return BuildContext(registry or ComponentRegistry(()), request_id=scope.request_id, scope=scope, bucket_plan=build_bucket_plan_for_scope(scope), session=session)


@pytest.fixture
def universe(engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch) -> Callable:
    """The export's own step: the held assets with their prices and indicators."""

    async def _load(asset_ids: tuple[int, ...] = IDS, beside: Callable | None = None) -> TechnicalUniverseBundle:
        async def _the_report(_context: BuildContext, **_: object) -> SimpleNamespace:
            return _report(asset_ids)

        monkeypatch.setattr(asset_universe, "load_portfolio_or_broker_report", _the_report)
        async with AsyncSession(engine, expire_on_commit=False) as session:
            context = _context(session)
            if beside is None:
                return await load_technical_universe_bundle(context, **PORTFOLIO_TECHNICAL_UNIVERSE_KWARGS)
            loading = asyncio.create_task(load_technical_universe_bundle(context, **PORTFOLIO_TECHNICAL_UNIVERSE_KWARGS))
            try:
                await beside(context)
                return await loading
            finally:
                loading.cancel()
                await asyncio.gather(loading, return_exceptions=True)

    return _load


def _bytes(bundle: TechnicalUniverseBundle) -> list[bytes]:
    return [result.model_dump_json().encode() for result in bundle.price_results.results]


def _items(asset_ids: tuple[int, ...] = IDS) -> list[FAPriceQueryItem]:
    signals, annotations = list(build_asset_signal_requests()), list(build_asset_annotation_requests())
    return [FAPriceQueryItem(asset_id=asset_id, date_range=DateRangeModel(start=START, end=END), include_price=True, include_events=False, target_currency=None, signals=signals, annotation_requests=annotations) for asset_id in asset_ids]


async def _until(condition: Callable[[], object], what: str) -> None:
    deadline = time.monotonic() + PATIENCE_SECONDS
    while not condition():
        assert time.monotonic() < deadline, f"never happened: {what}"
        await asyncio.sleep(0.01)


def _family() -> list[psutil.Process]:
    chiefs = calculation_pool._pool.process_ids if calculation_pool._pool is not None else ()
    return [process for pid in chiefs for process in (psutil.Process(pid), *psutil.Process(pid).children(recursive=True))]


def _gone(process: psutil.Process) -> bool:
    try:
        return not process.is_running() or process.status() == psutil.STATUS_ZOMBIE
    except psutil.NoSuchProcess:
        return True


# =============================================================================
# THE SAME BYTES
# =============================================================================


@pytest.mark.asyncio
async def test_many_assets_shared_among_processes_give_the_bytes_the_server_gives(pool, universe, allow, shared_out, monkeypatch):
    allow(1)
    alone = await universe()
    assert calculation_pool._pool is None, "with 1 the server does everything"
    assert [result.asset_id for result in alone.price_results.results] == list(IDS)
    computed = [signal.status.value for result in alone.price_results.results for signal in result.signals]
    assert computed.count("ok") > 10 * len(IDS), "barrier: the indicators were computed"

    monkeypatch.setattr(AssetSourceManager, "get_prices_bulk", None)
    for processes, helpers in ((2, 0), (3, 2), (None, 3)):
        allow(processes)
        assert _bytes(await universe()) == _bytes(alone), f"{processes} processes"
        assert shared_out[-1].helpers == helpers
        assert None not in shared_out[-1].answers, "every answer came from another process"


@pytest.mark.asyncio
async def test_the_chief_computes_real_assets_and_still_forks_at_the_next_export(pool, universe, allow, shared_out):
    allow(2)
    await universe()
    assert shared_out[-1].helpers == 0, "barrier: the chief computed them itself"
    (chief,) = calculation_pool._pool.process_ids
    assert psutil.Process(chief).num_threads() == 1

    allow(None)
    await universe()
    assert calculation_pool._pool.process_ids == (chief,) and shared_out[-1].helpers == 3


@pytest.mark.asyncio
async def test_a_helper_finds_the_indicators_in_memory_before_its_first_asset(pool):
    answers = [json.loads(answer) for answer in await calculation_pool.run_tasks(_series_jobs.WHAT_IS_LOADED, [b""] * 4, max_processes=3)]
    chiefs = set(calculation_pool._pool.process_ids)
    assert not {answer["pid"] for answer in answers} & {os.getpid(), *chiefs}, "barrier: the helpers answered"
    assert {(answer["talib"], answer["plugins"]) for answer in answers} == {(True, len(SignalPluginRegistry.list_plugin_codes()))}


#: What the chief may not find: a second thread (it would never fork again), an engine, the export's own code.
_FRESH_INTERPRETER = """
import os, sys, threading
from backend.app.services.platform.worker_process import limit_numeric_threads
limit_numeric_threads()
import backend.app.services.assets.asset_series_job
from backend.app.db import session
heavy = sorted(name for name in sys.modules if name.startswith(("backend.app.services.ai_export", "backend.app.services.asset_source_providers", "theine")))
print(heavy, len(os.listdir("/proc/self/task")), session.sync_engine, session.async_engine)
"""


def test_the_job_brings_no_thread_no_engine_and_nothing_of_the_export():
    run = subprocess.run([sys.executable, "-c", _FRESH_INTERPRETER], cwd=ROOT, capture_output=True, text=True, timeout=120, check=False)
    assert run.returncode == 0, run.stderr[-2000:]
    assert run.stdout.strip().splitlines()[-1] == "[] 1 None None"


@pytest.mark.asyncio
async def test_what_the_export_asks_needs_nothing_but_each_assets_own_rows(engine):
    """Otherwise the whole export would quietly go back to the server: a conversion, an event, a comparison asset."""
    async with AsyncSession(engine) as session:
        tasks = await AssetSourceManager.read_series_tasks(_items(), session)
    assert tasks is not None and [task.request.asset_id for task in tasks] == list(IDS)


@pytest.mark.asyncio
async def test_what_needs_more_than_that_stays_in_the_server(pool, universe, allow, monkeypatch):
    allow(1)
    expected = _bytes(await universe())

    async def _not_apart(_requests, _session) -> None:
        return None

    monkeypatch.setattr(AssetSourceManager, "read_series_tasks", staticmethod(_not_apart))
    allow(None)
    assert _bytes(await universe()) == expected
    assert calculation_pool._pool is None


@pytest.mark.asyncio
async def test_without_memory_for_a_process_the_server_does_no_more_than_alone(pool, universe, allow, monkeypatch):
    """An answer is packed to travel. Packing one the server computed, and reading it again, would be a third of its work."""
    unpacked: list[None] = []
    read = FAPriceQueryResult.__setstate__

    def _read(self: FAPriceQueryResult, state: dict) -> None:
        unpacked.append(None)
        read(self, state)

    monkeypatch.setattr(FAPriceQueryResult, "__setstate__", _read)
    allow(None)
    expected = _bytes(await universe(IDS[:5]))
    assert len(unpacked) == 5, "barrier: every answer came from another process"

    await shutdown_calculation_pool()
    monkeypatch.setattr(calculation_pool, "memory_free_bytes", lambda: 0)
    unpacked.clear()
    assert _bytes(await universe(IDS[:5])) == expected
    assert calculation_pool._pool is None, "barrier: the server did it all"
    assert unpacked == []


# =============================================================================
# AN INDICATOR THAT FAILS
# =============================================================================


def _break(monkeypatch: pytest.MonkeyPatch, part: str, *, memory: bool) -> None:
    """From now on that part of an asset's calculation fails in every process but this one."""
    monkeypatch.setattr(series_processes, "SERIES_JOB", _series_jobs.FAULTY)
    monkeypatch.setenv(_series_jobs.FAULT, json.dumps({"part": part, "memory": memory, "server": os.getpid()}))


@pytest.mark.asyncio
@pytest.mark.parametrize("processes", [2, 3], ids=["the-chief", "its-helpers"])
@pytest.mark.parametrize("part", _series_jobs.PARTS)
async def test_a_process_without_memory_never_says_that_an_indicator_failed(part: str, processes: int, pool, universe, allow, shared_out, monkeypatch):
    """The answer would carry the error in place of the figures, and nobody would know: the server computes them."""
    allow(1)
    expected = _bytes(await universe(IDS[:5]))
    _break(monkeypatch, part, memory=True)
    allow(processes)
    with capture_logs() as lines:
        assert _bytes(await universe(IDS[:5])) == expected
    assert shared_out[-1].answers == [None] * 5, "barrier: another process tried, and gave none"
    assert [(line["event"], line["log_level"], line["errors"]) for line in lines] == [("Shared calculation done", "warning", ["MemoryError"])], "said once, and not as the indicator's own error"


@pytest.mark.asyncio
@pytest.mark.parametrize("part", _series_jobs.PARTS)
async def test_an_indicator_that_fails_everywhere_gives_the_same_answer_and_the_same_lines(part: str, pool, universe, allow, shared_out, monkeypatch):
    """The server writes the lines of the others, in its own log, with the number of the request."""
    _break(monkeypatch, part, memory=False)
    monkeypatch.setattr(*_series_jobs.PARTS[part], staticmethod(_series_jobs.fails))
    told = []
    for processes in (1, 2, 3):
        allow(processes)
        with capture_logs(processors=[structlog.contextvars.merge_contextvars]) as lines, structlog.contextvars.bound_contextvars(request_id="the-request"):
            answer = _bytes(await universe(IDS[:5]))
        failures = [tuple(line.get(name) for name in ("event", "log_level", "request_id", "signal_code", "error_type", "error")) for line in lines if not line["event"].startswith("Shared calculation")]
        told.append((answer, failures))
        assert [line.get("worker") for line in lines if "error" in line] == ["calculation" if processes > 1 else None] * len(failures)
    assert [None in result.answers for result in shared_out] == [False, False], "barrier: the other processes answered"
    assert told[0] == told[1] == told[2], "the same bytes, and each line once"
    if part != "an indicator's plan":  # planning keeps its error in the answer alone, wherever it runs
        assert len(told[0][1]) >= 5 and {line[2] for line in told[0][1]} == {"the-request"}


# =============================================================================
# HOW MANY
# =============================================================================


@pytest.mark.parametrize("raw, processes", [("", None), ("  ", None), ("1", 1), ("4", 4), (" 2 ", 2), ("99", 99), ("two", None), ("0", None), ("-3", None), ("2.5", None)])
def test_the_variable_is_a_whole_number_from_1_or_it_does_not_count(raw: str, processes: int | None, monkeypatch):
    monkeypatch.setenv("LIBREFOLIO_AI_EXPORT_PROCESSES", raw)
    assert ai_export_processes() == processes
    monkeypatch.delenv("LIBREFOLIO_AI_EXPORT_PROCESSES")
    assert ai_export_processes() is None


@pytest.mark.asyncio
@pytest.mark.parametrize("raw, warned", [("two", True), ("0", True), ("4", False), ("", False)])
async def test_a_value_that_does_not_count_is_said_once_at_startup(raw: str, warned: bool, monkeypatch):
    monkeypatch.setenv("LIBREFOLIO_AI_EXPORT_PROCESSES", raw)
    monkeypatch.setattr(platform_config, "ai_export_processes", ai_export_processes)
    monkeypatch.setattr(app_lifespan, "log_configuration_audit", lambda: None)
    with capture_logs() as lines:
        await app_lifespan._check_configuration()
    assert [(line["log_level"], line["variable"]) for line in lines] == [("warning", "LIBREFOLIO_AI_EXPORT_PROCESSES")] * warned


@pytest.mark.parametrize(
    "asked, assets, processes",
    [
        pytest.param(None, 0, 1, id="no-asset"),
        pytest.param(None, 4, 1, id="four-assets-start-nothing"),
        pytest.param(None, 5, 3, id="five-assets-two-helpers"),
        pytest.param(None, 10, 3, id="ten-assets-two-helpers"),
        pytest.param(None, 11, 4, id="eleven-assets-three-helpers"),
        pytest.param(None, 40, 5, id="never-more-than-four-helpers"),
        pytest.param(1, 40, 1, id="asked-one"),
        pytest.param(2, 40, 2, id="asked-two"),
        pytest.param(4, 40, 4, id="asked-four"),
        pytest.param(4, 5, 3, id="asked-is-a-ceiling"),
        pytest.param(99, 40, 5, id="asked-too-many"),
    ],
)
def test_how_many_processes_an_export_uses(asked: int | None, assets: int, processes: int, allow, monkeypatch):
    monkeypatch.setattr(calculation_pool, "cpu_count_usable", lambda: 8)
    monkeypatch.setattr(calculation_pool, "one_core_only", lambda: False)
    allow(asked)
    assert series_processes.processes_for(assets) == processes
    monkeypatch.setattr(calculation_pool, "one_core_only", lambda: True)
    assert series_processes.processes_for(assets) == 1, "with the threads of one core the server alone, whatever was asked"
    monkeypatch.setattr(calculation_pool, "one_core_only", lambda: False)
    monkeypatch.setattr(calculation_pool, "cpu_count_usable", lambda: 1)
    assert series_processes.processes_for(assets) == 1, "with one CPU the server alone, as it always did"


@pytest.mark.asyncio
async def test_one_asset_few_assets_and_a_page_start_no_process(pool, universe, allow, engine):
    allow(None)
    await universe(IDS[:4])
    async with AsyncSession(engine) as session:
        assert len(await AssetSourceManager.get_prices_bulk(_items(), session)) == len(IDS), "a page may ask for as many as it likes"
        await load_asset_price_results(_context(session, asset_id=IDS[0]))
    assert calculation_pool._pool is None


@pytest.mark.asyncio
async def test_too_many_days_are_refused_before_any_process(pool, universe, allow, monkeypatch):
    monkeypatch.setattr(price_query, "MAX_BULK_ITEM_DAYS", 500)
    told = []
    for processes in (1, None):
        allow(processes)
        with pytest.raises(ResourceLoadError) as refused:
            await universe()
        told.append(str(refused.value))
        cause = refused.value
        while isinstance(cause, ResourceLoadError):
            cause = cause.cause
        assert isinstance(cause, BulkTooManyDaysError)
    assert told[0] == told[1], "the same words, whoever computes"
    assert calculation_pool._pool is None


@pytest.mark.asyncio
@pytest.mark.parametrize("from_the_database", [True, False], ids=["the-database-s-own", "with-no-cause"])
async def test_rows_that_cannot_be_read_are_said_with_the_same_error_whoever_computes(pool, engine, allow, monkeypatch, from_the_database):
    """The answer names the error, and the log shows it down to where it came from."""

    async def _the_report(_context: BuildContext, **_: object) -> SimpleNamespace:
        return _report(IDS)

    async def _prices(context: BuildContext, _dependencies) -> _Section:
        return _Section(says=[str(await load_technical_universe_bundle(context, **PORTFOLIO_TECHNICAL_UNIVERSE_KWARGS))])

    monkeypatch.setattr(asset_universe, "load_portfolio_or_broker_report", _the_report)
    if from_the_database:
        async with engine.begin() as connection:
            await connection.execute(text("DROP TABLE price_history"))
        last, shown_last = ["OperationalError", "OperationalError"], ["sqlite3.OperationalError", "sqlalchemy.exc.OperationalError"]
    else:

        async def _no_rows(*_: object) -> None:
            raise LookupError("no rows today")

        for road in ("get_prices_bulk", "read_series_tasks"):
            monkeypatch.setattr(AssetSourceManager, road, _no_rows)
        last, shown_last = ["LookupError"], ["LookupError"]
    dataset = _dataset("portfolio.overview_and_history", Domain.PORTFOLIO, ("portfolio.prices",))
    told = []
    for processes in (1, None):
        allow(processes)
        async with AsyncSession(engine, expire_on_commit=False) as session:
            context = _context(session, registry=ComponentRegistry((_section("prices", _prices, reads_held_series=True),)))
            with capture_logs() as lines, pytest.raises(RequiredComponentBuildError) as failed:
                async with sections_built_ahead(context, [dataset], detail_level=DetailLevel.STANDARD):
                    await Composer().compose_dataset(dataset, context, detail_level=DetailLevel.STANDARD)
        (line,) = (line for line in lines if line.get("component_id") == "portfolio.prices")
        shown = [row.split(":")[0] for row in traceback.format_exception(line["exc_info"]) if not row.startswith(("  ", "Traceback", "\n"))]
        told.append((cause_type(failed.value), line["error_type"], shown, [type(cause).__name__ for cause in visible_causes(failed.value)]))
    assert told[0][:3] == (last[-1], last[-1], shown_last) and told[0][3][-len(last) :] == last, "barrier: the server alone says it all"
    assert told[1] == told[0]


# =============================================================================
# BEFORE THE REPORT
# =============================================================================


async def _moved(engine: AsyncEngine, *moves: tuple[int, int, date]) -> None:
    """One purchase for each (broker, asset, day), in place of those of before."""
    async with engine.begin() as connection:
        await connection.execute(delete(Transaction))
        await connection.execute(delete(Broker))
        await connection.execute(insert(Broker), [{"id": number, "name": f"Processes {number}"} for number in (1, 2)])
        await connection.execute(insert(Transaction), [{"broker_id": broker, "asset_id": asset, "type": TransactionType.BUY, "date": day, "quantity": Decimal(1), "amount": Decimal(-100), "currency": "EUR"} for broker, asset, day in moves])


@pytest.mark.asyncio
async def test_the_processes_start_early_when_the_export_s_brokers_moved_enough_assets(pool, engine, allow, monkeypatch):
    asked: list[int] = []

    async def _asked(_function_path: str, *, max_processes: int) -> None:
        asked.append(max_processes)

    monkeypatch.setattr(calculation_pool, "get_ready", _asked)
    allow(None)
    five = [(1, asset_id, END) for asset_id in IDS[:5]]
    for moves, processes in (
        (five, [3]),
        (five * 2 + [(1, IDS[5], START), (1, None, START)], [3]),
        ([(1, asset_id, FIRST_PRICE) for asset_id in IDS], [4]),
        (five[:4], []),
        ([*five[:4], (2, IDS[4], END)], []),
        ([*five[:4], (1, IDS[4], END + timedelta(days=1))], []),
    ):
        asked.clear()
        await _moved(engine, *moves)
        async with AsyncSession(engine, expire_on_commit=False) as session:
            start = await series_processes.get_the_processes_ready(_context(session))
            if start is not None:
                await start
        assert asked == processes, moves
    allow(1)
    async with AsyncSession(engine, expire_on_commit=False) as session:
        assert await series_processes.get_the_processes_ready(_context(session)) is None


@pytest.mark.asyncio
@pytest.mark.parametrize("held_at_the_end", [IDS, IDS[:3]], ids=["many-held", "nearly-all-sold"])
async def test_the_chief_starts_while_the_server_makes_the_report(held_at_the_end: tuple[int, ...], pool, engine, allow, monkeypatch):
    """The report waits until the chief is there: without an early start, the export would never end."""
    chiefs: list[psutil.Process] = []

    async def _the_report(context: BuildContext, **_: object) -> SimpleNamespace:
        async def _made(_session: AsyncSession) -> SimpleNamespace:
            if platform_config.ai_export_processes() != 1:
                await _until(_family, "the chief starting")
                chiefs.append(_family()[0])
            return _report(held_at_the_end)

        return await context.db_resource(ResourceKey("report", SimpleNamespace), _made)

    async def _prices(context: BuildContext, _dependencies) -> _Section:
        return _Section(says=[result.model_dump_json() for result in (await load_technical_universe_bundle(context, **PORTFOLIO_TECHNICAL_UNIVERSE_KWARGS)).price_results.results])

    monkeypatch.setattr(asset_universe, "load_portfolio_or_broker_report", _the_report)
    await _moved(engine, *((1, asset_id, START) for asset_id in IDS))
    dataset = _dataset("portfolio.overview_and_history", Domain.PORTFOLIO, ("portfolio.prices",))
    told = []
    for processes in (1, None):
        allow(processes)
        async with AsyncSession(engine, expire_on_commit=False) as session:
            context = _context(session, registry=ComponentRegistry((_section("prices", _prices, reads_held_series=True),)))
            async with sections_built_ahead(context, [dataset], detail_level=DetailLevel.STANDARD):
                if chiefs and held_at_the_end != IDS:
                    assert _gone(chiefs[0]), "nobody needs it: it is ended before the text is composed"
                told.append((await Composer().compose_dataset(dataset, context, detail_level=DetailLevel.STANDARD)).sections)
    assert len(chiefs) == 1, "barrier: it was there while the report was made"
    assert told[0] == told[1] and len(told[0][0].payload["says"]) == len(held_at_the_end)
    if held_at_the_end == IDS:
        assert _family()[0].pid == chiefs[0].pid, "the same one computed the assets"


# =============================================================================
# WHILE THE OTHERS COMPUTE
# =============================================================================


@pytest.mark.asyncio
async def test_the_database_is_free_while_the_assets_are_computed(pool, universe, allow, held):
    allow(None)

    async def _something_else(context: BuildContext) -> None:
        await _until(lambda: list(held.glob("*.at-work")), "the assets being computed")

        async def _read(session: AsyncSession) -> int:
            return (await session.execute(text("SELECT count(*) FROM assets"))).scalar_one()

        async with asyncio.timeout(PATIENCE_SECONDS / 3):
            assert await context.db_resource(ResourceKey("beside", int), _read) == len(IDS)
        assert not (held / "go").exists(), "barrier: they were still being computed"
        (held / "go").touch()

    assert len((await universe(beside=_something_else)).price_results.results) == len(IDS)


class _Section(BaseModel):
    says: list[str]


def _section(name: str, builder: Callable, *, reads_held_series: bool = False) -> ComponentSpec:
    return ComponentSpec(f"portfolio.{name}", 1, frozenset({Domain.PORTFOLIO}), _Section, builder, period_behavior=PeriodBehavior.WINDOWED, reads_held_series=reads_held_series)


@pytest.mark.asyncio
async def test_the_sections_that_read_the_database_are_built_while_the_assets_are_computed(pool, engine, allow, held, monkeypatch):
    """The same text, in the same order, as an export that builds one section after the other."""
    built: list[str] = []

    async def _the_report(_context: BuildContext, **_: object) -> SimpleNamespace:
        return _report(IDS)

    async def _prices(context: BuildContext, _dependencies) -> _Section:
        built.append("prices")
        return _Section(says=[result.model_dump_json() for result in (await load_technical_universe_bundle(context, **PORTFOLIO_TECHNICAL_UNIVERSE_KWARGS)).price_results.results])

    async def _rows(context: BuildContext, _dependencies) -> _Section:
        async def _read(session: AsyncSession) -> list[str]:
            return [str(row) for row in await session.execute(text("SELECT asset_id, date, close FROM price_history WHERE close > 110 ORDER BY id LIMIT 50"))]

        said = await context.db_resource(ResourceKey("rows", list), _read)
        built.append("rows")
        return _Section(says=said)

    monkeypatch.setattr(asset_universe, "load_portfolio_or_broker_report", _the_report)
    registry = ComponentRegistry((_section("prices", _prices, reads_held_series=True), _section("rows", _rows)))
    dataset = _dataset("portfolio.overview_and_history", Domain.PORTFOLIO, ("portfolio.prices", "portfolio.rows"))

    async def _export() -> list[SectionEnvelope]:
        built.clear()
        async with AsyncSession(engine, expire_on_commit=False) as session:
            context = _context(session, registry=registry)
            async with sections_built_ahead(context, [dataset], detail_level=DetailLevel.STANDARD):
                return list((await Composer().compose_dataset(dataset, context, detail_level=DetailLevel.STANDARD)).sections)

    allow(1)
    expected = await _export()
    assert built == ["prices", "rows"] and calculation_pool._pool is None, "barrier: one after the other, in the server"

    allow(None)
    export = asyncio.create_task(_export())
    await _until(lambda: list(held.glob("*.at-work")) and "rows" in built, "the rows, while the assets are computed")
    assert not export.done()
    (held / "go").touch()
    assert await export == expected


@pytest.mark.asyncio
@pytest.mark.parametrize("stopped_by", ["the page closed", "the time limit", "its own failure"])
async def test_an_export_that_stops_ends_its_processes_and_the_next_one_starts(stopped_by: str, pool, universe, allow, held, monkeypatch):
    allow(None)
    closed = asyncio.Event()

    async def _page_closed() -> None:
        await closed.wait()

    async def _fails(_context: BuildContext) -> None:
        await closed.wait()
        raise RuntimeError("another section failed")

    failing = {"beside": _fails} if stopped_by == "its own failure" else {}
    if stopped_by == "the time limit":
        monkeypatch.setattr(turns, "MAX_BUILD_SECONDS", 8.0)
    export = asyncio.create_task(turns.build_in_turn(lambda: universe(**failing), client_left=None if failing else _page_closed))
    await _until(lambda: len(list(held.glob("*.at-work"))) == 3, "the three helpers at work")
    family = _family()
    assert len(family) == 4, "barrier: they and their chief"

    left = time.monotonic()
    if stopped_by != "the time limit":
        closed.set()
    expected = {"the page closed": turns.ExportClientLeftError, "the time limit": turns.ExportTimedOutError, "its own failure": RuntimeError}[stopped_by]
    with pytest.raises(expected):
        await export
    assert stopped_by == "the time limit" or time.monotonic() - left < 1.0
    assert all(_gone(process) for process in family)

    (held / "go").touch()
    monkeypatch.setattr(turns, "MAX_BUILD_SECONDS", 90.0)
    assert len((await turns.build_in_turn(universe)).price_results.results) == len(IDS)


@pytest.mark.asyncio
async def test_a_chief_killed_during_an_export_costs_time_never_a_figure(pool, universe, allow, held):
    allow(1)
    expected = _bytes(await universe())
    allow(None)
    export = asyncio.create_task(universe())
    await _until(lambda: len(list(held.glob("*.at-work"))) == 3, "the three helpers at work")
    chief, *helpers = _family()
    (held / "go").touch()
    chief.send_signal(signal.SIGKILL)
    assert _bytes(await export) == expected
    await _until(lambda: all(_gone(helper) for helper in helpers), "its helpers gone")
