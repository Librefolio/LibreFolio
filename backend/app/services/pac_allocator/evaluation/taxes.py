"""The taxes of a plan, once every sale is known (PN-C2 of release 1.5; REB specification §8 of project 67).

A tax is the plan's, not a sale's: what a foreign source keeps of each gain, then the offset of gains and losses in each
basket of each scope, then the domestic rate. ``tax_lines`` says who meets whom and which cells pay; the formulas are
``financial_math/taxes.py``'s; here they are applied to the sales of one plan and posted. Every tax is a debit rounded up in the
currency of its cell. What a Broker withholds and what a foreign source keeps leave the account; what the plan sets aside
stays on it and cannot be spent.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace

from backend.app.services.financial_math.taxes import BasketTax, SaleTax, basket_tax, gain_tax, share_of_basket_tax, tax_on_sale
from backend.app.services.pac_allocator.evaluation.keys import entity_refs, floor_units
from backend.app.services.pac_allocator.evaluation.scenario import ScenarioIndex, to_valuation, valuation_rate_of
from backend.app.services.pac_allocator.evaluation.tax_lines import TaxCharge, TaxedSale, TaxLines, TaxShare, tax_lines
from backend.app.services.pac_allocator.ledger import append_rounded_posting
from backend.app.services.pac_allocator.models import ExactLedgerPosting, ExactOrderEvaluation, ExactPlannerScenario, ExactTaxBasketEvaluation, ExactTaxScopeEvaluation
from backend.app.services.pac_allocator.numeric import ExactRatio, ceil_to_quantum_units

_EXACT_ZERO = ExactRatio(0)


@dataclass(frozen=True, slots=True)
class PlanTaxes:
    """The taxes of one plan before they are posted: its sales by route, its baskets by scope and basket."""

    sales: Mapping[str, SaleTax[ExactRatio]]
    baskets: Mapping[tuple[str | None, str], BasketTax[ExactRatio]]

    def of(self, charge: TaxCharge) -> ExactRatio:
        """What a charge comes to, in the valuation currency."""
        loose = (gain_tax(self.sales[sale.route_id]) for sale in charge.loose if sale.route_id in self.sales)
        return sum((*loose, *(self.baskets[(charge.scope_id, basket.basket_id)].tax for basket in charge.baskets)), _EXACT_ZERO)

    def full_tax(self, sales: Iterable[TaxedSale]) -> ExactRatio:
        """What the gains of ``sales`` would pay with no loss to offset them."""
        return sum((gain_tax(self.sales[sale.route_id]) for sale in sales if sale.route_id in self.sales), _EXACT_ZERO)


def plan_taxes(index: ScenarioIndex, lines: TaxLines, orders: Iterable[ExactOrderEvaluation]) -> PlanTaxes:
    sales = {}
    for order in orders:
        if order.side == "sell":
            rules = index.asset_tax[order.asset_id]
            sales[order.route_id] = tax_on_sale(gain=order.realized_gain, tax_rate=rules.tax_rate, foreign_rate=rules.foreign_withholding_rate)
    baskets = {
        (scope.broker_id, line.basket_id): basket_tax(
            gains=[sales[sale.route_id] for sale in line.gains if sale.route_id in sales],
            losses=[sales[sale.route_id] for sale in line.losses if sale.route_id in sales],
            carried=line.carried,
            reference_rate=line.reference_rate,
        )
        for scope in lines.scopes
        for line in scope.baskets
    }
    return PlanTaxes(sales=sales, baskets=baskets)


def share_limits(index: ScenarioIndex, charge: TaxCharge, taxes: PlanTaxes) -> tuple[ExactRatio, ExactRatio]:
    """The least and the most the shares of a charge may add up to, in the valuation currency: the tax, and one minor unit per
    cell over it, which is what rounding every share up can cost."""
    total = taxes.of(charge)
    return total, total + sum((to_valuation(index, index.currency_quantum[share.currency], share.currency) for share in charge.shares), _EXACT_ZERO)


def own_gains_limit(index: ScenarioIndex, charge: TaxCharge, share: TaxShare, taxes: PlanTaxes) -> ExactRatio:
    """What the sales of one cell can owe by themselves, in the valuation currency: the full tax of the gains credited there,
    and one minor unit per sale that did not lose. Zero in a cell that credited no gain. A Broker that withholds takes no more
    than this from the cell; a tax the plan sets aside may, and what is beyond it is ``reserve_outside_sales``."""
    currency = share.currency
    here = [sale for sale in charge.gain_sales if (sale.broker_id, sale.currency) == (share.broker_id, currency)]
    rounding = sum(1 for sale in here if sale.route_id in taxes.sales and taxes.sales[sale.route_id].loss == _EXACT_ZERO)
    return taxes.full_tax(here) + rounding * to_valuation(index, index.currency_quantum[currency], currency)


def reserve_outside_sales(index: ScenarioIndex, lines: TaxLines, orders: Iterable[ExactOrderEvaluation], quanta: Mapping[str, int]) -> int:
    """The minor units of declared tax set aside beyond what the sales of their own cell can owe, over every cell: the
    tie-break that keeps a reserve where its sales are (plan §9.16 of release 1.5)."""
    taxes = plan_taxes(index, lines, orders)
    outside = 0
    for charge in lines.charges:
        if charge.withheld:
            continue
        for share in charge.shares:
            unit = to_valuation(index, index.currency_quantum[share.currency], share.currency)
            outside += max(0, quanta[share.decision_id] - floor_units(own_gains_limit(index, charge, share, taxes), unit))
    return outside


def _split_units(units: int, weights: list[ExactRatio]) -> list[int]:
    """``units`` in whole parts proportional to ``weights``, adding up exactly; all to the first where nothing weighs."""
    total = sum(weights, _EXACT_ZERO)
    if total == _EXACT_ZERO:
        return [units if position == 0 else 0 for position in range(len(weights))]
    parts, given, reached = [], 0, _EXACT_ZERO
    for weight in weights:
        reached += weight
        ratio = reached / total * units
        until = ratio.numerator // ratio.denominator
        parts.append(until - given)
        given = until
    return parts


def _post_charge(index: ScenarioIndex, charge: TaxCharge, total: ExactRatio, quanta: Mapping[str, int], postings: list[ExactLedgerPosting]) -> dict[str, ExactRatio]:
    """Post one charge. Returned: what each currency paid, which for a Broker that withholds is what each of its cells did."""
    if charge.cell is not None:
        broker_id, currency = charge.cell
        rate = valuation_rate_of(index, currency)
        cells = [(charge.posting_id, broker_id, currency, total / rate)]
    else:
        cells = [(share.posting_id, share.broker_id, share.currency, index.currency_quantum[share.currency] * quanta[share.decision_id]) for share in charge.shares]
    paid: dict[str, ExactRatio] = {}
    for posting_id, broker_id, currency, exact in cells:
        refs = entity_refs(("broker", broker_id), ("currency", currency))
        paid[currency] = append_rounded_posting(postings, posting_id=posting_id, family=charge.family, broker_id=broker_id, currency=currency, exact_amount=exact, quantum=index.currency_quantum[currency], entity_refs=refs)
    return paid


def _attributed_tax(charge: TaxCharge, taxes: PlanTaxes) -> dict[str, ExactRatio]:
    """The exact tax of each gain of a charge, by route: its own outside a basket, its part of the basket's inside one."""
    owed = {sale.route_id: gain_tax(taxes.sales[sale.route_id]) for sale in charge.loose if sale.route_id in taxes.sales}
    for basket in charge.baskets:
        tax = taxes.baskets[(charge.scope_id, basket.basket_id)].tax
        members = [sale for sale in basket.gains if sale.route_id in taxes.sales]
        weight = taxes.full_tax(members)
        owed |= {sale.route_id: share_of_basket_tax(tax=tax, weight=gain_tax(taxes.sales[sale.route_id]), total_weight=weight) for sale in members}
    return owed


