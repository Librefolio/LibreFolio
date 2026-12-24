"""The ledger cells: every Broker x currency balance must stay non-negative, on continuous money less one minor unit of
reserve per rounded posting (row 6 of lot CR, both Tools since SLIP of project 67), and the guard that fails closed on a
rounded family this build does not model.
"""

from __future__ import annotations

from collections import defaultdict
from typing import TYPE_CHECKING

from backend.app.services.pac_allocator.constraints.facts import CompiledVariables, ScenarioFacts, as_float, order_active, order_fee, order_notional, order_quanta, orders_by_side, planning_fx_rate
from backend.app.services.pac_allocator.constraints.fees import _fee_variable_upper
from backend.app.services.pac_allocator.constraints.funding import _source_cash_cell
from backend.app.services.pac_allocator.constraints.pool import add_cash_pool_terms
from backend.app.services.pac_allocator.constraints.taxes import add_tax_terms
from backend.app.services.pac_allocator.evaluation.bounds import transfer_decision_id
from backend.app.services.pac_allocator.evaluation.keys import exact_decision_id
from backend.app.services.pac_allocator.evaluation.reachability import FxDecisionSpec
from backend.app.services.pac_allocator.ledger import (
    _ROUNDED_FAMILIES as LEDGER_ROUNDED_FAMILIES,  # single source of truth for which families are rounded
)
from backend.app.services.pac_allocator.models import ExactOrderRoute, ExactPlannerScenario
from backend.app.services.pac_allocator.posting_reserve import posting_reserves

if TYPE_CHECKING:  # pragma: no cover - typing only, avoids a hard pyscipopt import for readers
    from pyscipopt import Model

    from backend.app.services.pac_allocator.constraints.facts import LinearTerm


# --------------------------------------------------------------------------
# Ledger postings, rounded against the plan (Step3 §16.11)
# --------------------------------------------------------------------------


class LedgerPostingScopeError(ValueError):
    """Raised when this module cannot model a scenario's ledger postings
    faithfully: an unmodelled rounded family would actually be posted, or a
    family exists in ``ledger.py`` that we have no detector for. Always a
    loud failure, never a silent exact-expression fallback — that silent
    degradation is precisely what caused the Step3 §16.11 defect.
    """


# The rounded families this module actually builds SCIP terms for: all of them today (the taxes since PN-C2). A family added to
# the ledger and not here fails closed in the guard below, never silently planned as if it cost nothing.
_MODELLED_ROUNDED_FAMILIES: frozenset[str] = frozenset({"fx_credit", "buy_debit", "buy_fee", "gross_sell_credit", "sell_fee", "foreign_withholding_tax", "broker_withheld_tax", "self_reserved_tax"})


def _scenario_posts_buy(scenario: ExactPlannerScenario, facts: ScenarioFacts) -> bool:
    return any(route.side == "buy" for route in scenario.order_routes)


def _scenario_posts_sell(scenario: ExactPlannerScenario, facts: ScenarioFacts) -> bool:
    return any(route.side == "sell" for route in scenario.order_routes)


def _scenario_posts_foreign_withholding(scenario: ExactPlannerScenario, facts: ScenarioFacts) -> bool:
    return any(sale.can_gain and sale.foreign_rate > 0 for sale in facts.tax_lines.sales)


def _scenario_posts_withheld_tax(scenario: ExactPlannerScenario, facts: ScenarioFacts) -> bool:
    return any(charge.withheld for charge in facts.tax_lines.charges)


def _scenario_posts_reserved_tax(scenario: ExactPlannerScenario, facts: ScenarioFacts) -> bool:
    return any(not charge.withheld for charge in facts.tax_lines.charges)


def _scenario_posts_fx_credit(scenario: ExactPlannerScenario, facts: ScenarioFacts) -> bool:
    return bool(facts.fx_decisions)


# One detector per rounded family in ``ledger.py``. Keyed so that a family
# added there without a detector here trips ``_require_modelled_rounded_families``
# immediately instead of being silently ignored.
_ROUNDED_FAMILY_DETECTORS = {
    "fx_credit": _scenario_posts_fx_credit,
    "buy_debit": _scenario_posts_buy,
    "buy_fee": _scenario_posts_buy,
    "gross_sell_credit": _scenario_posts_sell,
    "sell_fee": _scenario_posts_sell,
    "foreign_withholding_tax": _scenario_posts_foreign_withholding,
    "broker_withheld_tax": _scenario_posts_withheld_tax,
    "self_reserved_tax": _scenario_posts_reserved_tax,
}


