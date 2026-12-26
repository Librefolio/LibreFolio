"""
FX API Tests.

Tests for Foreign Exchange (FX) endpoints:
- GET /fx/providers (list FX providers with target currencies)
- POST /fx/providers/routes (CRUD for pair sources)
- POST /fx/sync (sync rates from providers)
- POST /fx/convert (currency conversion)
- POST /fx/rates (manual rate upsert)
- DELETE /fx/rates (rate deletion)

Note: The former GET /fx/currencies endpoint was removed and absorbed
by GET /fx/providers which now includes target_currencies per provider.
"""

import time
from datetime import date, timedelta
from decimal import Decimal

import httpx
import pytest

from backend.app.api.v1.fx import currencies as convert_route
from backend.app.config import get_settings
from backend.app.schemas import FXBulkDeleteResponse, FXBulkUpsertResponse, FXConvertResponse
from backend.app.schemas.common import Currency, DateRangeModel
from backend.app.schemas.fx import (
    FXConversionRequest,
    FXConversionRouteReadItem,
    FXConversionRoutesResponse,
    FXCreateRoutesResponse,
    FXDeleteItem,
    FXDeleteRouteItem,
    FXProviderInfo,
    FXUpsertItem,
)
from backend.app.schemas.refresh import FXSyncBulkResponse
from backend.app.utils.datetime_utils import latest_range_end
from backend.test_scripts.test_server_helper import _TestingServerManager
from backend.test_scripts.test_utils import print_info, print_section, print_success, unique_id

settings = get_settings()
API_BASE = f"http://localhost:{settings.TEST_PORT}/api/v1"
TIMEOUT = 30


async def create_user_and_login(client: httpx.AsyncClient) -> None:
    """Create a test user, login, and set session cookie on client."""
    username = f"fx_test_{unique_id('FX')}"
    email = f"{username}@test.com"
    password = "TestPass123!"

    resp = await client.post(
        f"{API_BASE}/auth/register",
        json={"username": username, "email": email, "password": password},
        timeout=TIMEOUT,
    )
    if resp.status_code != 201:
        raise Exception(f"Failed to create user: {resp.text}")

    login_resp = await client.post(
        f"{API_BASE}/auth/login",
        json={"username": username, "password": password},
        timeout=TIMEOUT,
    )
    if login_resp.status_code != 200:
        raise Exception(f"Failed to login: {login_resp.text}")

    session = login_resp.cookies.get("session")
    if session:
        client.cookies.set("session", session)


def _route_json(base: str, quote: str, provider: str, priority: int = 1) -> dict:
    """Build a 1-step route JSON payload for tests."""
    return {
        "base": base,
        "quote": quote,
        "priority": priority,
        "chain_steps": [{"from": base, "to": quote, "provider": provider}],
    }


# ============================================================================
# PYTEST FIXTURES
# ============================================================================


@pytest.fixture(scope="module")
def test_server():
    """
    Start test server once for all tests in this module.

    The server will be automatically started before tests run and stopped after.
    """
    with _TestingServerManager() as server_manager:
        if not server_manager.start_server():
            pytest.fail("Failed to start test server")
        yield server_manager
        # Server automatically stopped by context manager


# ============================================================================
# TEST FUNCTIONS
# ============================================================================

# Public providers whose get_supported_currencies() is a static list: GET /fx/providers
# filtered on these answers without any outbound call. ECB fetches its list from the ECB
# API and SNB its currency map from data.snb.ch (SNBProvider._ensure_currency_map), so
# their live checks stay in test_external/test_fx_providers.py::test_supported_currencies.
_STATIC_FX_PROVIDERS = ("FED", "BOE")
# Every provider GET /fx/providers must list (MANUAL and the MOCKFX* test providers are hidden).
_PUBLIC_FX_PROVIDERS = frozenset({"ECB", "FED", "BOE", "SNB"})


@pytest.mark.asyncio
async def test_providers_include_target_currencies(test_server):
    """Test 1: GET /fx/providers - Providers include target_currencies field.

    This test replaces the former test_get_currencies which tested the now-removed
    GET /fx/currencies endpoint. Target currencies are now part of the providers response.

    The contract is checked on FED and BOE only: their get_supported_currencies()
    returns a static list, so the endpoint answers without any network call. ECB and
    SNB fetch their lists live (ECB API, data.snb.ch): those checks live in
    test_external/test_fx_providers.py::test_supported_currencies.
    """
    print_section("Test 1: GET /fx/providers - target_currencies")

    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        response = await client.get(
            f"{API_BASE}/fx/providers",
            params={"providers": list(_STATIC_FX_PROVIDERS)},
            timeout=TIMEOUT,
        )

        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"

        providers = [FXProviderInfo(**p) for p in response.json()]
        codes = sorted(p.code for p in providers)
        assert codes == sorted(_STATIC_FX_PROVIDERS), f"Expected exactly {sorted(_STATIC_FX_PROVIDERS)}, got {codes}"

        for provider in providers:
            # Validate target_currencies field exists and is populated
            assert hasattr(provider, "target_currencies"), f"Provider {provider.code} should have target_currencies field"
            assert isinstance(provider.target_currencies, list), f"target_currencies should be a list for {provider.code}"
            assert len(provider.target_currencies) > 0, f"Provider {provider.code} should have at least one target currency"

            # Validate currency codes format
            for currency in provider.target_currencies:
                assert len(currency) == 3, f"Currency code should be 3 chars: {currency} (provider: {provider.code})"
                assert currency.isupper(), f"Currency code should be uppercase: {currency} (provider: {provider.code})"

            # Base currency should be included in target currencies
            assert provider.base_currency in provider.target_currencies, f"Base currency {provider.base_currency} should be in target_currencies for {provider.code}"

            # A list that is there is never flagged as missing (B-4: the flag only marks a failed, empty fetch)
            assert provider.currencies_unavailable is False, f"Provider {provider.code} is flagged unavailable with {len(provider.target_currencies)} currencies"

            print_success(f"✓ {provider.code}: {len(provider.target_currencies)} target currencies, " f"base_currencies={provider.base_currencies}")


@pytest.mark.asyncio
async def test_old_currencies_endpoint_removed(test_server):
    """Test 1b: GET /fx/currencies - Should return 404/405 (endpoint removed)."""
    print_section("Test 1b: GET /fx/currencies - Removed endpoint")

    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        response = await client.get(f"{API_BASE}/fx/currencies", timeout=TIMEOUT)

        assert response.status_code in (404, 405), f"Expected 404 or 405 for removed endpoint, got {response.status_code}"

        print_success("✓ GET /fx/currencies correctly removed (returns 404/405)")


@pytest.mark.asyncio
async def test_get_providers(test_server):
    """Test 2: GET /fx/providers - List FX providers with full info.

    The full-info contract and the providers filter are checked on FED and BOE, whose
    currency lists are static (no network). The unfiltered calls check provider codes
    only: answering them, the server still asks ECB and SNB for their currencies live,
    so their target_currencies are not asserted. The live ECB and SNB lists are checked
    in test_external/test_fx_providers.py::test_supported_currencies.
    """
    print_section("Test 2: GET /fx/providers")

    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        response = await client.get(f"{API_BASE}/fx/providers", timeout=TIMEOUT)

        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"

        # Unfiltered: provider codes only (see docstring)
        listed = {FXProviderInfo(**p).code for p in response.json()}
        missing = _PUBLIC_FX_PROVIDERS - listed
        assert not missing, f"Public providers missing from the list: {sorted(missing)} (got {sorted(listed)})"

        print_success(f"✓ Found {len(listed)} providers")
        print_info(f"  Providers: {', '.join(sorted(listed))}")

        # 2a. Full provider info, on the providers with a static currency list
        print_info(f"2a. Full info ({', '.join(_STATIC_FX_PROVIDERS)})")
        response_static = await client.get(
            f"{API_BASE}/fx/providers",
            params={"providers": list(_STATIC_FX_PROVIDERS)},
            timeout=TIMEOUT,
        )
        assert response_static.status_code == 200, f"Expected 200, got {response_static.status_code}: {response_static.text}"

        # Parse response as List[FXProviderInfo]
        providers = [FXProviderInfo(**p) for p in response_static.json()]
        static_codes = sorted(p.code for p in providers)
        assert static_codes == sorted(_STATIC_FX_PROVIDERS), f"Expected exactly {sorted(_STATIC_FX_PROVIDERS)}, got {static_codes}"

        # Validate each provider
        for provider in providers:
            assert provider.code, "Provider should have code"
            assert provider.name, f"Provider {provider.code} should have name"
            assert provider.base_currency, f"Provider {provider.code} should have base_currency"
            assert provider.base_currencies, f"Provider {provider.code} should have base_currencies"
            assert provider.target_currencies, f"Provider {provider.code} should have target_currencies"
            assert hasattr(provider, "icon_url"), f"Provider {provider.code} should have icon_url field"
            # base_currency should be in base_currencies
            assert provider.base_currency in provider.base_currencies, f"base_currency {provider.base_currency} should be in base_currencies ({provider.code})"

        print_success(f"✓ Full info valid for {', '.join(static_codes)}")

        # 2b. Test providers filter (single provider)
        print_info("2b. Filter by single provider (FED)")
        response_filtered = await client.get(
            f"{API_BASE}/fx/providers",
            params={"providers": ["FED"]},
            timeout=TIMEOUT,
        )
        assert response_filtered.status_code == 200
        filtered = [FXProviderInfo(**p) for p in response_filtered.json()]
        assert len(filtered) == 1, f"Expected 1 provider, got {len(filtered)}"
        assert filtered[0].code == "FED"
        print_success("✓ Single provider filter works")

        # 2c. Test providers filter (multiple providers)
        print_info("2c. Filter by multiple providers (FED, BOE)")
        response_multi = await client.get(
            f"{API_BASE}/fx/providers",
            params={"providers": ["FED", "BOE"]},
            timeout=TIMEOUT,
        )
        assert response_multi.status_code == 200
        multi = [FXProviderInfo(**p) for p in response_multi.json()]
        assert len(multi) == 2, f"Expected 2 providers, got {len(multi)}"
        codes = {p.code for p in multi}
        assert codes == {"FED", "BOE"}, f"Expected FED & BOE, got {codes}"
        print_success("✓ Multi-provider filter works")

        # 2d. No filter returns all providers (codes only, see docstring)
        print_info("2d. No filter returns all")
        response_all = await client.get(f"{API_BASE}/fx/providers", timeout=TIMEOUT)
        assert response_all.status_code == 200, f"Expected 200, got {response_all.status_code}: {response_all.text}"
        all_codes = {FXProviderInfo(**p).code for p in response_all.json()}
        missing_all = _PUBLIC_FX_PROVIDERS - all_codes
        assert not missing_all, f"Public providers missing from the list: {sorted(missing_all)} (got {sorted(all_codes)})"
        print_success(f"✓ No filter returns {len(all_codes)} providers, public ones included")


