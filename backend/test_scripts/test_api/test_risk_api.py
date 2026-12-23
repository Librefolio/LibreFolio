"""Focused ASGI tests for deterministic risk endpoints."""

from __future__ import annotations

import math
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import httpx
import pytest
from fastapi import FastAPI, HTTPException
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.v1.auth import get_current_user
from backend.app.api.v1.risk import (
    get_risk_scenario_catalog,
    get_risk_service,
    router,
)
from backend.app.config import set_test_mode
from backend.app.db.models import Asset, AssetType, Broker, BrokerUserAccess, PriceHistory, Transaction, TransactionType, User, UserRole, UserSettings
from backend.app.db.session import get_async_engine
from backend.app.schemas.common import DateRangeModel
from backend.app.schemas.portfolio.data_quality import DataQualityReport
from backend.app.schemas.risk.outputs import (
    RiskAssetSetDrawdownOutput,
    RiskAssetSetVarCvarOutput,
    RiskComparisonOutput,
    RiskComparisonPoint,
    RiskContributionItem,
    RiskDrawdownOutput,
    RiskSimulationOutput,
    RiskStressBucketAudit,
    RiskStressConfiguredBucketImpact,
    RiskStressImpact,
    RiskStressOutput,
    RiskVarCvarOutput,
    RiskYearlyBenchmark,
    RiskYearlyReturn,
    RiskYearlyReturnsOutput,
)
from backend.app.schemas.risk.results import RiskAnalyticResult, RiskError, RiskExcludedAsset, RiskHistoricalReplayAudit, RiskQueryResponse, RiskResultMetadata, RiskWarning
from backend.app.schemas.risk.scenarios import (
    RiskGeographyGroupDefinition,
    RiskHistoricalReplayDefaults,
    RiskHistoricalReplayEditable,
    RiskHistoricalReplayLimits,
    RiskHistoricalReplayScenario,
    RiskHypotheticalShockEditable,
    RiskHypotheticalShockLimits,
    RiskHypotheticalShockScenario,
    RiskScenarioCatalogEntry,
    RiskScenarioCatalogResponse,
    RiskScenarioCatalogStatus,
    RiskScenarioCatalogWarning,
)
from backend.app.schemas.risk.scope import RiskCatalogDefinition
from backend.app.schemas.risk.vocabulary import RiskErrorCode, RiskHistoricalReplayExclusionReason, RiskResultStatus, RiskReturnBasis
from backend.app.services.platform.data_quality_thresholds import RISK_MIN_OBSERVATIONS, STALE_PRICE_THRESHOLD_DAYS
from backend.app.services.risk.quant.workers import (
    shutdown_quant_worker_pools,
)
from backend.app.services.risk.scenario_catalog import (
    load_risk_scenario_catalog,
)
from backend.app.services.risk.scope import (
    RiskScopeAccessError,
    RiskScopeNotFoundError,
)
from backend.app.services.risk.service import (
    RiskService,
)

API_BASE = "/api/v1/risk"
USER_ID = 41

FIXTURE_USERNAME = "e2e_test_user"


async def fixture_user_id() -> int:
    """Resolve the seeded fixture user, failing with an actionable message.

    These tests assert against the mock portfolio created by `db populate`.
    A bare scalar_one() raises NoResultFound from deep inside SQLAlchemy, which
    says nothing about the missing precondition, so state it explicitly.
    """
    set_test_mode(True)
    async with AsyncSession(get_async_engine(), expire_on_commit=False) as session:
        user_id = (await session.execute(select(User.id).where(User.username == FIXTURE_USERNAME))).scalar_one_or_none()

    if user_id is None:
        pytest.fail(
            f"Test database is not populated: user '{FIXTURE_USERNAME}' is missing.\nThese tests run real analytics against the mock portfolio, so they need the fixtures.\nSeed them with: ./dev.py test db populate --force",
        )
    return user_id


def app_with_service(
    service: RiskService,
    *,
    authenticated: bool,
) -> FastAPI:
    app = FastAPI()
    app.include_router(router, prefix="/api/v1")

    if authenticated:

        async def current_user():
            return SimpleNamespace(id=USER_ID)

    else:

        async def current_user():
            raise HTTPException(status_code=401, detail="Not authenticated")

    def risk_service():
        return service

    app.dependency_overrides[get_current_user] = current_user
    app.dependency_overrides[get_risk_service] = risk_service
    return app


def query_payload() -> dict[str, object]:
    return {
        "scope": {
            "kind": "asset_set",
            "asset_ids": [1, 2],
        },
        "date_range": {
            "start": "2026-01-01",
            "end": "2026-01-31",
        },
        "target_currency": "EUR",
        "mode": "historical",
        "analytics": [
            {
                "instance_id": "matrix",
                "analytic_code": "correlation",
            }
        ],
    }


@pytest.mark.asyncio
async def test_risk_catalog_requires_auth_and_lists_plugins():
    service = AsyncMock(spec=RiskService)
    unauthenticated = app_with_service(service, authenticated=False)
    authenticated = app_with_service(service, authenticated=True)

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=unauthenticated),
        base_url="http://test",
    ) as client:
        response = await client.get(f"{API_BASE}/catalog")
        assert response.status_code == 401

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=authenticated),
        base_url="http://test",
    ) as client:
        response = await client.get(f"{API_BASE}/catalog")
        assert response.status_code == 200
        assert [item["analytic_code"] for item in response.json()["items"]] == [
            "asset_risk_return",
            # The weightless multi-asset family: one scope, one mode each, so the
            # catalogue cross-product offers no pair that has never been run.
            "asset_set_comparison",
            "asset_set_drawdown",
            "asset_set_kpi",
            "asset_set_risk_return",
            "asset_set_var",
            "comparison",
            "correlation",
            "drawdown_summary",
            "historical_kpi",
            "historical_var",
            "portfolio_optimization",
            # RN-25: one asset's price under a move of its yield, from the profile's modified duration.
            "rate_shock",
            "risk_contribution",
            "simulation",
            "stress",
            # TJ-B3 and TJ-B4: the four layers of the trajectory, on one list of instants.
            "trajectory_benchmark",
            "trajectory_portfolio",
            "trajectory_positions",
            "trajectory_ratios",
            # TJ-B7: the returns by calendar year over the portfolio's whole life.
            "yearly_returns",
        ]
        historical_kpi = next(item for item in response.json()["items"] if item["analytic_code"] == "historical_kpi")
        assert historical_kpi["supported_scopes"] == ["asset", "portfolio"]
        # Both modes: the same arithmetic over either the portfolio's real history or
        # today's composition replayed. L3 needs the second so its Sharpe, Sortino and
        # beta share one perimeter; `method` and `return_basis` keep the two apart.
        assert historical_kpi["supported_modes"] == ["historical", "current_composition"]
        yearly_returns = next(item for item in response.json()["items"] if item["analytic_code"] == "yearly_returns")
        assert (yearly_returns["supported_scopes"], yearly_returns["supported_modes"]) == (["portfolio"], ["historical"])


