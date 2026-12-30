"""
Test Suite: reading and forgetting the asset profile through the routes (project 68, lot D1): ``/assets/profile``.

1. ``GET /assets/profile/catalogue``: ``{"voices": [...]}``, every voice of ``catalogue.CATALOGUE`` once, in its order,
   each with every field of ``FAProfileVoice`` as the catalogue holds it.
2. ``POST /assets/profile/query`` (body: a JSON list of items ``{asset_id, keys?, date_range, changes?}``): one result per
   item, in request order, under an ``as_of`` (aware UTC, the server's time before the read).
   - ``voices``: per voice, the steps ``{date, through, value, source, update_id, opened_on, source_date}`` in
     ``date_range`` (two days, one day with ``end`` absent, or ``start: "min"``). ``date`` is cut to the range;
     ``opened_on`` is the true ``read_on`` of the row that opens the step and ``source_date`` its date at the source, both
     never cut (D1c: the tab's «dati al»); ``keys`` restricts, absent is every voice with rows; an asset with no
     rows answers ``voices: {}``; one that does not exist answers ``error`` «Asset not found» in its item (D1b).
   - ``changes``: absent → ``null``; ``{}`` → the «Ultime variazioni» panel (a volatile voice shows only its ``user``
     rows and the first source row after one; the others every row); ``{"key": k}`` → every row of ``k``, volatile too.
     Newest first in (``read_on``, ``id``) order, each with ``previous``/``has_previous``; never filtered by
     ``date_range``.
   - A voice the catalogue does not list, in ``keys`` or in ``changes.key``: 422, ``detail`` ``{error_code:
     PROFILE_VOICE_UNKNOWN, message, voice}``. More than ``MAX_BULK_ITEMS`` items: 422 ``bulk_too_many_items``.
3. ``DELETE /assets/profile`` (body: ``[{asset_id, update_ids, as_of}]``): all or nothing over the whole request. An id
   that is not a row of that asset → 404 ``PROFILE_UPDATES_NOT_FOUND``; a row created after ``as_of`` → 409
   ``PROFILE_UPDATES_NEWER``; ``detail`` ``{error_code, message, asset_id, update_ids}``; nothing deleted from any item.
   ``as_of`` missing → 422. Success: 200, ``total_deleted``; the steps follow from the
   rows left. Every refusal is followed by the same ids in a valid request: deleted then, so «nothing deleted» is never
   the answer of a route that deletes nothing.

Every test registers its own user and creates its own assets under unique names. Rows are seeded straight on the lane
database through the ``AssetProfileUpdate`` model (``PATCH /assets`` always writes today, and two steps need two days),
with chosen ``read_on`` and a fixed past ``created_at``; a row «newer» than an ``as_of`` takes ``as_of`` + 1 ms from the
server's answer, never the local clock. No enricher is bound: a route that binds one starts a background read. Each
seeding is read back from the lane database before the first route is called (a barrier, green while the routes are
missing), and every route answer is asserted on its status before its body.

4. PF-M1 (plan PF): ``PATCH /assets/profile`` («Correggi»; body: ``[{asset_id, update_id, value?, since?, as_of}]``), the twin of
   ``DELETE``: all or nothing over the whole request, the same guard ``as_of`` (404 ``PROFILE_UPDATES_NOT_FOUND`` for a row that
   is not that asset's, 409 ``PROFILE_UPDATES_NEWER`` for a row written after ``as_of``), plus 422 ``PROFILE_SINCE_INVALID`` for
   a day in the future and 422 ``PROFILE_VALUE_INVALID`` for a value the voice refuses. A row by hand, or from before the
   profile, is corrected: its value in place, its day by a row written again (its id then changes); a row of a source stays and a
   row by hand is born the same day. ``results[]`` say the row the value is in now (``row_id``, ``read_on``, ``source``). «Ultime
   variazioni» come in writing order. The step of a row corrected carries the day the correction said.

Red until D1: the three routes do not exist (404/405), and each test fails on that status assertion.

Not pinned (open in the contract): which item's refusal is answered when
several items are refused; 404 against 409 when one item has both; ``date_range`` absent.
"""

from __future__ import annotations

import asyncio
import json
import time
import uuid
from datetime import UTC, date, datetime, timedelta
from typing import Any

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.config import get_settings
from backend.app.db.models import AssetProfileUpdate
from backend.app.db.session import get_async_engine
from backend.app.services.assets.profile.catalogue import CATALOGUE, normalize_value
from backend.app.services.assets.profile.store import CHANGES_PAGE_SIZE
from backend.app.utils.date_range_limits import MAX_BULK_ITEMS, MAX_BULK_WRITE_ITEMS
from backend.test_scripts.test_server_helper import _TestingServerManager
from backend.test_scripts.test_utils import print_section, print_success, unique_id

settings = get_settings()
API_BASE = f"http://localhost:{settings.TEST_PORT}/api/v1"
PROFILE = f"{API_BASE}/assets/profile"
TIMEOUT = 30.0

D = date.fromisoformat
SOURCE = "justetf"
USER = "user"
PROFILE_VOICE_UNKNOWN = "PROFILE_VOICE_UNKNOWN"
PROFILE_UPDATES_NOT_FOUND = "PROFILE_UPDATES_NOT_FOUND"
PROFILE_UPDATES_NEWER = "PROFILE_UPDATES_NEWER"
UNKNOWN_VOICE = "not_a_profile_voice"
#: Before every ``as_of`` a test can receive: the seeded rows are older than any page that reads them.
SEEDED_AT = datetime(2026, 1, 1, tzinfo=UTC)
#: How much later than an ``as_of`` a «newer» row is created: short, so a fresh ``as_of`` passes it at once.
NEWER_BY = timedelta(milliseconds=1)
#: How long a fresh ``as_of`` may take to pass a moment, in seconds (a bound, never a wait).
AS_OF_DEADLINE = 5.0
POLL_INTERVAL = 0.05
#: How far the server's clock and the test's may disagree, in seconds (same machine: a bound, never a wait).
CLOCK_TOLERANCE = timedelta(seconds=5)