@pytest.mark.asyncio
async def test_pair_sources_crud(test_server):
    """Test 3: POST /fx/providers/routes - CRUD operations for pair sources."""
    print_section("Test 3: POST /fx/providers/routes - CRUD")

    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        # 3a. List all pair sources (empty or existing)
        print_info("3a. List pair sources")
        response = await client.get(f"{API_BASE}/fx/providers/routes", timeout=TIMEOUT)
        assert response.status_code == 200, f"GET failed: {response.status_code}"
        sources_response = FXConversionRoutesResponse(**response.json())
        print_success(f"✓ Listed {len(sources_response.items)} initial sources")

        # 3b. Create a new pair source
        print_info("3b. Create route (EUR/USD)")
        create_request_sources = [_route_json("EUR", "USD", "ECB", priority=2)]
        response = await client.post(
            f"{API_BASE}/fx/providers/routes",
            json=create_request_sources,
            timeout=TIMEOUT,
        )
        assert response.status_code == 201, f"POST failed: {response.status_code}: {response.text}"
        create_response = FXCreateRoutesResponse(**response.json())
        assert create_response.success_count == 1, "Should create 1 source"
        # CF-4: a request with a failed route answers 400 with its results, so a 201 has no failures to count.
        assert "error_count" not in response.json(), "error_count is not part of the answer"
        print_success("✓ Pair source created")

        # 3c. Read back to verify
        print_info("3c. Read back to verify")
        response = await client.get(f"{API_BASE}/fx/providers/routes", timeout=TIMEOUT)
        assert response.status_code == 200, f"GET failed: {response.status_code}"
        sources_response = FXConversionRoutesResponse(**response.json())
        usd_eur_sources = [s for s in sources_response.items if s.base == "EUR" and s.quote == "USD"]
        assert len(usd_eur_sources) > 0, "EUR/USD source should exist"
        print_success("✓ Pair source verified")

        # 3d. Update priority
        print_info("3d. Update priority")
        update_request_sources = [_route_json("EUR", "USD", "ECB", priority=3)]
        response = await client.post(
            f"{API_BASE}/fx/providers/routes",
            json=update_request_sources,
            timeout=TIMEOUT,
        )
        assert response.status_code == 201, f"POST failed: {response.status_code}"
        update_response = FXCreateRoutesResponse(**response.json())
        assert update_response.success_count == 1, "Should update 1 source"
        print_success("✓ Priority updated")

        # 3e. Delete pair source
        print_info("3e. Delete pair source")

        delete_request_sources = [FXDeleteRouteItem(base="EUR", quote="USD")]
        response = await client.request(
            method="DELETE",
            url=f"{API_BASE}/fx/providers/routes",
            json=[s.model_dump(mode="json") for s in delete_request_sources],
            headers={"Content-Type": "application/json"},
            timeout=TIMEOUT,
        )
        assert response.status_code == 200, f"DELETE failed: {response.status_code}: {response.text}"
        print_success("✓ Pair source deleted")


@pytest.mark.asyncio
async def test_sync_rates(test_server):
    """Test 4: POST /fx/currencies/sync - Pair-based sync."""
    print_section("Test 4: POST /fx/currencies/sync")

    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        today = date.today()
        yesterday = today - timedelta(days=1)

        # Ensure pair sources exist. MOCKFX, not ECB: a real provider would make this
        # test reach the internet, so its duration would depend on someone else's servers
        # and its result on what they answer. MOCKFX returns MOCKFX_FIXED_RATE for every
        # date, which is what lets the assertions below be exact instead of approximate.
        await client.post(
            f"{API_BASE}/fx/providers/routes",
            json=[{"base": "EUR", "quote": "GBP", "priority": 1, "chain_steps": [{"from": "EUR", "to": "GBP", "provider": "MOCKFX"}]}],
            timeout=TIMEOUT,
        )

        # Sync rates using POST with pair slugs
        response = await client.post(
            f"{API_BASE}/fx/currencies/sync",
            json={
                "pairs": ["EUR-GBP"],
                "start": yesterday.isoformat(),
                "end": yesterday.isoformat(),
            },
            timeout=TIMEOUT,
        )

        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"

        sync_response = FXSyncBulkResponse(**response.json())
        assert len(sync_response.results) == 1
        pr = sync_response.results[0]
        assert pr.pair == "EUR-GBP"
        assert pr.provider_used == "MOCKFX", f"Expected MOCKFX to serve the pair, got {pr.provider_used}"
        assert pr.points_fetched >= 1, f"Expected at least one point fetched, got {pr.points_fetched}"
        assert not pr.errors, f"Unexpected errors: {pr.errors}"
        print_success(f"✓ Sync completed: status={pr.status}, pts_changed={pr.points_changed}")

        # Cleanup
        await client.request(
            "DELETE",
            f"{API_BASE}/fx/providers/routes",
            json=[{"base": "EUR", "quote": "GBP"}],
            timeout=TIMEOUT,
        )


@pytest.mark.asyncio
async def test_sync_rates_auto_config(test_server):
    """Test 4b: POST /fx/currencies/sync - Auto-config mode with pair sources."""
    print_section("Test 4b: POST /fx/currencies/sync - Auto-config")

    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        today = date.today()
        yesterday = today - timedelta(days=1)

        # Step 1: Create pair source configuration in DB
        print_info("Step 1: Configure pair sources in DB")

        routes = [
            _route_json("EUR", "USD", "MOCKFX"),
            _route_json("GBP", "USD", "MOCKFX"),
        ]

        create_response = await client.post(
            f"{API_BASE}/fx/providers/routes",
            json=routes,
            timeout=TIMEOUT,
        )
        assert create_response.status_code == 201, f"Expected 201, got {create_response.status_code}: {create_response.text}"

        create_data = FXCreateRoutesResponse(**create_response.json())
        assert create_data.success_count >= 2, "Should create at least 2 pair sources"
        print_success(f"✓ Created {create_data.success_count} pair sources")

        # Step 2: Sync rates using POST with pair slugs
        print_info("Step 2: Sync rates using pair slugs")

        sync_response = await client.post(
            f"{API_BASE}/fx/currencies/sync",
            json={
                "pairs": ["EUR-USD", "GBP-USD"],
                "start": yesterday.isoformat(),
                "end": yesterday.isoformat(),
            },
            timeout=TIMEOUT,
        )

        assert sync_response.status_code == 200, f"Expected 200, got {sync_response.status_code}: {sync_response.text}"

        sync_data = FXSyncBulkResponse(**sync_response.json())
        assert len(sync_data.results) == 2
        print_success(f"✓ Auto-config sync: {sync_data.success_count}/{len(sync_data.results)} ok")
        for pr in sync_data.results:
            print_info(f"  {pr.pair}: status={pr.status}, pts={pr.points_changed}")

        # Step 3: Cleanup - delete pair sources
        print_info("Step 3: Cleanup pair sources")

        delete_sources = [
            FXDeleteRouteItem(base="EUR", quote="USD"),
            FXDeleteRouteItem(base="GBP", quote="USD"),
        ]
        delete_response = await client.request(
            method="DELETE",
            url=f"{API_BASE}/fx/providers/routes",
            json=[s.model_dump(mode="json") for s in delete_sources],
            timeout=TIMEOUT,
        )

        assert delete_response.status_code == 200, f"Expected 200, got {delete_response.status_code}"
        print_success("✓ Cleanup completed")


@pytest.mark.asyncio
async def test_convert_currency(test_server):
    """Test 5: POST /fx/currencies/convert - Currency conversion."""
    print_section("Test 5: POST /fx/currencies/convert")

    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        today = date.today()

        # First, ensure we have rates (sync via POST). MOCKFX keeps this off the network:
        # the conversion asserted below runs on the MANUAL EUR/USD rate seeded right after,
        # so what this sync provides is state, not the value under test.
        await client.post(
            f"{API_BASE}/fx/providers/routes",
            json=[{"base": "EUR", "quote": "GBP", "priority": 1, "chain_steps": [{"from": "EUR", "to": "GBP", "provider": "MOCKFX"}]}],
            timeout=TIMEOUT,
        )
        await client.post(
            f"{API_BASE}/fx/currencies/sync",
            json={
                "pairs": ["EUR-GBP"],
                "start": (today - timedelta(days=7)).isoformat(),
                "end": today.isoformat(),
            },
            timeout=TIMEOUT,
        )

        # Ensure a EUR/USD rate exists so the USD→EUR conversion below is
        # self-contained (no implicit dependency on residual state from other
        # tests). We insert a MANUAL rate for the window we will query.
        manual_upsert = [
            FXUpsertItem(
                **{"date": today - timedelta(days=d)},
                base="EUR",
                quote="USD",
                rate=Decimal("1.10"),
                source="MANUAL",
            )
            for d in range(0, 3)
        ]
        await client.post(
            f"{API_BASE}/fx/currencies/rate",
            json=[r.model_dump(mode="json") for r in manual_upsert],
            timeout=TIMEOUT,
        )

        # Now convert (use List directly)
        conversions = [
            FXConversionRequest(
                from_amount=Currency(code="USD", amount=Decimal("100")),
                **{"to": "EUR"},  # Use dict unpacking for aliased fields test
                date_range=DateRangeModel(start=today - timedelta(days=1)),
            )
        ]

        response = await client.post(
            f"{API_BASE}/fx/currencies/convert",
            json=[c.model_dump(mode="json") for c in conversions],
            timeout=TIMEOUT,
        )

        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"

        convert_response = FXConvertResponse(**response.json())

        if len(convert_response.results) > 0:
            result = convert_response.results[0]
            assert result.from_amount.amount == Decimal("100"), "Original amount should be 100"
            assert result.from_amount.code == "USD", "From currency should be USD"
            assert result.to_amount.code == "EUR", "To currency should be EUR"
            assert result.to_amount.amount > 0, "Converted amount should be positive"
            print_success(f"✓ Converted 100 USD to {result.to_amount.amount} EUR")
        else:
            print_info("ℹ️  No conversion result (rate may not be available)")


@pytest.mark.asyncio
async def test_convert_missing_rate(test_server):
    """Test 6: POST /fx/currencies/convert - Conversion with missing rate."""
    print_section("Test 6: POST /fx/currencies/convert - Missing Rate")

    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        # Use a fake currency pair that definitely doesn't exist
        conversions = [
            {
                "from_amount": {"code": "xxx", "amount": "100"},
                "to": "yyy",
                "date_range": {"start": date.today().isoformat()},
            }
        ]

        response = await client.post(f"{API_BASE}/fx/currencies/convert", json=conversions, timeout=TIMEOUT)

        # Should either return 200 with errors or 4xx
        if response.status_code == 200:
            convert_response = FXConvertResponse(**response.json())
            assert len(convert_response.errors) > 0 or len(convert_response.results) == 0, "Should have errors or no results for invalid currencies"
            print_success("✓ Missing rate handled gracefully (errors in response)")
        else:
            assert response.status_code in [
                400,
                404,
                422,
            ], f"Expected 400/404/422 for invalid currencies, got {response.status_code}"
            print_success(f"✓ Missing rate rejected with {response.status_code}")


@pytest.mark.asyncio
async def test_manual_rate_upsert(test_server):
    """Test 7: POST /fx/currencies/rate - Manual rate upsert."""
    print_section("Test 7: POST /fx/currencies/rate - Manual Upsert")

    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        today = date.today()

        # Upsert a test rate (use List directly)
        rates = [
            FXUpsertItem(
                **{"date": today},  # Use dict unpacking for aliased field
                base="GBP",
                quote="USD",
                rate=Decimal("1.25"),
                source="MANUAL",
            )
        ]

        response = await client.post(
            f"{API_BASE}/fx/currencies/rate",
            json=[r.model_dump(mode="json") for r in rates],
            timeout=TIMEOUT,
        )

        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"

        upsert_response = FXBulkUpsertResponse(**response.json())

        assert upsert_response.success_count == 1, "Should have 1 success"
        assert len(upsert_response.results) == 1, "Should have 1 result"

        result = upsert_response.results[0]
        assert result.success, "Upsert should succeed"
        assert result.base == "GBP", "Base should be GBP"
        assert result.quote == "USD", "Quote should be USD"
        assert result.rate == Decimal("1.25"), "Rate should be 1.25"
        assert result.action in ["inserted", "updated"], f"Invalid action: {result.action}"

        print_success(f"✓ Rate {result.action}: GBP/USD = 1.25")


