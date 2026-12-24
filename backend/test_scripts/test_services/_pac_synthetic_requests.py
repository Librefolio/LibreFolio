"""Synthetic PAC planner requests for the solver-robustness tests and probe, and for the FX-conversion cases.

``make``/``V``: a multi-broker grid (EUR ETFs at 20.00, 27.50, 35.00, …; every asset buyable on
every broker, or on exactly one with ``disjoint``). ``realistic_make``: cent prices, uneven
weights, three real-like fee schedules, uneven cash. ``scaled``: every money amount ×10**k.
``fx_conversion_request``: one Broker with no cash, funded by one external contribution in a
single currency, buying one or two Assets quoted in (possibly) other currencies, so the plan
must convert; with ``FX_TRIANGLE`` it spells the cross-rate cases (coherent, incoherent, or
incoherent but covered by the spread).
Every builder returns a fresh wire dict; ``scenario_of`` normalizes it into ``(scenario, view)``.

``make`` and ``realistic_make`` (hence ``scaled``) are rebuilt from the repository's min fixture,
``fx_conversion_request`` from its compact twin, which declares no fee schedule: a conversion is
then the only cost, and every figure of those plans is FX arithmetic alone. A change to either
fixture's shape reaches these requests too. Not a test module (leading underscore): pytest never
collects it, and the runner catalogue does not list it.
"""

from __future__ import annotations

import copy
import json
from decimal import Decimal
from pathlib import Path

from backend.app.schemas.pac_allocator.request import PacPlannerRequest
from backend.app.services.pac_allocator.evaluation.evaluator import build_exact_policy_view
from backend.app.services.pac_allocator.models import ExactPlannerScenario, ExactPolicyView
from backend.app.services.pac_allocator.normalize import normalize_pac_plan

# Resolved from this file, not from the working directory: parents = [test_services, test_scripts].
FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "pac_allocator" / "pac_plan_request.min.2-0-0.json"
# The min fixture's compact twin (every default omitted, no fee schedule): the base of ``fx_conversion_request``.
COMPACT_FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "pac_allocator" / "pac_plan_request.compact.2-0-0.json"


def _equal_weights(n_assets: int) -> list[Decimal]:
    """Equal six-decimal weights that total exactly one.

    The first weight absorbs the rounding remainder: three assets at 0.333333 total 0.999999,
    which the normalizer rejects (``allocation.target_total_not_one``). For 1, 2, 5 and 10
    assets the remainder is zero and nothing changes.
    """
    if n_assets == 10:
        return [Decimal("0.1")] * 10
    weights = [Decimal(f"{1 / n_assets:.6f}")] * n_assets
    weights[0] += Decimal(1) - sum(weights)
    return weights


def make(
    n_assets: int,
    n_brokers: int,
    *,
    disjoint: bool = False,
    fixed: tuple[str, ...] = ("0", "1.00"),
    rate: str = "0.001",
    cash: tuple[str, ...] = ("1500.00", "1500.00"),
    floor: str = "0",
    capamt: str = "10.00",
    step: str = "1",
) -> dict:
    """A grid of ``n_assets`` EUR ETFs and ``n_brokers`` brokers, equal weights, proportional policy.

    ``fixed`` and ``cash`` are per broker; ``rate``, ``floor`` and ``capamt`` (the variable-fee cap)
    are shared. Route priority is the broker's position (1, 2, …); every route is capped at 1000 units.
    """
    base = json.loads(FIXTURE.read_text())
    asset0, broker0, route0 = base["assets"][0], base["brokers"][0], base["order_routes"][0]
    assets, brokers, routes, cashes, weights = [], [], [], [], []
    for i, weight in enumerate(_equal_weights(n_assets)):
        asset = copy.deepcopy(asset0)
        asset["asset_id"] = f"asset-{i:02d}"
        asset["identity"].update(name=f"Synthetic ETF {i:02d}", ticker=f"SYN{i:02d}")
        asset["quote"]["amount"] = f"{20 + 7.5 * i:.2f}"
        assets.append(asset)
        weights.append({"kind": "asset", "asset_id": asset["asset_id"], "weight": str(weight)})
    for j in range(n_brokers):
        broker = copy.deepcopy(broker0)
        broker_id = f"broker-{j:02d}"
        broker["broker_id"] = broker_id
        broker["identity"]["name"] = f"Synthetic Broker {j:02d}"
        capability = broker["capabilities"][0]
        capability["capability_id"] = f"cap-{broker_id}-eur-whole"
        capability["quantity_step"] = step
        if step != "1":
            capability["kind"] = "fractional_quantity"
        fee = broker["fee_schedules"][0]
        fee.update(fee_schedule_id=f"fee-{broker_id}-eur-buy", capability_id=capability["capability_id"], rate=rate)
        fee["fixed_fee"]["amount"] = fixed[j]
        fee["variable_floor"]["amount"] = floor
        fee["variable_cap"]["amount"]["amount"] = capamt
        brokers.append(broker)
        cashes.append({"cash_id": f"cash-{broker_id}-eur", "broker_id": broker_id, "available": {"amount": cash[j], "currency": "EUR"}, "selected": {"amount": cash[j], "currency": "EUR"}, "provenance_id": "prov-manual"})
        for i in range(n_assets):
            if disjoint and i % n_brokers != j:
                continue
            route = copy.deepcopy(route0)
            route.update(route_id=f"route-asset-{i:02d}-{broker_id}-buy", asset_id=f"asset-{i:02d}", broker_id=broker_id, capability_id=capability["capability_id"], fee_schedule_id=fee["fee_schedule_id"], priority=j + 1)
            route["cap"]["quantity"] = "1000"
            routes.append(route)
    base.update(assets=assets, brokers=brokers, existing_cash=cashes, order_routes=routes, target_weights=weights, policy="proportional")
    base["snapshot"]["snapshot_id"] = "snapshot-pac-medium-proportional"
    return base


