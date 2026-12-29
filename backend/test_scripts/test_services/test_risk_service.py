"""Bulk orchestration tests for RiskService."""

from __future__ import annotations

import json
import math
import statistics
from contextlib import asynccontextmanager
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal

import pytest
from pydantic import BaseModel, ConfigDict
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from backend.app.db.base import SQLModel  # every model, for create_all
from backend.app.db.models import Asset, AssetProfileUpdate, AssetType
from backend.app.schemas.common import Currency, DateRangeModel, DateSpan
from backend.app.schemas.portfolio.data_quality import DataQualityExcludedAsset, DataQualityExclusionReason, DataQualityReport, DataQualityStatus, MissingPriceAsset, StalePriceAsset
from backend.app.schemas.portfolio.report import PortfolioReportResponse
from backend.app.schemas.portfolio.summary import PortfolioHolding, PortfolioSummary
from backend.app.schemas.risk.outputs import RiskKpiOutput, RiskSimulationBandPoint, RiskSimulationOutput
from backend.app.schemas.risk.results import RiskAnalyticResult, RiskError, RiskExcludedAsset, RiskWarning
from backend.app.schemas.risk.scope import RiskAnalyticRequest, RiskQueryRequest
from backend.app.schemas.risk.series import AssetReturnPoint, AssetReturnSeries, AssetValuationPoint, AssetValuationSeries, PreparedAssetSeries, PreparedAssetSeriesSet, RiskFreeReference
from backend.app.schemas.risk.vocabulary import (
    RiskCompositionPolicy,
    RiskErrorCode,
    RiskMode,
    RiskOutputKind,
    RiskResultStatus,
    RiskReturnBasis,
    RiskSamplingStrategy,
    RiskScopeKind,
    RiskSimulationCovarianceEstimator,
    RiskSimulationDriftEstimator,
    RiskSimulationProcess,
    RiskSimulationRegime,
    RiskValueStatus,
)
from backend.app.schemas.wac import WACMissingPairInfo
from backend.app.services.assets.profile.catalogue import normalize_value
from backend.app.services.financial_math.portfolio.perimeter_returns import PerimeterState, PerimeterStep
from backend.app.services.platform.data_quality_thresholds import REPLAY_EXCLUDED_WEIGHT_WARNING_SHARE, STALE_PRICE_THRESHOLD_DAYS
from backend.app.services.portfolio.portfolio_service import PortfolioService
from backend.app.services.risk import replay as risk_replay_module
from backend.app.services.risk import scope as risk_scope_module
from backend.app.services.risk import service as risk_service_module
from backend.app.services.risk import simulation_window as risk_simulation_window_module
from backend.app.services.risk.base import (
    RiskAnalytic,
    RiskAssetClassification,
    RiskComputation,
    RiskExecutionContext,
    RiskUnavailableError,
)
from backend.app.services.risk.data_quality import data_quality_warnings
from backend.app.services.risk.eligibility import PriceWindowFacts, first_useful_day
from backend.app.services.risk.metrics import annualized_sharpe, annualized_sortino, beta, pearson_correlation
from backend.app.services.risk.plan import TRAJECTORY_ANALYTICS
from backend.app.services.risk.registry import RiskAnalyticRegistry
from backend.app.services.risk.results import assets_excluded_warnings, build_execution_context, dedupe_warnings, observation_days, portfolio_twrr_returns, with_warning_asset_names
from backend.app.services.risk.scope import (
    CompositionError,
    RiskScopeAccessError,
    RiskScopeNotFoundError,
    ScopeInputs,
    load_scope_inputs,
    scope_reference,
)
from backend.app.services.risk.service import RiskService
from backend.app.services.risk.simulation_window import simulation_participants, simulation_window
from backend.app.services.risk_plugins.simulation.plugin import SimulationAnalytic
from backend.app.utils.date_range_limits import MAX_BULK_ITEM_DAYS
from backend.app.utils.datetime_utils import latest_range_end


class NamesDb:
    """Stands in for the session where the only query is the warning-name lookup.

    `with_warning_asset_names` reads `(Asset.id, Asset.display_name)` for the ids its warnings
    name; this answers from a dict and records the ids of every lookup, so a test can say how many
    queries were issued and for which assets.
    """

    def __init__(self, names: dict[int, str]) -> None:
        self.names = names
        self.lookups: list[list[int]] = []

    async def execute(self, statement):
        (requested,) = statement.compile().params.values()
        self.lookups.append(list(requested))
        return _Rows([(asset_id, self.names[asset_id]) for asset_id in requested if asset_id in self.names])


class _Rows:
    def __init__(self, rows: list[tuple[int, str]]) -> None:
        self._rows = rows

    def all(self) -> list[tuple[int, str]]:
        return list(self._rows)


def make_prepared_set(
    returns_by_asset: dict[int, list[float]],
    *,
    baseline: date = date(2026, 1, 1),
) -> PreparedAssetSeriesSet:
    observations = len(next(iter(returns_by_asset.values())))
    valuation_dates = [baseline + timedelta(days=index) for index in range(observations + 1)]
    prepared: list[PreparedAssetSeries] = []
    for asset_id, returns in returns_by_asset.items():
        wealth = Decimal("100")
        valuation_points = [
            AssetValuationPoint(
                valuation_date=baseline,
                effective_price_date=baseline,
                is_price_carried_forward=False,
                native_close=wealth,
                native_currency="EUR",
                target_close=wealth,
                target_currency="EUR",
            )
        ]
        return_points = []
        for previous_date, point_date, value in zip(
            valuation_dates[:-1],
            valuation_dates[1:],
            returns,
            strict=True,
        ):
            wealth *= Decimal(str(1 + value))
            valuation_points.append(
                AssetValuationPoint(
                    valuation_date=point_date,
                    effective_price_date=point_date,
                    is_price_carried_forward=False,
                    native_close=wealth,
                    native_currency="EUR",
                    target_close=wealth,
                    target_currency="EUR",
                )
            )
            return_points.append(
                AssetReturnPoint(
                    date=point_date,
                    previous_valuation_date=previous_date,
                    value=value,
                )
            )
        prepared.append(
            PreparedAssetSeries(
                valuations=AssetValuationSeries(
                    asset_id=asset_id,
                    target_currency="EUR",
                    points=valuation_points,
                ),
                returns=AssetReturnSeries(
                    asset_id=asset_id,
                    target_currency="EUR",
                    points=return_points,
                ),
            )
        )
    return PreparedAssetSeriesSet(
        requested_range=DateRangeModel(
            start=valuation_dates[1],
            end=valuation_dates[-1],
        ),
        baseline_date=baseline,
        effective_range=DateRangeModel(
            start=valuation_dates[1],
            end=valuation_dates[-1],
        ),
        target_currency="EUR",
        series=prepared,
        joint_valuation_dates=valuation_dates,
        joint_return_dates=valuation_dates[1:],
        n_observations=observations,
        calendar_days=observations,
        annualization_factor=365,
        calendar_coverage=1,
        data_quality=DataQualityReport(),
        fx_fingerprint="0" * 64,
    )


def scope_inputs(asset_ids: tuple[int, ...]) -> ScopeInputs:
    return ScopeInputs(
        requested_asset_ids=asset_ids,
        weights={},
        asset_values={},
        cash_weight=0,
        scope_value=None,
        portfolio_report=None,
        data_quality=DataQualityReport(),
        warnings=(),
    )


@pytest.mark.asyncio
async def test_bulk_query_isolates_catalog_scope_and_param_errors(monkeypatch):
    service = RiskService(db=object())
    prepared = make_prepared_set(
        {
            1: [0.01, -0.01] * 10,
            2: [-0.01, 0.01] * 10,
        }
    )
    calls = {"scope": 0, "assets": 0, "prepare": 0}

    async def fake_scope(_db, **_kwargs):
        calls["scope"] += 1
        return scope_inputs((1, 2))

    async def fake_assets(_db, _asset_ids):
        calls["assets"] += 1
        return {1, 2}

    async def fake_prepare(_db, **_kwargs):
        calls["prepare"] += 1
        return prepared

    monkeypatch.setattr(risk_service_module, "load_scope_inputs", fake_scope)
    monkeypatch.setattr(risk_service_module, "load_existing_asset_ids", fake_assets)
    monkeypatch.setattr(risk_service_module, "prepare_asset_series", fake_prepare)

    response = await service.execute(
        user_id=7,
        request=RiskQueryRequest.model_validate(
            {
                "scope": {"kind": "asset_set", "asset_ids": [1, 2]},
                "date_range": {
                    "start": "2026-01-02",
                    "end": "2026-01-21",
                },
                "target_currency": "EUR",
                "mode": "historical",
                "analytics": [
                    {
                        "instance_id": "matrix",
                        "analytic_code": "correlation",
                    },
                    {
                        "instance_id": "wrong-scope",
                        "analytic_code": "historical_kpi",
                    },
                    {
                        "instance_id": "bad-params",
                        "analytic_code": "correlation",
                        "parameters": {"min_observations": 1},
                    },
                    {
                        "instance_id": "unknown",
                        "analytic_code": "does_not_exist",
                    },
                ],
            }
        ),
    )

    assert [item.status for item in response.items] == [
        RiskResultStatus.OK,
        RiskResultStatus.UNAVAILABLE,
        RiskResultStatus.UNAVAILABLE,
        RiskResultStatus.UNAVAILABLE,
    ]
    assert response.items[0].output is not None
    assert response.items[1].error.code.value == "incompatible_scope"
    assert response.items[2].error.code.value == "invalid_parameters"
    assert response.items[3].error.code.value == "analytic_not_found"
    assert calls == {"scope": 1, "assets": 1, "prepare": 1}


class EmptyParams(BaseModel):
    model_config = ConfigDict(extra="forbid")


class GoodAnalytic(RiskAnalytic):
    analytic_code = "good_analytic"
    algorithm_version = "1.0.0"
    name_i18n_key = "risk.good.name"
    description_i18n_key = "risk.good.description"
    output_kind = RiskOutputKind.KPI
    supported_scopes = (RiskScopeKind.ASSET,)
    supported_modes = (RiskMode.HISTORICAL,)
    params_model = EmptyParams
    min_observations = 2

    def compute(self, params, context):
        return RiskComputation(
            output=RiskKpiOutput(
                volatility=0.1,
                max_drawdown=-0.2,
                max_drawdown_duration_days=3,
            ),
            method="test",
        )


class BrokenAnalytic(GoodAnalytic):
    analytic_code = "broken_analytic"

    def compute(self, params, context):
        raise RuntimeError("isolated failure")


@pytest.mark.asyncio
async def test_runtime_failure_does_not_abort_other_analytics(monkeypatch):
    service = RiskService(db=object())
    prepared = make_prepared_set({1: [0.01, -0.01] * 10})

    async def fake_scope(_db, **_kwargs):
        return scope_inputs((1,))

    async def fake_assets(_db, _asset_ids):
        return {1}

    async def fake_prepare(_db, **_kwargs):
        return prepared

    plugin_map = {
        GoodAnalytic.analytic_code: GoodAnalytic,
        BrokenAnalytic.analytic_code: BrokenAnalytic,
    }
    monkeypatch.setattr(
        RiskAnalyticRegistry,
        "get_plugin",
        classmethod(lambda cls, code: plugin_map.get(code)),
    )
    monkeypatch.setattr(risk_service_module, "load_scope_inputs", fake_scope)
    monkeypatch.setattr(risk_service_module, "load_existing_asset_ids", fake_assets)
    monkeypatch.setattr(risk_service_module, "prepare_asset_series", fake_prepare)

    response = await service.execute(
        user_id=7,
        request=RiskQueryRequest(
            scope={"kind": "asset", "asset_id": 1},
            date_range=prepared.requested_range,
            target_currency="EUR",
            mode=RiskMode.HISTORICAL,
            analytics=[
                RiskAnalyticRequest(
                    instance_id="good",
                    analytic_code=GoodAnalytic.analytic_code,
                ),
                RiskAnalyticRequest(
                    instance_id="broken",
                    analytic_code=BrokenAnalytic.analytic_code,
                ),
            ],
        ),
    )

    assert response.items[0].status == RiskResultStatus.OK
    assert response.items[1].status == RiskResultStatus.FAILED
    assert response.items[1].error.code.value == "execution_failed"


@pytest.mark.asyncio
async def test_historical_replay_uses_dedicated_period_and_proxy_series(
    monkeypatch,
):
    names_db = NamesDb({1: "Original asset", 3: "Proxy asset"})
    service = RiskService(db=names_db)
    main_prepared = PreparedAssetSeriesSet(
        requested_range=DateRangeModel(
            start=date(2026, 1, 2),
            end=date(2026, 1, 21),
        ),
        target_currency="EUR",
        data_quality=DataQualityReport(),
        fx_fingerprint="0" * 64,
    )
    replay_prepared = make_prepared_set(
        {3: [0.1] + [0.0] * 19},
        baseline=date(2020, 2, 1),
    )
    prepare_calls = []

    async def fake_scope(_db, **_kwargs):
        return ScopeInputs(
            requested_asset_ids=(1,),
            weights={1: 1.0},
            asset_values={1: Decimal("100")},
            cash_weight=0.0,
            scope_value=Decimal("100"),
            portfolio_report=None,
            data_quality=DataQualityReport(),
            warnings=(),
            broker_ids=(3,),
            composition_as_of=date(2026, 1, 21),
        )

    async def fake_assets(_db, asset_ids):
        assert asset_ids == {1, 3}
        return {1, 3}

    async def fake_prepare(_db, **kwargs):
        prepare_calls.append(kwargs)
        if kwargs["date_range"].start.year == 2020:
            return replay_prepared
        return main_prepared

    coverage_probes = []

    async def fake_window_facts(session, **kwargs):
        # The automatic exclusion reads each asset's own quotes over the replay window. A proxied
        # asset replays through its proxy, which the user chose explicitly: it is never probed.
        assert session is names_db
        coverage_probes.append(kwargs)
        return {}

    # The holiday table the request awaits once: Presidents' Day 2020, inside the replay window.
    served_holidays = frozenset({date(2020, 2, 17)})

    async def serve_holidays() -> frozenset[date]:
        return served_holidays

    monkeypatch.setattr(risk_service_module, "load_scope_inputs", fake_scope)
    monkeypatch.setattr(risk_service_module, "load_existing_asset_ids", fake_assets)
    # The service prepares the analysis period and the replay its own window: one fake records both.
    monkeypatch.setattr(risk_service_module, "prepare_asset_series", fake_prepare)
    monkeypatch.setattr(risk_replay_module, "prepare_asset_series", fake_prepare)
    monkeypatch.setattr(risk_replay_module, "load_price_window_facts", fake_window_facts)
    monkeypatch.setattr(risk_service_module, "ensure_market_holidays", serve_holidays)

    response = await service.execute(
        user_id=7,
        request=RiskQueryRequest.model_validate(
            {
                "scope": {"kind": "portfolio", "broker_ids": [3]},
                "date_range": {
                    "start": "2026-01-02",
                    "end": "2026-01-21",
                },
                "target_currency": "EUR",
                "mode": "current_composition",
                "composition_policy": "current_buy_and_hold",
                "analytics": [
                    {
                        "instance_id": "replay",
                        "analytic_code": "stress",
                        "parameters": {
                            "method": "historical_replay",
                            "replay_range": {
                                "start": "2020-02-02",
                                "end": "2020-02-21",
                            },
                            "proxy_assets": [
                                {
                                    "asset_id": 1,
                                    "proxy_asset_id": 3,
                                }
                            ],
                        },
                    }
                ],
            }
        ),
    )

    result = response.items[0]
    assert result.status == RiskResultStatus.PARTIAL
    assert result.output.portfolio_return == pytest.approx(0.1)
    assert result.output.impacts[0].asset_id == 1
    assert result.output.impacts[0].return_source_asset_id == 3
    assert result.metadata.composition_as_of == date(2026, 1, 21)
    assert result.metadata.analyzed_range == replay_prepared.effective_range
    assert result.metadata.historical_replay_audit.proxy_count == 1
    assert [call["asset_ids"] for call in prepare_calls] == [(1,), (3,)]
    assert [call["date_range"].start.year for call in prepare_calls] == [
        2026,
        2020,
    ]
    # The coverage probe runs over the replay window, not the analysis period, with the request's
    # holiday table, and leaves the proxied asset out; nothing is excluded automatically.
    assert coverage_probes == [
        {
            "asset_ids": [],
            "window_start": date(2020, 2, 2),
            "window_end": date(2020, 2, 21),
            "target_currency": "EUR",
            "market_holidays": served_holidays,
        }
    ]
    assert result.metadata.historical_replay_audit.excluded_assets == []
    # The proxy warning names the asset it stands in for, from one lookup for the whole response.
    (proxy_warning,) = [warning for warning in result.warnings if warning.code == "historical_replay_proxies_used"]
    assert proxy_warning.message_i18n_key == "risk.warnings.historical_replay_proxies_used"
    assert proxy_warning.message_params == {"names": "Original asset", "count": 1}
    assert names_db.lookups == [[1]]


@pytest.mark.asyncio
async def test_historical_replay_rejects_missing_proxy_explicitly(monkeypatch):
    service = RiskService(db=object())
    prepared = make_prepared_set({1: [0.0] * 20})
    prepare_calls = 0

    async def fake_scope(_db, **_kwargs):
        return scope_inputs((1,))

    async def fake_assets(_db, _asset_ids):
        return {1}

    async def fake_prepare(_db, **_kwargs):
        nonlocal prepare_calls
        prepare_calls += 1
        return prepared

    monkeypatch.setattr(risk_service_module, "load_scope_inputs", fake_scope)
    monkeypatch.setattr(risk_service_module, "load_existing_asset_ids", fake_assets)
    # Counted wherever a series is prepared: the service's analysis period and the replay's window.
    monkeypatch.setattr(risk_service_module, "prepare_asset_series", fake_prepare)
    monkeypatch.setattr(risk_replay_module, "prepare_asset_series", fake_prepare)

    response = await service.execute(
        user_id=7,
        request=RiskQueryRequest.model_validate(
            {
                "scope": {"kind": "asset", "asset_id": 1},
                "date_range": {
                    "start": "2026-01-02",
                    "end": "2026-01-21",
                },
                "target_currency": "EUR",
                "mode": "current_composition",
                "composition_policy": "current_buy_and_hold",
                "analytics": [
                    {
                        "instance_id": "replay",
                        "analytic_code": "stress",
                        "parameters": {
                            "method": "historical_replay",
                            "replay_range": {
                                "start": "2020-02-02",
                                "end": "2020-02-21",
                            },
                            "proxy_assets": [
                                {
                                    "asset_id": 1,
                                    "proxy_asset_id": 99,
                                }
                            ],
                        },
                    }
                ],
            }
        ),
    )

    result = response.items[0]
    assert result.status == RiskResultStatus.UNAVAILABLE
    assert result.error.code.value == "invalid_parameters"
    assert result.error.details == {"proxy_asset_ids": [99]}
    assert prepare_calls == 1


@pytest.mark.asyncio
async def test_hypothetical_stress_uses_classification_context_without_partial_status(
    monkeypatch,
):
    names_db = NamesDb({1: "Unclassified asset"})
    service = RiskService(db=names_db)
    prepared = make_prepared_set({1: [0.0] * 20})

    async def fake_scope(_db, **_kwargs):
        return scope_inputs((1,))

    async def fake_assets(_db, _asset_ids):
        return {1}

    async def fake_prepare(_db, **_kwargs):
        return prepared

    analysis_days: list[date] = []

    async def fake_classifications(_db, _asset_ids, day):
        analysis_days.append(day)
        return {
            1: RiskAssetClassification(
                asset_class="ETF",
            )
        }

    monkeypatch.setattr(risk_service_module, "load_scope_inputs", fake_scope)
    monkeypatch.setattr(risk_service_module, "load_existing_asset_ids", fake_assets)
    monkeypatch.setattr(risk_service_module, "prepare_asset_series", fake_prepare)
    monkeypatch.setattr(
        risk_service_module,
        "load_asset_classifications",
        fake_classifications,
    )
    monkeypatch.setattr(
        risk_service_module,
        "geography_group_members",
        lambda: {"european_union": frozenset({"ITA"})},
    )

    response = await service.execute(
        user_id=7,
        request=RiskQueryRequest.model_validate(
            {
                "scope": {"kind": "asset_set", "asset_ids": [1]},
                "date_range": {
                    "start": "2026-01-02",
                    "end": "2026-01-21",
                },
                "target_currency": "EUR",
                "mode": "current_composition",
                "composition_policy": "current_buy_and_hold",
                "analytics": [
                    {
                        "instance_id": "shock",
                        "analytic_code": "stress",
                        "parameters": {
                            "method": "hypothetical",
                            "dimension": "sector",
                            "bucket_shocks": {"Other": -0.2},
                        },
                    }
                ],
            }
        ),
    )

    result = response.items[0]
    assert result.status == RiskResultStatus.OK
    assert result.output.dimension.value == "sector"
    assert result.output.impacts[0].shock_return == pytest.approx(-0.2)
    assert result.output.impacts[0].metadata_fallback is True
    # Plan 68 D3: the classifications are read for the day of the analysis, the end of its range
    assert analysis_days == [date(2026, 1, 21)]
    assert result.metadata.params["bucket_shocks"] == {"Other": -0.2}
    assert result.metadata.n_observations == 0
    assert result.warnings[0].code == "hypothetical_metadata_other_fallback"
    assert result.warnings[0].degrades_result is False
    # The fallback names its asset (a single `details.asset_id`) next to the dimension it lacked.
    assert result.warnings[0].message_i18n_key == "risk.warnings.hypothetical_metadata_other_fallback"
    assert result.warnings[0].message_params == {"dimension": "sector", "names": "Unclassified asset", "count": 1}
    assert names_db.lookups == [[1]]


@pytest.mark.asyncio
async def test_portfolio_scope_reuses_one_report_for_weights_and_twrr(monkeypatch):
    report = PortfolioReportResponse.model_construct(
        summary=PortfolioSummary.model_construct(
            net_worth=Currency(code="EUR", amount=Decimal("200")),
            cash_total=Currency(code="EUR", amount=Decimal("50")),
            in_transit_market_value=Currency(code="EUR", amount=Decimal("0")),
            holdings=[
                PortfolioHolding.model_construct(
                    asset_id=1,
                    quantity=Decimal("1"),
                    current_value=Decimal("100"),
                ),
                PortfolioHolding.model_construct(
                    asset_id=2,
                    quantity=Decimal("1"),
                    current_value=Decimal("50"),
                ),
            ],
        ),
        history=[],
        data_quality=DataQualityReport(),
    )
    series = twrr_series(twrr_history([0.1, -0.05]))
    calls = {"report": 0}

    async def fake_get_report(_self, *, user_id, query):
        calls["report"] += 1
        assert user_id == 7
        assert query.broker_ids is None
        assert query.include_summary is True
        assert query.include_history is False
        return report

    monkeypatch.setattr(PortfolioService, "get_report", fake_get_report)
    held_history = install_held_history(monkeypatch, series)
    db = object()

    async def fake_accessible_broker_ids(_db, _user_id):
        return (3, 5)

    monkeypatch.setattr(risk_scope_module, "load_accessible_broker_ids", fake_accessible_broker_ids)
    request = RiskQueryRequest.model_validate(
        {
            "scope": {"kind": "portfolio"},
            "date_range": {
                "start": "2026-01-01",
                "end": "2026-01-03",
            },
            "target_currency": "EUR",
            "mode": "historical",
            "analytics": [
                {
                    "instance_id": "kpi",
                    "analytic_code": "historical_kpi",
                }
            ],
        }
    )

    inputs = await load_scope_inputs(
        db,
        user_id=7,
        request=request,
    )
    baseline, dates, returns, calendar_days, annualization, coverage = portfolio_twrr_returns(inputs.held_history.series)

    assert calls["report"] == 1
    # What was held is asked once, with the report's own arguments.
    assert held_history == [{"user_id": 7, "broker_ids": None, "apply_ownership_share": request.scope.apply_ownership_share, "held_at_end": (1, 2), "slice_asset_ids": ()}]
    assert inputs.held_history.spans == {1: ((date(2026, 1, 1), date(2026, 1, 3)),), 2: ((date(2026, 1, 1), date(2026, 1, 3)),)}
    assert inputs.weights == pytest.approx({1: 0.5, 2: 0.25})
    assert inputs.cash_weight == pytest.approx(0.25)
    assert inputs.broker_ids == (3, 5)
    assert inputs.composition_as_of == date(2026, 1, 3)
    assert baseline == date(2026, 1, 1)
    assert dates == (date(2026, 1, 2), date(2026, 1, 3))
    assert returns == pytest.approx((0.1, -0.05))
    assert calendar_days == 2
    assert annualization == pytest.approx(365)
    assert coverage == pytest.approx(1)