@pytest.mark.asyncio
async def test_scenario_catalog_requires_auth_and_publishes_typed_entries(tmp_path):
    catalog = load_risk_scenario_catalog(host_dir=tmp_path / "host")
    service = AsyncMock(spec=RiskService)
    unauthenticated = app_with_service(service, authenticated=False)
    authenticated = app_with_service(service, authenticated=True)
    unauthenticated.dependency_overrides[get_risk_scenario_catalog] = lambda: catalog.response
    authenticated.dependency_overrides[get_risk_scenario_catalog] = lambda: catalog.response

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=unauthenticated),
        base_url="http://test",
    ) as client:
        response = await client.get(f"{API_BASE}/scenario-catalog")
        assert response.status_code == 401

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=authenticated),
        base_url="http://test",
    ) as client:
        response = await client.get(f"{API_BASE}/scenario-catalog")

    assert response.status_code == 200
    payload = response.json()
    # The load status stays in memory for the backend; the wire no longer carries it (CF-6a).
    assert (catalog.status.schema_version, catalog.status.built_in_count, catalog.status.host_count, catalog.status.warning_count) == (1, 8, 0, 0)
    assert "status" not in payload
    assert {item["scenario"]["id"] for item in payload["items"]} >= {
        "covid_crash_2020",
        "european_union_shock",
    }
    assert payload["geography_groups"][0]["id"] == "european_union"
    # CF-6a: the scenario rules and the file names stay on the server; name, description and defaults remain.
    for item in payload["items"]:
        assert "source_file" not in item
        scenario = item["scenario"]
        assert {"id", "kind", "name", "description", "defaults"} <= set(scenario)
        assert not {"editable", "limits", "tags", "schema_version", "allowed_dimensions"} & set(scenario), scenario["id"]
        assert "missing_history_policy" not in scenario["defaults"]
    for group in payload["geography_groups"]:
        assert not {"members", "schema_version"} & set(group), group["id"]
    for warning in payload["warnings"]:
        assert "source_file" not in warning


@pytest.mark.asyncio
async def test_risk_query_delegates_authenticated_bulk_request():
    service = AsyncMock(spec=RiskService)
    service.execute.return_value = RiskQueryResponse(
        items=[
            RiskAnalyticResult(
                instance_id="matrix",
                analytic_code="correlation",
                status=RiskResultStatus.UNAVAILABLE,
                error=RiskError(
                    code=RiskErrorCode.INSUFFICIENT_HISTORY,
                    message="Not enough observations",
                ),
            )
        ]
    )
    app = app_with_service(service, authenticated=True)

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post(
            f"{API_BASE}/query",
            json=query_payload(),
        )

    assert response.status_code == 200
    assert response.json()["items"][0]["status"] == "unavailable"
    service.execute.assert_awaited_once()
    call = service.execute.await_args.kwargs
    assert call["user_id"] == USER_ID
    assert call["request"].scope.kind.value == "asset_set"


@pytest.mark.asyncio
async def test_risk_query_accepts_typed_historical_replay_options():
    service = AsyncMock(spec=RiskService)
    service.execute.return_value = RiskQueryResponse(
        items=[
            RiskAnalyticResult(
                instance_id="replay",
                analytic_code="stress",
                status=RiskResultStatus.UNAVAILABLE,
                error=RiskError(
                    code=RiskErrorCode.INSUFFICIENT_HISTORY,
                    message="Fixture response",
                ),
            )
        ]
    )
    app = app_with_service(service, authenticated=True)
    payload = {
        "scope": {"kind": "asset_set", "asset_ids": [1, 2, 4]},
        "date_range": {
            "start": "2026-01-01",
            "end": "2026-01-31",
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
                        "start": "2020-02-01",
                        "end": "2020-03-31",
                    },
                    "proxy_assets": [
                        {"asset_id": 4, "proxy_asset_id": 9},
                        {"asset_id": 1, "proxy_asset_id": 8},
                    ],
                    "excluded_assets": [2],
                },
            }
        ],
    }

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post(
            f"{API_BASE}/query",
            json=payload,
        )

    assert response.status_code == 200
    request = service.execute.await_args.kwargs["request"]
    parameters = request.analytics[0].parameters
    assert parameters["proxy_assets"] == [
        {"asset_id": 4, "proxy_asset_id": 9},
        {"asset_id": 1, "proxy_asset_id": 8},
    ]
    assert parameters["excluded_assets"] == [2]


@pytest.mark.asyncio
async def test_risk_query_answers_the_returns_by_calendar_year():
    """The wire of ``yearly_returns``: each series with its own years, and the reason of a benchmark that has none."""
    service = AsyncMock(spec=RiskService)
    service.execute.return_value = RiskQueryResponse(
        items=[
            RiskAnalyticResult(
                instance_id="years",
                analytic_code="yearly_returns",
                status=RiskResultStatus.PARTIAL,
                output=RiskYearlyReturnsOutput(
                    portfolio_years=[
                        RiskYearlyReturn(year=2024, start_date=date(2024, 6, 14), end_date=date(2024, 12, 31), period_return=0.05, complete=False),
                        RiskYearlyReturn(year=2025, start_date=date(2024, 12, 31), end_date=date(2025, 12, 31), period_return=-1.0, complete=True),
                    ],
                    benchmarks=[
                        RiskYearlyBenchmark(asset_id=7, years=[RiskYearlyReturn(year=2025, start_date=date(2025, 1, 3), end_date=date(2025, 12, 30), period_return=0.125, complete=True)]),
                        RiskYearlyBenchmark(asset_id=8, years=[], unavailable_reason="missing_fx"),
                    ],
                ),
                metadata=RiskResultMetadata(
                    analyzed_range=DateRangeModel(start=date(2024, 6, 14), end=date(2025, 12, 31)),
                    n_observations=400,
                    calendar_days=565,
                    annualization_factor=400 * 365 / 565,
                    coverage=1,
                    currency="EUR",
                    return_basis=RiskReturnBasis.TWRR,
                    excluded_assets=[RiskExcludedAsset(asset_id=8, reason="missing_fx")],
                    algorithm_version="1.0.0",
                    computed_at=datetime(2026, 1, 2, tzinfo=UTC),
                ),
                data_quality=DataQualityReport(),
            )
        ]
    )
    payload = query_payload() | {
        "scope": {"kind": "portfolio"},
        "analytics": [{"instance_id": "years", "analytic_code": "yearly_returns", "parameters": {"benchmark_asset_ids": [7, 8], "include_portfolio": True}}],
    }

    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_with_service(service, authenticated=True)), base_url="http://test") as client:
        response = await client.post(f"{API_BASE}/query", json=payload)

    assert response.status_code == 200, response.text
    (item,) = response.json()["items"]
    assert item["output"] == {
        "kind": "yearly_returns",
        "portfolio_years": [
            {"year": 2024, "start_date": "2024-06-14", "end_date": "2024-12-31", "period_return": 0.05, "complete": False},
            {"year": 2025, "start_date": "2024-12-31", "end_date": "2025-12-31", "period_return": -1.0, "complete": True},
        ],
        "benchmarks": [
            {"asset_id": 7, "years": [{"year": 2025, "start_date": "2025-01-03", "end_date": "2025-12-30", "period_return": 0.125, "complete": True}], "unavailable_reason": None},
            {"asset_id": 8, "years": [], "unavailable_reason": "missing_fx"},
        ],
    }
    assert [(excluded["asset_id"], excluded["reason"]) for excluded in item["metadata"]["excluded_assets"]] == [(8, "missing_fx")]
    (asked,) = service.execute.await_args.kwargs["request"].analytics
    assert (asked.analytic_code, asked.parameters) == ("yearly_returns", {"benchmark_asset_ids": [7, 8], "include_portfolio": True})


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("error", "status_code"),
    [
        (RiskScopeAccessError("Broker is not accessible"), 403),
        (RiskScopeNotFoundError("Asset does not exist"), 404),
    ],
)
async def test_risk_query_maps_scope_errors(error, status_code):
    service = AsyncMock(spec=RiskService)
    service.execute.side_effect = error
    app = app_with_service(service, authenticated=True)

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post(
            f"{API_BASE}/query",
            json=query_payload(),
        )

    assert response.status_code == status_code


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "scope",
    [
        {"kind": "unknown"},
        {"kind": "broker", "broker_id": 3},
    ],
)
async def test_risk_query_rejects_invalid_discriminator_before_service(scope):
    service = AsyncMock(spec=RiskService)
    app = app_with_service(service, authenticated=True)
    payload = query_payload()
    payload["scope"] = scope

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post(
            f"{API_BASE}/query",
            json=payload,
        )

    assert response.status_code == 422
    service.execute.assert_not_awaited()