#: Two readings of a TER (0.22 %, then 0.19 %) and the range that holds both.
TER_A, TER_B = "0.0022", "0.0019"
TER_A_DAY, TER_B_DAY = D("2026-03-02"), D("2026-04-01")
RANGE_START, RANGE_END = D("2026-02-01"), D("2026-06-30")
#: A gross yield read five times; the third one written by hand (volatile voice: the panel's filter).
YIELD_ROWS = [
    ("0.031", SOURCE, D("2026-03-03")),
    ("0.032", SOURCE, D("2026-03-10")),
    ("0.035", USER, D("2026-03-17")),
    ("0.033", SOURCE, D("2026-03-24")),
    ("0.034", SOURCE, D("2026-03-31")),
]


@pytest.fixture(scope="module")
def test_server():
    with _TestingServerManager() as server_manager:
        if not server_manager.start_server():
            pytest.fail("Failed to start test server")
        yield server_manager


# =============================================================================
# HELPERS
# =============================================================================


def _stored(key: str, value: Any) -> Any:
    """The value as the store answers it: the catalogue's stored form."""
    return normalize_value(key, value)


async def _login(client: httpx.AsyncClient) -> int:
    """A fresh user, logged in on ``client``: its id."""
    username = f"prq_{uuid.uuid4().hex[:12]}"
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
    """An ETF of the test, unique name, no enricher bound (no background read)."""
    item = {"display_name": f"Profile query {unique_id(tag)}", "currency": "EUR", "asset_type": "ETF"}
    resp = await client.post(f"{API_BASE}/assets", json=[item], timeout=TIMEOUT)
    assert resp.status_code == 201, f"POST /assets: {resp.status_code} {resp.text}"
    result = resp.json()["results"][0]
    assert result["success"] and result["asset_id"] is not None, f"the asset must be created: {result}"
    return int(result["asset_id"])


async def _delete_assets(client: httpx.AsyncClient, asset_ids: list[int]) -> None:
    """The test's assets, and with them their profile rows (``CASCADE``)."""
    if asset_ids:
        await client.delete(f"{API_BASE}/assets", params={"asset_ids": asset_ids}, timeout=TIMEOUT)


async def _seed(asset_id: int, key: str, value: Any, source: str, read_on: date, *, user_id: int | None = None, created_at: datetime = SEEDED_AT, source_date: date | None = None) -> int:
    """One profile row straight on the lane database, its value in stored form as JSON text: its id."""
    stored = None if value is None else json.dumps(_stored(key, value), separators=(",", ":"))
    async with AsyncSession(get_async_engine()) as session:
        record = AssetProfileUpdate(asset_id=asset_id, key=key, value=stored, source=source, user_id=user_id, read_on=read_on, created_at=created_at, source_date=source_date)
        session.add(record)
        await session.commit()
        await session.refresh(record)
        return int(record.id)


async def _row_ids(asset_id: int) -> set[int]:
    """The ids of the asset's profile rows on the lane database."""
    async with AsyncSession(get_async_engine()) as session:
        result = await session.execute(text("SELECT id FROM asset_profile_updates WHERE asset_id = :asset"), {"asset": asset_id})
        return {int(row[0]) for row in result}


async def _assert_seeded(asset_id: int, ids: list[int]) -> None:
    """Barrier: the rows seeded are on the lane database (green while the routes are missing)."""
    assert set(ids) <= await _row_ids(asset_id), f"seeding: rows {ids} of asset {asset_id} must be on the lane database"


async def _seed_ter(asset_id: int) -> tuple[int, int]:
    """Two TER readings on two days: the ids, oldest first."""
    first = await _seed(asset_id, "ter", TER_A, SOURCE, TER_A_DAY)
    second = await _seed(asset_id, "ter", TER_B, SOURCE, TER_B_DAY)
    await _assert_seeded(asset_id, [first, second])
    return first, second


async def _seed_yield(asset_id: int, user_id: int) -> list[int]:
    """``YIELD_ROWS`` on ``asset_id`` (the ``user`` row by ``user_id``): the ids, in order."""
    ids = [await _seed(asset_id, "yield_gross", value, source, day, user_id=user_id if source == USER else None) for value, source, day in YIELD_ROWS]
    await _assert_seeded(asset_id, ids)
    return ids


def _span(start: date | str, end: date | None = None) -> dict[str, Any]:
    body: dict[str, Any] = {"start": start if isinstance(start, str) else start.isoformat()}
    if end is not None:
        body["end"] = end.isoformat()
    return body


def _ask(asset_id: int, date_range: dict[str, Any] | None = None, **fields: Any) -> dict[str, Any]:
    return {"asset_id": asset_id, "date_range": date_range or _span(RANGE_START, RANGE_END), **fields}


async def _query_raw(client: httpx.AsyncClient, items: list[dict[str, Any]]) -> httpx.Response:
    return await client.post(f"{PROFILE}/query", json=items, timeout=TIMEOUT)


async def _query(client: httpx.AsyncClient, items: list[dict[str, Any]]) -> dict[str, Any]:
    """``POST /assets/profile/query``: the body, after its status and one result per item in order."""
    resp = await _query_raw(client, items)
    assert resp.status_code == 200, f"POST /assets/profile/query: {resp.status_code} {resp.text}"
    body = resp.json()
    assert [result["asset_id"] for result in body["items"]] == [item["asset_id"] for item in items], f"one result per item, in order: {body}"
    return body


async def _query_one(client: httpx.AsyncClient, item: dict[str, Any]) -> dict[str, Any]:
    return (await _query(client, [item]))["items"][0]


async def _as_of(client: httpx.AsyncClient, asset_id: int) -> str:
    """A fresh ``as_of``, as the server answers it."""
    return (await _query(client, [_ask(asset_id)]))["as_of"]


async def _forget(client: httpx.AsyncClient, items: list[dict[str, Any]]) -> httpx.Response:
    return await client.request("DELETE", PROFILE, json=items, timeout=TIMEOUT)


def _steps(voice: list[dict[str, Any]]) -> list[tuple[str, str, Any, str, int]]:
    return [(step["date"], step["through"], step["value"], step["source"], step["update_id"]) for step in voice]