@pytest.mark.asyncio
async def test_asset_historical_kpi_uses_canonical_close_returns(monkeypatch):
    service = RiskService(db=object())
    prepared = make_prepared_set({1: [0.01, -0.005] * 10})

    async def fake_scope(_db, **_kwargs):
        return scope_inputs((1,))

    async def fake_assets(_db, _asset_ids):
        return {1}

    async def fake_prepare(_db, **_kwargs):
        return prepared

    monkeypatch.setattr(risk_service_module, "load_scope_inputs", fake_scope)
    monkeypatch.setattr(risk_service_module, "load_existing_asset_ids", fake_assets)
    monkeypatch.setattr(risk_service_module, "prepare_asset_series", fake_prepare)

    response = await service.execute(
        user_id=7,
        request=RiskQueryRequest.model_validate(
            {
                "scope": {"kind": "asset", "asset_id": 1},
                "date_range": {
                    "start": "2026-01-02",
                    "end": "2026-01-21",
                },
                "target_currency": "EUR",
                "mode": "historical",
                "analytics": [
                    {
                        "instance_id": "kpi",
                        "analytic_code": "historical_kpi",
                    }
                ],
            }
        ),
    )

    result = response.items[0]
    assert result.status == RiskResultStatus.OK
    assert result.output is not None
    assert result.output.kind.value == "kpi"
    assert result.metadata is not None
    assert result.metadata.scope == RiskScopeKind.ASSET
    assert result.metadata.return_basis == RiskReturnBasis.PRICE_ONLY
    assert result.metadata.method == "historical_close_returns"


@pytest.mark.asyncio
async def test_portfolio_subset_requires_exact_user_access(monkeypatch):
    db = object()

    async def fake_accessible_broker_ids(_db, _user_id):
        return (3, 5)

    monkeypatch.setattr(risk_scope_module, "load_accessible_broker_ids", fake_accessible_broker_ids)
    request = RiskQueryRequest.model_validate(
        {
            "scope": {"kind": "portfolio", "broker_ids": [5, 99]},
            "date_range": {
                "start": "2026-01-01",
                "end": "2026-01-31",
            },
            "target_currency": "EUR",
            "mode": "historical",
            "analytics": [
                {
                    "instance_id": "kpi",
                    "analytic_code": "historical_kpi",
                }
            ],
        }
    )

    with pytest.raises(RiskScopeAccessError, match="not fully accessible: 99"):
        await load_scope_inputs(
            db,
            user_id=7,
            request=request,
        )


# ---------------------------------------------------------------------------
# Portfolio asset slicing (PortfolioRiskScope.asset_ids)
# ---------------------------------------------------------------------------


class ForbiddenDb:
    """Session double that fails if scope resolution touches the database.

    The asset slice is resolved by intersecting the request with the holdings of
    the portfolio report, never by querying ``Asset``: the report is what the
    broker-access check already filtered. A direct asset lookup would hand back
    rows no broker of the user holds, so any DB access here is a contract
    violation rather than an implementation detail. What the portfolio held over the
    period (historical mode) does read the engine and the prices of the assets sold
    since: it is stubbed beside the report (`install_held_history`).
    """

    def __getattr__(self, name: str):
        raise AssertionError(f"scope resolution must not touch the database (attempted '{name}')")


def slice_report(
    *,
    holdings: dict[int, str],
    cash: str = "0",
    in_transit: str = "0",
    net_worth: str | None = None,
) -> PortfolioReportResponse:
    """Build the portfolio report the risk scope reads, with explicit money. The returns are not read from it: see `install_held_history`."""
    holdings_total = sum((Decimal(value) for value in holdings.values()), Decimal("0"))
    total = Decimal(net_worth) if net_worth is not None else holdings_total + Decimal(cash)
    return PortfolioReportResponse.model_construct(
        summary=PortfolioSummary.model_construct(
            net_worth=Currency(code="EUR", amount=total),
            cash_total=Currency(code="EUR", amount=Decimal(cash)),
            in_transit_market_value=Currency(code="EUR", amount=Decimal(in_transit)),
            holdings=[
                PortfolioHolding.model_construct(
                    asset_id=asset_id,
                    quantity=Decimal(value),  # a price of 1: below zero for a short
                    current_value=Decimal(value),
                )
                for asset_id, value in holdings.items()
            ],
        ),
        history=[],
        data_quality=DataQualityReport(),
    )


def twrr_history(
    returns: list[float],
    *,
    start: date = date(2026, 1, 1),
) -> list[tuple[date, Decimal]]:
    """Cumulative daily TWRR points whose period returns are exactly `returns`."""
    points = [(start, Decimal("0"))]
    wealth = Decimal("1")
    for index, value in enumerate(returns, start=1):
        wealth *= Decimal("1") + Decimal(str(value))
        points.append((start + timedelta(days=index), wealth - Decimal("1")))
    return points


def twrr_steps(*steps: tuple[date, date, str | Decimal | None]) -> tuple[PerimeterStep, ...]:
    """The portfolio's own series in steps: ``(date, through, cumulative return)``, None where it is worth nothing."""
    series: list[PerimeterStep] = []
    level = Decimal("0")
    for first, last, value in steps:
        cumulative = None if value is None else Decimal(value)
        series.append(PerimeterStep(date=first, through=last, state=PerimeterState.EMPTY if cumulative is None else PerimeterState.MEASURED, period_return=None if cumulative is None else (1 + cumulative) / (1 + level) - 1, cumulative=cumulative))
        level = level if cumulative is None else cumulative
    return tuple(series)


def twrr_series(points: list[tuple[date, Decimal]]) -> tuple[PerimeterStep, ...]:
    """The same, a step a day."""
    return twrr_steps(*((day, day, value) for day, value in points))


def install_held_history(monkeypatch, series: tuple[PerimeterStep, ...] = (), slice_series: tuple[PerimeterStep, ...] | None = None) -> list[dict[str, object]]:
    """The past these tests tell: each asset asked held for the whole period, none sold since, and the returns of `series`, or
    of `slice_series` for a slice when it has its own. Each is quoted from one end of the period to the other, as the prepared
    series these tests serve.

    Returns the calls, each with what was asked. Every historical portfolio scope asks, but one of trajectory layers alone.
    """
    calls: list[dict[str, object]] = []

    async def fake_load_held_history(_db, *, request, reads, **asked):  # noqa: ARG001
        calls.append(asked)
        period = (request.date_range.start, request.date_range.end)
        held = asked["held_at_end"]
        own = slice_series if asked["slice_asset_ids"] and slice_series is not None else series
        return risk_scope_module.HeldHistory(spans=dict.fromkeys(held, (period,)), held_in_range=tuple(sorted(held)), quoted_spans=dict.fromkeys(held, period), opens_from_zero=bool(own) and own[0].opens_from_zero, series=own)

    monkeypatch.setattr(risk_scope_module, "load_held_history", fake_load_held_history)
    return calls


def install_portfolio_report(
    monkeypatch,
    report: PortfolioReportResponse,
    *,
    accessible_broker_ids: tuple[int, ...] = (3, 5),
    series: tuple[PerimeterStep, ...] = (),
    slice_series: tuple[PerimeterStep, ...] | None = None,
) -> dict[str, object]:
    """Serve one fixed report, its holdings held for the whole period with the returns of `series` (a slice's: `slice_series`), and record how the scope asked for them."""
    calls: dict[str, object] = {"report": 0, "broker_ids": [], "held_history": install_held_history(monkeypatch, series, slice_series)}

    async def fake_get_report(_self, *, user_id, query):
        calls["report"] = int(calls["report"]) + 1
        calls["user_id"] = user_id
        calls["broker_ids"].append(query.broker_ids)
        return report

    async def fake_accessible_broker_ids(_db, _user_id):
        return accessible_broker_ids

    monkeypatch.setattr(PortfolioService, "get_report", fake_get_report)
    monkeypatch.setattr(risk_scope_module, "load_accessible_broker_ids", fake_accessible_broker_ids)
    return calls


def install_prepared_series(
    monkeypatch,
    prepared: PreparedAssetSeriesSet,
) -> None:
    """Skip price/FX I/O: the slice is decided before series preparation.

    Only the request's own preparation, which the service reads; a historical replay prepares its
    window through `risk.replay`, which this leaves alone.
    """

    async def fake_existing_asset_ids(_db, asset_ids):
        return set(asset_ids)

    async def fake_prepare(_db, **_kwargs):
        return prepared

    monkeypatch.setattr(risk_service_module, "load_existing_asset_ids", fake_existing_asset_ids)
    monkeypatch.setattr(risk_service_module, "prepare_asset_series", fake_prepare)


def slice_request(
    *,
    mode: str = "current_composition",
    asset_ids: list[int] | None = None,
    broker_ids: list[int] | None = None,
    analytics: list[dict[str, object]] | None = None,
    start: date = date(2026, 1, 1),
    end: date = date(2026, 1, 21),
) -> RiskQueryRequest:
    """Portfolio-scope request, optionally sliced to an asset subset."""
    scope: dict[str, object] = {"kind": "portfolio"}
    if asset_ids is not None:
        scope["asset_ids"] = asset_ids
    if broker_ids is not None:
        scope["broker_ids"] = broker_ids
    default_analytic = "risk_contribution" if mode == "current_composition" else "historical_kpi"
    payload: dict[str, object] = {
        "scope": scope,
        "date_range": {"start": start.isoformat(), "end": end.isoformat()},
        "target_currency": "EUR",
        "mode": mode,
        "analytics": analytics or [{"instance_id": "main", "analytic_code": default_analytic}],
    }
    if mode == "current_composition":
        payload["composition_policy"] = "current_buy_and_hold"
    return RiskQueryRequest.model_validate(payload)


@pytest.mark.asyncio
async def test_portfolio_slice_renormalizes_weights_and_scope_value_to_the_slice(monkeypatch):
    db = ForbiddenDb()
    install_portfolio_report(
        monkeypatch,
        slice_report(
            holdings={1: "100", 2: "300", 3: "100"},
            cash="100",
        ),
    )

    inputs = await load_scope_inputs(
        db,
        user_id=7,
        request=slice_request(asset_ids=[3, 1]),
    )

    assert inputs.slice_asset_ids == (1, 3)
    assert inputs.requested_asset_ids == (1, 3)
    assert set(inputs.asset_values) == {1, 3}
    assert inputs.asset_values[1] == Decimal("100")
    assert inputs.asset_values[3] == Decimal("100")
    assert inputs.scope_value == Decimal("200")
    assert inputs.weights == pytest.approx({1: 0.5, 3: 0.5})
    assert sum(inputs.weights.values()) == pytest.approx(1.0)
    assert inputs.cash_weight == pytest.approx(0.0)
    assert inputs.composition_error is None


@pytest.mark.asyncio
async def test_unsliced_portfolio_scope_keeps_net_worth_denominator_and_cash_residual(monkeypatch):
    db = ForbiddenDb()
    calls = install_portfolio_report(
        monkeypatch,
        slice_report(
            holdings={1: "100", 2: "300", 3: "100"},
            cash="100",
        ),
    )

    inputs = await load_scope_inputs(
        db,
        user_id=7,
        request=slice_request(),
    )

    # Today's composition needs no past.
    assert calls["held_history"] == []
    assert inputs.held_history is None
    assert inputs.slice_asset_ids == ()
    assert inputs.requested_asset_ids == (1, 2, 3)
    assert inputs.scope_value == Decimal("600")
    assert inputs.weights == pytest.approx({1: 1 / 6, 2: 0.5, 3: 1 / 6})
    assert inputs.cash_weight == pytest.approx(1 / 6)


@pytest.mark.asyncio
async def test_portfolio_slice_ignores_requested_assets_that_are_not_held(monkeypatch):
    db = ForbiddenDb()
    install_portfolio_report(
        monkeypatch,
        slice_report(holdings={1: "100", 2: "300"}),
    )

    inputs = await load_scope_inputs(
        db,
        user_id=7,
        request=slice_request(asset_ids=[1, 77, 99]),
    )

    warning = next(item for item in inputs.warnings if item.code == "slice_assets_not_held")
    assert warning.details["asset_ids"] == [77, 99]
    # The user asked for something they do not hold: the answer is still produced,
    # but it is a degraded (PARTIAL) one, not a silently smaller slice.
    assert warning.degrades_result is True
    assert inputs.slice_asset_ids == (1,)
    assert inputs.requested_asset_ids == (1,)
    assert inputs.weights == pytest.approx({1: 1.0})
    assert inputs.scope_value == Decimal("100")


@pytest.mark.asyncio
async def test_portfolio_slice_without_any_held_asset_is_not_found(monkeypatch):
    db = ForbiddenDb()
    install_portfolio_report(
        monkeypatch,
        slice_report(holdings={1: "100", 2: "300"}),
    )

    with pytest.raises(RiskScopeNotFoundError, match=r"\[77, 99\]"):
        await load_scope_inputs(
            db,
            user_id=7,
            request=slice_request(asset_ids=[99, 77]),
        )


@pytest.mark.asyncio
async def test_portfolio_slice_never_reaches_an_asset_outside_the_accessible_report(monkeypatch):
    holdings_by_broker = {3: {1: "100", 2: "300"}, 9: {42: "1000"}}
    accessible_broker_ids = (3,)
    seen_broker_ids: list[list[int] | None] = []

    async def fake_get_report(_self, *, user_id, query):
        del user_id
        seen_broker_ids.append(query.broker_ids)
        visible = query.broker_ids if query.broker_ids is not None else list(accessible_broker_ids)
        holdings: dict[int, str] = {}
        for broker_id in visible:
            holdings.update(holdings_by_broker.get(broker_id, {}))
        return slice_report(holdings=holdings)

    async def fake_accessible_broker_ids(_db, _user_id):
        return accessible_broker_ids

    db = ForbiddenDb()
    monkeypatch.setattr(PortfolioService, "get_report", fake_get_report)
    monkeypatch.setattr(risk_scope_module, "load_accessible_broker_ids", fake_accessible_broker_ids)

    inputs = await load_scope_inputs(
        db,
        user_id=7,
        request=slice_request(asset_ids=[1, 42]),
    )

    assert seen_broker_ids == [None]
    assert inputs.broker_ids == (3,)
    assert inputs.slice_asset_ids == (1,)
    assert 42 not in inputs.asset_values
    assert 42 not in inputs.weights
    warning = next(item for item in inputs.warnings if item.code == "slice_assets_not_held")
    assert warning.details["asset_ids"] == [42]


def test_scope_reference_encodes_the_asset_slice_of_a_portfolio_scope():
    unsliced = scope_reference(slice_request(), broker_ids=(3, 5))
    first_slice = scope_reference(
        slice_request(asset_ids=[2, 1]),
        broker_ids=(3, 5),
        slice_asset_ids=(2, 1),
    )
    second_slice = scope_reference(
        slice_request(asset_ids=[1, 3]),
        broker_ids=(3, 5),
        slice_asset_ids=(1, 3),
    )

    assert unsliced == "portfolio:3,5"
    assert first_slice == "portfolio:3,5/assets:1,2"
    assert second_slice == "portfolio:3,5/assets:1,3"
    assert first_slice != second_slice
    assert scope_reference(slice_request(asset_ids=[1]), slice_asset_ids=(1,)) == "portfolio:none/assets:1"


@pytest.mark.asyncio
async def test_portfolio_slice_changes_the_current_composition_result(monkeypatch):
    service = RiskService(db=ForbiddenDb())
    install_portfolio_report(
        monkeypatch,
        slice_report(
            holdings={1: "100", 2: "200", 3: "100"},
            cash="100",
        ),
    )
    install_prepared_series(
        monkeypatch,
        make_prepared_set(
            {
                1: [0.012, -0.004, 0.003, -0.011] * 5,
                2: [-0.006, 0.009, -0.002, 0.007] * 5,
                3: [0.001, 0.002, -0.015, 0.004] * 5,
            }
        ),
    )

    whole = (await service.execute(user_id=7, request=slice_request())).items[0]
    sliced = (await service.execute(user_id=7, request=slice_request(asset_ids=[1, 2]))).items[0]

    assert whole.status == RiskResultStatus.OK
    assert sliced.status == RiskResultStatus.OK
    assert {item.asset_id for item in whole.output.items} == {1, 2, 3}
    assert {item.asset_id for item in sliced.output.items} == {1, 2}
    assert whole.output.cash_weight == pytest.approx(0.2)
    assert sliced.output.cash_weight == pytest.approx(0.0)
    assert {item.asset_id: item.weight for item in sliced.output.items} == pytest.approx({1: 1 / 3, 2: 2 / 3})
    assert sum(item.weight for item in sliced.output.items) == pytest.approx(1.0)
    # The point of the whole change: a proper slice is a different portfolio.
    assert sliced.output.portfolio_volatility != pytest.approx(whole.output.portfolio_volatility)
    assert sliced.metadata.sliced_asset_ids == [1, 2]
    assert whole.metadata.sliced_asset_ids is None
    assert sliced.metadata.scope_reference == "portfolio:3,5/assets:1,2"
    assert whole.metadata.scope_reference == "portfolio:3,5"
    assert sliced.metadata.scope == RiskScopeKind.PORTFOLIO
    assert sliced.metadata.broker_ids == [3, 5]
    # risk_contribution never consumes the composite series: it works on weights and the
    # per-asset series, so it reports that series' own basis. The composition backtest
    # basis belongs to the results that actually replay the weighted series.
    assert whole.metadata.return_basis == RiskReturnBasis.PRICE_ONLY
    assert sliced.metadata.return_basis == RiskReturnBasis.PRICE_ONLY


@pytest.mark.asyncio
async def test_a_portfolio_slice_has_a_historical_result_of_its_own(monkeypatch):
    service = RiskService(db=ForbiddenDb())
    slice_returns = [0.011, -0.003, 0.002, -0.009] * 5
    install_portfolio_report(
        monkeypatch,
        slice_report(
            holdings={1: "100", 2: "300"},
            cash="100",
        ),
        series=twrr_series(twrr_history([0.004, -0.002, 0.006, -0.005] * 5)),
        slice_series=twrr_series(twrr_history(slice_returns)),
    )
    install_prepared_series(
        monkeypatch,
        make_prepared_set(
            {
                1: [0.012, -0.004, 0.003, -0.011] * 5,
                2: [-0.006, 0.009, -0.002, 0.007] * 5,
            }
        ),
    )

    whole = (await service.execute(user_id=7, request=slice_request(mode="historical"))).items[0]
    sliced = (
        await service.execute(
            user_id=7,
            request=slice_request(mode="historical", asset_ids=[1]),
        )
    ).items[0]

    assert whole.status == RiskResultStatus.OK
    assert sliced.status == RiskResultStatus.OK
    # Both are what was really held, day by day, and `method` and the basis name the same series.
    for result in (whole, sliced):
        assert result.metadata.return_basis == RiskReturnBasis.TWRR
        assert result.metadata.method == "historical_twrr"
    # Twenty daily returns over twenty days: the factor is 365. Asset 1 alone, on its prices, would give another figure.
    assert sliced.output.volatility == pytest.approx(statistics.stdev(slice_returns) * math.sqrt(365), rel=1e-9)
    assert sliced.output.volatility != pytest.approx(whole.output.volatility)
    assert sliced.metadata.sliced_asset_ids == [1]
    assert whole.metadata.sliced_asset_ids is None
    assert sliced.metadata.scope_reference == "portfolio:3,5/assets:1"
    assert whole.metadata.scope_reference == "portfolio:3,5"


@pytest.mark.asyncio
async def test_a_sliced_historical_context_reads_the_returns_of_the_slice(monkeypatch):
    """The scope asks for the past of every asset picked, 77 included, which the report does not hold; its weights stay on
    the ones it holds."""
    asset_returns = {
        1: [0.012, -0.004, 0.003],
        2: [-0.006, 0.009, -0.002],
    }
    portfolio_returns, slice_returns = [0.004, -0.002, 0.006], [0.011, -0.003, 0.002]
    db = ForbiddenDb()
    calls = install_portfolio_report(monkeypatch, slice_report(holdings={1: "100", 2: "300"}, cash="100"), series=twrr_series(twrr_history(portfolio_returns)), slice_series=twrr_series(twrr_history(slice_returns)))
    prepared = make_prepared_set(asset_returns)

    contexts = {}
    for name, asset_ids in (("whole", None), ("one", [1, 77]), ("every", [1, 2])):
        request = slice_request(mode="historical", asset_ids=asset_ids)
        contexts[name] = build_execution_context(request=request, scope_inputs=await load_scope_inputs(db, user_id=7, request=request), prepared=prepared)

    assert [(asked["held_at_end"], asked["slice_asset_ids"]) for asked in calls["held_history"]] == [((1, 2), ()), ((1,), (1, 77)), ((1, 2), (1, 2))]
    assert {context.primary_return_basis for context in contexts.values()} == {RiskReturnBasis.TWRR}
    assert contexts["whole"].primary_returns == pytest.approx(portfolio_returns)
    # Naming every asset held is still a slice: the cash is not in it.
    assert contexts["one"].primary_returns == contexts["every"].primary_returns == pytest.approx(slice_returns)
    assert {name: context.sliced_asset_ids for name, context in contexts.items()} == {"whole": (), "one": (1,), "every": (1, 2)}
    assert {name: context.series_sliced_asset_ids for name, context in contexts.items()} == {"whole": (), "one": (1,), "every": (1, 2)}
    assert contexts["one"].weights == {1: 1.0}


@pytest.mark.asyncio
@pytest.mark.parametrize("asset_ids", [None, [1]], ids=["whole", "slice"])
@pytest.mark.parametrize(
    ("analytics", "asked"),
    [
        *(pytest.param([code], 0, id=code) for code in sorted(TRAJECTORY_ANALYTICS)),
        pytest.param(sorted(TRAJECTORY_ANALYTICS), 0, id="every-layer"),
        pytest.param([*sorted(TRAJECTORY_ANALYTICS), "drawdown_summary"], 1, id="beside-a-reader-of-the-twrr"),
        pytest.param(["drawdown_summary"], 1, id="a-reader-of-the-twrr"),
    ],
)
async def test_a_request_of_trajectory_layers_alone_does_not_ask_what_was_held(monkeypatch, analytics, asked, asset_ids):
    """The layers read the prices of the assets, never the returns of what was held: the engine is not run for them."""
    calls = install_portfolio_report(monkeypatch, slice_report(holdings={1: "100", 2: "300"}), series=twrr_series(twrr_history([0.004, -0.002])))

    inputs = await load_scope_inputs(ForbiddenDb(), user_id=7, request=slice_request(mode="historical", asset_ids=asset_ids, analytics=[{"instance_id": code, "analytic_code": code} for code in analytics]))

    assert (calls["report"], inputs.requested_asset_ids) == (1, (1, 2) if asset_ids is None else (1,)), "precondition: the scope is loaded all the same"
    assert len(calls["held_history"]) == asked
    assert (inputs.held_history is not None) == bool(asked)


@pytest.mark.asyncio
async def test_full_slice_matches_the_unsliced_scope_when_no_cash_is_held(monkeypatch):
    db = ForbiddenDb()
    install_portfolio_report(
        monkeypatch,
        slice_report(holdings={1: "100", 2: "300"}),
    )
    prepared = make_prepared_set(
        {
            1: [0.012, -0.004, 0.003],
            2: [-0.006, 0.009, -0.002],
        }
    )

    whole_request = slice_request()
    sliced_request = slice_request(asset_ids=[1, 2])
    whole_inputs = await load_scope_inputs(db, user_id=7, request=whole_request)
    sliced_inputs = await load_scope_inputs(db, user_id=7, request=sliced_request)
    whole_context = build_execution_context(
        request=whole_request,
        scope_inputs=whole_inputs,
        prepared=prepared,
    )
    sliced_context = build_execution_context(
        request=sliced_request,
        scope_inputs=sliced_inputs,
        prepared=prepared,
    )

    assert sliced_inputs.scope_value == whole_inputs.scope_value
    assert sliced_inputs.weights == pytest.approx(whole_inputs.weights)
    assert sliced_inputs.cash_weight == pytest.approx(whole_inputs.cash_weight)
    assert sliced_context.primary_returns == pytest.approx(whole_context.primary_returns)
    # Same numbers, different provenance: the result still declares it is a slice.
    assert sliced_context.sliced_asset_ids == (1, 2)
    assert whole_context.sliced_asset_ids == ()
    assert sliced_context.scope_reference != whole_context.scope_reference


