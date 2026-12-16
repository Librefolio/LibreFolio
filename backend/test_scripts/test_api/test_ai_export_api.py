"""Focused ASGI tests for the component-based AI Export V1 catalog API."""

from __future__ import annotations

import json
from datetime import UTC, date, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest
from fastapi import FastAPI
from pydantic import TypeAdapter

from backend.app.api.v1.ai_export import get_ai_export_snapshot_service, router
from backend.app.api.v1.auth import get_current_user
from backend.app.schemas.ai_export_runtime import (
    AI_EXPORT_CATALOG_VERSION,
    AI_EXPORT_SCHEMA_VERSION,
    AiExportProblem,
    AiExportProblemResponse,
    AiExportSnapshotResponse,
)
from backend.app.services.ai_export.runtime_service import (
    AiExportBrokerAccessDeniedError,
    AiExportEntityNotFoundError,
    AiExportSelectionNotApplicableError,
    AiExportSnapshotService,
    AiExportSnapshotSourceError,
    AiExportUnsupportedSelectionError,
    AiExportVersionMismatchError,
)

API_BASE = "/api/v1/ai-export"
USER_ID = 41
START = date(2026, 1, 1)
END = date(2026, 3, 31)


def _app(*, authenticated: bool = False, service=None) -> FastAPI:
    app = FastAPI()
    app.include_router(router, prefix="/api/v1")

    if authenticated:

        async def override_current_user():
            return SimpleNamespace(id=USER_ID)

        app.dependency_overrides[get_current_user] = override_current_user

    if service is not None:

        def override_service():
            return service

        app.dependency_overrides[get_ai_export_snapshot_service] = override_service

    return app


#: EX-P1: one public dataset per domain (the internal ``<domain>.overview`` datasets are gone).
_PUBLIC_DATASET_BY_DOMAIN = {
    "portfolio": "portfolio.overview_and_history",
    "broker": "broker.overview_and_history",
    "asset": "asset.position_and_history",
    "fx": "fx.market_and_exposure",
}


def _dataset_selection(domain: str) -> dict[str, object]:
    return {
        "kind": "dataset",
        "id": _PUBLIC_DATASET_BY_DOMAIN[domain],
        "version": 1,
    }


def _payload(domain: str) -> dict[str, object]:
    payload: dict[str, object] = {
        "domain": domain,
        "selection": _dataset_selection(domain),
        "detail_level": "standard",
        "period": {"start": START.isoformat(), "end": END.isoformat()},
        "target_currency": "EUR",
        "expected_catalog_version": AI_EXPORT_CATALOG_VERSION,
    }
    if domain == "broker":
        payload["broker_id"] = 1
    elif domain == "asset":
        payload["asset_id"] = 7
    elif domain == "fx":
        payload["base_currency"] = "USD"
        payload["quote_currency"] = "EUR"
    return payload


def _target(domain: str) -> dict[str, object]:
    if domain == "portfolio":
        return {"kind": "portfolio"}
    if domain == "broker":
        return {"kind": "broker", "broker_id": 1}
    if domain == "asset":
        return {"kind": "asset", "asset_id": 7}
    return {
        "kind": "fx_pair",
        "base_currency": "USD",
        "quote_currency": "EUR",
    }


def _response(domain: str) -> AiExportSnapshotResponse:
    component_id = {
        "portfolio": "portfolio.summary",
        "broker": "broker.summary",
        "asset": "asset.identity",
        "fx": "fx.pair_identity",
    }[domain]
    return AiExportSnapshotResponse.model_validate(
        {
            "domain": domain,
            "selection": _dataset_selection(domain),
            "detail_level": "standard",
            "target": _target(domain),
            "meta": {
                "request_id": f"req-{domain}",
                "generated_at": datetime(2026, 3, 31, tzinfo=UTC),
                "snapshot_as_of": END,
                "exported_period": {"start": START, "end": END},
                "calculation_range": None,
                "target_currency": "EUR",
            },
            "dataset_manifest": [
                {
                    "dataset_id": _PUBLIC_DATASET_BY_DOMAIN[domain],
                    "dataset_version": 1,
                    "role": "selected",
                }
            ],
            "sections": [
                {
                    "component_id": component_id,
                    "component_version": 1,
                    "schema_id": component_id,
                    "schema_version": 1,
                    "payload": {"ok": True},
                }
            ],
        }
    )


