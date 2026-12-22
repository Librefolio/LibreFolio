"""The small Rebalancer cases computed by hand (specifica-REB §11): T1, T2, T4, T5, T6, T7 and their reduced variants.

Not collected by pytest (leading underscore), like ``_pac_exhaustive_oracle.py``. One builder per case returns the exact
scenario; the numbers each case expects are written next to the test that reads them, as exact fractions. Lot B1 of project
67 brings them in; B2 (SCIP), B3 (the planner) and T0 reuse them.

Every case: valuation currency EUR, one Broker ``broker:x``, Assets priced 1 EUR a unit, so a holding of ``q`` units is
worth ``q`` EUR and the arithmetic of the specification reads off directly. Purchases go by amount, in steps of
``amount_step`` EUR, with a fixed fee of 5 EUR an order. T2 and T7 are «Invest and sell»: a sale goes the way a purchase
of the same Asset does, with the same fee.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, date, datetime

from backend.app.services.pac_allocator import models as pac_models
from backend.app.services.pac_allocator.numeric import ExactRatio

R = ExactRatio
ZERO = R(0)
ONE = R(1)
CENT = R(1, 100)
AS_OF = date(2026, 11, 13)
CAPTURED_AT = datetime(2026, 11, 13, 20, 0, tzinfo=UTC)
PROVENANCE = "provenance:reb-small"
BROKER = "broker:x"
FEE = R(5)


def money(amount: ExactRatio, currency: str = "EUR") -> pac_models.ExactMoney:
    return pac_models.ExactMoney(amount=amount, currency=currency)


def _asset(asset_id: str, price: ExactRatio, currency: str = "EUR") -> pac_models.ExactAsset:
    return pac_models.ExactAsset(
        asset_id=asset_id,
        identity_kind="manual",
        source_asset_id=None,
        name=asset_id,
        ticker=None,
        asset_class="fund",
        quote=pac_models.ExactAssetQuote(price=money(price, currency), quote_base_quantity=ONE, provenance_id=PROVENANCE),
        exposures=(),
    )


def _holding(asset_id: str, quantity: ExactRatio) -> pac_models.ExactHolding:
    return pac_models.ExactHolding(
        holding_id=f"holding:{asset_id}",
        asset_id=asset_id,
        broker_id=BROKER,
        custody_quantity=quantity,
        economic_share=ONE,
        economic_quantity=quantity,
        planning_quantity=quantity,
        provenance_id=PROVENANCE,
    )


def buy_decision(asset_id: str) -> str:
    """The decision ID of the buy route of ``asset_id``."""
    return f"buy:route:buy:{asset_id}"


def sell_decision(asset_id: str, suffix: str = "") -> str:
    """The decision ID of the sale route of ``asset_id``."""
    return f"sell:route:sell:{asset_id}{suffix}"


def sell_context(holdings, brokers, *, costs: dict[str, ExactRatio] | None = None, tax_rate: ExactRatio = ZERO, **fields) -> pac_models.ExactSellContext:
    """The fiscal facts of ``holdings`` sold at ``brokers``: a cost of 1 EUR a unit unless ``costs`` says otherwise (by holding),
    one rate for every Asset, no basket; every Broker sets the tax aside."""
    return pac_models.ExactSellContext(
        **(
            {
                "cost_basis": tuple(sorted((pac_models.ExactCostBasis(holding_id=item.holding_id, average_unit_cost=money((costs or {}).get(item.holding_id, ONE)), provenance_id=PROVENANCE) for item in holdings), key=lambda item: item.holding_id)),
                "asset_tax": tuple(pac_models.ExactAssetTax(asset_id=asset_id, gain_basket_id=None, loss_basket_id=None, tax_rate=tax_rate, foreign_withholding_rate=ZERO, provenance_id=PROVENANCE) for asset_id in sorted({item.asset_id for item in holdings})),
                "broker_tax": tuple(pac_models.ExactBrokerTax(broker_id=broker_id, tax_regime="declarative", provenance_id=PROVENANCE) for broker_id in sorted(brokers)),
            }
            | fields
        )
    )


def scenario(
    name: str,
    *,
    holdings: dict[str, ExactRatio],
    cash: ExactRatio,
    weights: dict[str, ExactRatio],
    prices: dict[str, ExactRatio] | None = None,
    whole_units: frozenset[str] = frozenset(),
    amount_step: ExactRatio = ONE,
    usd_asset: str | None = None,
    caps: dict[str, ExactRatio] | None = None,
    fee_rate: ExactRatio = ZERO,
    fee_cap: ExactRatio | None = None,
    fixed_fee: ExactRatio = FEE,
    sells: tuple[str, ...] = (),
    sell_caps: dict[str, ExactRatio] | None = None,
    costs: dict[str, ExactRatio] | None = None,
    tax_rate: ExactRatio = ZERO,
    **scenario_fields,
) -> pac_models.ExactPlannerScenario:
    """A Rebalancer scenario on one Broker, by the conventions of the module docstring: «Invest only», or «Invest and sell»
    when ``sells`` names the Assets it may sell (``sell_caps`` bound a sale by amount, ``costs`` are by holding).

    ``whole_units`` buy by whole units instead of by amount; ``usd_asset`` names an Asset quoted in USD (weight zero), whose
    buy route gives the Broker an EUR → USD conversion decision. ``caps`` bound the purchase of an Asset by amount (EUR), which
    keeps the oracle's domain small; ``fee_rate`` adds a proportional part to the 5 EUR fixed fee, ``fee_cap`` caps that part. ``scenario_fields`` go to ``ExactPlannerScenario`` as they are (the fidelity, the cash
    entries).
    """
    price_by_asset = dict.fromkeys(weights, ONE) | (prices or {})
    currencies = {"EUR"} | ({"USD"} if usd_asset else set())
    capabilities = [pac_models.ExactOrderCapability(capability_id="capability:eur-amount", kind="monetary_amount", order_step=amount_step)]
    if whole_units:
        capabilities.append(pac_models.ExactOrderCapability(capability_id="capability:eur-units", kind="whole_quantity", order_step=ONE))
    if usd_asset:
        capabilities.append(pac_models.ExactOrderCapability(capability_id="capability:usd-units", kind="whole_quantity", order_step=ONE))
    fees = []
    for capability, side in [(capability, side) for capability in capabilities for side in (("buy", "sell") if sells else ("buy",))]:
        currency = "USD" if capability.capability_id.startswith("capability:usd") else "EUR"
        fees.append(
            pac_models.ExactFeeSchedule(
                fee_schedule_id=f"fee:{capability.capability_id}" if side == "buy" else f"fee:sell:{capability.capability_id}",
                capability_id=capability.capability_id,
                side=side,
                fixed_fee=money(fixed_fee, currency),
                proportional_rate=fee_rate,
                minimum_fee=money(ZERO, currency),
                maximum_fee=None if fee_cap is None else money(fee_cap, currency),
            )
        )
    broker = pac_models.ExactBroker(
        broker_id=BROKER,
        identity_kind="manual",
        source_broker_id=None,
        name=BROKER,
        active=True,
        provenance_id=PROVENANCE,
        capabilities=tuple(sorted(capabilities, key=lambda item: item.capability_id)),
        fee_schedules=tuple(sorted(fees, key=lambda item: (item.capability_id, item.side, item.fee_schedule_id))),
        conversion_mode="manual",
    )
    assets = [_asset(asset_id, price_by_asset[asset_id], "USD" if asset_id == usd_asset else "EUR") for asset_id in weights]
    routes = []
    for asset_id, side in [*((asset_id, "buy") for asset_id in weights), *((asset_id, "sell") for asset_id in sells)]:
        capability_id = "capability:usd-units" if asset_id == usd_asset else "capability:eur-units" if asset_id in whole_units else "capability:eur-amount"
        cap = ((caps if side == "buy" else sell_caps) or {}).get(asset_id)
        routes.append(
            pac_models.ExactOrderRoute(
                route_id=f"route:{side}:{asset_id}",
                broker_id=BROKER,
                asset_id=asset_id,
                capability_id=capability_id,
                fee_schedule_id=f"fee:{capability_id}" if side == "buy" else f"fee:sell:{capability_id}",
                side=side,
                minimum_if_active=pac_models.ExactOrderMinimum(kind="none", value=ZERO, currency=None),
                cap=None if cap is None else pac_models.ExactOrderCap(kind="quantity", value=cap, currency=None) if asset_id in whole_units else pac_models.ExactOrderCap(kind="notional", value=cap, currency="EUR"),
                execution_margin_rate=ZERO,
                priority=0,
                provenance_id=PROVENANCE,
            )
        )
    held = tuple(sorted((_holding(asset_id, quantity) for asset_id, quantity in holdings.items() if quantity), key=lambda item: item.holding_id))
    return pac_models.ExactPlannerScenario(
        snapshot=pac_models.ExactSnapshot(snapshot_id=f"reb-small:{name}", draft_revision=1, captured_at=CAPTURED_AT),
        product="rebalancer",
        policy="invest_and_sell" if sells else "invest_only",
        as_of_date=AS_OF,
        valuation_currency="EUR",
        currency_specs=tuple(pac_models.ExactCurrencySpec(currency=currency, minor_unit=CENT) for currency in sorted(currencies)),
        provenance=(pac_models.ExactProvenance(provenance_id=PROVENANCE, kind="manual", label="small cases", entered_at=CAPTURED_AT, domain=None, source_ref=None, source_label=None, captured_at=CAPTURED_AT),),
        # One USD is worth one EUR at the mid rate, and the spread makes every conversion lose: 1% of what it moves.
        fx_rates=(pac_models.ExactFxRate(pair_first="EUR", pair_second="USD", rate=ONE),) if usd_asset else (),
        fx_spread_rate=R(1, 100) if usd_asset else ZERO,
        assets=tuple(sorted(assets, key=lambda item: item.asset_id)),
        brokers=(broker,),
        holdings=held,
        existing_cash=((pac_models.ExactExistingCash(cash_id="cash:x:eur", broker_id=BROKER, available=money(cash), selected=money(cash), provenance_id=PROVENANCE),) if cash else ()),
        contributions=(),
        funding_routes=(),
        order_routes=tuple(sorted(routes, key=lambda item: item.route_id)),
        target_weights=tuple(sorted((pac_models.ExactTargetWeight(asset_id=asset_id, weight=weight) for asset_id, weight in weights.items()), key=lambda item: item.asset_id)),
        sell_context=sell_context(held, (BROKER,), costs=costs, tax_rate=tax_rate) if sells else None,
        **({"target_fidelity": pac_models.BALANCED_FIDELITY} | scenario_fields),
    )


HALF = R(1, 2)


def t1(**fields) -> pac_models.ExactPlannerScenario:
    """T1: A 5 040, B 4 960, no cash; the best plan is no operation."""
    return scenario("t1", holdings={"asset:a": R(5040), "asset:b": R(4960)}, cash=ZERO, weights={"asset:a": HALF, "asset:b": HALF}, **fields)


def t2(*, amount_step: ExactRatio = ONE, **fields) -> pac_models.ExactPlannerScenario:
    """T2: A 5 600, B 4 400, no cash, every sale open and nothing gained; the best plan sells 605 of A and buys 595 of B."""
    return scenario("t2", holdings={"asset:a": R(5600), "asset:b": R(4400)}, cash=ZERO, weights={"asset:a": HALF, "asset:b": HALF}, amount_step=amount_step, **({"sells": ("asset:a", "asset:b")} | fields))


BROKER_Y = "broker:y"
T7_ON_Y = ":y"


def t7(*, amount_step: ExactRatio = ONE, tax_rate: ExactRatio = ZERO, shares: ExactRatio = R(30), held_b: ExactRatio = R(4000), **fields) -> pac_models.ExactPlannerScenario:
    """T7: A at 100 EUR a share, 30 shares on ``broker:x`` (cost 80) and 30 on ``broker:y`` (cost 120), B 4 000 EUR on
    ``broker:x``, half and half, no fee; cash moves freely between the two Brokers. Ten shares of A become 1 000 EUR of B.
    The sale route of A on ``broker:y`` ends with ``T7_ON_Y``; ``shares`` (on each Broker) and ``held_b`` make it smaller."""
    base = scenario(
        "t7",
        holdings={"asset:a": shares, "asset:b": held_b},
        cash=ZERO,
        weights={"asset:a": HALF, "asset:b": HALF},
        prices={"asset:a": R(100)},
        whole_units=frozenset({"asset:a"}),
        amount_step=amount_step,
        fixed_fee=ZERO,
        sells=("asset:a",),
        **fields,
    )
    held = tuple(sorted((*base.holdings, replace(_holding("asset:a", shares), holding_id="holding:asset:a:y", broker_id=BROKER_Y)), key=lambda item: item.holding_id))
    (sell,) = (route for route in base.order_routes if route.side == "sell")
    return replace(
        base,
        brokers=(*base.brokers, replace(base.brokers[0], broker_id=BROKER_Y, name=BROKER_Y)),
        holdings=held,
        order_routes=tuple(sorted((*base.order_routes, replace(sell, route_id=f"{sell.route_id}{T7_ON_Y}", broker_id=BROKER_Y)), key=lambda item: item.route_id)),
        transfer_lanes=(pac_models.ExactTransferLane(source_broker_id=BROKER, destination_broker_id=BROKER_Y, currency="EUR"), pac_models.ExactTransferLane(source_broker_id=BROKER_Y, destination_broker_id=BROKER, currency="EUR")),
        sell_context=sell_context(held, (BROKER, BROKER_Y), costs={"holding:asset:a": R(80), "holding:asset:a:y": R(120)}, tax_rate=tax_rate),
    )


def t4(*, amount_step: ExactRatio = ONE, weights_override: dict[str, ExactRatio] | None = None, **fields) -> pac_models.ExactPlannerScenario:
    """T4: A 5 000, B 4 800, cash 200; the best plan buys 195 of B (5 EUR of fee). ``weights_override`` replaces the Asset
    weights, for the variants where a cash cell holds part of the target."""
    weights = weights_override or {"asset:a": HALF, "asset:b": HALF}
    return scenario("t4", holdings={"asset:a": R(5000), "asset:b": R(4800)}, cash=R(200), weights=weights, amount_step=amount_step, **fields)


def t5(*, amount_step: ExactRatio = ONE, **fields) -> pac_models.ExactPlannerScenario:
    """T5: A 5 000, B 4 900, cash 100; at «Balanced» the best plan is no operation (a 5 EUR fee against a penalty of 2)."""
    return scenario("t5", holdings={"asset:a": R(5000), "asset:b": R(4900)}, cash=R(100), weights={"asset:a": HALF, "asset:b": HALF}, amount_step=amount_step, **fields)


def t6(*, with_usd: bool = False, **fields) -> pac_models.ExactPlannerScenario:
    """T6 (specifica §6.2): one Asset at 4 000 EUR a unit, one unit held, cash 6 000, ``λ = 4``; the best plan buys one unit.

    ``with_usd`` adds a USD Asset with weight zero priced out of reach: its route gives the Broker an EUR → USD conversion,
    so a plan can waste money on a conversion that buys nothing.
    """
    weights = {"asset:a": ONE} | ({"asset:usd": ZERO} if with_usd else {})
    prices = {"asset:a": R(4000)} | ({"asset:usd": R(100_000)} if with_usd else {})
    return scenario(
        "t6-usd" if with_usd else "t6",
        holdings={"asset:a": ONE},
        cash=R(6000),
        weights=weights,
        prices=prices,
        whole_units=frozenset({"asset:a"}),
        usd_asset="asset:usd" if with_usd else None,
        **fields,
    )


def t4_cash_over_target(*, fee_rate: ExactRatio = ZERO, fee_cap: ExactRatio | None = None, **fields) -> pac_models.ExactPlannerScenario:
    """T4 with 300 of cash and a target on it: A 50 %, B 48 %, the cell 2 %. ``F`` = 10 100, so the cell aims at 202 while it
    holds 300: a plan that leaves it above its target is where a model could lower the cell's cash for free and shorten
    ``D`` (the slack of a fee or of a posting rounded against the plan)."""
    return scenario(
        "t4-cash-over-target",
        holdings={"asset:a": R(5000), "asset:b": R(4800)},
        cash=R(300),
        weights={"asset:a": HALF, "asset:b": R(12, 25)},
        fee_rate=fee_rate,
        fee_cap=fee_cap,
        **({"cash_entries": (pac_models.ExactCashEntry(broker_id=BROKER, currency="EUR", minimum=None, maximum=None, weight=R(1, 50)),)} | fields),
    )


def with_cash(base: pac_models.ExactPlannerScenario, amounts: dict[str, ExactRatio]) -> pac_models.ExactPlannerScenario:
    """``base`` with more cash on the first Broker, one amount per currency it has none in."""
    rows = [pac_models.ExactExistingCash(cash_id=f"cash:x:{currency.lower()}", broker_id=BROKER, available=money(amount, currency), selected=money(amount, currency), provenance_id=PROVENANCE) for currency, amount in amounts.items()]
    return replace(base, existing_cash=tuple(sorted((*base.existing_cash, *rows), key=lambda item: item.cash_id)))


def with_taxes(
    base: pac_models.ExactPlannerScenario,
    *,
    rules: dict[str, dict],
    baskets: dict[str, ExactRatio] | None = None,
    withholding: tuple[str, ...] = (),
    carried: dict[tuple[str | None, str], ExactRatio] | None = None,
) -> pac_models.ExactPlannerScenario:
    """``base`` with its taxes (PN-C2). ``rules`` gives the fields of an Asset's tax (``tax_rate``, ``gain_basket_id``,
    ``loss_basket_id``, ``foreign_withholding_rate``), ``baskets`` their reference rate, ``withholding`` the Brokers that keep
    the tax, ``carried`` the losses of earlier years by scope (``None``: the declared income) and basket."""
    context = base.sell_context
    return replace(
        base,
        sell_context=replace(
            context,
            asset_tax=tuple(replace(item, **rules.get(item.asset_id, {})) for item in context.asset_tax),
            baskets=tuple(pac_models.ExactTaxBasket(basket_id=basket_id, reference_rate=rate) for basket_id, rate in sorted((baskets or {}).items())),
            broker_tax=tuple(replace(item, tax_regime="administered" if item.broker_id in withholding else "declarative") for item in context.broker_tax),
            carried_losses=tuple(pac_models.ExactCarriedLoss(broker_id=broker_id, basket_id=basket_id, amount=money(amount), provenance_id=PROVENANCE) for (broker_id, basket_id), amount in sorted((carried or {}).items(), key=lambda item: (item[0][0] or "", item[0][1]))),
        ),
    )


RATE = R(26, 100)
OTHER = "basket:other"


def t3(*, amount_step: ExactRatio = ONE, withholding: tuple[str, ...] = (), **fields) -> pac_models.ExactPlannerScenario:
    """T3: T2 with a gain of 30 % on what A is worth (cost 0.70 EUR a unit) and none on B, at 26 %, no basket."""
    base = t2(amount_step=amount_step, costs={"holding:asset:a": R(7, 10)}, **fields)
    return with_taxes(base, rules=dict.fromkeys(("asset:a", "asset:b"), {"tax_rate": RATE}), withholding=withholding)


def fund_and_stock(*, fund_cost: ExactRatio, stock_cost: ExactRatio, fund: dict, stock: dict, withholding: tuple[str, ...] = (BROKER,), carried: dict | None = None, **fields) -> pac_models.ExactPlannerScenario:
    """T8, T9 and T10: a fund and a stock, 1 000 EUR of each, no fee, and C to buy. ``fund`` and ``stock`` are their tax rules,
    at 26 % unless they say otherwise; «other» is the only basket."""
    names = ("asset:fund", "asset:stock")
    defaults = {
        "holdings": dict.fromkeys(names, R(1000)),
        "cash": ZERO,
        "weights": {"asset:c": ONE, **dict.fromkeys(names, ZERO)},
        "amount_step": R(100),
        "fixed_fee": ZERO,
        "sells": names,
        "costs": {"holding:asset:fund": fund_cost, "holding:asset:stock": stock_cost},
        "caps": dict.fromkeys(names, R(100)),
    }
    base = scenario("fund-and-stock", **(defaults | fields))
    return with_taxes(base, rules={"asset:fund": {"tax_rate": RATE} | fund, "asset:stock": {"tax_rate": RATE} | stock}, baskets={OTHER: RATE}, withholding=withholding, carried=carried)


def t8(**fields) -> pac_models.ExactPlannerScenario:
    """T8: the fund loses 300 into «other», the stock gains 300 in «other»: sold together, on a Broker that withholds, no tax."""
    return fund_and_stock(fund_cost=R(13, 10), stock_cost=R(7, 10), fund={"loss_basket_id": OTHER}, stock={"gain_basket_id": OTHER, "loss_basket_id": OTHER}, **fields)


def t9(**fields) -> pac_models.ExactPlannerScenario:
    """T9: the fund gains 300, which no basket takes, and the stock loses 300: 78 of tax, and a loss of 300 left."""
    return fund_and_stock(fund_cost=R(7, 10), stock_cost=R(13, 10), fund={"loss_basket_id": OTHER}, stock={"gain_basket_id": OTHER, "loss_basket_id": OTHER}, **fields)


def t10(**fields) -> pac_models.ExactPlannerScenario:
    """T10: the stock cost nothing and gains 1 000; 10 % is kept abroad, then 26 %: 100 and 234."""
    return fund_and_stock(fund_cost=ONE, stock_cost=ZERO, fund={}, stock={"foreign_withholding_rate": R(1, 10)}, **fields)
