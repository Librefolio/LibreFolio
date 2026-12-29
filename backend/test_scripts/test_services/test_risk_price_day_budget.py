"""J-50 — a risk request whose price preparation exceeds the bulk day budget is refused for its size, never a 500.

Workstream J «Numeri e analisi», release 1.3. Z-25 (N77) made ``AssetSourceManager.get_prices_bulk`` raise
``BulkTooManyDaysError`` (``backend/app/utils/date_range_limits.py``) when one request would build more than
``MAX_BULK_ITEM_DAYS`` per-day points, all its items together; the prices API answers it 422. Risk calls it in
``risk/scope.py::prepare_asset_series``: for the request's period, in ``RiskService.execute`` outside every per-analytic
``try``; and for a historical replay's window, in ``risk/replay.py::prepare_historical_replay_context``, whose caller
catches only ``RiskUnavailableError``.

TODAY (base ``9ad5b06b8``) the error crosses ``RiskService.execute`` whole, and ``/risk/query`` maps only 403 and 404: the
user gets a 500 — for the request's period, and for one replay inside an otherwise good request.

THE RULE (coordinator, 17/10; D379's convention, ``risk_plugins/simulation/plugin.py::_resource_limit``).
``prepare_asset_series`` turns the error into ``RiskUnavailableError(code=RESOURCE_LIMIT, details={"metric":
"price_item_days", "actual": <item_days>, "limit": <max_item_days>, "remedy": "period_or_assets"})``:

1. at the main preparation, ``RiskService.execute`` answers every planned analytic unavailable with that code and those
   details — a response, no exception (HTTP 200);
2. at a replay's preparation, that analytic alone is unavailable (the existing ``except RiskUnavailableError``); the
   other analytics of the request complete;
3. GUARD: within the budget — untouched, or exactly reached — the request completes as today.

THE BOOK. One EUR asset with a close on every day of 2024 (moving every day), target EUR, ASSET scope. The fill counts one
point a day from the day before the period (``prepare_asset_series`` loads it for the first return), which holds a close
here: June is 31 points (31 May … 30 June); a replay window of 2 January … 31 October is 305 (1 January … 31 October);
November–December is 62 (31 October … 31 December). The budget is lowered where the price query reads it,
``backend.app.services.assets.price_query.MAX_BULK_ITEM_DAYS`` (Z-25's seam, ``test_bulk_limits.py``).

Isolation: a private SQLite file under ``tmp_path`` built by ``create_all`` (Z-25's pattern) — no lane database, no
server, no network; the market holiday table is an empty one (built for real, it takes a QuantLib process).
"""

from __future__ import annotations

from collections import Counter
from collections.abc import AsyncIterator, Callable
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import pytest
import pytest_asyncio
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from backend.app.db.base import SQLModel  # imports every model, and backend.app.db.session with its PRAGMA listener
from backend.app.db.models import Asset, AssetType, FxRate, PriceHistory
from backend.app.schemas.common import DateRangeModel
from backend.app.schemas.prices import FAPriceQueryItem
from backend.app.schemas.risk.results import RiskQueryResponse
from backend.app.schemas.risk.scope import RiskQueryRequest
from backend.app.schemas.risk.vocabulary import RiskErrorCode, RiskResultStatus
from backend.app.services.assets import price_query
from backend.app.services.assets.manager import AssetSourceManager
from backend.app.services.assets.observed_prices import ObservedPrices
from backend.app.services.market_series import prepare_asset_series_set
from backend.app.services.risk import service as risk_service_module
from backend.app.services.risk.base import RiskUnavailableError
from backend.app.services.risk.scope import prepare_asset_series, read_observed_prices
from backend.app.services.risk.service import RiskService
from backend.app.utils.date_range_limits import BulkTooManyDaysError

OK = RiskResultStatus.OK
UNAVAILABLE = RiskResultStatus.UNAVAILABLE
RESOURCE_LIMIT = RiskErrorCode.RESOURCE_LIMIT
JUNE_POINTS = 31  # 31 May … 30 June
REPLAY_POINTS = 305  # 1 January … 31 October
NOVEMBER_DECEMBER_POINTS = 62  # 31 October … 31 December


def _refused_for_size(actual: int, limit: int) -> dict:
    """The details of a refusal for the price-day budget, as the rule writes them."""
    return {"metric": "price_item_days", "actual": actual, "limit": limit, "remedy": "period_or_assets"}