@pytest.mark.asyncio
async def test_risk_query_runs_all_analytics_against_populated_test_database():
    user_id = await fixture_user_id()

    app = FastAPI()
    app.include_router(router, prefix="/api/v1")

    async def current_user():
        return SimpleNamespace(id=user_id)

    app.dependency_overrides[get_current_user] = current_user
    end = date.today() - timedelta(days=3)
    start = end - timedelta(days=297)

    historical_payload = {
        "scope": {"kind": "portfolio", "broker_ids": [3]},
        "date_range": {
            "start": start.isoformat(),
            "end": end.isoformat(),
        },
        "target_currency": "EUR",
        "mode": "historical",
        "analytics": [
            {"instance_id": "kpi", "analytic_code": "historical_kpi"},
            {"instance_id": "matrix", "analytic_code": "correlation"},
            {
                "instance_id": "var",
                "analytic_code": "historical_var",
                "parameters": {
                    "confidence_level": 0.95,
                    "horizon_days": 5,
                },
            },
            {
                "instance_id": "comparison",
                "analytic_code": "comparison",
                "parameters": {"comparison_asset_id": 1},
            },
            {
                "instance_id": "optimization",
                "analytic_code": "portfolio_optimization",
                "parameters": {
                    "strategy": "min_risk",
                    "include_frontier": True,
                    "frontier_points": 5,
                },
            },
        ],
    }
    current_payload = {
        "scope": {"kind": "portfolio", "broker_ids": [3]},
        "date_range": {
            "start": start.isoformat(),
            "end": end.isoformat(),
        },
        "target_currency": "EUR",
        "mode": "current_composition",
        "composition_policy": "current_buy_and_hold",
        "analytics": [
            {
                "instance_id": "pctr",
                "analytic_code": "risk_contribution",
            },
            {
                "instance_id": "stress",
                "analytic_code": "stress",
                "parameters": {
                    "method": "hypothetical",
                    "dimension": "sector",
                    "bucket_shocks": {"Other": -0.2},
                },
            },
            {"instance_id": "var", "analytic_code": "historical_var"},
            {
                "instance_id": "simulation",
                "analytic_code": "simulation",
                "parameters": {
                    "horizon_days": 30,
                    "paths": 256,
                    "seed": 123,
                },
            },
        ],
    }

    try:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            historical_response = await client.post(
                f"{API_BASE}/query",
                json=historical_payload,
            )
            current_response = await client.post(
                f"{API_BASE}/query",
                json=current_payload,
            )
    finally:
        await shutdown_quant_worker_pools()

    assert historical_response.status_code == 200
    assert current_response.status_code == 200
    historical_items = historical_response.json()["items"]
    current_items = current_response.json()["items"]
    assert all(item["status"] in {"ok", "partial"} and item["output"] is not None for item in [*historical_items, *current_items])
    for item in [*historical_items, *current_items]:
        assert item["metadata"]["scope"] == "portfolio"
        assert item["metadata"]["scope_reference"] == "portfolio:3"
        assert item["metadata"]["broker_ids"] == [3]
        assert item["metadata"]["composition_as_of"] == end.isoformat()
    historical_var = next(item["output"] for item in historical_items if item["analytic_code"] == "historical_var")
    assert historical_var["conditional_value_at_risk"] >= historical_var["value_at_risk"] >= 0
    optimization = next(item["output"] for item in historical_items if item["analytic_code"] == "portfolio_optimization")
    assert optimization["kind"] == "optimization"
    assert sum(item["weight"] for item in optimization["weights"]) == pytest.approx(1.0, abs=1e-6)
    assert len(optimization["frontier"]) == 5
    contribution = next(item["output"] for item in current_items if item["analytic_code"] == "risk_contribution")
    assert sum(item["percentage_contribution"] for item in contribution["items"]) == pytest.approx(1.0)
    stress_result = next(item for item in current_items if item["analytic_code"] == "stress")
    stress = stress_result["output"]
    assert stress["dimension"] == "sector"
    assert stress_result["metadata"]["params"]["bucket_shocks"] == {"Other": -0.2}
    assert all(impact["bucket_audit"] and impact["bucket_audit"][0]["applied_bucket_id"] == "Other" for impact in stress["impacts"])
    simulation = next(item["output"] for item in current_items if item["analytic_code"] == "simulation")
    simulation_result = next(item for item in current_items if item["analytic_code"] == "simulation")
    assert simulation["kind"] == "simulation"
    assert simulation["sampling_method"] == "mc"
    assert simulation["path_count"] == 256
    assert "sampling" not in simulation
    assert "paths" not in simulation
    assert simulation_result["metadata"]["random_seed"] == 123
    assert simulation_result["metadata"]["sobol_start_index"] is None
    assert simulation_result["metadata"]["params"]["random_seed"] == 123
    assert "seed" not in simulation_result["metadata"]["params"]
    assert simulation["percentile_bands"][0] == {
        "day": 0,
        "p05": pytest.approx(0),
        "p50": pytest.approx(0),
        "p95": pytest.approx(0),
    }
    assert len(simulation["percentile_bands"]) == 31
    # RN-16: estimated on its own history read from the database — all the common history up to today, never the
    # page's period — and stated with the answer, with none of the page-period warnings (it has no requested start).
    assert simulation["estimation_start"] is not None and simulation["estimation_end"] is not None
    assert simulation["estimation_start"] < simulation["estimation_end"] <= date.today().isoformat()
    assert simulation["estimation_observations"] == simulation_result["metadata"]["n_observations"]
    assert simulation["requested_path_count"] == 256
    assert not {"analysis_starts_late", "short_history"} & {warning["code"] for warning in simulation_result["warnings"]}


