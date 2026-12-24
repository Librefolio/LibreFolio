"""Objective-stage builders for the planner's SCIP compiler (Step 3).

One cascade for both Tools (B2 of project 67; the PAC since SLIP, which retired the PAC's five stages ``fixed_l2``,
``shortfall``, ``route_priority``, ``explicit_cost``, ``active_order_rows``): one score ``J`` (SCIP minimizes ``λ·D/R + C``)
or the «Target first» chain ``D`` then ``C``, then ``operation_count``, ``reserve_outside_sales`` (only where a
declared tax has a choice of cells), ``route_priority`` and the canonical vector as tie-breaks (``_rebalancer_cascade``).
``R`` is ``evaluation.limits.plan_reference``: ``F`` in the Rebalancer, the reachable cash ``fixed_reference`` in the PAC.
The canonical vector is ``view.tie_breaks[0].decision_ids``, read directly off the view rather than re-derived, per the same
public-contract-only discipline as the exhaustive oracle of the test tree.

Each builder returns an ``ObjectiveStage`` (a name plus the linear/quadratic
SCIP expression to *minimize* for that stage). The actual lexicographic
re-optimization loop (solve stage N, pin its optimum, move to stage N+1) is
``solver.py``'s job (Step3 Stage 3) — this module only produces the ordered
list of stage expressions, mirroring ``objective_value_map``'s formulas one
for one so that a stage's SCIP-reported value and the Decimal-exact replay
value agree up to the float/exact projection error.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from fractions import Fraction
from typing import TYPE_CHECKING

from backend.app.services.pac_allocator.constraints import (
    CompiledVariables,
    ScenarioFacts,
    valuation_rate,
)
from backend.app.services.pac_allocator.constraints.facts import as_float, asset_final_value_exprs, order_active, orders_by_side
from backend.app.services.pac_allocator.evaluation.keys import exact_decision_id
from backend.app.services.pac_allocator.models import ExactPlannerScenario, ExactPolicyView, ExactTargetFidelity
from backend.app.services.pac_allocator.stuck_cash import StuckCash, add_stuck_loss

if TYPE_CHECKING:  # pragma: no cover - typing only, avoids a hard pyscipopt import for readers
    from pyscipopt import Expr, Model

    LinearTerm = float | Expr

__all__ = [
    "ObjectiveInputs",
    "ObjectiveStage",
    "build_canonical_tie_stages",
    "build_objective_cascade",
    "build_route_priority_stage",
    "compute_objective_inputs",
]


# SCIP checks a nonlinear row ``residual_sq >= residual**2`` with an ABSOLUTE tolerance (numerics/feastol, 1e-6): each row
# can sit that much below the truth. A stage declares its band from its own rows (D3 of the step-2 plan of project 67).
_QUADRATIC_ROW_TOLERANCE = 1e-6

# «Target first» minimizes D/F, a small number (0.012 on an ordinary portfolio) spread over orders of 100 000 steps of a cent.
# SCIP solves its relaxations up to 1e-7 per step (numerics/dualfeastol): written as it is, one came back «optimal» at 0.0131
# when its optimum was 0, and became a false lower bound (release 1.5). In thousandths the same tolerance weighs a thousand
# times less. Tightening the tolerance instead slowed every other plan, and SCIP 10.0 filled the log with warnings.
# Ordinary PACs, 900 to 3 000 € in cents, closed on a worse plan the same way, by 1.24 € at most (23/12/2026): they count in
# thousandths too, from ``FINE_DISTANCE_STEPS`` up.
_DISTANCE_UNITS = 1000

# From this many steps of its largest order up, a PAC «Target first» counts its distance in thousandths and proves it twice
# (``proves_distance_twice``). Below, as with orders in whole shares, no search was seen closing on a worse plan, and the
# second proof would only cost: 2 ETFs on two Brokers, one deposit of 3 000 € in whole shares, went from 11 to 21 s.
FINE_DISTANCE_STEPS = 10_000

# The PAC's second proof (``solver._prove_again``) counts finer still. In thousandths three searches of the PAC still closed on
# a worse plan, by up to 0.14 €. This factor for the whole search, instead, lost too many proofs: ten ETFs on one Broker at
# 3 000 € closed 2 times of 40 in 8 s, against 39.
_SECOND_PROOF_UNITS = 100_000


@dataclass(frozen=True, slots=True)
class ObjectiveStage:
    """One cascade stage: minimize ``expression`` before moving to the next.

    ``scale``: SCIP minimizes ``scale ×`` the exact value of the view's objective (D2 of the step-2 plan of project 67): the
    Rebalancer's ``plan_score`` is ``J`` in euros at scale 1 (``λ·D/F + C``), and «Target first»'s ``target_distance`` is
    ``D`` at scale ``1000/F`` (lot S1: the residuals are written over ``√F``; ``_DISTANCE_UNITS``; ``1/R`` in a PAC of small
    orders).
    ``band``: how far below the truth the stage's
    value may sit because of its quadratic rows, in SCIP's units (D3). ``integral``: the expression takes only whole values,
    so it is pinned exactly. ``tie_break``: a plan found at this stage replaces the best one only if the objectives before
    it are no worse in exact arithmetic (D4). ``units``: the part of ``scale`` that is only there for SCIP's tolerances
    (``_DISTANCE_UNITS``); nothing the user reads carries it (``planner._first_stage_bound``).
    """

    code: str
    expression: LinearTerm
    scale: Fraction = Fraction(1)
    band: float = 0.0
    integral: bool = False
    tie_break: bool = False
    units: int = 1


@dataclass(frozen=True, slots=True)
class ObjectiveInputs:
    """Decision-independent constants the cascade needs, both read off a
    single all-zero-candidate probe evaluation (``compiler.py``'s job to
    obtain, via the public ``evaluate_exact_candidate`` — never re-derived,
    since ``fixed_reference``/``target_value`` depend on ``_can_reach_buy``/
    ``source_reachability`` (``evaluation/reachability.py``), reachability algorithms
    internal to the evaluator that this module must not duplicate).
    """

    target_value_by_asset: dict[str, float]
    fixed_reference: float
    # The common engine (B2 of project 67), from the same probe: F exactly, the target of every cash cell that has one, and
    # the fidelity.
    initial_wealth: Fraction = Fraction(0)
    # ``R`` (lot SLIP, ``evaluation.limits.plan_reference``): the targets' base, the uninvested ``N`` and the distance's scale.
    # ``F`` in the Rebalancer; ``initial_wealth`` keeps ``F`` for the money lost ``C = F − W``.
    reference: Fraction = Fraction(0)
    cash_target_by_cell: dict[tuple[str, str], float] = field(default_factory=dict)
    fidelity: ExactTargetFidelity | None = None
    # ``G``, the target of «all the cash» (release 1.5, plan §9.57); None without a weight on it.
    other_cash_target: float | None = None
    # The PAC's cash with no road, where the distance reads the plan's costs (release 1.5, plan §9.60); None anywhere else.
    stuck: StuckCash | None = None


def compute_objective_inputs(target_value_by_asset: dict[str, float], fixed_reference: float, **rebalancer) -> ObjectiveInputs:
    return ObjectiveInputs(target_value_by_asset=dict(target_value_by_asset), fixed_reference=fixed_reference, **rebalancer)


def build_route_priority_stage(model: Model, scenario: ExactPlannerScenario, facts: ScenarioFacts, variables: CompiledVariables, inputs: ObjectiveInputs) -> ObjectiveStage:
    """``route_priority = sum(funding priority * active) + sum(order priority
    * active)`` — evaluator.py only sums priority for routes whose transfer/
    order actually posted a nonzero amount (``_evaluate_funding``/
    ``_evaluate_orders`` both skip zero-amount rows), which is exactly what
    ``funding_active``/``buy_active``/``sell_active`` represent.
    """
    total: LinearTerm = 0.0
    for route in scenario.funding_routes:
        total = total + route.priority * variables.funding_active[route.route_id]
    for route in orders_by_side(scenario):
        total = total + route.priority * order_active(variables, route)
    return ObjectiveStage(code="route_priority", expression=total, integral=True)


def build_canonical_tie_stages(variables: CompiledVariables, view: ExactPolicyView) -> list[ObjectiveStage]:
    """One trivial ``minimize quanta[decision_id]`` stage per entry of
    ``view.tie_breaks[0].decision_ids``, in that exact order — the single
    canonical tie-break vector confirmed to be the view's only
    ``TieBreakRef`` (ordinal 1). Read directly from the view rather than
    re-derived, for maximum robustness/consistency with evaluator.py.

    A Rebalancer lane is held at zero in SCIP (lot CR of project 67): its stage minimizes what the lane's source cell sends,
    which is the lane's amount when two Brokers share the currency, and otherwise never less than it.
    """
    sent_by_lane = variables.pool.sent_by_lane if variables.pool is not None else {}
    return [ObjectiveStage(code=f"tie:{decision_id}", expression=sent_by_lane.get(decision_id, variables.quanta[decision_id]), integral=True) for decision_id in view.tie_breaks[0].decision_ids]


@dataclass(frozen=True, slots=True)
class _RebalancerParts:
    """The Rebalancer's terms in SCIP (specifica §5-§6), each the float mirror of ``evaluation/facts._rebalancer_score``."""

    distance: LinearTerm  # D/F: sum of the epigraph variables of every residual over √F (lot S1)
    distance_slack: float  # how far below the truth SCIP's tolerances may leave it
    wealth_loss: LinearTerm  # F - W


