"""The trajectory layers through ``RiskService.execute`` (TJ-B3): what they read before the period, and what they share.

THE BOOK. June 2024 (Saturday the 1st to Sunday the 30th, target EUR), an ASSET_SET scope, EUR assets with a close on every
day they are quoted. The instants are 1, 7, 14, 21, 28 and 30 June. A window of 91 days opens on 2 March for the first one,
so the tracks read 2 March … 30 June, 121 days; the rest of the request reads from 31 May, 31 days.

Isolation: a private SQLite file under ``tmp_path`` built by ``create_all`` (the pattern of ``test_risk_price_day_budget.py``) —
no lane database, no server, no network; the market holiday table is an empty one.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import AsyncIterator, Sequence
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from backend.app.db.base import SQLModel  # imports every model, and backend.app.db.session with its PRAGMA listener
from backend.app.db.models import Asset, AssetType, PriceHistory
from backend.app.schemas.portfolio.data_quality import DataQualityReport
from backend.app.schemas.risk.results import RiskAnalyticResult, RiskWarning
from backend.app.schemas.risk.scope import RiskQueryRequest
from backend.app.schemas.risk.vocabulary import RiskErrorCode, RiskResultStatus, RiskReturnBasis, RiskScopeKind
from backend.app.services.assets import price_query
from backend.app.services.assets.price_query import PriceQueryOperations
from backend.app.services.risk import service as risk_service_module
from backend.app.services.risk.scope import ScopeInputs
from backend.app.services.risk.service import RiskService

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
