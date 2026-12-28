"""
Test Suite: the coupon calendar of a list of assets through the route (PF-C2): ``POST /assets/coupons/query``.

Body ``{asset_ids, date_range?}``; answer ``{today, reference, items: [{asset_id, calendar, missing, error}]}``.

1. One call, three outcomes, in the order asked: a calendar (a full fixed rule), ``missing`` (no maturity: the voice to
   fill in, no calendar), ``error`` «Asset not found» (an id that is not an asset).
2. ``reference`` is the last day of ``date_range`` (``end``, or ``start`` when ``end`` is null); without ``date_range`` it
   is ``today``. ``next_payment`` and every ``days_from_reference`` are counted from it; ``is_past`` is judged on today.
3. The occurrences' amounts (``amount_per_100``, ``annual_rate``) are JSON strings, never floats.
4. ``asset_ids`` empty: 422; more than ``MAX_BULK_ITEMS``: 422 ``bulk_too_many_items``, as the profile's reads.
5. Without an interest start date the past coupons start from the asset's first stored price, and
   ``listed_from_first_price`` is its day; without a price it is null and nothing past is listed (PF-C7).

Every test registers its own user and creates its own assets under unique names. The profile rows and the prices are
seeded straight on the lane database through their models, for the test's own assets; no enricher is bound. The server
answers ``today`` itself, so every expectation is computed from the answer's ``today`` and ``reference``, never from the
test's clock; the maturity is three years ahead of it, on the 15th, so the coupons fall on 15 January and 15 July.

Red until PF-C2: the route raises ``NotImplementedError`` (500), and each test fails on its status assertion.
"""

from __future__ import annotations

import json
import uuid
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.config import get_settings
from backend.app.db.models import AssetProfileUpdate, PriceHistory
from backend.app.db.session import get_async_engine
from backend.app.utils.date_range_limits import MAX_BULK_ITEMS
from backend.test_scripts.test_server_helper import _TestingServerManager
from backend.test_scripts.test_utils import print_section, unique_id

settings = get_settings()
API_BASE = f"http://localhost:{settings.TEST_PORT}/api/v1"
COUPONS = f"{API_BASE}/assets/coupons/query"
TIMEOUT = 30.0

SOURCE = "justetf"
#: An id no lane database reaches.
NEVER_AN_ASSET = 987_654_321
#: Far enough back that a semiannual coupon falls between the reference and today.
REFERENCE_AGO = timedelta(days=200)


@pytest.fixture(scope="module")
def test_server():
    with _TestingServerManager() as server_manager:
        if not server_manager.start_server():
            pytest.fail("Failed to start test server")
        yield server_manager


# =============================================================================
# HELPERS
# =============================================================================


def _maturity() -> date:
    """Three years ahead of the test's day, on the 15th (the server's ``today`` is read from its answer)."""
    today = date.today()
    return date(today.year + 3, 7, 15)


async def _login(client: httpx.AsyncClient) -> int:
    """A fresh user, logged in on ``client``: its id."""
    username = f"cpq_{uuid.uuid4().hex[:12]}"
    password = "TestPass123!"
    resp = await client.post(f"{API_BASE}/auth/register", json={"username": username, "email": f"{username}@test.com", "password": password}, timeout=TIMEOUT)
    assert resp.status_code == 201, f"register: {resp.status_code} {resp.text}"
    login = await client.post(f"{API_BASE}/auth/login", json={"username": username, "password": password}, timeout=TIMEOUT)
    assert login.status_code == 200, f"login: {login.status_code} {login.text}"
    if login.cookies.get("session"):
        client.cookies.set("session", login.cookies.get("session"))
    me = await client.get(f"{API_BASE}/auth/me", timeout=TIMEOUT)
    assert me.status_code == 200, f"GET /auth/me: {me.status_code} {me.text}"
    return int(me.json()["user"]["id"])


async def _create(client: httpx.AsyncClient, tag: str) -> int:
    """A bond of the test, unique name, no enricher bound (no background read)."""
    item = {"display_name": f"Coupons query {unique_id(tag)}", "currency": "EUR", "asset_type": "BOND"}
    resp = await client.post(f"{API_BASE}/assets", json=[item], timeout=TIMEOUT)
    assert resp.status_code == 201, f"POST /assets: {resp.status_code} {resp.text}"
    result = resp.json()["results"][0]
    assert result["success"] and result["asset_id"] is not None, f"the asset must be created: {result}"
    return int(result["asset_id"])


async def _delete_assets(client: httpx.AsyncClient, asset_ids: list[int]) -> None:
    """The test's assets, and with them their profile rows (``CASCADE``)."""
    if asset_ids:
        await client.delete(f"{API_BASE}/assets", params={"asset_ids": asset_ids}, timeout=TIMEOUT)


