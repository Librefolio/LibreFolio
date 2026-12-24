"""The small Rebalancer cases (specifica-REB §11) as wire requests: T1, T2, T4, T5, T6 for ``plan_rebalancing``, the Tool and its API.

Not collected by pytest (leading underscore). The same conventions as ``_reb_small_cases.py``, which builds them as exact
scenarios: valuation currency EUR, one Broker ``broker-x``, Assets priced 1 EUR a unit (T6: 4 000), purchases by amount in
steps of ``amount_step`` EUR (T6: whole units), a fixed fee of 5 EUR an order. «Invest only» (T2: «Invest and sell»), the
fidelity «Balanced» unless a case says otherwise. Lot B3 of project 67 brings them in.
"""

from __future__ import annotations

from copy import deepcopy
from decimal import Decimal
from typing import Any

JsonObject = dict[str, Any]
BROKER = "broker-x"
PROVENANCE = "prov-reb-small"
_AT = "2026-11-13T20:00:00Z"
BALANCED = {"kind": "level", "level": "balanced"}
FAITHFUL = {"kind": "level", "level": "faithful"}


def _money(amount: str) -> JsonObject:
    return {"amount": amount, "currency": "EUR"}


def request(
    name: str,
    *,
    holdings: dict[str, str],
    cash: str | None,
    weights: dict[str, str],
    prices: dict[str, str] | None = None,
    whole_units: frozenset[str] = frozenset(),
    amount_step: str = "1",
    fidelity: JsonObject | None = None,
) -> JsonObject:
    """A Rebalancer «Invest only» request on one Broker. ``cash`` is the selected cash of the Broker's EUR cell; ``None``
    omits the cash row altogether (no cash at all, which «Invest only» refuses)."""
    price_by_asset = dict.fromkeys(weights, "1") | (prices or {})
    capabilities = [{"kind": "monetary_amount", "capability_id": "cap-eur-amount", "order_amount_step": _money(amount_step)}]
    if whole_units:
        capabilities.append({"kind": "whole_quantity", "capability_id": "cap-eur-units", "quantity_unit": "asset_unit", "quantity_step": "1"})
    fees = [{"fee_schedule_id": f"fee-{capability['capability_id']}", "capability_id": capability["capability_id"], "side": "buy", "fixed_fee": _money("5"), "rate": "0"} for capability in capabilities]
    return {
        "operation": "plan",
        "snapshot": {"snapshot_id": f"snapshot-reb-small-{name}", "draft_revision": 1, "captured_at": _AT},
        "as_of": "2026-11-13",
        "valuation_currency": "EUR",
        "provenance": [{"kind": "manual", "provenance_id": PROVENANCE, "label": "Rebalancer small cases", "entered_at": _AT}],
        "assets": [
            {
                "asset_id": asset_id,
                "identity": {"kind": "manual_asset", "name": f"Asset {asset_id}", "ticker": None, "asset_class": "etf"},
                "quote": {"amount": price_by_asset[asset_id], "currency": "EUR", "quote_base_quantity": "1", "provenance_id": PROVENANCE},
                "exposures": [{"dimension": "asset_type", "provenance_id": PROVENANCE, "category_ids": ["equity"], "weights": ["1"]}],
            }
            for asset_id in weights
        ],
        "exposure_labels": [{"dimension": "asset_type", "category_id": "equity", "label": "Equity"}],
        "brokers": [{"broker_id": BROKER, "identity": {"kind": "manual_broker", "name": "Broker X"}, "provenance_id": PROVENANCE, "capabilities": capabilities, "fee_schedules": fees, "conversion_mode": "manual"}],
        "holdings": [
            {"holding_id": f"holding-{asset_id}", "asset_id": asset_id, "broker_id": BROKER, "custody_quantity": quantity, "economic_share": "1", "planning_quantity": quantity, "quantity_unit": "asset_unit", "provenance_id": PROVENANCE} for asset_id, quantity in holdings.items() if quantity != "0"
        ],
        "existing_cash": [] if cash is None else [{"cash_id": "cash-x-eur", "broker_id": BROKER, "available": _money(cash), "selected": _money(cash), "provenance_id": PROVENANCE}],
        "order_routes": [
            {
                "route_id": f"route-buy-{asset_id}",
                "asset_id": asset_id,
                "broker_id": BROKER,
                "capability_id": "cap-eur-units" if asset_id in whole_units else "cap-eur-amount",
                "side": "buy",
                "fee_schedule_id": "fee-cap-eur-units" if asset_id in whole_units else "fee-cap-eur-amount",
                "provenance_id": PROVENANCE,
            }
            for asset_id in weights
        ],
        "target_weights": [{"kind": "asset", "asset_id": asset_id, "weight": weight, "minimum": None, "maximum": None} for asset_id, weight in weights.items()],
        "policy": "invest_only",
        "target_fidelity": fidelity or BALANCED,
    }


