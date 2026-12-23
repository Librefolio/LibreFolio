"""Who may owe which tax, and from which cash: the part of the taxes that is data, before any plan (PN-C2 of release 1.5).

One structure, ``TaxLines``, read by everything that touches a tax: the decisions and their bounds, the exact replay
(``evaluation.taxes``), the SCIP rows (``constraints.taxes``) and the rounding reserves (``posting_reserve``), so they can
never disagree on which sales offset which, nor on which cell pays. The formulas are not here: they are
``financial_math/taxes.py``'s.

- A **scope** is where gains and losses may meet: one Broker that withholds the tax (``administered``), or all the Brokers
  whose income the user declares, together.
- A **charge** is one tax to pay, with the cells it may be paid from. A Broker that withholds takes the tax of a sale outside
  every basket from that sale's cell, and the tax of a basket from the cells of its gains. The declared tax is set aside
  from any cell of the declared Brokers. A charge with one possible cell is posted there, derived from the sales. With two or
  more, the plan decides: a ``tax_share`` decision per cell, in whole minor units.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from backend.app.services.financial_math.fees import calculate_fee
from backend.app.services.financial_math.taxes import sale_gain, tax_on_sale
from backend.app.services.pac_allocator.evaluation.keys import exact_decision_id, floor_units
from backend.app.services.pac_allocator.evaluation.scenario import ScenarioIndex, ledger_keys, order_prices, sell_quantity_bound, to_valuation
from backend.app.services.pac_allocator.models import ExactOrderRoute, ExactPlannerScenario, LedgerPostingFamily
from backend.app.services.pac_allocator.numeric import ExactRatio

_EXACT_ZERO = ExactRatio(0)
_EXACT_ONE = ExactRatio(1)


@dataclass(frozen=True, slots=True)
class TaxedSale:
    """A sale route with the tax facts of its Asset. The three rates are per euro of gain or of loss, in the valuation
    currency; ``minimum_gain`` and ``maximum_gain`` bound its gain over every quantity the route can sell."""

    route_id: str
    broker_id: str
    asset_id: str
    currency: str
    gain_basket_id: str | None
    loss_basket_id: str | None
    unit_cost: ExactRatio
    minimum_gain: ExactRatio
    maximum_gain: ExactRatio
    foreign_rate: ExactRatio
    gain_weight: ExactRatio
    loss_weight: ExactRatio

    @property
    def can_gain(self) -> bool:
        return self.maximum_gain > _EXACT_ZERO

    @property
    def can_lose(self) -> bool:
        return self.minimum_gain < _EXACT_ZERO

    @property
    def maximum_tax(self) -> ExactRatio:
        return self.gain_weight * max(self.maximum_gain, _EXACT_ZERO)

    @property
    def foreign_posting_id(self) -> str:
        return f"foreign-withholding-tax:{self.route_id}"


@dataclass(frozen=True, slots=True)
class TaxBasketLine:
    """One basket in one scope: the sales whose gain, and those whose loss, may enter it, and the losses carried into it."""

    basket_id: str
    reference_rate: ExactRatio
    carried: ExactRatio
    gains: tuple[TaxedSale, ...]
    losses: tuple[TaxedSale, ...]

    @property
    def carried_weight(self) -> ExactRatio:
        """The most tax the carried losses can save."""
        return self.reference_rate * self.carried

    @property
    def maximum_tax(self) -> ExactRatio:
        return sum((sale.maximum_tax for sale in self.gains), _EXACT_ZERO)


@dataclass(frozen=True, slots=True)
class TaxScope:
    """``broker_id`` is ``None`` for the declared income. ``loose``: the sales whose gain offsets nothing."""

    broker_id: str | None
    baskets: tuple[TaxBasketLine, ...]
    loose: tuple[TaxedSale, ...]


@dataclass(frozen=True, slots=True)
class TaxShare:
    """One cell a charge may be paid from, when it has a choice: the decision, in minor units of the cell's currency."""

    decision_id: str
    posting_id: str
    broker_id: str
    currency: str
    upper_quanta: int