def _rebalancer_parts(model: Model, scenario: ExactPlannerScenario, facts: ScenarioFacts, variables: CompiledVariables, inputs: ObjectiveInputs, cells: dict) -> _RebalancerParts:
    """``D``, and ``F − W``, as SCIP expressions over the decisions.

    Every Asset is worth ``V⁰`` plus its purchases, less its sales (``asset_final_value_exprs``). A cash cell is worth the sum of its POSTED terms
    (``add_ledger_balance_constraints``): the same amounts the replay's ledger posts, rounded against the plan. ``W`` is the
    Assets, every cell, and the contributions no route deposited; ``N`` is ``F`` less the Assets and the cells with a
    target. ``D`` squares each residual through one epigraph variable: the square is convex, so minimizing pushes each
    variable down to the square itself.

    Lot S1 of project 67 (the consultant's diagnosis of G5): each residual first goes into a variable of its own,
    ``r = residual / √F``, and the epigraph squares ``r``. Squared as a long sum, SCIP expanded the row into pairwise
    products of integer variables, and its cuts on them deduced a false bound at node 1. Over ``√F`` the squares are
    already euros of ``J``: the returned ``distance`` is ``D/F``, and the score is ``λ·D/F + C`` at scale 1.

    Lot SLIP: ``N`` and the scale read ``R`` (``inputs.reference``), which is ``F`` in the Rebalancer; the money lost keeps
    ``F``. With a cash that has a target, or with «all the cash», the cash part is ``evaluation.facts._cash_distance``'s.
    """
    initial_wealth = float(inputs.initial_wealth)
    reference = float(inputs.reference)
    asset_values = asset_final_value_exprs(scenario, facts, variables)
    cell_values = {key: sum(terms) * valuation_rate(facts, key[1]) for key, terms in cells.items()}
    targeted = {key: cell_values.get(key, 0.0) for key in inputs.cash_target_by_cell}
    asset_residuals: list[tuple[str, LinearTerm]] = [(f"asset:{asset_id}", asset_values[asset_id] - inputs.target_value_by_asset[asset_id]) for asset_id in sorted(asset_values)]
    cash_residuals = [(f"cash:{broker_id}:{currency}", targeted[(broker_id, currency)] - target) for (broker_id, currency), target in sorted(inputs.cash_target_by_cell.items())]
    uninvested = reference - sum(asset_values.values()) - sum(targeted.values())
    over_root = 1.0 / math.sqrt(reference) if reference > 0 else 1.0
    marked = scenario.product == "rebalancer" and not (inputs.fidelity is not None and inputs.fidelity.kind == "target_first")

    build = _Residuals(model, marked)
    distance: LinearTerm = sum((build.square(name, build.scaled(name, residual * over_root)) for name, residual in asset_residuals), 0.0)
    undeposited: LinearTerm = sum(as_float(item.amount.amount) * valuation_rate(facts, item.amount.currency) for item in scenario.contributions)
    for route in scenario.funding_routes:
        if route.source_kind == "contribution":
            moved = facts.currency_quantum[route.currency] * variables.quanta[exact_decision_id("funding_transfer", route.route_id)]
            undeposited = undeposited - moved * valuation_rate(facts, route.currency)
    wealth_loss = initial_wealth - (sum(asset_values.values()) + sum(cell_values.values()) + undeposited)
    goal = inputs.other_cash_target
    if goal is not None:
        uninvested = uninvested - goal
    if cash_residuals:
        stuck_loss, leak = (0.0, 0.0) if inputs.stuck is None else add_stuck_loss(model, facts, variables, inputs.stuck, cell_values)
        cash = _add_cash_distance(model, build, [(name, residual * over_root) for name, residual in cash_residuals], uninvested * over_root, (wealth_loss - stuck_loss) * over_root, from_goal=goal is not None)
        # A way holds a square per cash with a target and one more; its own row may be off by as much as a square's. A loss of
        # the stuck cash read ``leak`` too high makes the costs that much lower, and the distance at most twice as much.
        slack = (len(asset_residuals) + len(cash_residuals) + 2) * _QUADRATIC_ROW_TOLERANCE + 2 * leak
        return _RebalancerParts(distance=distance + cash, distance_slack=slack, wealth_loss=wealth_loss)
    if goal is None:
        # No cash with a target: the money lost already weighs at its most in ``N`` (``evaluation.facts._cash_distance``).
        cash = build.square("uninvested", build.scaled("uninvested", uninvested * over_root))
    else:
        # «All the cash» alone: ``r = max(N − G, G − H)``, ``H`` the cash left. Two linear rows and one square.
        missing = goal - undeposited - sum(cell_values.values())
        cash = build.square("other_cash", build.at_least("other_cash", uninvested * over_root, missing * over_root))
    return _RebalancerParts(distance=distance + cash, distance_slack=(len(asset_residuals) + 1) * _QUADRATIC_ROW_TOLERANCE, wealth_loss=wealth_loss)