def buy_route(asset_id: str) -> str:
    return f"route-buy-{asset_id}"


def sell_route(asset_id: str) -> str:
    return f"route-sell-{asset_id}"


def selling(payload: JsonObject, *, assets: tuple[str, ...], costs: dict[str, str] | None = None, tax_rate: str = "0", tax_regime: str = "declarative") -> JsonObject:
    """``payload`` as «Invest and sell»: a sale route for each of ``assets``, the way its purchase goes and with the same fee; one
    rate for all of them and no basket; a cost of 1 EUR a unit unless ``costs`` says otherwise."""
    payload = deepcopy(payload)
    (broker,) = payload["brokers"]
    broker["fee_schedules"] += [{**fee, "fee_schedule_id": f"{fee['fee_schedule_id']}-sell", "side": "sell"} for fee in broker["fee_schedules"]]
    bought = {route["asset_id"]: route for route in payload["order_routes"]}
    payload["order_routes"] += [{**bought[asset_id], "route_id": sell_route(asset_id), "side": "sell", "fee_schedule_id": f"{bought[asset_id]['fee_schedule_id']}-sell"} for asset_id in assets]
    payload["policy"] = "invest_and_sell"
    payload["tax"] = {
        "assets": [{"asset_id": asset_id, "gain_basket_id": None, "loss_basket_id": None, "tax_rate": tax_rate, "provenance_id": PROVENANCE} for asset_id in assets],
        "brokers": [{"broker_id": BROKER, "tax_regime": tax_regime, "provenance_id": PROVENANCE}],
        "cost_bases": [{"holding_id": f"holding-{asset_id}", "average_unit_cost": _money((costs or {}).get(asset_id, "1")), "provenance_id": PROVENANCE} for asset_id in assets],
    }
    return payload


def t2(**fields) -> JsonObject:
    """T2: A 5 600, B 4 400, no cash; the best plan sells 605 of A and buys 595 of B. ``fields`` go to ``selling``."""
    return selling(request("t2", holdings={"asset-a": "5600", "asset-b": "4400"}, cash=None, weights={"asset-a": "0.5", "asset-b": "0.5"}), assets=("asset-a", "asset-b"), **fields)


def t1(**fields) -> JsonObject:
    """T1: A 5 040, B 4 960, a cash row selected at zero (with no cash row at all «Invest only» answers
    ``allocation.no_selected_funding``); the best plan is no operation."""
    return request("t1", holdings={"asset-a": "5040", "asset-b": "4960"}, cash=fields.pop("cash", "0"), weights={"asset-a": "0.5", "asset-b": "0.5"}, **fields)


def t4(**fields) -> JsonObject:
    """T4: A 5 000, B 4 800, cash 200; the best plan buys 195 of B (5 EUR of fee)."""
    return request("t4", holdings={"asset-a": "5000", "asset-b": "4800"}, cash="200", weights={"asset-a": "0.5", "asset-b": "0.5"}, **fields)


def t5(**fields) -> JsonObject:
    """T5: A 5 000, B 4 900, cash 100; at «Balanced» the best plan is no operation."""
    return request("t5", holdings={"asset-a": "5000", "asset-b": "4900"}, cash="100", weights={"asset-a": "0.5", "asset-b": "0.5"}, **fields)


def t6(**fields) -> JsonObject:
    """T6: one Asset at 4 000 EUR a unit, one unit held, cash 6 000, «Faithful» (``λ = 4``); the best plan buys one unit."""
    return request("t6", holdings={"asset-a": "1"}, cash="6000", weights={"asset-a": "1"}, prices={"asset-a": "4000"}, whole_units=frozenset({"asset-a"}), **({"fidelity": FAITHFUL} | fields))


def y_top_up(*, two_cells: bool = False) -> JsonObject:
    """Lot ZB-b of project 67, the consultant's case Y: 29.99 EUR in cash and a cash maximum of 0 EUR (spend everything);
    two Assets in whole units at 9.995 EUR, each order with its 5 EUR fee. One unit of each costs 29.99 EUR exact and posts
    30.00 EUR: the prudent model refuses it, the wide model holds it, and the replay asks a top-up of 0.01 EUR.

    ``two_cells`` adds a second Broker, ``broker-two``, with 50 EUR held between 50 and 50: a transfer of a cent would
    break its band, so the prudent model stays infeasible, and the portfolio keeps cash after the plan."""
    payload = request("y", holdings={"asset-b": "48", "asset-c": "48"}, cash="29.99", weights={"asset-b": "0.5", "asset-c": "0.5"}, prices={"asset-b": "9.995", "asset-c": "9.995"}, whole_units=frozenset({"asset-b", "asset-c"}))
    zero = {"kind": "amount", "amount": _money("0")}
    payload["target_weights"].append({"kind": "cash", "broker_id": BROKER, "currency": "EUR", "weight": "0", "minimum": None, "maximum": zero})
    if two_cells:
        second = deepcopy(payload["brokers"][0])
        second["broker_id"] = "broker-two"
        second["identity"] = {"kind": "manual_broker", "name": "Broker two"}
        payload["brokers"].append(second)
        payload["existing_cash"].append({"cash_id": "cash-two-eur", "broker_id": "broker-two", "available": _money("50"), "selected": _money("50"), "provenance_id": PROVENANCE})
        fifty = {"kind": "amount", "amount": _money("50")}
        payload["target_weights"].append({"kind": "cash", "broker_id": "broker-two", "currency": "EUR", "weight": "0", "minimum": fifty, "maximum": fifty})
    return payload