# --------------------------------------------------------------------------- #
# The private database, the holiday table, the budget
# --------------------------------------------------------------------------- #


@pytest_asyncio.fixture
async def private_db(tmp_path: Path) -> AsyncIterator[AsyncEngine]:
    """A private SQLite file under tmp_path with the whole ORM schema, opened as production opens its own; disposed."""
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'risk_price_day_budget.db'}", poolclass=NullPool)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)
        yield engine
    finally:
        await engine.dispose()


@pytest.fixture(autouse=True)
def no_market_holidays(monkeypatch: pytest.MonkeyPatch) -> None:
    """The market holiday table, empty, wherever a request awaits it: built for real it takes a process of its own."""

    async def _none() -> frozenset[date]:
        return frozenset()

    monkeypatch.setattr(risk_service_module, "ensure_market_holidays", _none)
    monkeypatch.setattr(price_query, "ensure_market_holidays", _none)


@pytest.fixture
def lower_budget(monkeypatch: pytest.MonkeyPatch) -> Callable[[int], None]:
    """Sets the item-day budget where ``get_prices_bulk`` reads it, for the test."""

    def lower(item_days: int) -> None:
        monkeypatch.setattr(price_query, "MAX_BULK_ITEM_DAYS", item_days)

    return lower


async def _asset_quoted_every_day_of_2024(engine: AsyncEngine) -> int:
    """An EUR asset of the private database with a close on every day of 2024, a different one each day."""
    async with AsyncSession(engine, expire_on_commit=False) as session:
        asset = Asset(display_name="J50 risk asset", currency="EUR", asset_type=AssetType.STOCK)
        session.add(asset)
        await session.flush()
        day, n = date(2024, 1, 1), 0
        while day <= date(2024, 12, 31):
            session.add(PriceHistory(asset_id=asset.id, date=day, close=Decimal(100) + Decimal(n % 7) + Decimal(n) / 10, currency="EUR", source_plugin_key="MANUAL"))
            day += timedelta(days=1)
            n += 1
        await session.commit()
        return asset.id


# --------------------------------------------------------------------------- #
# The requests
# --------------------------------------------------------------------------- #


def _period_request(asset_id: int) -> RiskQueryRequest:
    """June 2024, historical: two analytics of the request's period, KPIs and the drawdown."""
    return RiskQueryRequest.model_validate(
        {
            "scope": {"kind": "asset", "asset_id": asset_id},
            "date_range": {"start": "2024-06-01", "end": "2024-06-30"},
            "target_currency": "EUR",
            "mode": "historical",
            "analytics": [{"instance_id": "kpi", "analytic_code": "historical_kpi"}, {"instance_id": "drawdown", "analytic_code": "drawdown_summary"}],
        }
    )


def _replay_request(asset_id: int) -> RiskQueryRequest:
    """November–December 2024, current composition: a historical replay of 2 January … 31 October, and the KPIs."""
    return RiskQueryRequest.model_validate(
        {
            "scope": {"kind": "asset", "asset_id": asset_id},
            "date_range": {"start": "2024-11-01", "end": "2024-12-31"},
            "target_currency": "EUR",
            "mode": "current_composition",
            "composition_policy": "current_buy_and_hold",
            "analytics": [
                {"instance_id": "replay", "analytic_code": "stress", "parameters": {"method": "historical_replay", "replay_range": {"start": "2024-01-02", "end": "2024-10-31"}}},
                {"instance_id": "kpi", "analytic_code": "historical_kpi"},
            ],
        }
    )


_REQUESTS = {"period": _period_request, "replay": _replay_request}


async def _execute(engine: AsyncEngine, request: RiskQueryRequest) -> RiskQueryResponse:
    """``RiskService.execute`` on the private database; the size error it lets through today fails the test, by name."""
    async with AsyncSession(engine, expire_on_commit=False) as session:
        try:
            return await RiskService(session).execute(user_id=1, request=request)
        except BulkTooManyDaysError as exc:
            pytest.fail(f"RiskService.execute raised BulkTooManyDaysError(item_days={exc.item_days}, max_item_days={exc.max_item_days}): /risk/query answers it 500")


def _results(response: RiskQueryResponse) -> dict[str, tuple]:
    """(status, error code, error details) of each result, by instance."""
    return {item.instance_id: (item.status, item.error.code if item.error else None, item.error.details if item.error else None) for item in response.items}


