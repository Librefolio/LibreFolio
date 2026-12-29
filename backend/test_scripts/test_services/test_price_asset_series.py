"""EX-P7b: the prices of every asset of a call are read at once, and one asset's series is computed by a plain function.

Why. ``get_prices_bulk`` read the rows of all its assets in one statement and then, for each asset without a row on its
first day, one more for the last row before it; the daily points were built on the thread that serves every request, and
one asset's computation was spread over four loops of the same function. Now ``read_price_rows``
(``services/assets/price_rows.py``) reads rows and seeds in two statements, and an item with no conversion, event,
comparison or sampling is computed by ``compute_asset_series`` (``services/assets/asset_series.py``) from plain values, in
a worker thread. No number changes.

The contract pinned here:

1. ten assets without a price on their first day cost two statements on the price rows, not eleven;
2. ``compute_asset_series``, its task and its answer pickled and back, answers what the road of before answers, series by
   series (close only, bars with volume, two sources, a source typed by hand, a stored Saturday that repeats Friday, an
   old seed, a history that starts in the middle of the period, no price at all, two currencies);
3. in a new interpreter, ``asset_series`` and the signal plugins load neither the cache, nor the plugins of the other
   families (price and rate sources among them), and no database engine is created;
4. the daily points of such an item are built off the thread that serves the requests;
5. in one request, items of both roads answer in order, each what the road of before answers;
6. the reader's seed: a row that is the only one of its asset, and a row on the very day the range starts;
7. every indicator that needs one asset only gives the same bytes in an interpreter that orders the texts of a set in
   another way and has its numeric libraries on another number of threads, as one worker process differs from another;
8. ``read_series_tasks`` reads for a caller that computes elsewhere what ``get_prices_bulk`` reads: same answers for every
   shape, two items of one asset, a start of «min» and a period cut to today; no tasks at all when one item needs more.

The road of before is forced by ``PriceQueryOperations._computed_apart`` answering False.

Isolation: PURE. A private SQLite file under ``tmp_path``; the market holiday table replaced where the price query reads
it; no lane database, no server, no network.
"""

from __future__ import annotations

import contextlib
import dataclasses
import json
import os
import pickle
import re
import subprocess
import sys
import threading
import uuid
from collections.abc import AsyncIterator, Iterator
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
import pytest_asyncio
from sqlalchemy import event, insert
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from backend.app.db.base import SQLModel
from backend.app.db.models import Asset, AssetType, FxRate, PriceHistory
from backend.app.schemas import SignalRequest
from backend.app.schemas.common import DateRangeModel, MinStartDateRangeModel
from backend.app.schemas.prices import FAPriceQueryItem, FAPriceQueryResult
from backend.app.services.assets import observed_prices, price_query, price_rows
from backend.app.services.assets.asset_series import AssetSeriesTask, compute_asset_series
from backend.app.services.assets.price_query import PriceQueryOperations
from backend.app.services.assets.price_rows import read_price_rows
from backend.app.services.signals.registry import SignalPluginRegistry
from backend.app.utils.datetime_utils import latest_range_end, utcnow

FETCHED_AT = utcnow()
ROOT = Path(__file__).resolve().parents[3]

#: The period every item asks, a Monday to a Monday.
START = date(2025, 2, 3)
END = date(2025, 3, 31)
#: A weekday the holiday table names, so a stored row that repeats the close before it on that day is a carry.
HOLIDAY = date(2025, 3, 3)

#: The assets of the series parity (test 2): one for each shape the price rows can take.
SHAPES = ("close_only", "bars", "two_sources", "manual_bars", "saturday", "old_seed", "late", "no_price", "two_currencies", "start_day")
IDS = {name: 9700 + n for n, name in enumerate(SHAPES)}
#: Ten assets with a row before the period and none on its first day (test 1).
MANY = tuple(9800 + n for n in range(10))

SIGNALS = (
    SignalRequest(instance_id="sma", signal_code="SMA", params={"period": 5}),
    SignalRequest(instance_id="atr", signal_code="ATR", params={"period": 5}),
    SignalRequest(instance_id="obv", signal_code="OBV", params={}),
    SignalRequest(instance_id="vol", signal_code="RISK_ROLLING_VOLATILITY", params={"window": 10}),
)