def _error(resp: httpx.Response, status: int, error_code: str) -> dict[str, Any]:
    """The refusal's ``detail``, after its status, its shape and its code."""
    assert resp.status_code == status, f"expected {status} {error_code}: {resp.status_code} {resp.text}"
    detail = resp.json().get("detail")
    assert isinstance(detail, dict), f"detail is an object: {resp.text}"
    assert detail.get("error_code") == error_code, f"error_code {error_code}: {detail}"
    return detail


async def _as_of_after(client: httpx.AsyncClient, asset_id: int, moment: datetime) -> str:
    """A fresh ``as_of`` later than ``moment``: the server is asked again until its clock passes it, or the deadline."""
    deadline = time.monotonic() + AS_OF_DEADLINE
    while True:
        as_of = await _as_of(client, asset_id)
        if datetime.fromisoformat(as_of) > moment or time.monotonic() >= deadline:
            return as_of
        await asyncio.sleep(POLL_INTERVAL)


def _just_after(as_of: str) -> datetime:
    """A ``created_at`` the page that read at ``as_of`` has not seen."""
    return datetime.fromisoformat(as_of) + NEWER_BY


async def _assert_deleted_now(client: httpx.AsyncClient, asset_id: int, update_ids: list[int], *, seen_after: datetime = SEEDED_AT) -> None:
    """Positive barrier after a refusal: the same ids, under a fresh ``as_of`` past ``seen_after`` (the newest
    ``created_at`` among them), are deleted."""
    resp = await _forget(client, [{"asset_id": asset_id, "update_ids": update_ids, "as_of": await _as_of_after(client, asset_id, seen_after)}])
    assert resp.status_code == 200, f"DELETE /assets/profile (valid): {resp.status_code} {resp.text}"
    assert not set(update_ids) & await _row_ids(asset_id), f"rows {update_ids} deleted by a valid request"


def _changes(page: dict[str, Any]) -> list[tuple[int, str, Any, Any, bool, str]]:
    return [(change["id"], change["key"], change["value"], change["previous"], change["has_previous"], change["source"]) for change in page["items"]]


# =============================================================================
# 1. GET /assets/profile/catalogue
# =============================================================================


@pytest.mark.asyncio
async def test_catalogue_answers_every_voice_once_in_order(test_server):
    print_section("D1: GET /assets/profile/catalogue")
    async with httpx.AsyncClient() as client:
        await _login(client)
        resp = await client.get(f"{PROFILE}/catalogue", timeout=TIMEOUT)

    assert resp.status_code == 200, f"GET /assets/profile/catalogue: {resp.status_code} {resp.text}"
    voices = resp.json()["voices"]
    assert [voice["key"] for voice in voices] == list(CATALOGUE), "every voice of the catalogue once, in its order"
    for voice in voices:
        assert voice == CATALOGUE[voice["key"]].model_dump(mode="json"), f"{voice['key']}: every field as the catalogue holds it"
    print_success("the catalogue, in order")


# =============================================================================
# 2. POST /assets/profile/query — the steps
# =============================================================================


@pytest.mark.asyncio
async def test_two_reads_on_two_days_are_two_steps(test_server):
    print_section("D1: POST /assets/profile/query")
    async with httpx.AsyncClient() as client:
        await _login(client)
        asset_id = await _create(client, "STEPS")
        try:
            first, second = await _seed_ter(asset_id)

            result = await _query_one(client, _ask(asset_id, keys=["ter"]))

            assert _steps(result["voices"]["ter"]) == [
                (TER_A_DAY.isoformat(), (TER_B_DAY - timedelta(days=1)).isoformat(), _stored("ter", TER_A), SOURCE, first),
                (TER_B_DAY.isoformat(), RANGE_END.isoformat(), _stored("ter", TER_B), SOURCE, second),
            ], result
            assert result["changes"] is None, f"no changes asked: none answered: {result}"
            print_success("two steps, date … through, value, source, update_id")
        finally:
            await _delete_assets(client, [asset_id])


@pytest.mark.asyncio
async def test_a_step_says_its_true_day_and_its_source_date_though_the_range_cuts_it(test_server):
    """D1c (PROF, 17/11): a step that began before the range has ``date`` = the range's first day, ``opened_on`` = the
    ``read_on`` of its row and ``source_date`` = the row's date at the source; a row with no source date answers null."""
    async with httpx.AsyncClient() as client:
        await _login(client)
        asset_id = await _create(client, "OPENED_ON")
        try:
            dated = await _seed(asset_id, "ter", TER_A, SOURCE, RANGE_START - timedelta(days=20), source_date=RANGE_START - timedelta(days=50))
            undated = await _seed(asset_id, "ter", TER_B, SOURCE, TER_B_DAY)
            await _assert_seeded(asset_id, [dated, undated])

            steps = (await _query_one(client, _ask(asset_id, keys=["ter"])))["voices"]["ter"]

            assert [(step["update_id"], step["date"], step.get("opened_on"), step.get("source_date")) for step in steps] == [
                (dated, RANGE_START.isoformat(), (RANGE_START - timedelta(days=20)).isoformat(), (RANGE_START - timedelta(days=50)).isoformat()),
                (undated, TER_B_DAY.isoformat(), TER_B_DAY.isoformat(), None),
            ], steps
            print_success("opened_on and source_date are never cut by the range")
        finally:
            await _delete_assets(client, [asset_id])


@pytest.mark.asyncio
async def test_start_min_begins_at_the_first_row_and_answers_nothing_without_rows(test_server):
    async with httpx.AsyncClient() as client:
        await _login(client)
        asset_id = await _create(client, "MIN")
        empty_id = await _create(client, "MIN_EMPTY")
        try:
            first, second = await _seed_ter(asset_id)
            await _assert_seeded(empty_id, [])
            from_min = _span("min", RANGE_END)

            body = await _query(client, [_ask(asset_id, from_min), _ask(empty_id, from_min)])

            with_rows, without_rows = body["items"]
            assert [(step["date"], step["update_id"]) for step in with_rows["voices"]["ter"]] == [(TER_A_DAY.isoformat(), first), (TER_B_DAY.isoformat(), second)], with_rows
            assert with_rows["voices"]["ter"][-1]["through"] == RANGE_END.isoformat(), with_rows
            assert without_rows["voices"] == {}, f"min on an asset without rows: no voice: {without_rows}"
        finally:
            await _delete_assets(client, [asset_id, empty_id])


