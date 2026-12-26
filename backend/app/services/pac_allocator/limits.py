"""Limits on entries (V5, A3 of project 67): resolving them, and the three checks before the calculation.

An entry is an Asset or a cash cell (Broker and currency). Each can carry a minimum and a maximum on its final value, as an
amount in the valuation currency or as a share of the Tool's reference (decisioni M17); in the PAC the reference is the money
the plan can reach, ``accounting.fixed_reference`` (specification §15 n. 17, D7).

Everything here is pure arithmetic on the exact scenario and answers with the entries it names, never with text:

* ``resolve_scenario_limits`` turns every limit into an amount against a reference;
* ``check_minimum_above_maximum``, ``check_minimums_exceed_reference`` and ``check_maximum_below_current`` are the three checks
  of M1, each returning ``LimitProblem`` rows that say which entries are the cause (T12). The public issue codes and the
  request fields come with contract 2.0.0 (A4): the ``code`` strings here are the names that A4 will publish;
* ``limited_entries`` lists every entry that carries a limit, for the planner's «no solution» rule after the calculation (M20).

The three checks live here because ``pa/normalize`` already had more than a thousand lines when they were written;
``check_limits`` (``normalize/targets.py``) runs them and turns what they find into issues.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Literal

from backend.app.services.financial_math.valuation import price_per_unit
from backend.app.services.pac_allocator.evaluation.evaluator import build_exact_policy_view, evaluate_exact_candidate
from backend.app.services.pac_allocator.evaluation.limits import LimitEntry, ResolvedBounds, ResolvedLimits, entries_with_limits, limited_entries, plan_reference, resolve_limit, resolve_scenario_limits
from backend.app.services.pac_allocator.evaluation.reachability import converts_into, fx_decision_specs, source_reachability
from backend.app.services.pac_allocator.evaluation.scenario import ScenarioIndex, build_scenario_index, to_valuation
from backend.app.services.pac_allocator.models import CandidateActionVector, CandidateDecision, ExactCashEntry, ExactEvaluation, ExactPlannerScenario
from backend.app.services.pac_allocator.numeric import ExactRatio

__all__ = [
    "LimitEntry",
    "LimitProblem",
    "ResolvedBounds",
    "ResolvedLimits",
    "check_maximum_below_current",
    "check_minimum_above_maximum",
    "check_minimums_exceed_reference",
    "check_weighted_cash",
    "fixed_reference_of",
    "limited_entries",
    "other_cash_is_unreachable",
    "plan_reference_of",
    "resolve_limit",
    "resolve_scenario_limits",
    "trapped_cash_by_cell",
    "trapped_funding_of",
]

type CashWeightProblemCode = Literal["cash_weight_trapped", "cash_weight_unreachable"]
type ProblemCode = Literal["bound_min_above_max", "bounds_min_sum_exceeds_reference", "bound_max_below_current"]


@dataclass(frozen=True, slots=True)
class LimitProblem:
    """A check that failed and the entries that cause it, in the order of ``LimitEntry.key``.

    ``sums`` is set by the check on the sum of the minimums only (TL-4 of project 67): the sum it counted and the reference it
    compared it with, so the sentence the user reads carries the two figures the check used, whatever page shows it.
    """

    code: ProblemCode
    entries: tuple[LimitEntry, ...]
    sums: tuple[ExactRatio, ExactRatio] | None = None


def _zero_plan(scenario: ExactPlannerScenario) -> ExactEvaluation:
    """The exact replay of the do-nothing candidate: the reference and the trapped cash do not depend on any decision."""
    view = build_exact_policy_view(scenario, purpose="primary")
    candidate = CandidateActionVector(
        view_id=view.view_id,
        candidate_id="limits:reference",
        decisions=tuple(CandidateDecision(decision_id=access.decision_id, quanta=access.frozen_quanta if access.mode == "frozen_exact" else access.baseline_quanta) for access in view.decisions),
    )
    evaluation = evaluate_exact_candidate(scenario, view, candidate)
    if evaluation.accounting is None:
        raise ValueError("the do-nothing plan was refused by the candidate contract: the reference is unknown")
    return evaluation


def plan_reference_of(scenario: ExactPlannerScenario) -> ExactRatio:
    """The reference share limits read (specifica §15 n. 17), off the do-nothing plan: ``fixed_reference`` in the PAC, ``F``
    in the Rebalancer. Neither depends on any decision."""
    return plan_reference(scenario, _zero_plan(scenario).accounting)


def fixed_reference_of(scenario: ExactPlannerScenario) -> ExactRatio:
    """The reference of the PAC, ``accounting.fixed_reference``, read off the do-nothing plan's exact replay.

    It does not depend on any decision (specification §15 n. 17): the money already invested plus the funding the plan can
    reach, so the do-nothing candidate gives it whatever the limits say.
    """
    return _zero_plan(scenario).accounting.fixed_reference


def trapped_cash_by_cell(scenario: ExactPlannerScenario) -> dict[tuple[str, str], ExactRatio]:
    """The cash that is not money of the plan (``reachability.can_reach_target``), per (Broker, currency) cell, in the valuation
    currency.

    Trapped cash is outside ``fixed_reference`` (it cannot be spent) but it sits in its cell, so it counts toward that cell's
    final cash and honours a minimum on it (specification §15 n. 4). Contributions are not in any cell.
    """
    evaluation = _zero_plan(scenario)
    index = build_scenario_index(scenario)
    trapped: dict[tuple[str, str], ExactRatio] = {}
    for source in evaluation.funding_sources:
        if source.source_kind == "existing_cash" and source.source_broker_id is not None and source.structurally_trapped_amount > ExactRatio(0):
            key = (source.source_broker_id, source.currency)
            trapped[key] = trapped.get(key, ExactRatio(0)) + to_valuation(index, source.structurally_trapped_amount, source.currency)
    return trapped


def trapped_funding_of(scenario: ExactPlannerScenario) -> ExactRatio:
    """All the selected money outside the reference, cash and contributions, in the valuation currency."""
    return _zero_plan(scenario).accounting.trapped_funding


def check_weighted_cash(scenario: ExactPlannerScenario) -> tuple[tuple[CashWeightProblemCode, ExactCashEntry], ...]:
    """The cash weights the PAC refuses before the calculation (decision D1 of the 1.5 planner plan), each with its cell.

    * ``cash_weight_trapped``: beside the cell, in its currency or in one a conversion can bring into it, lies selected cash
      that no road takes to a purchase. It would fill the cell well over its share, and the plan would buy less to make up.
      Only where an Asset has a weight: with weights on cash alone there is no purchase to falsify, and the table shows the gap.
    * ``cash_weight_unreachable``: no selected money can get into the cell. The plan would buy more to make up for it.

    The first reads the purchases alone (``buys_only``): for the base that same cash is money of the plan, because it already
    is in a cash with a weight. The Rebalancer has neither case: its lanes join every pair of its Brokers. With no money
    selected at all there is nothing to place, so nothing to refuse.
    """
    weighted = [entry for entry in scenario.cash_entries if entry.weight > ExactRatio(0)]
    if scenario.product != "pac" or not weighted:
        return ()
    index = build_scenario_index(scenario)
    held = [cash for cash in scenario.existing_cash if cash.selected.amount > ExactRatio(0)]
    selected = {("existing_cash", cash.cash_id) for cash in held}
    selected |= {("contribution", item.contribution_id) for item in scenario.contributions if item.amount.amount > ExactRatio(0)}
    if not selected:
        return ()

    buys = any(entry.weight > ExactRatio(0) for entry in scenario.target_weights)

    def no_road(cash) -> bool:
        _, trapped = source_reachability(scenario, index, {}, source_kind="existing_cash", source_id=cash.cash_id, source_broker_id=cash.broker_id, source_currency=cash.selected.currency, remaining=cash.selected.amount, checkpoint=None, buys_only=True)
        return trapped > ExactRatio(0)

    problems: list[tuple[CashWeightProblemCode, ExactCashEntry]] = []
    for entry in weighted:
        beside = [cash for cash in held if cash.broker_id == entry.broker_id and converts_into(index, cash.selected.currency, entry.currency)]
        arrives = any(route.broker_id == entry.broker_id and route.transfer_cap.amount > ExactRatio(0) and (route.source_kind, route.source_id) in selected and converts_into(index, route.currency, entry.currency) for route in scenario.funding_routes)
        if buys and any(no_road(cash) for cash in beside):
            problems.append(("cash_weight_trapped", entry))
        elif not beside and not arrives:
            problems.append(("cash_weight_unreachable", entry))
    return tuple(problems)


def other_cash_is_unreachable(scenario: ExactPlannerScenario) -> bool:
    """Whether «all the cash» has a weight that no plan can honour: money can be in cash, and every cell it can be in has a target
    of its own (plan §9.59). The plan would then lose money up to twice the target without coming farther.

    A cell can hold money when some is selected there, when a sale credits it, or when a route, a transfer or a conversion the
    plan already has can bring it from one that can. A contribution can always stay where it is. Where no cell can hold
    money there is nothing to place, so nothing to refuse (as in ``check_weighted_cash``).
    """
    if scenario.other_cash_weight == ExactRatio(0) or any(item.amount.amount > ExactRatio(0) for item in scenario.contributions):
        return False
    index = build_scenario_index(scenario)
    cell_of = {cash.cash_id: (cash.broker_id, cash.selected.currency) for cash in scenario.existing_cash}
    holding = {(cash.broker_id, cash.selected.currency) for cash in scenario.existing_cash if cash.selected.amount > ExactRatio(0)}
    holding |= {(route.broker_id, index.assets[route.asset_id].quote.price.currency) for route in scenario.order_routes if route.side == "sell"}
    moves = [(cell_of[route.source_id], (route.broker_id, route.currency)) for route in scenario.funding_routes if route.source_kind == "existing_cash" and route.transfer_cap.amount > ExactRatio(0)]
    moves += [((lane.source_broker_id, lane.currency), (lane.destination_broker_id, lane.currency)) for lane in scenario.transfer_lanes]
    moves += [((spec.broker_id, spec.source_currency), (spec.broker_id, spec.destination_currency)) for spec in fx_decision_specs(scenario, index, None)]
    grown = True
    while grown:
        reached = {destination for source, destination in moves if source in holding}
        grown = not reached <= holding
        holding |= reached
    return bool(holding) and holding <= scenario.own_cash_cells


def check_minimum_above_maximum(scenario: ExactPlannerScenario, reference: ExactRatio) -> tuple[LimitProblem, ...]:
    """Check 1 (M1): one problem per entry whose minimum exceeds its maximum, the two resolved against ``reference``."""
    problems = []
    for entry, minimum, maximum in entries_with_limits(scenario):
        low, high = resolve_limit(minimum, reference), resolve_limit(maximum, reference)
        if low is not None and high is not None and low > high:
            problems.append(LimitProblem("bound_min_above_max", (entry,)))
    # The cash entries with limits alone are inside «all the cash»: their minimums together cannot pass its maximum. No stuck
    # cash is deducted, since it counts in both.
    high = None if scenario.other_cash is None else resolve_limit(scenario.other_cash.maximum, reference)
    inside = [(entry, resolve_limit(minimum, reference)) for entry, minimum, _ in entries_with_limits(scenario) if _inside_other_cash(scenario, entry) and minimum is not None]
    if high is not None and sum((low for _, low in inside), ExactRatio(0)) > high:
        problems.append(LimitProblem("bound_min_above_max", (*(entry for entry, _ in inside), LimitEntry("other_cash"))))
    return tuple(problems)


def _inside_other_cash(scenario: ExactPlannerScenario, entry: LimitEntry) -> bool:
    return scenario.other_cash is not None and entry.kind == "cash" and (entry.broker_id, entry.currency) not in scenario.own_cash_cells


def check_minimums_exceed_reference(scenario: ExactPlannerScenario, reference: ExactRatio, trapped_by_cell: dict[tuple[str, str], ExactRatio] | None = None, trapped_funding: ExactRatio = ExactRatio(0)) -> tuple[LimitProblem, ...]:
    """Check 2 (M1, T12): the minimums of all entries, Assets and cash cells, add up to more than ``reference``.

    One problem naming every entry that counts in the sum, with that sum and ``reference`` (``sums``), or none. The base is
    ``fixed_reference`` (D7). Cash that reaches no
    buy is outside it but sits in its cell (``trapped_cash_by_cell``), and can convert within its Broker: so for a cash cell
    only the part of the minimum above the trapped cash of its Broker, in its currency or in one a conversion can bring into
    it, counts, and a cell wholly covered by it is not named: a check before the calculation must never be stricter than
    reality. Without ``trapped_by_cell`` nothing is deducted.

    A cash entry with limits alone is inside «all the cash» where the request has it: of their minimums together and its own
    only the larger counts, and only the entries it comes from are named. From its own the whole ``trapped_funding`` is
    deducted, the contributions no route takes included: they are in that cash.
    """
    trapped = trapped_by_cell or {}
    index = build_scenario_index(scenario)

    def within_reach(broker_id: str, currency: str) -> ExactRatio:
        # The trapped cash of the same Broker in that currency, or in one a conversion can bring into it (SLIP of project 67:
        # the cash is the user's, and the limit too). One cash may be counted for two cells: lenient, never stricter.
        return sum((value for (held_broker, held), value in trapped.items() if held_broker == broker_id and converts_into(index, held, currency)), ExactRatio(0))

    counted = []
    for entry, minimum, _ in entries_with_limits(scenario):
        value = resolve_limit(minimum, reference)
        if value is None:
            continue
        if entry.kind == "cash":
            value = max(ExactRatio(0), value - within_reach(entry.broker_id, entry.currency))
        if entry.kind == "other_cash":
            value = max(ExactRatio(0), value - trapped_funding)
        if value > ExactRatio(0):
            counted.append((entry, value))
    inside = [item for item in counted if _inside_other_cash(scenario, item[0])]
    whole = [item for item in counted if item[0].kind == "other_cash"]
    covered = inside if whole and whole[0][1] > sum((value for _, value in inside), ExactRatio(0)) else whole
    counted = [item for item in counted if item not in covered]
    total = sum((value for _, value in counted), ExactRatio(0))
    if total > reference:
        return (LimitProblem("bounds_min_sum_exceeds_reference", tuple(entry for entry, _ in counted), (total, reference)),)
    return ()


def check_maximum_below_current(scenario: ExactPlannerScenario, index: ScenarioIndex, reference: ExactRatio) -> tuple[LimitProblem, ...]:
    """Check 3 (M1): an Asset's maximum is below what the plan already holds of it and sales are off.

    Holdings exist only outside the PAC (``ExactPlannerScenario`` refuses them there), so in a PAC this names nothing; it is
    here for the Rebalancer's «Invest only» (block B). Sales are off unless the policy is ``invest_and_sell``.
    """
    if scenario.policy == "invest_and_sell":
        return ()
    current_by_asset: dict[str, ExactRatio] = defaultdict(lambda: ExactRatio(0))
    for holding in scenario.holdings:
        asset = index.assets[holding.asset_id]
        unit = price_per_unit(asset.quote.price.amount, asset.quote.quote_base_quantity)
        current_by_asset[holding.asset_id] += to_valuation(index, holding.planning_quantity * unit, asset.quote.price.currency)
    problems = []
    for entry, _, maximum in entries_with_limits(scenario):
        high = resolve_limit(maximum, reference)
        if entry.kind == "asset" and high is not None and current_by_asset.get(entry.asset_id, ExactRatio(0)) > high:
            problems.append(LimitProblem("bound_max_below_current", (entry,)))
    return tuple(problems)