PRICE_TABLE = re.compile(r"\bprice_history\b", re.IGNORECASE)


def _weekdays(first: date, last: date) -> list[date]:
    return [first + timedelta(days=n) for n in range((last - first).days + 1) if (first + timedelta(days=n)).weekday() < 5]


def _row(asset_id: int, day: date, n: int, *, bars: bool, source: str, currency: str = "EUR") -> dict:
    close = (Decimal(100) + Decimal((7 * n) % 11) + Decimal(n) / Decimal(7)).quantize(Decimal("0.000001"))
    full = {"open": close - 1, "high": close + 2, "low": close - 2, "volume": Decimal(1000 + 13 * n)} if bars else {"open": None, "high": None, "low": None, "volume": None}
    return {"asset_id": asset_id, "date": day, "close": close, "currency": currency, "source_plugin_key": source, "fetched_at": FETCHED_AT, **full}


def _history(name: str) -> list[dict]:
    asset_id = IDS[name]
    days = _weekdays(date(2024, 9, 2), END)
    if name == "no_price":
        return []
    if name == "old_seed":
        return [_row(asset_id, date(2023, 5, 2), 0, bars=True, source="yfinance")]
    if name == "late":
        days = [day for day in days if day >= date(2025, 2, 10)]
    if name == "start_day":
        days = [date(2025, 1, 31), *[day for day in days if day >= START]]
    bars = name != "close_only"
    source = {"close_only": "MANUAL", "manual_bars": "MANUAL"}.get(name, "yfinance")
    rows = [_row(asset_id, day, n, bars=bars, source=source) for n, day in enumerate(days)]
    if name == "two_sources":
        for n, row in enumerate(rows):
            row["source_plugin_key"] = "yfinance" if n % 2 else "MANUAL"
    if name == "two_currencies":
        for row in rows:
            row["currency"] = "USD" if row["date"] >= date(2025, 3, 10) else "EUR"
    if name == "saturday":
        # Each Saturday repeats its Friday's close, and so does the holiday the close before it: carries, not quotes.
        by_day = {row["date"]: row for row in rows}
        by_day[HOLIDAY] |= {"close": by_day[HOLIDAY - timedelta(days=3)]["close"]}
        rows.extend({**row, "date": row["date"] + timedelta(days=1)} for row in list(rows) if row["date"].weekday() == 4 and row["date"] + timedelta(days=1) <= END)
    return rows


@dataclasses.dataclass(frozen=True)
class _World:
    engine: AsyncEngine


@pytest_asyncio.fixture
async def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[_World]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'price_asset_series.db'}", poolclass=NullPool)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)
        async with AsyncSession(engine, expire_on_commit=False) as session:
            session.add_all([Asset(id=asset_id, display_name=f"EX-P7b {asset_id} {uuid.uuid4().hex[:8]}", currency="EUR", asset_type=AssetType.STOCK) for asset_id in (*IDS.values(), *MANY)])
            await session.flush()
            rows = [row for name in SHAPES for row in _history(name)]
            rows.extend(_row(asset_id, day, n, bars=True, source="yfinance") for asset_id in MANY for n, day in enumerate((date(2025, 1, 31), date(2025, 2, 4))))
            await session.execute(insert(PriceHistory), rows)
            await session.execute(insert(FxRate), [{"date": day, "base": "EUR", "quote": "USD", "rate": Decimal("1.08"), "source": "ECB", "fetched_at": FETCHED_AT} for day in _weekdays(date(2024, 8, 1), END)])
            await session.commit()

        async def _holidays() -> frozenset[date]:
            return frozenset({HOLIDAY})

        monkeypatch.setattr(price_query, "ensure_market_holidays", _holidays)
        yield _World(engine)
    finally:
        await engine.dispose()


def _item(asset_id: int, *, signals: tuple[SignalRequest, ...] = (), **extra: Any) -> FAPriceQueryItem:
    return FAPriceQueryItem(asset_id=asset_id, date_range=DateRangeModel(start=START, end=END), signals=list(signals), **extra)


