"""The trajectory layers through ``RiskService.execute`` (TJ-B3): what they read before the period, and what they share.

THE BOOK. June 2024 (Saturday the 1st to Sunday the 30th, target EUR), an ASSET_SET scope, EUR assets with a close on every
day they are quoted. The instants are 1, 7, 14, 21, 28 and 30 June. A window of 91 days opens on 2 March for the first one,
so the tracks read 2 March … 30 June, 121 days; the rest of the request reads from 31 May, 31 days.

Isolation: a private SQLite file under ``tmp_path`` built by ``create_all`` (the pattern of ``test_risk_price_day_budget.py``) —
no lane database, no server, no network; the market holiday table is an empty one.
"""

from __future__ import annotations

import importlib
import statistics
from collections import Counter
from collections.abc import AsyncIterator, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from itertools import pairwise
from pathlib import Path

import pytest
import pytest_asyncio
from sqlalchemy import delete, event
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from backend.app.db.base import SQLModel  # imports every model, and backend.app.db.session with its PRAGMA listener
from backend.app.db.models import Asset, AssetType, BrokerUserAccess, PriceHistory
from backend.app.schemas.portfolio.data_quality import DataQualityReport
from backend.app.schemas.risk.results import RiskAnalyticResult, RiskWarning
from backend.app.schemas.risk.scope import RiskQueryRequest
from backend.app.schemas.risk.vocabulary import RiskErrorCode, RiskResultStatus, RiskReturnBasis, RiskScopeKind
from backend.app.services.assets import price_query
from backend.app.services.assets.price_query import PriceQueryOperations
from backend.app.services.financial_math.portfolio.daily_state import DailyStateBuilder
from backend.app.services.financial_math.portfolio.engine import PortfolioCalculationEngine
from backend.app.services.financial_math.portfolio.perimeter_returns import perimeter_returns
from backend.app.services.risk import portfolio_track as portfolio_track_module
from backend.app.services.risk import scope as risk_scope_module
from backend.app.services.risk import service as risk_service_module
from backend.app.services.risk.scope import ScopeInputs
from backend.app.services.risk.service import RiskService
from backend.test_scripts.test_services import test_portfolio_twrr_new_money as books
from backend.test_scripts.test_services.test_portfolio_twrr_new_money import T, _Book, _buy, _day, _deposit, _Row, _Stored, _stored
from backend.test_scripts.test_services.test_risk_trajectory import PUBLISHED
from backend.test_scripts.test_services.test_risk_trajectory_portfolio import quoted

OK, PARTIAL, UNAVAILABLE = RiskResultStatus.OK, RiskResultStatus.PARTIAL, RiskResultStatus.UNAVAILABLE
JUNE_1, JUNE_30 = date(2024, 6, 1), date(2024, 6, 30)
INSTANTS = [date(2024, 6, day) for day in (1, 7, 14, 21, 28, 30)]
LONG_AGO = date(2023, 6, 1)
PERIOD_START, TRACKS_START = date(2024, 5, 31), date(2024, 3, 2)  # the first day read for June, and for its 91-day windows
PERIOD_POINTS, TRACK_POINTS = 31, 121  # from each of them to 30 June
LAYERS = ("trajectory_positions", "trajectory_ratios", "trajectory_benchmark")


@pytest_asyncio.fixture
async def private_db(tmp_path: Path) -> AsyncIterator[AsyncEngine]:
    """A private SQLite file under tmp_path with the whole ORM schema; disposed."""
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'risk_trajectory.db'}", poolclass=NullPool)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)
        yield engine
    finally:
        await engine.dispose()


@pytest.fixture(autouse=True)
def no_market_holidays(monkeypatch: pytest.MonkeyPatch) -> None:
    """The market holiday table, empty: built for real it takes a process of its own."""

    async def _none() -> frozenset[date]:
        return frozenset()

    monkeypatch.setattr(risk_service_module, "ensure_market_holidays", _none)
    monkeypatch.setattr(price_query, "ensure_market_holidays", _none)
    monkeypatch.setattr(portfolio_track_module, "ensure_market_holidays", _none)


@pytest.fixture
def price_reads(monkeypatch: pytest.MonkeyPatch) -> Counter[tuple[int, date]]:
    """How many times each asset's prices are read, by the day the reading starts from."""
    reads: Counter[tuple[int, date]] = Counter()
    observed_prices = PriceQueryOperations.observed_prices

    async def counted(request, session):
        reads[request.asset_id, request.date_range.start] += 1
        return await observed_prices(request, session)

    monkeypatch.setattr(PriceQueryOperations, "observed_prices", staticmethod(counted))
    return reads


async def store_asset(engine: AsyncEngine, name: str, first: date | None, last: date = JUNE_30) -> int:
    """An EUR asset with a close that moves on every day from ``first`` to ``last``; none at all when ``first`` is None."""
    async with AsyncSession(engine, expire_on_commit=False) as session:
        asset = Asset(display_name=name, currency="EUR", asset_type=AssetType.STOCK)
        session.add(asset)
        await session.flush()
        for n in range((last - first).days + 1 if first else 0):
            session.add(PriceHistory(asset_id=asset.id, date=first + timedelta(days=n), close=Decimal(100) + Decimal(n * asset.id % 7) + Decimal(n) / 10, currency="EUR", source_plugin_key="MANUAL"))
        await session.commit()
        return asset.id


async def ask(engine: AsyncEngine, asset_ids: Sequence[int] | None, analytics: dict[str, tuple[str, dict]]) -> dict[str, RiskAnalyticResult]:
    """June, for a selection of assets or, without one, the portfolio: the result of each ``instance: (code, parameters)``."""
    request = RiskQueryRequest.model_validate(
        {
            "scope": {"kind": "portfolio"} if asset_ids is None else {"kind": "asset_set", "asset_ids": list(asset_ids)},
            "date_range": {"start": JUNE_1.isoformat(), "end": JUNE_30.isoformat()},
            "target_currency": "EUR",
            "mode": "historical",
            "analytics": [{"instance_id": instance, "analytic_code": code, "parameters": parameters} for instance, (code, parameters) in analytics.items()],
        }
    )
    async with AsyncSession(engine, expire_on_commit=False) as session:
        response = await RiskService(session).execute(user_id=1, request=request)
    return {item.instance_id: item for item in response.items}


def answered(result: RiskAnalyticResult) -> RiskAnalyticResult:
    assert result.output is not None, f"{result.analytic_code}: {result.error}"
    return result


def absences(subject) -> list[tuple[str, date, date]]:
    return [(item.reason, item.first, item.last) for item in subject.absent]


@pytest.mark.asyncio
async def test_the_first_instant_reads_prices_before_the_period(private_db):
    old = await store_asset(private_db, "Old", LONG_AGO)
    newborn = await store_asset(private_db, "Newborn", JUNE_1)

    result = answered((await ask(private_db, [old, newborn], {"track": ("trajectory_positions", {})}))["track"])

    subjects = result.output.subjects
    assert (result.output.window_days, result.output.step_weeks, result.output.instants) == (91, 1, INSTANTS)
    assert list(subjects[f"asset:{old}"].points) == INSTANTS
    assert absences(subjects[f"asset:{old}"]) == []
    assert subjects[f"asset:{newborn}"].points == {}
    assert absences(subjects[f"asset:{newborn}"]) == [("no_full_window", JUNE_1, JUNE_30)]
    metadata = result.metadata
    assert (metadata.n_observations, metadata.calendar_days, metadata.annualization_factor, metadata.coverage) == (91, 91, 365.0, 1.0)
    # The last window, not June: it opens on the close of 31 March.
    assert (metadata.analyzed_range.start, metadata.analyzed_range.end) == (date(2024, 4, 1), JUNE_30)