@dataclass(frozen=True, slots=True)
class TaxCharge:
    """One tax: the sales outside every basket (``loose``) and the ``baskets`` it adds up, and either the one cell it leaves
    or its ``shares``. ``scope_id`` is its scope's: a Broker that keeps the tax, or ``None``, a tax the plan sets aside."""

    scope_id: str | None
    loose: tuple[TaxedSale, ...]
    baskets: tuple[TaxBasketLine, ...]
    cell: tuple[str, str] | None
    posting_id: str | None
    shares: tuple[TaxShare, ...] = ()

    @property
    def withheld(self) -> bool:
        return self.scope_id is not None

    @property
    def key(self) -> str:
        """The key of the rule that its shares cover it. A Broker that withholds shares out one basket at a time."""
        return "declared" if self.scope_id is None else f"{len(self.scope_id)}:{self.scope_id}:{self.baskets[0].basket_id}"

    @property
    def family(self) -> LedgerPostingFamily:
        return "broker_withheld_tax" if self.withheld else "self_reserved_tax"

    @property
    def gain_sales(self) -> tuple[TaxedSale, ...]:
        """The sales whose gain this charge taxes."""
        return (*self.loose, *(sale for basket in self.baskets for sale in basket.gains if sale.maximum_tax > _EXACT_ZERO))

    @property
    def maximum_tax(self) -> ExactRatio:
        return sum((sale.maximum_tax for sale in self.gain_sales), _EXACT_ZERO)


@dataclass(frozen=True, slots=True)
class TaxLines:
    sales: tuple[TaxedSale, ...] = ()
    scopes: tuple[TaxScope, ...] = ()
    charges: tuple[TaxCharge, ...] = ()


def realized_gain_of(index: ScenarioIndex, *, currency: str, gross: ExactRatio, fee: ExactRatio, quantity: ExactRatio, unit_cost: ExactRatio) -> ExactRatio:
    """The gain of a sale in the valuation currency, on its exact amounts, before any rounding to the cent. The one place that
    says so: the tax, the published row and the model all read it."""
    return sale_gain(proceeds=to_valuation(index, gross, currency), fee=to_valuation(index, fee, currency), cost=quantity * unit_cost)


def _gain_at(index: ScenarioIndex, route: ExactOrderRoute, unit_cost: ExactRatio, measure: ExactRatio) -> ExactRatio:
    execution = order_prices(index, route).execution_native
    whole = index.capabilities[(route.broker_id, route.capability_id)].kind == "whole_quantity"
    gross, quantity = (measure * execution, measure) if whole else (measure, measure / execution)
    schedule = index.fees[(route.broker_id, route.fee_schedule_id)]
    fee = calculate_fee(notional=gross, fixed=schedule.fixed_fee.amount, rate=schedule.proportional_rate, floor=schedule.minimum_fee.amount, cap=None if schedule.maximum_fee is None else schedule.maximum_fee.amount)
    return realized_gain_of(index, currency=index.assets[route.asset_id].quote.price.currency, gross=gross, fee=fee, quantity=quantity, unit_cost=unit_cost)


def _gain_range(index: ScenarioIndex, route: ExactOrderRoute, unit_cost: ExactRatio) -> tuple[ExactRatio, ExactRatio]:
    """The least and the most a route can gain. The gain is a broken line of the quantity, bent where the fee leaves its minimum
    and where it meets its cap: its extremes are at the ends of the route and at those two points. Zero and zero for a route
    that can sell nothing."""
    capability = index.capabilities[(route.broker_id, route.capability_id)]
    step = capability.order_step
    least = max(step, route.minimum_if_active.value)
    most = step * floor_units(sell_quantity_bound(index, route), step)
    if most < least:
        return _EXACT_ZERO, _EXACT_ZERO
    schedule = index.fees[(route.broker_id, route.fee_schedule_id)]
    points = {least, most}
    if schedule.proportional_rate > _EXACT_ZERO:
        per_measure = order_prices(index, route).execution_native if capability.kind == "whole_quantity" else _EXACT_ONE
        for bound in (schedule.minimum_fee, schedule.maximum_fee):
            if bound is not None:
                points.add(bound.amount / schedule.proportional_rate / per_measure)
    gains = [_gain_at(index, route, unit_cost, point) for point in points if least <= point <= most]
    return min(gains), max(gains)