@pytest.mark.asyncio
async def test_sliced_asset_without_usable_history_stays_a_zero_return_residual(monkeypatch):
    db = ForbiddenDb()
    install_portfolio_report(
        monkeypatch,
        slice_report(
            holdings={1: "100", 2: "100"},
            cash="200",
        ),
    )
    asset_one_returns = [0.012, -0.004, 0.003]
    prepared = make_prepared_set({1: asset_one_returns})

    request = slice_request(asset_ids=[1, 2])
    inputs = await load_scope_inputs(db, user_id=7, request=request)
    context = build_execution_context(
        request=request,
        scope_inputs=inputs,
        prepared=prepared,
    )

    # User choice renormalizes: the slice is 100% of itself, cash excluded.
    assert inputs.scope_value == Decimal("200")
    assert inputs.weights == pytest.approx({1: 0.5, 2: 0.5})
    assert sum(inputs.weights.values()) == pytest.approx(1.0)
    assert inputs.cash_weight == pytest.approx(0.0)
    # Missing data does not renormalize: it becomes a zero-return residual (G6).
    assert context.weights == pytest.approx({1: 0.5, 2: 0.5})
    assert context.scope_asset_ids == (1,)
    assert context.requested_scope_asset_ids == (1, 2)
    assert context.cash_weight == pytest.approx(0.5)
    assert [item.asset_id for item in context.excluded_assets] == [2]
    assert "assets_excluded" in {warning.code for warning in context.execution_warnings}
    # Half the slice sits at zero return, so the replay is damped, not rescaled.
    assert context.primary_returns[0] == pytest.approx(0.5 * asset_one_returns[0])
    assert context.primary_returns != pytest.approx(tuple(asset_one_returns))


@pytest.mark.asyncio
async def test_worthless_slice_fails_on_its_own_value_not_on_net_worth(monkeypatch):
    db = ForbiddenDb()
    install_portfolio_report(
        monkeypatch,
        slice_report(
            holdings={1: "0", 2: "300"},
            cash="100",
        ),
    )

    sliced = await load_scope_inputs(db, user_id=7, request=slice_request(asset_ids=[1]))
    whole = await load_scope_inputs(db, user_id=7, request=slice_request())

    # The denominator is the slice, so a worthless slice has no composition at all,
    # even though the portfolio it comes from is worth 400.
    assert sliced.scope_value == Decimal("0")
    assert sliced.weights == {}
    assert sliced.composition_error == CompositionError("Current composition requires positive slice value")
    assert whole.scope_value == Decimal("400")
    assert whole.composition_error is None


#: Every analytic a portfolio can be asked for on today's weights.
ON_TODAYS_WEIGHTS = [
    {"instance_id": "map", "analytic_code": "asset_risk_return"},
    {"instance_id": "contribution", "analytic_code": "risk_contribution"},
    {"instance_id": "shock", "analytic_code": "stress", "parameters": {"method": "hypothetical", "dimension": "sector", "bucket_shocks": {"Other": -0.2}}},
    {"instance_id": "simulation", "analytic_code": "simulation"},
    {"instance_id": "comparison", "analytic_code": "comparison", "parameters": {"comparison_asset_id": 2}},
    {"instance_id": "kpi", "analytic_code": "historical_kpi"},
    {"instance_id": "var", "analytic_code": "historical_var"},
]


async def on_todays_weights(monkeypatch, report: PortfolioReportResponse, analytics: list[dict[str, object]], **scope) -> dict[str, RiskAnalyticResult]:
    returns = {1: [0.012, -0.004, 0.003, -0.011] * 5, 2: [-0.006, 0.009, -0.002, 0.007] * 5, 3: [0.001, 0.002, -0.015, 0.004] * 5}
    install_portfolio_report(monkeypatch, report)
    install_prepared_series(monkeypatch, make_prepared_set(returns))
    items = (await RiskService(db=EmptyRowsDb()).execute(user_id=7, request=slice_request(analytics=analytics, **scope))).items
    return {item.instance_id: item for item in items}


@pytest.mark.asyncio
@pytest.mark.parametrize("cash", ["350", "-50"], ids=["cash", "overdrawn"])
async def test_an_open_short_refuses_todays_weights_and_names_the_asset(monkeypatch, cash):
    """Its own code and the asset, for each analytic, and before the overdraft, which names nothing."""
    results = await on_todays_weights(monkeypatch, slice_report(holdings={1: "200", 2: "100", 3: "-50"}, cash=cash), ON_TODAYS_WEIGHTS)

    for name, result in results.items():
        assert (result.status, result.error.code, result.error.details) == (RiskResultStatus.UNAVAILABLE, RiskErrorCode.SHORT_POSITION_OPEN, {"asset_ids": [3]}), name


@pytest.mark.asyncio
async def test_an_overdrawn_account_refuses_todays_weights_for_what_it_is(monkeypatch):
    """No short: each analytic says the composition cannot be weighed, none that its history is too short."""
    results = await on_todays_weights(monkeypatch, slice_report(holdings={1: "200", 2: "100"}, cash="-50"), ON_TODAYS_WEIGHTS)

    assert {name: (result.status, result.error.code) for name, result in results.items()} == dict.fromkeys(results, (RiskResultStatus.UNAVAILABLE, RiskErrorCode.DATA_UNAVAILABLE))


@pytest.mark.asyncio
async def test_an_owned_asset_worth_less_than_nothing_is_refused_and_is_no_short(monkeypatch):
    """10 units at a close of −5: the weights cannot be used, but nothing was sold short."""
    report = slice_report(holdings={1: "200", 2: "100"}, cash="350", net_worth="600")
    report.summary.holdings.append(PortfolioHolding.model_construct(asset_id=3, quantity=Decimal("10"), current_value=Decimal("-50")))

    results = await on_todays_weights(monkeypatch, report, ON_TODAYS_WEIGHTS)

    assert {name: (result.status, result.error and result.error.code) for name, result in results.items()} == dict.fromkeys(results, (RiskResultStatus.UNAVAILABLE, RiskErrorCode.DATA_UNAVAILABLE))


@pytest.mark.asyncio
async def test_a_slice_without_the_short_answers(monkeypatch):
    report = slice_report(holdings={1: "200", 2: "100", 3: "-50"}, cash="350")

    without = await on_todays_weights(monkeypatch, report, [CONTRIBUTION], asset_ids=[1, 2])
    alone = await on_todays_weights(monkeypatch, report, [CONTRIBUTION], asset_ids=[3])

    assert without["contribution"].status == RiskResultStatus.OK
    assert {item.asset_id: item.weight for item in without["contribution"].output.items} == pytest.approx({1: 2 / 3, 2: 1 / 3})
    # A slice worth less than nothing: the short is still the reason
    assert (alone["contribution"].error.code, alone["contribution"].error.details) == (RiskErrorCode.SHORT_POSITION_OPEN, {"asset_ids": [3]})


@pytest.mark.asyncio
async def test_the_scope_weighs_a_short_below_zero(monkeypatch):
    """200, 100 and a short of 50 beside 350 of cash: 600, the weights and the cash make one."""
    install_portfolio_report(monkeypatch, slice_report(holdings={1: "200", 2: "100", 3: "-50"}, cash="350"))
    inputs = await load_scope_inputs(ForbiddenDb(), user_id=7, request=slice_request())

    assert inputs.weights == pytest.approx({1: 200 / 600, 2: 100 / 600, 3: -50 / 600})
    assert inputs.cash_weight == pytest.approx(350 / 600)


@pytest.mark.asyncio
@pytest.mark.parametrize("quoted,cash_weight,excluded_weight", [(True, 0.375, 0), (False, 0.25, -0.125)], ids=["quoted", "never-quoted"])
async def test_the_real_history_answers_with_a_short_and_calls_cash_only_what_is_cash(monkeypatch, quoted, cash_weight, excluded_weight):
    """2 000 and 1 000 owned, 500 owed for a short, 1 500 of cash: 4 000. The cash is 37.5 %, never the 25 % left by 3 000 of
    4 000. A short without a quote has no series: its −12.5 % is what is left out, and the three still make one."""
    returns = {1: [0.012, -0.004, 0.003, -0.011] * 5, 2: [-0.006, 0.009, -0.002, 0.007] * 5}
    results = await query_unpriced_holding(
        monkeypatch,
        analytics=[{"instance_id": "map", "analytic_code": "asset_risk_return"}, {"instance_id": "kpi", "analytic_code": "historical_kpi"}],
        report=slice_report(holdings={1: "2000", 2: "1000", 3: "-500"}, cash="1500"),
        prepared=make_prepared_set(returns | ({3: [0.001, 0.002, -0.015, 0.004] * 5} if quoted else {})),
    )

    assert {name: result.status for name, result in results.items()} == dict.fromkeys(results, RiskResultStatus.OK), results
    output = results["map"].output
    assert output.held_cash_weight == pytest.approx(0.375)
    assert (output.cash_weight, output.excluded_weight) == pytest.approx((cash_weight, excluded_weight))
    in_the_series = 0.5 + 0.25 + (-0.125 if quoted else 0)
    assert in_the_series + output.held_cash_weight + output.excluded_weight == pytest.approx(1)


@pytest.mark.asyncio
async def test_a_short_without_a_value_is_a_short(monkeypatch):
    report = slice_report(holdings={1: "200", 3: "-50"}, cash="350", net_worth="550")
    report.summary.holdings[1].current_value = None
    install_portfolio_report(monkeypatch, report)

    error = (await load_scope_inputs(ForbiddenDb(), user_id=7, request=slice_request())).composition_error

    assert (error.code, error.details) == (RiskErrorCode.SHORT_POSITION_OPEN, {"asset_ids": [3]})


@pytest.mark.asyncio
@pytest.mark.parametrize("elsewhere,short", [("-50", False), ("-300", True)], ids=["owned-on-balance", "short-on-balance"])
async def test_an_asset_owned_at_one_broker_and_short_at_another_counts_as_its_net(monkeypatch, elsewhere, short):
    report = slice_report(holdings={1: "200", 2: "100"}, cash="350", net_worth=str(650 + int(elsewhere)))
    report.summary.holdings.append(PortfolioHolding.model_construct(asset_id=1, quantity=Decimal(elsewhere), current_value=Decimal(elsewhere)))

    contribution = (await on_todays_weights(monkeypatch, report, [CONTRIBUTION]))["contribution"]

    if short:
        assert (contribution.error.code, contribution.error.details) == (RiskErrorCode.SHORT_POSITION_OPEN, {"asset_ids": [1]})
    else:
        assert {item.asset_id: item.weight for item in contribution.output.items} == pytest.approx({1: 150 / 600, 2: 100 / 600})


# ---------------------------------------------------------------------------
# A failure the plugin did not declare is OURS, not a verdict on the user's data
# ---------------------------------------------------------------------------


class ValueErrorAnalytic(GoodAnalytic):
    """A violated internal invariant, which is what a bare ValueError means here."""

    analytic_code = "value_error_analytic"

    def compute(self, params, context):
        raise ValueError("covariance matrix is not symmetric")


class DeclaredUndefinedAnalytic(GoodAnalytic):
    """A metric a plugin DECLARES undefined, through the documented mechanism."""

    analytic_code = "declared_undefined_analytic"

    def compute(self, params, context):
        raise RiskUnavailableError(
            "the ratio has no denominator for this window",
            code=RiskErrorCode.UNDEFINED_METRIC,
        )


@pytest.mark.asyncio
async def test_undeclared_value_error_is_reported_as_ours_while_a_declared_one_survives(monkeypatch):
    """The two halves of the same rule, asserted together on purpose.

    `ValueError` used to be caught one branch earlier than `Exception` and
    answered with `UNDEFINED_METRIC` -- "The metric is undefined for these
    data." -- and without any log. So a violated invariant was delivered as a
    statement about the user's portfolio: unfixable for them, and invisible to
    us. Nobody files a bug against a limitation they have been told is theirs.

    Removing that branch must remove the PRESUMPTION without removing the
    CAPABILITY, which is why both analytics run in one query:

      * the undeclared `ValueError` must now read `execution_failed`;
      * a plugin that deliberately declares `UNDEFINED_METRIC` must still get
        it, unchanged.

    Asserted in a single response because that is the pair that can regress:
    re-adding a blanket `except ValueError` would keep the second assertion
    green while silently breaking the first.
    """
    service = RiskService(db=object())
    prepared = make_prepared_set({1: [0.01, -0.01] * 10})

    async def fake_scope(_db, **_kwargs):
        return scope_inputs((1,))

    async def fake_assets(_db, _asset_ids):
        return {1}

    async def fake_prepare(_db, **_kwargs):
        return prepared

    plugin_map = {
        ValueErrorAnalytic.analytic_code: ValueErrorAnalytic,
        DeclaredUndefinedAnalytic.analytic_code: DeclaredUndefinedAnalytic,
        GoodAnalytic.analytic_code: GoodAnalytic,
    }
    monkeypatch.setattr(
        RiskAnalyticRegistry,
        "get_plugin",
        classmethod(lambda cls, code: plugin_map.get(code)),
    )
    monkeypatch.setattr(risk_service_module, "load_scope_inputs", fake_scope)
    monkeypatch.setattr(risk_service_module, "load_existing_asset_ids", fake_assets)
    monkeypatch.setattr(risk_service_module, "prepare_asset_series", fake_prepare)

    response = await service.execute(
        user_id=7,
        request=RiskQueryRequest(
            scope={"kind": "asset", "asset_id": 1},
            date_range=prepared.requested_range,
            target_currency="EUR",
            mode=RiskMode.HISTORICAL,
            analytics=[
                RiskAnalyticRequest(instance_id="undeclared", analytic_code=ValueErrorAnalytic.analytic_code),
                RiskAnalyticRequest(instance_id="declared", analytic_code=DeclaredUndefinedAnalytic.analytic_code),
                RiskAnalyticRequest(instance_id="fine", analytic_code=GoodAnalytic.analytic_code),
            ],
        ),
    )

    undeclared, declared, fine = response.items
    assert undeclared.status == RiskResultStatus.FAILED
    assert undeclared.error.code == RiskErrorCode.EXECUTION_FAILED
    # The internal sentence stays server-side. It reached the payload before,
    # under a code saying the data were at fault -- prose the client never
    # renders anyway, since it translates the CODE. The traceback goes to the
    # log, where it can be acted on; only `error_type` crosses the wire.
    assert "covariance" not in undeclared.error.message
    assert undeclared.error.details == {"error_type": "ValueError"}

    # The declared refusal is untouched: same exception base class, opposite
    # treatment, because this one carries an intent.
    assert declared.status == RiskResultStatus.UNAVAILABLE
    assert declared.error.code == RiskErrorCode.UNDEFINED_METRIC

    # And neither failure aborts the query for its neighbours.
    assert fine.status == RiskResultStatus.OK


# Translatable warnings (developer's decision of 24/09/2026): one sentence per exclusion reason and
# per data-quality cause, each with a key the frontend renders and the names of the assets it lists.


def test_excluded_assets_get_one_warning_per_reason_with_its_own_key():
    warnings = assets_excluded_warnings(
        (
            RiskExcludedAsset(asset_id=3, reason="missing_price"),
            RiskExcludedAsset(asset_id=2, reason="missing_fx"),
            RiskExcludedAsset(asset_id=1, reason="missing_price"),
            RiskExcludedAsset(asset_id=5, reason="invalid_currency"),
            RiskExcludedAsset(asset_id=4, reason="insufficient_history"),
            RiskExcludedAsset(asset_id=6, reason="zero_price"),
        )
    )

    assert {warning.code for warning in warnings} == {"assets_excluded"}
    by_reason = {warning.details["reason"]: warning for warning in warnings}
    # One warning per reason, never one per asset.
    assert len(warnings) == len(by_reason)
    assert {reason: (warning.message_i18n_key, sorted(warning.details["asset_ids"])) for reason, warning in by_reason.items()} == {
        "missing_price": ("risk.warnings.assets_excluded_missing_price", [1, 3]),
        "missing_fx": ("risk.warnings.assets_excluded_missing_fx", [2]),
        "invalid_currency": ("risk.warnings.assets_excluded_invalid_currency", [5]),
        "insufficient_history": ("risk.warnings.assets_excluded_insufficient_history", [4]),
        "zero_price": ("risk.warnings.assets_excluded_zero_price", [6]),
    }
    assert assets_excluded_warnings(()) == []


def test_an_unrecognised_exclusion_reason_reads_as_insufficient_history():
    (warning,) = assets_excluded_warnings((RiskExcludedAsset(asset_id=9, reason="not_a_known_reason"),))

    assert warning.message_i18n_key == "risk.warnings.assets_excluded_insufficient_history"
    assert warning.details == {"asset_ids": [9], "reason": "not_a_known_reason"}


def _stale_price(asset_id: int) -> StalePriceAsset:
    return StalePriceAsset(asset_id=asset_id, name=f"Stale {asset_id}", last_price_date=date(2026, 1, 2), stale_days=30)


def _missing_price(asset_id: int) -> MissingPriceAsset:
    return MissingPriceAsset(asset_id=asset_id, name=f"Missing {asset_id}", broker_id=1, broker_name="Fixture broker", quantity=Decimal("1"), currency="EUR")


@pytest.mark.parametrize(
    ("fields", "cause", "key"),
    [
        pytest.param({"stale_prices": [_stale_price(7)]}, "stale_prices", "risk.warnings.data_quality_stale_prices", id="stale-price"),
        pytest.param({"carried_forward_price_points": 2, "carried_forward_price_asset_ids": [8]}, "stale_prices", "risk.warnings.data_quality_stale_prices", id="carried-price"),
        pytest.param({"carried_forward_fx_points": 1, "carried_forward_fx_pairs": ["USD/EUR"]}, "stale_fx_rates", "risk.warnings.data_quality_stale_fx_rates", id="carried-fx"),
        pytest.param({"missing_price_assets": [_missing_price(9)]}, "missing_prices", "risk.warnings.data_quality_missing_prices", id="missing-price"),
        pytest.param({"unresolved_fx_pairs": ["GBP/EUR"]}, "missing_fx_rates", "risk.warnings.data_quality_missing_fx_rates", id="unresolved-fx"),
        pytest.param({"missing_fx_pairs": [WACMissingPairInfo(pair="CHF/EUR")]}, "missing_fx_rates", "risk.warnings.data_quality_missing_fx_rates", id="missing-fx"),
        pytest.param({"incomplete_nav_ranges": [DateSpan(start=date(2026, 1, 5), end=date(2026, 1, 5))]}, "incomplete_dates", "risk.warnings.data_quality_incomplete_dates", id="incomplete-nav"),
        pytest.param({"incomplete_book_value_ranges": [DateSpan(start=date(2026, 1, 5), end=date(2026, 1, 5))]}, "incomplete_dates", "risk.warnings.data_quality_incomplete_dates", id="incomplete-book-value"),
        pytest.param({"incomplete_allocation_ranges": [DateSpan(start=date(2026, 1, 5), end=date(2026, 1, 5))]}, "incomplete_dates", "risk.warnings.data_quality_incomplete_dates", id="incomplete-allocation"),
        pytest.param({"incomplete_valuation_ranges": [DateSpan(start=date(2026, 1, 5), end=date(2026, 1, 5))]}, "incomplete_dates", "risk.warnings.data_quality_incomplete_dates", id="incomplete-valuation"),
    ],
)
def test_each_data_quality_cause_alone_gets_exactly_its_own_warning(fields, cause, key):
    report = DataQualityReport(**fields)
    assert report.data_quality_status != DataQualityStatus.OK

    (warning,) = data_quality_warnings(report)

    assert warning.code == "data_quality_degraded"
    assert warning.message_i18n_key == key
    assert warning.details["cause"] == cause
    assert warning.details["status"] == report.data_quality_status.value


def test_every_data_quality_cause_together_gets_one_warning_each_and_no_generic_one():
    report = DataQualityReport(
        stale_prices=[_stale_price(7)],
        carried_forward_price_points=2,
        carried_forward_price_asset_ids=[8, 7],
        carried_forward_fx_points=1,
        carried_forward_fx_pairs=["USD/EUR"],
        missing_price_assets=[_missing_price(9)],
        unresolved_fx_pairs=["GBP/EUR"],
        missing_fx_pairs=[WACMissingPairInfo(pair="CHF/EUR", dates=[date(2026, 1, 5)])],
        incomplete_nav_ranges=[DateSpan(start=date(2026, 1, 5), end=date(2026, 1, 6))],
        incomplete_valuation_ranges=[DateSpan(start=date(2026, 1, 6), end=date(2026, 1, 7))],
    )

    warnings = data_quality_warnings(report)

    by_cause = {warning.details["cause"]: warning for warning in warnings}
    assert len(warnings) == len(by_cause)
    assert set(by_cause) == {"stale_prices", "stale_fx_rates", "missing_prices", "missing_fx_rates", "incomplete_dates"}
    assert all(warning.details["status"] == "partial" for warning in warnings)
    # Stale and carried prices are one cause: each asset named once.
    assert by_cause["stale_prices"].details["asset_ids"] == [7, 8]
    assert by_cause["stale_prices"].message_params == {"days": STALE_PRICE_THRESHOLD_DAYS}
    assert by_cause["stale_fx_rates"].details["pairs"] == ["USD/EUR"]
    assert by_cause["stale_fx_rates"].message_params == {"days": STALE_PRICE_THRESHOLD_DAYS, "pairs": "USD/EUR"}
    assert by_cause["missing_prices"].details["asset_ids"] == [9]
    # Unresolved and missing pairs are one cause too.
    assert by_cause["missing_fx_rates"].details["pairs"] == ["CHF/EUR", "GBP/EUR"]
    assert by_cause["missing_fx_rates"].message_params == {"pairs": "CHF/EUR, GBP/EUR"}
    # Dates are counted once across the four lists, not summed.
    assert by_cause["incomplete_dates"].message_params == {"count": 3}


def test_the_portfolio_twrr_reads_a_step_on_every_day_it_holds():
    """D-P4: a step holds its cumulative TWRR from ``date`` to ``through``; the returns are those of the daily history the steps
    stand for, on the observation days and on every calendar day alike."""
    steps = twrr_steps((date(2026, 1, 1), date(2026, 1, 3), "0"), (date(2026, 1, 4), date(2026, 1, 6), "0.1"), (date(2026, 1, 7), date(2026, 1, 7), "0.045"))
    daily = twrr_series([(date(2026, 1, day), Decimal(value)) for day, value in ((1, "0"), (2, "0"), (3, "0"), (4, "0.1"), (5, "0.1"), (6, "0.1"), (7, "0.045"))])

    assert portfolio_twrr_returns(steps) == portfolio_twrr_returns(daily)
    observed = {date(2026, 1, 3), date(2026, 1, 5), date(2026, 1, 7)}
    on_observed = portfolio_twrr_returns(steps, observed)
    assert on_observed == portfolio_twrr_returns(daily, observed)
    # The TWRR stays exact across the days dropped: 0 → 0.1 over the 4th-5th, then 0.1 → 0.045.
    assert on_observed[1] == (date(2026, 1, 3), date(2026, 1, 5), date(2026, 1, 7))
    assert on_observed[2] == pytest.approx((0.0, 0.1, -0.05))


def test_the_portfolio_twrr_skips_the_steps_that_have_none_and_starts_at_the_first_that_has_one():
    steps = twrr_steps((date(2026, 1, 1), date(2026, 1, 2), None), (date(2026, 1, 3), date(2026, 1, 4), "0"), (date(2026, 1, 5), date(2026, 1, 6), "0.02"))

    baseline, dates, returns, calendar_days, _annualization, _coverage = portfolio_twrr_returns(steps, {date(2026, 1, 2), date(2026, 1, 5), date(2026, 1, 6)})

    assert baseline == date(2026, 1, 3)
    assert dates == (date(2026, 1, 5), date(2026, 1, 6))  # the 2nd has no TWRR: it is not a day of the series
    assert returns == pytest.approx((0.02, 0.0))
    assert calendar_days == 3