def _service(*, result=None, error: BaseException | None = None):
    service = MagicMock(spec=AiExportSnapshotService)
    service.build_snapshot = AsyncMock(return_value=result, side_effect=error)
    return service


def _typed_problem(response: httpx.Response) -> AiExportProblem:
    envelope = AiExportProblemResponse.model_validate(response.json())
    return TypeAdapter(AiExportProblem).validate_python(envelope.detail)


@pytest.mark.asyncio
async def test_catalog_returns_8_datasets_and_13_analyses():
    app = _app()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.get(f"{API_BASE}/catalog")

    assert response.status_code == 200
    payload = response.json()
    assert payload["schema_version"] == AI_EXPORT_SCHEMA_VERSION
    assert payload["catalog_version"] == AI_EXPORT_CATALOG_VERSION
    assert {entry["id"] for entry in payload["datasets"]} == {
        "portfolio.overview_and_history",
        "portfolio.asset_history",
        "broker.overview_and_history",
        "broker.asset_history",
        "asset.position_and_history",
        "asset.market_history",
        "fx.market_and_exposure",
        "fx.market_history",
    }
    assert len(payload["analyses"]) == 13
    assert "asset.drawdown_recovery" not in {entry["id"] for entry in payload["analyses"]}
    assert "portfolio.market_events_review" not in {entry["id"] for entry in payload["analyses"]}
    assert "broker.concentration_context" not in {entry["id"] for entry in payload["analyses"]}
    assert "broker.cost_efficiency" not in {entry["id"] for entry in payload["analyses"]}
    assert "fx.conversion_planning" not in {entry["id"] for entry in payload["analyses"]}
    serialized = json.dumps(payload).lower()
    assert "prompt" not in serialized
    assert "web_research" not in serialized
    for entry in payload["datasets"]:
        assert {"period_semantics", "required_component_ids", "optional_component_ids"} <= set(entry), entry["id"]
        assert "applicability_code" not in entry, entry["id"]
    for entry in payload["analyses"]:
        assert {"required_dataset_ids", "optional_dataset_ids"} <= set(entry), entry["id"]
        assert "applicability_code" not in entry, entry["id"]


@pytest.mark.asyncio
async def test_snapshot_requires_authentication():
    app = _app(service=_service(result=_response("portfolio")))
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post(
            f"{API_BASE}/snapshot",
            json=_payload("portfolio"),
        )

    assert response.status_code == 401


