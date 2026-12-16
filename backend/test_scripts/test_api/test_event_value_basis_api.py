"""
Test Suite: the value basis of a new event — ``POST /api/v1/transactions/event-value-basis`` and the two fields of
``GET /transactions/event-reconciliation`` (PF-E1, PF-D49, PF-D50)

The value proposed for the event created from a dividend or an interest is ``income / held quantity * quote base``. The
backend sends the two numbers, the interface divides:

- ``held_quantity``: the quantity held AT THAT BROKER at the START of the day (PF-D50): a purchase of the same day is not
  held yet, a sale of the same day still is. The whole quantity, no owner's share.
- ``quote_base_quantity``: the units a quote of the asset is for; 1 when the asset has none.

Two doors: ``POST /transactions/event-value-basis`` for the form (a list of (broker, asset, day) asked before the
transaction exists; only brokers the caller can at least view are answered) and, on each row of
``GET /transactions/event-reconciliation``, the same two numbers for the row's own broker, asset and day.

Isolation: every test registers its own users and creates its own brokers and assets under unique names.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

import pytest
import pytest_asyncio

from backend.test_scripts.test_api.test_event_reconciliation_api import (
    API_BASE,
    TIMEOUT,
    _Actor,
    _asset,
    _broker,
    _commit,
    _set_role,
    _World,
    test_server,  # noqa: F401 — the module's fixture, the server this suite runs against
)
from backend.test_scripts.test_utils import print_section, print_success

BASIS = f"{API_BASE}/transactions/event-value-basis"
RECONCILIATION = f"{API_BASE}/transactions/event-reconciliation"
D1, D2, D3, D4 = date(2026, 3, 2), date(2026, 3, 9), date(2026, 3, 16), date(2026, 3, 23)


@pytest_asyncio.fixture
async def world(test_server):  # noqa: F811
    w = _World()
    yield w
    problems = await w.drop()
    assert not problems, problems


async def _set_quote_base(actor: _Actor, asset_id: int, base: int) -> None:
    resp = await actor.client.patch(f"{API_BASE}/assets", json=[{"asset_id": asset_id, "quote_base_quantity": base}], timeout=TIMEOUT)
    assert resp.status_code == 200, resp.text


def _trade(broker_id: int, asset_id: int, kind: str, day: date, quantity: str) -> dict[str, Any]:
    """A BUY (positive quantity, cash out) or SELL (negative quantity, cash in) of ``quantity`` units, in USD."""
    sign = -1 if kind == "BUY" else 1
    return {"broker_id": broker_id, "asset_id": asset_id, "type": kind, "date": day.isoformat(), "quantity": quantity, "cash": {"code": "USD", "amount": str(sign * 10)}}


def _income(broker_id: int, asset_id: int, day: date, kind: str = "DIVIDEND") -> dict[str, Any]:
    return {"broker_id": broker_id, "asset_id": asset_id, "type": kind, "date": day.isoformat(), "cash": {"code": "USD", "amount": "5"}}


async def _basis(actor: _Actor, items: list[tuple[int, int, date]]) -> list[dict[str, Any]]:
    resp = await actor.client.post(BASIS, json=[{"broker_id": b, "asset_id": a, "date": d.isoformat()} for b, a, d in items], timeout=TIMEOUT)
    assert resp.status_code == 200, f"POST /transactions/event-value-basis answered {resp.status_code}: {resp.text}"
    return resp.json()


def _held(answer: list[dict[str, Any]], broker_id: int, asset_id: int, day: date) -> Decimal:
    (item,) = [i for i in answer if (i["broker_id"], i["asset_id"], i["date"]) == (broker_id, asset_id, day.isoformat())]
    return Decimal(str(item["held_quantity"]))


@pytest.mark.asyncio
async def test_the_quantity_is_the_one_at_the_start_of_the_day(world):
    """Bought 10 on D1, 4 more on D2, sold 6 on D3 and bought 5 on D3: at the start of each day the quantity is that of the days
    before, never of the day itself; a day before the first purchase holds nothing."""
    print_section("Value basis: the start of the day")
    user = await world.actor()
    asset_id = await _asset(world, user)
    broker_id = await _broker(user)
    await _commit(user, [_trade(broker_id, asset_id, "BUY", D1, "10"), _trade(broker_id, asset_id, "BUY", D2, "4"), _trade(broker_id, asset_id, "SELL", D3, "-6"), _trade(broker_id, asset_id, "BUY", D3, "5")])

    answer = await _basis(user, [(broker_id, asset_id, D1), (broker_id, asset_id, D2), (broker_id, asset_id, D3), (broker_id, asset_id, D4)])

    assert [_held(answer, broker_id, asset_id, d) for d in (D1, D2, D3, D4)] == [Decimal("0"), Decimal("10"), Decimal("14"), Decimal("13")], answer
    assert _held(await _basis(user, [(broker_id, asset_id, date(2026, 1, 1))]), broker_id, asset_id, date(2026, 1, 1)) == Decimal("0")
    print_success("PF-D50: bought on the day is not held yet, sold on the day still is")


@pytest.mark.asyncio
async def test_the_quantity_is_that_of_the_broker_and_of_the_asset(world):
    """Two brokers and two assets: each (broker, asset) is its own position."""
    print_section("Value basis: one broker, one asset")
    user = await world.actor()
    a1, a2 = await _asset(world, user), await _asset(world, user)
    b1, b2 = await _broker(user), await _broker(user)
    await _commit(user, [_trade(b1, a1, "BUY", D1, "10"), _trade(b2, a1, "BUY", D1, "3"), _trade(b1, a2, "BUY", D1, "7")])

    answer = await _basis(user, [(b1, a1, D2), (b2, a1, D2), (b1, a2, D2), (b2, a2, D2)])

    assert [_held(answer, b, a, D2) for b, a in ((b1, a1), (b2, a1), (b1, a2), (b2, a2))] == [Decimal("10"), Decimal("3"), Decimal("7"), Decimal("0")], answer
    print_success("quantity per (broker, asset)")


@pytest.mark.asyncio
async def test_the_quote_base_is_the_assets_and_one_when_it_has_none(world):
    """A bond quoted per 100 answers 100; an asset with no base answers 1."""
    print_section("Value basis: the quote base")
    user = await world.actor()
    bond, share = await _asset(world, user), await _asset(world, user)
    broker_id = await _broker(user)
    await _set_quote_base(user, bond, 100)

    answer = await _basis(user, [(broker_id, bond, D1), (broker_id, share, D1)])

    bases = {item["asset_id"]: item["quote_base_quantity"] for item in answer}
    assert bases == {bond: 100, share: 1}, answer
    assert all(sorted(item) == ["asset_id", "broker_id", "date", "held_quantity", "quote_base_quantity"] for item in answer), answer
    print_success("quote base 100 and 1")


@pytest.mark.asyncio
async def test_only_brokers_the_caller_can_see_are_answered(world):
    """A broker of another user is left out of the answer; a VIEWER sees the broker it was given; an empty request is an empty answer."""
    print_section("Value basis: access")
    owner = await world.actor()
    viewer = await world.actor()
    stranger = await world.actor()
    asset_id = await _asset(world, owner)
    shared, private = await _broker(owner), await _broker(owner)
    await _set_role(owner, shared, {viewer.user_id: "VIEWER"})
    await _commit(owner, [_trade(shared, asset_id, "BUY", D1, "10"), _trade(private, asset_id, "BUY", D1, "2")])

    assert [(i["broker_id"], Decimal(str(i["held_quantity"]))) for i in await _basis(viewer, [(shared, asset_id, D2), (private, asset_id, D2)])] == [(shared, Decimal("10"))]
    assert await _basis(stranger, [(shared, asset_id, D2)]) == []
    assert await _basis(owner, []) == []
    print_success("the answer holds only the brokers the caller can view")


@pytest.mark.asyncio
async def test_the_reconciliation_rows_carry_the_same_two_numbers(world):
    """Each row of the reconciliation list carries the quantity held at its broker at the start of its day and the quote base:
    a dividend the day after the purchase holds it, one on the day of the purchase holds nothing."""
    print_section("Value basis: on the reconciliation rows")
    user = await world.actor()
    asset_id = await _asset(world, user)
    broker_id = await _broker(user)
    await _set_quote_base(user, asset_id, 100)
    await _commit(user, [_trade(broker_id, asset_id, "BUY", D1, "2000")])
    after, same_day = await _commit(user, [_income(broker_id, asset_id, D2), _income(broker_id, asset_id, D1, "INTEREST")])

    resp = await user.client.get(RECONCILIATION, params={"broker_id": broker_id}, timeout=TIMEOUT)
    assert resp.status_code == 200, resp.text
    rows = {item["transaction_id"]: item for item in resp.json()}

    assert (Decimal(str(rows[after]["held_quantity"])), rows[after]["quote_base_quantity"]) == (Decimal("2000"), 100), rows[after]
    assert (Decimal(str(rows[same_day]["held_quantity"])), rows[same_day]["quote_base_quantity"]) == (Decimal("0"), 100), rows[same_day]
    print_success("held_quantity and quote_base_quantity on the rows")