@dataclass(frozen=True)
class _Residuals:
    """The variables of ``D``: each residual over ``√F`` in one of its own, and its square above it (``_rebalancer_parts``).

    ``marked`` keeps SCIP from replacing a residual with the order it depends on: for the square of a whole-number variable,
    its convex handler can draw a line that is false (``solver._apply_engine_settings``, which says why, and what «Target
    first» does instead)."""

    model: Model
    marked: bool

    def scaled(self, name: str, value: LinearTerm) -> LinearTerm:
        variable = self.model.addVar(vtype="C", lb=None, ub=None, name=f"distance_res:{name}")
        self.model.addCons(variable == value, name=f"distance_residual:{name}")
        return self._kept(variable)

    def at_least(self, name: str, *values: LinearTerm) -> LinearTerm:
        """The largest of ``values`` and zero, once minimized."""
        variable = self.model.addVar(vtype="C", lb=0.0, name=f"distance_res:{name}")
        for at, value in enumerate(values):
            self.model.addCons(variable >= value, name=f"distance_residual:{name}:{at}")
        return self._kept(variable)

    def square(self, name: str, value: LinearTerm) -> LinearTerm:
        squared = self.model.addVar(vtype="C", lb=0.0, name=f"distance_sq:{name}")
        self.model.addCons(squared >= value**2, name=f"distance_epigraph:{name}")
        return squared

    def _kept(self, variable: LinearTerm) -> LinearTerm:
        if self.marked:
            self.model.markDoNotAggrVar(variable)
        return variable