@pytest.mark.parametrize("unknown_on", [(1,), (3,), (5,), (3, 5)], ids=["first", "in-the-middle", "last", "twice"])
@pytest.mark.parametrize("observed", [frozenset(), frozenset({date(2026, 1, 2), date(2026, 1, 4), date(2026, 1, 6)})], ids=["every-day", "observation-days"])
def test_a_day_whose_value_nobody_knows_leaves_no_return_to_read(unknown_on, observed):
    """Wherever it is in the period, quoted or not: that day had a return. The answer names the first one."""
    steps = [PerimeterStep(date=step.date, through=step.through, state=PerimeterState.UNKNOWN, period_return=None, cumulative=None) if step.date.day in unknown_on else step for step in twrr_steps(*((date(2026, 1, day), date(2026, 1, day + 1), "0.01") for day in (1, 3, 5)))]
    with pytest.raises(RiskUnavailableError) as refused:
        portfolio_twrr_returns(steps, observed)
    assert (refused.value.code, refused.value.details) == (RiskErrorCode.UNDEFINED_METRIC, {"first_unknown_day": date(2026, 1, unknown_on[0]).isoformat()})


def test_the_portfolio_twrr_goes_on_across_the_days_it_was_worth_nothing():
    """Unlike an unknown day, a day with nothing held had no return: +10 %, emptied, then from 1.10 to 1.21."""
    steps = twrr_steps((date(2026, 1, 1), date(2026, 1, 1), "0"), (date(2026, 1, 2), date(2026, 1, 2), "0.1"), (date(2026, 1, 3), date(2026, 1, 5), None), (date(2026, 1, 6), date(2026, 1, 6), "0.21"))
    for observed in (frozenset(), frozenset({date(2026, 1, 2), date(2026, 1, 4), date(2026, 1, 6)})):
        _baseline, dates, returns, *_rest = portfolio_twrr_returns(steps, observed)
        assert dates == (date(2026, 1, 2), date(2026, 1, 6))
        assert returns == pytest.approx((0.1, 0.1))


def _january(*days: int) -> frozenset[date]:
    return frozenset(date(2026, 1, day) for day in days)


@pytest.mark.parametrize(
    ("quotes", "quoted_spans", "held", "expected"),
    [
        # 1 is held from the 1st to the 31st; the period goes from the 10th to the 25th
        pytest.param({1: range(1, 32)}, {1: (1, 31)}, {1: (1, 31)}, range(10, 26), id="the-quotes-around-the-period-are-not-its-days"),
        # 2, never held in the period, says when the market was open: 1 may have moved until it is stale, on the 23rd
        pytest.param({1: (5, 15), 2: range(1, 32)}, {1: (5, 15)}, {1: (1, 31)}, (15, 23, 24, 25), id="held-back-from-a-quote-before-the-period"),
        pytest.param({1: (15,), 2: range(1, 32)}, {1: (15, 15)}, {1: (1, 31)}, (*range(10, 16), 23, 24, 25), id="its-first-quote-ever-is-in-the-period"),
        pytest.param({1: (), 2: range(1, 32)}, {1: (1, 2)}, {1: (1, 31)}, range(10, 26), id="stale-when-the-period-starts"),
        pytest.param({1: (), 2: range(1, 32)}, {1: (1, 4)}, {1: (1, 31)}, range(12, 26), id="stale-on-the-third-day-of-the-period"),
        pytest.param({1: (), 2: range(1, 32)}, {}, {1: (1, 31)}, range(10, 26), id="never-quoted"),
        pytest.param({1: (5, 15), 2: range(1, 32)}, {1: (5, 15)}, {1: (1, 12)}, range(13, 26), id="held-back-while-it-was-held"),
        # The slice of 1: 2 is not passed, and only the quote of 1 is left
        pytest.param({1: (5, 15)}, {1: (5, 15)}, {1: (1, 31)}, (15,), id="a-slice-alone"),
        pytest.param({}, {}, {1: (1, 31)}, (), id="no-quote-at-all"),
    ],
)
def test_the_days_a_return_is_read_on(quotes, quoted_spans, held, expected):
    """Days of January 2026, an asset held over one span. A quote is stale from the eighth day after it."""

    def span(days: tuple[int, int]) -> tuple[date, date]:
        return date(2026, 1, days[0]), date(2026, 1, days[1])

    observed = observation_days(
        {asset_id: _january(*days) for asset_id, days in quotes.items()},
        {asset_id: span(days) for asset_id, days in quoted_spans.items()},
        {asset_id: (span(days),) for asset_id, days in held.items()},
        date_from=date(2026, 1, 10),
        date_to=date(2026, 1, 25),
    )
    assert observed == _january(*expected)


def test_a_history_with_a_step_of_seven_centuries_is_read_on_the_observation_days_alone():
    """The year-1 typo: the observed days are read by a lookup in the steps, never a walk of the calendar."""
    steps = twrr_steps((date(1, 1, 3), date(2020, 1, 1), "0"), (date(2020, 1, 2), date(2026, 1, 1), "0.05"))

    baseline, dates, returns, _calendar_days, _annualization, _coverage = portfolio_twrr_returns(steps, {date(2020, 1, 2), date(2025, 6, 2)})

    assert baseline == date(1, 1, 3)
    assert dates == (date(2020, 1, 2), date(2025, 6, 2))
    assert returns == pytest.approx((0.05, 0.0))


def test_the_generic_data_quality_warning_appears_only_when_no_cause_applies():
    # A carried count with no asset to name: degraded, and nothing more specific to say.
    unnamed = DataQualityReport(carried_forward_price_points=3)
    assert unnamed.data_quality_status == DataQualityStatus.CARRIED_FORWARD

    (warning,) = data_quality_warnings(unnamed)

    assert warning.code == "data_quality_degraded"
    assert warning.message_i18n_key == "risk.warnings.data_quality_degraded"
    assert warning.details == {"status": "carried_forward"}
    assert warning.message_params == {}

    # Unusable assets alone: `assets_excluded` already names them, so nothing is added here.
    only_unusable = DataQualityReport(unusable_assets=[DataQualityExcludedAsset(asset_id=4, reason=DataQualityExclusionReason.MISSING_PRICE)])
    assert only_unusable.data_quality_status == DataQualityStatus.PARTIAL
    assert data_quality_warnings(only_unusable) == []


def _unavailable_with(*warnings: RiskWarning, instance_id: str) -> RiskAnalyticResult:
    return RiskAnalyticResult(
        instance_id=instance_id,
        analytic_code="stress",
        status=RiskResultStatus.UNAVAILABLE,
        error=RiskError(code=RiskErrorCode.INSUFFICIENT_HISTORY, message="fixture"),
        warnings=list(warnings),
    )


@pytest.mark.asyncio
async def test_warning_names_come_from_one_lookup_for_the_whole_response():
    names_db = NamesDb({1: "Alpha", 2: "Beta", 3: "Gamma", 5: "Delta"})
    listed = RiskWarning(code="assets_excluded", message="fallback", details={"asset_ids": [2, 1]}, message_i18n_key="risk.warnings.assets_excluded_missing_fx", message_params={"kept": "yes"})
    unkeyed = RiskWarning(code="legacy_code", message="fallback", details={"asset_ids": [5]})
    single = RiskWarning(code="hypothetical_metadata_other_fallback", message="fallback", details={"asset_id": 3}, message_i18n_key="risk.warnings.hypothetical_metadata_other_fallback", message_params={"dimension": "sector"})
    unknown = RiskWarning(code="assets_excluded", message="fallback", details={"asset_ids": [4]}, message_i18n_key="risk.warnings.assets_excluded_missing_price")
    about_no_asset = RiskWarning(code="flat_series", message="fallback", message_i18n_key="risk.warnings.flat_series")
    items = [
        _unavailable_with(listed, unkeyed, instance_id="first"),
        _unavailable_with(single, unknown, about_no_asset, instance_id="second"),
    ]

    first, second = await with_warning_asset_names(names_db, items)

    # Names in the warning's own order, next to the params it already had.
    assert first.warnings[0].message_params == {"kept": "yes", "names": "Beta, Alpha", "count": 2}
    # Without a key the English message is the fallback: left exactly as it was.
    assert first.warnings[1] == unkeyed
    # A single `details.asset_id` is named as well.
    assert second.warnings[0].message_params == {"dimension": "sector", "names": "Gamma", "count": 1}
    # An asset the lookup does not know still reads as something.
    assert second.warnings[1].message_params == {"names": "#4", "count": 1}
    # A keyed warning about no asset in particular gains nothing.
    assert second.warnings[2] == about_no_asset
    # One lookup for the whole response, for the assets of the keyed warnings only.
    assert names_db.lookups == [[1, 2, 3, 4]]
    assert [item.instance_id for item in (first, second)] == ["first", "second"]


@pytest.mark.asyncio
async def test_warning_names_issue_no_query_when_no_warning_needs_them():
    names_db = NamesDb({1: "Alpha"})
    items = [
        _unavailable_with(
            RiskWarning(code="legacy_code", message="fallback", details={"asset_ids": [1]}),
            RiskWarning(code="flat_series", message="fallback", message_i18n_key="risk.warnings.flat_series"),
            instance_id="only",
        )
    ]

    enriched = await with_warning_asset_names(names_db, items)

    assert enriched == items
    assert names_db.lookups == []


# ---------------------------------------------------------------------------
# «Partial» only where the number lost something (developer's decision of 29/09/2026)
#
# A holding that nothing prices is excluded from the per-asset series. In portfolio historical mode
# the primary series is the TWRR of the portfolio, or of its slice, which already values that holding
# at its last trade price. Each analytic declares the series it reads (`RiskAnalytic.series_inputs`):
#   PRIMARY (KPI, VaR, drawdown) reads the TWRR alone — it inherits no exclusion of the scope and is
#     judged on the portfolio's own data quality;
#   PRIMARY_AND_BENCHMARK (comparison) inherits no exclusion either, but its benchmark is prepared on
#     the joint calendar of the scope, so the per-asset data quality stays its own;
#   SCOPE_ASSETS (correlation, and every reader in the current-composition backtest) keeps everything.
# ---------------------------------------------------------------------------

UNPRICED_ASSET_ID = 3
BENCHMARK_ASSET_ID = 9
OBSERVATIONS = 24
PORTFOLIO_TWRR_RETURNS = [round(0.004 * math.sin(index * 0.8) + 0.0005, 10) for index in range(OBSERVATIONS)]
PRICED_RETURNS = {
    1: [round(0.009 * math.sin(index * 0.7) + 0.001, 10) for index in range(OBSERVATIONS)],
    2: [round(0.006 * math.cos(index * 0.45) - 0.0005, 10) for index in range(OBSERVATIONS)],
    BENCHMARK_ASSET_ID: [round(0.007 * math.sin(index * 0.55 + 1.0), 10) for index in range(OBSERVATIONS)],
}
# The four analytics that, in portfolio historical mode, read nothing but the TWRR (and, for
# comparison, a benchmark that is not a scope asset).
TWRR_READERS = {
    "kpi": {"instance_id": "kpi", "analytic_code": "historical_kpi"},
    "var": {"instance_id": "var", "analytic_code": "historical_var"},
    "drawdown": {"instance_id": "drawdown", "analytic_code": "drawdown_summary"},
    "comparison": {"instance_id": "comparison", "analytic_code": "comparison", "parameters": {"comparison_asset_id": BENCHMARK_ASSET_ID}},
}
PRIMARY_READERS = ("kpi", "var", "drawdown")
CORRELATION = {"instance_id": "correlation", "analytic_code": "correlation"}
CONTRIBUTION = {"instance_id": "contribution", "analytic_code": "risk_contribution"}
RISK_RETURN = {"instance_id": "risk_return", "analytic_code": "asset_risk_return"}
SPY = {"instance_id": "spy", "analytic_code": "context_spy"}
# Two ways the per-asset preparation degrades without excluding anything: a benchmark quote carried
# past the staleness threshold, and a date dropped from the joint calendar. Each names its own cause.
JOINT_CALENDAR_DEGRADATIONS = [
    pytest.param({"carried_forward_price_points": 3, "carried_forward_price_asset_ids": [BENCHMARK_ASSET_ID]}, "stale_prices", id="carried-benchmark-price"),
    pytest.param({"incomplete_valuation_ranges": [DateSpan(start=date(2026, 1, 12), end=date(2026, 1, 12))]}, "incomplete_dates", id="dropped-calendar-date"),
]


class _NoRows:
    """A query result without rows, whichever accessor reads it."""

    def all(self) -> list:
        return []

    def fetchall(self) -> list:
        return []

    def first(self) -> None:
        return None

    def one_or_none(self) -> None:
        return None

    def scalar(self) -> None:
        return None

    def scalar_one_or_none(self) -> None:
        return None

    def scalars(self) -> _NoRows:
        return self

    def mappings(self) -> _NoRows:
        return self

    def unique(self) -> _NoRows:
        return self

    def tuples(self) -> _NoRows:
        return self

    def __iter__(self):
        return iter(())


class EmptyRowsDb:
    """A session in which every query finds nothing, and which keeps what it was asked.

    Scope, series and asset lookups are stubbed around it, so what reaches it is whatever else the
    service reads: the warning names and — when an exclusion is a missing price — the one query
    that asks, per asset, whether a provider is assigned and whether any price row exists. What
    "no row" means for that query depends on how it is phrased, so the tests using this double
    assert nothing that hinges on the answer: only which statements were issued, and what does not
    depend on the reason at all.
    """

    def __init__(self) -> None:
        self.statements: list[str] = []

    async def execute(self, statement, *_args, **_kwargs) -> _NoRows:
        self.statements.append(str(statement))
        return _NoRows()

    async def scalars(self, statement, *_args, **_kwargs) -> _NoRows:
        self.statements.append(str(statement))
        return _NoRows()

    async def scalar(self, statement, *_args, **_kwargs) -> None:
        self.statements.append(str(statement))
        return None

    def source_reads(self) -> list[str]:
        """Statements that read the provider assignments or the stored prices."""
        return [statement for statement in self.statements if "asset_provider_assignments" in statement or "price_history" in statement]


def unpriced_holding_report(data_quality: DataQualityReport | None = None) -> PortfolioReportResponse:
    """A portfolio worth 600: 300 and 100 in priced holdings, 100 in one nothing prices, 100 in cash."""
    report = slice_report(
        holdings={1: "300", 2: "100", UNPRICED_ASSET_ID: "100"},
        cash="100",
    )
    return report if data_quality is None else report.model_copy(update={"data_quality": data_quality})


def priced_portfolio_report(**money: str) -> PortfolioReportResponse:
    """A portfolio of priced holdings only (300 and 200), 100 in cash unless told otherwise."""
    return slice_report(holdings={1: "300", 2: "200"}, **({"cash": "100"} | money))


def prepared_with(data_quality: DataQualityReport) -> PreparedAssetSeriesSet:
    """The priced series and the benchmark, with the per-asset data quality `data_quality`."""
    return make_prepared_set(PRICED_RETURNS).model_copy(update={"data_quality": data_quality})


def prepared_without(
    asset_id: int = UNPRICED_ASSET_ID,
    reason: DataQualityExclusionReason | None = DataQualityExclusionReason.MISSING_PRICE,
) -> PreparedAssetSeriesSet:
    """The priced series and the benchmark; `asset_id` is left out for `reason`, or for none recorded."""
    if reason is None:
        return make_prepared_set(PRICED_RETURNS)
    return prepared_with(DataQualityReport(unusable_assets=[DataQualityExcludedAsset(asset_id=asset_id, reason=reason)]))


async def query_unpriced_holding(
    monkeypatch,
    *,
    analytics: list[dict[str, object]],
    mode: str = "historical",
    asset_ids: list[int] | None = None,
    report: PortfolioReportResponse | None = None,
    prepared: PreparedAssetSeriesSet | None = None,
    db: EmptyRowsDb | None = None,
) -> dict[str, RiskAnalyticResult]:
    """Run one portfolio request over the unpriced-holding fixture, whose returns are PORTFOLIO_TWRR_RETURNS; results keyed by instance."""
    service = RiskService(db=db if db is not None else EmptyRowsDb())
    install_portfolio_report(monkeypatch, report if report is not None else unpriced_holding_report(), series=twrr_series(twrr_history(PORTFOLIO_TWRR_RETURNS)))
    install_prepared_series(monkeypatch, prepared if prepared is not None else prepared_without())
    request = slice_request(
        mode=mode,
        asset_ids=asset_ids,
        analytics=analytics,
        start=date(2026, 1, 1),
        end=date(2026, 1, 1) + timedelta(days=OBSERVATIONS),
    )
    response = await service.execute(user_id=7, request=request)
    return {item.instance_id: item for item in response.items}


def exclusion_ids(result: RiskAnalyticResult) -> list[int]:
    return [item.asset_id for item in result.metadata.excluded_assets]


def warning_codes(result: RiskAnalyticResult) -> list[str]:
    return [warning.code for warning in result.warnings]


def warning_causes(result: RiskAnalyticResult) -> list[str]:
    return [warning.details["cause"] for warning in result.warnings if "cause" in warning.details]


def assert_the_exclusion_is_real(correlation: RiskAnalyticResult) -> None:
    """Presence barrier, in the same request: a SCOPE_ASSETS reader still carries the exclusion.

    Without it, every absence asserted about the other results would be vacuous.
    """
    assert correlation.status == RiskResultStatus.PARTIAL
    assert exclusion_ids(correlation) == [UNPRICED_ASSET_ID]
    assert [warning.details["asset_ids"] for warning in correlation.warnings if warning.code == "assets_excluded"] == [[UNPRICED_ASSET_ID]]
    assert UNPRICED_ASSET_ID in {item.asset_id for item in correlation.data_quality.unusable_assets}


@pytest.mark.parametrize("instance_id", PRIMARY_READERS)
@pytest.mark.asyncio
async def test_a_primary_reader_on_the_portfolio_twrr_does_not_inherit_the_exclusions(monkeypatch, instance_id):
    report = unpriced_holding_report()
    results = await query_unpriced_holding(monkeypatch, analytics=[*TWRR_READERS.values(), CORRELATION], report=report)
    assert_the_exclusion_is_real(results["correlation"])

    result = results[instance_id]
    assert result.output is not None, result.error
    assert result.metadata.return_basis == RiskReturnBasis.TWRR
    # The TWRR already values the unpriced holding at its last trade price: nothing was lost.
    assert result.status == RiskResultStatus.OK, warning_codes(result)
    assert "assets_excluded" not in warning_codes(result)
    assert result.metadata.excluded_assets == []
    # Judged on the portfolio's own report, not on per-asset data the TWRR never needed.
    assert result.data_quality == report.data_quality


@pytest.mark.asyncio
async def test_comparison_on_the_portfolio_twrr_is_not_partial_for_a_scope_exclusion_alone(monkeypatch):
    results = await query_unpriced_holding(monkeypatch, analytics=[*TWRR_READERS.values(), CORRELATION])
    assert_the_exclusion_is_real(results["correlation"])

    comparison = results["comparison"]
    assert comparison.output is not None, comparison.error
    assert comparison.metadata.return_basis == RiskReturnBasis.TWRR
    assert comparison.status == RiskResultStatus.OK, warning_codes(comparison)
    assert "assets_excluded" not in warning_codes(comparison)
    assert comparison.metadata.excluded_assets == []
    # Its data quality stays the per-asset one (next test), but the exclusion is not part of it: the
    # excluded holding never entered the joint calendar the benchmark was prepared on.
    assert comparison.data_quality.data_quality_status == DataQualityStatus.OK


@pytest.mark.parametrize(("degradation", "cause"), JOINT_CALENDAR_DEGRADATIONS)
@pytest.mark.asyncio
async def test_a_degraded_joint_calendar_makes_comparison_partial_on_the_twrr(monkeypatch, degradation, cause):
    """The benchmark is prepared on the joint calendar of the scope: what degrades it is comparison's own."""
    results = await query_unpriced_holding(
        monkeypatch,
        analytics=[TWRR_READERS["comparison"]],
        report=priced_portfolio_report(),
        prepared=prepared_with(DataQualityReport(**degradation)),
    )

    comparison = results["comparison"]
    assert comparison.output is not None, comparison.error
    assert comparison.metadata.return_basis == RiskReturnBasis.TWRR
    assert comparison.status == RiskResultStatus.PARTIAL
    assert cause in warning_causes(comparison), warning_codes(comparison)


@pytest.mark.parametrize(("degradation", "cause"), JOINT_CALENDAR_DEGRADATIONS)
@pytest.mark.asyncio
async def test_comparison_on_the_twrr_stays_partial_for_its_calendar_not_for_the_exclusion(monkeypatch, degradation, cause):
    prepared = prepared_with(DataQualityReport(unusable_assets=[DataQualityExcludedAsset(asset_id=UNPRICED_ASSET_ID, reason=DataQualityExclusionReason.MISSING_PRICE)], **degradation))

    results = await query_unpriced_holding(monkeypatch, analytics=[*TWRR_READERS.values(), CORRELATION], prepared=prepared)
    assert_the_exclusion_is_real(results["correlation"])

    comparison = results["comparison"]
    assert comparison.output is not None, comparison.error
    assert comparison.status == RiskResultStatus.PARTIAL
    assert cause in warning_causes(comparison), warning_codes(comparison)
    # Partial for the degraded calendar, not for the holding the TWRR already values.
    assert "assets_excluded" not in warning_codes(comparison)
    assert comparison.metadata.excluded_assets == []
    # Neither is any of it the TWRR's: the primary readers of the same request stay whole.
    for instance_id in PRIMARY_READERS:
        assert results[instance_id].status == RiskResultStatus.OK, (instance_id, warning_codes(results[instance_id]))


@pytest.mark.asyncio
async def test_a_held_benchmark_without_a_series_keeps_its_own_entry_in_the_comparison_data_quality(monkeypatch):
    """Benchmarked against a holding nothing prices, comparison cannot run — and its data quality says why.

    The scope's exclusions leave a comparison's per-asset data quality because the excluded holdings
    never entered the joint calendar its benchmark was prepared on. The benchmark's own entry is the
    exception: it is the reason the comparison is unavailable. Against another benchmark, in the same
    request, the entry is not the comparison's own and is dropped as usual.
    """
    held_benchmark = {"instance_id": "held_benchmark", "analytic_code": "comparison", "parameters": {"comparison_asset_id": UNPRICED_ASSET_ID}}

    results = await query_unpriced_holding(monkeypatch, analytics=[held_benchmark, TWRR_READERS["comparison"], CORRELATION])
    assert_the_exclusion_is_real(results["correlation"])

    unavailable = results["held_benchmark"]
    assert unavailable.status == RiskResultStatus.UNAVAILABLE
    assert unavailable.error.code == RiskErrorCode.DATA_UNAVAILABLE
    assert unavailable.error.details == {"asset_id": UNPRICED_ASSET_ID}
    assert unavailable.metadata.return_basis == RiskReturnBasis.TWRR
    assert UNPRICED_ASSET_ID in {item.asset_id for item in unavailable.data_quality.unusable_assets}

    other = results["comparison"]
    assert other.status == RiskResultStatus.OK, warning_codes(other)
    assert UNPRICED_ASSET_ID not in {item.asset_id for item in other.data_quality.unusable_assets}


@pytest.mark.asyncio
async def test_the_twrr_readers_drop_the_residual_warning_of_the_composition(monkeypatch):
    """The in-transit warning describes the zero-return residual of the composition, which the TWRR never uses.

    Net worth 600 against 500 of holdings and 50 of cash: the other 50 is in transit, so the
    residual (1/6) is not the cash (1/12) and the scope says so.
    """
    residual = "zero_risk_residual_includes_in_transit"
    results = await query_unpriced_holding(
        monkeypatch,
        analytics=[*TWRR_READERS.values(), CORRELATION],
        report=priced_portfolio_report(cash="50", in_transit="50", net_worth="600"),
        prepared=prepared_without(reason=None),
    )

    # Presence barrier: the scope raised it, and a reader of the per-asset series keeps it.
    assert residual in warning_codes(results["correlation"])
    for instance_id in TWRR_READERS:
        result = results[instance_id]
        assert result.metadata.return_basis == RiskReturnBasis.TWRR, instance_id
        assert residual not in warning_codes(result), instance_id
        assert result.status == RiskResultStatus.OK, (instance_id, warning_codes(result))