@pytest.mark.asyncio
async def test_a_range_without_end_is_one_point_per_voice(test_server):
    async with httpx.AsyncClient() as client:
        user_id = await _login(client)
        asset_id = await _create(client, "ONE_DAY")
        try:
            first, _ = await _seed_ter(asset_id)
            yields = await _seed_yield(asset_id, user_id)
            day = D("2026-03-20")  # after the third yield (17/03), before the second TER (01/04)

            result = await _query_one(client, _ask(asset_id, _span(day)))

            assert {key: _steps(voice) for key, voice in result["voices"].items()} == {
                "ter": [(day.isoformat(), day.isoformat(), _stored("ter", TER_A), SOURCE, first)],
                "yield_gross": [(day.isoformat(), day.isoformat(), _stored("yield_gross", "0.035"), USER, yields[2])],
            }, result
        finally:
            await _delete_assets(client, [asset_id])


@pytest.mark.asyncio
async def test_without_keys_every_voice_with_rows_and_keys_restricts(test_server):
    async with httpx.AsyncClient() as client:
        user_id = await _login(client)
        asset_id = await _create(client, "KEYS")
        try:
            await _seed_ter(asset_id)
            await _seed_yield(asset_id, user_id)

            every = await _query_one(client, _ask(asset_id))
            only_ter = await _query_one(client, _ask(asset_id, keys=["ter"]))

            assert set(every["voices"]) == {"ter", "yield_gross"}, f"without keys: every voice with rows: {sorted(every['voices'])}"
            assert set(only_ter["voices"]) == {"ter"}, f"keys restricts: {sorted(only_ter['voices'])}"
            assert only_ter["voices"]["ter"] == every["voices"]["ter"], "the same steps either way"
        finally:
            await _delete_assets(client, [asset_id])


@pytest.mark.asyncio
async def test_results_follow_the_request_order_and_a_missing_asset_answers_an_error_in_its_item(test_server):
    """D1b (PROF): an asset that does not exist answers in its own item with ``error`` «Asset not found», as the price
    read does, and the other items are read; an asset that exists without rows answers ``voices: {}`` with no error, so
    «deleted by another user» and «no profile yet» are told apart."""
    async with httpx.AsyncClient() as client:
        await _login(client)
        asset_id = await _create(client, "ORDER")
        empty_id = await _create(client, "ORDER_EMPTY")
        missing = 2_000_000_000 + int(uuid.uuid4().int % 1_000_000)
        try:
            await _seed_ter(asset_id)

            body = await _query(client, [_ask(missing) | {"changes": {}}, _ask(asset_id), _ask(empty_id)])

            gone, read, empty = body["items"]
            assert gone["asset_id"] == missing and gone["error"] == "Asset not found", f"an asset that does not exist: an error in its item: {gone}"
            assert gone["voices"] == {} and gone["changes"] is None, gone
            assert read["asset_id"] == asset_id and read["error"] is None and set(read["voices"]) == {"ter"}, read
            assert empty["asset_id"] == empty_id and empty["error"] is None and empty["voices"] == {}, f"an asset with no rows: no voice, no error: {empty}"
        finally:
            await _delete_assets(client, [asset_id, empty_id])


@pytest.mark.asyncio
async def test_query_answers_an_aware_as_of_taken_now(test_server):
    async with httpx.AsyncClient() as client:
        await _login(client)
        asset_id = await _create(client, "AS_OF")
        try:
            before = datetime.now(UTC)
            as_of = datetime.fromisoformat(await _as_of(client, asset_id))
            after = datetime.now(UTC)

            assert as_of.tzinfo is not None and as_of.utcoffset() == timedelta(0), f"as_of is aware UTC: {as_of}"
            assert before - CLOCK_TOLERANCE <= as_of <= after + CLOCK_TOLERANCE, f"as_of is the server's time of the read: {as_of} not in [{before}, {after}]"
        finally:
            await _delete_assets(client, [asset_id])


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "where",
    [pytest.param("keys", id="in-keys"), pytest.param("changes", id="in-changes-key")],
)
async def test_an_unknown_voice_is_refused_before_any_read(test_server, where):
    async with httpx.AsyncClient() as client:
        await _login(client)
        asset_id = await _create(client, "UNKNOWN")
        try:
            item = _ask(asset_id, keys=["ter", UNKNOWN_VOICE]) if where == "keys" else _ask(asset_id, changes={"key": UNKNOWN_VOICE})

            resp = await _query_raw(client, [item])

            detail = _error(resp, 422, PROFILE_VOICE_UNKNOWN)
            assert detail.get("voice") == UNKNOWN_VOICE and UNKNOWN_VOICE in str(detail.get("message")), f"the voice named: {detail}"
        finally:
            await _delete_assets(client, [asset_id])


@pytest.mark.asyncio
async def test_more_than_the_bulk_limit_of_items_is_refused(test_server):
    async with httpx.AsyncClient() as client:
        await _login(client)
        asset_id = await _create(client, "BULK")
        try:
            resp = await _query_raw(client, [_ask(asset_id)] * (MAX_BULK_ITEMS + 1))

            assert resp.status_code == 422, f"{MAX_BULK_ITEMS + 1} items: {resp.status_code} {resp.text[:500]}"
            detail = resp.json().get("detail")
            assert isinstance(detail, dict) and detail.get("code") == "bulk_too_many_items", f"bulk_too_many_items: {detail}"
        finally:
            await _delete_assets(client, [asset_id])


# =============================================================================
# 3. POST /assets/profile/query — the changes
# =============================================================================