@pytest.mark.asyncio
async def test_risk_query_simulates_with_canonical_names_and_no_seed():
    """The canonical dialect, which no other API test speaks.

    Every other end-to-end simulation case sends the legacy aliases
    (``paths``/``seed``), and ``_infer_process`` deliberately routes legacy
    callers to GBM. That compatibility shield is correct policy — but it also
    exempted the whole suite from ever exercising the *default* engine, so a
    contradiction between the params validator (which forbids ``random_seed``
    under the block bootstrap) and the metadata validator (which used to
    require it) reached ``success_result`` and returned 500 with every green gate
    still green. This test is that missing composition: canonical field names,
    no seed supplied, default process.
    """
    user_id = await fixture_user_id()

    app = FastAPI()
    app.include_router(router, prefix="/api/v1")

    async def current_user():
        return SimpleNamespace(id=user_id)

    app.dependency_overrides[get_current_user] = current_user
    end = date.today() - timedelta(days=3)
    start = end - timedelta(days=297)

    payload = {
        "scope": {"kind": "portfolio", "broker_ids": [3]},
        "date_range": {"start": start.isoformat(), "end": end.isoformat()},
        "target_currency": "EUR",
        "mode": "current_composition",
        "composition_policy": "current_buy_and_hold",
        "analytics": [
            # The two controls travel in the same query as the subject. A lone
            # subject returning 200 proves only that it did not raise; sharing a
            # portfolio, a window and a response with two known-good dialects is
            # what makes its outcome comparable.
            {
                "instance_id": "control_legacy",
                "analytic_code": "simulation",
                "parameters": {"horizon_days": 30, "paths": 256, "seed": 123},
            },
            {
                "instance_id": "control_gbm",
                "analytic_code": "simulation",
                "parameters": {
                    "horizon_days": 30,
                    "path_count": 256,
                    "process": "gbm",
                    "random_seed": 123,
                },
            },
            {
                "instance_id": "subject_canonical",
                "analytic_code": "simulation",
                "parameters": {"horizon_days": 30, "path_count": 256},
            },
        ],
    }

    try:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            response = await client.post(f"{API_BASE}/query", json=payload)
    finally:
        await get_async_engine().dispose()

    assert response.status_code == 200, response.text
    items = {item["instance_id"]: item for item in response.json()["items"]}
    assert set(items) == {"control_legacy", "control_gbm", "subject_canonical"}
    # The subject must not merely succeed: it must degrade exactly as much as
    # the controls do. `partial` is a property of the fixture portfolio, so an
    # equality here stays honest if the fixtures change, while `== "ok"` would
    # be a false red on a correct product.
    statuses = {key: item["status"] for key, item in items.items()}
    assert statuses["subject_canonical"] == statuses["control_legacy"] == statuses["control_gbm"], statuses
    assert statuses["subject_canonical"] not in {"unavailable", "failed"}, items["subject_canonical"]

    # The legacy dialect is deliberately routed to GBM by `_infer_process`; that
    # policy is what kept the default engine out of every end-to-end test.
    assert items["control_legacy"]["output"]["process"] == "gbm"
    assert items["control_gbm"]["output"]["process"] == "gbm"

    output = items["subject_canonical"]["output"]
    metadata = items["subject_canonical"]["metadata"]
    assert output["process"] == "block_bootstrap"
    assert output["sampling_method"] == "mc"
    assert output["path_count"] == 256
    # The bootstrap discloses reproducibility through its own seed, never a
    # `random_seed`: the two are mutually exclusive by construction.
    assert metadata["bootstrap_seed"] is not None
    assert metadata["random_seed"] is None
    assert metadata["sobol_start_index"] is None
    assert output["block_length_days"] is not None
    assert len(output["percentile_bands"]) == 31


# ---------------------------------------------------------------------------
# POST /risk/query — portfolio_optimization on a book the test owns
# ---------------------------------------------------------------------------

OPTIMIZATION_START = date(2012, 1, 2)
OPTIMIZATION_END = date(2012, 10, 26)
#: The book's deposit and purchases, before the window, and the first close (one month before them).
OPTIMIZATION_BUY_DAY = date(2011, 12, 1)
OPTIMIZATION_CLOSES_FROM = date(2011, 11, 1)
#: Two EUR series that rise on average and wave with different periods: a positive mean, a real variance and no
#: collinearity, so max-Sharpe has a feasible portfolio and the covariance is not singular. EUR assets with a EUR
#: target: no FX rate, a global row other units write, takes part.
OPTIMIZATION_SERIES = {"steady": (0.0008, 0.7, 0.0), "choppy": (0.0005, 1.3, 1.0)}


def optimization_closes(drift: float, frequency: float, phase: float) -> list[tuple[date, Decimal]]:
    """(day, close) on every weekday from OPTIMIZATION_CLOSES_FROM to OPTIMIZATION_END: a compound drift times a
    3 % wave."""
    days = [day for day in quote_days(OPTIMIZATION_CLOSES_FROM, OPTIMIZATION_END) if day.weekday() < 5]
    return [(day, Decimal(f"{100 * (1 + drift) ** index * (1 + 0.03 * math.sin(frequency * index + phase)):.4f}")) for index, day in enumerate(days)]


async def store_optimization_book(marker: str) -> dict[str, int]:
    """A user of its own, owning one broker that holds the two priced assets, plus an asset never priced; the ids."""
    async with AsyncSession(get_async_engine(), expire_on_commit=False) as session:
        user = User(username=f"risk_opt_{marker}", email=f"risk_opt_{marker}@test.com", hashed_password="fakehash", is_active=True)
        broker = Broker(name=f"Risk optimization {marker}")
        assets = {key: Asset(display_name=f"Risk optimization {key} {marker}", currency="EUR", asset_type=AssetType.STOCK) for key in (*OPTIMIZATION_SERIES, "unpriced")}
        session.add_all([user, broker, *assets.values()])
        await session.flush()
        session.add(BrokerUserAccess(broker_id=broker.id, user_id=user.id, role=UserRole.OWNER, share_percentage=Decimal("1")))
        session.add(Transaction(broker_id=broker.id, asset_id=None, type=TransactionType.DEPOSIT, date=OPTIMIZATION_BUY_DAY, quantity=Decimal("0"), amount=Decimal("2000"), currency="EUR"))
        for key, series in OPTIMIZATION_SERIES.items():
            closes = optimization_closes(*series)
            session.add(Transaction(broker_id=broker.id, asset_id=assets[key].id, type=TransactionType.BUY, date=OPTIMIZATION_BUY_DAY, quantity=Decimal("10"), amount=Decimal("-1000"), currency="EUR"))
            session.add_all(PriceHistory(asset_id=assets[key].id, date=day, open=close, high=close, low=close, close=close, currency="EUR", source_plugin_key="risk_optimization_api_test") for day, close in closes)
        await session.commit()
        return {"user": user.id, "broker": broker.id, **{key: asset.id for key, asset in assets.items()}}