def _require_modelled_rounded_families(scenario: ExactPlannerScenario, facts: ScenarioFacts) -> None:
    """Fail closed rather than degrade silently.

    Two distinct ways to be wrong, both errors: (1) ``ledger.py`` grew a
    rounded family we cannot even detect, so we cannot know whether this
    scenario posts it; (2) this scenario really does post a rounded family we
    do not model, which would otherwise be summed as an exact expression and
    reintroduce the §16.11 defect in a surface nobody is watching.
    """
    undetectable = set(LEDGER_ROUNDED_FAMILIES) - set(_ROUNDED_FAMILY_DETECTORS)
    if undetectable:
        raise LedgerPostingScopeError(f"ledger.py declares rounded posting families with no detector here: {sorted(undetectable)}; add a detector before compiling any scenario")
    posted = {family for family, detect in _ROUNDED_FAMILY_DETECTORS.items() if family in LEDGER_ROUNDED_FAMILIES and detect(scenario, facts)}
    unmodelled = posted - _MODELLED_ROUNDED_FAMILIES
    if unmodelled:
        raise LedgerPostingScopeError(f"this {scenario.product}/{scenario.policy} scenario posts rounded ledger families this build does not model: {sorted(unmodelled)}")


def add_ledger_balance_constraints(
    model: Model,
    scenario: ExactPlannerScenario,
    facts: ScenarioFacts,
    variables: CompiledVariables,
    reserves_by_cell: dict[tuple[str, str], list[LinearTerm]] | None = None,
    *,
    outer: bool = False,
) -> dict[tuple[str, str], list[LinearTerm]]:
    """``NO_SHORT_OR_LEVERAGE`` folding in ``FX_SOURCE_CASH``: every
    Broker×currency ledger cell's final spendable balance must stay >= 0.

    The Rebalancer's cell is the lowest cash the replay can post (each posting less its reserve, row 6), so the row is
    prudent: it may refuse a plan whose rounding would have left the cash at zero. ``outer`` (lot ZB of project 67) writes
    the row on the highest cash instead, the cell with its reserves back in: the outer model holds every plan the replay
    could accept, and only its «infeasible» is a proof (``planner.plan_exact_scenario``).

    Mirrors ``ledger.reconcile_broker_ledgers``'s
    ``final_spendable = initial_selected + funding_in + fx_credit +
    gross_sell_credit - funding_out - fx_debit - buy_debit - buy_fee -
    sell_fee - foreign_withholding_tax - broker_withheld_tax -
    self_reserved_tax``. A sale brings its gross proceeds in and takes its fee
    out of its quote currency's cell; the taxes of the plan follow, each out of
    the cell it is paid from (``constraints.taxes``).

    **The cell sums continuous amounts, each rounded posting less its reserve.** ``ledger.py``'s ``_ROUNDED_FAMILIES``
    are posted to the currency quantum against the plan (a credit floored, a debit ceiled); the model takes each one's
    exact amount less one minor unit where it can round (``posting_reserve``), so a plan it holds never ends a cell short
    after rounding (specification §16.6, §17.3). The price is prudence: a plan that would spend the cash to the last cent
    through a rounded posting may be refused, and the replay's rounding top-ups stay the safety net. Until SLIP of
    project 67 the PAC posted ``fx_credit``/``buy_debit``/``buy_fee`` through integer ``units`` rows instead (Step3
    §16.11); SLIP-0 §6.3 retired them.
    Returns the terms of every cell (A3: V5 on cash reads the same sums), by (Broker, currency).

    ``initial_selected``/``funding_in``/``funding_out``/``fx_debit``
    are exact-flow families (``ledger.py``'s ``_EXACT_FLOW_FAMILIES``) and are
    summed unrounded, which is correct.
    """
    _require_modelled_rounded_families(scenario, facts)
    cells: dict[tuple[str, str], list[LinearTerm]] = defaultdict(list)
    # The money is continuous, each posting less its reserve (row 6 of lot CR, ``posting_reserve``), in both Tools (SLIP).
    reserve = {posting_id: as_float(amount) for posting_id, amount in posting_reserves(scenario).items()}

    for cash in scenario.existing_cash:
        cells[(cash.broker_id, cash.selected.currency)].append(as_float(cash.selected.amount))

    for route in scenario.funding_routes:
        amount_expr = facts.currency_quantum[route.currency] * variables.quanta[exact_decision_id("funding_transfer", route.route_id)]
        cells[(route.broker_id, route.currency)].append(amount_expr)
        source_cell = _source_cash_cell(scenario, route.source_kind, route.source_id)
        if source_cell is not None:
            cells[source_cell].append(-amount_expr)

    for route in orders_by_side(scenario):
        add_terms = _add_buy_terms if route.side == "buy" else _add_sell_terms
        add_terms(model, route, facts, variables, cells, reserve, reserves_by_cell)

    add_tax_terms(model, scenario, facts, variables, cells, reserve, reserves_by_cell, outer=outer)

    for spec in facts.fx_decisions:
        _add_fx_terms(model, spec, facts, variables, cells, reserve, reserves_by_cell)

    # Transfers between Brokers (A2): exact flows, as funding is, out of the source cell and into the destination cell.
    if variables.pool is not None:
        # The Rebalancer's cash rule (lot CR of project 67): one signed balance per cell instead of the lanes.
        add_cash_pool_terms(model, scenario, facts, variables, cells)
    else:
        for lane in scenario.transfer_lanes:
            moved = facts.currency_quantum[lane.currency] * variables.quanta[transfer_decision_id(lane)]
            cells[(lane.source_broker_id, lane.currency)].append(-moved)
            cells[(lane.destination_broker_id, lane.currency)].append(moved)

    for (broker_id, currency), terms in cells.items():
        kept = (reserves_by_cell or {}).get((broker_id, currency), []) if outer else []
        _add_nonnegative_row(model, sum(terms) + sum(kept, 0.0), f"ledger_nonnegative:{broker_id}:{currency}")
    return cells


