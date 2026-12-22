"""
The note and the tags of a saved transaction, emptied over HTTP (release 1.5, FM-14).

``POST /transactions/commit`` with ``updates``, then the row read again with ``GET /transactions``: a field sent empty (null,
``[]``) clears the stored value, a field left out keeps it. One row of a linked pair emptied alone is refused and nothing is
written; both rows together go. The rule itself, every way of saying «empty» included, is covered in
``test_services/test_transaction_clear_notes.py``; here is the JSON body as a client sends it, where a null and a missing key
must stay two different things.

RED until FM-14: the null and the empty list were read as a field left out.

Every test creates its own user and brokers, deleted at the end. Assertions are on ids, codes and stored values.
"""

import uuid
from contextlib import asynccontextmanager

import httpx
import pytest

from backend.app.config import get_settings
from backend.test_scripts.test_server_helper import _TestingServerManager

settings = get_settings()
API_BASE = f"http://localhost:{settings.TEST_PORT}/api/v1"
TIMEOUT = 30
DAY = "2026-01-15"
NEXT_DAY = "2026-01-16"
NOTE = "a saved note"
TAGS = ["alpha", "beta"]
EMPTY = {"description": None, "tags": []}


@pytest.fixture(scope="module")
def test_server():
    with _TestingServerManager() as server_manager:
        if not server_manager.start_server():
            pytest.fail("Failed to start test server")
        yield server_manager


@asynccontextmanager
async def _owner_of_two_brokers():
    """A signed-in new user with two brokers of its own: ``(client, first broker, second broker)``; both brokers go at the end."""
    async with httpx.AsyncClient() as client:
        username, password = f"txcn_{uuid.uuid4().hex[:12]}", "TestPass123!"
        registered = await client.post(f"{API_BASE}/auth/register", json={"username": username, "email": f"{username}@test.com", "password": password}, timeout=TIMEOUT)
        assert registered.status_code == 201, registered.text
        login = await client.post(f"{API_BASE}/auth/login", json={"username": username, "password": password}, timeout=TIMEOUT)
        assert login.status_code == 200, login.text
        client.cookies.set("session", login.cookies["session"])

        created = await client.post(f"{API_BASE}/brokers", json=[{"name": f"{username} {side}", "allow_cash_overdraft": True} for side in ("a", "b")], timeout=TIMEOUT)
        assert created.status_code == 200, created.text
        broker_ids = [result["broker_id"] for result in created.json()["results"]]
        try:
            yield client, *broker_ids
        finally:
            await client.delete(f"{API_BASE}/brokers", params={"ids": broker_ids, "force": True}, timeout=TIMEOUT)


async def _commit(client: httpx.AsyncClient, **batch) -> dict:
    response = await client.post(f"{API_BASE}/transactions/commit", json=batch, timeout=TIMEOUT)
    assert response.status_code == 200, response.text
    return response.json()


async def _create(client: httpx.AsyncClient, *creates: dict) -> list[int]:
    body = await _commit(client, creates=[{"date": DAY, "quantity": "0", "description": NOTE, "tags": TAGS, **item} for item in creates])
    assert body["committed"] is True, body["issues"]
    return [result["ids"][0] for result in sorted(body["results"], key=lambda result: result["index"])]


async def _stored(client: httpx.AsyncClient, *ids: int) -> dict[int, tuple]:
    """``{id: (description, tags, date)}``, read again; no tags is None, whichever way the answer says it."""
    response = await client.get(f"{API_BASE}/transactions", params={"ids": list(ids)}, timeout=TIMEOUT)
    assert response.status_code == 200, response.text
    return {row["id"]: (row["description"], row["tags"] or None, row["date"]) for row in response.json()}


@pytest.mark.asyncio
async def test_a_null_and_an_empty_list_clear_a_missing_key_does_not(test_server):
    async with _owner_of_two_brokers() as (client, broker_id, _other):
        (tx_id,) = await _create(client, {"broker_id": broker_id, "type": "DEPOSIT", "cash": {"code": "EUR", "amount": "10"}})

        moved = await _commit(client, updates=[{"id": tx_id, "date": NEXT_DAY}])
        assert moved["committed"] is True, moved["issues"]
        assert await _stored(client, tx_id) == {tx_id: (NOTE, TAGS, NEXT_DAY)}

        cleared = await _commit(client, updates=[{"id": tx_id, **EMPTY}])
        assert cleared["committed"] is True, cleared["issues"]
        assert await _stored(client, tx_id) == {tx_id: (None, None, NEXT_DAY)}


@pytest.mark.asyncio
async def test_a_pair_is_emptied_on_both_rows_or_not_at_all(test_server):
    async with _owner_of_two_brokers() as (client, source_id, dest_id):
        link = str(uuid.uuid4())
        pair = await _create(
            client,
            {"broker_id": source_id, "type": "CASH_TRANSFER", "cash": {"code": "EUR", "amount": "-10"}, "link_uuid": link},
            {"broker_id": dest_id, "type": "CASH_TRANSFER", "cash": {"code": "EUR", "amount": "10"}, "link_uuid": link},
        )

        refused = await _commit(client, updates=[{"id": pair[0], "description": None}])
        assert refused["committed"] is False
        assert [(issue["operation"], issue["index"], issue["code"]) for issue in refused["issues"]] == [("update", 0, "pairDescriptionMismatch")]
        assert await _stored(client, *pair) == dict.fromkeys(pair, (NOTE, TAGS, DAY))

        cleared = await _commit(client, updates=[{"id": tx_id, **EMPTY} for tx_id in pair])
        assert cleared["committed"] is True, cleared["issues"]
        assert await _stored(client, *pair) == dict.fromkeys(pair, (None, None, DAY))