def _taxed_sales(scenario: ExactPlannerScenario, index: ScenarioIndex) -> tuple[TaxedSale, ...]:
    sales = []
    for route in scenario.order_routes:
        if route.side != "sell":
            continue
        rules = index.asset_tax[route.asset_id]
        unit_cost = index.cost_basis[index.holdings[(route.asset_id, route.broker_id)].holding_id].average_unit_cost.amount
        least, most = _gain_range(index, route, unit_cost)
        # The layers are linear in the gain and in the loss: what one euro of each weighs.
        won = tax_on_sale(gain=_EXACT_ONE, tax_rate=rules.tax_rate, foreign_rate=rules.foreign_withholding_rate)
        lost = tax_on_sale(gain=-_EXACT_ONE, tax_rate=rules.tax_rate, foreign_rate=rules.foreign_withholding_rate)
        sales.append(
            TaxedSale(
                route_id=route.route_id,
                broker_id=route.broker_id,
                asset_id=route.asset_id,
                currency=index.assets[route.asset_id].quote.price.currency,
                gain_basket_id=rules.gain_basket_id,
                loss_basket_id=rules.loss_basket_id,
                unit_cost=unit_cost,
                minimum_gain=least,
                maximum_gain=most,
                foreign_rate=won.foreign_withheld,
                gain_weight=won.gain_weight,
                loss_weight=lost.loss_weight,
            )
        )
    return tuple(sales)


def _scope(scenario: ExactPlannerScenario, broker_id: str | None, sales: tuple[TaxedSale, ...]) -> TaxScope:
    context = scenario.sell_context
    carried = {row.basket_id: row.amount.amount for row in context.carried_losses if row.broker_id == broker_id}
    baskets = []
    for basket in context.baskets:
        gains = tuple(sale for sale in sales if sale.gain_basket_id == basket.basket_id and sale.can_gain)
        losses = tuple(sale for sale in sales if sale.loss_basket_id == basket.basket_id and sale.can_lose)
        if gains or losses or basket.basket_id in carried:
            baskets.append(TaxBasketLine(basket_id=basket.basket_id, reference_rate=basket.reference_rate, carried=carried.get(basket.basket_id, _EXACT_ZERO), gains=gains, losses=losses))
    return TaxScope(broker_id=broker_id, baskets=tuple(baskets), loose=tuple(sale for sale in sales if sale.gain_basket_id is None and sale.can_gain))