@pytest.mark.asyncio
@pytest.mark.parametrize("domain", ["portfolio", "broker", "asset", "fx"])
async def test_authenticated_four_domains_return_new_snapshot_contract(domain: str):
    expected = _response(domain)
    service = _service(result=expected)
    app = _app(authenticated=True, service=service)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post(
            f"{API_BASE}/snapshot",
            json=_payload(domain),
        )

    assert response.status_code == 200
    body = response.json()
    assert body["meta"]["snapshot_as_of"] == END.isoformat()
    assert "stats" not in body
    assert {"earliest_calculation_date", "warmup_policy"}.isdisjoint(body["meta"])
    validated = AiExportSnapshotResponse.model_validate(body)
    assert validated.domain == domain
    assert validated.selection.kind == "dataset"
    service.build_snapshot.assert_awaited_once()
    assert service.build_snapshot.await_args.args[0] == USER_ID


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("error", "status_code", "code"),
    [
        (
            AiExportBrokerAccessDeniedError((3, 2)),
            403,
            "broker_access_denied",
        ),
        (AiExportEntityNotFoundError("missing"), 404, "entity_not_found"),
        (
            AiExportVersionMismatchError(
                "selection.version",
                expected=1,
                actual=2,
            ),
            409,
            "version_mismatch",
        ),
        (
            AiExportUnsupportedSelectionError("portfolio.unknown"),
            422,
            "unsupported_selection",
        ),
        (
            AiExportSelectionNotApplicableError(
                "requires_position",
                "no_position",
            ),
            422,
            "selection_not_applicable",
        ),
        (
            AiExportSnapshotSourceError(
                "portfolio.summary",
                retryable=False,
            ),
            503,
            "snapshot_source_failure",
        ),
        (
            AiExportSnapshotSourceError(
                "fx.rate_ohlc",
                retryable=False,
                reason_code="fx_no_usable_rate",
            ),
            503,
            "snapshot_source_failure",
        ),
    ],
)
async def test_typed_problem_mapping(error, status_code: int, code: str):
    app = _app(authenticated=True, service=_service(error=error))
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post(
            f"{API_BASE}/snapshot",
            json=_payload("portfolio"),
        )

    assert response.status_code == status_code
    problem = _typed_problem(response)
    assert problem.code == code
    assert problem.selection_id == "portfolio.overview_and_history"
    if isinstance(error, AiExportSelectionNotApplicableError):
        # The 422 body keeps the code that the catalogue no longer publishes.
        assert problem.applicability_code == "requires_position"
        assert problem.reason_code == "no_position"
    if isinstance(error, AiExportSnapshotSourceError) and error.reason_code:
        assert problem.reason_code == error.reason_code


@pytest.mark.asyncio
async def test_legacy_task_payload_is_rejected_by_public_v1_contract():
    payload = _payload("portfolio")
    payload["task"] = "pac_planning"
    payload["date_range"] = payload.pop("period")
    app = _app(
        authenticated=True,
        service=_service(result=_response("portfolio")),
    )
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post(f"{API_BASE}/snapshot", json=payload)

    assert response.status_code == 422


def test_openapi_declares_new_discriminators_and_typed_problem_statuses():
    schema = _app().openapi()
    operation = schema["paths"][f"{API_BASE}/snapshot"]["post"]
    request_schema = operation["requestBody"]["content"]["application/json"]["schema"]

    assert request_schema["discriminator"]["propertyName"] == "domain"
    assert {"403", "404", "409", "422", "503"} <= set(operation["responses"])
    schema_text = json.dumps(schema)
    assert '"AiExportDatasetSelection"' in schema_text
    assert '"AiExportAnalysisSelection"' in schema_text
    assert '"AiExportTechnicalSamplingManifest"' in schema_text
    assert '"AiExportEventSelectionManifest"' in schema_text
    assert '"task"' not in json.dumps(request_schema)

    components = schema["components"]["schemas"]
    dataset_entry = components["AiExportDatasetCatalogEntry"]["properties"]
    analysis_entry = components["AiExportAnalysisCatalogEntry"]["properties"]
    meta = components["AiExportSnapshotMeta"]["properties"]
    snapshot = components["AiExportSnapshotResponse"]["properties"]
    assert {"period_semantics", "required_component_ids", "optional_component_ids"} <= set(dataset_entry)
    assert {"required_dataset_ids", "optional_dataset_ids"} <= set(analysis_entry)
    assert {"exported_period", "snapshot_as_of"} <= set(meta)
    assert "sections" in snapshot
    assert "applicability_code" in components["AiExportSelectionNotApplicableProblem"]["properties"]
    assert "applicability_code" not in dataset_entry
    assert "applicability_code" not in analysis_entry
    assert {"earliest_calculation_date", "warmup_policy"}.isdisjoint(meta)
    assert "stats" not in snapshot
    assert "AiExportSnapshotStats" not in components