# The measured grid: ``make(**V[name])``.
V = {
    "5x1": {"n_assets": 5, "n_brokers": 1, "cash": ("1500.00",)},
    "5x1_3000": {"n_assets": 5, "n_brokers": 1, "cash": ("3000.00",)},
    "5x2": {"n_assets": 5, "n_brokers": 2},
    "5x2_samefee": {"n_assets": 5, "n_brokers": 2, "fixed": ("0", "0")},
    "5x2_nofee": {"n_assets": 5, "n_brokers": 2, "fixed": ("0", "0"), "rate": "0", "capamt": "0"},
    "5x2_fixedonly": {"n_assets": 5, "n_brokers": 2, "rate": "0", "capamt": "0"},
    "5x2_ratezero_fixed_both": {"n_assets": 5, "n_brokers": 2, "fixed": ("1.00", "1.00"), "rate": "0", "capamt": "0"},
    "5x2_cash1": {"n_assets": 5, "n_brokers": 2, "cash": ("3000.00", "0")},
    "5x2_disjoint": {"n_assets": 5, "n_brokers": 2, "disjoint": True},
    "10x1": {"n_assets": 10, "n_brokers": 1, "cash": ("1500.00",)},
    "10x2": {"n_assets": 10, "n_brokers": 2},
    "10x2_disjoint": {"n_assets": 10, "n_brokers": 2, "disjoint": True},
    "2x2": {"n_assets": 2, "n_brokers": 2},
    "3x2": {"n_assets": 3, "n_brokers": 2},
    "1x2": {"n_assets": 1, "n_brokers": 2},
}

PRICES = ("112.37", "87.64", "31.29", "245.80", "9.87", "64.12", "5.43", "412.55", "18.96", "53.07", "141.18", "27.35")
RAW_WEIGHTS = (35, 20, 15, 10, 8, 5, 3, 2, 1, 1, 1, 1)
# (fixed, rate, floor, cap) per broker: percentage with floor and cap, flat 0.99, flat 2.00
FEES = (("0", "0.0019", "1.50", "18.00"), ("0.99", "0", "0", "0"), ("2.00", "0", "0", "0"))
CASH = ("1200.00", "800.00", "500.00")