@pytest.mark.asyncio
@pytest.mark.parametrize("changes", [pytest.param({}, id="empty"), pytest.param({"page": 0}, id="page-0")])
async def test_the_panel_keeps_of_a_volatile_voice_the_user_row_and_the_source_row_after_it(test_server, changes):
    print_section("D1: changes, the «Ultime variazioni» panel")
    async with httpx.AsyncClient() as client:
        user_id = await _login(client)
        asset_id = await _create(client, "PANEL")
        try:
            ter_first, ter_second = await _seed_ter(asset_id)
            yields = await _seed_yield(asset_id, user_id)
            y = [_stored("yield_gross", value) for value, _, _ in YIELD_ROWS]

            result = await _query_one(client, _ask(asset_id, changes=changes))

            page = result["changes"]
            assert page is not None, f"changes asked: a page answered: {result}"
            # Newest first in writing order (PF-D5: created_at, then id; the seeds share one created_at, so the id says it): the yield rows were
            # seeded after the TER rows: yield 24/03 (the source after the user's), yield 17/03 (the user's), TER 01/04, TER 02/03
            assert _changes(page) == [
                (yields[3], "yield_gross", y[3], y[2], True, SOURCE),
                (yields[2], "yield_gross", y[2], y[1], True, USER),
                (ter_second, "ter", _stored("ter", TER_B), _stored("ter", TER_A), True, SOURCE),
                (ter_first, "ter", _stored("ter", TER_A), None, False, SOURCE),
            ], page
            assert (page["total"], page["page"], page["page_size"]) == (4, 0, CHANGES_PAGE_SIZE), page
            user_row = next(change for change in page["items"] if change["id"] == yields[2])
            username = (await client.get(f"{API_BASE}/auth/me", timeout=TIMEOUT)).json()["user"]["username"]
            assert (user_row["user_name"], user_row["read_on"]) == (username, YIELD_ROWS[2][2].isoformat()), f"the user row keeps its author: {user_row}"
            print_success("volatile voice: the user's row and the source's after it; the others all")
        finally:
            await _delete_assets(client, [asset_id])


@pytest.mark.asyncio
async def test_changes_of_one_voice_list_every_row_even_volatile(test_server):
    async with httpx.AsyncClient() as client:
        user_id = await _login(client)
        asset_id = await _create(client, "ONE_VOICE")
        try:
            await _seed_ter(asset_id)
            yields = await _seed_yield(asset_id, user_id)
            y = [_stored("yield_gross", value) for value, _, _ in YIELD_ROWS]

            page = (await _query_one(client, _ask(asset_id, changes={"key": "yield_gross"})))["changes"]

            assert page is not None and page["total"] == len(yields), f"every row of the voice: {page}"
            assert [(change["id"], change["value"], change["previous"], change["has_previous"]) for change in page["items"]] == [
                (yields[4], y[4], y[3], True),
                (yields[3], y[3], y[2], True),
                (yields[2], y[2], y[1], True),
                (yields[1], y[1], y[0], True),
                (yields[0], y[0], None, False),
            ], page
            assert {change["key"] for change in page["items"]} == {"yield_gross"}, "only the voice asked"
        finally:
            await _delete_assets(client, [asset_id])


@pytest.mark.asyncio
async def test_a_change_names_its_author_and_the_row_before_it(test_server):
    """Plan 68, E6a: a change written by hand names its author (``user_name``, the username, never the email); the
    source row after it says who wrote the value before, and when (``previous_source``, ``previous_user_name``, ``previous_read_on``, ``previous_source_date``); a voice's first row has none of them."""
    async with httpx.AsyncClient() as client:
        user_id = await _login(client)
        username = (await client.get(f"{API_BASE}/auth/me", timeout=TIMEOUT)).json()["user"]["username"]
        asset_id = await _create(client, "AUTHOR")
        try:
            ter_first, _ = await _seed_ter(asset_id)
            yields = await _seed_yield(asset_id, user_id)

            items = {change["id"]: change for change in (await _query_one(client, _ask(asset_id, changes={})))["changes"]["items"]}

            by_hand, after = items[yields[2]], items[yields[3]]
            assert by_hand["user_name"] == username, f"the author by name: {by_hand}"
            assert not {"user_id", "previous_user_id"} & set(by_hand), f"off the wire: nobody reads them: {by_hand}"
            # With its offset: the generated client refuses a naive time.
            assert datetime.fromisoformat(by_hand["created_at"]).tzinfo is not None, f"the day it was written, for the note: {by_hand}"
            assert "@" not in str(by_hand["user_name"]), "never the email"
            assert (after["user_name"], after["previous_source"], after["previous_user_name"], after["previous_read_on"]) == (None, USER, username, YIELD_ROWS[2][2].isoformat()), f"the row before it: {after}"
            first = items[ter_first]
            assert [first[field] for field in ("previous_source", "previous_user_name", "previous_read_on", "previous_source_date")] == [None] * 4, f"a first row has no row before it: {first}"
        finally:
            await _delete_assets(client, [asset_id])


@pytest.mark.asyncio
async def test_changes_are_not_filtered_by_the_date_range(test_server):
    async with httpx.AsyncClient() as client:
        await _login(client)
        asset_id = await _create(client, "NOT_FILTERED")
        try:
            first, second = await _seed_ter(asset_id)
            before_second = TER_B_DAY - timedelta(days=1)

            result = await _query_one(client, _ask(asset_id, _span(TER_A_DAY, before_second), keys=["ter"], changes={}))

            assert [step["update_id"] for step in result["voices"]["ter"]] == [first], f"the range ends before the second row: {result['voices']}"
            assert result["changes"] is not None and [change["id"] for change in result["changes"]["items"]] == [second, first], f"the changes list the row outside the range too: {result['changes']}"
        finally:
            await _delete_assets(client, [asset_id])


# =============================================================================
# 4. DELETE /assets/profile
# =============================================================================