def _row_taxes(index: ScenarioIndex, charge: TaxCharge, taxes: PlanTaxes, owed: Mapping[str, ExactRatio], paid: Mapping[str, ExactRatio]) -> dict[str, ExactRatio]:
    """The tax each sale's row carries, posted, in its own currency.

    What a Broker withheld from a cell is split among the gains it credited there in whole minor units, so the rows add up to
    the ledger's column. What the plan sets aside may sit in another cell, or on another Broker: each row carries its own part
    rounded up, and the reserves say where the money is.
    """
    rows: dict[str, ExactRatio] = {}
    by_currency: dict[str, list[str]] = {}
    for sale in charge.gain_sales:
        if sale.route_id in owed:
            by_currency.setdefault(sale.currency, []).append(sale.route_id)
    for currency, route_ids in by_currency.items():
        quantum = index.currency_quantum[currency]
        if charge.withheld:
            units = paid[currency] / quantum
            # A sale that lost has weighed nothing and takes nothing, unless it is alone.
            order = sorted(route_ids, key=lambda route_id: taxes.sales[route_id].loss)
            parts = _split_units(units.numerator, [gain_tax(taxes.sales[route_id]) for route_id in order])
            rows |= {route_id: quantum * part for route_id, part in zip(order, parts, strict=True)}
        else:
            rows |= {route_id: quantum * ceil_to_quantum_units(owed[route_id] / valuation_rate_of(index, currency), quantum) for route_id in route_ids}
    return rows


