"""What the PAC's cash with no road to the plan lost, in the SCIP model (release 1.5, plan §9.60).

The exact replay leaves that loss out of the plan's costs: ``trapped_loss = max(0, T − V)`` (``evaluation.economics``), ``T``
the cash with no road and ``V`` what its cells, and its contributions, are worth at the end. The model needs it only where the
distance reads the plan's costs, with a cash that has a weight. ``T − V`` can be below zero: a cell with a capped route out is
counted whole, and a route can bring the plan's money in. The largest with zero is then not convex, and one binary picks the
side. Where ``V`` can never pass ``T``, or never fall below it, no binary is needed.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING

from backend.app.services.pac_allocator.constraints import CompiledVariables, ScenarioFacts, valuation_rate
from backend.app.services.pac_allocator.constraints.facts import as_float
from backend.app.services.pac_allocator.evaluation.keys import exact_decision_id
from backend.app.services.pac_allocator.evaluation.reachability import can_reach_target
from backend.app.services.pac_allocator.evaluation.scenario import build_scenario_index
from backend.app.services.pac_allocator.models import ExactAccountingEvaluation, ExactPlannerScenario
from backend.app.services.pac_allocator.numeric import ExactRatio

if TYPE_CHECKING:  # pragma: no cover - typing only, avoids a hard pyscipopt import for readers
    from pyscipopt import Expr, Model

    LinearTerm = float | Expr

# Below this, in the valuation currency, a bound is float noise on a zero.
_NOTHING = 1e-7
# SCIP takes a binary a millionth off a whole number (``numerics/feastol``): the other side of the switch leaks that much.
_BINARY_TOLERANCE = 1e-6


@dataclass(frozen=True, slots=True)
class StuckCash:
    """The PAC's cash with no road to a purchase or to a cash with a weight."""

    trapped: float  # T, in the valuation currency
    cells: frozenset[tuple[str, str]]
    # Per contribution: its routes into those cells, and what no route can take anywhere else (native currency).
    contributions: tuple[tuple[tuple[str, ...], float, str], ...]


def stuck_cash(scenario: ExactPlannerScenario, accounting: ExactAccountingEvaluation, cells: Mapping[tuple[str, str], object] | frozenset[tuple[str, str]]) -> StuckCash | None:
    """The stuck cash the distance has to know of: None in the Rebalancer, whose base holds every cash, without a cash with a
    weight, or with no stuck cash at all."""
    zero = ExactRatio(0)
    if scenario.product != "pac" or accounting.trapped_funding <= zero or not any(entry.weight > zero for entry in scenario.cash_entries):
        return None
    index = build_scenario_index(scenario)
    stuck = frozenset(cell for cell in cells if not can_reach_target(scenario, index, broker_id=cell[0], currency=cell[1], checkpoint=None))
    contributions = []
    for item in scenario.contributions:
        routes = [route for route in scenario.funding_routes if route.source_kind == "contribution" and route.source_id == item.contribution_id]
        inside = tuple(route.route_id for route in routes if (route.broker_id, route.currency) in stuck)
        elsewhere = sum((route.transfer_cap.amount for route in routes if route.route_id not in inside), zero)
        contributions.append((inside, as_float(max(zero, item.amount.amount - elsewhere)), item.amount.currency))
    return StuckCash(trapped=as_float(accounting.trapped_funding), cells=stuck, contributions=tuple(contributions))


def add_stuck_loss(model: Model, facts: ScenarioFacts, variables: CompiledVariables, stuck: StuckCash, cell_values: dict[tuple[str, str], LinearTerm]) -> tuple[LinearTerm, float]:
    """``trapped_loss`` as SCIP reads it, and how far above the truth its binary's tolerance can put it.

    The distance only grows with the plan's costs, so minimizing pushes this loss up to its largest: ``T − V`` where it is
    above zero. A contribution keeps ``max(alone, sent)`` in ``V``, what it sent into a stuck cell or what nothing else could
    take: that is convex on the side minimizing pushes, two linear rows and no binary.
    """
    final: LinearTerm = sum((cell_values[cell] for cell in sorted(stuck.cells) if cell in cell_values), 0.0)
    for at, (routes, alone, currency) in enumerate(stuck.contributions):
        rate = valuation_rate(facts, currency)
        sent = facts.currency_quantum[currency] * sum((variables.quanta[exact_decision_id("funding_transfer", route_id)] for route_id in routes), 0.0)
        _lowest, most = _range(sent)
        if alone > 0 and most > alone:
            kept: LinearTerm = model.addVar(vtype="C", lb=alone, ub=most, name=f"stuck_contribution:{at}")
            model.addCons(kept >= sent, name=f"stuck_contribution_sent:{at}")
        else:
            kept = max(alone, 0.0) if alone > 0 else sent
        final = final + rate * (kept - sent)
    missing = stuck.trapped - final
    lowest, highest = _range(missing)
    highest = min(highest, stuck.trapped)
    if highest <= _NOTHING:
        return 0.0, 0.0
    if lowest >= -_NOTHING:
        return missing, 0.0
    loss = model.addVar(vtype="C", lb=0.0, ub=highest, name="stuck_loss")
    side = model.addVar(vtype="B", name="stuck_loss_side")
    model.addCons(loss <= highest * side, name="stuck_loss_none")
    model.addCons(loss <= missing - lowest * (1 - side), name="stuck_loss_all")
    return loss, _BINARY_TOLERANCE * max(highest, -lowest)


def _range(expression: LinearTerm) -> tuple[float, float]:
    """The least and the most a linear expression can be over its variables' own bounds, each variable counted once."""
    if isinstance(expression, (int, float)):
        return float(expression), float(expression)
    lowest = highest = 0.0
    for term, factor in expression.terms.items():
        if not term.vartuple:
            lowest, highest = lowest + factor, highest + factor
            continue
        (variable,) = term.vartuple
        ends = (factor * variable.getLbOriginal(), factor * variable.getUbOriginal()) if factor else (0.0, 0.0)
        lowest, highest = lowest + min(ends), highest + max(ends)
    return lowest, highest
