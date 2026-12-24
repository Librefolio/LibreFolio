"""The idle cash of a PAC ends the plan as it started, but for its own conversions (``IDLE_CASH_KEPT``, release 1.5, plan §9.67).

One row per group of idle cells where something can be bought (``evaluation.idle_cash.idle_groups``): purchases, fees and what
leaves the group within the plan's money that is there or gets there. Both models write it, and with it every «no solution»:
were it the replay's alone, an impossible limit would end as «no plan found», which is no proof.
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

from backend.app.services.pac_allocator.constraints.cells import buy_cost, fx_credit
from backend.app.services.pac_allocator.constraints.facts import CompiledVariables, ScenarioFacts, as_float
from backend.app.services.pac_allocator.constraints.limits import _FLOAT_TIGHTENING, _floor, _tolerance_margin
from backend.app.services.pac_allocator.evaluation.idle_cash import IdleGroup, SplitContribution, idle_groups
from backend.app.services.pac_allocator.evaluation.keys import exact_decision_id
from backend.app.services.pac_allocator.evaluation.scenario import build_scenario_index, to_valuation
from backend.app.services.pac_allocator.models import ExactPlannerScenario
from backend.app.services.pac_allocator.numeric import ExactRatio
from backend.app.services.pac_allocator.posting_reserve import posting_reserves

if TYPE_CHECKING:  # pragma: no cover - typing only, avoids a hard pyscipopt import for readers
    from pyscipopt import Model, Variable

    from backend.app.services.pac_allocator.constraints.facts import LinearTerm


def add_idle_cash_constraints(model: Model, scenario: ExactPlannerScenario, facts: ScenarioFacts, variables: CompiledVariables, *, outer: bool = False) -> frozenset[str]:
    """Where only idle cash can be, the purchases and what leaves are held at zero, exactly and with no row: before the rows
    of the limits, which read the variables' boxes. Elsewhere ``idle_cash_kept:<group>``, prudent or wide as the cells' rows:
    the prudent model takes every posting at its worst rounding, the wide one (``outer``) at its exact amount.

    Returns the purchase routes held at zero, which the limits of an Asset leave out."""
    index = build_scenario_index(scenario)
    groups = idle_groups(scenario, index, None)
    reserve = {posting_id: as_float(amount) for posting_id, amount in posting_reserves(scenario).items()} if groups else {}
    held: set[str] = set()
    for group in groups:
        if group.holds_only_idle_cash:
            for route in group.buys:
                held.add(route.route_id)
                model.chgVarUb(variables.quanta[exact_decision_id("buy_quantum", route.route_id)], 0)
            for spec in group.fx_out:
                model.chgVarUb(variables.quanta[spec.decision_id], 0)
            continue
        _add_group_row(model, scenario, index, facts, variables, group, reserve, outer=outer)
    return frozenset(held)


def _add_group_row(model: Model, scenario: ExactPlannerScenario, index, facts: ScenarioFacts, variables: CompiledVariables, group: IdleGroup, reserve: dict[str, float], *, outer: bool) -> None:
    """``spent − brought ≤ own``, in quanta of the group's currency; with several, of the valuation currency.

    Postings are whole quanta of their currencies, which at the exact rates share a step (``steps`` of them make one unit): a
    plan is over by nothing or by a step at least. So the bound is exact while a step is larger than what SCIP's relative
    tolerance lets through; above that a margin covers it (``_tolerance_margin``, counted in steps). Only a purchase pays the
    margin: a plan that only moves what the roads can take spends no idle cash, and must be able to move it to the last cent.

    The margin has a cost: with more than 10^6 quanta of the plan's money there (10 000 €), a best plan that buys there and
    needs that money to the cent is out of the prudent model, and one up to one share of an Asset worse is called proven."""
    currencies = {currency for _broker, currency in group.cells}
    unit_of = scenario.valuation_currency if len(currencies) > 1 else next(iter(currencies))
    unit = to_valuation(index, index.currency_quantum[unit_of], unit_of)
    rate = {currency: to_valuation(index, ExactRatio(1), currency) / unit for currency in currencies}
    per_unit = {currency: as_float(value) for currency, value in rate.items()}
    steps = math.lcm(*((rate[currency] * index.currency_quantum[currency]).denominator for currency in currencies))
    own = sum((to_valuation(index, amount, currency) for currency, amount in group.own), ExactRatio(0)) / unit
    margin = 0.0 if outer else 2 * _tolerance_margin(_floor(max(own, ExactRatio(1)) * ExactRatio(steps))) / steps

    def moved(route) -> LinearTerm:
        return per_unit[route.currency] * facts.currency_quantum[route.currency] * variables.quanta[exact_decision_id("funding_transfer", route.route_id)]

    spent: LinearTerm = sum((moved(route) for route in group.funding_out), 0.0)
    brought: LinearTerm = sum((moved(route) for route in group.funding_in), 0.0)
    for route in group.buys:
        currency = facts.assets_by_id[route.asset_id]
        cost, kept = buy_cost(route, facts, variables, reserve)
        spent = spent + per_unit[currency] * (cost if outer else cost + kept)
        if margin:
            spent = spent + margin * variables.buy_active[route.route_id]
    for spec in group.fx_out:
        spent = spent + per_unit[spec.source_currency] * facts.currency_quantum[spec.source_currency] * variables.quanta[spec.decision_id]
    for spec in group.fx_in:
        credit, kept = fx_credit(spec, facts, variables, reserve)
        brought = brought + per_unit[spec.destination_currency] * (credit if outer else credit - kept)
    for item in group.split:
        share = _plan_share(model, scenario, facts, variables, item, outer=outer)
        if share is not None:
            brought = brought + per_unit[item.currency] * facts.currency_quantum[item.currency] * share

    model.addCons(spent - brought <= as_float(own), name=f"idle_cash_kept:{group.key}")


def _plan_share(model: Model, scenario: ExactPlannerScenario, facts: ScenarioFacts, variables: CompiledVariables, item: SplitContribution, *, outer: bool) -> Variable | None:
    """The plan's money in what a contribution idle in part sends into the group, ``max(0, sent − idle)`` at most, in quanta of
    its currency. The larger of the two is convex and the row wants it large, so a binary says whether the idle part is all
    there; a whole number of quanta keeps SCIP's tolerance on that binary from adding a cent. ``None`` where the routes
    cannot take more than the idle part."""
    quantum = facts.currency_quantum[item.currency]
    routes = [variables.quanta[exact_decision_id("funding_transfer", route_id)] for route_id in item.route_ids]
    (whole,) = [entry.amount.amount for entry in scenario.contributions if entry.contribution_id == item.contribution_id]
    idle = as_float(item.idle) / quantum
    most = math.floor(min(sum(variable.getUbOriginal() for variable in routes), as_float(whole) / quantum) - idle + _FLOAT_TIGHTENING)
    if most < 1:
        return None
    share = model.addVar(vtype="I", lb=0, ub=most, name=f"idle_cash_plan_share:{item.contribution_id}")
    past = model.addVar(vtype="B", name=f"idle_cash_past_idle:{item.contribution_id}")
    model.addCons(share <= most * past, name=f"idle_cash_share_past:{item.contribution_id}")
    model.addCons(share <= sum(routes, 0.0) - (idle if outer else idle + _tolerance_margin(idle)) * past, name=f"idle_cash_share_sent:{item.contribution_id}")
    return share