def _add_nonnegative_row(model: Model, balance, name: str) -> None:
    """``balance ≥ 0``. A cell no decision touches (SLIP of project 67) has a constant balance, which SCIP refuses as a row:
    true, it needs no row; false, the model is infeasible by name. Only selected cash, never negative, is such a cell today."""
    if not isinstance(balance, (int, float)):
        model.addCons(balance >= 0, name=name)
    elif balance < 0:
        model.addCons(model.addVar(lb=0.0, ub=0.0, name=f"constant:{name}") >= 1, name=name)


def _add_buy_terms(model: Model, route: ExactOrderRoute, facts: ScenarioFacts, variables: CompiledVariables, cells: dict, reserve: dict[str, float], reserves_by_cell: dict | None = None) -> None:
    """A buy's cost and fee out of its quote currency's cell, continuous less their reserve."""
    quote_currency = facts.assets_by_id[route.asset_id]
    cost, kept = buy_cost(route, facts, variables, reserve)
    cells[(route.broker_id, quote_currency)].append(-(cost + kept))
    if reserves_by_cell is not None:
        reserves_by_cell[(route.broker_id, quote_currency)].append(kept)


def buy_cost(route: ExactOrderRoute, facts: ScenarioFacts, variables: CompiledVariables, reserve: dict[str, float]) -> tuple[LinearTerm, LinearTerm]:
    """What a buy takes out of its quote currency's cell, notional and fee, exact; and the reserve of its postings."""
    capability = facts.capability_by_key[(route.broker_id, route.capability_id)]
    order_step = as_float(capability.order_step)
    decision = variables.quanta[exact_decision_id("buy_quantum", route.route_id)]
    measure = order_step * decision
    notional_expr = order_notional(facts, route, capability, measure)
    notional_upper = order_notional(facts, route, capability, order_step * decision.getUbOriginal())

    fee_upper = _fee_variable_upper(facts, route, capability, notional_upper)
    # A buy happens exactly when its binary is on (``order_active_floor``: at least one step); its fee only where the schedule
    # can charge (``fee_upper > 0``). Each takes its reserve with it.
    if fee_upper > 0:
        _require_fee_on_every_order(facts, route)
    active = variables.buy_active[route.route_id]
    kept = reserve[f"buy-debit:{route.route_id}"] * active + (reserve[f"buy-fee:{route.route_id}"] * active if fee_upper > 0 else 0.0)
    return notional_expr + variables.buy_fee[route.route_id], kept