@pytest.mark.asyncio
async def test_forget_the_last_row_and_the_previous_value_holds_again(test_server):
    print_section("D1: DELETE /assets/profile")
    async with httpx.AsyncClient() as client:
        await _login(client)
        asset_id = await _create(client, "FORGET")
        try:
            first, second = await _seed_ter(asset_id)
            as_of = await _as_of(client, asset_id)

            resp = await _forget(client, [{"asset_id": asset_id, "update_ids": [second], "as_of": as_of}])

            assert resp.status_code == 200, f"DELETE /assets/profile: {resp.status_code} {resp.text}"
            body = resp.json()
            assert [result["asset_id"] for result in body["results"]] == [asset_id] and body["total_deleted"] == 1, body
            assert await _row_ids(asset_id) == {first}, "only the row forgotten is gone"
            result = await _query_one(client, _ask(asset_id, keys=["ter"]))
            assert _steps(result["voices"]["ter"]) == [(TER_A_DAY.isoformat(), RANGE_END.isoformat(), _stored("ter", TER_A), SOURCE, first)], f"the previous value holds again: {result}"
            print_success("forgotten: the previous value is now again")
        finally:
            await _delete_assets(client, [asset_id])


@pytest.mark.asyncio
async def test_forget_a_row_of_another_asset_is_not_found_and_deletes_nothing(test_server):
    async with httpx.AsyncClient() as client:
        await _login(client)
        asset_id = await _create(client, "NOT_FOUND")
        other_id = await _create(client, "NOT_FOUND_OTHER")
        try:
            mine, _ = await _seed_ter(asset_id)
            others, _ = await _seed_ter(other_id)
            rows_before = await _row_ids(asset_id), await _row_ids(other_id)
            as_of = await _as_of(client, asset_id)

            resp = await _forget(client, [{"asset_id": asset_id, "update_ids": [mine, others], "as_of": as_of}])

            detail = _error(resp, 404, PROFILE_UPDATES_NOT_FOUND)
            assert (detail.get("asset_id"), detail.get("update_ids")) == (asset_id, [others]), f"the asset and the ids not its own: {detail}"
            assert (await _row_ids(asset_id), await _row_ids(other_id)) == rows_before, "nothing deleted, from either asset"
            await _assert_deleted_now(client, asset_id, [mine])
        finally:
            await _delete_assets(client, [asset_id, other_id])


@pytest.mark.asyncio
async def test_forget_a_row_written_after_as_of_is_refused_and_kept(test_server):
    async with httpx.AsyncClient() as client:
        await _login(client)
        asset_id = await _create(client, "NEWER")
        try:
            first, _ = await _seed_ter(asset_id)
            as_of = await _as_of(client, asset_id)
            newer = await _seed(asset_id, "ter", "0.0025", SOURCE, D("2026-05-04"), created_at=_just_after(as_of))
            await _assert_seeded(asset_id, [newer])

            resp = await _forget(client, [{"asset_id": asset_id, "update_ids": [first, newer], "as_of": as_of}])

            detail = _error(resp, 409, PROFILE_UPDATES_NEWER)
            assert (detail.get("asset_id"), detail.get("update_ids")) == (asset_id, [newer]), f"the asset and the rows the page had not seen: {detail}"
            assert {first, newer} <= await _row_ids(asset_id), "nothing deleted: the row seen and the newer one are still there"
            await _assert_deleted_now(client, asset_id, [first, newer], seen_after=_just_after(as_of))
        finally:
            await _delete_assets(client, [asset_id])


@pytest.mark.asyncio
@pytest.mark.parametrize("refusal", [pytest.param("not_found", id="second-not-found"), pytest.param("newer", id="second-newer")])
async def test_one_refused_item_deletes_nothing_from_the_others(test_server, refusal):
    async with httpx.AsyncClient() as client:
        await _login(client)
        kept_id = await _create(client, "ATOMIC_KEPT")
        refused_id = await _create(client, "ATOMIC_REFUSED")
        try:
            _, kept_row = await _seed_ter(kept_id)
            refused_row, _ = await _seed_ter(refused_id)
            as_of = await _as_of(client, kept_id)
            if refusal == "newer":
                bad = await _seed(refused_id, "ter", "0.0025", SOURCE, D("2026-05-04"), created_at=_just_after(as_of))
                await _assert_seeded(refused_id, [bad])
                second = {"asset_id": refused_id, "update_ids": [refused_row, bad], "as_of": as_of}
                status, code = 409, PROFILE_UPDATES_NEWER
            else:
                second = {"asset_id": refused_id, "update_ids": [refused_row, kept_row], "as_of": as_of}
                status, code = 404, PROFILE_UPDATES_NOT_FOUND
            rows_before = await _row_ids(kept_id), await _row_ids(refused_id)

            resp = await _forget(client, [{"asset_id": kept_id, "update_ids": [kept_row], "as_of": as_of}, second])

            detail = _error(resp, status, code)
            assert detail.get("asset_id") == refused_id, f"the refused item named: {detail}"
            assert (await _row_ids(kept_id), await _row_ids(refused_id)) == rows_before, "all or nothing over the request: the first item's row is still there"
            await _assert_deleted_now(client, kept_id, [kept_row])
        finally:
            await _delete_assets(client, [kept_id, refused_id])


@pytest.mark.asyncio
async def test_forget_without_as_of_is_refused(test_server):
    async with httpx.AsyncClient() as client:
        await _login(client)
        asset_id = await _create(client, "NO_AS_OF")
        try:
            first, _ = await _seed_ter(asset_id)
            # Barrier: the route exists and takes this body with as_of (a missing route answers 404/405, never this 200)
            other = await _seed(asset_id, "ter", "0.0025", SOURCE, D("2026-05-04"))
            ok = await _forget(client, [{"asset_id": asset_id, "update_ids": [other], "as_of": await _as_of(client, asset_id)}])
            assert ok.status_code == 200, f"barrier, DELETE /assets/profile with as_of: {ok.status_code} {ok.text}"

            resp = await _forget(client, [{"asset_id": asset_id, "update_ids": [first]}])

            assert resp.status_code == 422, f"as_of is required: {resp.status_code} {resp.text}"
            assert first in await _row_ids(asset_id), "nothing deleted"
        finally:
            await _delete_assets(client, [asset_id])


# =============================================================================
# D1d: «adesso» non aggiornato
# =============================================================================


