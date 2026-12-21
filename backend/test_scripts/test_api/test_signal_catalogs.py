"""API tests for static Asset and FX signal catalogs."""

from __future__ import annotations

import inspect
import time
import uuid

import httpx
import pytest

from backend.app.api.v1.signals.catalog import list_asset_signal_catalog, list_fx_signal_catalog
from backend.app.config import get_settings
from backend.app.services.signals.registry import SignalPluginRegistry
from backend.test_scripts.test_server_helper import _TestingServerManager

settings = get_settings()
API_BASE = f"http://localhost:{settings.TEST_PORT}/api/v1"
TIMEOUT = 30.0

ASSET_CODES = {
    "EMA",
    "SMA",
    "RSI",
    "MACD",
    "BOLLINGER",
    "ROC",
    "STOCH_RSI",
    "KAMA",
    "PPO",
    "ATR",
    "ADX",
    "NATR",
    "AROON",
    "DONCHIAN",
    "CCI",
    "OBV",
    "MFI",
    "RISK_DRAWDOWN",
    "RISK_ROLLING_BETA",
    "RISK_ROLLING_DOWNSIDE_DEVIATION",
    "RISK_ROLLING_OMEGA",
    "RISK_ROLLING_SHARPE",
    "RISK_ROLLING_VOLATILITY",
    # Developer's decision 29 (CP-10a): ONE Rolling Return, measured in calendar days. The
    # observation-count RISK_ROLLING_RETURN is gone; the calendar plugin takes its place in the catalog.
    "ASSET_CALENDAR_ROLLING_RETURN",
}
CALENDAR_SIGNAL_CODE = "ASSET_CALENDAR_ROLLING_RETURN"
REMOVED_SIGNAL_CODE = "RISK_ROLLING_RETURN"
FX_CODES = {
    "EMA",
    "SMA",
    "RSI",
    "MACD",
    "BOLLINGER",
    "ROC",
    "STOCH_RSI",
    "KAMA",
    "PPO",
    # Z-29fx (the FX half of Y-40, V-9 of 20/10): the calendar rolling return works on an FX pair's rates too.
    "ASSET_CALENDAR_ROLLING_RETURN",
}


async def create_user_and_login(
    client: httpx.AsyncClient,
) -> None:
    username = f"signal_catalog_{int(time.time() * 1000)}_{uuid.uuid4().hex[:6]}"
    password = "TestPass123!"
    register = await client.post(
        f"{API_BASE}/auth/register",
        json={
            "username": username,
            "email": f"{username}@test.com",
            "password": password,
        },
        timeout=TIMEOUT,
    )
    assert register.status_code == 201
    login = await client.post(
        f"{API_BASE}/auth/login",
        json={
            "username": username,
            "password": password,
        },
        timeout=TIMEOUT,
    )
    assert login.status_code == 200
    session = login.cookies.get("session")
    if session:
        client.cookies.set("session", session)


@pytest.fixture(scope="module")
def test_server():
    with _TestingServerManager() as server_manager:
        if not server_manager.start_server():
            pytest.fail("Failed to start test server")
        yield server_manager


@pytest.mark.asyncio
async def test_signal_catalogs_require_authentication(test_server):
    async with httpx.AsyncClient() as client:
        asset = await client.get(
            f"{API_BASE}/assets/prices/signals",
            timeout=TIMEOUT,
        )
        fx = await client.get(
            f"{API_BASE}/fx/currencies/signals",
            timeout=TIMEOUT,
        )

    assert asset.status_code == 401
    assert fx.status_code == 401


@pytest.mark.asyncio
async def test_asset_and_fx_catalogs_are_static_and_filtered(
    test_server,
):
    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        first_asset = await client.get(
            f"{API_BASE}/assets/prices/signals",
            timeout=TIMEOUT,
        )
        second_asset = await client.get(
            f"{API_BASE}/assets/prices/signals",
            timeout=TIMEOUT,
        )
        first_fx = await client.get(
            f"{API_BASE}/fx/currencies/signals",
            timeout=TIMEOUT,
        )
        second_fx = await client.get(
            f"{API_BASE}/fx/currencies/signals",
            timeout=TIMEOUT,
        )

    assert first_asset.status_code == 200
    assert first_fx.status_code == 200
    assert first_asset.json() == second_asset.json()
    assert first_fx.json() == second_fx.json()

    # CF-7a: read as JSON, not re-validated as the model: the service's rules (value-region flag, input rules) stay in
    # the process and left the wire, so the model's own validators no longer hold on the published form.
    asset_items = first_asset.json()["items"]
    fx_items = first_fx.json()["items"]
    assert {item["signal_code"] for item in asset_items} == ASSET_CODES
    assert {item["signal_code"] for item in fx_items} == FX_CODES
    assert [item["signal_code"] for item in asset_items] == sorted(ASSET_CODES)
    assert [item["signal_code"] for item in fx_items] == sorted(FX_CODES)
    beta = next(item for item in asset_items if item["signal_code"] == "RISK_ROLLING_BETA")
    comparison_param = beta["params_schema"]["properties"]["comparison_asset_id"]
    assert comparison_param["x-control"] == "comparison_asset"
    assert "comparison_asset_param" not in beta["input_requirements"]
    assert SignalPluginRegistry.get_plugin("RISK_ROLLING_BETA").input_requirements.comparison_asset_param == "comparison_asset_id"