# --------------------------------------------------------------------------- #
# Rule 1: the request's period over the budget
# --------------------------------------------------------------------------- #


@pytest.mark.asyncio
async def test_a_period_over_the_price_day_budget_answers_every_analytic_unavailable_for_resource_limit(private_db, lower_budget):
    """Rule 1: the budget lowered to 30 item-days, June's 31 points do not fit the main preparation. ``RiskService.execute``
    answers: both analytics unavailable, code ``resource_limit``, details exactly ``{"metric": "price_item_days",
    "actual": 31, "limit": 30, "remedy": "period_or_assets"}`` — what to change, a shorter period or fewer assets.

    Today: ``BulkTooManyDaysError(item_days=31, max_item_days=30)`` crosses ``RiskService.execute`` (``/risk/query``: 500).
    """
    asset_id = await _asset_quoted_every_day_of_2024(private_db)
    lower_budget(JUNE_POINTS - 1)

    response = await _execute(private_db, _period_request(asset_id))

    assert _results(response) == {
        "kpi": (UNAVAILABLE, RESOURCE_LIMIT, _refused_for_size(JUNE_POINTS, JUNE_POINTS - 1)),
        "drawdown": (UNAVAILABLE, RESOURCE_LIMIT, _refused_for_size(JUNE_POINTS, JUNE_POINTS - 1)),
    }


# --------------------------------------------------------------------------- #
# Rule 2: a replay window over the budget
# --------------------------------------------------------------------------- #


@pytest.mark.asyncio
async def test_a_replay_window_over_the_budget_answers_its_stress_unavailable_and_the_rest_completes(private_db, lower_budget):
    """Rule 2: the budget lowered to 100 item-days, the request's period fits (November–December, 62 points) and the
    replay's window does not (305 points). The replay is unavailable, code ``resource_limit``, details ``{"metric":
    "price_item_days", "actual": 305, "limit": 100, "remedy": "period_or_assets"}``; the KPIs of the same request complete.

    Today: ``BulkTooManyDaysError(item_days=305, max_item_days=100)``, raised by the replay's preparation, crosses
    ``RiskService.execute``: the whole request fails (``/risk/query``: 500), the KPIs with it.
    """
    asset_id = await _asset_quoted_every_day_of_2024(private_db)
    lower_budget(100)
    assert NOVEMBER_DECEMBER_POINTS <= 100 < REPLAY_POINTS  # the numbers of the case: the period fits, the window does not

    response = await _execute(private_db, _replay_request(asset_id))

    assert _results(response) == {
        "replay": (UNAVAILABLE, RESOURCE_LIMIT, _refused_for_size(REPLAY_POINTS, 100)),
        "kpi": (OK, None, None),
    }


# --------------------------------------------------------------------------- #
# Rule 3: GUARD — within the budget
# --------------------------------------------------------------------------- #


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("request_kind", "budget"),
    [
        pytest.param("period", None, id="period-budget-untouched"),
        pytest.param("period", JUNE_POINTS, id="period-exactly-at-the-budget"),
        pytest.param("replay", None, id="replay-budget-untouched"),
        pytest.param("replay", REPLAY_POINTS, id="replay-exactly-at-the-budget"),
    ],
)
async def test_guard_within_the_budget_the_request_completes_as_today(private_db, lower_budget, request_kind, budget):
    """GUARD (green today and after): with the budget untouched, or lowered to exactly the points the request builds (the
    budget refuses only more than it), every analytic of both requests completes — status ok, no error.
    """
    asset_id = await _asset_quoted_every_day_of_2024(private_db)
    if budget is not None:
        lower_budget(budget)
    request = _REQUESTS[request_kind](asset_id)

    response = await _execute(private_db, request)

    assert _results(response) == {analytic.instance_id: (OK, None, None) for analytic in request.analytics}


# --------------------------------------------------------------------------- #
# R1 — the risk reads the prices by observation: the prepared series are the dense ones
# --------------------------------------------------------------------------- #