async def _query(world: _World, *items: FAPriceQueryItem) -> list[FAPriceQueryResult]:
    async with AsyncSession(world.engine, expire_on_commit=False) as session:
        return await PriceQueryOperations.get_prices_bulk(list(items), session)


def _without_clock(dumped: Any) -> Any:
    """A dump without its ``computed_at``: a risk signal says when it was computed."""
    if isinstance(dumped, dict):
        return {key: _without_clock(value) for key, value in dumped.items() if key != "computed_at"}
    if isinstance(dumped, list):
        return [_without_clock(value) for value in dumped]
    return dumped


def _said(result: FAPriceQueryResult) -> dict:
    return _without_clock(result.model_dump(mode="json"))


async def _old_road(world: _World, *items: FAPriceQueryItem) -> list[FAPriceQueryResult]:
    """The answer of the road of before, every item forced onto it."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(PriceQueryOperations, "_computed_apart", staticmethod(lambda *args, **kwargs: False))
        return await _query(world, *items)


@contextlib.contextmanager
def _price_statements(engine: AsyncEngine) -> Iterator[list[str]]:
    statements: list[str] = []

    def record(_connection, _cursor, statement, _parameters, _context, _executemany) -> None:
        if PRICE_TABLE.search(statement):
            statements.append(statement)

    event.listen(engine.sync_engine, "before_cursor_execute", record)
    try:
        yield statements
    finally:
        event.remove(engine.sync_engine, "before_cursor_execute", record)


@pytest.mark.asyncio
async def test_ex_p7b_1_ten_assets_without_a_price_on_their_first_day_are_read_in_two_statements(world):
    with _price_statements(world.engine) as statements:
        results = await _query(world, *[_item(asset_id) for asset_id in MANY])
    assert len(statements) == 2, f"{len(statements)} statements on price_history: {[' '.join(statement.split())[:120] for statement in statements]}"
    # Premise: each asset is carried from the row before the period on its first day.
    assert [(result.prices[0].date, result.prices[0].backward_fill_info.actual_rate_date) for result in results] == [(START, date(2025, 1, 31))] * len(MANY)


@pytest.mark.asyncio
async def test_ex_p7b_2_the_series_of_one_asset_computed_from_pickled_values_is_the_series_of_before(world, monkeypatch):
    items = [_item(IDS[name], signals=SIGNALS) for name in SHAPES]
    expected = await _old_road(world, *items)

    computed: list[int] = []
    real = price_query.compute_asset_series

    def from_pickles(task):
        computed.append(task.request.asset_id)
        return pickle.loads(pickle.dumps(real(pickle.loads(pickle.dumps(task)))))

    monkeypatch.setattr(price_query, "compute_asset_series", from_pickles)
    answered = await _query(world, *items)

    assert computed == [item.asset_id for item in items], "every item takes the new road"
    for name, result, before in zip(SHAPES, answered, expected, strict=True):
        assert _said(result) == _said(before), f"{name}: the new road answers something else"
    # Presence: the shapes do what they are there for.
    by_name = {name: {signal.instance_id: signal.status.value for signal in result.signals} for name, result in zip(SHAPES, answered, strict=True)}
    assert by_name["bars"] == {"sma": "ok", "atr": "ok", "obv": "ok", "vol": "ok"}, by_name["bars"]
    assert by_name["manual_bars"]["obv"] != "ok" and by_name["two_sources"]["obv"] != "ok", "a source typed by hand gives no volume"
    assert answered[SHAPES.index("no_price")].prices == [] and answered[SHAPES.index("two_currencies")].errors, "no price, and mixed currencies"


#: What ``compute_asset_series`` may not bring with it into a worker process.
_FRESH_INTERPRETER = """
import sys
import backend.app.services.assets.asset_series
from backend.app.services.signals.registry import SignalPluginRegistry
SignalPluginRegistry.auto_discover()
assert SignalPluginRegistry.get_plugin("SMA") is not None
from backend.app.db import session
services = ("asset_source_providers", "fx_providers", "brim_providers", "enricher_providers", "risk_plugins", "tool_plugins", "assets.registry")
kept_out = ("theine", "backend.app.utils.runtime.cache", *(f"backend.app.services.{name}" for name in services))
loaded = sorted(name for name in sys.modules if any(name == prefix or name.startswith(f"{prefix}.") for prefix in kept_out))
print("loaded:", loaded, "engines:", session.sync_engine, session.async_engine)
"""


def test_ex_p7b_3_the_computation_loads_no_cache_no_other_plugin_and_no_engine():
    run = subprocess.run([sys.executable, "-c", _FRESH_INTERPRETER], cwd=ROOT, capture_output=True, text=True, timeout=120, check=False)
    assert run.returncode == 0, run.stderr[-2000:]
    assert run.stdout.strip().splitlines()[-1] == "loaded: [] engines: None None"


@pytest.mark.asyncio
async def test_ex_p7b_4_the_daily_points_are_built_off_the_serving_thread(world, monkeypatch):
    threads: list[threading.Thread] = []
    real = observed_prices.resolve_picked

    def watched(picked, target, steps):
        threads.append(threading.current_thread())
        return real(picked, target, steps)

    monkeypatch.setattr(observed_prices, "resolve_picked", watched)
    await _query(world, _item(IDS["bars"]), _item(IDS["close_only"], signals=SIGNALS[:1]))
    assert len(threads) == 2, "one series built for each item"
    assert threading.main_thread() not in threads


@pytest.mark.asyncio
async def test_ex_p7b_5_both_roads_in_one_request_keep_their_order_and_their_answers(world, monkeypatch):
    items = [
        _item(IDS["bars"], signals=SIGNALS),
        _item(IDS["close_only"], target_currency="USD", signals=SIGNALS[:1]),
        _item(IDS["old_seed"]),
        _item(IDS["late"], include_price=False, signals=SIGNALS[:2]),
        _item(IDS["two_sources"], include_events=True, signals=SIGNALS[:3]),
        _item(IDS["two_sources"], signals=SIGNALS[:3]),
    ]
    expected = await _old_road(world, *items)
    computed: list[int] = []
    real = price_query.compute_asset_series

    def watched(task):
        computed.append(task.request.asset_id)
        return real(task)

    monkeypatch.setattr(price_query, "compute_asset_series", watched)
    answered = await _query(world, *items)
    # The conversion, and every item of an asset whose events are read, keep the road of before.
    assert computed == [IDS["bars"], IDS["old_seed"], IDS["late"]]
    assert [_said(result) for result in answered] == [_said(result) for result in expected]


@pytest.mark.asyncio
async def test_ex_p7b_6_the_seed_alone_and_a_row_on_the_first_day(world, monkeypatch):
    ranges = {IDS["old_seed"]: (START, END), IDS["start_day"]: (START, END), IDS["no_price"]: (START, END), IDS["late"]: (START, END)}
    async with AsyncSession(world.engine, expire_on_commit=False) as session:
        read = await read_price_rows(session, ranges)
        monkeypatch.setattr(price_rows, "ASSETS_PER_STATEMENT", 1)
        in_chunks = await read_price_rows(session, ranges)
    seen = {asset_id: (found.seed.date if found.seed else None, found.rows[0].date if found.rows else None, len(found.rows)) for asset_id, found in read.items()}
    assert seen == {
        IDS["old_seed"]: (date(2023, 5, 2), None, 0),
        IDS["start_day"]: (date(2025, 1, 31), START, len(_weekdays(START, END))),
        IDS["no_price"]: (None, None, 0),
        IDS["late"]: (None, date(2025, 2, 10), len(_weekdays(date(2025, 2, 10), END))),
    }
    assert in_chunks == read, "one asset to a statement reads the same rows"

    old_seed, start_day = await _query(world, _item(IDS["old_seed"]), _item(IDS["start_day"]))
    assert len(old_seed.prices) == (END - START).days + 1 and {point.backward_fill_info.actual_rate_date for point in old_seed.prices} == {date(2023, 5, 2)}
    assert (start_day.prices[0].date, start_day.prices[0].backward_fill_info) == (START, None)


#: The answer of each pickled task of the file, without its clock, then the order this interpreter gives a set of texts.
_ANOTHER_INTERPRETER = """
import json, pickle, sys
from backend.app.services.assets.asset_series import compute_asset_series
from backend.test_scripts.test_services.test_price_asset_series import _said
with open(sys.argv[1], "rb") as tasks:
    answers = [_said(compute_asset_series(task)) for task in pickle.load(tasks)]
