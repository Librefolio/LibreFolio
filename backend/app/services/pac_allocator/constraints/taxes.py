"""The taxes of the sales in the SCIP model (PN-C2 of release 1.5; REB specification §8.5 of project 67).

Which sales meet in which basket, and which cells may pay, is ``evaluation.tax_lines``'s; the replay applies
``financial_math/taxes.py`` to the same structure. Here the same amounts are written as linear rows, and every one of them has
ONE value for given sales, pushed from below and from above. A tax that could sit above its formula would be an advantage
wherever a plan wants less cash (a cell over its target or its maximum, «Target first»), and the replay would then refuse
the plan or find another. So:

- the gain of a sale is linear in its quantity and its fee. Where the data already say its sign, the gain or the loss is that
  expression. Otherwise two variables hold them, and one binary keeps them from being positive together: a gain set free of its
  loss could feed a loss into another basket;
- the tax of a basket is its weighted gains less its weighted losses, never below zero: one binary picks the side, only
  where a loss can reach the basket;
- a tax with one possible cell leaves it, less the rounding reserve of its one posting; a tax with more is paid by integer
  shares, which must cover it.

Where a tax may fall between two minor units, the row that covers it asks a hair more than it, above SCIP's feasibility
tolerance, so that the exact replay finds it covered; the wide model (``outer``) asks exactly the tax.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from backend.app.services.pac_allocator.constraints.facts import CompiledVariables, ScenarioFacts, as_float, order_active, order_fee, order_measure_expr, order_notional, order_prices, valuation_rate
from backend.app.services.pac_allocator.constraints.fees import _fee_variable_upper
from backend.app.services.pac_allocator.evaluation.tax_lines import TaxBasketLine, TaxCharge, TaxedSale, TaxShare
from backend.app.services.pac_allocator.models import ExactOrderRoute, ExactPlannerScenario

if TYPE_CHECKING:  # pragma: no cover - typing only, avoids a hard pyscipopt import for readers
    from pyscipopt import Model, Variable

    from backend.app.services.pac_allocator.constraints.facts import LinearTerm

# Twice SCIP's feasibility tolerance, which is relative to the constant side of a row above one. SCIP's presolve may move fixed
# amounts into that side, so on large ones a plan can still miss a tax by a cent: the replay refuses it, as any other row's.
_FLOAT_TIGHTENING = 2e-6


@dataclass(frozen=True, slots=True)
class _SaleTerms:
    """A sale in the tax rows. ``may_gain`` is one where the sale may have gained, zero where it did not."""

    gain: LinearTerm
    loss: LinearTerm
    active: LinearTerm
    may_gain: LinearTerm


def _sale_terms(model: Model, facts: ScenarioFacts, variables: CompiledVariables, route: ExactOrderRoute, sale: TaxedSale) -> _SaleTerms:
    """The gain and the loss of a sale in the valuation currency; both zero when it does not happen."""
    capability = facts.capability_by_key[(route.broker_id, route.capability_id)]
    measure = order_measure_expr(facts, variables, route)
    quantity = measure if capability.kind == "whole_quantity" else measure / order_prices(facts, route)[1]
    result = (order_notional(facts, route, capability, measure) - order_fee(variables, route)) * valuation_rate(facts, sale.currency) - quantity * as_float(sale.unit_cost)
    active = order_active(variables, route)
    if not sale.can_lose:
        return _SaleTerms(gain=result, loss=0.0, active=active, may_gain=active)
    if not sale.can_gain:
        return _SaleTerms(gain=0.0, loss=-result, active=active, may_gain=0.0)
    most, least = as_float(sale.maximum_gain), as_float(sale.minimum_gain)
    gain = model.addVar(vtype="C", lb=0.0, ub=most, name=f"sale_gain:{sale.route_id}")
    loss = model.addVar(vtype="C", lb=0.0, ub=-least, name=f"sale_loss:{sale.route_id}")
    gains = model.addVar(vtype="B", name=f"sale_gains:{sale.route_id}")
    model.addCons(gain - loss == result, name=f"sale_result:{sale.route_id}")
    model.addCons(gain <= most * gains, name=f"sale_gain_side:{sale.route_id}")
    model.addCons(loss <= -least * (1 - gains), name=f"sale_loss_side:{sale.route_id}")
    model.addCons(gains <= active, name=f"sale_gains_active:{sale.route_id}")
    return _SaleTerms(gain=gain, loss=loss, active=active, may_gain=gains)


def _basket_tax(model: Model, charge: TaxCharge, basket: TaxBasketLine, terms: dict[str, _SaleTerms]) -> LinearTerm:
    """``max(weighted gains − weighted losses − weighted carried losses, 0)``: linear where nothing can offset, zero where the
    carried losses cover every gain, one binary otherwise."""
    won = sum((as_float(sale.gain_weight) * terms[sale.route_id].gain for sale in basket.gains), 0.0)
    losing = [sale for sale in basket.losses if sale.loss_weight > 0]
    if not losing and basket.carried_weight == 0:
        return won
    most = as_float(basket.maximum_tax - basket.carried_weight)
    if most <= 0:
        return 0.0
    owed = won - sum((as_float(sale.loss_weight) * terms[sale.route_id].loss for sale in losing), 0.0) - as_float(basket.carried_weight)
    unused = as_float(basket.carried_weight - sum((sale.loss_weight * sale.minimum_gain for sale in losing), basket.carried_weight * 0))
    name = f"{'declared' if charge.scope_id is None else charge.scope_id}:{basket.basket_id}"
    tax = model.addVar(vtype="C", lb=0.0, ub=most, name=f"basket_tax:{name}")
    taxed = model.addVar(vtype="B", name=f"basket_taxed:{name}")
    model.addCons(tax >= owed, name=f"basket_tax_covers:{name}")
    model.addCons(tax <= most * taxed, name=f"basket_tax_zero:{name}")
    model.addCons(tax <= owed + unused * (1 - taxed), name=f"basket_tax_upper:{name}")
    return tax


def _any_active(model: Model, charge: TaxCharge, terms: dict[str, _SaleTerms]) -> LinearTerm:
    """One exactly when a sale this charge may tax happens: what the rounding reserve of its posting rides on."""
    actives = [terms[sale.route_id].active for sale in charge.gain_sales]
    if len(actives) == 1:
        return actives[0]
    some = model.addVar(vtype="B", name=f"tax_possible:{charge.posting_id}")
    for sale in charge.gain_sales:
        model.addCons(some >= terms[sale.route_id].active, name=f"tax_possible_on:{charge.posting_id}:{sale.route_id}")
    model.addCons(some <= sum(actives), name=f"tax_possible_off:{charge.posting_id}")
    return some


def _add_share_rows(model: Model, facts: ScenarioFacts, variables: CompiledVariables, charge: TaxCharge, total: LinearTerm, terms: dict[str, _SaleTerms], cells: dict, margin: float, *, outer: bool) -> None:
    """``TAX_SHARES_COVER`` and ``TAX_SHARE_WITHIN_GAINS``: whole minor units out of the chosen cells, together at least the
    tax and less than one unit per cell over it."""
    unit = {share.decision_id: facts.currency_quantum[share.currency] * valuation_rate(facts, share.currency) for share in charge.shares}
    paid = sum(unit[share.decision_id] * variables.quanta[share.decision_id] for share in charge.shares)
    # Shares short of the tax miss it by a step at least: above twice the margin, SCIP cannot take one for the other.
    tightening = 0.0 if outer or as_float(facts.shared_tax_steps[charge.key]) > 2 * margin else min(margin, min(unit.values()) / 2)
    owed = model.addVar(vtype="B", name=f"tax_owed:{charge.key}")
    model.addCons(total <= as_float(charge.maximum_tax) * owed, name=f"tax_owed_on:{charge.key}")
    model.addCons(paid >= total + tightening * owed, name=f"tax_shares_cover:{charge.key}")
    model.addCons(paid <= total + sum(unit.values()) - tightening, name=f"tax_shares_upper:{charge.key}")
    for share in charge.shares:
        cells[(share.broker_id, share.currency)].append(-facts.currency_quantum[share.currency] * variables.quanta[share.decision_id])
        here = [sale for sale in charge.gain_sales if (sale.broker_id, sale.currency) == (share.broker_id, share.currency)]
        full = sum(as_float(sale.gain_weight) * terms[sale.route_id].gain for sale in here)
        if not charge.withheld:
            variables.reserve_outside[share.decision_id] = _outside_own_gains(model, variables, share, here, full / unit[share.decision_id], terms)
            continue
        rounding = (unit[share.decision_id] - tightening) * sum(terms[sale.route_id].may_gain for sale in here)
        model.addCons(unit[share.decision_id] * variables.quanta[share.decision_id] <= full + rounding, name=f"tax_share_within_gains:{share.decision_id}")


def _outside_own_gains(model: Model, variables: CompiledVariables, share: TaxShare, here: list[TaxedSale], owed_units: LinearTerm, terms: dict[str, _SaleTerms]) -> Variable:
    """The minor units a declared share sets aside beyond what the sales of its own cell can owe (``evaluation.taxes.
    own_gains_limit``): a preference, where a Broker that withholds has a rule. Its row asks no tightening: the tax of round
    amounts sits exactly on it, and there the replay counts nothing outside."""
    if not here:
        return variables.quanta[share.decision_id]
    outside = model.addVar(vtype="I", lb=0, ub=share.upper_quanta, name=f"reserve_outside:{share.decision_id}")
    model.addCons(outside >= variables.quanta[share.decision_id] - owed_units - sum(terms[sale.route_id].may_gain for sale in here), name=f"reserve_outside_covers:{share.decision_id}")
    return outside


def add_tax_terms(model: Model, scenario: ExactPlannerScenario, facts: ScenarioFacts, variables: CompiledVariables, cells: dict, reserve: dict[str, float], reserves_by_cell: dict | None = None, *, outer: bool = False) -> None:
    """Every tax out of the cell it leaves: the foreign withholding from the cell of its sale, each charge from its own cell or
    from the cells of its shares. A scenario whose sales owe nothing gets no row."""
    lines = facts.tax_lines
    taxed = {sale.route_id for charge in lines.charges for sale in (*charge.gain_sales, *(sale for basket in charge.baskets for sale in (*basket.gains, *basket.losses)))}
    foreign = [sale for sale in lines.sales if sale.can_gain and sale.foreign_rate > 0]
    taxed |= {sale.route_id for sale in foreign}
    routes = {route.route_id: route for route in scenario.order_routes}
    terms = {sale.route_id: _sale_terms(model, facts, variables, routes[sale.route_id], sale) for sale in lines.sales if sale.route_id in taxed}

    def leave(cell: tuple[str, str], native: LinearTerm, posting_id: str, on: LinearTerm) -> None:
        kept = reserve[posting_id] * on
        cells[cell].append(-native - kept)
        if reserves_by_cell is not None:
            reserves_by_cell[cell].append(kept)

    for sale in foreign:
        leave((sale.broker_id, sale.currency), as_float(sale.foreign_rate) / valuation_rate(facts, sale.currency) * terms[sale.route_id].gain, sale.foreign_posting_id, terms[sale.route_id].active)
    for charge in lines.charges:
        total = sum((as_float(sale.gain_weight) * terms[sale.route_id].gain for sale in charge.loose), 0.0) + sum((_basket_tax(model, charge, basket, terms) for basket in charge.baskets), 0.0)
        if charge.cell is not None:
            on = _any_active(model, charge, terms) if reserve[charge.posting_id] > 0 else 0.0
            leave(charge.cell, total / valuation_rate(facts, charge.cell[1]), charge.posting_id, on)
        else:
            _add_share_rows(model, facts, variables, charge, total, terms, cells, _row_margin(facts, charge, routes), outer=outer)


def _row_margin(facts: ScenarioFacts, charge: TaxCharge, routes: dict[str, ExactOrderRoute]) -> float:
    """What the tax of a charge may miss by SCIP's tolerance: the constants of the rows it goes through, which are the carried
    losses and the fees of its sales, each at its weight."""
    scale = 1.0 + sum(as_float(basket.carried_weight) for basket in charge.baskets)
    weights = {sale.route_id: max(as_float(sale.gain_weight), as_float(sale.loss_weight)) for sale in (*charge.gain_sales, *(sale for basket in charge.baskets for sale in basket.losses))}
    for route_id, weight in weights.items():
        route = routes[route_id]
        capability = facts.capability_by_key[(route.broker_id, route.capability_id)]
        schedule = facts.fee_by_key[(route.broker_id, route.fee_schedule_id)]
        # The fee's rows carry its fixed and minimum parts and its cap, never the proportional one.
        notional = 0.0 if schedule.maximum_fee is None else as_float(schedule.maximum_fee.amount) / max(as_float(schedule.proportional_rate), 1e-12)
        scale += weight * valuation_rate(facts, facts.assets_by_id[route.asset_id]) * _fee_variable_upper(facts, route, capability, notional)
    return _FLOAT_TIGHTENING * scale