def _add_sell_terms(model: Model, route: ExactOrderRoute, facts: ScenarioFacts, variables: CompiledVariables, cells: dict, reserve: dict[str, float], reserves_by_cell: dict | None = None) -> None:
    """A sale's gross proceeds into its quote currency's cell and its fee out of it, continuous, each less its reserve: the
    proceeds come in one minor unit lower where they can round, the fee goes out one higher. A fee above the proceeds takes
    the rest from the cell's other cash, as in the replay. ``SELL_CREDIT_POSITIVE``: a sale that happens credits at least one
    minor unit, so its floor posts something, as for a conversion."""
    quote_currency = facts.assets_by_id[route.asset_id]
    capability = facts.capability_by_key[(route.broker_id, route.capability_id)]
    order_step = as_float(capability.order_step)
    decision = order_quanta(variables, route)
    gross = order_notional(facts, route, capability, order_step * decision)
    fee_upper = _fee_variable_upper(facts, route, capability, order_notional(facts, route, capability, order_step * decision.getUbOriginal()))
    if fee_upper > 0:
        _require_fee_on_every_order(facts, route)
    active = order_active(variables, route)
    model.addCons(gross >= facts.currency_quantum[quote_currency] * active, name=f"sell_credit_positive:{route.route_id}")
    kept = reserve[f"gross-sell-credit:{route.route_id}"] * active + (reserve[f"sell-fee:{route.route_id}"] * active if fee_upper > 0 else 0.0)
    cells[(route.broker_id, quote_currency)].append(gross - order_fee(variables, route) - kept)
    if reserves_by_cell is not None:
        reserves_by_cell[(route.broker_id, quote_currency)].append(kept)


def _require_fee_on_every_order(facts: ScenarioFacts, route: ExactOrderRoute) -> None:
    """The fee's reserve rides on the order's binary, so a schedule that can charge must charge every active order a positive
    exact fee: then the model (reserve on the binary) and the replay (reserve on a positive amount) agree. ``fixed +
    clamp(rate × notional, minimum, cap)`` does so whenever its upper bound is positive; a schedule that could be zero for
    some active orders and positive for others would break it. None exists today: fail closed if one ever does."""
    schedule = facts.fee_by_key[(route.broker_id, route.fee_schedule_id)]
    if schedule.fixed_fee.amount > 0 or schedule.minimum_fee.amount > 0 or schedule.proportional_rate > 0:
        return
    raise LedgerPostingScopeError(f"fee schedule {route.fee_schedule_id} can charge some active orders of route {route.route_id} and not others")


def _add_fx_terms(model: Model, spec: FxDecisionSpec, facts: ScenarioFacts, variables: CompiledVariables, cells: dict, reserve: dict[str, float], reserves_by_cell: dict | None = None) -> None:
    """A conversion: its exact debit out of the source cell, its credit into the destination cell, continuous less its
    reserve."""
    cells[(spec.broker_id, spec.source_currency)].append(-_fx_debit(spec, facts, variables))
    credit, kept = fx_credit(spec, facts, variables, reserve)
    # ``FX_CREDIT_POSITIVE``: a conversion that happens credits at least one minor unit, so its floor posts something. Its
    # binary is on exactly when it happens (``move_active``), and the credit comes in less its reserve.
    active = variables.fx_active[spec.decision_id]
    model.addCons(credit >= facts.currency_quantum[spec.destination_currency] * active, name=f"fx_credit_positive:{spec.key}")
    cells[(spec.broker_id, spec.destination_currency)].append(credit - kept)
    if reserves_by_cell is not None:
        reserves_by_cell[(spec.broker_id, spec.destination_currency)].append(kept)


def _fx_debit(spec: FxDecisionSpec, facts: ScenarioFacts, variables: CompiledVariables) -> LinearTerm:
    return facts.currency_quantum[spec.source_currency] * variables.quanta[spec.decision_id]


def fx_credit(spec: FxDecisionSpec, facts: ScenarioFacts, variables: CompiledVariables, reserve: dict[str, float]) -> tuple[LinearTerm, LinearTerm]:
    """What a conversion brings into its destination cell, exact; and the reserve of that posting."""
    credit = _fx_debit(spec, facts, variables) * planning_fx_rate(facts, spec.source_currency, spec.destination_currency)
    return credit, reserve[f"fx-credit:{spec.key}"] * variables.fx_active[spec.decision_id]