@pytest.mark.asyncio
async def test_bulk_conversions(test_server):
    """Test 8: POST /fx/currencies/convert - Bulk conversions."""
    print_section("Test 8: POST /fx/currencies/convert - Bulk")

    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        today = date.today()

        # Setup: Ensure we have some rates
        upsert_rates = [
            FXUpsertItem(**{"date": today}, base="USD", quote="EUR", rate=Decimal("0.85"), source="MANUAL"),
            FXUpsertItem(**{"date": today}, base="GBP", quote="USD", rate=Decimal("1.25"), source="MANUAL"),
        ]
        await client.post(
            f"{API_BASE}/fx/currencies/rate",
            json=[r.model_dump(mode="json") for r in upsert_rates],
            timeout=TIMEOUT,
        )

        # Bulk convert
        conversions = [
            FXConversionRequest(
                from_amount=Currency(code="USD", amount=Decimal("100")),
                to="EUR",
                date_range=DateRangeModel(start=today),
            ),
            FXConversionRequest(
                from_amount=Currency(code="GBP", amount=Decimal("200")),
                to="USD",
                date_range=DateRangeModel(start=today),
            ),
        ]

        response = await client.post(
            f"{API_BASE}/fx/currencies/convert",
            json=[c.model_dump(mode="json") for c in conversions],
            timeout=TIMEOUT,
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"

        convert_response = FXConvertResponse(**response.json())
        assert len(convert_response.results) == 2, "Should have 2 results"

        print_success(f"✓ Bulk conversion completed: {len(convert_response.results)} results")


@pytest.mark.asyncio
async def test_bulk_rate_upserts(test_server):
    """Test 9: POST /fx/currencies/rate - Bulk rate upserts."""
    print_section("Test 9: POST /fx/currencies/rate - Bulk Upserts")

    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        today = date.today()

        # Bulk upsert
        rates = [
            FXUpsertItem(**{"date": today}, base="EUR", quote="USD", rate=Decimal("1.10"), source="MANUAL"),
            FXUpsertItem(**{"date": today}, base="JPY", quote="USD", rate=Decimal("0.0067"), source="MANUAL"),
            FXUpsertItem(**{"date": today}, base="CHF", quote="USD", rate=Decimal("1.12"), source="MANUAL"),
        ]

        response = await client.post(
            f"{API_BASE}/fx/currencies/rate",
            json=[r.model_dump(mode="json") for r in rates],
            timeout=TIMEOUT,
        )

        assert response.status_code == 200, f"Expected 200, got {response.status_code}"

        upsert_response = FXBulkUpsertResponse(**response.json())
        assert upsert_response.success_count == 3, f"Expected 3 successes, got {upsert_response.success_count}"
        assert len(upsert_response.results) == 3, "Should have 3 results"

        print_success(f"✓ Bulk upsert: {upsert_response.success_count} rates inserted/updated")


@pytest.mark.asyncio
async def test_delete_rates(test_server):
    """Test 10: DELETE /fx/currencies/rate - Rate deletion."""
    print_section("Test 10: DELETE /fx/currencies/rate")

    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        today = date.today()
        yesterday = today - timedelta(days=1)

        # Setup: Insert some test rates
        upsert_rates = [
            FXUpsertItem(
                **{"date": yesterday},
                base="AUD",
                quote="USD",
                rate=Decimal("0.65"),
                source="MANUAL",
            ),
            FXUpsertItem(**{"date": today}, base="AUD", quote="USD", rate=Decimal("0.66"), source="MANUAL"),
        ]
        await client.post(
            f"{API_BASE}/fx/currencies/rate",
            json=[r.model_dump(mode="json") for r in upsert_rates],
            timeout=TIMEOUT,
        )

        # Delete rate range
        deletions = [
            FXDeleteItem(
                **{"from": "AUD", "to": "USD"},  # Use dict unpacking for aliased fields
                date_range=DateRangeModel(start=yesterday, end=today),
            )
        ]

        response = await client.request(
            method="DELETE",
            url=f"{API_BASE}/fx/currencies/rate",
            json=[d.model_dump(mode="json") for d in deletions],
            headers={"Content-Type": "application/json"},
            timeout=TIMEOUT,
        )

        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"

        delete_response = FXBulkDeleteResponse(**response.json())
        assert len(delete_response.results) == 1, "Should have 1 result"

        result = delete_response.results[0]
        # CF-4: what was deleted is deleted_count; the number of rates found before is not part of the answer.
        assert "existing_count" not in response.json()["results"][0], "existing_count is not part of the answer"
        assert result.success, "Deletion should succeed"
        assert result.deleted_count >= 0, "Deleted count should be non-negative"

        print_success(f"✓ Deleted {result.deleted_count} rates (AUD/USD)")


@pytest.mark.asyncio
async def test_invalid_requests(test_server):
    """Test 11: Invalid request handling."""
    print_section("Test 11: Invalid Request Handling")

    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        # 11a. Invalid currency code (too short)
        print_info("11a. Invalid currency code")
        request = {
            "conversions": [
                {
                    "amount": "100",
                    "from": "US",  # Too short
                    "to": "EUR",
                    "start_date": date.today().isoformat(),
                }
            ]
        }
        response = await client.post(f"{API_BASE}/fx/currencies/convert", json=request, timeout=TIMEOUT)
        assert response.status_code == 422, f"Expected 422 for invalid currency, got {response.status_code}"
        print_success("✓ Invalid currency rejected with 422")

        # 11b. Negative amount
        print_info("11b. Negative amount")
        request = {
            "conversions": [
                {
                    "amount": "-100",
                    "from": "USD",
                    "to": "EUR",
                    "start_date": date.today().isoformat(),
                }
            ]
        }
        response = await client.post(f"{API_BASE}/fx/currencies/convert", json=request, timeout=TIMEOUT)
        assert response.status_code == 422, f"Expected 422 for negative amount, got {response.status_code}"
        print_success("✓ Negative amount rejected with 422")

        # 11c. Missing required field
        print_info("11c. Missing required field")
        request = {
            "conversions": [
                {
                    "amount": "100",
                    "from": "USD",
                    # Missing "to" field
                    "start_date": date.today().isoformat(),
                }
            ]
        }
        response = await client.post(f"{API_BASE}/fx/currencies/convert", json=request, timeout=TIMEOUT)
        assert response.status_code == 422, f"Expected 422 for missing field, got {response.status_code}"
        print_success("✓ Missing field rejected with 422")

        # 11d. Invalid rate (zero)
        print_info("11d. Invalid rate (zero)")
        request = {
            "rates": [
                {
                    "date": date.today().isoformat(),
                    "base": "USD",
                    "quote": "EUR",
                    "rate": "0",  # Zero rate
                    "source": "MANUAL",
                }
            ]
        }
        response = await client.post(f"{API_BASE}/fx/currencies/rate", json=request, timeout=TIMEOUT)
        assert response.status_code == 422, f"Expected 422 for zero rate, got {response.status_code}"
        print_success("✓ Zero rate rejected with 422")

        # 11e. Invalid date format
        print_info("11e. Invalid date format")
        request = {"conversions": [{"amount": "100", "from": "USD", "to": "EUR", "start_date": "invalid-date"}]}
        response = await client.post(f"{API_BASE}/fx/currencies/convert", json=request, timeout=TIMEOUT)
        assert response.status_code == 422, f"Expected 422 for invalid date, got {response.status_code}"
        print_success("✓ Invalid date rejected with 422")


# ============================================================================
# MANUAL PROVIDER TESTS
# ============================================================================


@pytest.mark.asyncio
async def test_manual_provider_hidden_from_list(test_server):
    """Test 12: MANUAL provider should NOT appear in GET /fx/providers."""
    print_section("Test 12: MANUAL provider hidden from GET /fx/providers")

    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        response = await client.get(f"{API_BASE}/fx/providers", timeout=TIMEOUT)
        assert response.status_code == 200

        providers = response.json()
        provider_codes = [p["code"] for p in providers]
        assert "MANUAL" not in provider_codes, f"MANUAL should NOT appear in provider list, got: {provider_codes}"
        print_success(f"✓ MANUAL not in provider list: {provider_codes}")


@pytest.mark.asyncio
async def test_manual_pair_creation(test_server):
    """Test 13: Create a pair with only MANUAL provider."""
    print_section("Test 13: Create MANUAL-only pair")

    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        # Create a MANUAL-only pair
        create_data = [{"base": "BRL", "quote": "MXN", "priority": 999, "chain_steps": [{"from": "BRL", "to": "MXN", "provider": "MANUAL"}]}]
        response = await client.post(f"{API_BASE}/fx/providers/routes", json=create_data, timeout=TIMEOUT)
        assert response.status_code == 201, f"POST failed: {response.status_code}: {response.text}"
        print_success("✓ Created BRL/MXN with MANUAL provider")

        # Verify it appears in pair-sources
        response = await client.get(f"{API_BASE}/fx/providers/routes", timeout=TIMEOUT)
        assert response.status_code == 200
        items = response.json()["items"]
        manual_pairs = [i for i in items if i["base"] == "BRL" and i["quote"] == "MXN"]
        assert len(manual_pairs) == 1, f"Expected 1 MANUAL pair, got {manual_pairs}"
        assert manual_pairs[0]["chain_steps"][0]["provider"] == "MANUAL"
        assert manual_pairs[0]["priority"] == 999
        print_success("✓ BRL/MXN MANUAL pair visible in pair-sources")


@pytest.mark.asyncio
async def test_manual_auto_removed_on_real_provider(test_server):
    """Test 14: MANUAL auto-removed when a real provider is added to the same pair."""
    print_section("Test 14: MANUAL auto-removed when real provider added")

    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        # First create a MANUAL-only pair
        create_manual = [{"base": "DKK", "quote": "PLN", "priority": 999, "chain_steps": [{"from": "DKK", "to": "PLN", "provider": "MANUAL"}]}]
        response = await client.post(f"{API_BASE}/fx/providers/routes", json=create_manual, timeout=TIMEOUT)
        assert response.status_code == 201
        print_success("✓ Created DKK/PLN with MANUAL")

        # Now add a real provider to the same pair
        create_real = [{"base": "DKK", "quote": "PLN", "priority": 1, "chain_steps": [{"from": "DKK", "to": "PLN", "provider": "ECB"}]}]
        response = await client.post(f"{API_BASE}/fx/providers/routes", json=create_real, timeout=TIMEOUT)
        assert response.status_code == 201
        print_success("✓ Added ECB to DKK/PLN")

        # Verify MANUAL was auto-removed
        response = await client.get(f"{API_BASE}/fx/providers/routes", timeout=TIMEOUT)
        assert response.status_code == 200
        items = response.json()["items"]
        dkk_pln = [i for i in items if i["base"] == "DKK" and i["quote"] == "PLN"]
        providers_found = [i["chain_steps"][0]["provider"] for i in dkk_pln]
        assert "MANUAL" not in providers_found, f"MANUAL should have been auto-removed, but found: {providers_found}"
        assert "ECB" in providers_found, f"ECB should be present: {providers_found}"
        print_success(f"✓ MANUAL auto-removed, remaining providers: {providers_found}")

        # Cleanup
        await client.request("DELETE", f"{API_BASE}/fx/providers/routes", json=[{"base": "DKK", "quote": "PLN"}], timeout=TIMEOUT)


@pytest.mark.asyncio
async def test_manual_auto_reinstated_on_last_provider_removed(test_server):
    """Test 15: MANUAL auto-reinstated when the last real provider is removed."""
    print_section("Test 15: MANUAL auto-reinstated when last provider removed")

    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        # Create a pair with a real provider
        create_real = [{"base": "HUF", "quote": "RON", "priority": 1, "chain_steps": [{"from": "HUF", "to": "RON", "provider": "ECB"}]}]
        response = await client.post(f"{API_BASE}/fx/providers/routes", json=create_real, timeout=TIMEOUT)
        assert response.status_code == 201
        print_success("✓ Created HUF/RON with ECB")

        # Remove the real provider
        delete_data = [{"base": "HUF", "quote": "RON", "priority": 1}]
        response = await client.request("DELETE", f"{API_BASE}/fx/providers/routes", json=delete_data, timeout=TIMEOUT)
        assert response.status_code == 200
        print_success("✓ Removed ECB from HUF/RON")

        # Verify MANUAL was auto-reinstated
        response = await client.get(f"{API_BASE}/fx/providers/routes", timeout=TIMEOUT)
        assert response.status_code == 200
        items = response.json()["items"]
        huf_ron = [i for i in items if i["base"] == "HUF" and i["quote"] == "RON"]
        assert len(huf_ron) == 1, f"Expected 1 entry (MANUAL), got {huf_ron}"
        assert huf_ron[0]["chain_steps"][0]["provider"] == "MANUAL"
        assert huf_ron[0]["priority"] == 999
        print_success("✓ MANUAL auto-reinstated for HUF/RON")

        # Cleanup
        await client.request("DELETE", f"{API_BASE}/fx/providers/routes", json=[{"base": "HUF", "quote": "RON"}], timeout=TIMEOUT)


@pytest.mark.asyncio
async def test_manual_sync_returns_empty(test_server):
    """Test 16: Sync with MANUAL provider should return 0 results, no errors."""
    print_section("Test 16: Sync with MANUAL provider — silent skip")

    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        # Create a MANUAL-only pair
        create_data = [{"base": "ISK", "quote": "TRY", "priority": 999, "chain_steps": [{"from": "ISK", "to": "TRY", "provider": "MANUAL"}]}]
        response = await client.post(f"{API_BASE}/fx/providers/routes", json=create_data, timeout=TIMEOUT)
        assert response.status_code == 201

        # Attempt sync — should not error
        # Specify ISK-TRY pair to focus on the MANUAL pair
        response = await client.post(f"{API_BASE}/fx/currencies/sync", json={"pairs": ["ISK-TRY"], "start": "2025-01-01", "end": "2025-01-05"}, timeout=TIMEOUT)
        # Sync should succeed (200) — MANUAL pairs are skipped
        assert response.status_code == 200, f"Sync should succeed with MANUAL pairs, got {response.status_code}: {response.text}"
        sync_data = FXSyncBulkResponse(**response.json())
        assert len(sync_data.results) == 1
        assert sync_data.results[0].status == "skipped"
        print_success("✓ Sync completed successfully with MANUAL pair (skipped status)")

        # Cleanup
        await client.request("DELETE", f"{API_BASE}/fx/providers/routes", json=[{"base": "ISK", "quote": "TRY"}], timeout=TIMEOUT)


@pytest.mark.asyncio
async def test_manual_full_pair_delete_no_reinstate(test_server):
    """Test 17: Full pair delete (no priority) should NOT reinstate MANUAL."""
    print_section("Test 17: Full pair delete does not reinstate MANUAL")

    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        # Create a MANUAL-only pair
        create_data = [{"base": "ARS", "quote": "CLP", "priority": 999, "chain_steps": [{"from": "ARS", "to": "CLP", "provider": "MANUAL"}]}]
        response = await client.post(f"{API_BASE}/fx/providers/routes", json=create_data, timeout=TIMEOUT)
        assert response.status_code == 201
        print_success("✓ Created ARS/CLP with MANUAL")

        # Delete entire pair (no priority = delete ALL)
        response = await client.request("DELETE", f"{API_BASE}/fx/providers/routes", json=[{"base": "ARS", "quote": "CLP"}], timeout=TIMEOUT)
        assert response.status_code == 200
        print_success("✓ Deleted ARS/CLP (full pair)")

        # Verify pair is completely gone — MANUAL was NOT reinstated
        response = await client.get(f"{API_BASE}/fx/providers/routes", timeout=TIMEOUT)
        assert response.status_code == 200
        items = response.json()["items"]
        ars_clp = [i for i in items if i["base"] == "ARS" and i["quote"] == "CLP"]
        assert len(ars_clp) == 0, f"Pair should be completely deleted, but found: {ars_clp}"
        print_success("✓ Full pair delete: pair completely gone, MANUAL NOT reinstated")


# ============================================================================
# X-R75: POST /fx/providers/routes?replace=true — a pair's routes replaced by one request
# ============================================================================
#
# The FX pair modal edits a pair's routes with DELETE /fx/providers/routes [{base, quote}] (the whole pair, no MANUAL
# reinstated: Test 17), then POST /fx/providers/routes: a POST that fails leaves the pair with no route at all. The cure
# (create_routes_bulk): a query parameter ``replace``, default false -- the upsert by (base, quote, priority), as before.
# With ``replace=true``, in the same transaction, after the validation (the 400 of an unknown provider first, rolled
# back) and after the upsert, every route of a pair the request names -- base and quote sorted, as the endpoint stores
# them -- whose priority was not posted for that pair is deleted; then the MANUAL rules as before (a real provider posted
# removes the MANUAL sentinel). A refusal (400, 409, 500) rolls everything back; a 422 never reaches the handler. The
# answer is an FXCreateRoutesResponse, as before.
#
# FX routes are global. Each test owns its pairs, of currencies nothing else in the repository names -- no API, service
# or E2E test, no fixture, no mock data, no frontend or backend source (DZD TND LYD IQD JOD DOP NIO PAB KYD AOA CDF LRD
# SDG DJF: checked by grep over backend/, frontend/e2e, frontend/src and scripts/ when these tests were written) -- and
# drops them whole before and after, after a red too. The routes name ECB, FED, BOE, SNB and MOCKFX: a route is
# configuration, nothing here syncs, and the lane's server runs no scheduler (LIBREFOLIO_NO_SCHEDULER), so no request
# reaches a provider.

R75_ROUTES_URL = f"{API_BASE}/fx/providers/routes"
R75_ROUTES_PATH = "/api/v1/fx/providers/routes"  # the operation's key in the OpenAPI document
R75_MANUAL_PRIORITY = 999  # the MANUAL sentinel's priority (MANUAL_PRIORITY): the contract's number, written here

#: One pair per test, written as stored (base < quote).
R75_EXACT = ("DZD", "TND")  # Test 18a
R75_EXACT_HOP = "LYD"  # the currency 18a's chain goes through: no route of DZD/LYD or LYD/TND is posted
R75_MANUAL = ("IQD", "JOD")  # Test 18b
R75_REFUSED = ("DOP", "NIO")  # Test 18d
R75_REFUSED_BREAK = ("PAB", "KYD")  # 18d's broken chain leaves DOP for PAB, then starts again from KYD
R75_UPSERT = ("AOA", "CDF")  # Test 18e
R75_MAIN = ("LRD", "SDG")  # Test 18f: its chain goes LRD → DJF → SDG
R75_FIRST_HOP = ("DJF", "LRD")  # Test 18f: new, posted beside the main pair as LRD → DJF
R75_SECOND_HOP = ("DJF", "SDG")  # Test 18f: configured before, not named by the replace

#: A pair's routes as the listing gives them: (priority, [(from, to, provider), ...]), by priority.
R75Listing = list[tuple[int, list[tuple[str, str, str]]]]


def _r75_route(base: str, quote: str, priority: int, *steps: tuple[str, str, str]) -> dict:
    """A route as a client posts it: the pair as written, its priority, its steps as (from, to, provider)."""
    return {"base": base, "quote": quote, "priority": priority, "chain_steps": [{"from": origin, "to": target, "provider": provider} for origin, target, provider in steps]}


def _r75_direct(pair: tuple[str, str], priority: int, provider: str) -> dict:
    """A one-step route of ``pair``, from its base to its quote."""
    base, quote = pair
    return _r75_route(base, quote, priority, (base, quote, provider))


def _r75_expected(routes: list[dict]) -> R75Listing:
    """What the listing of their pair must hold after ``routes``: each priority with its steps as posted."""
    return sorted((route["priority"], [(step["from"], step["to"], step["provider"]) for step in route["chain_steps"]]) for route in routes)


async def _r75_listed(client: httpx.AsyncClient, pair: tuple[str, str]) -> R75Listing:
    """The routes ``GET /fx/providers/routes`` lists for ``pair`` (as stored, base < quote); nobody else's are read."""
    response = await client.get(R75_ROUTES_URL, timeout=TIMEOUT)
    assert response.status_code == 200, f"listing the routes: {response.status_code} {response.text[:300]}"
    routes = [FXConversionRouteReadItem.model_validate(item) for item in response.json()["items"] if (item["base"], item["quote"]) == pair]
    return sorted((route.priority, [(step.from_currency, step.to_currency, step.provider) for step in route.chain_steps]) for route in routes)


async def _r75_post(client: httpx.AsyncClient, routes: list[dict], replace: str | None = None) -> httpx.Response:
    """``POST /fx/providers/routes`` with ``routes``: ``?replace=<replace>`` when given, no query string otherwise."""
    params = {} if replace is None else {"replace": replace}
    return await client.post(R75_ROUTES_URL, params=params, json=routes, timeout=TIMEOUT)


def _r75_saved(response: httpx.Response) -> None:
    """A POST the endpoint accepted: 201 (a refused route answers 400 instead), with an ``FXCreateRoutesResponse``."""
    assert response.status_code == 201, f"expected 201, got {response.status_code}: {response.text[:500]}"
    FXCreateRoutesResponse(**response.json())


async def _r75_drop(client: httpx.AsyncClient, *pairs: tuple[str, str]) -> None:
    """Delete every route of ``pairs``: the full-pair DELETE, which reinstates no MANUAL (Test 17)."""
    response = await client.request("DELETE", R75_ROUTES_URL, json=[{"base": base, "quote": quote} for base, quote in pairs], timeout=TIMEOUT)
    assert response.status_code == 200, f"dropping {pairs}: {response.status_code} {response.text[:300]}"


async def _r75_seed(client: httpx.AsyncClient, pair: tuple[str, str], routes: list[dict]) -> None:
    """``pair`` dropped, then configured with ``routes`` by a POST without ``replace``; the listing checked."""
    await _r75_drop(client, pair)
    _r75_saved(await _r75_post(client, routes))
    assert await _r75_listed(client, pair) == _r75_expected(routes), f"barrier: {pair[0]}/{pair[1]} does not hold the routes just posted"


@pytest.mark.asyncio
async def test_routes_replace_keeps_exactly_the_posted_priorities(test_server):
    """Test 18a (X-R75): ``POST /fx/providers/routes?replace=true`` leaves a pair exactly the priorities it posts.

    DZD/TND holds priorities 1, 2 and 3 (ECB, FED, BOE, direct). A replace posting priority 1 (SNB, direct) and priority
    2 (a chain through LYD: ECB, then FED) answers 201 and leaves exactly those two, with the steps posted: priority 3 is
    gone. Then a replace posting priority 1 alone, the pair written the other way round (TND/DZD, MOCKFX), leaves exactly
    that route: the pair a request names is the pair as stored.
    Red before X-R75: the parameter is ignored, the upsert leaves priority 3 in place.
    """
    print_section("Test 18a: routes replace keeps exactly the posted priorities")

    base, quote = R75_EXACT
    seeded = [_r75_direct(R75_EXACT, 1, "ECB"), _r75_direct(R75_EXACT, 2, "FED"), _r75_direct(R75_EXACT, 3, "BOE")]
    replacement = [_r75_direct(R75_EXACT, 1, "SNB"), _r75_route(base, quote, 2, (base, R75_EXACT_HOP, "ECB"), (R75_EXACT_HOP, quote, "FED"))]
    turned_round = [_r75_route(quote, base, 1, (quote, base, "MOCKFX"))]
    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        try:
            await _r75_seed(client, R75_EXACT, seeded)

            _r75_saved(await _r75_post(client, replacement, replace="true"))
            listed = await _r75_listed(client, R75_EXACT)
            assert listed == _r75_expected(replacement), f"after a replace posting priorities 1 and 2, {base}/{quote} must hold exactly them, as posted; it holds {listed}"
            print_success(f"✓ {base}/{quote}: priorities 1 and 2 as posted, priority 3 gone")

            _r75_saved(await _r75_post(client, turned_round, replace="true"))
            listed = await _r75_listed(client, R75_EXACT)
            assert listed == _r75_expected(turned_round), f"a replace posted as {quote}/{base} names the pair stored as {base}/{quote}: it must hold exactly priority 1, as posted; it holds {listed}"
            print_success(f"✓ posted as {quote}/{base}: {base}/{quote} holds priority 1 alone")
        finally:
            await _r75_drop(client, R75_EXACT)


@pytest.mark.asyncio
async def test_routes_replace_with_the_manual_item_leaves_the_pair_manual(test_server):
    """Test 18b (X-R75): a replace posting the MANUAL item alone keeps the pair, manual.

    IQD/JOD holds priorities 1 and 2 (ECB, FED). ``?replace=true`` with the MANUAL item alone -- one step IQD → JOD,
    provider MANUAL, priority 999: what the modal posts for a pair left without a provider -- answers 201 and leaves
    exactly that route. Back: a replace posting one real route (priority 1, MOCKFX) leaves exactly that one, the MANUAL
    route gone.
    Red before X-R75: the parameter is ignored, the real routes stay beside the MANUAL one.
    """
    print_section("Test 18b: routes replace with the MANUAL item alone leaves the pair manual")

    base, quote = R75_MANUAL
    seeded = [_r75_direct(R75_MANUAL, 1, "ECB"), _r75_direct(R75_MANUAL, 2, "FED")]
    manual = [_r75_direct(R75_MANUAL, R75_MANUAL_PRIORITY, "MANUAL")]
    real = [_r75_direct(R75_MANUAL, 1, "MOCKFX")]
    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        try:
            await _r75_seed(client, R75_MANUAL, seeded)

            _r75_saved(await _r75_post(client, manual, replace="true"))
            listed = await _r75_listed(client, R75_MANUAL)
            assert listed == _r75_expected(manual), f"after a replace posting the MANUAL item alone, {base}/{quote} must hold exactly it (MANUAL, priority {R75_MANUAL_PRIORITY}); it holds {listed}"
            print_success(f"✓ {base}/{quote}: the MANUAL route alone, the real ones gone")

            _r75_saved(await _r75_post(client, real, replace="true"))
            listed = await _r75_listed(client, R75_MANUAL)
            assert listed == _r75_expected(real), f"after a replace posting one real route, {base}/{quote} must hold exactly it, the MANUAL one gone; it holds {listed}"
            print_success(f"✓ {base}/{quote}: one real route again, the MANUAL one gone")
        finally:
            await _r75_drop(client, R75_MANUAL)


@pytest.mark.asyncio
async def test_openapi_documents_replace_on_the_routes_post(test_server):
    """Test 18c (X-R75): the OpenAPI document the lane's backend serves (``GET /api/v1/openapi.json``) gives ``POST
    /api/v1/fx/providers/routes`` a query parameter ``replace``: optional, a boolean, default false.

    Red before X-R75: the operation has no ``replace`` parameter.
    """
    print_section("Test 18c: the OpenAPI document gives POST /fx/providers/routes a replace parameter")

    async with httpx.AsyncClient() as client:
        response = await client.get(f"{API_BASE}/openapi.json", timeout=TIMEOUT)
    assert response.status_code == 200, f"GET /openapi.json: {response.status_code} {response.text[:300]}"
    operation = response.json()["paths"][R75_ROUTES_PATH]["post"]
    parameters = {(parameter["name"], parameter["in"]): parameter for parameter in operation.get("parameters", [])}
    replace = parameters.get(("replace", "query"))
    assert replace is not None, f"POST {R75_ROUTES_PATH} documents no query parameter replace; its parameters: {sorted(parameters)}"
    assert not replace.get("required", False), f"replace must be optional: {replace}"
    schema = replace.get("schema", {})
    assert schema.get("type") == "boolean", f"replace must be a boolean: {schema}"
    assert schema.get("default") is False, f"replace must default to false: {schema}"
    print_success(f"✓ POST {R75_ROUTES_PATH}: replace, in the query, boolean, default false")


@pytest.mark.asyncio
async def test_routes_refused_replace_changes_nothing(test_server):
    """Test 18d (X-R75, guard): a replace the endpoint refuses leaves the pair as it was.

    DOP/NIO holds priorities 1, 2 and 3 (ECB, FED, BOE). ``?replace=true`` with priority 1 (SNB: valid, and not the
    stored route) and priority 2 naming the provider NOT_A_PROVIDER: 400, the unknown provider named, and the three
    routes exactly as before. The same with priority 2 a broken chain instead (DOP → PAB, then KYD → NIO: the steps do
    not join): 422 on that item, and the three routes exactly as before.
    Green before X-R75 (the parameter ignored, both refused as today) and after: the replace runs after the validation,
    in the same transaction, and a 422 never reaches the handler.
    """
    print_section("Test 18d: a refused routes replace changes nothing")

    base, quote = R75_REFUSED
    left_for, resumed_from = R75_REFUSED_BREAK
    seeded = [_r75_direct(R75_REFUSED, 1, "ECB"), _r75_direct(R75_REFUSED, 2, "FED"), _r75_direct(R75_REFUSED, 3, "BOE")]
    unknown_provider = [_r75_direct(R75_REFUSED, 1, "SNB"), _r75_direct(R75_REFUSED, 2, "NOT_A_PROVIDER")]
    broken_chain = [_r75_direct(R75_REFUSED, 1, "SNB"), _r75_route(base, quote, 2, (base, left_for, "ECB"), (resumed_from, quote, "ECB"))]
    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        try:
            await _r75_seed(client, R75_REFUSED, seeded)

            response = await _r75_post(client, unknown_provider, replace="true")
            assert response.status_code == 400, f"a route naming an unknown provider: expected 400, got {response.status_code}: {response.text[:500]}"
            assert "NOT_A_PROVIDER" in response.text, f"the 400 must name the unknown provider: {response.text[:500]}"
            listed = await _r75_listed(client, R75_REFUSED)
            assert listed == _r75_expected(seeded), f"a replace refused with 400 changed {base}/{quote}: it holds {listed}"
            print_success(f"✓ 400 (unknown provider): {base}/{quote} unchanged")

            response = await _r75_post(client, broken_chain, replace="true")
            assert response.status_code == 422, f"a broken chain: expected 422, got {response.status_code}: {response.text[:500]}"
            errors = response.json()["detail"]
            assert any(list(error.get("loc", []))[:2] == ["body", 1] for error in errors), f"the 422 must refuse the request's second route, the broken chain: {errors}"
            listed = await _r75_listed(client, R75_REFUSED)
            assert listed == _r75_expected(seeded), f"a replace refused with 422 changed {base}/{quote}: it holds {listed}"
            print_success(f"✓ 422 (broken chain): {base}/{quote} unchanged")
        finally:
            await _r75_drop(client, R75_REFUSED)


@pytest.mark.asyncio
async def test_routes_post_without_replace_upserts_as_before(test_server):
    """Test 18e (X-R75, guard): without ``replace``, and with ``replace=false``, the POST is the upsert by (base, quote,
    priority) of before: a priority it does not post stays.

    AOA/CDF holds priorities 1, 2 and 3 (ECB, FED, BOE). A POST of priorities 1 and 2 (SNB, MOCKFX) without the
    parameter: 201, priorities 1 and 2 as posted, priority 3 (BOE) still there. A POST of priorities 1 and 2 again (FED,
    ECB) with ``replace=false``: 201, the same, priority 3 still there.
    Green before X-R75 (the parameter ignored) and after (false is the default).
    """
    print_section("Test 18e: routes POST without replace upserts as before")

    base, quote = R75_UPSERT
    seeded = [_r75_direct(R75_UPSERT, 1, "ECB"), _r75_direct(R75_UPSERT, 2, "FED"), _r75_direct(R75_UPSERT, 3, "BOE")]
    kept = seeded[2:]
    without_parameter = [_r75_direct(R75_UPSERT, 1, "SNB"), _r75_direct(R75_UPSERT, 2, "MOCKFX")]
    replace_false = [_r75_direct(R75_UPSERT, 1, "FED"), _r75_direct(R75_UPSERT, 2, "ECB")]
    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        try:
            await _r75_seed(client, R75_UPSERT, seeded)

            _r75_saved(await _r75_post(client, without_parameter))
            listed = await _r75_listed(client, R75_UPSERT)
            assert listed == _r75_expected(without_parameter + kept), f"a POST of priorities 1 and 2 without replace must update them and keep priority 3 of {base}/{quote}; it holds {listed}"
            print_success(f"✓ no parameter: {base}/{quote} priorities 1 and 2 updated, priority 3 kept")

            _r75_saved(await _r75_post(client, replace_false, replace="false"))
            listed = await _r75_listed(client, R75_UPSERT)
            assert listed == _r75_expected(replace_false + kept), f"a POST of priorities 1 and 2 with replace=false must update them and keep priority 3 of {base}/{quote}; it holds {listed}"
            print_success(f"✓ replace=false: {base}/{quote} priorities 1 and 2 updated, priority 3 kept")
        finally:
            await _r75_drop(client, R75_UPSERT)


@pytest.mark.asyncio
async def test_routes_replace_with_an_intermediate_pair(test_server):
    """Test 18f (X-R75, guard): one replace configures a new pair and the new pair of its chain's first hop, and leaves
    the pair of its second hop, which it does not name, as it was.

    LRD/SDG and DJF/LRD hold nothing; DJF/SDG holds priorities 1 and 2 (FED, MOCKFX). ``?replace=true`` with LRD/SDG
    priority 1 (the chain LRD → DJF → SDG: ECB, then FED), LRD/SDG priority 2 (direct, BOE) and the first hop's one-step
    route, written in the chain's direction (LRD → DJF, ECB, priority 1; stored as DJF/LRD): 201; LRD/SDG and DJF/LRD
    hold exactly what was posted for each, DJF/SDG exactly what it held. The replace is per pair, on the pair as stored,
    and only on the pairs the request names: a step crossing a pair does not name it.
    Green before X-R75 (both posted pairs new, nothing to remove) and after: the contract's guard.
    """
    print_section("Test 18f: routes replace with an intermediate pair")

    base, quote = R75_MAIN
    hop = R75_FIRST_HOP[0]
    second_hop = [_r75_direct(R75_SECOND_HOP, 1, "FED"), _r75_direct(R75_SECOND_HOP, 2, "MOCKFX")]
    main = [_r75_route(base, quote, 1, (base, hop, "ECB"), (hop, quote, "FED")), _r75_direct(R75_MAIN, 2, "BOE")]
    first_hop = [_r75_route(base, hop, 1, (base, hop, "ECB"))]
    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        try:
            await _r75_drop(client, R75_MAIN, R75_FIRST_HOP)
            await _r75_seed(client, R75_SECOND_HOP, second_hop)
            assert (await _r75_listed(client, R75_MAIN), await _r75_listed(client, R75_FIRST_HOP)) == ([], []), "barrier: the pairs this replace configures must be new"

            _r75_saved(await _r75_post(client, main + first_hop, replace="true"))
            main_listed = await _r75_listed(client, R75_MAIN)
            first_hop_listed = await _r75_listed(client, R75_FIRST_HOP)
            second_hop_listed = await _r75_listed(client, R75_SECOND_HOP)
            assert main_listed == _r75_expected(main), f"{base}/{quote} must hold exactly the two routes posted for it; it holds {main_listed}"
            assert first_hop_listed == _r75_expected(first_hop), f"the first hop's pair, posted as {base}/{hop}, must hold exactly its route as {'/'.join(R75_FIRST_HOP)}; it holds {first_hop_listed}"
            assert second_hop_listed == _r75_expected(second_hop), f"{'/'.join(R75_SECOND_HOP)}, which the request does not name, must keep its routes; it holds {second_hop_listed}"
            print_success(f"✓ {base}/{quote} and {'/'.join(R75_FIRST_HOP)} as posted, {'/'.join(R75_SECOND_HOP)} untouched")
        finally:
            await _r75_drop(client, R75_MAIN, R75_FIRST_HOP, R75_SECOND_HOP)


@pytest.mark.asyncio
async def test_manual_cleanup_from_previous_tests(test_server):
    """Test 18: Cleanup pairs created by earlier MANUAL tests."""
    print_section("Test 18: Cleanup MANUAL test pairs")

    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        # Cleanup BRL/MXN from test 13
        await client.request("DELETE", f"{API_BASE}/fx/providers/routes", json=[{"base": "BRL", "quote": "MXN"}], timeout=TIMEOUT)
        print_success("✓ Cleanup BRL/MXN")


@pytest.mark.asyncio
async def test_delete_rates_mixed_validity(test_server):
    """G7§5: DELETE /fx/currencies/rate with mixed valid+invalid items.

    Contract under test (api/v1/fx/currencies.py, ``delete_rates_endpoint``): the endpoint must collect
    per-item errors (e.g. ``from == to``) into the ``errors`` array while
    still processing the valid items. Returns 200 with a partial result.
    """
    print_section("G7§5: DELETE rates — mixed valid + invalid batch")

    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        today = date.today()

        # Seed a rate that we'll delete
        await client.post(
            f"{API_BASE}/fx/currencies/rate",
            json=[
                FXUpsertItem(
                    **{"date": today},
                    base="NZD",
                    quote="USD",
                    rate=Decimal("0.61"),
                    source="MANUAL",
                ).model_dump(mode="json")
            ],
            timeout=TIMEOUT,
        )

        deletions = [
            # Valid request → from != to, range covers seeded rate
            FXDeleteItem(
                **{"from": "NZD", "to": "USD"},
                date_range=DateRangeModel(start=today, end=today),
            ).model_dump(mode="json"),
            # Invalid request → from == to → should land in errors[]
            FXDeleteItem(
                **{"from": "EUR", "to": "EUR"},
                date_range=DateRangeModel(start=today, end=today),
            ).model_dump(mode="json"),
        ]

        response = await client.request(
            method="DELETE",
            url=f"{API_BASE}/fx/currencies/rate",
            json=deletions,
            headers={"Content-Type": "application/json"},
            timeout=TIMEOUT,
        )

        assert response.status_code == 200, response.text
        body = FXBulkDeleteResponse(**response.json())
        # One success result for NZD/USD
        assert len(body.results) == 1, f"expected 1 result, got {body.results}"
        assert body.results[0].success
        # One error captured for the from==to violation
        assert body.errors, "expected at least one per-item error"
        assert any("EUR" in e for e in body.errors), f"errors should mention EUR: {body.errors}"
        print_success(f"✓ Mixed batch handled: 1 success + {len(body.errors)} error(s)")


# ============================================================================
# X-R55 (N75): a conversion has a ceiling, the server's tomorrow
# ============================================================================
#
# POST /fx/currencies/convert used to expand one conversion a day up to any requested end: 9999-12-31 meant about 3.6
# million daily conversions in the lane's backend. Identity conversions (CHF → CHF) need no rate and write nothing: the
# daily expansion alone is under test. The unbounded sizes are pinned at service level (services range-ceiling, RC-F05),
# behind a fuse: here a red guard on unbounded code must not keep the shared backend busy for minutes.
#
# The ceiling is datetime_utils.latest_range_end(), tomorrow by the server's calendar (R13-SEC7-1's one helper). The
# lane's server runs on this host, in this process's time zone: the test asks the same helper for the day it cuts at.

EXTREME_SECONDS = 20.0  # a capped answer takes milliseconds; an unbounded one, minutes


def _identity_conversion(start: str, end: str) -> list[dict]:
    return [{"from_amount": {"code": "CHF", "amount": "100"}, "to": "CHF", "date_range": {"start": start, "end": end}}]


@pytest.mark.asyncio
async def test_convert_end_after_tomorrow_stops_at_tomorrow(test_server):
    """RC-API-03 (X-R55, N75): POST /fx/currencies/convert up to today+10 gives no result after the ceiling,
    ``latest_range_end()``: tomorrow, by the server's calendar.

    The ceiling is read before the request (the results must reach it) and after the answer (no result may pass it): a
    day turning meanwhile only widens what is accepted.
    Red before X-R55: one result a day up to today+10.
    """
    print_section("RC-API-03: conversion clamped to tomorrow")

    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        ceiling_before = latest_range_end()
        today = ceiling_before - timedelta(days=1)
        request = _identity_conversion((today - timedelta(days=3)).isoformat(), (today + timedelta(days=10)).isoformat())
        response = await client.post(f"{API_BASE}/fx/currencies/convert", json=request, timeout=TIMEOUT)
        ceiling = latest_range_end()
        assert response.status_code == 200, response.text
        body = FXConvertResponse(**response.json())
        days = [result.conversion_date for result in body.results]
        late = [day for day in days if day > ceiling]
        assert not late, f"{len(late)} conversions after the ceiling {ceiling}: {late[0]} … {late[-1]}"
        assert days and days[-1] >= ceiling_before, f"one conversion a day up to the ceiling {ceiling_before} expected: {days}"
        assert body.errors == []
        print_success(f"✓ {len(days)} conversions, the last on {days[-1]}")


@pytest.mark.asyncio
async def test_convert_start_min_reads_from_the_pairs_first_rate_before_2000(test_server):
    """FB-7b: the FX pages asked «All» from a placeholder, 2000-01-01; ``date_range.start`` may now be ``"min"`` (``end``
    required): the day of the pair's first stored rate, whatever its year.

    Two manual rates of MWK→ZMW, on 1985-03-01 and 1985-03-04 (a pair no other test writes); converted from ``"min"`` to
    1985-03-06 the answer starts on 1985-03-01 and its range echo says so. A pair with no stored rate answers the single
    day ``end`` (the identity pair answers too); ``"min"`` with no ``end`` is a 422.
    Red before FB-7b: 422, ``"min"`` is not a date.
    """
    print_section("FB-7b: conversion from min")

    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        rates = [FXUpsertItem(**{"date": day}, base="MWK", quote="ZMW", rate=Decimal("0.05"), source="MANUAL") for day in (date(1985, 3, 1), date(1985, 3, 4))]
        upserted = await client.post(f"{API_BASE}/fx/currencies/rate", json=[r.model_dump(mode="json") for r in rates], timeout=TIMEOUT)
        assert upserted.status_code == 200, upserted.text

        body = [{"from_amount": {"code": "MWK", "amount": "100"}, "to": "ZMW", "date_range": {"start": "min", "end": "1985-03-06"}}]
        response = await client.post(f"{API_BASE}/fx/currencies/convert", json=body, timeout=TIMEOUT)

        assert response.status_code == 200, f"{response.status_code}: {response.text[:300]}"
        days = [result["conversion_date"] for result in response.json()["results"]]
        assert days[0] == "1985-03-01" and days[-1] == "1985-03-06", days
        identity = await client.post(f"{API_BASE}/fx/currencies/convert", json=[{"from_amount": {"code": "ZMW", "amount": "1"}, "to": "ZMW", "date_range": {"start": "min", "end": "1985-03-06"}}], timeout=TIMEOUT)
        assert identity.status_code == 200, identity.text
        no_end = await client.post(f"{API_BASE}/fx/currencies/convert", json=[{"from_amount": {"code": "MWK", "amount": "1"}, "to": "ZMW", "date_range": {"start": "min"}}], timeout=TIMEOUT)
        assert no_end.status_code == 422, no_end.text[:200]
        print_success(f"✓ {len(days)} conversions from {days[0]}")


@pytest.mark.asyncio
async def test_convert_rate_is_the_stored_rates_unit_step_not_a_division_of_the_amounts(test_server):
    """MF-A13: ``rate`` of a conversion is the unit rate of the day's step (the stored rate on a direct pair, one over it on an
    inverse one), the one the engine reads; it is no longer ``to_amount / from_amount``, which differs from it at the last of
    28 digits (a rounded quotient divided again).

    One manual rate of LSL→SZL, 0.0123 (a pair no other test writes); 13 SZL converted to LSL on that day: ``to_amount``
    13 / 0.0123, ``rate`` 1 / 0.0123 = 81.30081300813008130081300813 — the division of the amounts gives …815.
    A direct conversion (LSL→SZL) answers the stored 0.0123.
    Red before MF-A13: ``rate`` is …815.
    Since DF-8h-7 the answer's ``rate`` is cut at 15 significant digits, half-even, as every computed value (DF-8):
    81.3008130081301, which …813 and …815 both round to, so the wire no longer tells the two apart at their 28th digit.
    """
    print_section("MF-A13: conversion rate is the unit step")

    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        day = date(1990, 6, 1)
        upserted = await client.post(f"{API_BASE}/fx/currencies/rate", json=[FXUpsertItem(**{"date": day}, base="LSL", quote="SZL", rate=Decimal("0.0123"), source="MANUAL").model_dump(mode="json")], timeout=TIMEOUT)
        assert upserted.status_code == 200, upserted.text

        async def rate_of(code: str, to: str, amount: str) -> tuple[Decimal, Decimal]:
            body = [{"from_amount": {"code": code, "amount": amount}, "to": to, "date_range": {"start": day.isoformat(), "end": day.isoformat()}}]
            response = await client.post(f"{API_BASE}/fx/currencies/convert", json=body, timeout=TIMEOUT)
            assert response.status_code == 200, response.text
            result = response.json()["results"][0]
            return Decimal(str(result["rate"])), Decimal(str(result["to_amount"]["amount"]))

        inverse_rate, inverse_amount = await rate_of("SZL", "LSL", "13")
        direct_rate, _direct_amount = await rate_of("LSL", "SZL", "13")

        assert inverse_rate == Decimal("81.3008130081301"), f"{inverse_rate}: one over the stored rate at 15 digits, not {inverse_amount / 13}"
        assert direct_rate == Decimal("0.0123"), direct_rate
        print_success("✓ rate = the unit step on a direct and an inverse pair")


@pytest.mark.asyncio
async def test_convert_result_carries_the_inverse_rate_both_ways(test_server):
    """DF-8h-7: every conversion result carries ``inverse_rate``, one over ``rate`` at 15 significant digits, computed by the
    backend so the frontend never divides; null for the identity. Asked the other way, ``rate`` and ``inverse_rate`` swap.

    One manual rate of GNF→KMF, 0.9 (a pair no other test writes): GNF→KMF answers rate 0.9, inverse 1.11111111111111;
    KMF→GNF answers rate 1.11111111111111 (one over the stored rate, at 15 significant digits half-even as every computed
    value, DF-8: the same figure as the inverse the other way, so a reader caching either answer holds one value) and
    inverse 0.9. KMF→KMF has neither.
    Red before DF-8h-7: the result has no ``inverse_rate``, and KMF→GNF answers ``rate`` at 28 digits.
    """
    print_section("DF-8h-7: convert carries inverse_rate")

    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        day = date(1991, 3, 4)
        upserted = await client.post(f"{API_BASE}/fx/currencies/rate", json=[FXUpsertItem(**{"date": day}, base="GNF", quote="KMF", rate=Decimal("0.9"), source="MANUAL").model_dump(mode="json")], timeout=TIMEOUT)
        assert upserted.status_code == 200, upserted.text

        async def result_of(code: str, to: str) -> dict:
            body = [{"from_amount": {"code": code, "amount": "1"}, "to": to, "date_range": {"start": day.isoformat(), "end": day.isoformat()}}]
            response = await client.post(f"{API_BASE}/fx/currencies/convert", json=body, timeout=TIMEOUT)
            assert response.status_code == 200, response.text
            return response.json()["results"][0]

        direct = await result_of("GNF", "KMF")
        assert Decimal(str(direct["rate"])) == Decimal("0.9"), direct
        assert Decimal(str(direct["inverse_rate"])) == Decimal("1.11111111111111"), direct

        opposite = await result_of("KMF", "GNF")
        assert Decimal(str(opposite["inverse_rate"])) == Decimal("0.9"), opposite
        assert Decimal(str(opposite["rate"])) == Decimal("1.11111111111111"), opposite
        assert opposite["rate"] == direct["inverse_rate"], "the two answers disagree on KMF→GNF"

        identity = await result_of("KMF", "KMF")
        assert identity.get("inverse_rate") is None, identity
        print_success("✓ inverse_rate on both directions, null for the identity")


@pytest.mark.asyncio
async def test_convert_extreme_end_is_bounded(test_server):
    """RC-API-04 (X-R55, N75, guard): a conversion ending 9999-12-31 answers within EXTREME_SECONDS: 9999-12-01 …
    9999-12-31 lies wholly after the ceiling, ``latest_range_end()``, so it gives no result and no error (200, not the
    404 of failed ones).

    The start is not 0001-01-01 on purpose: on unbounded code that request makes the lane's shared backend expand about
    3.6 million conversions, its event loop blocked for minutes and every neighbour test with it. This shape costs
    unbounded code 31 conversions, and still fails it; 0001-01-01 … 9999-12-31 is pinned at service level (RC-F05).
    Red before X-R55: 500 Internal Server Error — after its 31 conversions the daily expansion stepped past 9999-12-31,
    the last day a date can hold (OverflowError, uncaught), as every conversion ending there did.
    """
    print_section("RC-API-04: conversion ending 9999-12-31")

    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        started = time.monotonic()
        try:
            response = await client.post(f"{API_BASE}/fx/currencies/convert", json=_identity_conversion("9999-12-01", "9999-12-31"), timeout=EXTREME_SECONDS)
        except httpx.TimeoutException:
            pytest.fail(f"no answer within {EXTREME_SECONDS:.0f} s for a conversion ending 9999-12-31")
        elapsed = time.monotonic() - started
        ceiling = latest_range_end()
        assert response.status_code == 200, response.text
        assert elapsed < EXTREME_SECONDS, f"{elapsed:.1f} s"
        body = FXConvertResponse(**response.json())
        late = [result.conversion_date for result in body.results if result.conversion_date > ceiling]
        assert not late, f"{len(late)} conversions after the ceiling {ceiling}: {late[0]} … {late[-1]}"
        assert (body.results, body.errors) == ([], [])
        print_success(f"✓ no conversion, no error, in {elapsed:.2f} s")


# ============================================================================
# Z-25 (N77): a bulk conversion has two caps, its items and its item-days
# ============================================================================
#
# POST /fx/currencies/convert refuses more than MAX_BULK_ITEMS (1 000) conversions before any work, and stops counting
# the daily and signal items it is about to build as soon as they pass MAX_BULK_ITEM_DAYS (1 million): both are a 422
# with a coded detail, and nothing is converted. Identity conversions (CHF → CHF) need no rate and write nothing. The
# lowered budgets, the warm-up and the conversions past the ceiling are pinned at service level (services
# range-ceiling, BL-I and BL-F).

BULK_REJECT_SECONDS = 30.0  # a refusal is answered once the count passes the budget; 7.3 million conversions, minutes
BULK_MAX_ITEMS = 1_000  # the contract's numbers (N77), written here and not read from the code under test
BULK_MAX_ITEM_DAYS = 1_000_000
CONVERSION_SPAN_DAYS = 36_526  # X-R55: a conversion runs from range_span_floor(end), 36 525 days back, to its end


def _identity_conversions(count: int, start: str, end: str) -> list[dict]:
    return [{"from_amount": {"code": "CHF", "amount": str(100 + n)}, "to": "CHF", "date_range": {"start": start, "end": end}} for n in range(count)]


def _coded_refusal(response: httpx.Response, code: str) -> dict:
    """The 422's detail, its code checked and a non-empty message; returned for the numbers."""
    assert response.status_code == 422, f"{response.status_code}: {response.text[:300]}"
    detail = response.json()["detail"]
    assert isinstance(detail, dict) and detail.get("code") == code, detail
    assert isinstance(detail.get("message"), str) and detail["message"].strip(), detail
    return detail


@pytest.mark.asyncio
async def test_convert_more_than_1000_items_is_refused(test_server):
    """BL-API-02 (Z-25, N77): 1 001 one-day conversions answer 422 ``{"code": "bulk_too_many_items", "message",
    "max_items": 1000, "items": 1001}``.

    Red before Z-25: 200, the 1 001 conversions made.
    """
    print_section("BL-API-02: conversion of 1 001 items refused")

    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        response = await client.post(f"{API_BASE}/fx/currencies/convert", json=_identity_conversions(BULK_MAX_ITEMS + 1, "2025-06-18", "2025-06-18"), timeout=TIMEOUT)
        detail = _coded_refusal(response, "bulk_too_many_items")
        assert {key: value for key, value in detail.items() if key not in ("code", "message")} == {"max_items": BULK_MAX_ITEMS, "items": BULK_MAX_ITEMS + 1}
        print_success(f"✓ 422 {detail['code']}: {detail['items']} items, at most {detail['max_items']}")


@pytest.mark.asyncio
async def test_convert_over_the_item_day_budget_is_refused_fast(test_server):
    """BL-API-03 (Z-25, N77, guard): 200 conversions of 100 years — 36 526 daily items each, 7 305 200 in all —
    answer 422 ``{"code": "bulk_too_many_days", "message", "max_item_days": 1000000, "item_days": n}`` within
    ``BULK_REJECT_SECONDS``, ``n`` the count when it passed the budget: more than 1 000 000, at most the 1 022 728 of the
    first 28 conversions (27 make 986 202).

    Not sent to code whose route reads no ``MAX_BULK_ITEM_DAYS``: there the lane's shared backend would build and
    convert the 7.3 million items, its event loop blocked for minutes and every neighbour test with it (the size X-R55
    kept out of the API cases). The test fails at once instead.
    Red before Z-25: the route read no budget — the request not sent.
    """
    print_section("BL-API-03: conversion over the item-day budget refused")

    if not hasattr(convert_route, "MAX_BULK_ITEM_DAYS"):
        pytest.fail("the conversion route reads no MAX_BULK_ITEM_DAYS: 7.3 million item-days not sent to the lane's shared backend")
    crossing = -(-(BULK_MAX_ITEM_DAYS + 1) // CONVERSION_SPAN_DAYS)  # the conversion whose items pass the budget: 28th
    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        started = time.monotonic()
        try:
            response = await client.post(f"{API_BASE}/fx/currencies/convert", json=_identity_conversions(200, "1800-01-01", "2025-06-18"), timeout=BULK_REJECT_SECONDS)
        except httpx.TimeoutException:
            pytest.fail(f"no answer within {BULK_REJECT_SECONDS:.0f} s for 7.3 million item-days")
        elapsed = time.monotonic() - started
        detail = _coded_refusal(response, "bulk_too_many_days")
        assert set(detail) == {"code", "message", "max_item_days", "item_days"}, detail
        assert detail["max_item_days"] == BULK_MAX_ITEM_DAYS
        assert BULK_MAX_ITEM_DAYS < detail["item_days"] <= crossing * CONVERSION_SPAN_DAYS, detail
        assert elapsed < BULK_REJECT_SECONDS, f"{elapsed:.1f} s"
        print_success(f"✓ 422 {detail['code']} at {detail['item_days']:,} item-days, in {elapsed:.2f} s")


# ============================================================================
# X-R65 (N83, revised 19/10): a stored rate is dated no later than the server's tomorrow
# ============================================================================
#
# POST /fx/currencies/rate checks every item's date against date_range_limits.latest_stored_date() -- latest_range_end(),
# included -- before its loop: one item after it refuses the request with a 422 coded detail, and nothing is written, not
# even the valid items. A rate before 1900 is written like any other: N83's revision (developer, 19/10) took away the
# 1900 floor X-R65 had put there, and the walks stay bounded where they read. The frozen ceiling and the cap of ten are
# pinned on the handler (services range-ceiling, RC-W05…W07, RC-W09); here the route on the lane's server, at its real
# ceiling, read before the request and after the answer. The pair is this block's own (no seed and no other test uses
# CVE or GMD); its rates on each test's days are dropped before and after, and the two tests use different days.

BOUNDS_PAIR = ("CVE", "GMD")  # stored as it is: CVE < GMD


async def _pair_rate_days(client: httpx.AsyncClient, base: str, quote: str) -> set[str]:
    """Every day the pair has a rate on, whatever its date: the backup export reads the table, no range and no fill."""
    return set(await _pair_rates(client, base, quote))


async def _pair_rates(client: httpx.AsyncClient, base: str, quote: str) -> dict[str, Decimal]:
    """The pair's rates by ISO day, whatever their date: the backup export, as ``_pair_rate_days``."""
    resp = await client.get(f"{API_BASE}/backup/fx/{base}/{quote}/rates", params={"format": "json"}, timeout=TIMEOUT)
    assert resp.status_code == 200, resp.text
    return {row["date"]: Decimal(str(row["rate"])) for row in resp.json()["rows"]}


async def _drop_pair_rate_days(client: httpx.AsyncClient, base: str, quote: str, days: list[str]) -> None:
    """Delete the pair's rates on ``days``, one single-day range each, and nothing else."""
    deletions = [{"from": base, "to": quote, "date_range": {"start": day}} for day in days]
    resp = await client.request("DELETE", f"{API_BASE}/fx/currencies/rate", json=deletions, timeout=TIMEOUT)
    assert resp.status_code == 200, resp.text


@pytest.mark.asyncio
async def test_rate_upsert_after_the_ceiling_writes_nothing(test_server):
    """RC-API-06 (X-R65, N83 revised 19/10): POST /fx/currencies/rate with four CVE/GMD rates -- a valid day, 1899-12-31,
    another valid day, a day past the ceiling -- answers 422 ``{"code": "date_out_of_range", "message", "params": {"max":
    the ceiling}, "items": [{"index": 3, "date": that day}], "count": 1}``, and the pair has no rate on any of the four
    days: the valid ones are not written either, 1899-12-31 among them.

    The ceiling is ``latest_range_end()``, read before the request and after the answer: ``max`` lies between them. The
    day past it is 30 days on, past whatever the ceiling becomes meanwhile.
    Red before X-R65: 200, the four rates stored one by one -- the day past the ceiling with them.
    Red before N83's revision: ``params`` is ``{"min": "1900-01-01", "max"}``, and 1899-12-31 is refused too
    (``{"index": 1, …}``, ``count`` 2).
    """
    print_section("RC-API-06: rate upsert after the ceiling refused")

    base, quote = BOUNDS_PAIR
    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        ceiling_before = latest_range_end()
        days = ["2020-03-02", "1899-12-31", "2020-03-03", (ceiling_before + timedelta(days=30)).isoformat()]
        await _drop_pair_rate_days(client, base, quote, days)
        try:
            assert not await _pair_rate_days(client, base, quote) & set(days), "barrier: the block's days still hold a rate after the drop"
            rates = [{"date": day, "base": base, "quote": quote, "rate": str(Decimal("1.5") + index)} for index, day in enumerate(days)]
            response = await client.post(f"{API_BASE}/fx/currencies/rate", json=rates, timeout=TIMEOUT)
            ceiling_after = latest_range_end()
            detail = _coded_refusal(response, "date_out_of_range")
            assert set(detail) == {"code", "message", "params", "items", "count"}, detail
            assert set(detail["params"]) == {"max"}, f"params {detail['params']}: a stored date has one bound, the ceiling"
            assert ceiling_before <= date.fromisoformat(detail["params"]["max"]) <= ceiling_after, f"max {detail['params']['max']} outside {ceiling_before} … {ceiling_after}"
            assert detail["items"] == [{"index": 3, "date": days[3]}], detail
            assert detail["count"] == 1, detail
            written = await _pair_rate_days(client, base, quote) & set(days)
            assert not written, f"{base}/{quote} has rates on {sorted(written)}: nothing of a refused request may be written"
            print_success(f"✓ 422 {detail['code']}: {detail['count']} item(s), nothing written")
        finally:
            await _drop_pair_rate_days(client, base, quote, days)


@pytest.mark.asyncio
async def test_rate_upsert_before_1900_is_written(test_server):
    """RC-API-08 (N83 revised 19/10): POST /fx/currencies/rate with CVE/GMD rates on 1850-06-01, 1899-12-30 and a valid
    day answers 200: each rate ``inserted`` on its day, in order, no error -- and the pair holds the three rates as sent.

    Red before N83's revision: 422 ``date_out_of_range``, ``params`` ``{"min": "1900-01-01", "max"}``, the two days
    before 1900 refused and nothing written.
    """
    print_section("RC-API-08: rate upsert before 1900 written")

    base, quote = BOUNDS_PAIR
    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        sent = {"1850-06-01": Decimal("2.5"), "1899-12-30": Decimal("3.5"), "2020-03-04": Decimal("4.5")}
        days = list(sent)
        await _drop_pair_rate_days(client, base, quote, days)
        try:
            assert not await _pair_rate_days(client, base, quote) & set(days), "barrier: the block's days still hold a rate after the drop"
            rates = [{"date": day, "base": base, "quote": quote, "rate": str(rate)} for day, rate in sent.items()]
            response = await client.post(f"{API_BASE}/fx/currencies/rate", json=rates, timeout=TIMEOUT)
            assert response.status_code == 200, f"{response.status_code}: {response.text[:400]}"
            upserted = FXBulkUpsertResponse(**response.json())
            assert (upserted.success_count, upserted.errors) == (len(days), []), upserted
            assert [(result.action, result.date.isoformat(), result.base, result.quote) for result in upserted.results] == [("inserted", day, base, quote) for day in days], upserted.results
            stored = {day: rate for day, rate in (await _pair_rates(client, base, quote)).items() if day in sent}
            assert stored == sent, f"{base}/{quote} holds {stored} on the days sent: expected {sent}"
            print_success(f"✓ 200: {upserted.success_count} rates written, the first on {days[0]}")
        finally:
            await _drop_pair_rate_days(client, base, quote, days)


# ============================================================================
# MF-SEC9a (E's review of R13-SEC9): an import-sized write of rates, and its cap
# ============================================================================
#
# DELETE /fx/currencies/rate read the rates of every deletion in ONE statement, an OR of one term per deletion, which
# SQLite refuses from about 1 000 terms: the FX page sends one deletion per run of consecutive days, so deleting more
# than 1 000 separate days answered 500 (its detail echoing the SQL). Now the statements run in chunks, and a request
# of more than MAX_BULK_WRITE_ITEMS (10 000) items is refused with 422 bulk_too_many_items before any write. The
# chunks, the caps of every route and the generic 500s are pinned in-process by services bulk-writes-chunked; this case
# runs the import size once through the lane's backend.

#: A pair no other test touches: MAD and PKR appear in no other API, E2E or mock-data test (MF-SEC9a, checked by grep
#: over backend/test_scripts and frontend/e2e when this test was written), so every rate of MAD/PKR on the lane is this
#: test's; deleted before and after.
SEC9A_BASE, SEC9A_QUOTE = "MAD", "PKR"
SEC9A_DAYS = 1_500  # an import: past SQLite's limit of about 1 000 OR terms, past two chunks of 500
SEC9A_DAY0 = date(2003, 1, 1)
SEC9A_MAX_WRITE_ITEMS = 10_000  # MAX_BULK_WRITE_ITEMS: the contract's number, written here
#: 1 500 rates are upserted one at a time, a commit each, on a backend other units share: far longer than one call.
SEC9A_TIMEOUT = 300


def _sec9a_day(offset: int) -> date:
    return SEC9A_DAY0 + timedelta(days=offset)


def _sec9a_rate(offset: int) -> tuple[str, str, Decimal, Decimal]:
    """The rate posted for a day: (from, to, rate sent, rate stored as MAD/PKR). Every third day is sent as PKR/MAD, its
    rate the inverse of a power of 2, so the stored value is exact both ways."""
    if offset % 3 == 2:
        stored = Decimal(2 ** (offset % 16))
        return SEC9A_QUOTE, SEC9A_BASE, Decimal(1) / stored, stored
    stored = Decimal(offset + 1) / 100 + 30
    return SEC9A_BASE, SEC9A_QUOTE, stored, stored


async def _sec9a_delete_all(client: httpx.AsyncClient) -> None:
    response = await client.request("DELETE", f"{API_BASE}/fx/currencies/rate", json=[{"from": SEC9A_BASE, "to": SEC9A_QUOTE, "delete_all": True}], timeout=SEC9A_TIMEOUT)
    assert response.status_code == 200, f"deleting every {SEC9A_BASE}/{SEC9A_QUOTE} rate: {response.status_code} {response.text[:300]}"


async def _sec9a_stored(client: httpx.AsyncClient) -> dict[date, Decimal]:
    """Every stored MAD/PKR rate, by day: the pair's export (``GET /backup/fx/{base}/{quote}/rates``)."""
    response = await client.get(f"{API_BASE}/backup/fx/{SEC9A_BASE}/{SEC9A_QUOTE}/rates", params={"format": "json"}, timeout=SEC9A_TIMEOUT)
    assert response.status_code == 200, f"export of {SEC9A_BASE}/{SEC9A_QUOTE}: {response.status_code} {response.text[:300]}"
    return {date.fromisoformat(row["date"]): Decimal(row["rate"]) for row in response.json()["rows"]}


@pytest.mark.asyncio
async def test_rates_of_an_import_written_and_deleted_by_separate_days(test_server):
    """MF-SEC9a, on a pair this test owns (MAD/PKR):

    1. Guard: ``POST /fx/currencies/rate`` with 1 500 daily rates, every third sent as PKR/MAD: 200, each answered
       ``inserted`` as MAD/PKR on its day, no error; every rate stored at its value (green before the cure too: the route
       upserts one rate at a time).
    2. ``DELETE /fx/currencies/rate`` with 1 500 separate days in one request — every other day of 3 000, the first 750
       stored, the last 750 past the posted ones; half sent as PKR/MAD —: 200, each deletion MAD/PKR on its day with 1
       existing and 1 deleted, or 0 and 0 past the posted days; ``total_deleted`` 750, no error; the 750 other days kept
       at their values.
    3. ``DELETE /fx/currencies/rate`` with 10 001 deletions: 422 ``bulk_too_many_items``, ``max_items`` 10 000,
       ``items`` 10 001; nothing deleted, the 750 days still stored.

    Red on HEAD 986f6ec01: step 2 answers 500 — SQLite refuses the one OR of 1 500 terms («Expression tree is too
    large»), the detail echoing the SQL.
    """
    print_section("MF-SEC9a: 1 500 rates posted, 1 500 separate days deleted, 10 001 deletions refused")

    async with httpx.AsyncClient() as client:
        await create_user_and_login(client)
        await _sec9a_delete_all(client)
        try:
            rates = [_sec9a_rate(offset) for offset in range(SEC9A_DAYS)]
            payload = [{"date": _sec9a_day(offset).isoformat(), "base": sent_from, "quote": sent_to, "rate": str(sent), "source": "MANUAL"} for offset, (sent_from, sent_to, sent, _stored) in enumerate(rates)]
            response = await client.post(f"{API_BASE}/fx/currencies/rate", json=payload, timeout=SEC9A_TIMEOUT)
            assert response.status_code == 200, f"posting {SEC9A_DAYS} rates: {response.status_code} {response.text[:300]}"
            upserted = FXBulkUpsertResponse(**response.json())
            assert (upserted.success_count, upserted.errors) == (SEC9A_DAYS, [])
            answered = [(result.action, result.date, result.base, result.quote) for result in upserted.results]
            assert answered == [("inserted", _sec9a_day(offset), SEC9A_BASE, SEC9A_QUOTE) for offset in range(SEC9A_DAYS)], "every rate answered inserted as MAD/PKR on its day, in order"
            posted = {_sec9a_day(offset): stored for offset, (_from, _to, _sent, stored) in enumerate(rates)}
            assert await _sec9a_stored(client) == posted
            print_info(f"posted {SEC9A_DAYS} rates of {SEC9A_BASE}/{SEC9A_QUOTE}")

            offsets = range(0, 2 * SEC9A_DAYS, 2)
            deletions = [{"from": SEC9A_BASE if index % 2 == 0 else SEC9A_QUOTE, "to": SEC9A_QUOTE if index % 2 == 0 else SEC9A_BASE, "date_range": {"start": _sec9a_day(offset).isoformat()}} for index, offset in enumerate(offsets)]
            response = await client.request("DELETE", f"{API_BASE}/fx/currencies/rate", json=deletions, timeout=SEC9A_TIMEOUT)
            assert response.status_code == 200, f"deleting {len(deletions)} separate days: {response.status_code} {response.text[:300]}"
            deleted = FXBulkDeleteResponse(**response.json())
            in_posted = [offset < SEC9A_DAYS for offset in offsets]
            assert (deleted.total_deleted, deleted.success_count, deleted.errors) == (sum(in_posted), len(deletions), [])
            counts = [(result.success, result.base, result.quote, result.date_range.start, result.deleted_count) for result in deleted.results]
            expected_counts = [(True, SEC9A_BASE, SEC9A_QUOTE, _sec9a_day(offset), int(stored)) for offset, stored in zip(offsets, in_posted, strict=True)]
            wrong = [(got, want) for got, want in zip(counts, expected_counts, strict=False) if got != want]
            assert len(counts) == len(deletions) and not wrong, f"{len(counts)} results for {len(deletions)} deletions; (got, expected): {wrong[:5]}"
            kept = {day: rate for day, rate in posted.items() if (day - SEC9A_DAY0).days % 2 == 1}
            assert await _sec9a_stored(client) == kept
            print_info(f"deleted {deleted.total_deleted} rates in {len(deletions)} separate days, {len(kept)} kept")

            too_many = [{"from": SEC9A_BASE, "to": SEC9A_QUOTE, "date_range": {"start": _sec9a_day(offset).isoformat()}} for offset in range(SEC9A_MAX_WRITE_ITEMS + 1)]
            response = await client.request("DELETE", f"{API_BASE}/fx/currencies/rate", json=too_many, timeout=SEC9A_TIMEOUT)
            detail = _coded_refusal(response, "bulk_too_many_items")
            assert {key: value for key, value in detail.items() if key not in ("code", "message")} == {"max_items": SEC9A_MAX_WRITE_ITEMS, "items": SEC9A_MAX_WRITE_ITEMS + 1}
            assert await _sec9a_stored(client) == kept, "a refused request deleted rates"
            print_success(f"✓ 1 500 rates posted, {deleted.total_deleted} deleted by separate days, 10 001 deletions refused with 422")
        finally:
            await _sec9a_delete_all(client)