def realistic_make(n_assets: int, n_brokers: int) -> dict:
    """Up to 12 assets at cent prices with uneven weights, on up to 3 brokers with real-like fees and cash.

    Weights are ``RAW_WEIGHTS`` normalized to four decimals, the first absorbing the remainder;
    every asset is buyable on every broker, with the broker's position as route priority.
    """
    base = json.loads(FIXTURE.read_text())
    asset0, broker0, route0 = base["assets"][0], base["brokers"][0], base["order_routes"][0]
    raw = RAW_WEIGHTS[:n_assets]
    total = sum(raw)
    shares = [(Decimal(x) / total).quantize(Decimal("0.0001")) for x in raw]
    shares[0] += Decimal(1) - sum(shares)
    assets, brokers, routes, cashes, weights = [], [], [], [], []
    for i in range(n_assets):
        asset = copy.deepcopy(asset0)
        asset["asset_id"] = f"asset-{i:02d}"
        asset["identity"].update(name=f"Realistic ETF {i:02d}", ticker=f"RLE{i:02d}")
        asset["quote"]["amount"] = PRICES[i]
        assets.append(asset)
        weights.append({"kind": "asset", "asset_id": asset["asset_id"], "weight": str(shares[i])})
    for j in range(n_brokers):
        broker = copy.deepcopy(broker0)
        broker_id = f"broker-{j:02d}"
        broker["broker_id"] = broker_id
        broker["identity"]["name"] = f"Realistic Broker {j:02d}"
        capability = broker["capabilities"][0]
        capability["capability_id"] = f"cap-{broker_id}-eur-whole"
        fee = broker["fee_schedules"][0]
        fixed, rate, floor, cap = FEES[j]
        fee.update(fee_schedule_id=f"fee-{broker_id}-eur-buy", capability_id=capability["capability_id"], rate=rate)
        fee["fixed_fee"]["amount"] = fixed
        fee["variable_floor"]["amount"] = floor
        fee["variable_cap"]["amount"]["amount"] = cap
        brokers.append(broker)
        cashes.append({"cash_id": f"cash-{broker_id}-eur", "broker_id": broker_id, "available": {"amount": CASH[j], "currency": "EUR"}, "selected": {"amount": CASH[j], "currency": "EUR"}, "provenance_id": "prov-manual"})
        for i in range(n_assets):
            route = copy.deepcopy(route0)
            route.update(route_id=f"route-asset-{i:02d}-{broker_id}-buy", asset_id=f"asset-{i:02d}", broker_id=broker_id, capability_id=capability["capability_id"], fee_schedule_id=fee["fee_schedule_id"], priority=j + 1)
            route["cap"]["quantity"] = "1000"
            routes.append(route)
    base.update(assets=assets, brokers=brokers, existing_cash=cashes, order_routes=routes, target_weights=weights, policy="proportional")
    base["snapshot"]["snapshot_id"] = f"snapshot-realistic-{n_assets}x{n_brokers}"
    return base


def scaled(payload: dict, k: int) -> dict:
    """The same request with every money amount (quotes, cash, fee fixed/floor/cap) multiplied by 10**k."""
    result = copy.deepcopy(payload)
    factor = Decimal(10) ** k

    def mul(text: str) -> str:
        return format(Decimal(text) * factor, "f")

    for asset in result["assets"]:
        asset["quote"]["amount"] = mul(asset["quote"]["amount"])
    for cash in result["existing_cash"]:
        cash["available"]["amount"] = mul(cash["available"]["amount"])
        cash["selected"]["amount"] = mul(cash["selected"]["amount"])
    for broker in result["brokers"]:
        for fee in broker["fee_schedules"]:
            fee["fixed_fee"]["amount"] = mul(fee["fixed_fee"]["amount"])
            fee["variable_floor"]["amount"] = mul(fee["variable_floor"]["amount"])
            fee["variable_cap"]["amount"]["amount"] = mul(fee["variable_cap"]["amount"]["amount"])
    return result


# A coherent FX triangle around the EUR valuation currency: the implied CHF/USD is 1.06 × 1.085 = 1.1501.
# A declared ``CHF/USD`` above it, by more than the spread absorbs, makes CHF→USD→EUR worth more EUR
# than CHF→EUR directly: an FX arbitrage, which the normalizer refuses (``allocation.fx_rate_inconsistent``).
FX_TRIANGLE = {"CHF/EUR": "1.06", "EUR/USD": "1.085"}