@pytest.mark.asyncio
async def test_the_layers_of_a_request_share_one_preparation_per_window(private_db, price_reads):
    """Three layers on one window, asked by name or left to the period (June is short: 91), read each asset once; another
    window is another reading."""
    asset_id, benchmark = await store_asset(private_db, "Asset", LONG_AGO), await store_asset(private_db, "Benchmark", LONG_AGO)
    against = {"comparison_asset_id": benchmark}
    results = await ask(
        private_db,
        [asset_id],
        {
            "positions": (LAYERS[0], against),
            "ratios": (LAYERS[1], against | {"window_days": 91, "risk_free_annual_rate": 0.02}),
            "benchmark": (LAYERS[2], against),
            "half-year": (LAYERS[0], against | {"window_days": 182}),
        },
    )

    same, other = [answered(results[instance]).output for instance in ("positions", "ratios", "benchmark")], answered(results["half-year"]).output
    assert {(output.window_days, output.step_weeks, output.calendar_id, tuple(output.instants)) for output in same} == {(91, 1, same[0].calendar_id, tuple(INSTANTS))}
    assert (other.window_days, other.instants) == (182, INSTANTS)
    assert other.calendar_id != same[0].calendar_id
    # One start for each of the two windows, 91 and 182 days before 1 June.
    assert price_reads == {(read_asset, start): 1 for read_asset in (asset_id, benchmark) for start in (TRACKS_START, date(2023, 12, 2))}


@pytest.mark.asyncio
async def test_the_layers_alone_do_not_read_the_period(private_db, price_reads):
    """A KPI beside them needs the prices of June; without one nobody reads them, and the layers answer the same, down to
    their exclusions and their data quality."""
    old, late, never, benchmark = [await store_asset(private_db, name, first) for name, first in (("Old", LONG_AGO), ("Late", date(2024, 6, 5)), ("Never", None), ("Benchmark", LONG_AGO))]
    layers = {code: (code, {"comparison_asset_id": benchmark}) for code in LAYERS}
    everyone = (old, late, never, benchmark)

    alone = await ask(private_db, [old, late, never], layers)
    reads_alone = dict(price_reads)
    price_reads.clear()
    beside = await ask(private_db, [old, late, never], layers | {"kpi": ("asset_set_kpi", {})})

    assert reads_alone == {(asset_id, TRACKS_START): 1 for asset_id in everyone}
    assert price_reads == {(asset_id, start): 1 for asset_id in everyone for start in (TRACKS_START, PERIOD_START)}
    assert answered(beside["kpi"]).status == PARTIAL
    for code in LAYERS:
        assert [item.asset_id for item in answered(alone[code]).metadata.excluded_assets] == [never]
        assert alone[code].model_dump(exclude={"metadata": {"computed_at"}}) == beside[code].model_dump(exclude={"metadata": {"computed_at"}})


@pytest.mark.asyncio
async def test_a_track_over_the_price_day_budget_is_refused_alone(private_db, monkeypatch):
    """The budget holds the 121 days of the 91-day tracks and not the 212 of the 182-day ones: those alone are refused."""
    asset_id = await store_asset(private_db, "Asset", LONG_AGO)
    monkeypatch.setattr(price_query, "MAX_BULK_ITEM_DAYS", TRACK_POINTS)

    results = await ask(private_db, [asset_id], {"kpi": ("asset_set_kpi", {}), "short": (LAYERS[0], {}), "long": (LAYERS[0], {"window_days": 182}), "long-ratios": (LAYERS[1], {"window_days": 182})})

    assert {instance: result.status for instance, result in results.items()} == {"kpi": OK, "short": OK, "long": UNAVAILABLE, "long-ratios": UNAVAILABLE}
    for instance in ("long", "long-ratios"):
        error = results[instance].error
        assert error.code == RiskErrorCode.RESOURCE_LIMIT
        assert (error.details["metric"], error.details["limit"], error.details["remedy"]) == ("price_item_days", TRACK_POINTS, "period_or_assets")
        assert error.details["actual"] > TRACK_POINTS


@pytest.mark.asyncio
async def test_the_budget_of_the_period_leaves_the_tracks_out(private_db, monkeypatch):
    asset_id = await store_asset(private_db, "Asset", LONG_AGO)
    monkeypatch.setattr(price_query, "MAX_BULK_ITEM_DAYS", PERIOD_POINTS)

    results = await ask(private_db, [asset_id], {"kpi": ("asset_set_kpi", {}), **{code: (code, {"comparison_asset_id": asset_id}) for code in LAYERS}})

    assert (results["kpi"].status, results["kpi"].error) == (OK, None)
    assert {results[code].error.code for code in LAYERS} == {RiskErrorCode.RESOURCE_LIMIT}


@pytest.mark.asyncio
async def test_a_late_start_is_no_warning_of_the_tracks(private_db):
    """The KPIs of the request start late, because the period's calendar waits for the youngest asset. A track does not wait:
    it says from which day each asset is there."""
    old, late = await store_asset(private_db, "Old", LONG_AGO), await store_asset(private_db, "Late", date(2024, 6, 5))

    results = await ask(private_db, [old, late], {"kpi": ("asset_set_kpi", {}), "positions": (LAYERS[0], {}), "ratios": (LAYERS[1], {})})

    assert {"analysis_starts_late", "short_history"} <= {warning.code for warning in results["kpi"].warnings}
    for instance in ("positions", "ratios"):
        result = answered(results[instance])
        assert (result.status, result.warnings, result.metadata.excluded_assets) == (OK, [], [])
        assert list(result.output.subjects[f"asset:{old}"].points) == INSTANTS


@pytest.mark.asyncio
async def test_an_asset_that_starts_on_the_last_day_does_not_silence_the_others(private_db):
    """The period's joint calendar begins with it and ends the same day: the KPIs have nothing to measure. The old asset
    still has its track, and the new one is absent, not excluded."""
    old, last_day = await store_asset(private_db, "Old", LONG_AGO), await store_asset(private_db, "Last day", JUNE_30)

    results = await ask(private_db, [old, last_day], {"kpi": ("asset_set_kpi", {}), "positions": (LAYERS[0], {})})

    assert results["kpi"].status == UNAVAILABLE
    positions = answered(results["positions"])
    assert {key: list(subject.points) for key, subject in positions.output.subjects.items()} == {f"asset:{old}": INSTANTS, f"asset:{last_day}": []}
    assert (positions.status, positions.metadata.excluded_assets) == (OK, [])


@pytest.mark.asyncio
async def test_an_asset_never_priced_is_excluded_and_the_others_answer(private_db):
    priced, never = await store_asset(private_db, "Priced", LONG_AGO), await store_asset(private_db, "Never", None)

    results = await ask(private_db, [priced, never], {code: (code, {}) for code in LAYERS[:2]})

    for result in map(answered, results.values()):
        assert result.status == PARTIAL
        assert set(result.output.subjects) == {f"asset:{priced}"}
        assert [(item.asset_id, item.reason) for item in result.metadata.excluded_assets] == [(never, "no_price_source")]


@pytest.mark.asyncio
async def test_a_benchmark_never_priced_costs_its_own_layer_only(private_db):
    asset_id, never = await store_asset(private_db, "Asset", LONG_AGO), await store_asset(private_db, "Never", None)

    results = await ask(private_db, [asset_id], {code: (code, {"comparison_asset_id": never}) for code in LAYERS})

    for code in LAYERS[:2]:
        result = answered(results[code])
        assert set(result.output.subjects) == {f"asset:{asset_id}"}
        assert [item.asset_id for item in result.metadata.excluded_assets] == [never]
    assert (results[LAYERS[2]].status, results[LAYERS[2]].error.code) == (UNAVAILABLE, RiskErrorCode.DATA_UNAVAILABLE)


@pytest.mark.asyncio
async def test_an_unknown_benchmark_is_an_invalid_parameter(private_db):
    """The period was not read for these layers, so the refusal says of no asset that it was left out."""
    asset_id = await store_asset(private_db, "Asset", LONG_AGO)
    unknown = asset_id + 1000

    results = await ask(private_db, [asset_id], {"plain": (LAYERS[0], {}), **{code: (code, {"comparison_asset_id": unknown}) for code in LAYERS}})

    assert answered(results["plain"]).status == OK
    assert {(results[code].status, results[code].error.code, results[code].error.details["comparison_asset_id"]) for code in LAYERS} == {(UNAVAILABLE, RiskErrorCode.INVALID_PARAMETERS, unknown)}
    assert {code: results[code].metadata.excluded_assets for code in LAYERS} == dict.fromkeys(LAYERS, [])