async def delete_optimization_book(book: dict[str, int]) -> None:
    asset_ids = [book[key] for key in (*OPTIMIZATION_SERIES, "unpriced")]
    async with AsyncSession(get_async_engine(), expire_on_commit=False) as session:
        await session.execute(delete(Transaction).where(Transaction.broker_id == book["broker"]))
        await session.execute(delete(BrokerUserAccess).where(BrokerUserAccess.broker_id == book["broker"]))
        await session.execute(delete(Broker).where(Broker.id == book["broker"]))
        await session.execute(delete(PriceHistory).where(PriceHistory.asset_id.in_(asset_ids)))
        await session.execute(delete(Asset).where(Asset.id.in_(asset_ids)))
        await session.execute(delete(UserSettings).where(UserSettings.user_id == book["user"]))
        await session.execute(delete(User).where(User.id == book["user"]))
        await session.commit()


@pytest.mark.asyncio
async def test_portfolio_optimization_supports_all_scopes_and_strategies():
    """Every scope kind and strategy, on a book this test owns.

    It used to read the seeded broker 3 and assets 1, 2 (USD) over the last 300 days: a unit that synced EUR/USD
    through MOCKFX earlier in the run rewrote the window's last rates (1.2345 against about 1.12), the EUR value of
    the USD holdings fell 10 % in one day, no asset's mean return beat the risk-free rate any more and max-Sharpe
    was infeasible (journal 78, triage of 03/12/2026). The book here is EUR, in a fixed window of 2012.
    """
    set_test_mode(True)
    book = await store_optimization_book(uuid4().hex[:10])
    priced = [book[key] for key in OPTIMIZATION_SERIES]

    app = FastAPI()
    app.include_router(router, prefix="/api/v1")

    async def current_user():
        return SimpleNamespace(id=book["user"])

    app.dependency_overrides[get_current_user] = current_user
    date_range = {"start": OPTIMIZATION_START.isoformat(), "end": OPTIMIZATION_END.isoformat()}
    cases = [
        ({"kind": "portfolio", "broker_ids": [book["broker"]]}, "max_sharpe", {"ok", "partial"}),
        ({"kind": "asset_set", "asset_ids": priced}, "risk_parity", {"ok", "partial"}),
        # An asset with no price at all: the optimizer has nothing to work with (the unavailable branch).
        ({"kind": "asset_set", "asset_ids": [book["unpriced"]]}, "min_risk", {"unavailable"}),
    ]

    def query(scope: dict, instance_id: str, parameters: dict) -> dict:
        return {
            "scope": scope,
            "date_range": date_range,
            "target_currency": "EUR",
            "mode": "historical",
            "analytics": [{"instance_id": instance_id, "analytic_code": "portfolio_optimization", "parameters": parameters}],
        }

    try:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            for scope, strategy, expected_statuses in cases:
                response = await client.post(f"{API_BASE}/query", json=query(scope, strategy, {"strategy": strategy}))
                assert response.status_code == 200, (scope, strategy, response.text)
                item = response.json()["items"][0]
                assert item["status"] in expected_statuses, (scope, strategy, item.get("error"))
                if item["output"] is not None:
                    assert item["output"]["strategy"] == strategy
                    assert {weight["asset_id"] for weight in item["output"]["weights"]} <= set(priced), (scope, strategy)
                    assert sum(weight["weight"] for weight in item["output"]["weights"]) == pytest.approx(1.0, abs=1e-6)
                else:
                    assert item["error"]["code"] == "insufficient_history", (scope, strategy, item["error"])

            invalid = await client.post(f"{API_BASE}/query", json=query({"kind": "asset_set", "asset_ids": priced}, "invalid", {"max_weight": 0.4}))
    finally:
        await shutdown_quant_worker_pools()
        await delete_optimization_book(book)

    assert invalid.status_code == 200
    invalid_item = invalid.json()["items"][0]
    assert invalid_item["status"] == "unavailable"
    assert invalid_item["error"]["code"] == "invalid_parameters"


async def store_empty_broker(marker: str) -> dict[str, int]:
    """A user of its own, owning one broker without a single transaction; the ids."""
    async with AsyncSession(get_async_engine(), expire_on_commit=False) as session:
        user = User(username=f"risk_empty_{marker}", email=f"risk_empty_{marker}@test.com", hashed_password="fakehash", is_active=True)
        broker = Broker(name=f"Risk empty {marker}")
        session.add_all([user, broker])
        await session.flush()
        session.add(BrokerUserAccess(broker_id=broker.id, user_id=user.id, role=UserRole.OWNER, share_percentage=Decimal("1")))
        await session.commit()
        return {"user": user.id, "broker": broker.id}


async def delete_empty_broker(book: dict[str, int]) -> None:
    async with AsyncSession(get_async_engine(), expire_on_commit=False) as session:
        await session.execute(delete(BrokerUserAccess).where(BrokerUserAccess.broker_id == book["broker"]))
        await session.execute(delete(Broker).where(Broker.id == book["broker"]))
        await session.execute(delete(UserSettings).where(UserSettings.user_id == book["user"]))
        await session.execute(delete(User).where(User.id == book["user"]))
        await session.commit()


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", [{"mode": "current_composition", "composition_policy": "current_buy_and_hold"}, {"mode": "historical"}], ids=["todays-holdings", "history"])
async def test_correlation_of_a_broker_without_movements_is_unavailable_not_failed(mode):
    set_test_mode(True)
    book = await store_empty_broker(uuid4().hex[:10])

    app = FastAPI()
    app.include_router(router, prefix="/api/v1")

    async def current_user():
        return SimpleNamespace(id=book["user"])

    app.dependency_overrides[get_current_user] = current_user
    payload = {
        "scope": {"kind": "portfolio", "broker_ids": [book["broker"]]},
        "date_range": {"start": OPTIMIZATION_START.isoformat(), "end": OPTIMIZATION_END.isoformat()},
        "target_currency": "EUR",
        "analytics": [{"instance_id": "matrix", "analytic_code": "correlation"}],
        **mode,
    }
    try:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(f"{API_BASE}/query", json=payload)
    finally:
        await delete_empty_broker(book)

    assert response.status_code == 200, response.text
    (item,) = response.json()["items"]
    assert item["error"] is not None, item["status"]
    assert (item["status"], item["error"]["code"]) == ("unavailable", "insufficient_history"), item["error"]
    assert item["output"] is None