print(json.dumps(answers))
print(list({f"text-{n}" for n in range(20)}))
"""


@pytest.mark.asyncio
async def test_ex_p7b_7_another_interpreter_gives_the_same_bytes(world, monkeypatch, tmp_path):
    every = [SignalPluginRegistry.get_plugin(definition.signal_code) for definition in SignalPluginRegistry.list_definitions()]
    alone = [plugin for plugin in every if plugin.input_requirements.comparison_asset_param is None]
    signals = tuple(SignalRequest(instance_id=plugin.signal_code.lower(), signal_code=plugin.signal_code, params=plugin.default_params()) for plugin in alone)
    tasks: list[AssetSeriesTask] = []
    real = price_query.compute_asset_series
    monkeypatch.setattr(price_query, "compute_asset_series", lambda task: tasks.append(task) or real(task))
    here = await _query(world, *[_item(IDS[name], signals=signals) for name in ("bars", "two_sources", "late")])
    assert len(tasks) == 3 and sum(signal.status.value == "ok" for signal in here[0].signals) > 10, "barrier: real tasks, and most indicators answer"
    (tmp_path / "tasks").write_bytes(pickle.dumps(tasks))

    said = []
    for seed, threads in (("1", "1"), ("2", "4")):
        apart = {**os.environ, "PYTHONHASHSEED": seed, "OPENBLAS_NUM_THREADS": threads, "OMP_NUM_THREADS": threads}
        run = subprocess.run([sys.executable, "-c", _ANOTHER_INTERPRETER, str(tmp_path / "tasks")], cwd=ROOT, env=apart, capture_output=True, text=True, timeout=120, check=False)
        assert run.returncode == 0, run.stderr[-2000:]
        said.append(run.stdout.strip().splitlines()[-2:])

    (first, order), (second, other_order) = said
    assert order != other_order, "barrier: the two order a set in different ways"
    assert first == second == json.dumps([_said(result) for result in here])


async def _tasks(world: _World, *items: FAPriceQueryItem) -> list[AssetSeriesTask] | None:
    async with AsyncSession(world.engine, expire_on_commit=False) as session:
        return await PriceQueryOperations.read_series_tasks(list(items), session)


@pytest.mark.asyncio
async def test_ex_p7b_8_the_tasks_read_for_another_process_give_the_answers_of_the_price_query(world):
    first, second = IDS["bars"], IDS["late"]
    items = [
        *[_item(IDS[name], signals=SIGNALS) for name in SHAPES],
        FAPriceQueryItem(asset_id=first, date_range=DateRangeModel(start=date(2025, 3, 3), end=END)),  # its asset's rows are read for a wider item: its seed is among them
        FAPriceQueryItem(asset_id=second, date_range=MinStartDateRangeModel(start="min", end=END), signals=list(SIGNALS[:2])),
        FAPriceQueryItem(asset_id=first, date_range=DateRangeModel(start=START, end=latest_range_end() + timedelta(days=30))),
    ]
    tasks = await _tasks(world, *items)
    assert tasks is not None
    with _price_statements(world.engine) as statements:
        answers = [compute_asset_series(pickle.loads(pickle.dumps(task))) for task in tasks]
    assert statements == [], "the rows are all there"
    assert [_said(answer) for answer in answers] == [_said(result) for result in await _query(world, *items)]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "extra",
    [
        pytest.param({"target_currency": "USD"}, id="conversion"),
        pytest.param({"include_events": True}, id="events"),
        pytest.param({"max_points": 5}, id="sampling"),
        pytest.param({"date_range": DateRangeModel(start=date(9990, 1, 1), end=date(9990, 2, 1))}, id="future"),
    ],
)
async def test_ex_p7b_8_no_tasks_when_one_item_needs_more_than_its_rows(world, extra):
    needs_more = FAPriceQueryItem(**{"asset_id": IDS["bars"], "date_range": DateRangeModel(start=START, end=END), **extra})
    assert await _tasks(world, _item(IDS["late"]), needs_more) is None