@pytest.mark.asyncio
async def test_a_degraded_portfolio_still_makes_the_twrr_readers_partial(monkeypatch):
    """The request's exclusion stops counting; the portfolio's own data quality does not."""
    results = await query_unpriced_holding(
        monkeypatch,
        analytics=list(TWRR_READERS.values()),
        report=unpriced_holding_report(DataQualityReport(stale_prices=[_stale_price(1)])),
    )

    assert set(results) == set(TWRR_READERS)
    for instance_id, result in results.items():
        assert result.output is not None, (instance_id, result.error)
        assert result.metadata.return_basis == RiskReturnBasis.TWRR, instance_id
        assert result.status == RiskResultStatus.PARTIAL, instance_id
        assert result.data_quality.data_quality_status != DataQualityStatus.OK, instance_id
        stale = [warning.details["asset_ids"] for warning in result.warnings if warning.details.get("cause") == "stale_prices"]
        assert stale == [[1]], (instance_id, warning_codes(result))


@pytest.mark.asyncio
async def test_on_the_current_composition_every_result_keeps_the_exclusion(monkeypatch):
    """The backtest replays today's weights over the per-asset series: it did lose the holding."""
    analytics = [TWRR_READERS["kpi"], TWRR_READERS["var"], TWRR_READERS["comparison"], CORRELATION, CONTRIBUTION, RISK_RETURN]
    results = await query_unpriced_holding(monkeypatch, mode="current_composition", analytics=analytics)

    for instance_id in ("kpi", "var", "comparison"):
        assert results[instance_id].metadata.return_basis == RiskReturnBasis.CURRENT_COMPOSITION_BACKTEST, instance_id
    assert len(results) == len(analytics)
    for instance_id, result in results.items():
        assert result.output is not None, (instance_id, result.error)
        assert result.status == RiskResultStatus.PARTIAL, instance_id
        assert exclusion_ids(result) == [UNPRICED_ASSET_ID], instance_id
        assert "assets_excluded" in warning_codes(result), instance_id


@pytest.mark.asyncio
async def test_a_sliced_portfolio_does_not_inherit_the_exclusion_in_historical_mode(monkeypatch):
    """The slice's own series values the holding nothing prices, as the portfolio's does."""
    results = await query_unpriced_holding(monkeypatch, asset_ids=[1, UNPRICED_ASSET_ID], analytics=[*TWRR_READERS.values(), CORRELATION])
    assert_the_exclusion_is_real(results.pop("correlation"))

    assert set(results) == set(TWRR_READERS)
    for instance_id, result in results.items():
        assert result.output is not None, (instance_id, result.error)
        assert result.metadata.return_basis == RiskReturnBasis.TWRR, instance_id
        assert result.status == RiskResultStatus.OK, (instance_id, warning_codes(result))
        assert exclusion_ids(result) == [], instance_id
        assert result.metadata.sliced_asset_ids == [1, UNPRICED_ASSET_ID], instance_id


@pytest.mark.parametrize("instance_id", list(TWRR_READERS))
@pytest.mark.asyncio
async def test_a_sliced_historical_result_is_judged_on_the_series_it_consumed(monkeypatch, instance_id):
    """The data quality follows the basis, not the mode: the same slice on its own series does not carry the entry of the
    holding without prices, and replayed at today's weights it does."""
    analytics = [reader for name, reader in TWRR_READERS.items() if name != "drawdown"]
    unusable = {}
    for mode, asked in (("historical", list(TWRR_READERS.values())), ("current_composition", analytics)):
        results = await query_unpriced_holding(monkeypatch, mode=mode, asset_ids=[1, UNPRICED_ASSET_ID], analytics=asked)
        if instance_id in results:
            result = results[instance_id]
            unusable[result.metadata.return_basis] = {item.asset_id for item in result.data_quality.unusable_assets}

    # The drawdown is a measure of the historical mode alone
    replayed = {} if instance_id == "drawdown" else {RiskReturnBasis.CURRENT_COMPOSITION_BACKTEST: {UNPRICED_ASSET_ID}}
    assert unusable == {RiskReturnBasis.TWRR: set(), **replayed}


# `excluded_weight`: Σ weights of the scope assets left without a series. `cash_weight` keeps its
# meaning — the zero-return residual, clamped at zero — and no other number moves. With non-negative
# true cash the excluded part sits inside that residual; with negative true cash the two are not
# nested, and no rule pretends they are.


def install_context_spy(monkeypatch) -> list[RiskExecutionContext]:
    """Serve one more analytic, which records the context the service hands it in any scope and mode."""
    seen: list[RiskExecutionContext] = []

    class ContextSpy(GoodAnalytic):
        analytic_code = "context_spy"
        supported_scopes = (RiskScopeKind.ASSET, RiskScopeKind.ASSET_SET, RiskScopeKind.PORTFOLIO)
        supported_modes = (RiskMode.HISTORICAL, RiskMode.CURRENT_COMPOSITION)
        # The history gate counts the primary series, which a weightless scope lacks. The spy
        # measures nothing, so nothing may keep it from being called.
        min_observations = 0

        def compute(self, params, context):
            seen.append(context)
            return super().compute(params, context)

    registered = RiskAnalyticRegistry.get_plugin
    monkeypatch.setattr(
        RiskAnalyticRegistry,
        "get_plugin",
        classmethod(lambda cls, code: ContextSpy if code == ContextSpy.analytic_code else registered(code)),
    )
    return seen


@pytest.mark.parametrize("mode", ["historical", "current_composition"])
@pytest.mark.asyncio
async def test_the_excluded_weight_is_the_share_of_the_portfolio_left_without_a_series(monkeypatch, mode):
    seen = install_context_spy(monkeypatch)
    prepared = make_prepared_set(PRICED_RETURNS).model_copy(
        update={
            "data_quality": DataQualityReport(
                unusable_assets=[
                    DataQualityExcludedAsset(asset_id=3, reason=DataQualityExclusionReason.MISSING_PRICE),
                    DataQualityExcludedAsset(asset_id=4, reason=DataQualityExclusionReason.MISSING_FX),
                ]
            )
        }
    )

    await query_unpriced_holding(
        monkeypatch,
        mode=mode,
        analytics=[SPY],
        report=slice_report(holdings={1: "300", 2: "100", 3: "100", 4: "50"}, cash="50"),
        prepared=prepared,
    )

    (context,) = seen
    assert {item.asset_id for item in context.excluded_assets} == {3, 4}
    # Whatever the reason: 150 of a 600 portfolio lost its series.
    assert context.excluded_weight == pytest.approx(150 / 600, abs=1e-12)
    # `cash_weight` keeps its meaning — the whole zero-return residual — and holds the excluded part.
    assert context.cash_weight == pytest.approx(200 / 600, abs=1e-12)
    assert context.cash_weight - context.excluded_weight == pytest.approx(50 / 600, abs=1e-12)


@pytest.mark.asyncio
async def test_a_slice_counts_its_excluded_holding_against_the_slice(monkeypatch):
    seen = install_context_spy(monkeypatch)

    await query_unpriced_holding(monkeypatch, mode="current_composition", asset_ids=[1, UNPRICED_ASSET_ID], analytics=[SPY])

    (context,) = seen
    assert [item.asset_id for item in context.excluded_assets] == [UNPRICED_ASSET_ID]
    # The slice is 100% of itself (300 + 100) and holds no true cash: its whole residual is the
    # excluded holding, so the two weights meet at the bound.
    assert context.excluded_weight == pytest.approx(0.25, abs=1e-12)
    assert context.cash_weight == pytest.approx(0.25, abs=1e-12)


@pytest.mark.parametrize(
    "scope",
    [
        pytest.param({"kind": "asset_set", "asset_ids": [1, 2, UNPRICED_ASSET_ID]}, id="asset-set"),
        pytest.param({"kind": "asset", "asset_id": UNPRICED_ASSET_ID}, id="asset"),
    ],
)
@pytest.mark.asyncio
async def test_a_scope_without_weights_has_no_excluded_weight(monkeypatch, scope):
    seen = install_context_spy(monkeypatch)
    service = RiskService(db=EmptyRowsDb())
    install_prepared_series(monkeypatch, prepared_without())

    await service.execute(
        user_id=7,
        request=RiskQueryRequest.model_validate(
            {
                "scope": scope,
                "date_range": {"start": "2026-01-01", "end": "2026-01-25"},
                "target_currency": "EUR",
                "mode": "historical",
                "analytics": [SPY],
            }
        ),
    )

    (context,) = seen
    assert [item.asset_id for item in context.excluded_assets] == [UNPRICED_ASSET_ID]
    assert context.excluded_weight == 0.0


@pytest.mark.asyncio
async def test_with_negative_true_cash_the_excluded_weight_is_not_nested_in_the_residual(monkeypatch):
    """Net worth 500 against 600 of holdings (true cash -100); the 200 that nothing prices is excluded.

    Weights 0.8 and 0.4: the residual left by the priced holding is 0.2, the excluded weight 0.4.
    Both are stated as they are, and the result is produced.
    """
    seen = install_context_spy(monkeypatch)

    results = await query_unpriced_holding(
        monkeypatch,
        mode="current_composition",
        analytics=[SPY],
        report=slice_report(holdings={1: "400", UNPRICED_ASSET_ID: "200"}, cash="-100"),
    )

    assert results["spy"].output is not None, results["spy"].error
    (context,) = seen
    assert [item.asset_id for item in context.excluded_assets] == [UNPRICED_ASSET_ID]
    assert dict(context.weights) == pytest.approx({1: 0.8, UNPRICED_ASSET_ID: 0.4})
    assert context.cash_weight == pytest.approx(0.2, abs=1e-12)
    assert context.excluded_weight == pytest.approx(0.4, abs=1e-12)


@pytest.mark.asyncio
async def test_contribution_and_risk_return_name_the_excluded_weight_inside_cash(monkeypatch):
    results = await query_unpriced_holding(monkeypatch, mode="current_composition", analytics=[CONTRIBUTION, RISK_RETURN])

    for instance_id in ("contribution", "risk_return"):
        result = results[instance_id]
        assert result.output is not None, (instance_id, result.error)
        assert exclusion_ids(result) == [UNPRICED_ASSET_ID], instance_id
        # 100 of 600 has no series; with 100 of true cash, the zero-return residual is 200 — true
        # cash is not negative here, so the excluded part sits inside the residual.
        assert result.output.cash_weight == pytest.approx(2 / 6, abs=1e-12), instance_id
        assert result.output.excluded_weight == pytest.approx(1 / 6, abs=1e-12), instance_id
        assert result.output.excluded_weight <= result.output.cash_weight, instance_id

    # The versions that publish `excluded_weight`: a zero must be told apart from a server that predates the field.
    # `asset_risk_return` is at 1.2.0 since k6 (06/10/2026), which adds each point's own Sharpe and Sortino.
    # `risk_contribution` is at 1.3.0 since RN-15 (16/11/2026): N_eff weighs the priced positions on themselves.
    # F-6 of 1.5: both add what the page derived — `risk_contribution` 1.5.0, `asset_risk_return` 1.5.0.
    # `asset_risk_return` is at 1.6.0 since it also answers in historical mode (1.5, Trajectory),
    # and at 1.7.0 since a period's last move is an observation there.
    assert results["contribution"].metadata.algorithm_version == "1.5.0"
    assert results["risk_return"].metadata.algorithm_version == "1.11.0"


# Captured on `8e8e282c9`, before `excluded_weight` existed, from exactly the current-composition
# inputs of `query_unpriced_holding`. Publishing the split must not move any of them. The relative
# tolerance only absorbs BLAS differences in `np.cov` between machines.
GOLDEN_REL = 1e-12
GOLDEN_CONTRIBUTION = {
    "portfolio_volatility": 0.06237752322585717,
    "cash_weight": 0.33333333333333337,
    # RN-15 (16/11/2026, developer's Q8 a) moved this one on purpose: the weights 0.5 and 1/6 are renormalized on the
    # measured part (0.75, 0.25), cash out of the denominator — 1 / (0.75² + 0.25²) = 1.6, no longer 3.6.
    "effective_number_of_assets": 1.6,
    "diversification_ratio": 1.1846014602790187,
    "weight": [0.5, 0.16666666666666666],
    "marginal_contribution": [0.11643684887967204, 0.02495459271612689],
    "component_contribution": [0.05821842443983602, 0.004159098786021148],
    "percentage_contribution": [0.9333237587686538, 0.06667624123134612],
}
GOLDEN_RISK_RETURN = {
    "portfolio_volatility": 0.06298800939876324,
    "portfolio_expected_annual_return": 0.29920378381701246,
    "cash_weight": 0.33333333333333337,
    "weight": [0.5, 0.16666666666666666],
    "volatility": [0.11952753719204096, 0.08477241903551005],
    "expected_annual_return": [0.6995987272083334, -0.32355274133333334],
}


@pytest.mark.asyncio
async def test_publishing_the_excluded_weight_moves_no_other_number(monkeypatch):
    analytics = [CONTRIBUTION, RISK_RETURN]
    results = await query_unpriced_holding(monkeypatch, mode="current_composition", analytics=analytics)
    contribution = results["contribution"].output
    risk_return = results["risk_return"].output

    # One field more, none less (and the cash it leaves, held_cash_weight, F-6 of 1.5).
    assert set(contribution.model_dump()) - {"excluded_weight", "held_cash_weight", "volatility_reduction", "diversification_ceiling"} == {"kind", "portfolio_volatility", "cash_weight", "items", "effective_number_of_assets", "diversification_ratio"}
    assert set(risk_return.model_dump()) - {"excluded_weight", "held_cash_weight", "capital_market_line_slope"} == {"kind", "portfolio_volatility", "portfolio_expected_annual_return", "cash_weight", "items"}

    assert [item.asset_id for item in contribution.items] == [1, 2]
    for field in ("portfolio_volatility", "cash_weight", "effective_number_of_assets", "diversification_ratio"):
        assert getattr(contribution, field) == pytest.approx(GOLDEN_CONTRIBUTION[field], rel=GOLDEN_REL), field
    # RN-15: with a holding left out for want of prices and cash in the scope, N_eff counts the priced positions only.
    assert contribution.effective_number_of_assets <= len(contribution.items)
    for field in ("weight", "marginal_contribution", "component_contribution", "percentage_contribution"):
        assert [getattr(item, field) for item in contribution.items] == pytest.approx(GOLDEN_CONTRIBUTION[field], rel=GOLDEN_REL), field

    assert [item.asset_id for item in risk_return.items] == [1, 2]
    for field in ("portfolio_volatility", "portfolio_expected_annual_return", "cash_weight"):
        assert getattr(risk_return, field) == pytest.approx(GOLDEN_RISK_RETURN[field], rel=GOLDEN_REL), field
    for field in ("weight", "volatility", "expected_annual_return"):
        assert [getattr(item, field) for item in risk_return.items] == pytest.approx(GOLDEN_RISK_RETURN[field], rel=GOLDEN_REL), field

    # And the reason no number may move: an excluded holding weighs exactly as the same money in
    # cash would (G6). Same portfolio, the unpriced 100 held as cash instead, nothing excluded.
    as_cash = await query_unpriced_holding(
        monkeypatch,
        mode="current_composition",
        analytics=analytics,
        report=slice_report(holdings={1: "300", 2: "100"}, cash="200"),
        prepared=prepared_without(reason=None),
    )
    for instance_id in ("contribution", "risk_return"):
        assert as_cash[instance_id].status == RiskResultStatus.OK, (instance_id, warning_codes(as_cash[instance_id]))
        assert results[instance_id].output.model_dump(exclude={"excluded_weight", "held_cash_weight"}) == as_cash[instance_id].output.model_dump(exclude={"excluded_weight", "held_cash_weight"}), instance_id
        # Only the split of the residual tells them apart (F-6 of 1.5): the unpriced holding is not cash.
        unpriced, cash = results[instance_id].output, as_cash[instance_id].output
        assert unpriced.held_cash_weight == pytest.approx(cash.held_cash_weight - unpriced.excluded_weight, abs=1e-12), instance_id


# ---------------------------------------------------------------------------
# k6 through the service (agreed with the Dashboard owner on 06/10/2026). The arithmetic is pinned on
# the plugins (`test_risk_analytics.py`); what only the request path adds is pinned here: the two
# rates reach `asset_risk_return` from the request and come back in its metadata, a warning about
# undefined ratios gets the names its sentence lists, and `comparison` measures each priced holding of
# the composition held today — never the benchmark, never a holding left without a series.
# ---------------------------------------------------------------------------


class NamedRowsDb(EmptyRowsDb):
    """`EmptyRowsDb`, except that the warning-name lookup finds the display names it is given."""

    def __init__(self, names: dict[int, str]) -> None:
        super().__init__()
        self.names = names

    async def execute(self, statement, *args, **kwargs):
        if "display_name" not in str(statement):
            return await super().execute(statement, *args, **kwargs)
        self.statements.append(str(statement))
        (requested,) = statement.compile().params.values()
        return _Rows([(asset_id, self.names[asset_id]) for asset_id in requested if asset_id in self.names])


# One holding that moves but never loses (a Sharpe, no Sortino), one that never moves (neither).
RATIO_HOLDINGS = {
    1: [round(0.002 + 0.0015 * math.cos(index * 0.7), 10) for index in range(OBSERVATIONS)],
    2: [0.0015] * OBSERVATIONS,
}


@pytest.mark.asyncio
async def test_risk_return_takes_the_rates_from_the_request_and_names_the_holdings_whose_ratios_are_undefined(monkeypatch):
    db = NamedRowsDb({1: "Steady Gainer", 2: "Flat Note", BENCHMARK_ASSET_ID: "Benchmark"})
    prepared = make_prepared_set({**RATIO_HOLDINGS, BENCHMARK_ASSET_ID: PRICED_RETURNS[BENCHMARK_ASSET_ID]})
    analytic = {**RISK_RETURN, "parameters": {"risk_free_annual_rate": 0.03, "target_annual_return": 0.0}}

    results = await query_unpriced_holding(monkeypatch, mode="current_composition", analytics=[analytic], report=priced_portfolio_report(), prepared=prepared, db=db)

    result = results["risk_return"]
    assert result.output is not None, result.error
    assert result.metadata.params == {"risk_free_annual_rate": 0.03, "target_annual_return": 0.0}
    assert result.metadata.risk_free == RiskFreeReference(annual_rate=0.03, source="analytic_param", currency="EUR")
    items = {item.asset_id: item for item in result.output.items}
    assert sorted(items) == [1, 2]
    assert items[1].sharpe == pytest.approx(annualized_sharpe(RATIO_HOLDINGS[1], result.metadata.annualization_factor, annual_risk_free_rate=0.03), rel=1e-12)
    assert (items[1].sortino, items[2].sharpe, items[2].sortino) == (None, None, None)
    # The holdings each sentence lists, by name, in the order of the points.
    named = {warning.code: warning for warning in result.warnings if warning.code in {"sharpe_undefined", "sortino_undefined"}}
    assert named["sharpe_undefined"].message_i18n_key == "risk.warnings.sharpe_undefined_assets"
    assert named["sharpe_undefined"].message_params == {"names": "Flat Note", "count": 1}
    assert named["sortino_undefined"].message_i18n_key == "risk.warnings.sortino_undefined_assets"
    assert named["sortino_undefined"].message_params == {"names": "Steady Gainer, Flat Note", "count": 2}


@pytest.mark.asyncio
async def test_comparison_measures_each_priced_holding_of_today_but_not_the_held_benchmark_nor_the_unpriced_one(monkeypatch):
    """A portfolio worth 600: 300 and 100 priced, 100 nothing prices, 50 in the benchmark itself, 50 in cash.

    In `current_composition` every holding sits on the request's joint calendar with the benchmark, so
    each pairing is the date match and each figure the plain metric of the two series.
    """
    report = slice_report(holdings={1: "300", 2: "100", UNPRICED_ASSET_ID: "100", BENCHMARK_ASSET_ID: "50"}, cash="50")

    results = await query_unpriced_holding(monkeypatch, mode="current_composition", analytics=[TWRR_READERS["comparison"], CONTRIBUTION], report=report)

    comparison = results["comparison"]
    assert comparison.output is not None, comparison.error
    # Presence barrier, in the same request: the benchmark is a priced holding of the scope, and the
    # unpriced one was left out — so both absences below are the comparison's own doing.
    contribution = results["contribution"]
    assert contribution.output is not None, contribution.error
    assert sorted(item.asset_id for item in contribution.output.items) == [1, 2, BENCHMARK_ASSET_ID]
    assert exclusion_ids(comparison) == [UNPRICED_ASSET_ID]
    assert comparison.metadata.comparison_asset_id == BENCHMARK_ASSET_ID
    benchmark = PRICED_RETURNS[BENCHMARK_ASSET_ID]
    assert [item.asset_id for item in comparison.output.items] == [1, 2]
    for item in comparison.output.items:
        assert item.beta == pytest.approx(beta(PRICED_RETURNS[item.asset_id], benchmark), rel=1e-12), item.asset_id
        assert item.correlation == pytest.approx(pearson_correlation(PRICED_RETURNS[item.asset_id], benchmark), rel=1e-12), item.asset_id


# An undefined ratio's warning degrades its result, as `historical_kpi`'s `sharpe_undefined` does: a figure
# the reader expects is missing, so the result is `partial` (developer's decision of 06/10/2026). Every
# case runs on a clean report with nothing excluded, so the warnings are the only thing that can make the
# result partial; and each case isolates one warning, so a single warning that stopped degrading shows.
FLAT_GAINING = [0.0015] * OBSERVATIONS  # no volatility and no downside: neither ratio
FLAT_LOSING = [-0.0005] * OBSERVATIONS  # no volatility, but a downside: a Sortino and no Sharpe
NEVER_LOSING = RATIO_HOLDINGS[1]  # moves, never loses: a Sharpe and no Sortino


def holding_beside(second_holding: list[float]) -> PreparedAssetSeriesSet:
    """Holding 1 (gains and losses, every ratio defined) beside `second_holding`, and the benchmark."""
    return make_prepared_set({1: PRICED_RETURNS[1], 2: second_holding, BENCHMARK_ASSET_ID: PRICED_RETURNS[BENCHMARK_ASSET_ID]})


@pytest.mark.parametrize(
    ("second_holding", "undefined"),
    [
        pytest.param(PRICED_RETURNS[2], {}, id="every-ratio-defined"),
        pytest.param(FLAT_GAINING, {"sharpe_undefined": [2], "sortino_undefined": [2]}, id="a-flat-holding"),
        pytest.param(FLAT_LOSING, {"sharpe_undefined": [2]}, id="only-the-sharpe-undefined"),
        pytest.param(NEVER_LOSING, {"sortino_undefined": [2]}, id="only-the-sortino-undefined"),
    ],
)
@pytest.mark.asyncio
async def test_an_undefined_ratio_makes_the_risk_return_partial(monkeypatch, second_holding, undefined):
    results = await query_unpriced_holding(monkeypatch, mode="current_composition", analytics=[RISK_RETURN], report=priced_portfolio_report(), prepared=holding_beside(second_holding))

    result = results["risk_return"]
    assert result.output is not None, result.error
    # Nothing else can make it partial: no exclusion, a clean report, and no warning but the ratios'.
    assert result.metadata.excluded_assets == []
    assert result.data_quality.data_quality_status == DataQualityStatus.OK
    assert sorted((warning.code, warning.details.get("asset_ids")) for warning in result.warnings) == sorted(undefined.items())
    assert result.status == (RiskResultStatus.PARTIAL if undefined else RiskResultStatus.OK)
    assert all(warning.degrades_result for warning in result.warnings)


@pytest.mark.parametrize(
    ("second_holding", "undefined_correlation"),
    [
        pytest.param(PRICED_RETURNS[2], [], id="every-holding-measured"),
        pytest.param(FLAT_GAINING, [2], id="a-flat-holding"),
    ],
)
@pytest.mark.asyncio
async def test_a_holding_without_a_correlation_makes_the_comparison_partial(monkeypatch, second_holding, undefined_correlation):
    results = await query_unpriced_holding(monkeypatch, mode="current_composition", analytics=[TWRR_READERS["comparison"]], report=priced_portfolio_report(), prepared=holding_beside(second_holding))

    comparison = results["comparison"]
    assert comparison.output is not None, comparison.error
    assert comparison.metadata.excluded_assets == []
    assert comparison.data_quality.data_quality_status == DataQualityStatus.OK
    # The portfolio's own figures and the benchmark's ratios are defined: the per-holding warning is the only one.
    assert None not in (comparison.output.beta, comparison.output.correlation, comparison.output.comparison_sharpe, comparison.output.comparison_sortino)
    expected = [("comparison_correlation_undefined", "risk.warnings.comparison_correlation_undefined_assets", undefined_correlation)] if undefined_correlation else []
    assert [(warning.code, warning.message_i18n_key, warning.details.get("asset_ids")) for warning in comparison.warnings] == expected
    assert comparison.status == (RiskResultStatus.PARTIAL if undefined_correlation else RiskResultStatus.OK)
    assert all(warning.degrades_result for warning in comparison.warnings)