@pytest.mark.asyncio
async def test_a_benchmark_that_is_the_whole_scope_has_nobody_to_compare(private_db):
    """An answer without subjects, not a failure: the other two layers of the same page have their one asset."""
    asset_id = await store_asset(private_db, "Asset", LONG_AGO)

    results = await ask(private_db, [asset_id], {code: (code, {"comparison_asset_id": asset_id}) for code in LAYERS})

    assert {code: (result.status, result.error) for code, result in results.items()} == dict.fromkeys(LAYERS, (OK, None))
    assert {code: list(result.output.subjects) for code, result in results.items()} == {LAYERS[0]: [f"asset:{asset_id}"], LAYERS[1]: [f"asset:{asset_id}"], LAYERS[2]: []}
    assert results[LAYERS[2]].output.instants == INSTANTS


IN_TRANSIT = RiskWarning(code="zero_risk_residual_includes_in_transit", message="In transit", message_i18n_key="risk.warnings.zero_risk_residual_includes_in_transit")
NOT_HELD = RiskWarning(code="slice_assets_not_held", message="Not held", message_i18n_key="risk.warnings.slice_assets_not_held", details={"asset_ids": [99]})


@pytest.mark.asyncio
@pytest.mark.parametrize("sliced", [False, True], ids=["whole", "slice"])
@pytest.mark.parametrize("beside", [{}, {"kpi": ("historical_kpi", {})}], ids=["alone", "beside-a-kpi"])
async def test_a_portfolio_gives_the_tracks_of_its_holdings(private_db, monkeypatch, sliced, beside):
    """No weight enters a track: a warning about the value in transit that weighs as cash is not theirs, one about an asset
    asked and not held is. The returns are of prices, where the portfolio's own analytics read its TWRR."""
    first, second, benchmark = [await store_asset(private_db, name, LONG_AGO) for name in ("First", "Second", "Benchmark")]
    holdings = (first, second)

    async def two_holdings(_db, **_kwargs):
        return ScopeInputs(
            requested_asset_ids=holdings,
            weights={first: 0.5, second: 0.3},
            asset_values={first: Decimal(500), second: Decimal(300)},
            cash_weight=0.2,
            scope_value=Decimal(1000),
            portfolio_report=None,
            data_quality=DataQualityReport(),
            warnings=(IN_TRANSIT, NOT_HELD),
            broker_ids=(3,),
            composition_as_of=JUNE_30,
            slice_asset_ids=holdings if sliced else (),
        )

    monkeypatch.setattr(risk_service_module, "load_scope_inputs", two_holdings)

    results = await ask(private_db, None, {code: (code, {"comparison_asset_id": benchmark}) for code in LAYERS} | beside)

    keys = [f"asset:{asset_id}" for asset_id in holdings]
    assert {code: list(answered(results[code]).output.subjects) for code in LAYERS} == {LAYERS[0]: [*keys, f"asset:{benchmark}"], LAYERS[1]: [*keys, f"asset:{benchmark}"], LAYERS[2]: keys}
    for code in LAYERS:
        assert [warning.code for warning in results[code].warnings] == ["slice_assets_not_held"]
        assert (results[code].metadata.return_basis, results[code].metadata.scope, results[code].metadata.broker_ids) == (RiskReturnBasis.PRICE_ONLY, RiskScopeKind.PORTFOLIO, [3])
        assert (results[code].metadata.n_observations, results[code].metadata.excluded_assets) == (91, [])
        assert list(results[code].output.subjects[keys[0]].points) == INSTANTS


@pytest.mark.asyncio
async def test_clean_data_answer_ok_with_the_names_of_the_assets(private_db):
    asset_id, benchmark = await store_asset(private_db, "World shares", LONG_AGO), await store_asset(private_db, "Euro bonds", LONG_AGO)

    results = await ask(private_db, [asset_id], {code: (code, {"comparison_asset_id": benchmark}) for code in LAYERS})

    assert {code: (result.status, result.error, result.warnings) for code, result in results.items()} == dict.fromkeys(LAYERS, (OK, None, []))
    subjects = results[LAYERS[0]].output.subjects
    assert {key: (subject.label, subject.role) for key, subject in subjects.items()} == {f"asset:{asset_id}": ("World shares", "asset"), f"asset:{benchmark}": ("Euro bonds", "benchmark")}


# =============================================================================
# The portfolio's own layer (TJ-B4)
# =============================================================================
#
# THE BOOKS are those of ``test_portfolio_twrr_new_money.py``: day 0 is Monday 6 January 2025, each on a private SQLite file,
# and every asset is quoted on weekdays unless said otherwise.

PORTFOLIO = "trajectory_portfolio"
HISTORICAL_KPI = "historical_kpi"
LAST_DAY = 150
RATES = {"risk_free_annual_rate": 0.02, "target_annual_return": 0.0}
COMPARED = ("beta", "correlation", "active_return", "tracking_error", "information_ratio")

A, B, C = quoted(1), quoted(2, start=50.0), quoted(3, start=30.0)
YARDSTICK = quoted(9, first=-150)
#: «main» holds A all along, buys more of it on day 60 and sells B on day 100; «other» holds C.
TWO_BROKERS = _Book(
    [
        _deposit(0, "10000"),
        _buy(0, "A", "40", "4000"),
        _buy(8, "B", "60", "3000", name="B"),
        _deposit(0, "3000", broker="other"),
        _buy(3, "C", "80", "2400", name="C", broker="other"),
        _deposit(60, "2500"),
        _buy(60, "A", "20", "2100", name="more A"),
        _Row(T.SELL, 100, "-60", "3100", "B"),
    ],
    {"A": A, "B": B, "C": C, "Yardstick": YARDSTICK},
)


def empty_the_caches() -> None:
    for cache in (books.engine_module._portfolio_blob_cache, books.report_module._portfolio_l2_cache, books.wac_module._wac_cache):
        cache.clear()