def _add_cash_distance(model: Model, build: _Residuals, cash_residuals: list[tuple[str, LinearTerm]], uninvested: LinearTerm, lost: LinearTerm, *, from_goal: bool) -> LinearTerm:
    """The cash part of ``D`` with a target on some cash (``evaluation.facts._cash_distance``), every amount over ``√F``.

    The largest among the ways of giving the costs back (plan §9.60), one linear row each: to the cash left, which with them is
    ``N``, or to one cash with a target. Whole squares only: written out, ``C² + 2·C·e`` is not convex, and SCIP's cuts on it
    would be false bounds. ``from_goal``: ``uninvested`` stands from the target of «all the cash», so what is left without the
    costs can be below zero, and farther than with them."""
    costs = build.scaled("costs", lost)
    residuals = [(name, build.scaled(name, residual)) for name, residual in cash_residuals]
    rest = build.scaled("uninvested", uninvested)
    cash = model.addVar(vtype="C", lb=0.0, name="distance_cash")
    squares = {name: build.square(name, residual) for name, residual in residuals}
    kept = build.scaled("left", rest - costs)
    left = build.square("left", kept)
    furthest = build.at_least("other_cash", rest, -1.0 * kept) if from_goal else rest
    model.addCons(cash >= sum(squares.values()) + build.square("uninvested", furthest), name="distance_cash_way:left")
    for name, residual in residuals:
        given_back = build.square(f"{name}:costs", build.scaled(f"{name}:costs", residual + costs))
        model.addCons(cash >= sum(value for other, value in squares.items() if other != name) + given_back + left, name=f"distance_cash_way:{name}")
    return cash


def build_operation_count_stage(scenario: ExactPlannerScenario, variables: CompiledVariables) -> ObjectiveStage:
    """``operation_count`` (specifica §6.4): orders, deposits, conversions and transfers, each through its activity binary.

    The transfers come from the cash rule's balances (lot CR of project 67): per currency, the cells that move less one, the
    number of transfers ``pool.derive_transfer_quanta`` makes from them (one when two Brokers share the currency).
    """
    binaries = (*variables.buy_active.values(), *variables.funding_active.values(), *variables.fx_active.values(), *variables.sell_active.values())
    expression = sum(binaries, 0.0)
    if variables.pool is not None:
        expression = expression + sum(variables.pool.active.values(), 0.0) - sum(variables.pool.moving.values(), 0.0)
    return ObjectiveStage(code="operation_count", expression=expression, integral=True, tie_break=True)