def fx_conversion_request(
    name: str,
    *,
    funding_currency: str,
    assets: list[tuple[str, str]],
    fx_rates: dict[str, str],
    fx_spread_rate: str = "0",
    amount: str = "100.00",
    conversion_mode: str | None = None,
) -> dict:
    """One Broker with no cash, funded only by an external contribution of ``amount`` in ``funding_currency``.

    Rebuilt from the compact fixture. ``assets`` lists ``(quote currency, price)`` for one or two
    Assets (``asset-1``, ``asset-2``; equal target weights), each bought whole on its own BUY
    route at ``broker-one`` (``route-asset-{i}-buy``, capped at 100 units, no fee schedule). The
    contribution reaches ``broker-one`` through one funding route capped at ``amount``, so an
    Asset quoted in another currency can only be bought through a conversion, at ``fx_rates``
    with ``fx_spread_rate``. ``conversion_mode`` overrides the Broker's (the fixture's is
    ``"manual"``). ``name`` keeps the snapshot id of each case distinct.
    """
    payload = copy.deepcopy(json.loads(COMPACT_FIXTURE.read_text()))
    payload["snapshot"]["snapshot_id"] = f"snapshot-{name}"
    asset0, route0 = payload["assets"][0], payload["order_routes"][0]
    weights_by_count = {1: ["1"], 2: ["0.5", "0.5"]}
    if len(assets) not in weights_by_count:
        raise ValueError(f"fx_conversion_request builds one or two Assets, got {len(assets)}")
    built_assets, routes, target_weights = [], [], []
    for i, ((currency, price), weight) in enumerate(zip(assets, weights_by_count[len(assets)], strict=True), start=1):
        asset = copy.deepcopy(asset0)
        asset["asset_id"] = f"asset-{i}"
        asset["identity"]["name"] = f"Synthetic Asset {i}"
        asset["identity"]["ticker"] = f"SYN{i}"
        asset["quote"]["amount"] = price
        asset["quote"]["currency"] = currency
        built_assets.append(asset)
        route = copy.deepcopy(route0)
        route["route_id"] = f"route-asset-{i}-buy"
        route["asset_id"] = asset["asset_id"]
        route["cap"]["quantity"] = "100"
        routes.append(route)
        target_weights.append({"kind": "asset", "asset_id": asset["asset_id"], "weight": weight})
    payload["assets"] = built_assets
    payload["order_routes"] = routes
    payload["target_weights"] = target_weights
    payload["existing_cash"] = []
    payload["contributions"] = [
        {"contribution_id": "contribution-ext", "label": "External account", "amount": {"amount": amount, "currency": funding_currency}, "provenance_id": "prov-manual"},
    ]
    payload["funding_routes"] = [
        {
            "funding_route_id": "funding-ext-broker-one",
            "source": {"kind": "contribution", "contribution_id": "contribution-ext"},
            "broker_id": "broker-one",
            "currency": funding_currency,
            "priority": 1,
            "transfer_cap": {"amount": amount, "currency": funding_currency},
            "provenance_id": "prov-manual",
        },
    ]
    payload["fx_rates"] = dict(fx_rates)
    payload["fx_spread_rate"] = fx_spread_rate
    if conversion_mode is not None:
        payload["brokers"][0]["conversion_mode"] = conversion_mode
    return payload


def _held_cash(payload: dict, balances: list[tuple[str, str]], *, broker_ids: tuple[str, ...] = ("broker-one",)) -> dict:
    """``payload`` with no external contribution: every broker in ``broker_ids`` holds each ``(amount, currency)`` balance as spendable cash.

    The cash id is ``cash-{broker}-{currency}``, as the compact fixture names its own.
    """
    payload.pop("contributions", None)
    payload.pop("funding_routes", None)
    payload["existing_cash"] = [
        {
            "cash_id": f"cash-{broker_id}-{currency.lower()}",
            "broker_id": broker_id,
            "available": {"amount": amount, "currency": currency},
            "selected": {"amount": amount, "currency": currency},
            "provenance_id": "prov-manual",
        }
        for broker_id in broker_ids
        for amount, currency in balances
    ]
    return payload


def fx_two_assets_one_pair_request() -> dict:
    """N1: two Assets quoted in USD bought with EUR at one Broker, so two routes share the single EUR to USD pair.

    The plan of today carries one FX decision per route and currency, hence two for the one pair; the broker's
    pair is what a conversion really is.
    """
    return fx_conversion_request("n1-two-usd-assets", funding_currency="EUR", assets=[("USD", "50.00"), ("USD", "30.00")], fx_rates={"EUR/USD": "1.085"}, fx_spread_rate="0.01", amount="200.00")


def fx_two_way_request() -> dict:
    """N2: one Broker holding EUR and USD cash, one Asset quoted in EUR and one in USD: both directions of the EUR/USD pair exist."""
    payload = fx_conversion_request("n2-two-way", funding_currency="EUR", assets=[("EUR", "10.00"), ("USD", "10.00")], fx_rates={"EUR/USD": "1.085"}, fx_spread_rate="0.01")
    return _held_cash(payload, [("30.00", "EUR"), ("70.00", "USD")])