async def _seed(asset_id: int, key: str, value: Any, read_on: date = date(2026, 1, 2)) -> None:
    """One profile row straight on the lane database, its value as JSON text."""
    async with AsyncSession(get_async_engine()) as session:
        session.add(AssetProfileUpdate(asset_id=asset_id, key=key, value=json.dumps(value), source=SOURCE, user_id=None, read_on=read_on, source_date=None))
        await session.commit()


async def _seed_prices(asset_id: int, days: list[date]) -> None:
    """One stored price for each day straight on the lane database; they go with the asset (``CASCADE``)."""
    async with AsyncSession(get_async_engine()) as session:
        session.add_all([PriceHistory(asset_id=asset_id, date=day, close=Decimal("98.5"), currency="EUR", source_plugin_key="MANUAL") for day in days])
        await session.commit()


async def _fixed_bond(client: httpx.AsyncClient, tag: str) -> int:
    """A semiannual fixed bond: 3.5 % a year, maturing three years ahead."""
    asset_id = await _create(client, tag)
    for key, value in (("maturity_date", _maturity().isoformat()), ("coupon_frequency", "semiannual"), ("coupon_type", "fixed"), ("coupon_rate", "0.035")):
        await _seed(asset_id, key, value)
    return asset_id


async def _query_raw(client: httpx.AsyncClient, body: dict[str, Any]) -> httpx.Response:
    return await client.post(COUPONS, json=body, timeout=TIMEOUT)


async def _query(client: httpx.AsyncClient, asset_ids: list[int], date_range: dict[str, Any] | None = None) -> dict[str, Any]:
    """``POST /assets/coupons/query``: the body, after its status and one item per asset in order."""
    body: dict[str, Any] = {"asset_ids": asset_ids}
    if date_range is not None:
        body["date_range"] = date_range
    resp = await _query_raw(client, body)
    assert resp.status_code == 200, f"POST /assets/coupons/query: {resp.status_code} {resp.text[:500]}"
    answer = resp.json()
    assert [item["asset_id"] for item in answer["items"]] == asset_ids, f"one item per asset, in order: {answer}"
    return answer


# =============================================================================
# 1. three outcomes in one call
# =============================================================================


@pytest.mark.asyncio
async def test_one_call_answers_a_calendar_a_missing_voice_and_an_error_in_order(test_server):
    print_section("PF-C2: POST /assets/coupons/query, three outcomes")
    async with httpx.AsyncClient() as client:
        await _login(client)
        full = await _fixed_bond(client, "FULL")
        no_maturity = await _create(client, "NOMAT")
        await _seed(no_maturity, "coupon_frequency", "semiannual")
        try:
            answer = await _query(client, [NEVER_AN_ASSET, full, no_maturity])

            absent, complete, incomplete = answer["items"]
            assert absent["error"] == "Asset not found" and absent["calendar"] is None
            assert complete["error"] is None and complete["missing"] == []
            calendar = complete["calendar"]
            assert calendar["rule"]["maturity_date"] == _maturity().isoformat() and calendar["rule"]["coupon_frequency"] == "semiannual"
            coupons = [occurrence for occurrence in calendar["occurrences"] if occurrence["kind"] == "coupon"]
            assert coupons and {Decimal(occurrence["amount_per_100"]) for occurrence in coupons} == {Decimal("1.75")}, "3.5 % a year paid twice"
            assert all(occurrence["certainty"] == "certain" for occurrence in coupons)
            assert calendar["occurrences"][-1]["kind"] == "redemption" and calendar["next_payment"] is not None
            assert incomplete["calendar"] is None and incomplete["missing"] == ["maturity_date"] and incomplete["error"] is None
        finally:
            await _delete_assets(client, [full, no_maturity])


# =============================================================================
# 2. the reference
# =============================================================================


@pytest.mark.asyncio
@pytest.mark.parametrize("one_day", [pytest.param(False, id="end"), pytest.param(True, id="start-only")])
async def test_a_date_range_in_the_past_is_the_reference_of_the_next_payment_and_the_days(test_server, one_day):
    async with httpx.AsyncClient() as client:
        await _login(client)
        asset_id = await _fixed_bond(client, "REF")
        try:
            reference = date.today() - REFERENCE_AGO
            span = {"start": reference.isoformat()} if one_day else {"start": (reference - timedelta(days=30)).isoformat(), "end": reference.isoformat()}

            answer = await _query(client, [asset_id], span)

            assert answer["reference"] == reference.isoformat(), f"«a» is the last day of the range: {answer['reference']}"
            today = date.fromisoformat(answer["today"])
            assert today > reference
            calendar = answer["items"][0]["calendar"]
            pay_days = [date.fromisoformat(occurrence["pay_date"]) for occurrence in calendar["occurrences"]]
            assert calendar["next_payment"] == min(day for day in pay_days if day >= reference).isoformat()
            assert date.fromisoformat(calendar["next_payment"]) < today, "a coupon between the reference and today is the next one, and past"
            assert calendar["remaining"] == len({day for day in pay_days if day >= reference})
            for occurrence, day in zip(calendar["occurrences"], pay_days, strict=True):
                assert occurrence["days_from_reference"] == (day - reference).days
                assert occurrence["is_past"] == (day < today)
        finally:
            await _delete_assets(client, [asset_id])