@pytest.mark.asyncio
async def test_the_one_rolling_return_is_the_calendar_one_with_an_open_ended_window(
    test_server,
):
    """Decision 29 (CP-10a): the Asset catalog serves ONE Rolling Return, the calendar one.

    Its window counts calendar days from a floor of one (``minimum: 1``, inclusive) and has no ceiling: the
    asset page sends long custom windows. The FX catalog serves the calendar one too since Z-29fx (an FX pair's rates
    are a resolved daily series), never the removed one.
    """
    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        asset = await client.get(
            f"{API_BASE}/assets/prices/signals",
            timeout=TIMEOUT,
        )
        fx = await client.get(
            f"{API_BASE}/fx/currencies/signals",
            timeout=TIMEOUT,
        )

    assert asset.status_code == 200
    assert fx.status_code == 200
    asset_by_code = {item["signal_code"]: item for item in asset.json()["items"]}
    fx_codes = {item["signal_code"] for item in fx.json()["items"]}

    assert sorted(code for code in asset_by_code if "ROLLING_RETURN" in code) == [CALENDAR_SIGNAL_CODE]
    assert REMOVED_SIGNAL_CODE not in fx_codes and CALENDAR_SIGNAL_CODE in fx_codes

    calendar = asset_by_code[CALENDAR_SIGNAL_CODE]
    window_schema = calendar["params_schema"]["properties"]["window_days"]
    bounds = {key: window_schema[key] for key in ("minimum", "exclusiveMinimum", "maximum", "exclusiveMaximum") if key in window_schema}
    assert bounds == {"minimum": 1}
    assert window_schema["type"] == "integer"
    assert window_schema["default"] == 30
    assert calendar["default_params"] == {"window_days": 30}
    assert calendar["compatible_domains"] == ["asset", "fx"]


@pytest.mark.asyncio
async def test_catalog_shape_is_schema_driven_without_availability(
    test_server,
):
    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        response = await client.get(
            f"{API_BASE}/assets/prices/signals",
            timeout=TIMEOUT,
        )

    for item in response.json()["items"]:
        assert item["implementation_version"]
        assert item["display_name_key"]
        assert item["description_key"]
        assert item["params_schema"]["type"] == "object"
        assert item["input_requirements"]["price_fields"]
        assert item["output_specs"]
        assert item["compatible_domains"]
        for forbidden in (
            "status",
            "availability",
            "available_points",
            "warmup_complete",
            "missing_fields",
            # CF-7a: kept on the plugin, off the wire.
            "annotation_capabilities",
            "ai_description",
            "ai_events",
            "ai_export_temporal_rules",
        ):
            assert forbidden not in item
        for removed in ("requires_events", "data_policy", "minimum_coverage", "uses_prepared_asset_series", "comparison_asset_param", "requires_meaningful_volume"):
            assert removed not in item["input_requirements"]
        assert all("supports_value_regions" not in spec for spec in item["output_specs"])


@pytest.mark.asyncio
async def test_catalog_handlers_have_no_db_or_history_dependency():
    asset_signature = inspect.signature(list_asset_signal_catalog)
    fx_signature = inspect.signature(list_fx_signal_catalog)
    assert "session" not in asset_signature.parameters
    assert "session" not in fx_signature.parameters

    asset = await list_asset_signal_catalog(_current_user=object())
    fx = await list_fx_signal_catalog(_current_user=object())
    assert len(asset.items) == 24  # RN-22: the rolling semi-deviation and the rolling Omega
    assert len(fx.items) == 10  # Z-29fx: the calendar rolling return joined the FX catalog