async def _three_assets_with_a_rate(engine: AsyncEngine) -> list[int]:
    """An EUR asset quoted every weekday of Q1 2024 (its weekend rows repeating Friday's close), a USD asset quoted every weekday but a
    gap in February, a USD asset quoted weekly; EUR/USD stored every Monday but for a gap, the first one on 8 January."""
    async with AsyncSession(engine, expire_on_commit=False) as session:
        eur = Asset(display_name="R1 eur", currency="EUR", asset_type=AssetType.STOCK)
        usd = Asset(display_name="R1 usd", currency="USD", asset_type=AssetType.STOCK)
        weekly = Asset(display_name="R1 weekly", currency="USD", asset_type=AssetType.STOCK)
        session.add_all([eur, usd, weekly])
        await session.flush()
        day, n = date(2023, 12, 28), 0
        while day <= date(2024, 3, 31):
            if day.weekday() < 5:
                session.add(PriceHistory(asset_id=eur.id, date=day, close=Decimal(100) + Decimal(n % 5), currency="EUR", source_plugin_key="MANUAL"))
                if not date(2024, 2, 12) <= day <= date(2024, 2, 16):
                    session.add(PriceHistory(asset_id=usd.id, date=day, close=Decimal(50) + Decimal(n % 7) / 2, currency="USD", source_plugin_key="MANUAL"))
                if day.weekday() == 2:
                    session.add(PriceHistory(asset_id=weekly.id, date=day, close=Decimal(20) + Decimal(n) / 10, currency="USD", source_plugin_key="MANUAL"))
            elif day.weekday() == 5:
                session.add(PriceHistory(asset_id=eur.id, date=day, close=Decimal(100) + Decimal((n - 1) % 5), currency="EUR", source_plugin_key="MANUAL"))
            day += timedelta(days=1)
            n += 1
        monday = date(2024, 1, 8)
        while monday <= date(2024, 3, 25):
            if not date(2024, 2, 19) <= monday <= date(2024, 2, 26):
                session.add(FxRate(date=monday, base="EUR", quote="USD", rate=Decimal("1.05") + Decimal((monday - date(2024, 1, 8)).days) / 1000, source="ECB"))
            monday += timedelta(days=7)
        await session.commit()
        return [eur.id, usd.id, weekly.id]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("start", "end"),
    [
        pytest.param(date(2024, 2, 1), date(2024, 3, 15), id="inside-the-quotes"),
        pytest.param(date(2023, 12, 1), date(2024, 1, 31), id="starts-before-the-first-price-and-the-first-rate"),
        pytest.param(date(2024, 1, 3), date(2024, 1, 3), id="one-day-before-any-rate"),
        pytest.param(date(2024, 3, 20), date(2024, 3, 31), id="after-the-last-rate"),
    ],
)
async def test_r1_the_prepared_series_from_observations_are_those_from_the_dense_prices(private_db, start, end):
    """The risk's preparation, from ``observed_prices`` and ``prepare_asset_series_set_from_readings``, gives the same
    ``PreparedAssetSeriesSet`` — every field — as the dense prices of ``get_prices_bulk`` through ``prepare_asset_series_set``, on stored
    prices and rates with weekend rows, a gap in the quotes of one listing, a gap in the rates and a start before the first rate."""
    asset_ids = await _three_assets_with_a_rate(private_db)
    window = DateRangeModel(start=start, end=end)
    load_start = start - timedelta(days=1)
    async with AsyncSession(private_db, expire_on_commit=False) as session:
        dense_results = await AssetSourceManager.get_prices_bulk([FAPriceQueryItem(asset_id=asset_id, date_range=DateRangeModel(start=load_start, end=end), target_currency="EUR") for asset_id in asset_ids], session)
        dense = prepare_asset_series_set(dense_results, requested_range=window, target_currency="EUR", market_holidays=frozenset())
        observed = await prepare_asset_series(session, asset_ids=tuple(asset_ids), date_range=window, target_currency="EUR", market_holidays=frozenset())

    assert observed.model_dump(mode="json") == dense.model_dump(mode="json")
    assert dense.n_observations > 0 or start == end, "precondition: the window has returns to compare"


# --------------------------------------------------------------------------- #
# The prices of every asset, read together (EX-P7d of release 1.5)
# --------------------------------------------------------------------------- #

FEBRUARY = DateRangeModel(start=date(2024, 2, 1), end=date(2024, 3, 15))