@pytest.mark.asyncio
async def test_the_last_step_of_a_volatile_voice_says_when_it_was_confirmed_and_whether_it_is_stale(test_server):
    """Rows with no enricher bound: the confirmation is the «now» row's own day. A gross yield read 100 days ago, then
    40 days ago, is stale; a duration written by hand 5 days ago is not; a TER carries no signal. The signal sits on the
    last step when it holds «now», whatever day the range ends on: the browser's yesterday too. A range that ends before
    «now» was read carries none. Days from the test's UTC today; the server's (the scheduler's zone) may differ by one
    day, and the answer stays the same."""
    today = datetime.now(UTC).date()
    async with httpx.AsyncClient() as client:
        user_id = await _login(client)
        asset_id = await _create(client, "STALE")
        try:
            ids = [
                await _seed(asset_id, "yield_gross", "0.0352", SOURCE, today - timedelta(days=100)),
                await _seed(asset_id, "yield_gross", "0.0361", SOURCE, today - timedelta(days=40)),
                # By hand: the day it was written counts (PF-M1), so the seed says it was written the day it is true from
                await _seed(asset_id, "modified_duration", "1.8", USER, today - timedelta(days=5), user_id=user_id, created_at=datetime.combine(today - timedelta(days=5), datetime.min.time(), tzinfo=UTC) + timedelta(hours=12)),
                await _seed(asset_id, "ter", TER_A, SOURCE, today - timedelta(days=400)),
            ]
            await _assert_seeded(asset_id, ids)

            yesterday = await _query_one(client, _ask(asset_id, _span(today - timedelta(days=120), today - timedelta(days=1))))
            before = await _query_one(client, _ask(asset_id, _span(today - timedelta(days=120), today - timedelta(days=60))))

            signal = {key: (voice[-1].get("confirmed_on"), voice[-1].get("stale")) for key, voice in yesterday["voices"].items()}
            assert signal == {
                "yield_gross": ((today - timedelta(days=40)).isoformat(), True),
                "modified_duration": ((today - timedelta(days=5)).isoformat(), False),
                "ter": (None, None),
            }, yesterday
            assert all(point.get("confirmed_on") is None and point.get("stale") is None for point in yesterday["voices"]["yield_gross"][:-1]), "only the last step"
            assert {key: (voice[-1].get("confirmed_on"), voice[-1].get("stale")) for key, voice in before["voices"].items()} == {
                "yield_gross": (None, None),
                "ter": (None, None),
            }, f"a range that ends before «now» was read carries no signal: {before}"
        finally:
            await _delete_assets(client, [asset_id])


# =============================================================================
# PF-M1: PATCH /assets/profile («Correggi»)
# =============================================================================

PROFILE_SINCE_INVALID = "PROFILE_SINCE_INVALID"
PROFILE_VALUE_INVALID = "PROFILE_VALUE_INVALID"


async def _correct(client: httpx.AsyncClient, items: list[dict[str, Any]]) -> httpx.Response:
    return await client.request("PATCH", PROFILE, json=items, timeout=TIMEOUT)


async def _hand_ter(client: httpx.AsyncClient, user_id: int, tag: str) -> tuple[int, int, int, str]:
    """An asset with TER 0.22 % read by a source (03/03), 0.20 % written by hand (10/03, ``user_id``), 0.19 % read (01/04):
    the asset, the hand row, the last source row, and a fresh ``as_of``."""
    asset_id = await _create(client, tag)
    first = await _seed(asset_id, "ter", TER_A, SOURCE, TER_A_DAY)
    hand = await _seed(asset_id, "ter", "0.002", USER, D("2026-03-10"), user_id=user_id)
    last = await _seed(asset_id, "ter", TER_B, SOURCE, TER_B_DAY)
    await _assert_seeded(asset_id, [first, hand, last])
    return asset_id, hand, last, await _as_of(client, asset_id)


@pytest.mark.asyncio
async def test_correct_the_value_of_a_row_by_hand_keeps_its_id_and_its_day(test_server):
    print_section("PF-M1: PATCH /assets/profile, the value")
    async with httpx.AsyncClient() as client:
        user_id = await _login(client)
        asset_id = None
        try:
            asset_id, hand, last, as_of = await _hand_ter(client, user_id, "CORRECT_VALUE")

            resp = await _correct(client, [{"asset_id": asset_id, "update_id": hand, "value": "0.0017", "as_of": as_of}])

            assert resp.status_code == 200, f"PATCH /assets/profile: {resp.status_code} {resp.text}"
            body = resp.json()
            assert [(result["asset_id"], result["update_id"], result["row_id"], result["read_on"], result["source"]) for result in body["results"]] == [(asset_id, hand, hand, "2026-03-10", USER)], body
            result = await _query_one(client, _ask(asset_id, keys=["ter"]))
            assert [(step["date"], step["value"], step["source"]) for step in result["voices"]["ter"]] == [
                (TER_A_DAY.isoformat(), _stored("ter", TER_A), SOURCE),
                ("2026-03-10", _stored("ter", "0.0017"), USER),
                (TER_B_DAY.isoformat(), _stored("ter", TER_B), SOURCE),
            ], result
            assert (await _row_ids(asset_id)) >= {hand, last}
        finally:
            await _delete_assets(client, [asset_id] if asset_id else [])


@pytest.mark.asyncio
async def test_correct_the_day_of_a_row_by_hand_writes_it_again_on_its_new_day(test_server):
    async with httpx.AsyncClient() as client:
        user_id = await _login(client)
        asset_id = None
        try:
            asset_id, hand, last, as_of = await _hand_ter(client, user_id, "CORRECT_DAY")

            resp = await _correct(client, [{"asset_id": asset_id, "update_id": hand, "since": TER_B_DAY.isoformat(), "as_of": as_of}])

            assert resp.status_code == 200, f"PATCH /assets/profile: {resp.status_code} {resp.text}"
            result = resp.json()["results"][0]
            assert (result["read_on"], result["source"]) == (TER_B_DAY.isoformat(), USER) and result["row_id"] != last, result
            steps = (await _query_one(client, _ask(asset_id, keys=["ter"])))["voices"]["ter"]
            assert [(step["date"], step["value"], step["source"], step["update_id"]) for step in steps][-1] == (TER_B_DAY.isoformat(), _stored("ter", "0.002"), USER, result["row_id"]), "on the day of the source's row the hand row holds"
        finally:
            await _delete_assets(client, [asset_id] if asset_id else [])