@pytest.fixture
def own_books(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """The process caches emptied around the test: their keys are the row ids, which every private file starts from 1."""

    async def _none() -> frozenset[date]:
        return frozenset()

    monkeypatch.setattr(risk_scope_module, "ensure_market_holidays", _none)
    empty_the_caches()
    yield
    empty_the_caches()


async def ask_book(stored: _Stored, analytics: dict[str, tuple[str, dict]], first: int, last: int = LAST_DAY, *, service: RiskService | None = None, **scope) -> dict[str, RiskAnalyticResult]:
    """The portfolio of a book from day ``first`` to day ``last``: the result of each ``instance: (code, parameters)``."""
    request = RiskQueryRequest.model_validate(
        {
            "scope": {"kind": "portfolio", **scope},
            "date_range": {"start": _day(first).isoformat(), "end": _day(last).isoformat()},
            "target_currency": "EUR",
            "mode": "historical",
            "analytics": [{"instance_id": instance, "analytic_code": code, "parameters": parameters} for instance, (code, parameters) in analytics.items()],
        }
    )
    response = await (service or RiskService(stored.db)).execute(user_id=stored.user_id, request=request)
    return {item.instance_id: item for item in response.items}


def assert_is_today(track: RiskAnalyticResult, kpi: RiskAnalyticResult, comparison: RiskAnalyticResult | None, last: int = LAST_DAY) -> None:
    """The last point of the track is what the historical analytics answer (B19), on the same days."""
    point, today = answered(track).output.portfolio.points[_day(last)], answered(kpi).output
    wanted = {"x": today.volatility, "sharpe": today.sharpe, "sortino": today.sortino, "y": today.sortino * today.downside_deviation}
    if comparison is not None:
        against = answered(comparison).output
        wanted |= {name: getattr(against, name) for name in COMPARED}
    assert {name: getattr(point, name) for name in wanted} == pytest.approx(wanted, abs=PUBLISHED)
    described = ("n_observations", "calendar_days", "annualization_factor", "analyzed_range", "return_basis", "coverage")
    assert {name: getattr(track.metadata, name) for name in described} == {name: getattr(kpi.metadata, name) for name in described}


@dataclass(frozen=True)
class Today:
    book: _Book
    first: int = 30
    observations: int = 86  # the weekdays after day 30, up to day 150


def with_a_late_asset(first: int, **closes: dict[int, str]) -> _Book:
    """Beside the two brokers' assets K, brought in at its cost, 20, and first quoted on day ``first``."""
    return _Book([*TWO_BROKERS.rows, _Row(T.ADJUSTMENT, 0, "50", asset="K", unit_cost="20")], {**TWO_BROKERS.closes, "K": quoted(4, first=first, start=21.0), **closes})


def without(closes: dict[int, str], days: Iterable[int]) -> dict[int, str]:
    return {day: close for day, close in closes.items() if day not in days}


#: Weekdays on which the benchmark's market is closed and the holdings trade.
CLOSED = frozenset({37, 44, 52, 60, 72, 101})
CLOSED_YARDSTICK = without(YARDSTICK, CLOSED)

TODAY = {
    "an-asset-first-quoted-inside": Today(with_a_late_asset(72)),
    "an-asset-first-quoted-inside-and-a-benchmark-closed-on-some-weekdays": Today(with_a_late_asset(72, Yardstick=CLOSED_YARDSTICK)),
    "a-benchmark-closed-on-some-weekdays": Today(_Book(TWO_BROKERS.rows, {**TWO_BROKERS.closes, "Yardstick": CLOSED_YARDSTICK})),
    "an-asset-sold-inside": Today(TWO_BROKERS),
    "a-benchmark-quoted-at-weekends-too": Today(_Book(TWO_BROKERS.rows, {**TWO_BROKERS.closes, "Yardstick": {day: f"{80 + day / 9 + day % 5:.3f}" for day in range(-150, LAST_DAY + 1)}})),
    # Nothing before day 30: 4 100 paid that day for A, which closes elsewhere, and that day is an observation.
    "a-first-day-from-zero": Today(_Book([_deposit(30, "5000"), _buy(30, "A", "40", "4100")], {"A": A, "Yardstick": YARDSTICK}), observations=87),
    # Emptied on day 20 and filled again on Saturday 33 with C: A, sold, is still quoted that day, and C is not.
    "a-first-day-from-zero-with-only-the-sold-quoted": Today(
        _Book([_deposit(0, "5000"), _buy(0, "A", "40", "4000"), _Row(T.SELL, 20, "-40", "4100", "A"), _Row(T.WITHDRAWAL, 20, amount="-5100"), _deposit(33, "3000"), _buy(33, "C", "80", "2600", name="C")], {"A": A | dict.fromkeys(range(5, LAST_DAY, 7), "101"), "C": C, "Yardstick": YARDSTICK}),
        first=33,
        observations=84,
    ),
}


@pytest.mark.asyncio
@pytest.mark.parametrize("name", TODAY)
async def test_the_last_point_on_the_window_of_the_period_is_what_the_page_measures_today(tmp_path, own_books, name):
    case = TODAY[name]
    async with _stored(tmp_path, case.book) as stored:
        against = {"comparison_asset_id": stored.assets["Yardstick"]}
        results = await ask_book(stored, {"track": (PORTFOLIO, against | RATES), "kpi": ("historical_kpi", RATES), "comparison": ("comparison", against)}, case.first)

    assert answered(results["kpi"]).metadata.n_observations == case.observations
    assert answered(results["track"]).output.window_days == LAST_DAY - case.first + 1
    assert_is_today(results["track"], results["kpi"], results["comparison"])


@pytest.mark.asyncio
async def test_a_window_longer_than_the_period_reads_what_was_held_before_it(tmp_path, own_books):
    """The bar starts on day 121 and the window has 100 days: B, sold on day 100, and M, quoted once a month, are read from
    day 51 as when the period starts there."""
    book = _Book([*TWO_BROKERS.rows, _Row(T.ADJUSTMENT, 0, "10", asset="M", unit_cost="90")], {**TWO_BROKERS.closes, "M": {day: str(90 + day // 7) for day in (2, 30, 58, 86, 114, 142)}})
    async with _stored(tmp_path, book) as stored:
        against = {"comparison_asset_id": stored.assets["Yardstick"]}
        track = (await ask_book(stored, {"track": (PORTFOLIO, against | RATES | {"window_days": 100})}, 121))["track"]
        today = await ask_book(stored, {"kpi": ("historical_kpi", RATES), "comparison": ("comparison", against)}, 51)

    assert list(track.output.portfolio.points)[0] == _day(121)
    assert_is_today(track, today["kpi"], today["comparison"])


@pytest.mark.asyncio
@pytest.mark.parametrize("perimeter", ["whole", "broker", "slice"])
async def test_the_portfolio_layer_answers_for_the_whole_a_broker_and_a_slice(tmp_path, own_books, perimeter):
    """The slice picks C, and B sold since: B's share of the past is in ``sold_weights``, never lost. Beside the weekdays A is
    quoted on Saturdays and B on Sundays: each counts where it is held, and while it is."""
    closes = TWO_BROKERS.closes | {"A": A | dict.fromkeys(range(5, LAST_DAY, 7), "101"), "B": B | dict.fromkeys(range(6, LAST_DAY, 7), "51")}
    async with _stored(tmp_path, _Book(TWO_BROKERS.rows, closes)) as stored:
        a, b, c, main = (*(stored.assets[name] for name in "ABC"), stored.brokers["main"])
        scope, slice_ids, brokers, subjects, born = {
            "whole": ({}, None, None, {a: "A", c: "C"}, 0),
            "broker": ({"broker_ids": [main]}, None, [main], {a: "A"}, 0),
            "slice": ({"asset_ids": [b, c]}, [b, c], None, {c: "C"}, 3),
        }[perimeter]
        result = answered((await ask_book(stored, {"track": (PORTFOLIO, {})}, 60, **scope))["track"])
        run = await PortfolioCalculationEngine(stored.db).calculate(user_id=stored.user_id, broker_ids=brokers, date_to=_day(LAST_DAY), target_currency="EUR", include_positions=True)

    output = result.output
    assert output.window_days == 91
    for instant, point in output.portfolio.points.items():
        series = perimeter_returns(run, slice_asset_ids=slice_ids, date_from=instant - timedelta(days=90), date_to=instant)
        assert point.window_return == pytest.approx(float(series[-1].cumulative), abs=PUBLISHED), instant
    # A window of 91 days is full 90 days after the first purchase: of A on day 0, of C on day 3.
    full = [day for day in output.instants if day >= _day(born + 90)]
    assert (output.portfolio.first_day, list(output.portfolio.points)) == (_day(born), full)
    assert absences(output.portfolio) == [("no_full_window", _day(60), output.instants[-len(full) - 1])]
    assert {key: subject.label.split()[0] for key, subject in output.subjects.items()} == {f"asset:{asset_id}": name for asset_id, name in subjects.items()}
    for day in output.instants:
        weights = sum(subject.weights[day] for subject in output.subjects.values())
        assert weights + output.cash_weights[day] + output.sold_weights[day] == pytest.approx(1, abs=3e-6), day
        assert (output.sold_weights[day] > 0.1) == (day < _day(100)), day
        assert (output.cash_weights[day] == 0) == (perimeter == "slice"), day
    # The last window runs from day 60 to day 150
    observed = [day for day in range(61, LAST_DAY + 1) if day % 7 < 5 or (day % 7 == 6 and day < 100) or (day % 7 == 5 and perimeter != "slice")]
    assert (result.metadata.n_observations, result.metadata.return_basis, result.metadata.scope) == (len(observed), RiskReturnBasis.TWRR, RiskScopeKind.PORTFOLIO)


@pytest.fixture
def portfolio_reads(monkeypatch: pytest.MonkeyPatch) -> Counter[str]:
    """How many times the engine replays the book, and how many the history of what was held is loaded."""
    reads: Counter[str] = Counter()
    replay, load = DailyStateBuilder.build, risk_scope_module.load_held_history

    def counted_replay(self, *args, **kwargs):
        reads["replays"] += 1
        return replay(self, *args, **kwargs)

    async def counted_load(*args, **kwargs):
        reads["histories"] += 1
        return await load(*args, **kwargs)

    monkeypatch.setattr(DailyStateBuilder, "build", counted_replay)
    for name in ("scope", "portfolio_track"):
        monkeypatch.setattr(importlib.import_module(f"backend.app.services.risk.{name}"), "load_held_history", counted_load, raising=False)
    return reads


NOT_THE_CLOCK = {"metadata": {"computed_at"}}


@pytest.mark.asyncio
async def test_four_layers_share_one_preparation_and_one_engine_run(tmp_path, own_books, price_reads, portfolio_reads):
    """The page asks for the four together. The prices of the assets held at the end and of the benchmark are read once, from
    one window before the bar; the three layers of the assets answer as without the fourth, down to the last byte, and load
    no history; the head is one, also when the portfolio's layer is asked alone."""
    async with _stored(tmp_path, TWO_BROKERS) as stored:
        against = {"comparison_asset_id": stored.assets["Yardstick"]}
        layers = {code: (code, against) for code in LAYERS}
        shown = [stored.assets[name] for name in ("A", "C", "Yardstick")]

        three = await ask_book(stored, layers, 60)
        assert (portfolio_reads["histories"], portfolio_reads["replays"]) == (0, 1)
        assert price_reads == {(asset_id, _day(60 - 91)): 1 for asset_id in shown}

        for reads in (price_reads, portfolio_reads):
            reads.clear()
        empty_the_caches()
        four = await ask_book(stored, layers | {PORTFOLIO: (PORTFOLIO, against | RATES)}, 60)
        assert (portfolio_reads["histories"], portfolio_reads["replays"]) == (1, 1)
        assert {read: count for read, count in price_reads.items() if read[0] in shown} == {(asset_id, _day(60 - 91)): 1 for asset_id in shown}

        alone = (await ask_book(stored, {PORTFOLIO: (PORTFOLIO, against | RATES)}, 60))[PORTFOLIO]

    for code in LAYERS:
        assert answered(four[code]).model_dump_json(exclude=NOT_THE_CLOCK) == three[code].model_dump_json(exclude=NOT_THE_CLOCK)
    assert answered(four[PORTFOLIO]).model_dump_json(exclude=NOT_THE_CLOCK) == answered(alone).model_dump_json(exclude=NOT_THE_CLOCK)
    assert len({(output.window_days, output.step_weeks, output.calendar_id, tuple(output.instants)) for output in (result.output for result in four.values())}) == 1


@pytest.mark.asyncio
async def test_a_question_reads_the_rights_and_the_movements_once(tmp_path, own_books):
    """EX-P7d (release 1.5): the scope's report, the past of the holdings, the portfolio's own track (its run and what it held)
    and its yearly returns (the same two) share the reads of the question."""
    counted: Counter[str] = Counter()

    def one(_connection, _cursor, statement, _parameters, _context, _many) -> None:
        text = " ".join(statement.split())
        if "FROM broker_user_access" in text and "share_percentage" in text:
            counted["rights"] += 1
        elif "FROM transactions" in text and "transactions.updated_at" in text and "transactions.asset_id IN" not in text:
            counted["movements"] += 1

    async with _stored(tmp_path, TWO_BROKERS) as stored:
        event.listen(stored.db.bind.sync_engine, "before_cursor_execute", one)
        answers = await ask_book(stored, {"historical_kpi": ("historical_kpi", {}), PORTFOLIO: (PORTFOLIO, RATES), "yearly_returns": ("yearly_returns", {})}, 60)
    assert all(answered(result).output is not None for result in answers.values())
    assert dict(counted) == {"rights": 1, "movements": 1}


@pytest.mark.asyncio
async def test_a_service_kept_across_a_right_taken_away_sees_it(tmp_path, own_books):
    """The reads end with the question: the next one, on the same service, no longer counts the broker."""
    asked = {PORTFOLIO: (PORTFOLIO, RATES)}
    async with _stored(tmp_path, TWO_BROKERS) as stored:
        service = RiskService(stored.db)
        before = answered((await ask_book(stored, asked, 60, service=service))[PORTFOLIO])
        await stored.db.execute(delete(BrokerUserAccess).where(BrokerUserAccess.user_id == stored.user_id, BrokerUserAccess.broker_id == stored.brokers["other"]))
        after = answered((await ask_book(stored, asked, 60, service=service))[PORTFOLIO])
        alone = answered((await ask_book(stored, asked, 60))[PORTFOLIO])
    assert after.model_dump_json(exclude=NOT_THE_CLOCK) == alone.model_dump_json(exclude=NOT_THE_CLOCK)
    assert after.output != before.output


@pytest.mark.asyncio
async def test_a_weekend_benchmark_moves_the_calendar_of_the_assets_and_not_the_portfolio(tmp_path, own_books, portfolio_reads):
    """The benchmark changes which days the assets are measured on. The portfolio is read once for both."""
    book = _Book(TWO_BROKERS.rows, {**TWO_BROKERS.closes, "Weekends": {day: str(70 + day % 6) for day in range(-150, LAST_DAY + 1)}})
    async with _stored(tmp_path, book) as stored:
        results = await ask_book(stored, {name: (PORTFOLIO, {"comparison_asset_id": stored.assets[name]}) for name in ("Yardstick", "Weekends")}, 60)

    assert portfolio_reads["histories"] == 1
    plain, weekends = (answered(results[name]) for name in ("Yardstick", "Weekends"))
    assert plain.output.calendar_id != weekends.output.calendar_id
    points = [{day: point.model_dump(exclude=set(COMPARED)) for day, point in result.output.portfolio.points.items()} for result in (plain, weekends)]
    assert points[0] == points[1] and points[0]
    assert plain.metadata.n_observations == weekends.metadata.n_observations
    assert all(point.beta is not None for result in (plain, weekends) for point in result.output.portfolio.points.values())


@pytest.mark.asyncio
async def test_an_emptied_portfolio_is_answered_with_its_past(tmp_path, own_books):
    """Everything sold and withdrawn on day 120, a Tuesday: no subject at the end, and the points of before."""
    book = _Book([_deposit(0, "5000"), _buy(0, "A", "40", "4000"), _Row(T.SELL, 120, "-40", "4200", "A"), _Row(T.WITHDRAWAL, 120, amount="-5200")], {"A": A})
    async with _stored(tmp_path, book) as stored:
        result = answered((await ask_book(stored, {"track": (PORTFOLIO, {"window_days": 91})}, 95))["track"])

    output = result.output
    before = [day for day in output.instants if day < _day(120)]
    assert (result.status, output.subjects, list(output.portfolio.points)) == (OK, {}, before)
    assert absences(output.portfolio) == [("no_value", output.instants[len(before)], _day(LAST_DAY))]
    for day in output.instants:
        if day in before:
            assert output.sold_weights[day] + output.cash_weights[day] == pytest.approx(1, abs=2e-6) and output.sold_weights[day] > 0.5
        else:
            assert (output.sold_weights[day], output.cash_weights[day]) == (None, None)


@pytest.mark.asyncio
async def test_a_day_that_lost_everything_refuses_the_period_and_not_the_other_windows(tmp_path, own_books):
    """On Wednesday 100 a fee of 6 000 EUR takes more than the portfolio is worth, and 8 000 arrive the day after. The KPIs of
    the period, days 92 to 230, are refused: its series is lost. The layer answers, window by window."""
    last = 230
    book = _Book([_deposit(0, "5000"), _buy(0, "A", "40", "4000"), _Row(T.FEE, 100, amount="-6000"), _deposit(101, "8000")], {"A": quoted(1, last=last)})
    async with _stored(tmp_path, book) as stored:
        results = await ask_book(stored, {"kpi": ("historical_kpi", RATES), "track": (PORTFOLIO, RATES | {"window_days": 91})}, 92, last)
        # The 91 days of the last window, asked as a period: the loss is behind them.
        after = (await ask_book(stored, {"kpi": ("historical_kpi", RATES)}, last - 90, last))["kpi"]
        asset_id = stored.assets["A"]

    assert (results["kpi"].status, results["kpi"].error.code) == (UNAVAILABLE, RiskErrorCode.UNDEFINED_METRIC), "premise: the period is lost"
    track = answered(results["track"])
    output = track.output
    lost = [day for day in output.instants if _day(100) <= day < _day(190)]
    assert (track.status, output.instants[:3], lost[0]) == (OK, [_day(92), _day(95), _day(102)], _day(102))
    assert list(output.portfolio.points) == [day for day in output.instants if day not in lost]
    assert absences(output.portfolio) == [("total_loss", lost[0], lost[-1])]
    assert_is_today(track, after, None, last)
    for day in output.instants:
        weight, cash = output.subjects[f"asset:{asset_id}"].weights[day], output.cash_weights[day]
        assert weight > 0.4 and cash > 0.1 and weight + cash == pytest.approx(1, abs=2e-6), day


def in_debt(closes: dict[int, str], first: int, last: int) -> dict[int, str]:
    """A at 40 on the weekdays of a stretch: 20 of them, bought for 2 000 with 1 000 paid in, are worth less than the debt."""
    return closes | {day: "40" for day in closes if first <= day <= last}


BOUGHT_ON_CREDIT = (_deposit(0, "1000"), _buy(0, "A", "20", "2000"))


async def ask_a_debt(tmp_path: Path, book: _Book, last: int) -> tuple[RiskAnalyticResult, RiskAnalyticResult]:
    """The KPIs of the period from day 0 to ``last``, and the portfolio's layer on that window; it has no last point."""
    async with _stored(tmp_path, book) as stored:
        results = await ask_book(stored, {"kpi": (HISTORICAL_KPI, RATES), "track": (PORTFOLIO, RATES)}, 0, last)
    track = answered(results["track"])
    assert track.output.window_days == last + 1
    assert _day(last) not in track.output.portfolio.points
    assert track.output.portfolio.absent[-1].last == _day(last)
    return results["kpi"], track


@pytest.mark.asyncio
async def test_a_portfolio_in_debt_on_its_first_day_may_have_no_last_point_where_the_kpis_have_a_figure(tmp_path, own_books):
    """DECLARED LIMIT, pinned. In debt from Monday 0 to Friday 11: the first day it is worth something is after the one its window
    opens on. On the same days the KPIs of the period answer, and the last instant has no point, only the reason."""
    kpi, track = await ask_a_debt(tmp_path, _Book(BOUGHT_ON_CREDIT, {"A": in_debt(A, 0, 11)}), 100)

    assert answered(kpi).output.volatility > 0, "premise: today's measure of the period is a number"
    assert track.output.portfolio.absent[-1].reason == "no_full_window"


@pytest.mark.asyncio
async def test_a_debt_filled_again_on_the_last_weekend_is_a_total_loss_for_the_kpis_and_for_the_last_point(tmp_path, own_books):
    """In debt from Tuesday 92, filled again on Saturday 96, a day without quotes; the period ends on the Sunday. The value last
    moved on that Saturday, after the last quote: the KPIs read it, find that everything was lost, and answer as the layer does."""
    book = _Book([*BOUGHT_ON_CREDIT, _deposit(96, "6000")], {"A": in_debt(A, 92, 97)})
    assert _day(96).weekday() == 5 and 96 not in A and 97 not in A, "premise: nothing is quoted on that weekend"

    kpi, track = await ask_a_debt(tmp_path, book, 97)

    assert (kpi.status, kpi.error.code) == (UNAVAILABLE, RiskErrorCode.UNDEFINED_METRIC)
    assert track.output.portfolio.absent[-1].reason == "total_loss"


@pytest.mark.asyncio
async def test_a_held_asset_never_priced_costs_the_portfolio_nothing(tmp_path, own_books):
    """A loan at its cost has a name and a weight, and is excluded by the layers of the assets alone; a benchmark never priced
    is excluded by the portfolio's layer too, whose comparison is null."""
    book = _Book([*TWO_BROKERS.rows, _buy(20, "Loan", "1", "1500", name="loan")], {**TWO_BROKERS.closes, "Never": {}})
    async with _stored(tmp_path, book) as stored:
        loan, never = stored.assets["Loan"], stored.assets["Never"]
        results = await ask_book(stored, {"positions": (LAYERS[0], {}), "track": (PORTFOLIO, {}), "against-never": (PORTFOLIO, {"comparison_asset_id": never})}, 95)

    assert [item.asset_id for item in answered(results["positions"]).metadata.excluded_assets] == [loan]
    track, against = answered(results["track"]), answered(results["against-never"])
    assert (track.status, track.metadata.excluded_assets, [item.asset_id for item in against.metadata.excluded_assets]) == (OK, [], [never])
    subject = track.output.subjects[f"asset:{loan}"]
    assert (subject.label.split()[0], list(subject.weights), subject.unvalued) == ("Loan", track.output.instants, [])
    assert all(0.05 < weight < 0.2 for weight in subject.weights.values())
    assert list(against.output.portfolio.points) == track.output.instants
    assert {getattr(point, name) for point in against.output.portfolio.points.values() for name in COMPARED} == {None}


@pytest.mark.asyncio
async def test_the_value_in_transit_is_said_by_the_layer_that_counts_it(tmp_path, own_books):
    """10 of A leave «main» on day 148 and are still on their way at the end: they weigh with the cash."""
    transfer = [_Row(T.TRANSFER, 148, "-10", asset="A", name="leaves", unit_cost="100"), _Row(T.TRANSFER, 155, "10", asset="A", broker="other", pair="leaves", unit_cost="100")]
    async with _stored(tmp_path, _Book([*TWO_BROKERS.rows, *transfer], TWO_BROKERS.closes)) as stored:
        results = await ask_book(stored, {"positions": (LAYERS[0], {}), "track": (PORTFOLIO, {})}, 95)

    codes = {instance: [warning.code for warning in answered(result).warnings] for instance, result in results.items()}
    assert codes == {"positions": [], "track": ["zero_risk_residual_includes_in_transit"]}


@pytest.mark.asyncio
async def test_a_scope_that_is_not_a_portfolio_has_no_layer_of_its_own(private_db):
    asset_id = await store_asset(private_db, "Asset", LONG_AGO)

    results = await ask(private_db, [asset_id], {"positions": (LAYERS[0], {}), "track": (PORTFOLIO, {})})

    assert answered(results["positions"]).status == OK
    assert (results["track"].status, results["track"].error.code) == (UNAVAILABLE, RiskErrorCode.INCOMPATIBLE_SCOPE)


# =============================================================================
# A slice: the assets its series is made of (TJ-B4, second half)
# =============================================================================

#: The period starts on day 120 and the first window of 91 days on day 30. A is held all along. B is sold on day 100, before
#: the period; EDGE on day 30, the first day read; GONE on day 20, before it. NEVER is never held.
SOLD_ONE_BY_ONE = _Book(
    [*TWO_BROKERS.rows, *(_buy(0, name, "10", "1000", name=name) for name in ("EDGE", "GONE")), _Row(T.SELL, 30, "-10", "1010", "EDGE"), _Row(T.SELL, 20, "-10", "990", "GONE")],
    {**TWO_BROKERS.closes, "EDGE": quoted(5), "GONE": quoted(6), "NEVER": quoted(7)},
)


def not_held(result: RiskAnalyticResult) -> list[list[int]]:
    """The assets each ``slice_assets_not_held`` warning names."""
    return [warning.details["asset_ids"] for warning in answered(result).warnings if warning.code == "slice_assets_not_held"]


def of_assets(result: RiskAnalyticResult) -> tuple[list[int] | None, str]:
    """The assets a result says it is about, and the end of its reference."""
    return result.metadata.sliced_asset_ids, result.metadata.scope_reference.partition("/assets:")[2]


@pytest.mark.asyncio
async def test_a_slice_names_the_assets_its_windows_held(tmp_path, own_books):
    """The portfolio's layer speaks of every picked asset held on some day from the start of its first window; the KPIs of the
    period, of those held in the period; the three layers of the assets, of those held at the end."""
    async with _stored(tmp_path, SOLD_ONE_BY_ONE) as stored:
        a, b, edge, gone, never = (stored.assets[name] for name in ("A", "B", "EDGE", "GONE", "NEVER"))
        analytics = {code: (code, {"window_days": 91, "comparison_asset_id": stored.assets["Yardstick"]}) for code in (*LAYERS, PORTFOLIO)} | {HISTORICAL_KPI: (HISTORICAL_KPI, {})}
        results = await ask_book(stored, analytics, 120, asset_ids=[never, gone, edge, b, a])
        broker = stored.brokers["main"], stored.brokers["other"]

    assert (of_assets(results[HISTORICAL_KPI])[0], not_held(results[HISTORICAL_KPI])) == ([a], [sorted((b, edge, gone, never))]), "premise: the period held A alone"
    held = sorted((a, b, edge))
    assert of_assets(results[PORTFOLIO]) == (held, ",".join(map(str, held)))
    assert results[PORTFOLIO].metadata.scope_reference.startswith("portfolio:" + ",".join(map(str, sorted(broker))))
    assert [sorted(ids) for ids in not_held(results[PORTFOLIO])] == [sorted((gone, never))]
    for layer in LAYERS:
        assert (of_assets(results[layer]), [sorted(ids) for ids in not_held(results[layer])]) == (([a], str(a)), [sorted((b, edge, gone, never))]), layer


@pytest.mark.asyncio
async def test_a_slice_held_in_its_windows_has_nothing_to_say_about_the_assets_sold_since(tmp_path, own_books):
    """B, sold before the period, is in the series: nothing is left out, and the answer is whole. The layers of the assets do
    leave it out."""
    async with _stored(tmp_path, SOLD_ONE_BY_ONE) as stored:
        a, b = stored.assets["A"], stored.assets["B"]
        results = await ask_book(stored, {code: (code, {"window_days": 91}) for code in (LAYERS[0], PORTFOLIO)}, 120, asset_ids=[a, b])

    track = answered(results[PORTFOLIO])
    assert (track.status, track.warnings, of_assets(track)[0]) == (OK, [], [a, b])
    assert (results[LAYERS[0]].status, not_held(results[LAYERS[0]])) == (PARTIAL, [[b]])


@pytest.mark.asyncio
@pytest.mark.parametrize("perimeter", ["whole", "broker"])
async def test_without_a_slice_the_layer_names_no_asset(tmp_path, own_books, perimeter):
    async with _stored(tmp_path, SOLD_ONE_BY_ONE) as stored:
        brokers = [stored.brokers["main"]] if perimeter == "broker" else sorted(stored.brokers.values())
        results = await ask_book(stored, {code: (code, {"window_days": 91}) for code in (LAYERS[0], PORTFOLIO)}, 120, **({"broker_ids": brokers} if perimeter == "broker" else {}))

    for result in results.values():
        assert (answered(result).metadata.sliced_asset_ids, result.metadata.scope_reference, result.warnings) == (None, "portfolio:" + ",".join(map(str, brokers)), [])


def compared_with(point, kpi: RiskAnalyticResult, comparison: RiskAnalyticResult) -> None:
    """A point against the KPIs and the comparison asked for the days its window covers."""
    today, against = answered(kpi).output, answered(comparison).output
    wanted = {"x": today.volatility, "sharpe": today.sharpe, "sortino": today.sortino, "y": today.sortino * today.downside_deviation} | {name: getattr(against, name) for name in COMPARED}
    assert {name: getattr(point, name) for name in wanted} == pytest.approx(wanted, abs=PUBLISHED)


@pytest.mark.asyncio
async def test_the_points_of_a_slice_are_what_its_own_series_gives_today(tmp_path, own_books):
    """A and B, sold on day 100. On the window of the period the last point is the KPIs and the comparison of the same request;
    on windows of 91 days each point is the ones asked for its own 91 days, before the sale, across it and after it."""
    async with _stored(tmp_path, SOLD_ONE_BY_ONE) as stored:
        against = {"comparison_asset_id": stored.assets["Yardstick"]}
        historical = {"kpi": (HISTORICAL_KPI, RATES), "comparison": ("comparison", against)}
        picked = [stored.assets["A"], stored.assets["B"]]
        period = await ask_book(stored, {"track": (PORTFOLIO, against | RATES)} | historical, 30, asset_ids=picked)
        track = answered((await ask_book(stored, {"track": (PORTFOLIO, against | RATES | {"window_days": 91})}, 95, asset_ids=picked))["track"])
        points = track.output.portfolio.points
        asked = [95, 109, 130, LAST_DAY]
        assert {_day(day) for day in asked} <= set(points)
        windows = {day: await ask_book(stored, historical, day - 90, day, asset_ids=picked) for day in asked}

    assert answered(period["kpi"]).metadata.sliced_asset_ids == picked, "premise: the KPIs read the asset sold since"
    assert_is_today(period["track"], period["kpi"], period["comparison"])
    assert of_assets(period["track"]) == of_assets(period["kpi"])
    for day, results in windows.items():
        compared_with(points[_day(day)], results["kpi"], results["comparison"])


# =============================================================================
# The comparison of a portfolio, from the beginning of the period (TJ-B5)
# =============================================================================
#
# An asset first quoted inside the period starts the joint calendar of the assets late, and not the portfolio's own history:
# the benchmark is read from the beginning beside it, while the holdings stay on the days on which every asset has a price.

HELD_AT_THE_END = ("A", "C", "K")


def weekdays_in(days: Iterable[int]) -> list[int]:
    return [day for day in days if day % 7 < 5]


def day_with_weekdays_after(count: int) -> int:
    """The weekday followed by ``count`` more, up to the last day."""
    return next(day for day in range(LAST_DAY, 0, -1) if day % 7 < 5 and len(weekdays_in(range(day + 1, LAST_DAY + 1))) == count)


def against_the_yardstick(closes: Mapping[str, Mapping[int, str]], names: Sequence[str], first: int) -> dict[str, tuple[float, float]]:
    """Beta and correlation of each asset with the Yardstick from day ``first`` on, from the closes alone: one return per weekday,
    a closed market at its last close."""

    def returns(name: str) -> list[float]:
        values = [float(closes[name][max(quote for quote in closes[name] if quote <= day)]) for day in weekdays_in(range(first, LAST_DAY + 1))]
        return [after / before - 1 for before, after in pairwise(values)]

    benchmark = returns("Yardstick")
    return {name: (statistics.covariance(returns(name), benchmark) / statistics.variance(benchmark), statistics.correlation(returns(name), benchmark)) for name in names}


def holdings_of(stored: _Stored, comparison: RiskAnalyticResult) -> dict[str, tuple[float, float]]:
    names = {asset_id: name for name, asset_id in stored.assets.items()}
    return {names[item.asset_id]: (item.beta, item.correlation) for item in answered(comparison).output.items}


async def compare(stored: _Stored, benchmark: str = "Yardstick", *, scope: dict[str, object] | None = None, mode: str = "historical", first: int = 30) -> dict[str, RiskAnalyticResult]:
    """The comparison and the figures it stands beside; the portfolio on its real history, unless said otherwise."""
    request = {
        "scope": scope or {"kind": "portfolio"},
        "date_range": {"start": _day(first), "end": _day(LAST_DAY)},
        "target_currency": "EUR",
        "mode": mode,
        "analytics": [{"instance_id": code, "analytic_code": code, "parameters": parameters} for code, parameters in (("comparison", {"comparison_asset_id": stored.assets[benchmark]}), (HISTORICAL_KPI, {}))],
    }
    if mode == "current_composition":
        request["composition_policy"] = "current_buy_and_hold"
    response = await RiskService(stored.db).execute(user_id=stored.user_id, request=RiskQueryRequest.model_validate(request))
    return {item.instance_id: item for item in response.items}


def assert_same_days(comparison: RiskAnalyticResult, kpi: RiskAnalyticResult) -> None:
    """The box of the comparison says the days the KPIs are measured on."""
    box, days = answered(comparison).output, answered(kpi).metadata
    end = days.analyzed_range.end
    assert (box.period_start, box.period_end, box.observations) == (end - timedelta(days=days.calendar_days), end, days.n_observations)


@pytest.mark.asyncio
@pytest.mark.parametrize("yardstick", [YARDSTICK, CLOSED_YARDSTICK], ids=["benchmark-always-open", "benchmark-closed-on-some-weekdays"])
@pytest.mark.parametrize("first", [None, 72], ids=["full-histories", "a-late-asset"])
async def test_the_whole_is_compared_on_its_own_days_and_the_holdings_on_those_all_have_a_price(tmp_path, own_books, first, yardstick):
    book = with_a_late_asset(first, Yardstick=yardstick) if first else _Book(TWO_BROKERS.rows, {**TWO_BROKERS.closes, "Yardstick": yardstick})
    async with _stored(tmp_path, book) as stored:
        results = await compare(stored)
        holdings = holdings_of(stored, results["comparison"])

    assert_same_days(results["comparison"], results[HISTORICAL_KPI])
    assert (results["comparison"].output.period_start, results["comparison"].output.observations) == (_day(30), 86)
    # Day 29 is the day before the period: with full histories the assets are measured from there.
    wanted = against_the_yardstick(book.closes, HELD_AT_THE_END if first else HELD_AT_THE_END[:2], first or 29)
    assert set(holdings) == set(wanted)
    for name, figures in wanted.items():
        assert holdings[name] == pytest.approx(figures, rel=1e-9), name


@pytest.mark.asyncio
@pytest.mark.parametrize(("shared", "measured"), [(5, False), (19, False), (20, True)])
async def test_an_asset_first_priced_near_the_end_silences_the_holdings_and_not_the_whole(tmp_path, own_books, shared, measured):
    """K leaves ``shared`` returns on the days on which every asset has a price: under 20 no holding is measured, the late one or
    the others, as the whole would not be. The whole has the period."""
    first = day_with_weekdays_after(shared)
    book = with_a_late_asset(first)
    async with _stored(tmp_path, book) as stored:
        results = await compare(stored)
        holdings = holdings_of(stored, results["comparison"])

    assert_same_days(results["comparison"], results[HISTORICAL_KPI])
    assert results["comparison"].output.observations == 86
    assert holdings == ({name: pytest.approx(figures, rel=1e-9) for name, figures in against_the_yardstick(book.closes, HELD_AT_THE_END, first).items()} if measured else {})


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("book", "benchmark", "first"),
    [(_Book(TWO_BROKERS.rows, {**TWO_BROKERS.closes, "Yardstick": quoted(9, first=60)}), "Yardstick", 60), (with_a_late_asset(72), "K", 72), (with_a_late_asset(72, Yardstick=quoted(9, first=60)), "Yardstick", 60)],
    ids=["the-benchmark-alone", "the-late-asset-is-the-benchmark", "the-benchmark-and-later-an-asset"],
)
async def test_a_benchmark_first_quoted_inside_starts_the_comparison(tmp_path, own_books, book, benchmark, first):
    """Nothing is made up before its first price: the comparison is the one of a period that starts there."""
    async with _stored(tmp_path, book) as stored:
        period, from_there = [answered((await compare(stored, benchmark, first=start))["comparison"]).output for start in (30, first)]

    assert (period.period_start, period.observations) == (_day(first), len(weekdays_in(range(first + 1, LAST_DAY + 1))))
    assert {name: getattr(period, name) for name in COMPARED} == pytest.approx({name: getattr(from_there, name) for name in COMPARED}, abs=PUBLISHED)


@pytest.fixture
def ranges_read(monkeypatch: pytest.MonkeyPatch) -> list[tuple[int, date, date]]:
    """Each reading of an asset's prices: the asset, the first day and the last."""
    reads: list[tuple[int, date, date]] = []
    observed_prices = PriceQueryOperations.observed_prices

    async def noted(request, session):
        reads.append((request.asset_id, request.date_range.start, request.date_range.end))
        return await observed_prices(request, session)

    monkeypatch.setattr(PriceQueryOperations, "observed_prices", staticmethod(noted))
    return reads


@pytest.mark.asyncio
@pytest.mark.parametrize("reader", ["todays-composition", "an-asset"])
async def test_who_reads_prices_alone_starts_where_every_asset_has_one(tmp_path, own_books, ranges_read, reader):
    """Today's holdings and a single asset have no history of their own to follow: they wait for K, first quoted on day 72, and the
    benchmark, read once, is asked nothing about the days before it."""
    stale_before = without(YARDSTICK, range(33, 60))
    async with _stored(tmp_path, with_a_late_asset(72, Yardstick=stale_before)) as stored:
        ranges_read.clear()
        scope, mode = {"todays-composition": (None, "current_composition"), "an-asset": ({"kind": "asset", "asset_id": stored.assets["K"]}, "historical")}[reader]
        comparison = answered((await compare(stored, scope=scope, mode=mode))["comparison"])
        read = [item for item in ranges_read if item[0] == stored.assets["Yardstick"]]

    assert (comparison.output.period_start, comparison.output.observations) == (_day(72), len(weekdays_in(range(73, LAST_DAY + 1))))
    assert (comparison.status, comparison.data_quality.carried_forward_price_points) == (OK, 0)
    assert read == [(stored.assets["Yardstick"], _day(29), _day(LAST_DAY))]


@pytest.mark.asyncio
@pytest.mark.parametrize("late", [False, True], ids=["full-histories", "a-late-asset"])
async def test_only_the_benchmark_is_read_again_and_only_up_to_the_first_common_day(tmp_path, own_books, ranges_read, late):
    """Two comparisons with one benchmark, and the KPIs: with full histories each asset is read once; with K first quoted on day 72
    the benchmark, and nobody else, is read once more, up to that day."""
    async with _stored(tmp_path, with_a_late_asset(72) if late else TWO_BROKERS) as stored:
        ranges_read.clear()
        against = {"comparison_asset_id": stored.assets["Yardstick"]}
        results = await ask_book(stored, {"one": ("comparison", against), "two": ("comparison", against | RATES), "kpi": (HISTORICAL_KPI, RATES)}, 30)

    assert [answered(result).analytic_code for result in results.values()] == ["comparison", "comparison", HISTORICAL_KPI]
    whole_period = [(stored.assets[name], _day(29), _day(LAST_DAY)) for name in ("A", "C", "Yardstick", *(["K"] if late else []))]
    again = [(stored.assets["Yardstick"], _day(29), _day(72))] if late else []
    assert sorted(ranges_read) == sorted(whole_period + again)


@pytest.mark.asyncio
@pytest.mark.parametrize("silent", [range(33, 60), range(61, 95), [*range(33, 60), *range(100, 130)]], ids=["before-the-common-days", "across-the-first-common-day", "before-and-after"])
async def test_the_days_added_to_the_benchmark_say_when_its_price_is_old(tmp_path, own_books, silent):
    """A price is old after a week. Each day valued at an old one counts once, on whichever side of day 72 it falls, and the
    result, partial, names the benchmark."""
    closes = without(YARDSTICK, silent)
    async with _stored(tmp_path, with_a_late_asset(72, Yardstick=closes)) as stored:
        results = await compare(stored)
        yardstick = stored.assets["Yardstick"]
    comparison, kpi = answered(results["comparison"]), answered(results[HISTORICAL_KPI])

    assert (kpi.status, kpi.data_quality.carried_forward_price_points) == (OK, 0), "premise: the portfolio's own prices are fresh"
    old = [day for day in weekdays_in(range(30, LAST_DAY + 1)) if day - max(quote for quote in closes if quote <= day) > 7]
    assert comparison.status == PARTIAL
    assert [(warning.code, warning.details["cause"], warning.details["asset_ids"]) for warning in comparison.warnings] == [("data_quality_degraded", "stale_prices", [yardstick])]
    assert (comparison.data_quality.carried_forward_price_points, comparison.data_quality.carried_forward_price_asset_ids) == (len(old), [yardstick])
    assert_same_days(comparison, kpi)