@pytest.mark.asyncio
async def test_comparison_accepts_the_two_rates_and_still_refuses_a_parameter_it_does_not_know():
    """k6 (06/10/2026): `comparison` takes the KPI's risk-free rate and target, and is still closed.

    Both instances share one request, so the control and the subject see the same portfolio, window
    and benchmark: a misspelt rate is still `invalid_parameters`, while the two real ones are accepted,
    echoed in the metadata, and answered with the benchmark's own ratios.
    """
    user_id = await fixture_user_id()

    app = FastAPI()
    app.include_router(router, prefix="/api/v1")

    async def current_user():
        return SimpleNamespace(id=user_id)

    app.dependency_overrides[get_current_user] = current_user
    end = date.today() - timedelta(days=3)
    start = end - timedelta(days=297)
    rates = {"comparison_asset_id": 1, "risk_free_annual_rate": 0.03, "target_annual_return": 0.05}
    payload = {
        "scope": {"kind": "portfolio", "broker_ids": [3]},
        "date_range": {"start": start.isoformat(), "end": end.isoformat()},
        "target_currency": "EUR",
        "mode": "historical",
        "analytics": [
            {"instance_id": "misspelt", "analytic_code": "comparison", "parameters": {"comparison_asset_id": 1, "risk_free_rate": 0.03}},
            {"instance_id": "rated", "analytic_code": "comparison", "parameters": rates},
        ],
    }

    try:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(f"{API_BASE}/query", json=payload)
    finally:
        await get_async_engine().dispose()

    assert response.status_code == 200, response.text
    items = {item["instance_id"]: item for item in response.json()["items"]}
    # The control, as it is today.
    assert items["misspelt"]["status"] == "unavailable"
    assert items["misspelt"]["error"]["code"] == "invalid_parameters"
    rated = items["rated"]
    assert rated["status"] in {"ok", "partial"}, rated["error"]
    assert rated["metadata"]["params"] == rates
    assert {"comparison_sharpe", "comparison_sortino", "items"} <= set(rated["output"])


# ---------------------------------------------------------------------------
# POST /risk/eligibility — whether each asset can take part in an analysis of a period
# (developer's decision of 24/09/2026)
# ---------------------------------------------------------------------------

ELIGIBILITY_START = date(2013, 1, 7)
ELIGIBILITY_END = date(2013, 3, 29)


def quote_days(first: date, last: date, *, step: int = 1) -> list[date]:
    return [first + timedelta(days=offset) for offset in range(0, (last - first).days + 1, step)]


def eligibility_payload(asset_ids: list[int], **overrides) -> dict[str, object]:
    return {
        "asset_ids": asset_ids,
        "date_range": {"start": ELIGIBILITY_START.isoformat(), "end": ELIGIBILITY_END.isoformat()},
        "target_currency": "EUR",
        **overrides,
    }


async def store_quoted_assets(specs: dict[str, tuple[str, list[date]]], marker: str) -> dict[str, int]:
    """Commit one asset per spec, with a price row on each of its days."""
    async with AsyncSession(get_async_engine(), expire_on_commit=False) as session:
        assets = {key: Asset(display_name=f"Eligibility {key} {marker}", currency=currency, asset_type=AssetType.STOCK) for key, (currency, _days) in specs.items()}
        session.add_all(assets.values())
        await session.flush()
        session.add_all(PriceHistory(asset_id=assets[key].id, date=day, close=Decimal("100") + offset, currency=currency, source_plugin_key="eligibility_api_test") for key, (currency, days) in specs.items() for offset, day in enumerate(days))
        await session.commit()
        return {key: asset.id for key, asset in assets.items()}


async def delete_quoted_assets(asset_ids: list[int]) -> None:
    async with AsyncSession(get_async_engine(), expire_on_commit=False) as session:
        await session.execute(delete(PriceHistory).where(PriceHistory.asset_id.in_(asset_ids)))
        await session.execute(delete(Asset).where(Asset.id.in_(asset_ids)))
        await session.commit()


@pytest.mark.asyncio
async def test_asset_eligibility_requires_auth_and_rejects_an_invalid_request_before_the_service():
    service = AsyncMock(spec=RiskService)

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app_with_service(service, authenticated=False)),
        base_url="http://test",
    ) as client:
        unauthenticated = await client.post(f"{API_BASE}/eligibility", json=eligibility_payload([1]))

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app_with_service(service, authenticated=True)),
        base_url="http://test",
    ) as client:
        no_asset = await client.post(f"{API_BASE}/eligibility", json=eligibility_payload([]))
        bad_currency = await client.post(f"{API_BASE}/eligibility", json=eligibility_payload([1], target_currency="ZZZ"))

    assert unauthenticated.status_code == 401
    assert no_asset.status_code == 422
    assert bad_currency.status_code == 422
    service.asset_eligibility.assert_not_awaited()


@pytest.mark.asyncio
async def test_asset_eligibility_judges_each_asset_on_its_own_quotes_in_request_order():
    set_test_mode(True)
    start, end = ELIGIBILITY_START, ELIGIBILITY_END
    specs = {
        # Exactly the floor, spread over the whole period.
        "eligible": ("EUR", quote_days(start, start + timedelta(days=76), step=4)),
        "too_few": ("EUR", quote_days(start, start + timedelta(days=72), step=4)),
        # Quoted, but only before the period.
        "no_prices": ("EUR", quote_days(start - timedelta(days=30), start - timedelta(days=10))),
        "late": ("EUR", quote_days(start + timedelta(days=10), end)),
        "stale": ("EUR", quote_days(start, end - timedelta(days=10))),
        # A currency with no rate to the target anywhere in the suite.
        "no_fx": ("KES", quote_days(start, end)),
        # An asset with no price at all.
        "never": ("EUR", []),
    }
    assert len(specs["eligible"][1]) == RISK_MIN_OBSERVATIONS
    assert len(specs["too_few"][1]) == RISK_MIN_OBSERVATIONS - 1

    ids = await store_quoted_assets(specs, uuid4().hex)
    # An id no asset has: verified absent, not assumed.
    unknown = max(ids.values()) + 1_000_000
    async with AsyncSession(get_async_engine(), expire_on_commit=False) as session:
        assert (await session.execute(select(Asset.id).where(Asset.id == unknown))).scalar_one_or_none() is None
    app = FastAPI()
    app.include_router(router, prefix="/api/v1")

    async def current_user():
        return SimpleNamespace(id=USER_ID)

    app.dependency_overrides[get_current_user] = current_user
    requested = [ids["stale"], ids["eligible"], ids["no_fx"], ids["eligible"], ids["late"], ids["too_few"], ids["no_prices"], ids["never"], unknown, ids["stale"]]
    try:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(f"{API_BASE}/eligibility", json=eligibility_payload(requested))
    finally:
        await delete_quoted_assets(list(ids.values()))

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["min_quotes"] == RISK_MIN_OBSERVATIONS == 20
    assert body["stale_days"] == STALE_PRICE_THRESHOLD_DAYS == 7
    # Request order, first occurrence kept, duplicates dropped.
    assert [item["asset_id"] for item in body["items"]] == [ids["stale"], ids["eligible"], ids["no_fx"], ids["late"], ids["too_few"], ids["no_prices"], ids["never"], unknown]

    by_key = {key: next(item for item in body["items"] if item["asset_id"] == asset_id) for key, asset_id in [*ids.items(), ("unknown", unknown)]}
    assert {key: (item["level"], item["reasons"]) for key, item in by_key.items()} == {
        "eligible": ("eligible", []),
        "too_few": ("ineligible", ["too_few_quotes"]),
        "no_prices": ("ineligible", ["no_prices"]),
        "no_fx": ("ineligible", ["missing_fx"]),
        "late": ("warning", ["starts_late"]),
        "stale": ("warning", ["stale_at_end"]),
        # Never priced, and an id no asset has, are told apart from no price in the period.
        "never": ("ineligible", ["no_price_history"]),
        "unknown": ("ineligible", ["no_price_history"]),
    }
    # The facts behind each verdict travel with it.
    assert (by_key["eligible"]["quotes_in_period"], by_key["eligible"]["first_quote"], by_key["eligible"]["last_quote"]) == (20, start.isoformat(), (start + timedelta(days=76)).isoformat())
    assert (by_key["no_prices"]["quotes_in_period"], by_key["no_prices"]["first_quote"], by_key["no_prices"]["last_quote"]) == (0, (start - timedelta(days=30)).isoformat(), (start - timedelta(days=10)).isoformat())
    # CP-11: the asset with no exchange rate says which conversion is missing, in its direction, and that no rate is stored at all; the others say nothing.
    assert by_key["no_fx"]["missing_fx"] == {"from_currency": "KES", "to_currency": "EUR", "first_rate_date": None}
    assert [key for key, item in by_key.items() if item["missing_fx"] is not None] == ["no_fx"]
    assert by_key["late"]["first_quote"] == (start + timedelta(days=10)).isoformat()
    assert by_key["stale"]["last_quote"] == (end - timedelta(days=10)).isoformat()
    # The quoted histories do not overlap (one ends before another begins): both fields present, null.
    assert (body["common_range"], body["suggested_range"]) == (None, None)