def _charge(index: ScenarioIndex, *, scope_id: str | None, loose: tuple[TaxedSale, ...], baskets: tuple[TaxBasketLine, ...], cells: tuple[tuple[str, str], ...]) -> TaxCharge:
    """A charge on ``cells``: posted on the only one, or shared out by the plan. A share is at most the whole tax and one minor
    unit per cell, which is what every split needs to round up; a Broker that withholds takes from a cell at most the full tax
    of the gains it credited there, one minor unit per sale more."""
    withheld = scope_id is not None
    prefix = "broker-withheld-tax" if withheld else "self-reserved-tax"
    if len(cells) == 1:
        ((broker_id, _currency),) = cells
        name = f"{len(broker_id)}:{broker_id}:{baskets[0].basket_id}" if baskets else loose[0].route_id
        return TaxCharge(scope_id=scope_id, loose=loose, baskets=baskets, cell=cells[0], posting_id=f"{prefix}:{name}")
    whole = TaxCharge(scope_id=scope_id, loose=loose, baskets=baskets, cell=None, posting_id=None)
    units = {cell: to_valuation(index, index.currency_quantum[cell[1]], cell[1]) for cell in cells}
    most = whole.maximum_tax + sum(units.values(), _EXACT_ZERO)
    shares = []
    for broker_id, currency in cells:
        key = f"{len(broker_id)}:{broker_id}:{currency}" + (f":{baskets[0].basket_id}" if withheld else "")
        upper = floor_units(most, units[(broker_id, currency)])
        if withheld:
            here = [sale for sale in whole.gain_sales if sale.currency == currency]
            upper = min(upper, floor_units(sum((sale.maximum_tax for sale in here), _EXACT_ZERO), units[(broker_id, currency)]) + len(here))
        shares.append(TaxShare(decision_id=exact_decision_id("tax_share", key), posting_id=f"{prefix}:{key}", broker_id=broker_id, currency=currency, upper_quanta=upper))
    return TaxCharge(scope_id=scope_id, loose=loose, baskets=baskets, cell=None, posting_id=None, shares=tuple(shares))


def _cells_of(sales: Iterable[TaxedSale]) -> tuple[tuple[str, str], ...]:
    return tuple(sorted({(sale.broker_id, sale.currency) for sale in sales if sale.maximum_tax > _EXACT_ZERO}))


def _charges(scenario: ExactPlannerScenario, index: ScenarioIndex, scope: TaxScope) -> list[TaxCharge]:
    """The charges of a scope that can be above zero."""
    loose = tuple(sale for sale in scope.loose if sale.maximum_tax > _EXACT_ZERO)
    baskets = tuple(basket for basket in scope.baskets if basket.maximum_tax > _EXACT_ZERO)
    if not loose and not baskets:
        return []
    if scope.broker_id is None:
        declared = {row.broker_id for row in scenario.sell_context.broker_tax if row.tax_regime == "declarative" and index.brokers[row.broker_id].active is not False}
        cells = tuple(cell for cell in ledger_keys(scenario, index) if cell[0] in declared)
        if len(cells) > 1:
            return [_charge(index, scope_id=None, loose=loose, baskets=baskets, cells=cells)]
    return [
        *(_charge(index, scope_id=scope.broker_id, loose=(sale,), baskets=(), cells=_cells_of((sale,))) for sale in loose),
        *(_charge(index, scope_id=scope.broker_id, loose=(), baskets=(basket,), cells=_cells_of(basket.gains)) for basket in baskets),
    ]


def tax_lines(scenario: ExactPlannerScenario, index: ScenarioIndex) -> TaxLines:
    """The scopes and the charges of ``scenario``: empty for a plan that cannot sell. Worked out once per index."""
    found = index.derived.get("tax_lines")
    if not isinstance(found, TaxLines):
        found = index.derived["tax_lines"] = _build_tax_lines(scenario, index)
    return found


def _build_tax_lines(scenario: ExactPlannerScenario, index: ScenarioIndex) -> TaxLines:
    if scenario.sell_context is None or scenario.policy != "invest_and_sell":
        return TaxLines()
    sales = _taxed_sales(scenario, index)
    withholding = sorted({row.broker_id for row in scenario.sell_context.broker_tax if row.tax_regime == "administered"})
    scopes = [_scope(scenario, broker_id, tuple(sale for sale in sales if sale.broker_id == broker_id)) for broker_id in withholding]
    scopes.append(_scope(scenario, None, tuple(sale for sale in sales if sale.broker_id not in withholding)))
    kept = tuple(scope for scope in scopes if scope.baskets or scope.loose)
    return TaxLines(sales=sales, scopes=kept, charges=tuple(charge for scope in kept for charge in _charges(scenario, index, scope)))