# `no_price_source`: an asset excluded for a missing price that has no provider assigned AND no price
# row at all — never priced, and nothing will price it: a permanent state. A source that returned
# nothing, or manual prices outside the period, stay `missing_price` (occasional). The two facts are
# read in one query per request, and only when some exclusion is a missing price.


def test_an_asset_nothing_can_price_gets_a_sentence_of_its_own():
    warnings = assets_excluded_warnings(
        (
            RiskExcludedAsset(asset_id=7, reason="no_price_source"),
            RiskExcludedAsset(asset_id=5, reason="missing_price"),
            RiskExcludedAsset(asset_id=8, reason="no_price_source"),
        )
    )

    by_reason = {warning.details["reason"]: warning for warning in warnings}
    assert len(warnings) == len(by_reason) == 2
    permanent = by_reason["no_price_source"]
    assert permanent.code == "assets_excluded"
    assert permanent.message_i18n_key == "risk.warnings.assets_excluded_no_price_source"
    assert permanent.details == {"asset_ids": [7, 8], "reason": "no_price_source"}
    # The occasional cause keeps its own sentence.
    assert by_reason["missing_price"].message_i18n_key == "risk.warnings.assets_excluded_missing_price"


@pytest.mark.asyncio
async def test_a_missing_price_is_qualified_by_one_statement_that_asks_both_facts(monkeypatch):
    """Two analytics, one exclusion to qualify: one read for the request, asking provider and prices at once.

    Which reason the empty answer leads to depends on how the query is phrased, so it is pinned on
    stored rows (`test_risk_exclusion_reasons.py`), not here.
    """
    db = EmptyRowsDb()

    results = await query_unpriced_holding(monkeypatch, db=db, mode="current_composition", analytics=[CORRELATION, CONTRIBUTION])

    assert all(exclusion_ids(result) == [UNPRICED_ASSET_ID] for result in results.values())
    (read,) = db.source_reads()
    assert "asset_provider_assignments" in read and "price_history" in read, read


@pytest.mark.parametrize(
    ("reason", "expected"),
    [
        pytest.param(DataQualityExclusionReason.MISSING_FX, "missing_fx", id="missing-fx"),
        pytest.param(DataQualityExclusionReason.INVALID_CURRENCY, "invalid_currency", id="invalid-currency"),
        pytest.param(DataQualityExclusionReason.ZERO_PRICE, "zero_price", id="zero-price"),
        pytest.param(None, "insufficient_history", id="no-return-series"),
    ],
)
@pytest.mark.asyncio
async def test_only_a_missing_price_can_become_a_missing_price_source(monkeypatch, reason, expected):
    """An exclusion for any other cause keeps its reason, and gives no cause to read the price sources."""
    db = EmptyRowsDb()

    results = await query_unpriced_holding(monkeypatch, db=db, mode="current_composition", analytics=[CORRELATION], prepared=prepared_without(reason=reason))

    assert [(item.asset_id, item.reason) for item in results["correlation"].metadata.excluded_assets] == [(UNPRICED_ASSET_ID, expected)]
    assert db.source_reads() == [], db.statements


# ---------------------------------------------------------------------------
# The correlation of a scope without any series: there is nothing to correlate, which is a property of the data and not a
# failure. It answers as the analytics beside it do. With one series or more it always answers with the matrix.
# ---------------------------------------------------------------------------

#: What preparing no asset, or assets without a usable series, gives.
NO_SERIES = PreparedAssetSeriesSet(requested_range=DateRangeModel(start=date(2026, 1, 1), end=date(2026, 1, 21)), target_currency="EUR", fx_fingerprint="0" * 64)


def assert_no_series_to_correlate(correlation: RiskAnalyticResult) -> None:
    """Unavailable for want of observations, with the minimum the analytic declares, and no output."""
    assert correlation.error is not None, correlation.status
    assert (correlation.status, correlation.error.code) == (RiskResultStatus.UNAVAILABLE, RiskErrorCode.INSUFFICIENT_HISTORY), correlation.error
    assert correlation.error.details == {"observations": 0, "required": RiskAnalyticRegistry.get_plugin("correlation").min_observations}
    assert correlation.output is None


@pytest.mark.parametrize(
    ("mode", "sibling"),
    [
        pytest.param("current_composition", CONTRIBUTION, id="todays-holdings"),
        pytest.param("historical", TWRR_READERS["kpi"], id="history"),
    ],
)
@pytest.mark.asyncio
async def test_the_correlation_of_a_portfolio_without_holdings_is_unavailable_as_its_siblings_are(monkeypatch, mode, sibling):
    install_portfolio_report(monkeypatch, slice_report(holdings={}))
    install_prepared_series(monkeypatch, NO_SERIES)

    response = await RiskService(db=EmptyRowsDb()).execute(user_id=7, request=slice_request(mode=mode, analytics=[CORRELATION, sibling]))

    correlation, beside = response.items
    assert (beside.status, beside.error.code) == (RiskResultStatus.UNAVAILABLE, RiskErrorCode.INSUFFICIENT_HISTORY), "precondition: the analytic beside it is refused for its history"
    assert_no_series_to_correlate(correlation)


@pytest.mark.parametrize("mode", ["current_composition", "historical"])
@pytest.mark.asyncio
async def test_a_benchmark_beside_an_empty_portfolio_is_no_series_of_it(monkeypatch, mode):
    """The comparison brings the benchmark's series into the prepared set; the correlation counts those of the scope."""
    prepared = make_prepared_set({BENCHMARK_ASSET_ID: PRICED_RETURNS[BENCHMARK_ASSET_ID]})
    assert prepared.n_observations >= RiskAnalyticRegistry.get_plugin("correlation").min_observations, "precondition: the benchmark alone would pass the minimum"
    install_portfolio_report(monkeypatch, slice_report(holdings={}))
    install_prepared_series(monkeypatch, prepared)

    response = await RiskService(db=EmptyRowsDb()).execute(user_id=7, request=slice_request(mode=mode, analytics=[TWRR_READERS["comparison"], CORRELATION]))

    assert_no_series_to_correlate(response.items[1])


def asset_set_request(asset_ids: list[int], analytics: list[dict[str, object]]) -> RiskQueryRequest:
    return RiskQueryRequest.model_validate(
        {
            "scope": {"kind": "asset_set", "asset_ids": asset_ids},
            "date_range": {"start": "2026-01-01", "end": "2026-01-21"},
            "target_currency": "EUR",
            "mode": "historical",
            "analytics": analytics,
        }
    )


@pytest.mark.asyncio
async def test_the_correlation_of_a_set_of_assets_without_series_is_unavailable(monkeypatch):
    install_prepared_series(monkeypatch, NO_SERIES)

    response = await RiskService(db=EmptyRowsDb()).execute(user_id=7, request=asset_set_request([1, 2], [CORRELATION, {"instance_id": "kpi", "analytic_code": "asset_set_kpi"}]))

    correlation, beside = response.items
    assert (beside.status, beside.error.code) == (RiskResultStatus.UNAVAILABLE, RiskErrorCode.INSUFFICIENT_HISTORY), "precondition: the analytic beside it is refused for its history"
    assert_no_series_to_correlate(correlation)


@pytest.mark.asyncio
async def test_a_series_too_short_to_correlate_keeps_its_matrix(monkeypatch):
    """One observation, fewer than any minimum: the matrix says so in its cell, the request is not refused."""
    install_prepared_series(monkeypatch, make_prepared_set({1: [0.01]}))

    response = await RiskService(db=EmptyRowsDb()).execute(user_id=7, request=asset_set_request([1], [CORRELATION]))

    (correlation,) = response.items
    assert correlation.error is None and correlation.output is not None, correlation.error
    assert [(cell.row_asset_id, cell.column_asset_id, cell.value, cell.observations, cell.status) for cell in correlation.output.cells] == [(1, 1, None, 1, RiskValueStatus.INSUFFICIENT)]
    assert "insufficient_pair_history" in warning_codes(correlation)


# ---------------------------------------------------------------------------
# The contributions to risk of a portfolio without any series of its own: nothing carries risk, so nothing is measured. A
# comparison in the same request brings the benchmark's series into the prepared set, which is not the portfolio's.
# ---------------------------------------------------------------------------

BENCHMARK_ALONE = {BENCHMARK_ASSET_ID: PRICED_RETURNS[BENCHMARK_ASSET_ID]}


async def query_contribution(monkeypatch, *, report: PortfolioReportResponse, prepared: PreparedAssetSeriesSet, compared: bool) -> RiskAnalyticResult:
    """`risk_contribution` over today's holdings, alone or with a comparison before it in the same request."""
    results = await query_unpriced_holding(monkeypatch, mode="current_composition", analytics=[TWRR_READERS["comparison"], CONTRIBUTION] if compared else [CONTRIBUTION], report=report, prepared=prepared)
    return results["contribution"]


def assert_too_few_observations_to_contribute(contribution: RiskAnalyticResult, observations: int) -> None:
    """Unavailable, with the observations counted and the minimum the analytic declares, and no output."""
    assert contribution.error is not None, (contribution.status, contribution.output)
    assert (contribution.status, contribution.error.code) == (RiskResultStatus.UNAVAILABLE, RiskErrorCode.INSUFFICIENT_HISTORY), contribution.error
    assert contribution.error.details == {"observations": observations, "required": RiskAnalyticRegistry.get_plugin("risk_contribution").min_observations}
    assert contribution.output is None


@pytest.mark.asyncio
async def test_an_empty_portfolio_has_no_contributions_whatever_it_is_compared_with(monkeypatch):
    prepared = make_prepared_set(BENCHMARK_ALONE)
    assert prepared.n_observations >= RiskAnalyticRegistry.get_plugin("risk_contribution").min_observations, "precondition: the benchmark alone would pass the minimum"

    contribution = await query_contribution(monkeypatch, report=slice_report(holdings={}), prepared=prepared, compared=True)

    assert_too_few_observations_to_contribute(contribution, 0)


@pytest.mark.asyncio
async def test_a_portfolio_of_one_unpriced_holding_has_no_contributions_and_still_names_it(monkeypatch):
    """The answer beside a comparison is the one without it: the same refusal, the same holding left out."""
    report = slice_report(holdings={UNPRICED_ASSET_ID: "100"})
    missing = DataQualityReport(unusable_assets=[DataQualityExcludedAsset(asset_id=UNPRICED_ASSET_ID, reason=DataQualityExclusionReason.MISSING_PRICE)])

    alone = await query_contribution(monkeypatch, report=report, prepared=NO_SERIES.model_copy(update={"data_quality": missing}), compared=False)
    compared = await query_contribution(monkeypatch, report=report, prepared=make_prepared_set(BENCHMARK_ALONE).model_copy(update={"data_quality": missing}), compared=True)

    assert_too_few_observations_to_contribute(alone, 0)
    assert exclusion_ids(alone) == [UNPRICED_ASSET_ID], "precondition: without a comparison the refusal names the holding"
    assert_too_few_observations_to_contribute(compared, 0)
    assert compared.metadata.excluded_assets == alone.metadata.excluded_assets
    assert compared.warnings == alone.warnings
    assert compared.data_quality.unusable_assets == alone.data_quality.unusable_assets


@pytest.mark.asyncio
async def test_a_comparison_leaves_the_contributions_of_the_holdings_as_they_are(monkeypatch):
    """One holding, on the calendar of its benchmark."""
    report, held = slice_report(holdings={1: "300"}, cash="100"), {1: PRICED_RETURNS[1]}

    alone = await query_contribution(monkeypatch, report=report, prepared=make_prepared_set(held), compared=False)
    compared = await query_contribution(monkeypatch, report=report, prepared=make_prepared_set(held | BENCHMARK_ALONE), compared=True)

    assert (compared.status, [item.asset_id for item in compared.output.items]) == (RiskResultStatus.OK, [1]), compared.error
    assert compared.output.portfolio_volatility > 0
    said = {"metadata": {"computed_at"}}
    assert compared.model_dump(exclude=said) == alone.model_dump(exclude=said)


@pytest.mark.asyncio
async def test_a_holding_with_a_short_series_is_held_to_the_minimum_beside_a_comparison(monkeypatch):
    returns = {asset_id: PRICED_RETURNS[asset_id][:5] for asset_id in (1, BENCHMARK_ASSET_ID)}

    contribution = await query_contribution(monkeypatch, report=slice_report(holdings={1: "300"}, cash="100"), prepared=make_prepared_set(returns), compared=True)

    assert_too_few_observations_to_contribute(contribution, 5)


# ---------------------------------------------------------------------------
# The portfolio TWRR is read on observation days (decisions of 30/09/2026 and 22/12/2026)
#
# The TWRR has a point every calendar day by construction. It is read only on the days an asset held
# that day has a genuine quote and, on a day in cash alone, on the days an asset held at some time in the
# period has one; the return between two consecutive observation days is chain-linked from the cumulative
# TWRR, so none of it is lost. What moved the value after the last observation day is told on the day it last
# moved, one more observation (23/12/2026). In these tests every holding is held for the whole period
# (`install_held_history`), so the days are the union of the holdings' `quote_dates`; purchases, sales and
# cash days are in `test_portfolio_twrr_new_money.py`. A benchmark's quotes do not count. Without any held
# quote date (only unpriced holdings, or synthetic series built without quote dates) the TWRR keeps every
# calendar day, as before.
# ---------------------------------------------------------------------------

OBSERVATION_START = date(2026, 1, 5)  # a Monday: the TWRR baseline, and itself a quote date
OBSERVATION_SPAN = 34  # to Sunday 8 February: five weeks
OBSERVATION_END = OBSERVATION_START + timedelta(days=OBSERVATION_SPAN)
# The TWRR moves every calendar day, weekends included, so a reading that drops a day instead of
# chain-linking across it loses something measurable. It moves on the last Sunday too, after the last weekday:
# an ordinary book does not (`test_risk_closing_move.py`).
DAILY_TWRR = [round(0.003 * math.sin(index * 0.9) + 0.0004, 10) for index in range(OBSERVATION_SPAN)]
EVERY_DAY = [OBSERVATION_START + timedelta(days=offset) for offset in range(OBSERVATION_SPAN + 1)]
WEEKDAYS = [day for day in EVERY_DAY if day.weekday() < 5]
HELD_RETURNS = {
    1: [round(0.008 * math.sin(index * 0.6) + 0.0006, 10) for index in range(OBSERVATION_SPAN)],
    2: [round(0.005 * math.cos(index * 0.4) - 0.0002, 10) for index in range(OBSERVATION_SPAN)],
}
BENCHMARK_RETURNS = [round(0.006 * math.sin(index * 0.5 + 0.3), 10) for index in range(OBSERVATION_SPAN)]


def with_quote_dates(prepared: PreparedAssetSeriesSet, quote_dates: dict[int, list[date]]) -> PreparedAssetSeriesSet:
    """The same prepared set, each series declaring the genuine quote dates it came from."""
    series = [PreparedAssetSeries.model_validate({**item.model_dump(), "quote_dates": quote_dates.get(item.valuations.asset_id, [])}) for item in prepared.series]
    return prepared.model_copy(update={"series": series})


def twrr_read_on(observation_days: list[date]) -> tuple[list[date], list[float]]:
    """The TWRR read on `observation_days` after the baseline, and on the last day it moved after them, if it did: dates, and
    chain-linked period returns."""
    cumulative = {point_date: float(value) for point_date, value in twrr_history(DAILY_TWRR, start=OBSERVATION_START)}
    days = [OBSERVATION_START, *[day for day in observation_days if day > OBSERVATION_START]]
    days += [day for day in EVERY_DAY if day > days[-1] and cumulative[day] != cumulative[day - timedelta(days=1)]][-1:]
    return days[1:], [(1 + cumulative[current]) / (1 + cumulative[previous]) - 1 for previous, current in zip(days, days[1:], strict=False)]


async def observe_the_portfolio_twrr(
    monkeypatch,
    *,
    holdings: dict[int, str],
    prepared: PreparedAssetSeriesSet,
    analytics: tuple[dict[str, object], ...] = (SPY,),
) -> tuple[RiskExecutionContext, dict[str, RiskAnalyticResult]]:
    """One historical request on the whole portfolio, its holdings held for the whole period: the context the spy saw, and the results by instance."""
    seen = install_context_spy(monkeypatch)

    async def no_holiday_table() -> frozenset[date]:
        return frozenset()

    # Never the real build here: these tests are about what the service does with the quote dates.
    monkeypatch.setattr(risk_service_module, "ensure_market_holidays", no_holiday_table, raising=False)
    service = RiskService(db=EmptyRowsDb())
    install_portfolio_report(monkeypatch, slice_report(holdings=holdings, cash="100"), series=twrr_series(twrr_history(DAILY_TWRR, start=OBSERVATION_START)))
    install_prepared_series(monkeypatch, prepared)
    response = await service.execute(user_id=7, request=slice_request(mode="historical", analytics=list(analytics), start=OBSERVATION_START, end=OBSERVATION_END))
    (context,) = seen
    return context, {item.instance_id: item for item in response.items}


@pytest.mark.asyncio
async def test_the_portfolio_twrr_is_read_only_on_the_days_a_held_asset_is_quoted(monkeypatch):
    prepared = with_quote_dates(make_prepared_set(HELD_RETURNS, baseline=OBSERVATION_START), {1: WEEKDAYS, 2: WEEKDAYS})

    context, results = await observe_the_portfolio_twrr(monkeypatch, holdings={1: "300", 2: "200"}, prepared=prepared, analytics=(SPY, TWRR_READERS["kpi"]))

    dates, returns = twrr_read_on(WEEKDAYS)
    # The weekdays after the baseline Monday, and the Sunday that closes the period: the value moved after the last Friday.
    assert dates == [*WEEKDAYS[1:], OBSERVATION_END] and OBSERVATION_END.weekday() == 6
    assert len(dates) == 25
    assert context.primary_observed_days == frozenset(WEEKDAYS[1:])
    assert context.primary_return_basis == RiskReturnBasis.TWRR
    assert context.primary_baseline_date == OBSERVATION_START
    assert list(context.primary_return_dates) == dates
    # Monday's return spans the weekend: (1 + cumulative on Monday) / (1 + cumulative on Friday) − 1.
    assert dates[dates.index(date(2026, 1, 12)) - 1] == date(2026, 1, 9)
    assert list(context.primary_returns) == pytest.approx(returns, rel=1e-12, abs=1e-15)
    # Chain-linked, the TWRR stays exact: the returns compound to its growth over the whole period, to its last day.
    cumulative = dict(twrr_history(DAILY_TWRR, start=OBSERVATION_START))
    assert math.prod(1 + value for value in context.primary_returns) == pytest.approx((1 + float(cumulative[OBSERVATION_END])) / (1 + float(cumulative[OBSERVATION_START])), rel=1e-12)
    assert context.n_observations == len(dates)
    assert context.calendar_days == OBSERVATION_SPAN  # Monday 5 January to Sunday 8 February
    assert context.annualization_factor == pytest.approx(len(dates) * 365 / OBSERVATION_SPAN)
    # Observations over observation days, the closing one included — not over calendar days, which would read 25/34.
    assert context.coverage == pytest.approx(1.0)

    kpi = results["kpi"]
    assert kpi.output is not None, kpi.error
    assert kpi.metadata.n_observations == len(dates)
    assert kpi.metadata.annualization_factor == pytest.approx(len(dates) * 365 / OBSERVATION_SPAN)
    assert kpi.metadata.coverage == pytest.approx(1.0)
    assert kpi.metadata.analyzed_range == DateRangeModel(start=date(2026, 1, 6), end=OBSERVATION_END)


@pytest.mark.asyncio
async def test_a_benchmark_quote_does_not_make_an_observation_day(monkeypatch):
    held_holiday = date(2026, 1, 14)  # a Wednesday the held assets' exchange is closed
    held_days = [day for day in WEEKDAYS if day != held_holiday]
    prepared = with_quote_dates(
        make_prepared_set({**HELD_RETURNS, BENCHMARK_ASSET_ID: BENCHMARK_RETURNS}, baseline=OBSERVATION_START),
        {1: held_days, 2: held_days, BENCHMARK_ASSET_ID: EVERY_DAY},
    )

    context, _results = await observe_the_portfolio_twrr(monkeypatch, holdings={1: "300", 2: "200"}, prepared=prepared, analytics=(SPY, TWRR_READERS["comparison"]))

    # Neither the benchmark's weekends nor its Wednesday are observations: Thursday chain-links from Tuesday. The last
    # Sunday is one because the portfolio's own value moved on it: the benchmark is quoted on the Saturday before too.
    dates, returns = twrr_read_on(held_days)
    assert held_holiday not in context.primary_return_dates
    assert [day for day in context.primary_return_dates if day.weekday() > 4] == [OBSERVATION_END]
    assert list(context.primary_return_dates) == dates
    assert list(context.primary_returns) == pytest.approx(returns, rel=1e-12, abs=1e-15)
    assert context.annualization_factor == pytest.approx(len(dates) * 365 / OBSERVATION_SPAN)


@pytest.mark.asyncio
async def test_the_comparison_keeps_the_benchmark_moves_between_two_observation_days(monkeypatch):
    """Benchmark returns on days no holding is quoted are compounded into the next pair, not dropped.

    Each TWRR return spans the days since the previous observation day; the benchmark's return over the
    same span is its own returns dated inside it, compounded. A date-by-date match paired Thursday's
    TWRR, which spans the held holiday, with the benchmark's Thursday move alone.
    """
    held_holiday = date(2026, 1, 14)  # a Wednesday the held assets' exchange is closed
    held_days = [day for day in WEEKDAYS if day != held_holiday]
    prepared = with_quote_dates(
        make_prepared_set({**HELD_RETURNS, BENCHMARK_ASSET_ID: BENCHMARK_RETURNS}, baseline=OBSERVATION_START),
        {1: held_days, 2: held_days, BENCHMARK_ASSET_ID: EVERY_DAY},
    )

    _context, results = await observe_the_portfolio_twrr(monkeypatch, holdings={1: "300", 2: "200"}, prepared=prepared, analytics=(SPY, TWRR_READERS["comparison"]))

    comparison = results["comparison"]
    assert comparison.output is not None, comparison.error
    dates, _returns = twrr_read_on(held_days)
    own = dict(zip(EVERY_DAY[1:], BENCHMARK_RETURNS, strict=True))

    def benchmark_move(start: date, end: date) -> float:
        return math.prod(1 + value for day, value in own.items() if start < day <= end) - 1

    cumulative = {point.date: point.comparison_cumulative_return for point in comparison.output.series}
    assert list(cumulative) == dates
    # Thursday pairs with the benchmark's Wednesday and Thursday: its move on the held holiday is kept...
    assert (1 + cumulative[date(2026, 1, 15)]) / (1 + cumulative[date(2026, 1, 13)]) - 1 == pytest.approx(benchmark_move(date(2026, 1, 13), date(2026, 1, 15)), rel=1e-12)
    # ...and so are its weekends: Monday pairs with Saturday, Sunday and Monday.
    assert (1 + cumulative[date(2026, 1, 12)]) / (1 + cumulative[date(2026, 1, 9)]) - 1 == pytest.approx(benchmark_move(date(2026, 1, 9), date(2026, 1, 12)), rel=1e-12)
    # Over the window the benchmark returns what it returned, from the TWRR's baseline to the last observation.
    assert cumulative[dates[-1]] == pytest.approx(benchmark_move(OBSERVATION_START, dates[-1]), rel=1e-12)
    assert comparison.output.observations == comparison.metadata.n_observations == len(dates)
    assert comparison.metadata.coverage == pytest.approx(1.0)
    assert comparison.metadata.annualization_factor == pytest.approx(len(dates) * 365 / (dates[-1] - OBSERVATION_START).days)