async def _asset(engine: AsyncEngine, name: str, closes: dict[date, str], currency: str) -> int:
    async with AsyncSession(engine, expire_on_commit=False) as session:
        asset = Asset(display_name=name, currency=currency, asset_type=AssetType.STOCK)
        session.add(asset)
        await session.flush()
        session.add_all(PriceHistory(asset_id=asset.id, date=day, close=Decimal(close), currency=currency, source_plugin_key="MANUAL") for day, close in closes.items())
        await session.commit()
        return asset.id


async def _read(engine: AsyncEngine, asset_ids: list[int], window: DateRangeModel = FEBRUARY) -> list[ObservedPrices]:
    async with AsyncSession(engine, expire_on_commit=False) as session:
        return await read_observed_prices(session, asset_ids=tuple(asset_ids), date_range=window, target_currency="EUR")


@pytest.mark.asyncio
async def test_ten_assets_are_read_with_as_many_statements_as_two(private_db):
    """One statement for the rows, one for the last row before the range, one for the rates of the currencies met."""
    asset_ids = await _three_assets_with_a_rate(private_db)
    asset_ids += [await _asset(private_db, f"more {n}", {date(2024, 1, 10): "10", date(2024, 2, 5): f"{11 + n}"}, "USD") for n in range(7)]
    statements: list[str] = []
    event.listen(private_db.sync_engine, "before_cursor_execute", lambda _connection, _cursor, statement, *_rest: statements.append(statement))

    counted = []
    for asked in (asset_ids[:2], asset_ids):
        statements.clear()
        assert len(await _read(private_db, asked)) == len(asked)
        counted.append(Counter(table for statement in statements for table in ("price_history", "fx_rates") if table in statement))

    assert counted == [{"price_history": 2, "fx_rates": 1}] * 2


@pytest.mark.asyncio
async def test_every_asset_is_read_as_it_is_alone(private_db):
    """In one reading: a quote in the target, one converted, one that starts inside the range, one with no rate, one with no price
    at all, one quoted only before the range, and one only after it — in the order asked."""
    eur, usd, weekly = await _three_assets_with_a_rate(private_db)
    late = await _asset(private_db, "late", {date(2024, 2, 20): "7", date(2024, 3, 1): "8"}, "USD")
    no_rate = await _asset(private_db, "no rate", {date(2024, 1, 5): "20", date(2024, 2, 6): "21"}, "KPW")
    silent = await _asset(private_db, "never priced", {}, "EUR")
    before = await _asset(private_db, "only before", {date(2024, 1, 3): "5"}, "USD")
    after = await _asset(private_db, "only after", {date(2024, 3, 20): "5"}, "EUR")
    later = await _asset(private_db, "later", {date(2024, 3, 4): "9"}, "USD")
    # The dollars' rates serve the assets that start late, asked first and last, and those that start on the first day
    asked = [late, usd, silent, eur, no_rate, after, weekly, before, later]

    together = await _read(private_db, asked)

    assert [reading.asset_id for reading in together] == asked
    assert together == [(await _read(private_db, [asset_id]))[0] for asset_id in asked]
    first_points = {reading.asset_id: reading.first_point_date for reading in together}
    assert first_points == {asset_id: date(2024, 1, 31) for asset_id in (usd, eur, no_rate, weekly, before)} | {late: date(2024, 2, 20), later: date(2024, 3, 4), silent: None, after: None}
    assert [reading.asset_id for reading in together if reading.errors] == [no_rate], "premise: one asset alone has no rate"


@pytest.mark.asyncio
async def test_the_budget_is_counted_up_to_the_asset_that_crosses_it(private_db, lower_budget):
    """In the order asked, each from its first day with a price, and the refusal names the days counted so far: not those of the
    assets after it."""
    late = await _asset(private_db, "late", {date(2024, 2, 20): "7"}, "EUR")
    asset_ids = [late, *(await _three_assets_with_a_rate(private_db))]
    window = DateRangeModel(start=date(2024, 2, 10), end=date(2024, 2, 29))
    late_days, days = 10, 21  # 20 … 29 February, and 9 … 29 February
    lower_budget(late_days + 2 * days - 1)

    with pytest.raises(RiskUnavailableError) as refusal:
        await _read(private_db, asset_ids, window)
    assert (refusal.value.code, refusal.value.details) == (RESOURCE_LIMIT, _refused_for_size(late_days + 2 * days, late_days + 2 * days - 1))

    lower_budget(late_days + 3 * days)
    assert len(await _read(private_db, asset_ids, window)) == 4