def fx_two_brokers_request() -> dict:
    """N3: two Brokers, each holding EUR cash and each able to buy the one USD Asset: each needs its own conversion, and none may mix."""
    payload = fx_conversion_request("n3-two-brokers", funding_currency="EUR", assets=[("USD", "50.00")], fx_rates={"EUR/USD": "1.085"}, fx_spread_rate="0.01")
    first_broker, first_route = payload["brokers"][0], payload["order_routes"][0]
    second_broker, second_route = copy.deepcopy(first_broker), copy.deepcopy(first_route)
    second_broker["broker_id"] = "broker-two"
    second_broker["identity"]["name"] = "Synthetic Broker Two"
    second_broker["capabilities"][0]["capability_id"] = "cap-broker-two-eur-whole"
    second_route.update(route_id="route-asset-1-broker-two-buy", broker_id="broker-two", capability_id="cap-broker-two-eur-whole", priority=2)
    payload["brokers"].append(second_broker)
    payload["order_routes"].append(second_route)
    return _held_cash(payload, [("60.00", "EUR")], broker_ids=("broker-one", "broker-two"))


def fx_two_sources_request() -> dict:
    """N4: one USD Asset at one Broker holding EUR and CHF cash: two pairs, EUR to USD and CHF to USD, toward the same currency."""
    payload = fx_conversion_request("n4-two-sources", funding_currency="EUR", assets=[("USD", "50.00")], fx_rates={**FX_TRIANGLE, "CHF/USD": "1.1501"}, fx_spread_rate="0.01")
    return _held_cash(payload, [("40.00", "EUR"), ("40.00", "CHF")])


def scenario_of(payload: dict) -> tuple[ExactPlannerScenario, ExactPolicyView]:
    """Normalize ``payload`` (it must be ready) and build its primary exact policy view."""
    outcome = normalize_pac_plan(PacPlannerRequest.model_validate(payload))
    assert outcome.ready, f"synthetic request must normalize: {[issue.code for issue in outcome.issues]}"
    scenario = outcome.normalized
    return scenario, build_exact_policy_view(scenario, purpose="primary")


# ---------------------------------------------------------------------------
# Target entries (contract 2.0.0, A4): asset and cash entries with minimum and maximum limits
# ---------------------------------------------------------------------------


def set_exposures(payload: dict, asset_id: str, rows: list[dict]) -> None:
    """Write ``rows`` (one per category: dimension, category_id, label, weight, provenance_id) on one Asset in the wire form:
    one group per dimension and source, and the request's ``exposure_labels`` naming exactly the categories in use."""
    labels = {(item["dimension"], item["category_id"]): item["label"] for item in payload.get("exposure_labels", [])}
    groups: dict[tuple[str, str], dict] = {}
    for row in rows:
        group = groups.setdefault((row["dimension"], row["provenance_id"]), {"dimension": row["dimension"], "provenance_id": row["provenance_id"], "category_ids": [], "weights": []})
        group["category_ids"].append(row["category_id"])
        group["weights"].append(row["weight"])
        labels[(row["dimension"], row["category_id"])] = row["label"]
    (asset,) = [item for item in payload["assets"] if item["asset_id"] == asset_id]
    asset["exposures"] = list(groups.values())
    used = {(group["dimension"], category_id) for item in payload["assets"] for group in item.get("exposures", []) for category_id in group["category_ids"]}
    payload["exposure_labels"] = [{"dimension": dimension, "category_id": category_id, "label": label} for (dimension, category_id), label in labels.items() if (dimension, category_id) in used]
    if not payload["exposure_labels"]:
        del payload["exposure_labels"]


def amount_limit(value: str, currency: str = "EUR") -> dict:
    """A limit as an amount in the valuation currency."""
    return {"kind": "amount", "amount": {"amount": value, "currency": currency}}


def share_limit(value: str) -> dict:
    """A limit as a share (a fraction) of the Tool's reference."""
    return {"kind": "share", "share": value}


def asset_entry(asset_id: str, weight: str, *, minimum: dict | None = None, maximum: dict | None = None) -> dict:
    """An asset target entry; an absent limit is left out, as the compact wire does."""
    entry: dict = {"kind": "asset", "asset_id": asset_id, "weight": weight}
    if minimum is not None:
        entry["minimum"] = minimum
    if maximum is not None:
        entry["maximum"] = maximum
    return entry


def cash_entry(broker_id: str, currency: str, *, weight: str = "0", minimum: dict | None = None, maximum: dict | None = None) -> dict:
    """A cash target entry for one Broker and currency cell."""
    entry: dict = {"kind": "cash", "broker_id": broker_id, "currency": currency, "weight": weight}
    if minimum is not None:
        entry["minimum"] = minimum
    if maximum is not None:
        entry["maximum"] = maximum
    return entry