def evaluate_taxes(
    scenario: ExactPlannerScenario,
    index: ScenarioIndex,
    quanta: Mapping[str, int],
    orders: tuple[ExactOrderEvaluation, ...],
    postings: list[ExactLedgerPosting],
) -> tuple[tuple[ExactOrderEvaluation, ...], tuple[ExactTaxScopeEvaluation, ...]]:
    """Post every tax of the plan and return its sales with theirs, and the account of each scope. Nothing for a plan without
    sales."""
    selling = {order.route_id: order for order in orders if order.side == "sell"}
    if not selling:
        return orders, ()
    lines = tax_lines(scenario, index)
    taxes = plan_taxes(index, lines, orders)
    fields: dict[str, dict[str, ExactRatio]] = {route_id: {} for route_id in selling}
    for route_id, order in selling.items():
        withheld = taxes.sales[route_id].foreign_withheld
        currency = order.native_currency
        fields[route_id]["exact_foreign_withholding"] = withheld
        fields[route_id]["posted_foreign_withholding"] = append_rounded_posting(
            postings,
            posting_id=f"foreign-withholding-tax:{route_id}",
            family="foreign_withholding_tax",
            broker_id=order.broker_id,
            currency=currency,
            exact_amount=withheld / valuation_rate_of(index, currency),
            quantum=index.currency_quantum[currency],
            entity_refs=entity_refs(("asset", order.asset_id), ("broker", order.broker_id), ("order_route", route_id)),
        )
    for charge in lines.charges:
        paid = _post_charge(index, charge, taxes.of(charge), quanta, postings)
        owed = _attributed_tax(charge, taxes)
        rows = _row_taxes(index, charge, taxes, owed, paid)
        for route_id, amount in owed.items():
            fields[route_id] |= {"exact_tax": amount, "posted_tax": rows.get(route_id, _EXACT_ZERO)}
    scopes = tuple(
        ExactTaxScopeEvaluation(
            broker_id=scope.broker_id,
            baskets=tuple(
                ExactTaxBasketEvaluation(
                    basket_id=line.basket_id,
                    result=taxes.baskets[(scope.broker_id, line.basket_id)],
                    gain_currencies=tuple(sorted({sale.currency for sale in line.gains if sale.route_id in taxes.sales and gain_tax(taxes.sales[sale.route_id]) > _EXACT_ZERO})),
                )
                for line in scope.baskets
            ),
            loose_gains=sum((taxes.sales[sale.route_id].taxed_gain for sale in scope.loose if sale.route_id in taxes.sales), _EXACT_ZERO),
            loose_tax=taxes.full_tax(scope.loose),
        )
        for scope in lines.scopes
    )
    return tuple(replace(order, **fields[order.route_id]) if order.route_id in fields else order for order in orders), scopes