@pytest.mark.asyncio
async def test_asset_eligibility_carries_the_common_span_and_the_proposal_it_verified():
    set_test_mode(True)
    specs = {
        "full": ("EUR", quote_days(date(2012, 12, 1), date(2013, 6, 30))),
        # First quote 25 days into the period: eligible with a warning.
        "late": ("EUR", quote_days(date(2013, 2, 1), date(2013, 6, 30))),
    }
    ids = await store_quoted_assets(specs, uuid4().hex)
    app = FastAPI()
    app.include_router(router, prefix="/api/v1")

    async def current_user():
        return SimpleNamespace(id=USER_ID)

    app.dependency_overrides[get_current_user] = current_user
    try:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(f"{API_BASE}/eligibility", json=eligibility_payload([ids["full"], ids["late"]]))
    finally:
        await delete_quoted_assets(list(ids.values()))

    assert response.status_code == 200, response.text
    body = response.json()
    assert [(item["asset_id"], item["level"], item["reasons"]) for item in body["items"]] == [(ids["full"], "eligible", []), (ids["late"], "warning", ["starts_late"])]
    assert body["common_range"] == {"start": "2013-02-01", "end": "2013-06-30"}
    # The period trimmed to the common span, from the day after the late asset's first quote.
    assert body["suggested_range"] == {"start": "2013-02-02", "end": ELIGIBILITY_END.isoformat()}


@pytest.mark.asyncio
async def test_risk_query_answers_the_asset_detail_s_own_levels_on_one_asset():
    """RN-17: the Asset Detail's tab asks, on one asset in `current_composition`, the KPI, the asset's own risk/return pair
    (`asset_risk_return` on scope `asset`, consultant 17/11 «A») and the comparison with a reference, and a replay with nothing left — the real service on
    the populated test database answers all three, the pair being the asset's own, weight 1."""
    user_id = await fixture_user_id()

    app = FastAPI()
    app.include_router(router, prefix="/api/v1")

    async def current_user():
        return SimpleNamespace(id=user_id)

    app.dependency_overrides[get_current_user] = current_user
    end = date.today() - timedelta(days=3)
    start = end - timedelta(days=297)
    window = {"start": start.isoformat(), "end": end.isoformat()}

    try:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            # Two held, priced assets of broker 3, chosen by what they are (a measured volatility), lowest ids first.
            holdings = await client.post(
                f"{API_BASE}/query",
                json={"scope": {"kind": "portfolio", "broker_ids": [3]}, "date_range": window, "target_currency": "EUR", "mode": "current_composition", "composition_policy": "current_buy_and_hold", "analytics": [{"instance_id": "pairs", "analytic_code": "asset_risk_return"}]},
            )
            assert holdings.status_code == 200
            measured = sorted(item["asset_id"] for item in holdings.json()["items"][0]["output"]["items"] if item["volatility"] is not None)
            assert len(measured) >= 2, "premise: broker 3 holds two priced assets"
            subject, reference = measured[0], measured[1]

            response = await client.post(
                f"{API_BASE}/query",
                json={
                    "scope": {"kind": "asset", "asset_id": subject},
                    "date_range": window,
                    "target_currency": "EUR",
                    "mode": "current_composition",
                    "composition_policy": "current_buy_and_hold",
                    "analytics": [
                        {"instance_id": "kpi", "analytic_code": "historical_kpi"},
                        {"instance_id": "pair", "analytic_code": "asset_risk_return"},
                        {"instance_id": "comparison", "analytic_code": "comparison", "parameters": {"comparison_asset_id": reference}},
                        # A replay long before any seeded price: on one asset nothing is left to replay.
                        {"instance_id": "replay", "analytic_code": "stress", "parameters": {"method": "historical_replay", "replay_range": {"start": "2000-01-03", "end": "2000-03-31"}}},
                        # RN-16b: a simulation on one asset — its only holding is never left out, and its window of one
                        # holding stays in the calendar (a million-day price budget once started it before year 1).
                        {"instance_id": "simulation", "analytic_code": "simulation", "parameters": {"horizon_days": 30, "path_count": 1024}},
                    ],
                },
            )
    finally:
        await shutdown_quant_worker_pools()

    assert response.status_code == 200
    by_id = {item["instance_id"]: item for item in response.json()["items"]}
    for instance in ("kpi", "pair", "comparison"):
        assert by_id[instance]["status"] in {"ok", "partial"} and by_id[instance]["output"] is not None, by_id[instance]
        assert by_id[instance]["metadata"]["scope"] == "asset"
    pair = by_id["pair"]["output"]
    assert [(item["asset_id"], item["weight"]) for item in pair["items"]] == [(subject, 1.0)]
    assert pair["portfolio_expected_annual_return"] == pytest.approx(pair["items"][0]["expected_annual_return"], rel=1e-12)
    assert pair["portfolio_volatility"] == pytest.approx(pair["items"][0]["volatility"], rel=1e-12)
    assert by_id["comparison"]["output"]["comparison_asset_id"] == reference
    # The «nothing left» answer the tab's replay reads (`replayNothingLeft`): refused as insufficient history, the asset
    # listed with its reason and no weight (one asset is an unweighted scope) — never another code, which the tab
    # would show as a plain error.
    simulation = by_id["simulation"]
    assert simulation["status"] in {"ok", "partial"} and simulation["output"] is not None, simulation
    assert not any(warning["code"] == "simulation_asset_shorter_than_horizon" for warning in simulation["warnings"])
    replay = by_id["replay"]
    assert replay["status"] == "unavailable" and replay["error"]["code"] == "insufficient_history", replay
    assert [(item["asset_id"], item["weight"]) for item in replay["error"]["details"]["excluded_assets"]] == [(subject, None)]
    # The reason is the engine's (here the first gap it meets: prices, or FX that far back), always one the tab names.
    assert replay["error"]["details"]["excluded_assets"][0]["reason"] in {reason.value for reason in RiskHistoricalReplayExclusionReason}