@pytest.mark.asyncio
async def test_each_holding_meets_the_benchmark_on_the_joint_calendar_not_over_the_twrr_observation_spans(monkeypatch):
    """The reading chosen for k6 (06/10/2026): a holding is paired with the benchmark on the joint calendar.

    Holdings and benchmark were prepared together, so a holding pairs with the benchmark date for date,
    and its beta and correlation are the plain metrics of the two prepared series. The portfolio's own
    TWRR is read on observation days only, and its pairs compound the benchmark over those spans.
    Reading the holdings over the same spans was the other candidate. On this fixture it gives other
    numbers, which is the positive control that lets this pin tell the two readings apart.
    """
    held_holiday = date(2026, 1, 14)  # a Wednesday the held assets' exchange is closed
    held_days = [day for day in WEEKDAYS if day != held_holiday]
    prepared = with_quote_dates(
        make_prepared_set({**HELD_RETURNS, BENCHMARK_ASSET_ID: BENCHMARK_RETURNS}, baseline=OBSERVATION_START),
        {1: held_days, 2: held_days, BENCHMARK_ASSET_ID: EVERY_DAY},
    )

    context, results = await observe_the_portfolio_twrr(monkeypatch, holdings={1: "300", 2: "200"}, prepared=prepared, analytics=(SPY, TWRR_READERS["comparison"]))

    # Premise: a historical TWRR, read on fewer days than the joint calendar the holdings sit on.
    assert context.primary_return_basis == RiskReturnBasis.TWRR
    assert list(prepared.joint_return_dates) == EVERY_DAY[1:]
    assert list(context.primary_return_dates) == twrr_read_on(held_days)[0]
    assert len(context.primary_return_dates) < len(prepared.joint_return_dates)

    def over_twrr_spans(returns: list[float]) -> list[float]:
        """`returns`, dated on the joint calendar, compounded over each span between two TWRR observation days."""
        own = dict(zip(EVERY_DAY[1:], returns, strict=True))
        starts = [context.primary_baseline_date, *context.primary_return_dates[:-1]]
        return [math.prod(1 + value for day, value in own.items() if start < day <= end) - 1 for start, end in zip(starts, context.primary_return_dates, strict=True)]

    expected: dict[int, tuple[float, float]] = {}
    for asset_id, returns in HELD_RETURNS.items():
        joint = (beta(returns, BENCHMARK_RETURNS), pearson_correlation(returns, BENCHMARK_RETURNS))
        spanned = (beta(over_twrr_spans(returns), over_twrr_spans(BENCHMARK_RETURNS)), pearson_correlation(over_twrr_spans(returns), over_twrr_spans(BENCHMARK_RETURNS)))
        # Positive control: the two readings are different numbers here, so the pin below can tell them apart.
        assert spanned[0] != pytest.approx(joint[0], rel=1e-3), (asset_id, spanned, joint)
        assert spanned[1] != pytest.approx(joint[1], rel=1e-3), (asset_id, spanned, joint)
        expected[asset_id] = joint

    comparison = results["comparison"]
    assert comparison.output is not None, comparison.error
    assert [item.asset_id for item in comparison.output.items] == [1, 2]
    for item in comparison.output.items:
        assert item.beta == pytest.approx(expected[item.asset_id][0], rel=1e-12), item.asset_id
        assert item.correlation == pytest.approx(expected[item.asset_id][1], rel=1e-12), item.asset_id


@pytest.mark.asyncio
async def test_the_benchmark_ratios_are_annualized_with_the_comparison_own_factor(monkeypatch):
    """The benchmark's Sharpe and Sortino use the factor of the pairs they are measured on (K7, 06/10/2026).

    The comparison annualizes over its own pairs, `len(pairs) * 365 / days since the first pair's span
    start`, and its volatility and expected return already do. On the joint-calendar fixture above
    that factor equals the context's — the TWRR's, which `require_annualization_factor` hands back — so
    a ratio annualized with the request's factor would read the same there. Here the benchmark is
    listed two days into the window: the TWRR still observes those two days (the held assets were
    quoted on them, though the joint calendar starts after), the comparison cannot pair them, and the
    two factors part. Only the comparison's own factor keeps the benchmark on its own line,
    `sharpe * volatility == expected - f * rf_p`.
    """
    listing = date(2026, 1, 7)  # the benchmark's first close, so the joint calendar's baseline
    offset = (listing - OBSERVATION_START).days
    benchmark_days = [day for day in EVERY_DAY if day > listing]  # the joint calendar's return dates
    held_holiday = date(2026, 1, 14)  # a Wednesday the held assets' exchange is closed
    held_days = [day for day in WEEKDAYS if day != held_holiday]
    prepared = with_quote_dates(
        make_prepared_set({**{asset_id: returns[offset:] for asset_id, returns in HELD_RETURNS.items()}, BENCHMARK_ASSET_ID: BENCHMARK_RETURNS[offset:]}, baseline=listing),
        {1: held_days, 2: held_days, BENCHMARK_ASSET_ID: benchmark_days},
    )
    rf, target = 0.03, 0.05
    comparison_request = {**TWRR_READERS["comparison"], "parameters": {**TWRR_READERS["comparison"]["parameters"], "risk_free_annual_rate": rf, "target_annual_return": target}}

    context, results = await observe_the_portfolio_twrr(monkeypatch, holdings={1: "300", 2: "200"}, prepared=prepared, analytics=(SPY, comparison_request))

    comparison = results["comparison"]
    assert comparison.output is not None, comparison.error
    factor = comparison.metadata.annualization_factor
    # The pairs, computed here: the TWRR dates the benchmark can answer, the first span opening at its
    # listing and every later one at the previous TWRR date.
    assert context.primary_return_basis == RiskReturnBasis.TWRR
    assert [day for day in context.primary_return_dates if day <= listing] == [date(2026, 1, 6), listing]
    paired_dates = [day for day in context.primary_return_dates if day > listing]
    own = dict(zip(benchmark_days, BENCHMARK_RETURNS[offset:], strict=True))
    starts = [listing, *paired_dates[:-1]]
    benchmark_pairs = [math.prod(1 + value for day, value in own.items() if start < day <= end) - 1 for start, end in zip(starts, paired_dates, strict=True)]
    assert comparison.output.observations == len(paired_dates)
    assert factor == pytest.approx(len(paired_dates) * 365 / (paired_dates[-1] - listing).days, rel=1e-12)
    # Positive control: here the comparison's factor is neither the context's, which the request's
    # factor would be, nor the prepared calendar's.
    assert factor != pytest.approx(context.annualization_factor, rel=1e-3)
    assert factor != pytest.approx(prepared.annualization_factor, rel=1e-3)

    output = comparison.output
    period_rate = math.expm1(math.log1p(rf) / factor)
    line = output.comparison_expected_annual_return - factor * period_rate
    assert output.comparison_sharpe * output.comparison_volatility == pytest.approx(line, rel=1e-12, abs=1e-15)
    # ...a line a Sharpe annualized with the context's factor would miss, so the identity can tell the two apart.
    assert annualized_sharpe(benchmark_pairs, context.annualization_factor, annual_risk_free_rate=rf) * output.comparison_volatility != pytest.approx(line, rel=1e-6)
    # The Sortino is measured on the same pairs with the same factor, and charged the target.
    assert output.comparison_sortino == pytest.approx(annualized_sortino(benchmark_pairs, factor, annual_target_return=target), rel=1e-12)


@pytest.mark.parametrize(
    ("holdings", "held_returns"),
    [
        pytest.param({UNPRICED_ASSET_ID: "300"}, {}, id="only-an-unpriced-holding"),
        pytest.param({1: "300", 2: "200"}, HELD_RETURNS, id="held-series-without-quote-dates"),
    ],
)
@pytest.mark.asyncio
async def test_without_any_held_quote_date_the_twrr_keeps_every_calendar_day(monkeypatch, holdings, held_returns):
    # The benchmark is quoted on weekdays only: were its dates taken for the scope's, the weekends would go.
    prepared = with_quote_dates(make_prepared_set({**held_returns, BENCHMARK_ASSET_ID: BENCHMARK_RETURNS}, baseline=OBSERVATION_START), {BENCHMARK_ASSET_ID: WEEKDAYS})
    if not held_returns:
        prepared = prepared.model_copy(update={"data_quality": DataQualityReport(unusable_assets=[DataQualityExcludedAsset(asset_id=UNPRICED_ASSET_ID, reason=DataQualityExclusionReason.MISSING_PRICE)])})

    context, _results = await observe_the_portfolio_twrr(monkeypatch, holdings=holdings, prepared=prepared, analytics=(SPY, TWRR_READERS["comparison"]))

    dates, returns = twrr_read_on(EVERY_DAY)
    assert list(context.primary_return_dates) == dates
    assert context.n_observations == OBSERVATION_SPAN
    assert context.annualization_factor == pytest.approx(365.0)
    assert list(context.primary_returns) == pytest.approx(returns, rel=1e-12, abs=1e-15)


@pytest.mark.asyncio
async def test_a_day_any_held_asset_is_quoted_is_an_observation(monkeypatch):
    # A held crypto is quoted on weekends: the union of the held quote dates keeps every day.
    prepared = with_quote_dates(make_prepared_set(HELD_RETURNS, baseline=OBSERVATION_START), {1: WEEKDAYS, 2: EVERY_DAY})

    context, _results = await observe_the_portfolio_twrr(monkeypatch, holdings={1: "300", 2: "200"}, prepared=prepared)

    dates, _returns = twrr_read_on(EVERY_DAY)
    assert list(context.primary_return_dates) == dates
    assert context.n_observations == OBSERVATION_SPAN


@pytest.mark.asyncio
async def test_the_first_twrr_point_is_the_baseline_even_on_a_day_nothing_held_is_quoted(monkeypatch):
    """A range that opens on a holiday is measured from its opening, not from the first quote after it.

    The first TWRR point is always kept as the baseline (developer's decision of 30/09/2026): only the
    points after it are read on observation days. Here the baseline Monday is a holiday of the held
    assets' exchange, so Tuesday's return chain-links from Monday's cumulative TWRR.
    """
    held_days = [day for day in WEEKDAYS if day != OBSERVATION_START]
    prepared = with_quote_dates(make_prepared_set(HELD_RETURNS, baseline=OBSERVATION_START), {1: held_days, 2: held_days})

    context, _results = await observe_the_portfolio_twrr(monkeypatch, holdings={1: "300", 2: "200"}, prepared=prepared)

    dates, returns = twrr_read_on(held_days)
    assert OBSERVATION_START not in held_days  # nothing held is quoted on the baseline
    assert context.primary_baseline_date == OBSERVATION_START
    assert list(context.primary_return_dates) == dates
    assert dates[0] == date(2026, 1, 6)
    assert list(context.primary_returns) == pytest.approx(returns, rel=1e-12, abs=1e-15)
    assert context.n_observations == len(dates) == len(held_days) + 1  # and the Sunday the value last moved on
    assert context.calendar_days == OBSERVATION_SPAN


# --------------------------------------------------------------------------- #
# RN-11 (Q14, D383): an analysis that starts later than the period asked for says so.
#
# The preparation knows it — `baseline_inside_requested_range` when no complete day lies before
# the requested start, `short_history:<id>` for each asset with no point before it — and kept it
# to itself (`PreparedAssetSeriesSet.warnings`, read by nobody). The results built on the prepared
# series now carry it as two warnings, not degrading: the day the analysis really starts (the
# analysed range's start) and the assets whose history begins inside the period. A start on a
# Saturday raises nothing: the Friday before is a complete day before the start. The TWRR readers
# of a historical portfolio measure another series and do not carry them (out of RN-11).
# --------------------------------------------------------------------------- #

LATE_START_WARNINGS = ["baseline_inside_requested_range", "short_history:1", "short_history:4"]


def test_a_late_start_reaches_the_context_as_two_warnings():
    prepared = make_prepared_set({1: [0.01, -0.02, 0.015], 4: [0.0, 0.01, -0.01]}).model_copy(update={"warnings": LATE_START_WARNINGS})
    request = RiskQueryRequest.model_validate(
        {
            "scope": {"kind": "asset_set", "asset_ids": [1, 4]},
            "date_range": {"start": "2025-12-15", "end": prepared.requested_range.end.isoformat()},
            "target_currency": "EUR",
            "mode": "historical",
            "analytics": [{"instance_id": "kpi", "analytic_code": "asset_set_kpi"}],
        }
    )
    context = build_execution_context(request=request, scope_inputs=scope_inputs((1, 4)), prepared=prepared)
    by_code = {warning.code: warning for warning in context.execution_warnings}

    late = by_code.get("analysis_starts_late")
    assert late is not None, f"the late start stayed inside the preparation: {sorted(by_code)}"
    assert late.message_i18n_key == "risk.warnings.analysis_starts_late"
    assert late.message_params == {"start": prepared.effective_range.start.isoformat()}
    assert late.details == {"start": prepared.effective_range.start.isoformat(), "requested_start": "2025-12-15"}
    assert late.degrades_result is False

    short = by_code.get("short_history")
    assert short is not None, f"the assets with a short history are not named: {sorted(by_code)}"
    assert short.message_i18n_key == "risk.warnings.short_history"
    assert short.details["asset_ids"] == [1, 4]
    assert short.degrades_result is False


def test_no_late_start_no_warning():
    prepared = make_prepared_set({1: [0.01, -0.02, 0.015]})
    request = RiskQueryRequest.model_validate(
        {
            "scope": {"kind": "asset_set", "asset_ids": [1]},
            "date_range": {"start": prepared.requested_range.start.isoformat(), "end": prepared.requested_range.end.isoformat()},
            "target_currency": "EUR",
            "mode": "historical",
            "analytics": [{"instance_id": "kpi", "analytic_code": "asset_set_kpi"}],
        }
    )
    context = build_execution_context(request=request, scope_inputs=scope_inputs((1,)), prepared=prepared)
    assert {"analysis_starts_late", "short_history"}.isdisjoint(warning.code for warning in context.execution_warnings)


@pytest.mark.asyncio
async def test_the_twrr_readers_leave_out_the_late_start_of_the_per_asset_series(monkeypatch):
    """The TWRR of a historical portfolio is another series: the per-asset preparation's start says nothing of it."""
    results = await query_unpriced_holding(
        monkeypatch,
        analytics=[*TWRR_READERS.values(), CORRELATION],
        prepared=prepared_without(reason=None).model_copy(update={"warnings": ["baseline_inside_requested_range"]}),
    )

    # Presence barrier: a reader of the per-asset series carries it.
    assert "analysis_starts_late" in warning_codes(results["correlation"])
    for instance_id in TWRR_READERS:
        assert results[instance_id].metadata.return_basis == RiskReturnBasis.TWRR, instance_id
        assert "analysis_starts_late" not in warning_codes(results[instance_id]), instance_id


# --------------------------------------------------------------------------- #
# RN-16 (developer's Q4 c, 16/11/2026): the simulation is estimated on its own history — all the common history, never
# the page's period — and the rest of the request keeps the period.
# --------------------------------------------------------------------------- #


def _facts(first_quote: date | None) -> PriceWindowFacts:
    return PriceWindowFacts(first_quote=first_quote, last_quote=first_quote, last_quote_before_start=None, quotes_in_window=0, first_quote_ever=first_quote, last_quote_ever=first_quote)


def test_the_simulation_window_starts_the_day_after_the_latest_first_quote():
    end = date(2026, 11, 17)
    window = simulation_window({1: date(2021, 3, 1), 2: date(2023, 6, 15)}, end=end)

    # The day after: the latest starter has its price on the baseline day the first return is measured from.
    assert (window.start, window.end) == (date(2023, 6, 16), end)
    assert simulation_window({}, end=end) is None


def test_the_simulation_window_keeps_the_most_recent_days_the_price_budget_allows():
    """J-50: one preparation builds at most MAX_BULK_ITEM_DAYS per-day points over every asset — the window starts as
    late as that needs, instead of refusing (the page's refusal names a shorter period, which the simulation has not)."""
    end = date(2026, 11, 17)
    first_days = {asset_id: date(1990, 1, 2) for asset_id in range(1, 101)}

    window = simulation_window(first_days, end=end)

    per_asset = MAX_BULK_ITEM_DAYS // 100
    assert window.end == end
    assert (end - window.start).days + 2 == per_asset
    # Counted as the preparation counts it — from the day before the start, the baseline it loads, to the end.
    assert 100 * ((end - (window.start - timedelta(days=1))).days + 1) <= MAX_BULK_ITEM_DAYS


def test_the_simulation_window_of_one_holding_stays_in_the_calendar():
    """The price budget of one holding is a million days, more than the calendar holds before today: the window keeps
    the holding's own history instead of computing a start before year 1 (found by RN-16b, on one holding taking part)."""
    end = date(2026, 11, 17)

    window = simulation_window({1: date(1990, 1, 2)}, end=end)

    assert (window.start, window.end) == (date(1990, 1, 3), end)


@pytest.mark.asyncio
async def test_the_simulation_reads_its_own_window_and_the_rest_of_the_request_the_period(monkeypatch):
    page = DateRangeModel(start=date(2026, 1, 2), end=date(2026, 1, 21))
    page_prepared = make_prepared_set({1: [0.01, -0.01] * 10, 2: [0.005, -0.002] * 10})
    simulation_prepared = make_prepared_set({1: [0.01, -0.01] * 30, 2: [0.005, -0.002] * 30}, baseline=date(2023, 6, 15))
    prepared_ranges: list[DateRangeModel] = []
    seen: dict[str, object] = {}

    async def fake_scope(_db, **_kwargs):
        return ScopeInputs(
            requested_asset_ids=(1, 2),
            weights={1: 0.6, 2: 0.4},
            asset_values={1: Decimal("60"), 2: Decimal("40")},
            cash_weight=0.0,
            scope_value=Decimal("100"),
            portfolio_report=None,
            data_quality=DataQualityReport(),
            warnings=(),
            broker_ids=(3,),
            composition_as_of=page.end,
        )

    async def fake_assets(_db, asset_ids):
        return set(asset_ids)

    async def fake_prepare(_db, **kwargs):
        prepared_ranges.append(kwargs["date_range"])
        return page_prepared if kwargs["date_range"] == page else simulation_prepared

    async def fake_facts(_db, **kwargs):
        seen["facts_assets"] = tuple(kwargs["asset_ids"])
        return {1: _facts(date(2021, 3, 1)), 2: _facts(date(2023, 6, 14))}

    async def capture_execute(self, params, context):
        seen["simulation_series"] = context.prepared_series
        seen["requested_range"] = context.requested_range
        raise RiskUnavailableError("captured", code=RiskErrorCode.DATA_UNAVAILABLE)

    async def serve_holidays() -> frozenset[date]:
        return frozenset()

    monkeypatch.setattr(risk_service_module, "load_scope_inputs", fake_scope)
    monkeypatch.setattr(risk_service_module, "load_existing_asset_ids", fake_assets)
    monkeypatch.setattr(risk_service_module, "prepare_asset_series", fake_prepare)
    monkeypatch.setattr(risk_simulation_window_module, "prepare_asset_series", fake_prepare)
    monkeypatch.setattr(risk_simulation_window_module, "load_price_window_facts", fake_facts)
    monkeypatch.setattr(risk_service_module, "ensure_market_holidays", serve_holidays)
    monkeypatch.setattr(SimulationAnalytic, "execute", capture_execute)

    response = await RiskService(db=EmptyRowsDb()).execute(
        user_id=7,
        request=RiskQueryRequest.model_validate(
            {
                "scope": {"kind": "portfolio", "broker_ids": [3]},
                "date_range": {"start": page.start.isoformat(), "end": page.end.isoformat()},
                "target_currency": "EUR",
                "mode": "current_composition",
                "composition_policy": "current_buy_and_hold",
                "analytics": [{"instance_id": "simulation", "analytic_code": "simulation", "parameters": {"horizon_days": 30, "path_count": 256}}],
            }
        ),
    )

    assert prepared_ranges[0] == page
    (window,) = prepared_ranges[1:]
    assert (window.start, window.end) == (date(2023, 6, 15), latest_range_end())
    assert seen["facts_assets"] == (1, 2)
    # The plugin got the simulation's own series, never the page's.
    assert seen["simulation_series"] is simulation_prepared
    # RN-16c: and its own window as the context's range — the end the amber line counts the history to (today), never
    # the page's 2026-01-21.
    assert seen["requested_range"] == window
    assert response.items[0].error.message == "captured"


# --------------------------------------------------------------------------- #
# RN-16b (developer's Q7 «per ora B», 17/11/2026; the consultant's rule): a holding with less history than the horizon
# stays out of the simulation, its weight counted as cash, and the page names it; when none reaches the horizon, all
# take part (Q4 c's amber line). The one place that decides is `simulation_participants`.
# --------------------------------------------------------------------------- #

END = date(2026, 11, 17)


def test_a_holding_with_less_history_than_the_horizon_stays_out_and_the_others_take_part():
    first_days = {asset_id: date(2015, 1, 2) for asset_id in range(1, 11)} | {11: date(2026, 9, 15), 12: None}

    chosen = simulation_participants(first_days, horizon_days=365, end=END)

    assert chosen.taking_part == tuple(range(1, 11))
    assert chosen.short == (11,)
    assert chosen.never_quoted == (12,)


def test_when_no_holding_reaches_the_horizon_every_quoted_one_takes_part():
    """Point 3: B leaves out only beside holdings that reach the horizon; with none, it is Q4 c with its amber line."""
    chosen = simulation_participants({1: date(2026, 9, 15), 2: date(2026, 10, 1), 3: None}, horizon_days=365, end=END)

    assert (chosen.taking_part, chosen.short, chosen.never_quoted) == ((1, 2), (), (3,))


def test_a_history_as_long_as_the_horizon_takes_part():
    """Point 2: history ≥ horizon, in calendar days (end − first useful day), the amber line's own measure."""
    exactly = END - timedelta(days=365)
    chosen = simulation_participants({1: date(2015, 1, 2), 2: exactly, 3: exactly + timedelta(days=1)}, horizon_days=365, end=END)

    assert chosen.taking_part == (1, 2)
    assert chosen.short == (3,)


def test_a_shorter_horizon_lets_the_late_holding_back_in():
    """Point 7: the horizon decides, so changing it decides again — a holding listed two months ago is in at 30 days."""
    first_days = {1: date(2015, 1, 2), 2: date(2026, 9, 15)}

    assert simulation_participants(first_days, horizon_days=365, end=END).short == (2,)
    assert simulation_participants(first_days, horizon_days=30, end=END).taking_part == (1, 2)


def test_one_asset_is_never_left_out():
    """Point 6: on the Asset Detail the only holding is the scope — short, it takes part (point 3)."""
    chosen = simulation_participants({7: date(2026, 9, 15)}, horizon_days=365, end=END)

    assert (chosen.taking_part, chosen.short) == ((7,), ())


def test_a_holding_s_first_useful_day_is_the_later_of_its_first_price_and_its_first_rate():
    """Point 1: a price with no rate into the page's currency is not a usable day yet."""
    assert first_useful_day(date(2010, 1, 4), date(2024, 3, 1)) == date(2024, 3, 1)
    assert first_useful_day(date(2024, 3, 1), date(2010, 1, 4)) == date(2024, 3, 1)
    assert first_useful_day(date(2024, 3, 1), None) == date(2024, 3, 1)
    assert first_useful_day(None, date(2010, 1, 4)) is None


def _weighted_scope(weights: dict[int, float]) -> ScopeInputs:
    return ScopeInputs(
        requested_asset_ids=tuple(sorted(weights)),
        weights=weights,
        asset_values={asset_id: Decimal(str(weight * 100)) for asset_id, weight in weights.items()},
        cash_weight=0.0,
        scope_value=Decimal("100"),
        portfolio_report=None,
        data_quality=DataQualityReport(),
        warnings=(),
        broker_ids=(3,),
        composition_as_of=END,
    )


#: The windows the simulation's preparation was asked for, by the last `_simulation_context`.
prepared_windows: list[DateRangeModel] = []