@pytest.mark.asyncio
async def test_without_a_date_range_the_reference_is_today(test_server):
    async with httpx.AsyncClient() as client:
        await _login(client)
        asset_id = await _fixed_bond(client, "TODAY")
        try:
            answer = await _query(client, [asset_id])

            assert answer["reference"] == answer["today"]
            today = date.fromisoformat(answer["today"])
            calendar = answer["items"][0]["calendar"]
            pay_days = [date.fromisoformat(occurrence["pay_date"]) for occurrence in calendar["occurrences"]]
            assert calendar["next_payment"] == min(day for day in pay_days if day >= today).isoformat()
            assert all(occurrence["days_from_reference"] == (day - today).days for occurrence, day in zip(calendar["occurrences"], pay_days, strict=True))
        finally:
            await _delete_assets(client, [asset_id])


# =============================================================================
# 3. Decimals are strings
# =============================================================================


@pytest.mark.asyncio
async def test_amounts_and_rates_of_the_occurrences_are_json_strings(test_server):
    async with httpx.AsyncClient() as client:
        await _login(client)
        asset_id = await _fixed_bond(client, "STR")
        try:
            answer = await _query(client, [asset_id])

            occurrences = answer["items"][0]["calendar"]["occurrences"]
            coupon = next(occurrence for occurrence in occurrences if occurrence["kind"] == "coupon")
            redemption = next(occurrence for occurrence in occurrences if occurrence["kind"] == "redemption")
            for occurrence in (coupon, redemption):
                assert isinstance(occurrence["amount_per_100"], str), f"a Decimal travels as a string: {occurrence}"
            assert isinstance(coupon["annual_rate"], str) and float(coupon["annual_rate"]) == pytest.approx(0.035)
            assert float(redemption["amount_per_100"]) == pytest.approx(100)
        finally:
            await _delete_assets(client, [asset_id])


# =============================================================================
# 4. the list's limits
# =============================================================================


@pytest.mark.asyncio
async def test_an_empty_list_of_assets_is_refused(test_server):
    async with httpx.AsyncClient() as client:
        await _login(client)

        resp = await _query_raw(client, {"asset_ids": []})

        assert resp.status_code == 422, f"empty asset_ids: {resp.status_code} {resp.text[:500]}"


@pytest.mark.asyncio
async def test_more_than_the_bulk_limit_of_assets_is_refused(test_server):
    async with httpx.AsyncClient() as client:
        await _login(client)

        resp = await _query_raw(client, {"asset_ids": [NEVER_AN_ASSET] * (MAX_BULK_ITEMS + 1)})

        assert resp.status_code == 422, f"{MAX_BULK_ITEMS + 1} asset_ids: {resp.status_code} {resp.text[:500]}"
        detail = resp.json().get("detail")
        assert isinstance(detail, dict) and detail.get("code") == "bulk_too_many_items", f"bulk_too_many_items: {detail}"


# =============================================================================
# 5. the first stored price
# =============================================================================


@pytest.mark.asyncio
async def test_without_an_interest_start_date_the_past_starts_from_the_first_stored_price(test_server):
    async with httpx.AsyncClient() as client:
        await _login(client)
        priced = await _fixed_bond(client, "PRICED")
        unpriced = await _fixed_bond(client, "UNPRICED")
        try:
            first_price = date.today() - timedelta(days=400)
            await _seed_prices(priced, [first_price + timedelta(days=30), first_price])

            answer = await _query(client, [priced, unpriced])

            with_price, without_price = (item["calendar"] for item in answer["items"])
            first_coupon = with_price["occurrences"][0]
            # Two semiannual coupons are at most 184 days apart: the first one is within them, so past
            assert first_price <= date.fromisoformat(first_coupon["pay_date"]) <= first_price + timedelta(days=184), f"from the first price {first_price}: {first_coupon}"
            assert first_coupon["is_past"] is True
            assert with_price["listed_from_first_price"] == first_price.isoformat() and with_price["past_known"] is False
            assert without_price["occurrences"] and not any(occurrence["is_past"] for occurrence in without_price["occurrences"]), "no price: from today"
            assert without_price["listed_from_first_price"] is None
        finally:
            await _delete_assets(client, [priced, unpriced])