# CF-6a (K14, 15/12/2026): the fields no reader uses leave the wire, never the calculation. Each name is the model
# class itself, so a renamed class breaks the import here instead of passing in silence.
CF6A_FIELDS_OFF_THE_WIRE: dict[type, tuple[str, ...]] = {
    RiskAssetSetDrawdownOutput: ("available_end", "available_start", "calculation_basis"),
    RiskAssetSetVarCvarOutput: ("horizon_days", "horizon_observations"),
    RiskCatalogDefinition: ("parameters_schema",),
    RiskComparisonOutput: ("series",),
    RiskComparisonPoint: ("comparison_cumulative_return", "comparison_drawdown", "primary_cumulative_return", "primary_drawdown"),
    RiskContributionItem: ("component_contribution", "marginal_contribution"),
    RiskHistoricalReplayAudit: ("excluded_count", "missing_history_policy", "proxy_count", "proxy_series_usage"),
    RiskHistoricalReplayDefaults: ("missing_history_policy",),
    RiskHistoricalReplayEditable: ("dates", "missing_history_policy", "proxies"),
    RiskHistoricalReplayLimits: ("maximum_calendar_days", "minimum_calendar_days"),
    RiskHistoricalReplayScenario: ("editable", "limits", "tags"),
    RiskHypotheticalShockEditable: ("manual_overrides",),
    RiskHypotheticalShockLimits: ("maximum_buckets", "maximum_shock", "minimum_shock"),
    RiskHypotheticalShockScenario: ("editable", "limits", "tags"),
    RiskScenarioCatalogStatus: ("built_in_count", "host_count", "loaded_at", "schema_version", "warning_count"),
    RiskSimulationOutput: ("horizon_days", "terminal_volatility"),
    RiskStressBucketAudit: ("bucket_shock", "candidate_bucket_ids", "shock_contribution"),
    RiskStressConfiguredBucketImpact: ("applied_asset_count", "asset_exposure_total"),
    RiskStressImpact: ("metadata_fallback", "return_source_asset_id"),
    RiskStressOutput: ("replay_range",),
    RiskVarCvarOutput: ("horizon_days",),
    RiskWarning: ("degrades_result",),
}

# CF-7a-bis: off the wire since CF-6a, then off the answer's model too. The plugin class declares the catalogue's
# five (its `validate_definition` checks them); the YAML file models hold the rest (B1), which no answer reuses.
CF7A_BIS_FIELDS_REMOVED: dict[type, tuple[str, ...]] = {
    RiskCatalogDefinition: ("algorithm_version", "description_i18n_key", "min_observations", "name_i18n_key", "output_kind"),
    RiskGeographyGroupDefinition: ("members", "schema_version"),
    RiskHistoricalReplayScenario: ("schema_version",),
    RiskHypotheticalShockScenario: ("allowed_dimensions", "schema_version"),
    # The load status and the files' paths: the loaded catalogue's alone (designer CF, 16/12/2026).
    RiskScenarioCatalogResponse: ("status",),
    RiskScenarioCatalogEntry: ("source_file",),
    RiskScenarioCatalogWarning: ("source_file",),
}

# Read by AI Export straight from the calculation: they stay on the wire too until a lot decides otherwise.
CF6A_FIELDS_KEPT: dict[type, tuple[str, ...]] = {
    RiskDrawdownOutput: ("available_end", "available_start", "calculation_basis", "maximum_drawdown_recovery_date"),
    RiskVarCvarOutput: ("horizon_observations",),
}


def test_risk_contract_publishes_no_field_without_a_reader():
    app = FastAPI()
    app.include_router(router, prefix="/api/v1")
    document = app.openapi()
    components = document["components"]["schemas"]
    # What a client can meet: the schemas reached from the routes. The type of an excluded field may stay in the
    # components as an orphan that no `$ref` reaches; it is off the wire all the same.
    reachable: set[str] = set()
    pending = [document["paths"]]
    while pending:
        node = pending.pop()
        if isinstance(node, dict):
            ref = node.get("$ref")
            if isinstance(ref, str) and ref.startswith("#/components/schemas/"):
                name = ref.rsplit("/", 1)[1]
                if name not in reachable:
                    reachable.add(name)
                    pending.append(components[name])
            pending.extend(node.values())
        elif isinstance(node, list):
            pending.extend(node)

    inventory = [(model, field) for model, fields in CF6A_FIELDS_OFF_THE_WIRE.items() for field in fields]
    assert len(inventory) == 50
    for model, field in inventory:
        assert field in model.model_fields, (model.__name__, field)
        # A dropped container's children are no longer reached at all.
        published = components[model.__name__].get("properties", {}) if model.__name__ in reachable else {}
        assert field not in published, (model.__name__, field)
    for model, fields in CF7A_BIS_FIELDS_REMOVED.items():
        published = components[model.__name__].get("properties", {}) if model.__name__ in reachable else {}
        assert not set(fields) & (set(model.model_fields) | set(published)), (model.__name__, fields)
    for model, fields in CF6A_FIELDS_KEPT.items():
        assert model.__name__ in reachable and set(fields) <= set(components[model.__name__]["properties"]), model.__name__
    assert not {"RiskComparisonPoint", "RiskHistoricalReplayEditable", "RiskHistoricalReplayLimits", "RiskHypotheticalShockEditable", "RiskHypotheticalShockLimits", "RiskScenarioCatalogStatus"} & reachable


@pytest.mark.asyncio
async def test_risk_catalog_answers_without_the_plugin_declaration_details():
    app = app_with_service(AsyncMock(spec=RiskService), authenticated=True)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(f"{API_BASE}/catalog")

    assert response.status_code == 200
    items = response.json()["items"]
    assert items
    for item in items:
        assert not {*CF6A_FIELDS_OFF_THE_WIRE[RiskCatalogDefinition], *CF7A_BIS_FIELDS_REMOVED[RiskCatalogDefinition]} & set(item), item["analytic_code"]