def build_reserve_stage(variables: CompiledVariables) -> list[ObjectiveStage]:
    """``reserve_outside_sales`` (plan §9.16 of release 1.5): a declared tax stays where the sales that owe it credit their
    money. No stage where no declared tax has a choice of cells, as in the view (``evaluation.references``)."""
    if not variables.reserve_outside:
        return []
    return [ObjectiveStage(code="reserve_outside_sales", expression=sum(variables.reserve_outside.values(), 0.0), integral=True, tie_break=True)]


def _over(wealth: Fraction) -> Fraction:
    """``1/F``, the scale of a stage SCIP sees over ``F``; 1 for an empty portfolio, where nothing is scaled."""
    return 1 / wealth if wealth > 0 else Fraction(1)


def largest_order_steps(view: ExactPolicyView) -> int:
    """The steps of the largest purchase the plan may make: whole units, or cents when it is placed by amount."""
    return max((access.upper_quanta for access in view.decisions if access.family == "buy_quantum"), default=0)


def proves_distance_twice(scenario: ExactPlannerScenario, view: ExactPolicyView) -> bool:
    """Whether the request is a PAC «Target first» with orders of ``FINE_DISTANCE_STEPS`` or more: its distance is counted in
    thousandths and, once closed, proven again (``solver._prove_again``). One rule for both, since neither is enough alone."""
    fidelity = scenario.target_fidelity
    return scenario.product == "pac" and fidelity is not None and fidelity.kind == "target_first" and largest_order_steps(view) >= FINE_DISTANCE_STEPS


def _rebalancer_cascade(model: Model, scenario: ExactPlannerScenario, facts: ScenarioFacts, variables: CompiledVariables, inputs: ObjectiveInputs, view: ExactPolicyView, cells: dict, *, second_proof: bool = False) -> list[ObjectiveStage]:
    """The Rebalancer's cascade (B2 of project 67), in the order of the view: one score, or the «Target first» chain, then
    the tie-breaks, which choose only among plans no worse on what precedes them (D4)."""
    parts = _rebalancer_parts(model, scenario, facts, variables, inputs, cells)
    fidelity = inputs.fidelity
    if fidelity is not None and fidelity.kind == "target_first":
        # SCIP minimizes D/F (lot S1), in the units its tolerances need; the exact value of the stage is D.
        units = _SECOND_PROOF_UNITS if second_proof else _DISTANCE_UNITS if scenario.product == "rebalancer" or proves_distance_twice(scenario, view) else 1
        stages = [
            ObjectiveStage(code="target_distance", expression=units * parts.distance, scale=units * _over(inputs.reference), band=units * parts.distance_slack, units=units),
            ObjectiveStage(code="wealth_loss", expression=parts.wealth_loss),
        ]
    else:
        weight = as_float(fidelity.distance_weight) if fidelity is not None else 1.0
        stages = [
            ObjectiveStage(
                code="plan_score",
                # J in euros, as the replay counts it (lot S1): λ·D/F + C, at scale 1.
                expression=weight * parts.distance + parts.wealth_loss,
                band=weight * parts.distance_slack,
            )
        ]
    priority = build_route_priority_stage(model, scenario, facts, variables, inputs)
    stages += [build_operation_count_stage(scenario, variables), *build_reserve_stage(variables), ObjectiveStage(code=priority.code, expression=priority.expression, integral=True, tie_break=True)]
    stages += [ObjectiveStage(code=stage.code, expression=stage.expression, integral=True, tie_break=True) for stage in build_canonical_tie_stages(variables, view)]
    return stages


def build_objective_cascade(
    model: Model,
    scenario: ExactPlannerScenario,
    facts: ScenarioFacts,
    variables: CompiledVariables,
    inputs: ObjectiveInputs,
    view: ExactPolicyView,
    cells: dict | None = None,
    *,
    second_proof: bool = False,
) -> list[ObjectiveStage]:
    """Return the complete ordered cascade of the ``primary`` view, the same for both Tools (SLIP of project 67): the score
    or the «Target first» chain, the tie-breaks, then the canonical tie-break vector. ``second_proof`` counts the distance in
    the finer units of ``_SECOND_PROOF_UNITS``.
    """
    return _rebalancer_cascade(model, scenario, facts, variables, inputs, view, cells or {}, second_proof=second_proof)
