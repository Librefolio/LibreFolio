"""SCIP compiler orchestrator for the PAC/Rebalancer solver (Step 3, Stage 2).

Builds one ``CompiledProgram`` per ``(scenario, view)`` pair: the SCIP
``Model``, every decision/activation/fee ``Variable`` (``CompiledVariables``),
every hard constraint (``constraints.compile_hard_constraints``), and the
ordered objective cascade (``objectives.build_objective_cascade``), ready for
``solver.py``'s lexicographic re-optimization loop. This module never calls ``model.optimize()`` itself — building and
solving are deliberately separate responsibilities.

Scope: PAC ``proportional`` and the Rebalancer (B2 of project 67).
``compile_policy_program`` raises ``PolicyProgramScopeError`` for
``min_fragmentation`` rather than silently building an incomplete or wrong
model.

``ObjectiveInputs`` (``fixed_reference``/per-Asset ``target_value``) are
obtained by one probe call to the public ``evaluate_exact_candidate`` rather
than re-deriving evaluator.py's private reachability algorithms (see
``objectives.py``'s ``ObjectiveInputs`` docstring). The probe candidate uses
each decision's own ``frozen_quanta`` (when ``mode == "frozen_exact"``) or
``baseline_quanta`` otherwise — guaranteed contract-valid for *any*
well-formed ``ExactPolicyView`` by ``DecisionAccess``'s own invariants
(``_validate_decision_mode``/``__post_init__``), not merely for this build's
expected all-``mutable``, all-zero-baseline PAC-proportional-primary shape.
This is also semantically inert: reading ``evaluation/economics.py`` confirms
``fixed_reference``/``target_value`` never depend on the probed quanta at
all (only decision *contract* validity matters — see ``evaluation/candidates.py``,
``candidate_contract_conflicts``/``_decision_access_conflicts``), so any
guaranteed-valid probe candidate returns the identical constants.

Fee fidelity, stated here (not only in the plan and the regression tests) so
a reader meets it where the code is: the fee epigraph
``constraints.add_fee_epigraph_constraints`` builds is exact. For every order
route, the minimal fee a compiled model admits is ``financial_math.fees.calculate_fee`` at
every notional, minimum and cap included. The minimum is in the bound since X2,
and the cap has one ``fee_capped`` binary wherever it can bind, since QX1-a;
the derivation is in the module docstring of the ``constraints`` package. The fee
*variable* may still sit above that minimum where no stage presses it down,
so it never feeds a reported number: every fee published or replayed comes
from ``evaluate_exact_candidate``'s exact ``financial_math.fees.calculate_fee``, never from
the SCIP variable. Locked by ``test_fee_epigraph_floor_above_linear_upper_boundary``,
``test_fee_epigraph_cap_boundary`` and ``test_fee_epigraph_cap_exact``. If a
solve ever produces an incumbent whose SCIP-internal objective disagrees
with the exact replay in a way that changes the *lexicographic ranking*,
that is out of tolerance by definition and must be escalated — not absorbed
by widening an epsilon.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from pyscipopt import Model

from backend.app.services.pac_allocator.constraints import (
    CompiledVariables,
    ScenarioFacts,
    as_float,
    build_scenario_facts,
    compile_hard_constraints,
)
from backend.app.services.pac_allocator.constraints.inventory import assets_with_both_sides
from backend.app.services.pac_allocator.constraints.pool import create_pool_variables
from backend.app.services.pac_allocator.evaluation.evaluator import evaluate_exact_candidate
from backend.app.services.pac_allocator.evaluation.limits import plan_reference, resolve_scenario_limits
from backend.app.services.pac_allocator.models import (
    CandidateActionVector,
    CandidateDecision,
    DecisionAccess,
    ExactPlannerScenario,
    ExactPolicyView,
)
from backend.app.services.pac_allocator.numeric import ExactRatio
from backend.app.services.pac_allocator.objectives import (
    ObjectiveInputs,
    ObjectiveStage,
    build_objective_cascade,
    compute_objective_inputs,
)
from backend.app.services.pac_allocator.stuck_cash import stuck_cash

__all__ = [
    "CompiledProgram",
    "PolicyProgramContractError",
    "PolicyProgramScopeError",
    "compile_policy_program",
]


class PolicyProgramScopeError(ValueError):
    """Raised when ``compile_policy_program`` is asked to build a model for a
    ``(product, policy)`` combination this build does not implement
    (in scope: PAC ``proportional`` and the Rebalancer).
    """


class PolicyProgramContractError(ValueError):
    """Raised only if the internal all-decisions probe candidate is somehow
    rejected by ``evaluate_exact_candidate`` — meaning ``view`` itself is not
    well-formed against its own ``DecisionAccess`` invariants. Should never
    trigger for a policy view ``normalize`` actually produced; kept as a
    defensive, explicit failure rather than a silent wrong answer.
    """


@dataclass(frozen=True, slots=True)
class CompiledProgram:
    """Everything ``solver.py`` needs to run the lexicographic
    re-optimization loop, plus the scenario-derived context useful for
    reporting/debugging.
    """

    model: Model
    scenario: ExactPlannerScenario
    view: ExactPolicyView
    facts: ScenarioFacts
    variables: CompiledVariables
    objective_stages: tuple[ObjectiveStage, ...]
    objective_inputs: ObjectiveInputs
    # Lot ZB of project 67: the wide model, which holds every plan the replay could accept, solved only when the prudent
    # one closed infeasible (``planner.plan_exact_scenario``).
    outer: bool = False
    # Release 1.5: the model that proves the distance of the PAC's «Target first» again (``solver._prove_again``).
    second_proof: bool = False
    # Release 1.5: solved with a finer tolerance, after a search that ended on a plan the replay refuses
    # (``planner._searched_again``). The model is the same; every other model of that search is compiled as fine.
    fine: bool = False
    # Release 1.5: a wide model whose plans count only when they can be paid as they are, with no top-up and no cash limit
    # missed by their rounding (``wide_question``). The model is the same; unlike the other wide ones, its plans may be proven.
    strict: bool = False


def _require_supported_scope(scenario: ExactPlannerScenario) -> None:
    # The PAC proportional, and the Rebalancer (B2 of project 67); min_fragmentation stays out of SCIP.
    if scenario.product == "pac" and scenario.policy != "proportional":
        raise PolicyProgramScopeError(f"compiler.py only supports PAC proportional and the Rebalancer for now; got product={scenario.product!r} policy={scenario.policy!r}")


def _probe_quanta(access: DecisionAccess) -> int:
    """A guaranteed contract-valid quanta value for one decision — see the
    module docstring for why this (not a blind ``0``) is the correct probe.
    """
    return access.frozen_quanta if access.mode == "frozen_exact" else access.baseline_quanta


def _probe_objective_inputs(scenario: ExactPlannerScenario, view: ExactPolicyView) -> tuple[ObjectiveInputs, ExactRatio]:
    probe_candidate = CandidateActionVector(
        view_id=view.view_id,
        candidate_id="__stage2_compiler_probe__",
        decisions=tuple(CandidateDecision(decision_id=access.decision_id, quanta=_probe_quanta(access)) for access in view.decisions),
    )
    evaluation = evaluate_exact_candidate(scenario, view, probe_candidate)
    if evaluation.accounting is None:
        raise PolicyProgramContractError("compiler.py's internal probe candidate was rejected; the policy view is not well-formed")
    target_value_by_asset = {asset.asset_id: as_float(asset.target_value) for asset in evaluation.assets}
    reference = plan_reference(scenario, evaluation.accounting)
    initial_wealth = evaluation.accounting.initial_wealth
    return (
        compute_objective_inputs(
            target_value_by_asset,
            as_float(evaluation.accounting.fixed_reference),
            initial_wealth=Fraction(initial_wealth.numerator, initial_wealth.denominator),
            reference=Fraction(reference.numerator, reference.denominator),
            cash_target_by_cell={(row.broker_id, row.currency): as_float(row.target_value) for row in evaluation.cash_targets},
            fidelity=scenario.target_fidelity,
            other_cash_target=None if scenario.other_cash_weight == ExactRatio(0) else as_float(evaluation.other_cash.target_value),
            stuck=stuck_cash(scenario, evaluation.accounting, frozenset((row.broker_id, row.currency) for row in evaluation.ledgers)),
        ),
        reference,
    )


def _create_variables(model: Model, scenario: ExactPlannerScenario, view: ExactPolicyView) -> CompiledVariables:
    # The Rebalancer's lanes are held at zero in SCIP: its transfers are the cash rule's balances, and the candidate reads them
    # off the balances (``constraints.pool``, lot CR of project 67). The view's box does not change.
    held = scenario.product == "rebalancer"
    quanta = {access.decision_id: model.addVar(vtype="I", lb=access.lower_quanta, ub=0 if held and access.family == "broker_transfer" else access.upper_quanta, name=access.decision_id) for access in view.decisions}
    buy_active = {}
    buy_fee = {}
    for route in scenario.order_routes:
        if route.side != "buy":
            continue
        buy_active[route.route_id] = model.addVar(vtype="B", name=f"active_buy:{route.route_id}")
        buy_fee[route.route_id] = model.addVar(vtype="C", lb=0.0, name=f"fee:{route.route_id}")
    funding_active = {route.route_id: model.addVar(vtype="B", name=f"active_funding:{route.route_id}") for route in scenario.funding_routes}
    # Both Tools count their operations (B2 of project 67; the PAC since SLIP): one activity binary per conversion. The
    # Rebalancer's transfers are counted off the cash rule's balances (lot CR); the PAC has no lane, so no balance.
    fx_active = {access.decision_id: model.addVar(vtype="B", name=f"active_fx:{access.decision_id}") for access in view.decisions if access.family == "fx_debit"}
    pool = create_pool_variables(model, scenario, view)
    # A sale has the two variables of a purchase; an Asset that can go both ways has the binary that picks one (PN-C1).
    sales = [route for route in scenario.order_routes if route.side == "sell"]
    sell_active = {route.route_id: model.addVar(vtype="B", name=f"active_sell:{route.route_id}") for route in sales}
    sell_fee = {route.route_id: model.addVar(vtype="C", lb=0.0, name=f"fee:{route.route_id}") for route in sales}
    asset_side = {asset_id: model.addVar(vtype="B", name=f"asset_side:{asset_id}") for asset_id in assets_with_both_sides(scenario)}
    return CompiledVariables(quanta=quanta, buy_active=buy_active, funding_active=funding_active, buy_fee=buy_fee, fx_active=fx_active, pool=pool, sell_active=sell_active, sell_fee=sell_fee, asset_side=asset_side)


def compile_policy_program(scenario: ExactPlannerScenario, view: ExactPolicyView, *, outer: bool = False, second_proof: bool = False, fine: bool = False, strict: bool = False) -> CompiledProgram:
    """Build one complete SCIP model for ``scenario``/``view``: variables,
    hard constraints, and the ordered objective cascade. Never solves.

    The default model is prudent: the replay accepts every plan it holds. ``outer`` builds the one that holds every plan
    the replay could accept (lot ZB of project 67), whose «infeasible» alone is a proof. ``second_proof`` builds the default
    model with its distance in finer units, for ``solver._prove_again``. ``fine`` changes nothing here: it tells the solver
    which tolerance to run with, as ``strict`` tells it which plans to take.
    """
    _require_supported_scope(scenario)
    facts = build_scenario_facts(scenario)
    model = Model(f"pac_allocator:{view.view_id}")
    model.hideOutput()
    variables = _create_variables(model, scenario, view)
    # The probe first: V5 resolves shares of the reference, which only the exact do-nothing replay gives (specification §15 n. 17).
    objective_inputs, reference = _probe_objective_inputs(scenario, view)
    cells = compile_hard_constraints(model, scenario, facts, variables, resolve_scenario_limits(scenario, reference), outer=outer)
    objective_stages = tuple(build_objective_cascade(model, scenario, facts, variables, objective_inputs, view, cells, second_proof=second_proof))
    return CompiledProgram(
        model=model,
        scenario=scenario,
        view=view,
        facts=facts,
        variables=variables,
        objective_stages=objective_stages,
        objective_inputs=objective_inputs,
        outer=outer,
        second_proof=second_proof,
        fine=fine,
        strict=strict,
    )