async def _simulation_context(monkeypatch, *, weights: dict[int, float], first_quotes: dict[int, date | None], horizon_days: int = 365, currencies: dict[int, str] | None = None, fx_first: dict[str, date] | None = None, history_start: date | None = None, history_end: date | None = None):
    prepared_ids: list[tuple[int, ...]] = []
    prepared_windows.clear()

    async def fake_facts(_db, **kwargs):
        return {asset_id: replace(_facts(first_quotes[asset_id]), currency=(currencies or {}).get(asset_id, "EUR")) for asset_id in kwargs["asset_ids"]}

    async def fake_fx(_db, *, currencies, target_currency):
        return {currency: (fx_first or {}).get(currency) for currency in currencies}

    async def fake_prepare(_db, **kwargs):
        prepared_ids.append(tuple(kwargs["asset_ids"]))
        prepared_windows.append(kwargs["date_range"])
        # A holding never quoted has no series: the preparation leaves it out, as it does with no prices.
        return make_prepared_set({asset_id: [0.01, -0.005] * 20 for asset_id in kwargs["asset_ids"] if first_quotes.get(asset_id) is not None}, baseline=date(2025, 1, 2))

    monkeypatch.setattr(risk_simulation_window_module, "load_price_window_facts", fake_facts)
    monkeypatch.setattr(risk_simulation_window_module, "first_fx_rate_dates", fake_fx)
    monkeypatch.setattr(risk_simulation_window_module, "prepare_asset_series", fake_prepare)
    request = RiskQueryRequest.model_validate(
        {
            "scope": {"kind": "portfolio", "broker_ids": [3]},
            "date_range": {"start": "2026-01-02", "end": "2026-01-21"},
            "target_currency": "EUR",
            "mode": "current_composition",
            "composition_policy": "current_buy_and_hold",
            "analytics": [{"instance_id": "simulation", "analytic_code": "simulation", "parameters": {"horizon_days": horizon_days, "path_count": 256}}],
        }
    )
    context = await risk_simulation_window_module.prepare_simulation_context(EmptyRowsDb(), request=request, scope_inputs=_weighted_scope(weights), never_priced_asset_ids=frozenset(), horizon_days=horizon_days, history_start=history_start, history_end=history_end)
    return context, prepared_ids


@pytest.mark.asyncio
async def test_the_short_holding_is_named_and_its_weight_counts_as_cash(monkeypatch):
    """Point 5 (weighted scope) and the warnings: left out of the preparation, its weight is cash at zero return — the
    weights and the cash still add up to one — and one warning names it with its history and the horizon, not the
    generic «excluded for insufficient history»."""
    recent = latest_range_end() - timedelta(days=63)
    context, prepared_ids = await _simulation_context(monkeypatch, weights={1: 0.7, 2: 0.2, 3: 0.1}, first_quotes={1: date(2015, 1, 2), 2: date(2016, 5, 2), 3: recent})

    assert prepared_ids == [(1, 2)]
    # The window of the holdings that take part: from the day after the later of their first days, not the short one's.
    assert prepared_windows[0].start == date(2016, 5, 3)
    assert context.cash_weight == pytest.approx(0.1)
    # What the plugin reads: the weights of the holdings in the series, and the cash — the left-out weight among it.
    assert context.scope_asset_ids == (1, 2)
    assert sum(context.weights[asset_id] for asset_id in context.scope_asset_ids) + context.cash_weight == pytest.approx(1.0)
    named = [warning for warning in context.execution_warnings if warning.code == "simulation_asset_shorter_than_horizon"]
    assert [(warning.details["asset_id"], warning.message_params["history_days"], warning.message_params["horizon_days"]) for warning in named] == [(3, 63, 365)]
    assert named[0].message_i18n_key == "risk.warnings.simulation_excluded_short_history"
    assert named[0].details["treatment"] == "zero_return_residual"
    assert all(3 not in (warning.details or {}).get("asset_ids", []) for warning in context.execution_warnings if warning.code == "assets_excluded")
    assert not any(warning.code == "simulation_mostly_excluded" for warning in context.execution_warnings)


@pytest.mark.asyncio
async def test_past_the_replay_s_threshold_the_simulation_says_it_describes_a_minority(monkeypatch):
    """The «mostly excluded» line of the replay, on the same constant (REPLAY_EXCLUDED_WEIGHT_WARNING_SHARE), not a second one."""
    recent = latest_range_end() - timedelta(days=40)
    context, _ = await _simulation_context(monkeypatch, weights={1: 0.3, 2: 0.7}, first_quotes={1: date(2015, 1, 2), 2: recent})

    (mostly,) = [warning for warning in context.execution_warnings if warning.code == "simulation_mostly_excluded"]
    assert mostly.details["threshold"] == REPLAY_EXCLUDED_WEIGHT_WARNING_SHARE
    assert mostly.message_params["covered"] == pytest.approx(0.3)


@pytest.mark.asyncio
async def test_a_rate_that_starts_after_the_price_decides_the_holding_s_history(monkeypatch):
    """Point 1 end to end: a dollar holding quoted for years, whose dollar–euro rates start two months ago, is short."""
    recent_rate = latest_range_end() - timedelta(days=60)
    context, prepared_ids = await _simulation_context(monkeypatch, weights={1: 0.6, 2: 0.4}, first_quotes={1: date(2015, 1, 2), 2: date(2012, 3, 1)}, currencies={1: "EUR", 2: "USD"}, fx_first={"USD": recent_rate})

    assert prepared_ids == [(1,)]
    assert [warning.details["asset_id"] for warning in context.execution_warnings if warning.code == "simulation_asset_shorter_than_horizon"] == [2]


@pytest.mark.asyncio
async def test_all_short_keeps_every_holding_and_names_none(monkeypatch):
    recent = latest_range_end() - timedelta(days=40)
    context, prepared_ids = await _simulation_context(monkeypatch, weights={1: 0.5, 2: 0.5}, first_quotes={1: recent, 2: recent - timedelta(days=5)})

    assert prepared_ids == [(1, 2)]
    assert not any(warning.code == "simulation_asset_shorter_than_horizon" for warning in context.execution_warnings)


@pytest.mark.asyncio
async def test_the_simulation_s_answer_names_the_holding_it_left_out(monkeypatch):
    """End to end through the service: the warning reaches the simulation's result, which turns partial, with the
    holding's name added by `with_warning_asset_names` from its single `asset_id` («#3»: the stub database names no
    asset), and no generic «excluded» line for it."""
    recent = latest_range_end() - timedelta(days=63)
    page = DateRangeModel(start=date(2026, 1, 2), end=date(2026, 1, 21))

    async def fake_scope(_db, **_kwargs):
        return _weighted_scope({1: 0.7, 2: 0.2, 3: 0.1})

    async def fake_assets(_db, asset_ids):
        return set(asset_ids)

    async def fake_prepare(_db, **kwargs):
        return make_prepared_set({asset_id: [0.01, -0.005] * 20 for asset_id in kwargs["asset_ids"]}, baseline=date(2025, 1, 2))

    async def fake_facts(_db, **kwargs):
        first = {1: date(2015, 1, 2), 2: date(2016, 5, 2), 3: recent}
        return {asset_id: replace(_facts(first[asset_id]), currency="EUR") for asset_id in kwargs["asset_ids"]}

    async def fake_fx(_db, *, currencies, target_currency):
        return {}

    async def computed(self, params, context):
        output = RiskSimulationOutput(
            process=RiskSimulationProcess.BLOCK_BOOTSTRAP,
            regime=RiskSimulationRegime.NONE,
            sampling_method=RiskSamplingStrategy.MC,
            horizon_days=2,
            path_count=1024,
            block_length_days=9,
            drift_estimator=RiskSimulationDriftEstimator.EMPIRICAL_RESAMPLED,
            covariance_estimator=RiskSimulationCovarianceEstimator.NOT_ESTIMATED_JOINT_RESAMPLING,
            aggregation_policy=RiskCompositionPolicy.CURRENT_BUY_AND_HOLD,
            percentile_bands=[RiskSimulationBandPoint(day=day, p05=-0.01 * day, p50=0.0, p95=0.01 * day) for day in range(3)],
            terminal_mean_return=0.01,
            terminal_volatility=0.2,
            probability_of_loss=0.4,
        )
        return RiskComputation(output=output, method="block_bootstrap")

    async def serve_holidays() -> frozenset[date]:
        return frozenset()

    monkeypatch.setattr(risk_service_module, "load_scope_inputs", fake_scope)
    monkeypatch.setattr(risk_service_module, "load_existing_asset_ids", fake_assets)
    monkeypatch.setattr(risk_service_module, "prepare_asset_series", fake_prepare)
    monkeypatch.setattr(risk_simulation_window_module, "prepare_asset_series", fake_prepare)
    monkeypatch.setattr(risk_simulation_window_module, "load_price_window_facts", fake_facts)
    monkeypatch.setattr(risk_simulation_window_module, "first_fx_rate_dates", fake_fx)
    monkeypatch.setattr(risk_service_module, "ensure_market_holidays", serve_holidays)
    monkeypatch.setattr(SimulationAnalytic, "execute", computed)

    response = await RiskService(db=EmptyRowsDb()).execute(
        user_id=7,
        request=RiskQueryRequest.model_validate(
            {
                "scope": {"kind": "portfolio", "broker_ids": [3]},
                "date_range": {"start": page.start.isoformat(), "end": page.end.isoformat()},
                "target_currency": "EUR",
                "mode": "current_composition",
                "composition_policy": "current_buy_and_hold",
                "analytics": [{"instance_id": "simulation", "analytic_code": "simulation", "parameters": {"horizon_days": 365, "path_count": 1024}}],
            }
        ),
    )

    (item,) = response.items
    assert item.status == RiskResultStatus.PARTIAL
    (named,) = [warning for warning in item.warnings if warning.code == "simulation_asset_shorter_than_horizon"]
    assert named.message_params["names"] == "#3"
    assert (named.message_params["history_days"], named.message_params["horizon_days"]) == (63, 365)
    assert all(3 not in (warning.details or {}).get("asset_ids", []) for warning in item.warnings if warning.code == "assets_excluded")
    # RN-16c: the result's facts as precise as its warnings — the metadata records it with its own reason and figures.
    (recorded,) = [excluded for excluded in item.metadata.excluded_assets if excluded.asset_id == 3]
    assert recorded.reason == "shorter_than_horizon"
    assert recorded.details == {"horizon_days": 365, "first_useful_day": recent.isoformat()}


# --------------------------------------------------------------------------- #
# RN-16c (the consultant's four decisions on RN-16b, 17/11/2026).
# --------------------------------------------------------------------------- #


@pytest.mark.asyncio
async def test_mostly_excluded_counts_every_exclusion_as_the_replay_does(monkeypatch):
    """Point 3: «describes only X% of the portfolio» says how much is covered, not why — so it counts every holding left
    out (here one never quoted, 0.4, and one short, 0.3), on the replay's constant."""
    recent = latest_range_end() - timedelta(days=40)
    context, _ = await _simulation_context(monkeypatch, weights={1: 0.3, 2: 0.4, 3: 0.3}, first_quotes={1: date(2015, 1, 2), 2: None, 3: recent})

    (mostly,) = [warning for warning in context.execution_warnings if warning.code == "simulation_mostly_excluded"]
    assert mostly.message_params["covered"] == pytest.approx(0.3)
    assert mostly.details["excluded_weight_total"] == pytest.approx(0.7)


@pytest.mark.asyncio
async def test_mostly_excluded_also_without_a_short_holding(monkeypatch):
    """One meaning on both analytics: holdings never quoted alone can leave the simulation describing a minority."""
    context, _ = await _simulation_context(monkeypatch, weights={1: 0.3, 2: 0.7}, first_quotes={1: date(2015, 1, 2), 2: None})

    assert [warning.code for warning in context.execution_warnings if warning.code == "simulation_mostly_excluded"] == ["simulation_mostly_excluded"]


@pytest.mark.asyncio
async def test_a_short_holding_is_recorded_with_its_own_reason_horizon_and_first_day(monkeypatch):
    """Point 4: the result's facts are as precise as its warnings — `shorter_than_horizon`, with the horizon and the first
    useful day; `insufficient_history` stays for its generic case."""
    recent = latest_range_end() - timedelta(days=63)
    context, _ = await _simulation_context(monkeypatch, weights={1: 0.7, 2: 0.2, 3: 0.1}, first_quotes={1: date(2015, 1, 2), 2: date(2016, 5, 2), 3: recent})

    (short,) = [item for item in context.excluded_assets if item.asset_id == 3]
    assert short.reason == "shorter_than_horizon"
    assert short.details == {"horizon_days": 365, "first_useful_day": recent.isoformat()}


# =============================================================================
# Plan 68, D3: the hypothetical stress reads countries and sectors from the asset profile
# =============================================================================

_D3_DAY = date(2026, 1, 21)


@asynccontextmanager
async def _d3_book(directory):
    """A private SQLite file with four assets of the test (ids by name), their profile rows written as the store writes
    them; the engine disposed after."""
    engine = create_async_engine(f"sqlite+aiosqlite:///{directory / 'd3_risk.sqlite'}", poolclass=NullPool)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)
        async with AsyncSession(engine, expire_on_commit=False) as session:
            assets = {
                "changed": Asset(display_name="D3 changed", currency="EUR", asset_type=AssetType.ETF),
                "later": Asset(display_name="D3 read later", currency="EUR", asset_type=AssetType.ETF),
                "emptied": Asset(display_name="D3 emptied", currency="EUR", asset_type=AssetType.STOCK),
                "no_profile": Asset(display_name="D3 no profile", currency="EUR", asset_type=AssetType.STOCK),
                "unreadable": Asset(display_name="D3 unreadable", currency="EUR", asset_type=AssetType.ETF),
            }
            session.add_all(assets.values())
            await session.flush()

            def row(name, key, value, day, *, raw=False):
                text = value if raw else (None if value is None else json.dumps(normalize_value(key, value)))
                return AssetProfileUpdate(asset_id=assets[name].id, key=key, value=text, source="justetf", read_on=day)

            session.add_all(
                [
                    row("changed", "geography", {"USA": "1"}, date(2025, 6, 1)),
                    row("changed", "geography", {"USA": "0.6", "JPN": "0.4"}, date(2026, 1, 10)),
                    row("changed", "geography", {"ITA": "1"}, date(2026, 2, 1)),  # after the day: not read
                    row("changed", "sector", {"Technology": "1"}, date(2025, 6, 1)),
                    row("later", "sector", {"Energy": "1"}, date(2026, 3, 1)),  # first row after the day: carried back
                    row("emptied", "geography", {"USA": "1"}, date(2025, 6, 1)),
                    row("emptied", "geography", None, date(2026, 1, 5)),
                    row("unreadable", "sector", "[1, 2]", date(2025, 6, 1), raw=True),
                ]
            )
            await session.commit()
            yield engine, {name: asset.id for name, asset in assets.items()}
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_d3_classifications_are_the_profile_of_the_analysis_day(tmp_path):
    async with _d3_book(tmp_path) as (engine, ids):
        async with AsyncSession(engine, expire_on_commit=False) as session:
            loaded = await risk_scope_module.load_asset_classifications(session, tuple(ids.values()), _D3_DAY)

    assert set(loaded) == set(ids.values()), "every asset asked has a classification"
    changed = loaded[ids["changed"]]
    assert changed.asset_class == "ETF"
    assert changed.geography_exposures == pytest.approx({"USA": 0.6, "JPN": 0.4}), "the step holding the day, not the later one"
    assert changed.sector_exposures == pytest.approx({"Technology": 1.0})
    assert changed.metadata_error is None
    assert loaded[ids["later"]].sector_exposures == pytest.approx({"Energy": 1.0}), "a first row after the day is carried back to it"
    assert loaded[ids["later"]].geography_exposures is None
    emptied = loaded[ids["emptied"]]
    assert emptied.geography_exposures is None and emptied.sector_exposures is None and emptied.metadata_error is None, "emptied on purpose: no exposure"
    no_profile = loaded[ids["no_profile"]]
    assert no_profile.asset_class == "STOCK"
    assert no_profile.geography_exposures is None and no_profile.sector_exposures is None, "no profile row: no exposure"
    assert loaded[ids["unreadable"]].metadata_error == "invalid_classification_metadata"
    assert loaded[ids["unreadable"]].sector_exposures is None


# --------------------------------------------------------------------------- #
# RSK-SIM1 (P-7, the developer, 23/11/2026): the user chooses the period the simulation draws its days from, inside the
# common history; by default all of it. Who takes part is decided on all the history available (the coordinator: a
# short period never drops a holding in silence); a start before the common history moves to it, with a warning.
# --------------------------------------------------------------------------- #

#: Two holdings with long histories (the common one starts 2016-05-03) and one shorter than the horizon.
SIM1_QUOTES = {1: date(2015, 1, 2), 2: date(2016, 5, 2), 3: None}
SIM1_WEIGHTS = {1: 0.6, 2: 0.4}


@pytest.mark.asyncio
async def test_no_period_draws_from_all_the_common_history_as_before(monkeypatch):
    context, _ = await _simulation_context(monkeypatch, weights=SIM1_WEIGHTS, first_quotes=SIM1_QUOTES)

    (window,) = prepared_windows
    assert (window.start, window.end) == (date(2016, 5, 3), latest_range_end())
    assert context.simulation_history.available == window
    assert context.simulation_history.chosen is False
    assert context.requested_range == window
    assert not any(warning.code == "simulation_history_start_moved" for warning in context.execution_warnings)


@pytest.mark.asyncio
async def test_a_period_inside_the_common_history_is_the_window(monkeypatch):
    start, end = date(2020, 2, 1), date(2021, 3, 31)
    context, _ = await _simulation_context(monkeypatch, weights=SIM1_WEIGHTS, first_quotes=SIM1_QUOTES, history_start=start, history_end=end)

    (window,) = prepared_windows
    assert (window.start, window.end) == (start, end)
    assert context.requested_range == window, "the plugin's amber line counts the history of the window it drew from"
    assert (context.simulation_history.available.start, context.simulation_history.available.end) == (date(2016, 5, 3), latest_range_end())
    assert context.simulation_history.chosen is True
    assert not any(warning.code == "simulation_history_start_moved" for warning in context.execution_warnings)


@pytest.mark.asyncio
async def test_only_a_start_or_only_an_end(monkeypatch):
    await _simulation_context(monkeypatch, weights=SIM1_WEIGHTS, first_quotes=SIM1_QUOTES, history_start=date(2022, 1, 1))
    assert (prepared_windows[0].start, prepared_windows[0].end) == (date(2022, 1, 1), latest_range_end())
    await _simulation_context(monkeypatch, weights=SIM1_WEIGHTS, first_quotes=SIM1_QUOTES, history_end=date(2019, 12, 31))
    assert (prepared_windows[0].start, prepared_windows[0].end) == (date(2016, 5, 3), date(2019, 12, 31))
    context, _ = await _simulation_context(monkeypatch, weights=SIM1_WEIGHTS, first_quotes=SIM1_QUOTES, history_end=latest_range_end() + timedelta(days=30))
    assert prepared_windows[0].end == latest_range_end(), "never past the data's end"
    assert context.simulation_history.chosen is True


@pytest.mark.asyncio
async def test_a_start_before_the_common_history_moves_to_it_and_says_so(monkeypatch):
    context, _ = await _simulation_context(monkeypatch, weights=SIM1_WEIGHTS, first_quotes=SIM1_QUOTES, history_start=date(2015, 6, 1), history_end=date(2018, 6, 30))

    (window,) = prepared_windows
    assert (window.start, window.end) == (date(2016, 5, 3), date(2018, 6, 30))
    (moved,) = [warning for warning in context.execution_warnings if warning.code == "simulation_history_start_moved"]
    assert moved.message_i18n_key == "risk.warnings.simulation_history_start_moved"
    assert moved.message_params == {"requested_start": "2015-06-01", "used_start": "2016-05-03"}


@pytest.mark.asyncio
async def test_a_short_period_drops_no_holding(monkeypatch):
    """Who takes part is decided on all the history available: a period shorter than the horizon keeps every holding
    that reaches it on the whole history (the plugin's amber line then says the period is short)."""
    recent = latest_range_end() - timedelta(days=63)
    quotes = {1: date(2015, 1, 2), 2: date(2016, 5, 2), 3: recent}
    weights = {1: 0.7, 2: 0.2, 3: 0.1}
    whole, whole_ids = await _simulation_context(monkeypatch, weights=weights, first_quotes=quotes)
    short_period, short_ids = await _simulation_context(monkeypatch, weights=weights, first_quotes=quotes, history_start=date(2024, 1, 1), history_end=date(2024, 2, 29))

    assert whole_ids == short_ids == [(1, 2)], "the same participants: holding 3 is short on the whole history, 1 and 2 are not"
    assert whole.cash_weight == pytest.approx(short_period.cash_weight)
    assert (prepared_windows[0].start, prepared_windows[0].end) == (date(2024, 1, 1), date(2024, 2, 29))


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("history_start", "history_end"),
    [
        pytest.param(None, date(2016, 1, 31), id="ends-before-the-common-history"),
        pytest.param(latest_range_end() + timedelta(days=10), None, id="starts-after-the-data"),
    ],
)
async def test_a_period_with_no_common_day_is_refused(monkeypatch, history_start, history_end):
    with pytest.raises(RiskUnavailableError) as raised:
        await _simulation_context(monkeypatch, weights=SIM1_WEIGHTS, first_quotes=SIM1_QUOTES, history_start=history_start, history_end=history_end)
    assert raised.value.code == RiskErrorCode.INSUFFICIENT_HISTORY
    assert prepared_windows == [], "nothing is prepared"


@pytest.mark.asyncio
async def test_the_service_hands_the_chosen_period_to_the_simulation(monkeypatch):
    """RSK-SIM1 end to end through ``RiskService.execute``: the period in the simulation's parameters reaches the window
    it is prepared on, and the context the plugin reads says a period was chosen."""
    page = DateRangeModel(start=date(2026, 1, 2), end=date(2026, 1, 21))
    prepared = make_prepared_set({1: [0.01, -0.01] * 30, 2: [0.005, -0.002] * 30}, baseline=date(2023, 6, 15))
    prepared_ranges: list[DateRangeModel] = []
    seen: dict[str, object] = {}

    async def fake_scope(_db, **_kwargs):
        return ScopeInputs(
            requested_asset_ids=(1, 2),
            weights={1: 0.6, 2: 0.4},
            asset_values={1: Decimal("60"), 2: Decimal("40")},
            cash_weight=0.0,
            scope_value=Decimal("100"),
            portfolio_report=None,
            data_quality=DataQualityReport(),
            warnings=(),
            broker_ids=(3,),
            composition_as_of=page.end,
        )

    async def fake_assets(_db, asset_ids):
        return set(asset_ids)

    async def fake_prepare(_db, **kwargs):
        prepared_ranges.append(kwargs["date_range"])
        return prepared

    async def fake_facts(_db, **kwargs):
        return {1: _facts(date(2021, 3, 1)), 2: _facts(date(2023, 6, 14))}

    async def capture_execute(self, params, context):
        seen["requested_range"] = context.requested_range
        seen["history"] = context.simulation_history
        raise RiskUnavailableError("captured", code=RiskErrorCode.DATA_UNAVAILABLE)

    async def serve_holidays() -> frozenset[date]:
        return frozenset()

    monkeypatch.setattr(risk_service_module, "load_scope_inputs", fake_scope)
    monkeypatch.setattr(risk_service_module, "load_existing_asset_ids", fake_assets)
    monkeypatch.setattr(risk_service_module, "prepare_asset_series", fake_prepare)
    monkeypatch.setattr(risk_simulation_window_module, "prepare_asset_series", fake_prepare)
    monkeypatch.setattr(risk_simulation_window_module, "load_price_window_facts", fake_facts)
    monkeypatch.setattr(risk_service_module, "ensure_market_holidays", serve_holidays)
    monkeypatch.setattr(SimulationAnalytic, "execute", capture_execute)

    parameters = {"horizon_days": 30, "path_count": 256, "history_start": "2024-01-02", "history_end": "2024-12-31"}
    await RiskService(db=EmptyRowsDb()).execute(
        user_id=7,
        request=RiskQueryRequest.model_validate(
            {
                "scope": {"kind": "portfolio", "broker_ids": [3]},
                "date_range": {"start": page.start.isoformat(), "end": page.end.isoformat()},
                "target_currency": "EUR",
                "mode": "current_composition",
                "composition_policy": "current_buy_and_hold",
                "analytics": [{"instance_id": "simulation", "analytic_code": "simulation", "parameters": parameters}],
            }
        ),
    )

    (window,) = prepared_ranges[1:]
    assert (window.start, window.end) == (date(2024, 1, 2), date(2024, 12, 31))
    assert seen["requested_range"] == window
    assert seen["history"].chosen is True
    assert (seen["history"].available.start, seen["history"].available.end) == (date(2023, 6, 15), latest_range_end())


def test_dedupe_warnings_keeps_two_warnings_apart_when_only_degrades_result_differs():
    # CF-6a: `degrades_result` left the wire (`exclude=True`), so it left `model_dump` too; the de-duplication key must
    # still tell the two apart, since the result's OK or PARTIAL status reads the flag.
    informative = RiskWarning(code="sample_warning", message="Sample warning.", degrades_result=False)
    degrading = RiskWarning(code="sample_warning", message="Sample warning.", degrades_result=True)

    kept = dedupe_warnings((informative, degrading, degrading))

    assert [warning.degrades_result for warning in kept] == [False, True]