@pytest.mark.asyncio
async def test_correct_a_row_of_a_source_leaves_it_and_writes_a_row_by_hand_the_same_day(test_server):
    async with httpx.AsyncClient() as client:
        user_id = await _login(client)
        asset_id = None
        try:
            asset_id, _, last, as_of = await _hand_ter(client, user_id, "CORRECT_SOURCE")

            resp = await _correct(client, [{"asset_id": asset_id, "update_id": last, "value": "0.0018", "as_of": as_of}])

            assert resp.status_code == 200, f"PATCH /assets/profile: {resp.status_code} {resp.text}"
            result = resp.json()["results"][0]
            assert (result["read_on"], result["source"]) == (TER_B_DAY.isoformat(), USER) and result["row_id"] != last, result
            assert last in await _row_ids(asset_id), "the source's row is still there"
        finally:
            await _delete_assets(client, [asset_id] if asset_id else [])


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("refusal", "status", "code"),
    [
        pytest.param("not_found", 404, PROFILE_UPDATES_NOT_FOUND, id="a-row-of-another-asset"),
        pytest.param("newer", 409, PROFILE_UPDATES_NEWER, id="a-row-written-after-as-of"),
        pytest.param("future", 422, PROFILE_SINCE_INVALID, id="a-day-in-the-future"),
        pytest.param("value", 422, PROFILE_VALUE_INVALID, id="a-value-the-voice-refuses"),
    ],
)
async def test_one_refused_correction_changes_nothing_in_the_request(test_server, refusal, status, code):
    async with httpx.AsyncClient() as client:
        user_id = await _login(client)
        asset_id = other_id = None
        try:
            asset_id, hand, _, as_of = await _hand_ter(client, user_id, "CORRECT_ATOMIC")
            other_id, other_hand, _, _ = await _hand_ter(client, user_id, "CORRECT_ATOMIC_OTHER")
            second: dict[str, Any] = {"asset_id": other_id, "update_id": other_hand, "value": "0.0016", "as_of": await _as_of(client, other_id)}
            if refusal == "not_found":
                second["update_id"] = hand
            elif refusal == "newer":
                await _seed(other_id, "ter", "0.0025", USER, D("2026-05-04"), user_id=user_id, created_at=_just_after(second["as_of"]))
                await _assert_seeded(other_id, [other_hand])
                second["update_id"] = max(await _row_ids(other_id))
            elif refusal == "future":
                second["since"] = (datetime.now(UTC).date() + timedelta(days=3)).isoformat()
            else:
                second["value"] = {"not": "a TER"}
            rows_before = await _row_ids(asset_id), await _row_ids(other_id)

            resp = await _correct(client, [{"asset_id": asset_id, "update_id": hand, "value": "0.0017", "as_of": as_of}, second])

            detail = _error(resp, status, code)
            assert detail.get("asset_id") == other_id, f"the refused item named: {detail}"
            assert (await _row_ids(asset_id), await _row_ids(other_id)) == rows_before, "all or nothing over the request"
            steps = (await _query_one(client, _ask(asset_id, keys=["ter"])))["voices"]["ter"]
            assert _stored("ter", "0.0017") not in [step["value"] for step in steps], "the first item's correction is not applied either"
        finally:
            await _delete_assets(client, [asset for asset in (asset_id, other_id) if asset])


@pytest.mark.asyncio
async def test_correct_without_as_of_or_over_the_bulk_limit_is_refused(test_server):
    async with httpx.AsyncClient() as client:
        user_id = await _login(client)
        asset_id = None
        try:
            asset_id, hand, _, as_of = await _hand_ter(client, user_id, "CORRECT_422")

            without = await _correct(client, [{"asset_id": asset_id, "update_id": hand, "value": "0.0017"}])
            many = await _correct(client, [{"asset_id": asset_id, "update_id": hand, "value": "0.0017", "as_of": as_of}] * (MAX_BULK_WRITE_ITEMS + 1))

            assert without.status_code == 422, f"as_of is required: {without.status_code} {without.text}"
            assert many.status_code == 422, f"over the limit: {many.status_code} {many.text}"
            assert (await _query_one(client, _ask(asset_id, keys=["ter"])))["voices"]["ter"][1]["value"] == _stored("ter", "0.002")
        finally:
            await _delete_assets(client, [asset_id] if asset_id else [])


@pytest.mark.asyncio
async def test_a_correction_of_the_past_is_the_first_change_of_the_panel(test_server):
    """PF-D5: «Ultime variazioni» in writing order: a row dated 10/03 and written now comes before the readings of 01/04;
    «Storia del dato» of the same voice in validity order: it stands under them, on its day."""
    async with httpx.AsyncClient() as client:
        user_id = await _login(client)
        asset_id = None
        try:
            asset_id, hand, last, as_of = await _hand_ter(client, user_id, "CORRECT_ORDER")
            resp = await _correct(client, [{"asset_id": asset_id, "update_id": hand, "value": "0.0017", "as_of": as_of}])
            assert resp.status_code == 200, f"PATCH /assets/profile: {resp.status_code} {resp.text}"

            page = (await _query_one(client, _ask(asset_id, changes={})))["changes"]
            history = (await _query_one(client, _ask(asset_id, changes={"key": "ter"})))["changes"]

            assert [change["id"] for change in page["items"]][0] == hand, f"the correction, written last, comes first: {_changes(page)}"
            assert page["items"][0]["previous"] == _stored("ter", TER_A), "the value before it is the one in force before its day"
            assert [(change["read_on"], change["value"]) for change in history["items"]] == [
                (TER_B_DAY.isoformat(), _stored("ter", TER_B)),
                ("2026-03-10", _stored("ter", "0.0017")),
                (TER_A_DAY.isoformat(), _stored("ter", TER_A)),
            ], f"by the day each value is true from: {_changes(history)}"
            assert [change["id"] for change in history["items"]][:2] == [last, hand]
        finally:
            await _delete_assets(client, [asset_id] if asset_id else [])