def grid(n_assets: int, n_brokers: int, *, sells: bool = False) -> JsonObject:
    """A Rebalancer request of any size, for what depends on the size alone: ``n_assets`` Assets of equal weight, every second
    one quoted and bought in USD, each bought at every one of ``n_brokers`` Brokers and held at one (Asset ``i`` at Broker
    ``i mod n_brokers``); 1 000 EUR of cash at each Broker. ``sells`` makes it «Invest and sell», each Asset sold where it is held."""
    assets = [f"asset-{index:03d}" for index in range(n_assets)]
    weights = dict.fromkeys(assets, round(Decimal(1) / n_assets, 6))
    weights[assets[0]] += 1 - sum(weights.values())  # the first absorbs the rounding, so they total one
    payload = request(f"grid-{n_assets}x{n_brokers}", holdings={asset: str(20 + index) for index, asset in enumerate(assets)}, cash="1000", weights={asset: str(weight) for asset, weight in weights.items()})
    payload["fx_rates"] = {"EUR/USD": "1.085"}
    (broker,) = payload["brokers"]
    broker["capabilities"].append({"kind": "monetary_amount", "capability_id": "cap-usd-amount", "order_amount_step": {"amount": "1", "currency": "USD"}})
    broker["fee_schedules"].append({"fee_schedule_id": "fee-cap-usd-amount", "capability_id": "cap-usd-amount", "side": "buy", "fixed_fee": {"amount": "5", "currency": "USD"}, "rate": "0"})
    for asset, route in list(zip(payload["assets"], payload["order_routes"], strict=True))[1::2]:
        asset["quote"]["currency"] = "USD"
        route.update(capability_id="cap-usd-amount", fee_schedule_id="fee-cap-usd-amount")
    if sells:
        payload = selling(payload, assets=tuple(assets))

    broker_ids = [f"broker-{index}" for index in range(n_brokers)]
    held_at = {asset: broker_ids[index % n_brokers] for index, asset in enumerate(assets)}

    def at_every_broker(rows: list[JsonObject]) -> list[JsonObject]:
        return [{**deepcopy(row), "broker_id": broker_id} for broker_id in broker_ids for row in rows]

    payload["brokers"] = at_every_broker(payload["brokers"])
    payload["existing_cash"] = [{**row, "cash_id": f"cash-{row['broker_id']}"} for row in at_every_broker(payload["existing_cash"])]
    payload["order_routes"] = [{**row, "route_id": f"{row['route_id']}-{row['broker_id']}"} for row in at_every_broker(payload["order_routes"]) if row["side"] == "buy" or row["broker_id"] == held_at[row["asset_id"]]]
    for holding in payload["holdings"]:
        holding["broker_id"] = held_at[holding["asset_id"]]
    if sells:
        payload["tax"]["brokers"] = at_every_broker(payload["tax"]["brokers"])
    return payload


HELD_BROKER = "broker-held"


def with_positions_only_broker(payload: JsonObject, *, asset_id: str = "asset-a", quantity: str = "1000") -> JsonObject:
    """``payload`` plus a «positions only» Broker (Q-F3a-5b of project 67): it holds ``quantity`` of ``asset_id`` and has no
    order mode, no fee, no cash and no route — what the planner sends for a Broker outside the scenario that holds a position.
    """
    payload = {**payload}
    payload["brokers"] = [*payload["brokers"], {"broker_id": HELD_BROKER, "identity": {"kind": "domain_broker", "source_broker_id": "9", "name": "Held Broker", "active": True}, "provenance_id": PROVENANCE, "conversion_mode": "manual"}]
    payload["holdings"] = [
        *payload["holdings"],
        {"holding_id": f"holding-held-{asset_id}", "asset_id": asset_id, "broker_id": HELD_BROKER, "custody_quantity": quantity, "economic_share": "1", "planning_quantity": quantity, "quantity_unit": "asset_unit", "provenance_id": PROVENANCE},
    ]
    return payload
