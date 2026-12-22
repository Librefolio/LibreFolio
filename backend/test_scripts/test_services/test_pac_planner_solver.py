"""Contract tests for the lexicographic SCIP search adapter (Step 3, Stage 3).

`solver.py` takes a `CompiledProgram` (from `compiler.py`) and runs the
cascade `fixed_l2 -> shortfall -> route_priority -> explicit_cost ->
active_order_rows -> canonical tie-breaks` as a genuine lexicographic search:
solve stage *k*, freeze its optimum as a hard constraint, then solve stage
*k+1* on that face. It never decides anything about proof -- `proof.py` does,
reading the statuses this module reports -- and it returns a candidate plus
floating facts that are never authoritative for a number: the only source of
truth for feasibility and for every published figure is the Decimal-exact
`evaluate_exact_candidate` replay.

The keystone here is `test_solver_incumbent_equals_exhaustive_oracle_optimum`
(item B1): a parametrized gate asserting that, for every toy fixture, the
solver's incumbent equals the exhaustive oracle's proven optimum *exactly* --
same decision quanta and the same full lexicographic key (the tuple of exact
objective values in ascending-ordinal order, plus `canonical_tie_quanta`).
The exhaustive oracle is a test instrument
(`backend/test_scripts/test_services/_pac_exhaustive_oracle.py`, with no
production role since D-X1): it has zero SCIP dependency and enumerates the
whole discrete domain, so it is independent ground truth. Adding a fixture to
`_ORACLE_AGREEMENT_FIXTURES` automatically extends the gate. From here on
"solver green" means "oracle-agreement green".

Scope, as everywhere else in this package: PAC `proportional` policy,
`primary` purpose only. Every fixture is small enough for the oracle to
enumerate in a fraction of a second (the coarse funding/FX case, which is the
fixture that caught the Step3 §16.11 posted-ledger defect, has 585
candidates, the QX1-a example 501, the exact FX-credit tie case 240; the rest
are in the tens). Those are domain sizes -- every point of the decision boxes
-- so how a posting rounds moves only how many of them are feasible, never how
many there are. Every rounded posting is rounded against the plan, credits at
their floor and debits at their ceiling, and the compiled rows encode exactly
that, so the model's feasible set is the exact replay's and the gate admits no
slack on any fixture. Fixtures with a *binding* fee cap are no longer excluded
from the agreement gate: since QX1-a (found 2026-09-24) the fee epigraph
models the cap exactly (the `constraints` package), so a capped route that makes the
solver prefer another candidate is a disagreement like any other, and the
gate polices it.

These are pure in-process tests (`isolation="pure"`): no server, no database,
no clock assertions, no network. Three ready-made scenario fixtures are imported
from the sibling oracle suite (`_two_asset_pac_scenario`,
`_coarse_funding_fx_scenario`, `_credit_tie_fx_scenario`), exactly the way that
module imports its own primitives from `test_pac_planner_evaluator.py`.
"""

from __future__ import annotations

import itertools
import json
import math
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from fractions import Fraction
from pathlib import Path

import pytest
from pyscipopt import Model as ScipModel

from backend.app.services.pac_allocator import compiler as compiler_module
from backend.app.services.pac_allocator import models as pac_models
from backend.app.services.pac_allocator import planner_report as PR
from backend.app.services.pac_allocator import solver as solver_module
from backend.app.services.pac_allocator.compiler import compile_policy_program
from backend.app.services.pac_allocator.evaluation.bounds import transfer_decision_id
from backend.app.services.pac_allocator.evaluation.evaluator import build_exact_policy_view, evaluate_exact_candidate
from backend.app.services.pac_allocator.evaluation.solver_view import solver_view_objectives
from backend.app.services.pac_allocator.models import CandidateActionVector, ExactEvaluation, ExactLimit, ExactPlannerScenario, ExactPolicyView, ExactTargetWeight
from backend.app.services.pac_allocator.posting_reserve import posting_reserves
from backend.app.services.pac_allocator.proof import OptimalProvenConclusion, conclude_with_solver
from backend.app.services.pac_allocator.solver import (
    DEFAULT_SOLVER_TIME_BUDGET_SECONDS,
    ENGINE_NAME,
    SolverRunResult,
    SolverStageReport,
    solve_policy_program,
)
from backend.test_scripts.test_services import _reb_small_cases as cases
from backend.test_scripts.test_services._pac_exhaustive_oracle import run_exhaustive_oracle
from backend.test_scripts.test_services._pac_fx_decisions import fx_id
from backend.test_scripts.test_services._pac_synthetic_requests import V, make, scenario_of
from backend.test_scripts.test_services.test_pac_planner_evaluator import _CASH_MAX_40, ZERO, R, _limit_plan_scenario, _pac_scenario, _relay_scenario, _shared_pair_scenario, _two_way_scenario
from backend.test_scripts.test_services.test_pac_planner_oracle import _coarse_funding_fx_scenario, _credit_tie_fx_scenario, _two_asset_pac_scenario

# --------------------------------------------------------------------------
# Shared helpers
# --------------------------------------------------------------------------


def _run(scenario: ExactPlannerScenario, **kwargs) -> tuple[ExactPolicyView, SolverRunResult]:
    """Build the view, compile a fresh model, and run the lexicographic solve.

    A fresh `compile_policy_program` per call keeps every solve on its own
    `Model` -- the solver itself never re-`optimize()`s a stale one, but a
    test that solved the same program twice would (see the policy-compiler
    suite's module docstring on that PySCIPOpt trap).
    """
    view = build_exact_policy_view(scenario)
    program = compile_policy_program(scenario, view)
    return view, solve_policy_program(program, **kwargs)


def _quanta(candidate: CandidateActionVector) -> dict[str, int]:
    """One candidate's decisions as a plain `decision_id -> quanta` dict."""
    return {decision.decision_id: decision.quanta for decision in candidate.decisions}


def _lexicographic_key(view: ExactPolicyView, evaluation: ExactEvaluation) -> tuple[tuple, tuple[int, ...]]:
    """The full total-order key: exact objective values in ascending-ordinal
    order, then the canonical tie-break vector.

    Built only from an `evaluate_exact_candidate` result, so every value is
    exact (`ExactRatio`) and comparable with `==`, never a SCIP float. This
    is an independent re-implementation of the same key the exhaustive oracle
    uses -- it does not import the oracle's `_lexicographic_key`.
    """
    ordered_ref_ids = tuple(objective.ref_id for objective in sorted(view.objectives, key=lambda objective: objective.ordinal))
    values_by_ref_id = {objective.ref_id: objective.value for objective in evaluation.objectives}
    stage_values = tuple(values_by_ref_id[ref_id] for ref_id in ordered_ref_ids)
    return stage_values, evaluation.canonical_tie_quanta


# --------------------------------------------------------------------------
# Oracle-agreement fixtures (each one automatically extends the B1 gate)
# --------------------------------------------------------------------------


def _single_buy_scenario() -> ExactPlannerScenario:
    """One BUY route, no funding/FX: the plainest cascade there is."""
    return _pac_scenario(price=R(10), route_cap=R(5))


def _proportional_fee_no_cap_scenario() -> ExactPlannerScenario:
    """A proportional fee with a floor but *no* cap, so only the floor and
    linear rows of the fee epigraph are in play (the capped shapes are the
    QX1-a fixtures below) and `explicit_cost` genuinely discriminates between
    candidates.
    """
    return _pac_scenario(price=R(10), fee_rate=R(1, 10), fee_floor=R(5), fee_cap=None, route_cap=R(6), cash=R(1000))


def _execution_margin_scenario() -> ExactPlannerScenario:
    """A BUY execution margin, so `explicit_cost`'s execution-margin-loss term
    is nonzero and the cascade has to weigh it.
    """
    return _pac_scenario(price=R(10), margin=R(1, 20), route_cap=R(6))


def _fee_floor_above_linear_upper_scenario() -> ExactPlannerScenario:
    """X2 (found 2026-09-24): 0.19% with a EUR1.50 minimum on EUR100 of cash.
    At the route's own upper bound (10 units, EUR100) the linear fee is only
    EUR0.19, and the fee epigraph sized its Big-M from `rate *
    notional_upper` alone -- so the minimum made the whole model infeasible,
    order on or off, while the exact replay buys 9 units (EUR90 + EUR1.50).
    """
    return _pac_scenario(price=R(10), cash=R(100), fee_rate=R(19, 10000), fee_floor=R(3, 2), route_cap=R(100))


def _small_route_cap_fee_floor_scenario() -> ExactPlannerScenario:
    """X2 through a small per-title cap instead of a small budget: EUR10000 of
    cash, but a 20-unit cap keeps `notional_upper` at EUR200, and 0.19% of it
    (EUR0.38) is still below the EUR1.50 minimum.
    """
    return _pac_scenario(price=R(10), cash=R(10000), fee_rate=R(19, 10000), fee_floor=R(3, 2), route_cap=R(20))


def _flat_minimum_fee_scenario() -> ExactPlannerScenario:
    """X2 in a common real-world shape: a flat EUR2 minimum on a zero rate,
    so `rate * notional_upper` is zero and any minimum at all sits above it.
    """
    return _pac_scenario(price=R(10), cash=R(100), fee_floor=R(2), route_cap=R(100))


def _fee_cap_binds_scenario() -> ExactPlannerScenario:
    """QX1-a (found 2026-09-24): 10% capped at EUR1 on EUR95 of cash. The
    exact replay buys 9 units (EUR90 + EUR1); the fee epigraph ignored the
    cap and priced them at the linear EUR9, EUR99 against EUR95, so the
    solver stopped at 8.
    """
    return _pac_scenario(price=R(10), cash=R(95), fee_rate=R(1, 10), fee_cap=R(1), route_cap=R(100))


def _fee_fixed_floor_cap_scenario() -> ExactPlannerScenario:
    """QX1-a with every term of the fee in play: EUR0.50 fixed plus 10% with a
    EUR0.50 minimum, capped at EUR1.50, on EUR97 of cash. The replay buys 9
    units (EUR90 + EUR2); the model priced them at EUR0.50 + EUR9, EUR99.50
    against EUR97, and stopped at 8.
    """
    return _pac_scenario(price=R(10), cash=R(97), fixed_fee=R(1, 2), fee_rate=R(1, 10), fee_floor=R(1, 2), fee_cap=R(3, 2), route_cap=R(100))


def _fee_cap_binds_qx1a_example_scenario() -> ExactPlannerScenario:
    """The QX1-a example the developer approved: EUR50,050 at EUR100 a unit,
    0.19% capped at EUR18. The replay buys 500 units (EUR50,000 + EUR18); the
    model priced them at the linear EUR95, EUR50,095 against EUR50,050, and
    stopped at 499. 501 candidates, still a fraction of a second for the
    oracle.
    """
    return _pac_scenario(price=R(100), cash=R(50050), fee_rate=R(19, 10000), fee_cap=R(18), route_cap=R(1000))


def _fee_cap_never_binds_scenario() -> ExactPlannerScenario:
    """Control for the QX1-a fixtures: the EUR95 and the 10% of
    `fee_cap_binds`, but a EUR50 cap the route never reaches (the linear fee
    tops out at EUR9 on 9 units). Model and replay agree on 8 units (EUR80 +
    EUR8) whether the cap is modelled or not.
    """
    return _pac_scenario(price=R(10), cash=R(95), fee_rate=R(1, 10), fee_cap=R(50), route_cap=R(100))


def _exact_credit_tie_fx_scenario() -> ExactPlannerScenario:
    """Option A (R13): an exact FX-credit tie decides the optimum. 5 EUR at
    3/2 with no spread is exactly 7.5 USD, a tie of the USD quantum; a credit
    is rounded against the plan, so it posts its floor, 7 USD, and the 4th
    unit at 2 USD (8 USD) stays out of reach -- the optimum buys 3 units with
    4 EUR, an exact 6 USD. The oracle suite derives that optimum by hand.
    Zero fee and a whole-USD price: a credit tie is reachable, and no debit
    is ever rounded. 240 candidates, 40 of them feasible.
    """
    return _credit_tie_fx_scenario(price=R(2), cap=R(4))


# SLIP of project 67: the PAC's money is continuous less one minor unit of reserve per rounded posting (SLIP-0 §6.3,
# specification §16.6). Where rounding at a whole-unit quantum decides the optimum -- the coarse funding/FX fixture that
# caught the Step3 §16.11 defect, an exact FX-credit tie, two buys sharing a conversion -- the replay accepts plans the prudent
# model cannot hold, so these leave the exact gate below for ``test_the_solver_is_optimal_in_its_own_model``.
_PRUDENT_FIXTURES = [
    pytest.param(_coarse_funding_fx_scenario, id="coarse_funding_fx"),
    pytest.param(_exact_credit_tie_fx_scenario, id="credit_tie_fx"),
    pytest.param(_shared_pair_scenario, id="shared_pair"),
]
# The ceiling of each prudent fixture's gap, the solver's exact ``J`` less the oracle's, measured on 02/12/2026 (REB's request on
# A2b): a gap that grows is a regression, even where the prudent model cannot hold the oracle's plan.
_PRUDENT_CASES = [
    pytest.param(_coarse_funding_fx_scenario, Fraction(2, 3), id="coarse_funding_fx"),
    pytest.param(_exact_credit_tie_fx_scenario, Fraction(1, 3), id="credit_tie_fx"),
    pytest.param(_shared_pair_scenario, Fraction(1, 5), id="shared_pair"),
]


def _whole_rate_fx_scenario() -> ExactPlannerScenario:
    """A conversion that can never round (SLIP of project 67, REB's request on A2b): 5 EUR at a whole EUR/USD rate of 2 credit
    exactly 10 USD for a whole-USD Asset at 2 with no fee, so every credit and debit is a whole multiple of its quantum and the
    prudent model's reserve is zero: the exact gate must hold with a conversion in it."""
    return _credit_tie_fx_scenario(price=R(2), cap=R(5), rate=R(2))


_ORACLE_AGREEMENT_FIXTURES = [
    pytest.param(_two_asset_pac_scenario, id="two_asset_pac"),
    pytest.param(_whole_rate_fx_scenario, id="whole_rate_fx"),
    pytest.param(_single_buy_scenario, id="single_buy"),
    pytest.param(_proportional_fee_no_cap_scenario, id="proportional_fee_no_cap"),
    pytest.param(_execution_margin_scenario, id="execution_margin"),
    # X2: fee minimum above `rate * notional_upper`. Every amount is whole cents, so rounding never moves a posting.
    pytest.param(_fee_floor_above_linear_upper_scenario, id="fee_floor_above_linear_upper"),
    pytest.param(_small_route_cap_fee_floor_scenario, id="small_route_cap_fee_floor"),
    pytest.param(_flat_minimum_fee_scenario, id="flat_minimum_fee"),
    # QX1-a: a fee cap that binds inside the route's range. Every amount is whole cents, so rounding never moves a posting.
    pytest.param(_fee_cap_binds_scenario, id="fee_cap_binds"),
    pytest.param(_fee_fixed_floor_cap_scenario, id="fee_fixed_floor_cap"),
    pytest.param(_fee_cap_binds_qx1a_example_scenario, id="fee_cap_binds_qx1a_example"),
    pytest.param(_fee_cap_never_binds_scenario, id="fee_cap_never_binds"),  # control: a cap the route never reaches
]


# --------------------------------------------------------------------------
# B1: THE oracle-agreement gate (the most important test in this file)
# --------------------------------------------------------------------------


def _fits_the_model(scenario: ExactPlannerScenario, view: ExactPolicyView, candidate: CandidateActionVector) -> bool:
    """Whether the compiled (prudent) model holds ``candidate``: every decision pinned, a zero objective."""
    program = compile_policy_program(scenario, view)
    for decision in candidate.decisions:
        variable = program.variables.quanta[decision.decision_id]
        program.model.chgVarLb(variable, decision.quanta)
        program.model.chgVarUb(variable, decision.quanta)
    program.model.setObjective(0)
    program.model.optimize()
    return program.model.getStatus() == "optimal"


def test_the_exact_gate_keeps_a_conversion_that_cannot_round() -> None:
    """The premise of ``whole_rate_fx`` in the exact gate: a conversion, and no posting the prudent model reserves for."""
    scenario = _whole_rate_fx_scenario()
    view = build_exact_policy_view(scenario)
    assert [access for access in view.decisions if access.family == "fx_debit"]
    assert all(amount == 0 for amount in posting_reserves(scenario).values()), posting_reserves(scenario)


@pytest.mark.parametrize(("build_scenario", "ceiling"), _PRUDENT_CASES)
def test_the_solver_is_optimal_in_its_own_model(build_scenario: Callable[[], ExactPlannerScenario], ceiling: Fraction) -> None:
    """SLIP of project 67 (SLIP-0 §6.3): on the fixtures where rounding decides, the solver's plan is sound, not the
    oracle's. The replay accepts it; the oracle's optimum is no worse (it is the true one); and, whenever the prudent model
    can hold the oracle's plan, the solver's is no worse than it as the solver sees it (``solver_view_objectives``) -- so the
    solver missed nothing it could see. Measured on 02/12/2026: «coarse» the solver's ``J`` 3.07 against the oracle's 2.41
    (whole-unit quantum: the reserve is one dollar), «shared pair» 3.4 against 3.2 (the oracle's plan needs the reserve's
    cents); with the reserve off the shared pair coincides. The gap stays under its measured ``ceiling``."""
    scenario = build_scenario()
    view, result = _run(scenario)
    assert (result.outcome, result.anomaly) == ("incumbent", None)
    solver_evaluation = evaluate_exact_candidate(scenario, view, result.candidate)
    assert solver_evaluation.feasible is True

    oracle = run_exhaustive_oracle(scenario, view)
    assert oracle.best_candidate is not None and oracle.best_evaluation is not None
    assert _lexicographic_key(view, oracle.best_evaluation) <= _lexicographic_key(view, solver_evaluation)
    exact = {key: Fraction(value.numerator, value.denominator) for key, value in ((who, {item.ref_id.split(":")[-1]: item.value for item in evaluation.objectives}["plan_score"]) for who, evaluation in (("solver", solver_evaluation), ("oracle", oracle.best_evaluation)))}
    assert exact["solver"] - exact["oracle"] <= ceiling, (exact, ceiling)
    if _fits_the_model(scenario, view, oracle.best_candidate):
        seen_solver, seen_oracle = (Fraction(value.numerator, value.denominator) for value in (solver_view_objectives(scenario, view, evaluation)["plan_score"] for evaluation in (solver_evaluation, oracle.best_evaluation)))
        assert seen_solver <= seen_oracle + _BOUND_TOLERANCE * max(1, abs(seen_oracle)), (float(seen_solver), float(seen_oracle))


@pytest.mark.parametrize("build_scenario", _ORACLE_AGREEMENT_FIXTURES)
def test_solver_incumbent_equals_exhaustive_oracle_optimum(build_scenario: Callable[[], ExactPlannerScenario]) -> None:
    """The solver's incumbent must equal the exhaustive oracle's proven
    optimum *exactly* -- same decision quanta and the same full lexicographic
    key. This is the gate that would have caught the Step3 §16.11 ledger
    defect: with the old exact-sum ledger, the solver's incumbent on the
    coarse funding/FX fixture disagreed with the oracle.

    The solver's candidate is replayed through `evaluate_exact_candidate`
    first and required to be feasible; the comparison is then between two
    Decimal-exact evaluations, never against SCIP's floating values.
    """
    scenario = build_scenario()
    view, result = _run(scenario)

    assert result.outcome == "incumbent"
    assert result.candidate is not None

    # Never trust SCIP's floats: the incumbent is only a proposal until it
    # survives an exact replay.
    solver_evaluation = evaluate_exact_candidate(scenario, view, result.candidate)
    assert solver_evaluation.feasible is True

    oracle = run_exhaustive_oracle(scenario, view)
    assert oracle.best_candidate is not None
    assert oracle.best_evaluation is not None

    # (1) same decision quanta ...
    assert _quanta(result.candidate) == _quanta(oracle.best_candidate)
    # (2) ... and the same full lexicographic key (exact objective values in
    # ascending-ordinal order + the canonical tie-break vector).
    assert _lexicographic_key(view, solver_evaluation) == _lexicographic_key(view, oracle.best_evaluation)


# --------------------------------------------------------------------------
# B2: cascade structure follows the view's own ordinals
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "build_scenario",
    [pytest.param(_two_asset_pac_scenario, id="two_asset"), pytest.param(_coarse_funding_fx_scenario, id="coarse_funding_fx")],
)
def test_cascade_stage_structure_follows_view_ordinals(build_scenario: Callable[[], ExactPlannerScenario]) -> None:
    """Stage codes and ordinals come from the view's own ordinals, never a
    hardcoded list here: the five named objective stages in ascending ordinal
    order, then one `tie:<decision_id>` stage per canonical tie-break decision.
    Stage 0 is `global`, every later stage is `incumbent_face`, `sense` is
    always `min`, and `finished_stage_count` is exactly the number of finished
    stages.
    """
    scenario = build_scenario()
    view, result = _run(scenario)

    named_codes = tuple(objective.code for objective in sorted(view.objectives, key=lambda objective: objective.ordinal))
    tie_codes = tuple(f"tie:{decision_id}" for decision_id in view.tie_breaks[0].decision_ids)
    expected_codes = named_codes + tie_codes

    assert tuple(stage.stage for stage in result.stages) == expected_codes
    assert tuple(stage.ordinal for stage in result.stages) == tuple(range(1, len(result.stages) + 1))

    for stage in result.stages:
        assert isinstance(stage, SolverStageReport)
        assert stage.objective_code == stage.stage
        assert stage.sense == "min"
        assert stage.scope == ("global" if stage.ordinal == 1 else "incumbent_face")

    assert result.finished_stage_count == sum(1 for stage in result.stages if stage.status == "finished")
    assert result.exact_replay_required is True


# --------------------------------------------------------------------------
# B3: evidence shape (engine, version, settings, tolerances)
# --------------------------------------------------------------------------


def test_solver_evidence_reports_engine_settings_and_real_tolerances() -> None:
    """The wire-evidence block is the engine name, a non-empty version, the
    settings that survive the whole run plus the overall `time_budget`, and
    the tolerances read back from SCIP itself (`feasibility == 1e-6`,
    `integrality == 1e-9` by default), not values this module made up.

    `limits/time` is deliberately *not* among them: it is re-armed before
    every stage with that stage's remaining slice, so a single top-level
    value would report a configuration no stage ever ran with.
    """
    _view, result = _run(_two_asset_pac_scenario())

    assert result.engine == ENGINE_NAME == "SCIP"
    assert result.version  # non-empty engine version string

    setting_by_name = {setting.name: setting.value for setting in result.settings}
    assert setting_by_name.get("time_budget") == f"{DEFAULT_SOLVER_TIME_BUDGET_SECONDS:g}"
    # Re-adding a top-level `limits/time` would resurrect the false witness:
    # no stage ever runs with the total budget, only with its own slice.
    assert "limits/time" not in setting_by_name
    assert "limits/nodes" not in setting_by_name  # no node limit was requested

    assert result.tolerances.feasibility == 1e-6
    assert result.tolerances.integrality == 1e-9


def test_solver_node_limit_is_reported_in_settings() -> None:
    """Passing `node_limit` applies `limits/nodes` and records it as evidence
    alongside the overall `time_budget`.
    """
    _view, result = _run(_two_asset_pac_scenario(), node_limit=1)

    setting_by_name = {setting.name: setting.value for setting in result.settings}
    assert setting_by_name.get("limits/nodes") == "1"
    assert setting_by_name.get("time_budget") == f"{DEFAULT_SOLVER_TIME_BUDGET_SECONDS:g}"


# --------------------------------------------------------------------------
# B4: honest limit behaviour (no fabricated observations)
# --------------------------------------------------------------------------


def test_zero_time_budget_yields_no_incumbent_without_fabricated_observations() -> None:
    """A deliberately impossible time budget must not crash: it returns
    `no_incumbent` with no candidate, and every stage is `unfinished` with
    `None` observations -- never a fabricated zero primal/dual/gap that a
    downstream reader could mistake for a real solve. No wall-clock assertion
    is made (that would be machine-speed-dependent).
    """
    _view, result = _run(_two_asset_pac_scenario(), time_budget_seconds=0.0)

    assert result.outcome == "no_incumbent"
    assert result.candidate is None
    assert result.finished_stage_count == 0
    assert result.anomaly is None
    assert result.stages  # the stages are still reported, just unfinished

    for stage in result.stages:
        assert stage.status == "unfinished"
        assert stage.primal is None
        assert stage.dual is None
        assert stage.absolute_gap is None
        assert stage.relative_gap is None


# --------------------------------------------------------------------------
# B5: the first-stage infeasible verdict, and nothing after it
# --------------------------------------------------------------------------


def _asset_minimum_above_the_cap_scenario() -> ExactPlannerScenario:
    """EUR100 of cash, units of EUR10, a route that stops at three units, and a minimum of EUR50 on the Asset: the plan cannot
    reach it, and doing nothing does not meet it either (M19: the Asset's minimum is what obliges a buy)."""
    scenario = _pac_scenario(route_cap=R(3))
    return replace(scenario, target_weights=(ExactTargetWeight("asset:a", R(1), minimum=ExactLimit("amount", R(50))),))


def test_infeasible_scenario_reports_only_the_first_global_stage_as_infeasible() -> None:
    """A genuinely infeasible scenario (a minimum of EUR50 on the Asset when the
    route's cap reaches only three units of EUR10 -- the same construction the
    oracle suite proves infeasible) closes the first, still-global stage `infeasible`: SCIP's verdict on the
    scenario itself, and the only stage that can deliver one.

    The run reports exactly that: `reported_infeasible`, one stage -- ordinal
    1, `global`, `infeasible` -- with no primal, no dual and no gap, because an
    infeasible solve has none, and nothing after it, because no face exists
    for a later stage to run on (no `not_reached` rows). Deciding that the
    verdict is a proof is `proof.py`'s job, not this module's.

    The exhaustive oracle corroborates, independently of SCIP, that the
    scenario has no feasible candidate, so the verdict is not a false claim.
    """
    scenario = _asset_minimum_above_the_cap_scenario()
    view, result = _run(scenario)

    assert result.outcome == "reported_infeasible"
    assert result.candidate is None
    assert result.anomaly is None
    assert result.finished_stage_count == 0

    assert len(result.stages) == 1, result.stages
    (stage,) = result.stages
    first_objective_code = next(objective.code for objective in view.objectives if objective.ordinal == 1)
    assert (stage.stage, stage.objective_code, stage.ordinal, stage.scope) == (first_objective_code, first_objective_code, 1, "global")
    assert (stage.status, stage.scip_status) == ("infeasible", "infeasible")
    assert (stage.primal, stage.dual, stage.absolute_gap, stage.relative_gap) == (None, None, None, None)
    assert not any(report.scip_status == "not_reached" for report in result.stages)

    # The verdict is corroborated by the exhaustive oracle -- it is not a
    # false infeasibility claim.
    oracle = run_exhaustive_oracle(scenario, view)
    assert oracle.feasible_candidates == 0
    assert oracle.best_candidate is None


# --------------------------------------------------------------------------
# B6: no-op scenario (doing nothing is optimal)
# --------------------------------------------------------------------------


def test_no_op_scenario_solver_incumbent_is_all_zero_and_matches_oracle() -> None:
    """With no cash, the one BUY decision's upper bound collapses to zero, so
    doing nothing is the only -- and therefore optimal -- move. The solver
    returns an all-zero candidate that replays feasible and matches the
    oracle's optimum on both quanta and the full lexicographic key.
    """
    scenario = _pac_scenario(cash=ZERO)
    view, result = _run(scenario)

    assert result.outcome == "incumbent"
    assert result.candidate is not None
    assert all(decision.quanta == 0 for decision in result.candidate.decisions)

    solver_evaluation = evaluate_exact_candidate(scenario, view, result.candidate)
    assert solver_evaluation.feasible is True

    oracle = run_exhaustive_oracle(scenario, view)
    assert oracle.best_candidate is not None
    assert oracle.best_evaluation is not None
    assert _quanta(result.candidate) == _quanta(oracle.best_candidate)
    assert _lexicographic_key(view, solver_evaluation) == _lexicographic_key(view, oracle.best_evaluation)


# --------------------------------------------------------------------------
# Robustness: a stage pin never sits below the exact value, SCIP's bounds are
# checked against the exact replay, a limit leaves the tail running, and
# stage 1 keeps a reserve to resume on.
# Solver robustness slice, 2026-10.
# --------------------------------------------------------------------------

_INTEGRAL_OBJECTIVE_CODES = frozenset({"route_priority", "operation_count"})
_BOUND_TOLERANCE = Fraction(1, 10**6)


def _argument(args: tuple, kwargs: dict, position: int, keyword: str, default: object = None) -> object:
    """One call argument, whether it came by position or by keyword."""
    if keyword in kwargs:
        return kwargs[keyword]
    return args[position] if len(args) > position else default


@dataclass
class _ScipLever:
    """What one instrumented SCIP run did, and how the lever bends it.

    Nothing is counted before `arm()`, called once `compile_policy_program`
    has returned: the compiler's own calls are not part of the cascade. `log`
    holds the mutating calls only, in call order; the getters are bent, never
    logged. The stage index is the number of `setObjective` calls minus one.

    `pins` maps a code to the right-hand side SCIP stores for `pin:<code>`.
    That is the pin itself only for `fixed_l2`, whose expression has no
    constant term: SCIP moves a constant to the right (on `two_asset_pac`,
    `shortfall`'s `_rhs` is its pin minus 100).
    """

    target_stage: int | None = None
    shift: Callable[[float], float] | None = None
    fake_optimize_calls: frozenset[int] = frozenset()
    armed: bool = False
    objectives: int = 0
    optimize_calls: int = 0
    log: list[tuple] = field(default_factory=list)
    pins: dict[str, float] = field(default_factory=dict)

    def arm(self) -> None:
        self.armed = True

    def record(self, *entry: object) -> None:
        if self.armed:
            self.log.append(entry)

    @property
    def stage_index(self) -> int:
        return self.objectives - 1

    def bends_bounds(self) -> bool:
        return self.shift is not None and self.stage_index == self.target_stage

    def fakes_a_limit(self) -> bool:
        """From the end of a listed `optimize()` call to the start of the next."""
        return self.optimize_calls in self.fake_optimize_calls


class _LeverModel(ScipModel):
    """A `pyscipopt.Model` that reports to a `_ScipLever` and obeys it.

    The Cython `Model`'s instance methods are read-only, so a subclass is the
    only way in. Every override hands the full `*args, **kwargs` to `super()`
    and returns its result: a lever that bends nothing changes nothing SCIP
    does. `_install_scip_lever` binds `_lever` on a per-test subclass.
    """

    _lever: _ScipLever

    def setObjective(self, *args: object, **kwargs: object) -> object:
        if self._lever.armed:
            self._lever.objectives += 1
            self._lever.record("setObjective", self._lever.stage_index)
        return super().setObjective(*args, **kwargs)

    def optimize(self, *args: object, **kwargs: object) -> object:
        if self._lever.armed:
            self._lever.optimize_calls += 1
            self._lever.record("optimize", self._lever.optimize_calls)
        return super().optimize(*args, **kwargs)

    def freeTransform(self, *args: object, **kwargs: object) -> object:
        self._lever.record("freeTransform")
        return super().freeTransform(*args, **kwargs)

    def setParam(self, *args: object, **kwargs: object) -> object:
        self._lever.record("setParam", _argument(args, kwargs, 0, "name"), _argument(args, kwargs, 1, "value"))
        return super().setParam(*args, **kwargs)

    def addCons(self, *args: object, **kwargs: object) -> object:
        name = str(_argument(args, kwargs, 1, "name", ""))
        if self._lever.armed and name.startswith("pin:"):
            self._lever.pins[name[4:]] = _argument(args, kwargs, 0, "cons")._rhs
            self._lever.record("addCons", name)
        return super().addCons(*args, **kwargs)

    def getPrimalbound(self, *args: object, **kwargs: object) -> object:
        value = super().getPrimalbound(*args, **kwargs)
        return self._lever.shift(value) if self._lever.bends_bounds() else value

    def getDualbound(self, *args: object, **kwargs: object) -> object:
        value = super().getDualbound(*args, **kwargs)
        return self._lever.shift(value) if self._lever.bends_bounds() else value

    def getStatus(self, *args: object, **kwargs: object) -> object:
        return "timelimit" if self._lever.fakes_a_limit() else super().getStatus(*args, **kwargs)

    def getNSols(self, *args: object, **kwargs: object) -> object:
        return 0 if self._lever.fakes_a_limit() else super().getNSols(*args, **kwargs)


def _install_scip_lever(monkeypatch: pytest.MonkeyPatch, **settings: object) -> _ScipLever:
    """Make `compile_policy_program` build lever-instrumented models; return the lever."""
    lever = _ScipLever(**settings)

    class LeverModel(_LeverModel):
        _lever = lever

    monkeypatch.setattr(compiler_module, "Model", LeverModel)
    return lever


def _lever_run(monkeypatch: pytest.MonkeyPatch, scenario: ExactPlannerScenario, **settings: object) -> tuple[ExactPolicyView, SolverRunResult, _ScipLever]:
    """Compile a fresh instrumented model, arm the lever, run the cascade on a 30 s budget."""
    lever = _install_scip_lever(monkeypatch, **settings)
    view = build_exact_policy_view(scenario, purpose="primary")
    program = compile_policy_program(scenario, view)
    assert isinstance(program.model, _LeverModel), "the lever must instrument the model the solver runs"
    lever.arm()
    return view, solve_policy_program(program, time_budget_seconds=30.0), lever


def _objective_codes(view: ExactPolicyView) -> tuple[str, ...]:
    return tuple(objective.code for objective in sorted(view.objectives, key=lambda objective: objective.ordinal))


def _oracle_best(scenario: ExactPlannerScenario, view: ExactPolicyView) -> tuple[CandidateActionVector, dict[str, object]]:
    """The oracle's optimum, and its exact objective values by code."""
    oracle = run_exhaustive_oracle(scenario, view)
    assert oracle.best_candidate is not None
    assert oracle.best_evaluation is not None
    values, _tie_quanta = _lexicographic_key(view, oracle.best_evaluation)
    return oracle.best_candidate, dict(zip(_objective_codes(view), values, strict=True))


def _time_limits(lever: _ScipLever) -> list[tuple[int, float]]:
    """`(log index, value)` of every `limits/time` the run handed SCIP, in order."""
    return [(index, entry[2]) for index, entry in enumerate(lever.log) if entry[:2] == ("setParam", "limits/time")]


def _bound_contradiction(stage: SolverStageReport, exact: Fraction, target_count: int) -> str | None:
    """SCIP's bounds for one finished named stage against the exact value of its objective.

    Integral stages: `ceil(dual - 1e-6) <= v <= round(primal)`. Continuous
    stages: `dual - tol <= v <= primal + tol`, `tol = 1e-6 * max(1, |bound|)`,
    widened by `(n + 1) * 1e-6` for the score (`n` target weights and the
    uninvested row, the distance's quadratic rows, «Balanced»). `None` when
    they agree.
    """
    assert stage.primal is not None and stage.dual is not None, stage
    if stage.objective_code in _INTEGRAL_OBJECTIVE_CODES:
        low, high = Fraction(math.ceil(Fraction(stage.dual) - _BOUND_TOLERANCE)), Fraction(round(stage.primal))
    else:
        primal, dual = Fraction(stage.primal), Fraction(stage.dual)
        widening = (target_count + 1) * _BOUND_TOLERANCE if stage.objective_code in {"plan_score", "target_distance"} else Fraction(0)
        low = dual - _BOUND_TOLERANCE * max(1, abs(dual)) - widening
        high = primal + _BOUND_TOLERANCE * max(1, abs(primal)) + widening
    if low <= exact <= high:
        return None
    return f"{stage.objective_code}: exact {exact} outside [{float(low)!r}, {float(high)!r}] (primal {stage.primal!r}, dual {stage.dual!r})"


def test_stage_pin_never_sits_below_the_exact_value_of_its_candidate(monkeypatch: pytest.MonkeyPatch) -> None:
    """A finished stage is pinned at `max(primal, exact)`, `exact` being its
    own candidate's replayed value: SCIP's float may not cut off the optimum.

    The lever makes SCIP report the score, the common cascade's first stage
    since SLIP of project 67, a thousandth low. A pin at that primal leaves the
    next face empty; a pin at the exact value (as the solver sees it) lets the
    cascade run on to the oracle's plan. The proof is not asserted: the bound
    check is right to flag the shifted primal.
    """
    scenario = _two_asset_pac_scenario()
    view, result, lever = _lever_run(monkeypatch, scenario, target_stage=0, shift=lambda value: value * 0.999)
    best_candidate, _best = _oracle_best(scenario, view)
    seen = solver_view_objectives(scenario, view, evaluate_exact_candidate(scenario, view, best_candidate))["plan_score"]
    exact = Fraction(seen.numerator, seen.denominator)
    assert result.stages[0].stage == "plan_score" and exact > 0, "PREMISE: stage 1 is the score, positive at the optimum"

    assert "plan_score" in lever.pins, lever.log
    assert Fraction(lever.pins["plan_score"]) >= exact, f"plan_score pinned at {lever.pins['plan_score']!r}, below its exact value {exact}"
    broken = [(stage.stage, stage.status, stage.scip_status) for stage in result.stages if stage.status == "infeasible" or stage.scip_status in {"infeasible", "not_reached"}]
    assert broken == []
    assert result.candidate is not None
    assert _quanta(result.candidate) == _quanta(best_candidate)


def test_an_integral_stage_scip_misreports_is_pinned_exactly_and_never_proven(monkeypatch: pytest.MonkeyPatch) -> None:
    """An integral stage is pinned at `max(round(primal), exact)`, and a
    primal the exact replay contradicts is an anomaly that withholds the proof.

    The lever makes SCIP report `route_priority` one unit low (primal and
    dual). The order of the assertions is the order of the fixes: the exact
    pin lets every stage finish (1) but alone would still prove the run
    optimal; only the bound check raises the anomaly (2) that refuses the
    proof (3). Every stage did finish, so the stop is `completed` (4).
    """
    scenario = _two_asset_pac_scenario()
    view, result, _lever = _lever_run(monkeypatch, scenario, target_stage=2, shift=lambda value: value - 1)
    objective_codes = list(_objective_codes(view))
    _best_candidate, best = _oracle_best(scenario, view)
    assert objective_codes[2] == "route_priority", f"PREMISE: stage 3 is route_priority, got {objective_codes}"
    assert best["route_priority"] >= 1, f"PREMISE: the oracle's best route_priority is at least 1, got {best['route_priority']}"

    assert all(stage.status == "finished" for stage in result.stages), [(stage.stage, stage.status, stage.scip_status) for stage in result.stages]
    assert result.anomaly is not None
    conclusion = conclude_with_solver(result, objective_codes=objective_codes, published=result.candidate)
    assert not isinstance(conclusion, OptimalProvenConclusion), conclusion
    assert PR.build_stop_reason(result) == "completed"


@pytest.mark.parametrize("build_scenario", _ORACLE_AGREEMENT_FIXTURES + _PRUDENT_FIXTURES)
def test_finished_stage_bounds_bracket_the_exact_replay(build_scenario: Callable[[], ExactPlannerScenario]) -> None:
    """On every oracle-agreement and prudent fixture, SCIP's dual and primal for each
    finished named stage bracket the value of that stage's objective on the
    published candidate as the solver sees it (``solver_view_objectives``: the
    replay's postings less their reserve, SLIP of project 67), and the run
    carries no anomaly.

    The false-positive guard of the bound check: an honest SCIP run must pass
    it untouched, so the check can never withhold a proof SCIP earned. Tie
    stages carry no named objective and are not checked.
    """
    scenario = build_scenario()
    view, result = _run(scenario)
    assert result.outcome == "incumbent"
    assert result.candidate is not None
    evaluation = evaluate_exact_candidate(scenario, view, result.candidate)
    assert (evaluation.candidate_valid, evaluation.feasible) == (True, True)

    seen = solver_view_objectives(scenario, view, evaluation)
    named = [stage for stage in result.stages if stage.status == "finished" and not stage.stage.startswith("tie:")]
    assert named, [(stage.stage, stage.status) for stage in result.stages]
    exact_values = [seen[stage.objective_code] for stage in named]
    contradictions = [_bound_contradiction(stage, Fraction(exact.numerator, exact.denominator), len(scenario.target_weights)) for stage, exact in zip(named, exact_values, strict=True)]
    assert [item for item in contradictions if item is not None] == []
    assert result.anomaly is None


def test_a_limited_first_stage_leaves_the_tail_running_on_its_face() -> None:
    """When stage 1 stops on a limit holding a candidate, its face is pinned
    and every later stage still runs: `unfinished`, on the incumbent face,
    with its own SCIP observations -- never `not_reached`.

    `node_limit=1` stops stage 1 of the synthetic 5x2 grid at `nodelimit`
    with a candidate. The tail may only keep or improve that candidate
    lexicographically (`<=`: a strict gain depends on SCIP's heuristics), and
    the node limit that stopped stage 1 is the stop.
    """
    scenario, view = scenario_of(make(**V["5x2"]))
    assert _objective_codes(view) == ("plan_score", "operation_count", "route_priority"), f"PREMISE: {_objective_codes(view)}"
    result = solve_policy_program(compile_policy_program(scenario, view), time_budget_seconds=30.0, node_limit=1)

    assert (result.stages[0].status, result.stages[0].scip_status) == ("unfinished", "nodelimit"), result.stages[0]
    for stage in result.stages[1:]:
        observed = (stage.stage, stage.status, stage.scope, stage.scip_status, stage.primal)
        assert stage.status == "unfinished", observed
        assert stage.scope == "incumbent_face", observed
        assert stage.scip_status != "not_reached", observed
        assert stage.primal is not None, observed

    assert result.outcome == "incumbent"
    assert result.candidate is not None
    evaluation = evaluate_exact_candidate(scenario, view, result.candidate)
    assert (evaluation.candidate_valid, evaluation.feasible) == (True, True)
    assert result.anomaly is None
    values, _tie_quanta = _lexicographic_key(view, evaluation)
    assert values <= (R(17425, 4), R(65, 2), R(13), R(3187, 400), R(8)), values
    assert PR.build_stop_reason(result) == "node_limit"


def test_stage_one_reserve_is_a_tenth_of_the_budget_capped_at_three_seconds() -> None:
    """Stage 1 keeps `min(3 s, 10% of the budget)` back, to resume on."""
    from backend.app.services.pac_allocator.solver import stage_one_reserve_seconds  # noqa: PLC0415 — added by S3

    assert stage_one_reserve_seconds(30.0) == 3.0
    assert stage_one_reserve_seconds(3.5) == pytest.approx(0.35)


def test_stage_one_time_limit_holds_the_reserve_back(monkeypatch: pytest.MonkeyPatch) -> None:
    """Stage 1's `limits/time` is the remaining budget minus the reserve:
    about 27 s of a 30 s budget, never the whole 30.
    """
    _view, _result, lever = _lever_run(monkeypatch, _two_asset_pac_scenario())
    time_limits = _time_limits(lever)
    assert time_limits, lever.log
    assert 26.0 <= time_limits[0][1] <= 27.0, time_limits


def test_stage_one_resumes_once_on_its_reserve_when_its_limit_left_no_solution(monkeypatch: pytest.MonkeyPatch) -> None:
    """Stage 1 ending on a limit with no solution is resumed once on the same
    transformed problem: `limits/time` raised by the reserve, then a second
    `optimize()`, with no `freeTransform` and no new objective in between.

    The lever fakes the limit after the first `optimize()` only. SCIP really
    solved it, and resuming a solved model keeps its solutions, so the resume
    surfaces the incumbent.
    """
    _view, result, lever = _lever_run(monkeypatch, _two_asset_pac_scenario(), fake_optimize_calls=frozenset({1}))

    assert ("optimize", 2) in lever.log, f"stage 1 was not resumed: {lever.log}"
    first_call, second_call = lever.log.index(("optimize", 1)), lever.log.index(("optimize", 2))
    first_limit = [value for index, value in _time_limits(lever) if index < first_call][-1]
    between = lever.log[first_call + 1 : second_call]
    assert [entry[:2] for entry in between] == [("setParam", "limits/time")], between
    assert between[0][2] == pytest.approx(first_limit + 3.0, abs=0.5), (first_limit, between)
    assert result.outcome == "incumbent"


def test_stage_one_resume_that_finds_nothing_is_still_no_incumbent(monkeypatch: pytest.MonkeyPatch) -> None:
    """The resume happens once: still no solution after it is `no_incumbent`,
    exactly as without a resume, after two `optimize()` calls in total.
    """
    _view, result, lever = _lever_run(monkeypatch, _two_asset_pac_scenario(), fake_optimize_calls=frozenset({1, 2}))

    assert result.outcome == "no_incumbent"
    assert lever.optimize_calls == 2, lever.log


def test_solver_matches_oracle_on_two_buys_sharing_a_conversion() -> None:
    """A2 step 7: N1 in small. Two buy routes share one EUR to USD decision; the solver is optimal in its own model (the
    prudent one since SLIP of project 67, whose reserve the oracle's plan needs)."""
    test_the_solver_is_optimal_in_its_own_model(_shared_pair_scenario, Fraction(1, 5))
    view = build_exact_policy_view(_shared_pair_scenario())
    assert len([access for access in view.decisions if access.family == "fx_debit"]) == 1


def test_solver_matches_oracle_when_both_directions_exist() -> None:
    """V7, N2 in small: both directions of EUR/USD exist at one Broker. SCIP and the exhaustive oracle agree exactly, and the
    plan converts in one direction at most."""
    test_solver_incumbent_equals_exhaustive_oracle_optimum(_two_way_scenario)
    view, result = _run(_two_way_scenario())
    fx_quanta = [value for decision_id, value in _quanta(result.candidate).items() if decision_id.startswith("fx:")]
    assert len(fx_quanta) == 2
    assert min(fx_quanta) == 0


@pytest.mark.parametrize(
    "build",
    [
        pytest.param(lambda: _limit_plan_scenario(asset_a=(None, ExactLimit("amount", R(30)))), id="asset-maximum"),
        pytest.param(lambda: _limit_plan_scenario(asset_a=(ExactLimit("amount", R(20)), None), weights=(R(0), R(1))), id="asset-minimum-at-zero-target"),
        pytest.param(lambda: _limit_plan_scenario(cash=_CASH_MAX_40), id="cash-maximum-t11"),
    ],
)
def test_solver_matches_oracle_with_entry_limits(build) -> None:
    """A3: SCIP and the exhaustive oracle agree exactly with limits on entries (T11 in small). The plan honours every limit:
    a maximum of EUR40 on the cash cell makes the plan invest at least EUR60."""
    test_solver_incumbent_equals_exhaustive_oracle_optimum(build)
    scenario = build()
    view, result = _run(scenario)
    evaluation = evaluate_exact_candidate(scenario, view, result.candidate)
    assert evaluation.feasible is True


def test_solver_matches_oracle_when_a_currency_could_relay() -> None:
    """V7 widened, in small: EUR to USD and USD to CHF could chain. SCIP and the exhaustive oracle agree exactly, and the plan
    never both receives and gives in one currency at the Broker."""
    test_solver_incumbent_equals_exhaustive_oracle_optimum(_relay_scenario)
    view, result = _run(_relay_scenario())
    scenario = _relay_scenario()
    quanta = _quanta(result.candidate)
    eur_usd, usd_chf = fx_id(scenario, source="EUR", destination="USD"), fx_id(scenario, source="USD", destination="CHF")
    assert not (quanta[eur_usd] > 0 and quanta[usd_chf] > 0)


# --------------------------------------------------------------------------
# B2 (project 67): the Rebalancer's single objective in SCIP
# --------------------------------------------------------------------------

_WEIGHTED_FOUR = pac_models.ExactTargetFidelity(kind="weighted", distance_weight=R(4))
_TARGET_FIRST = pac_models.ExactTargetFidelity(kind="target_first", distance_weight=None)


def _reb_run(scenario: ExactPlannerScenario) -> tuple[ExactPolicyView, SolverRunResult, ExactEvaluation]:
    view, result = _run(scenario, time_budget_seconds=30.0)
    assert result.outcome == "incumbent" and result.candidate is not None, (result.outcome, result.anomaly)
    evaluation = evaluate_exact_candidate(scenario, view, result.candidate)
    assert (evaluation.candidate_valid, evaluation.feasible) == (True, True), evaluation.conflict_codes
    return view, result, evaluation


def _exact_objectives(view: ExactPolicyView, evaluation: ExactEvaluation) -> dict[str, Fraction]:
    by_ref = {item.ref_id: item.value for item in evaluation.objectives}
    return {ref.code: Fraction(by_ref[ref.ref_id].numerator, by_ref[ref.ref_id].denominator) for ref in view.objectives}


def _proven(view: ExactPolicyView, result: SolverRunResult) -> bool:
    conclusion = conclude_with_solver(result, objective_codes=list(_objective_codes(view)), published=result.candidate)
    return isinstance(conclusion, OptimalProvenConclusion)


_HAND_CASES = [
    pytest.param(cases.t1, {}, Fraction(8, 25), id="t1-no-trade"),
    pytest.param(cases.t4, {cases.buy_decision("asset:b"): 195}, Fraction(1_001, 200), id="t4-buy-195-of-b"),
    pytest.param(cases.t5, {}, Fraction(2), id="t5-idle-cash-wins"),
    pytest.param(lambda: cases.t6(target_fidelity=_WEIGHTED_FOUR), {cases.buy_decision("asset:a"): 1}, Fraction(3_205), id="t6-one-unit"),
]


@pytest.mark.parametrize(("build", "plan", "score"), _HAND_CASES)
def test_solver_finds_the_hand_computed_plan(build, plan: dict[str, int], score: Fraction) -> None:
    """Specifica §11, at their real size (1 EUR steps): SCIP finds the plan computed by hand, every stage closes, the replay
    confirms it and gives the hand's ``J``; the run is «optimal proven»."""
    scenario = build()
    view, result, evaluation = _reb_run(scenario)
    assert {key: value for key, value in _quanta(result.candidate).items() if value} == plan
    assert _exact_objectives(view, evaluation)["plan_score"] == score
    assert all(stage.status == "finished" for stage in result.stages), [(stage.stage, stage.status, stage.scip_status) for stage in result.stages]
    assert result.anomaly is None and _proven(view, result)


@pytest.mark.parametrize(
    "build",
    [
        pytest.param(lambda: cases.t4(amount_step=R(5), caps={"asset:a": R(200), "asset:b": R(200)}), id="t4-reduced"),
        pytest.param(lambda: cases.t5(amount_step=R(5), caps={"asset:a": R(100), "asset:b": R(100)}), id="t5-reduced"),
        pytest.param(lambda: cases.t6(target_fidelity=_WEIGHTED_FOUR), id="t6"),
        pytest.param(lambda: cases.t5(amount_step=R(5), caps={"asset:a": R(100), "asset:b": R(100)}, target_fidelity=_TARGET_FIRST), id="t5-reduced-target-first"),
    ],
)
def test_rebalancer_solver_equals_the_exhaustive_oracle(build) -> None:
    """On the reduced cases SCIP's plan is the oracle's, objectives and tie-breaks included."""
    scenario = build()
    view, result, evaluation = _reb_run(scenario)
    best_candidate, best = _oracle_best(scenario, view)
    assert _quanta(result.candidate) == _quanta(best_candidate)
    assert _exact_objectives(view, evaluation) == {code: Fraction(value.numerator, value.denominator) for code, value in best.items()}


def test_target_first_buys_what_the_weighted_score_leaves_idle() -> None:
    """T5: at «Balanced» the 5 EUR fee is worth more than the penalty, so the plan does nothing; «Target first» pays it and
    buys 95 of B (``D`` = 50 against 20 000), then loses only the fee."""
    _view, weighted, _evaluation = _reb_run(cases.t5())
    assert {key: value for key, value in _quanta(weighted.candidate).items() if value} == {}
    view, chain, evaluation = _reb_run(cases.t5(target_fidelity=_TARGET_FIRST))
    assert {key: value for key, value in _quanta(chain.candidate).items() if value} == {cases.buy_decision("asset:b"): 95}
    objectives = _exact_objectives(view, evaluation)
    assert (objectives["target_distance"], objectives["wealth_loss"]) == (Fraction(50), Fraction(5))


def test_tie_break_prefers_fewer_operations_then_route_priority() -> None:
    """Two Brokers with the same fee and the same cash pool reachable by a free transfer (specifica §6.4, absurd n. 6): the
    plan buys 195 of B once, on the Broker that already holds the cash, with no transfer in between; same ``J`` either way,
    fewer operations wins. The second Broker's route has the better priority, which must not buy a transfer."""
    base = cases.t4()
    broker_y = replace(base.brokers[0], broker_id="broker:y", name="broker:y")
    route_y = replace(next(route for route in base.order_routes if route.asset_id == "asset:b"), route_id="route:buy:asset:b:y", broker_id="broker:y", priority=0)
    routes = tuple(sorted((*(replace(route, priority=3) for route in base.order_routes), route_y), key=lambda item: item.route_id))
    lane = pac_models.ExactTransferLane(source_broker_id=cases.BROKER, destination_broker_id="broker:y", currency="EUR")
    scenario = replace(base, brokers=tuple(sorted((*base.brokers, broker_y), key=lambda item: item.broker_id)), order_routes=routes, transfer_lanes=(lane,))

    view, result, evaluation = _reb_run(scenario)
    assert {key: value for key, value in _quanta(result.candidate).items() if value} == {cases.buy_decision("asset:b"): 195}
    assert _exact_objectives(view, evaluation)["operation_count"] == 1


def test_cash_reaches_a_buy_on_another_broker_through_a_lane() -> None:
    """B3 of project 67: the cash sits on Broker X, every buy route on Broker Y, a free lane X → Y in EUR. The cash is not
    trapped (one hop over a lane reaches a buy) and SCIP moves it: 200 EUR to Y, then 195 of B bought there, as in T4."""
    base = cases.t4()
    broker_y = replace(base.brokers[0], broker_id="broker:y", name="broker:y")
    routes = tuple(replace(route, broker_id="broker:y") for route in base.order_routes)
    lane = pac_models.ExactTransferLane(source_broker_id=cases.BROKER, destination_broker_id="broker:y", currency="EUR")
    scenario = replace(base, brokers=tuple(sorted((*base.brokers, broker_y), key=lambda item: item.broker_id)), order_routes=routes, transfer_lanes=(lane,))

    view, result, evaluation = _reb_run(scenario)
    assert evaluation.accounting is not None
    assert (evaluation.accounting.reachable_funding, evaluation.accounting.trapped_funding) == (R(200), ZERO)
    transfer_id = transfer_decision_id(lane)
    plan = {key: value for key, value in _quanta(result.candidate).items() if value}
    assert plan == {cases.buy_decision("asset:b"): 195, transfer_id: 20_000}
    assert _exact_objectives(view, evaluation)["plan_score"] == Fraction(1_001, 200)


@pytest.mark.parametrize(
    "build",
    [
        pytest.param(cases.t4, id="t4"),
        pytest.param(lambda: cases.t6(target_fidelity=_WEIGHTED_FOUR), id="t6"),
        pytest.param(lambda: cases.t4(target_fidelity=pac_models.ExactTargetFidelity(kind="weighted", distance_weight=R(1, 1000))), id="t4-lambda-thousandth"),
        pytest.param(lambda: cases.t4(target_fidelity=pac_models.ExactTargetFidelity(kind="weighted", distance_weight=R(1000))), id="t4-lambda-thousand"),
        pytest.param(lambda: cases.scenario("t4-x20", holdings={"asset:a": R(100_000), "asset:b": R(96_000)}, cash=R(4_000), weights={"asset:a": R(1, 2), "asset:b": R(1, 2)}), id="t4-f-200000"),
        pytest.param(lambda: cases.t4(target_fidelity=_TARGET_FIRST), id="t4-target-first"),
    ],
)
def test_finished_score_stage_bounds_bracket_the_exact_replay(build) -> None:
    """D2, D3: the exact value of every finished named stage, times the stage's scale, lies within SCIP's bounds widened by
    the band the stage declares; no anomaly. Repeated with ``F`` = 200 000 and with ``λ`` = 1/1000 and 1000."""
    scenario = build()
    view, result, evaluation = _reb_run(scenario)
    program = compile_policy_program(scenario, view)
    exact = _exact_objectives(view, evaluation)
    for report in result.stages:
        if report.status != "finished" or report.stage.startswith("tie:"):
            continue
        stage = program.objective_stages[report.ordinal - 1]
        scaled = stage.scale * exact[report.objective_code]
        band = Fraction(stage.band) + _BOUND_TOLERANCE * max(1, abs(Fraction(report.primal)))
        assert Fraction(report.dual) - band <= scaled <= Fraction(report.primal) + band, (report.stage, report.primal, report.dual, float(scaled))
    assert result.anomaly is None and _proven(view, result)


def test_score_stage_pin_never_sits_below_the_scaled_exact_value(monkeypatch: pytest.MonkeyPatch) -> None:
    """The ``plan_score`` pin is at least ``J`` of its candidate, exactly (``λ·D/F + C``, euros at scale 1 since lot S1 of
    project 67): SCIP reporting the score a little low does not cut the plan out of the tie-break stages."""
    scenario = cases.t4()
    view, result, lever = _lever_run(monkeypatch, scenario, target_stage=0, shift=lambda value: value * 0.999)
    assert "plan_score" in lever.pins, lever.log
    assert Fraction(lever.pins["plan_score"]) >= Fraction(1_001, 200)
    assert result.candidate is not None
    assert {key: value for key, value in _quanta(result.candidate).items() if value} == {cases.buy_decision("asset:b"): 195}


def test_operation_count_stage_is_pinned_as_an_integer(monkeypatch: pytest.MonkeyPatch) -> None:
    """``operation_count`` is among the integral stages: pinned at a whole number, not with a relative slack."""
    scenario = cases.t4()
    _view, _result, lever = _lever_run(monkeypatch, scenario, target_stage=1, shift=lambda value: value + 0.25)
    assert Fraction(lever.pins["operation_count"]).denominator == 1


@pytest.mark.parametrize(("build", "plan", "score"), _HAND_CASES)
def test_plan_never_scores_worse_than_doing_nothing(build, plan: dict[str, int], score: Fraction) -> None:
    """P2: with no limit, doing nothing is a plan, so the published ``J`` is never above its ``J``."""
    scenario = build()
    view, _result, evaluation = _reb_run(scenario)
    zero = evaluate_exact_candidate(scenario, view, CandidateActionVector(view_id=view.view_id, candidate_id="zero", decisions=tuple(pac_models.CandidateDecision(decision_id=item.decision_id, quanta=0) for item in view.decisions)))
    assert _exact_objectives(view, evaluation)["plan_score"] <= _exact_objectives(view, zero)["plan_score"]


def test_a_held_asset_limit_reads_its_current_value_in_the_model() -> None:
    """V5 on a held Asset counts ``V⁰`` (the integer bound of its single route subtracts it): T4 with a maximum of 4 900 on B
    lets the plan buy at most 100 of it, in SCIP as in the replay."""
    base = cases.t4()
    scenario = replace(base, target_weights=tuple(replace(item, maximum=ExactLimit("amount", R(4_900))) if item.asset_id == "asset:b" else item for item in base.target_weights))
    _view, result, evaluation = _reb_run(scenario)
    bought = _quanta(result.candidate).get(cases.buy_decision("asset:b"), 0)
    assert bought == 100
    assert _by_id_value(evaluation.assets, "asset:b") == R(4_900)


def _by_id_value(rows, asset_id: str):
    return next(row.final_value for row in rows if row.asset_id == asset_id)


def test_a_rejected_tie_break_is_reported_unfinished_and_keeps_the_best_plan(monkeypatch: pytest.MonkeyPatch) -> None:
    """D4 (the B2 review of project 67): a tie-break whose plan is worse in exact arithmetic on what precedes it keeps the
    best plan, and its stage is reported ``unfinished`` and ``rejected``; the stop is still «completed»."""
    scenario = cases.t4()
    view = build_exact_policy_view(scenario)
    program = compile_policy_program(scenario, view)
    stages = program.objective_stages
    assert [stage.code for stage in stages[:3]] == ["plan_score", "operation_count", "route_priority"] and stages[1].tie_break
    cascade = solver_module._Cascade(program=program, checkpoint=None, reports=[])
    best = object()
    cascade.best, cascade.best_values = best, tuple(Fraction(0) for _ in stages)
    worse = (Fraction(1), *(Fraction(0) for _ in stages[1:]))
    monkeypatch.setattr(solver_module, "_replay", lambda _cascade, _candidate: (worse, True))

    solver_module._take_candidate(cascade, object(), 2)
    assert cascade.best is best and cascade.rejected == {2}

    observation = solver_module._StageObservation(scip_status="optimal", has_solution=True, primal=1.0, dual=1.0, absolute_gap=0.0, relative_gap=0.0, solving_seconds=0.0, nodes=1)
    assert solver_module._close_stage(cascade, stages[1], 1, observation)
    (report,) = cascade.reports
    assert (report.status, report.rejected, report.tie_break) == ("unfinished", True, True)
    run = solver_module.SolverRunResult(view_id=view.view_id, outcome="incumbent", candidate=None, stages=(report,), engine="SCIP", version="x", settings=(), tolerances=solver_module.SolverTolerances(1e-6, 1e-9, 0.0, 0.0), wall_seconds=0.0, finished_stage_count=0, anomaly=None)
    assert PR.build_stop_reason(run) == "completed"


# ---------------------------------------------------------------------------
# SLIP-P of project 67: a stage of the fixed order that SCIP finds empty on its own face


_EMPTY = solver_module._StageObservation(scip_status="infeasible", has_solution=False, primal=None, dual=None, absolute_gap=None, relative_gap=None, solving_seconds=0.0, nodes=0)
_CLOSED = solver_module._StageObservation(scip_status="optimal", has_solution=True, primal=0.0, dual=0.0, absolute_gap=0.0, relative_gap=0.0, solving_seconds=0.0, nodes=1)
_CUT = solver_module._StageObservation(scip_status="timelimit", has_solution=False, primal=None, dual=None, absolute_gap=None, relative_gap=None, solving_seconds=0.0, nodes=1)


def _cascade_up_to(scenario: ExactPlannerScenario, code: str, *, publishable: bool = True) -> tuple[solver_module._Cascade, int]:
    """The cascade of ``scenario`` with every stage before ``code`` (a code, or ``tie:`` for the first of the fixed order)
    closed at its optimum, holding a plan (``publishable``: one the exact replay accepted)."""
    program = compile_policy_program(scenario, build_exact_policy_view(scenario))
    stages = program.objective_stages
    index = next(position for position, stage in enumerate(stages) if stage.code.startswith(code))
    cascade = solver_module._Cascade(program=program, checkpoint=None, reports=[])
    cascade.best, cascade.outcome = object(), "incumbent"
    cascade.best_values = tuple(Fraction(0) for _ in stages) if publishable else None
    for position in range(index):
        cascade.reports.append(solver_module._stage_report(stages[position], position, _CLOSED, "finished"))
    return cascade, index


def _close_on(cascade: solver_module._Cascade, index: int, observation: solver_module._StageObservation) -> bool:
    return solver_module._close_stage(cascade, cascade.program.objective_stages[index], index, observation)


def _run_of(cascade: solver_module._Cascade) -> solver_module.SolverRunResult:
    finished = sum(1 for report in cascade.reports if report.status == "finished")
    return solver_module.SolverRunResult(
        view_id="view", outcome="incumbent", candidate=None, stages=tuple(cascade.reports), engine="SCIP", version="x", settings=(), tolerances=solver_module.SolverTolerances(1e-6, 1e-9, 0.0, 0.0), wall_seconds=0.0, finished_stage_count=finished, anomaly=cascade.anomaly
    )


def test_an_empty_face_in_the_fixed_order_is_a_tie_break_left_open() -> None:
    """The rule: after every named stage closed, a stage of the fixed order that SCIP finds infeasible on its face ends the
    cascade on the plan it holds, with no anomaly. The stages after it never ran; the stop is «completed», no limit."""
    from structlog.testing import capture_logs  # noqa: PLC0415 — beside its only use

    cascade, index = _cascade_up_to(cases.t4(), "tie:")
    best = cascade.best
    with capture_logs() as lines:
        assert not _close_on(cascade, index, _EMPTY)
    stages = cascade.program.objective_stages
    assert (cascade.anomaly, cascade.best, cascade.outcome) == (None, best, "incumbent")
    assert len(cascade.reports) == len(stages)
    report = cascade.reports[index]
    assert (report.status, report.empty_face, report.rejected, report.scip_status) == ("unfinished", True, False, "infeasible")
    assert {(later.scip_status, later.empty_face) for later in cascade.reports[index + 1 :]} <= {("not_reached", False)}
    assert PR.build_stop_reason(_run_of(cascade)) == "completed"
    # One line in place of the anomaly: the stage, and nothing of the user's.
    (line,) = lines
    assert (line["log_level"], line["stage"], line["ordinal"]) == ("warning", stages[index].code, index + 1)
    assert set(line) == {"event", "log_level", "stage", "ordinal"}


@pytest.mark.parametrize("code", ["operation_count", "route_priority"])
def test_an_empty_face_in_a_named_tie_break_stays_an_anomaly(code: str) -> None:
    """«Fewer operations» and «route priority» mean something to the user: an empty face there still takes the proof away."""
    cascade, index = _cascade_up_to(cases.t4(), code)
    assert not _close_on(cascade, index, _EMPTY)
    assert cascade.anomaly is not None and not cascade.reports[index].empty_face
    assert PR.build_stop_reason(_run_of(cascade)) == "time_limit"


def test_only_an_infeasible_face_is_left_open_any_other_status_is_an_anomaly() -> None:
    cascade, index = _cascade_up_to(cases.t4(), "tie:")
    assert not _close_on(cascade, index, replace(_EMPTY, scip_status="unbounded"))
    assert cascade.anomaly is not None and not cascade.reports[index].empty_face


def test_a_named_stage_cut_by_a_limit_keeps_the_anomaly() -> None:
    """Every named stage must have closed: with one cut by a limit the face is not the one the rule is about."""
    cascade, index = _cascade_up_to(cases.t4(), "tie:")
    named = next(position for position, report in enumerate(cascade.reports) if report.objective_code == "route_priority")
    cascade.reports[named] = replace(cascade.reports[named], status="unfinished", scip_status="timelimit")
    assert not _close_on(cascade, index, _EMPTY)
    assert cascade.anomaly is not None and not cascade.reports[index].empty_face


@pytest.mark.parametrize("code", ["operation_count", "route_priority"])
def test_a_named_tie_break_the_exact_comparison_rejected_still_leaves_the_fixed_order_open(code: str) -> None:
    """REB-MEASURE point 1 of project 67, option (a) (the developer, 09/12/2026): a named tie-break that SCIP closed and the
    exact comparison rejected (D4) is closed for the rule. The cascade kept the plan before it, the score's proof stands, and
    an empty face in the fixed order after it is the tie-break left open, not a «time limit». Measured on «Target first»:
    2 requests of 198 said «time limit» for this face alone (REB-MEASURE, 05/12/2026).

    Here the cascade and the stop; the wire (the named stage ``rejected``, the fixed order ``not_applied``,
    ``optimal_proven``) is pinned in ``test_pac_planner_schemas.py``, ``test_a_fixed_order_may_be_not_applied_after_a_rejected_named_tie_break``."""
    cascade, index = _cascade_up_to(cases.t4(), "tie:")
    named = next(position for position, report in enumerate(cascade.reports) if report.objective_code == code)
    assert cascade.reports[named].tie_break and cascade.reports[named].scip_status == "optimal"
    cascade.reports[named] = replace(cascade.reports[named], status="unfinished", rejected=True)
    best = cascade.best
    assert not _close_on(cascade, index, _EMPTY)
    assert (cascade.anomaly, cascade.best, cascade.outcome) == (None, best, "incumbent")
    report = cascade.reports[index]
    assert (report.status, report.empty_face, report.rejected, report.scip_status) == ("unfinished", True, False, "infeasible")
    assert {(later.scip_status, later.empty_face) for later in cascade.reports[index + 1 :]} <= {("not_reached", False)}
    assert PR.build_stop_reason(_run_of(cascade)) == "completed"


def test_a_rejected_stage_that_is_no_tie_break_keeps_the_anomaly() -> None:
    """Only a tie-break's rejection counts as closed: a rejected score stage (none exists today) would leave the face open."""
    cascade, index = _cascade_up_to(cases.t4(), "tie:")
    named = next(position for position, report in enumerate(cascade.reports) if report.objective_code == "plan_score")
    assert not cascade.reports[named].tie_break
    cascade.reports[named] = replace(cascade.reports[named], status="unfinished", rejected=True)
    assert not _close_on(cascade, index, _EMPTY)
    assert cascade.anomaly is not None and not cascade.reports[index].empty_face


def test_an_empty_face_with_no_publishable_plan_keeps_the_anomaly() -> None:
    cascade, index = _cascade_up_to(cases.t4(), "tie:", publishable=False)
    assert not _close_on(cascade, index, _EMPTY)
    assert cascade.anomaly is not None and not cascade.reports[index].empty_face


def test_the_pac_takes_the_empty_face_rule_with_the_common_cascade() -> None:
    """SLIP of project 67: the PAC runs the common cascade, its ``tie:`` stages are tie-breaks, and an empty face in the fixed
    order ends the cascade on the plan it holds with no anomaly, as in the Rebalancer (SLIP-P's repair (a))."""
    cascade, index = _cascade_up_to(_two_asset_pac_scenario(), "tie:")
    assert cascade.program.objective_stages[index].tie_break
    assert not _close_on(cascade, index, _EMPTY)
    assert cascade.anomaly is None and cascade.reports[index].empty_face


def test_a_limit_before_the_empty_face_is_still_the_stop() -> None:
    """A stage of the fixed order cut by the clock, then one empty in the tail: the proof stands, the stop is the limit."""
    cascade, index = _cascade_up_to(cases.t4(), "tie:")
    assert len(cascade.program.objective_stages) > index + 1, "PREMISE: T4 has two stages of the fixed order"
    assert _close_on(cascade, index, _CUT) and cascade.in_tail
    assert not _close_on(cascade, index + 1, _EMPTY)
    assert cascade.anomaly is None and cascade.reports[index + 1].empty_face
    assert PR.build_stop_reason(_run_of(cascade)) == "time_limit"


# ---------------------------------------------------------------------------
# GPAC-b of project 67: a pinned objective slipping inside SCIP's tolerance (lot 0b)
# ---------------------------------------------------------------------------

_SLIP_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "pac_allocator"


@pytest.mark.parametrize(
    "fixture",
    [
        pytest.param("pac_plan_request.slip-shortfall.2-0-0.json", id="shortfall"),
        pytest.param("pac_plan_request.slip-cost.2-0-0.json", id="explicit-cost"),
    ],
)
def test_a_pinned_objective_never_slips(fixture: str) -> None:
    """No finished stage publishes an exact value outside the bounds SCIP reported for it.

    The gallery's PAC draft of 19/11/2026 (mock data) on two EUR/USD rates where a later stage worsens an objective pinned
    before it, inside SCIP's tolerance: it is relative to the pin row's side (the invested total), 242 times looser than
    the check of ``_outside_reported_bounds``; after the slip the later stages re-accept the plan held instead of
    optimising (consultant REB, GPAC-b). Asserted is the fact, not a reference plan or cost.

    It was a known defect, reported as an expected failure until SLIP-A2b of project 67, which replaced the PAC's chain of
    stages with the common cascade: no pinned objective slips any more on these drafts.
    """
    scenario, view = scenario_of(json.loads((_SLIP_FIXTURES / fixture).read_text(encoding="utf-8")))
    result = solve_policy_program(compile_policy_program(scenario, view), time_budget_seconds=30.0)
    assert result.outcome == "incumbent" and result.candidate is not None, (result.outcome, result.anomaly)
    assert result.anomaly is None, result.anomaly


# ---------------------------------------------------------------------------
# PN-P1 of release 1.5: a search that works a round at a time (``PausableSearch``)
#
# A limit of nodes stops a round, never the clock, so every machine stops at the same place. ``5x2`` and ``3x2`` stay
# open for several such rounds, ``2x2`` closes in its second, ``5x1`` and ``1x2`` in their first.
# ---------------------------------------------------------------------------

_ROUND_SECONDS = 20.0  # far more than any of these rounds needs: the nodes stop them
_FIRST_NODES, _MORE_NODES = 1, 20


class _RoundsModel(ScipModel):
    """A model that writes down who was asked what, and stops a pin built on another model's variables.

    ``calls`` holds ``(model, name, detail)`` for every model the compiler builds: a round works on two of them, the search's
    own and the copy, and a test tells them apart by identity. SCIP does not check whose variables a row holds: a foreign one
    corrupts memory, and may still answer. Here it is an assertion, before SCIP sees it.
    """

    calls: list[tuple[ScipModel, str, object]]
    #: Seconds added to the solving clock this model reports, set by a test on one instance.
    extra_seconds: float = 0.0

    def setObjective(self, *args: object, **kwargs: object) -> object:
        self.calls.append((self, "setObjective", None))
        return super().setObjective(*args, **kwargs)

    def optimize(self, *args: object, **kwargs: object) -> object:
        self.calls.append((self, "optimize", None))
        return super().optimize(*args, **kwargs)

    def freeTransform(self, *args: object, **kwargs: object) -> object:
        self.calls.append((self, "freeTransform", None))
        return super().freeTransform(*args, **kwargs)

    def setParam(self, *args: object, **kwargs: object) -> object:
        name = _argument(args, kwargs, 0, "name")
        if name == "limits/time":
            self.calls.append((self, name, _argument(args, kwargs, 1, "value")))
        return super().setParam(*args, **kwargs)

    def addCons(self, *args: object, **kwargs: object) -> object:
        name = str(_argument(args, kwargs, 1, "name", ""))
        if name.startswith("pin:"):
            row = _argument(args, kwargs, 0, "cons")
            own = {variable.ptr() for variable in self.getVars()}
            assert {variable.ptr() for term in row.expr.terms for variable in term} <= own, f"{name} is built on another model's variables"
            self.calls.append((self, name, row._rhs))
        return super().addCons(*args, **kwargs)

    def addSol(self, *args: object, **kwargs: object) -> object:
        solution = _argument(args, kwargs, 0, "solution")
        plan = {variable.name: self.getSolVal(solution, variable) for variable in self.getVars()}
        stored = super().addSol(*args, **kwargs)
        self.calls.append((self, "addSol", (plan, stored)))
        return stored

    def getSolvingTime(self, *args: object, **kwargs: object) -> float:
        return super().getSolvingTime(*args, **kwargs) + self.extra_seconds


def _pausable(monkeypatch: pytest.MonkeyPatch, scenario: ExactPlannerScenario, *, node_limit: int | None = _FIRST_NODES) -> tuple[ExactPolicyView, solver_module.PausableSearch, list[tuple[ScipModel, str, object]]]:
    """A search over ``scenario`` that has not started, and the calls of every model built from here on."""
    calls: list[tuple[ScipModel, str, object]] = []
    monkeypatch.setattr(compiler_module, "Model", type("RoundsModel", (_RoundsModel,), {"calls": calls}))
    view = build_exact_policy_view(scenario)
    search = solver_module.PausableSearch(compile_policy_program(scenario, view), node_limit=node_limit, seed=3)
    assert isinstance(search.program.model, _RoundsModel), "PREMISE: the search runs on a recorded model"
    return view, search, calls


def _asked(calls: list[tuple[ScipModel, str, object]], model: ScipModel) -> list[str]:
    """What ``model`` was asked, by name and in order, its time limits left out."""
    return [name for owner, name, _detail in calls if owner is model and name != "limits/time"]


def _copies(calls: list[tuple[ScipModel, str, object]], search: solver_module.PausableSearch) -> list[ScipModel]:
    """The other models that searched in ``calls``, each once."""
    found: list[ScipModel] = []
    for owner, name, _detail in calls:
        if name == "optimize" and owner is not search.program.model and not any(owner is known for known in found):
            found.append(owner)
    return found


def _solver_key(scenario: ExactPlannerScenario, view: ExactPolicyView, result: SolverRunResult) -> tuple[Fraction, ...]:
    """The plan of ``result`` in the order the cascade compares plans: every objective in exact arithmetic, as the solver
    sees it, then the fixed order."""
    assert result.outcome == "incumbent" and result.candidate is not None, (result.outcome, result.anomaly)
    evaluation = evaluate_exact_candidate(scenario, view, result.candidate)
    assert (evaluation.candidate_valid, evaluation.feasible) == (True, True)
    seen = solver_view_objectives(scenario, view, evaluation)
    return (*(Fraction(seen[code].numerator, seen[code].denominator) for code in _objective_codes(view)), *(Fraction(quanta) for quanta in evaluation.canonical_tie_quanta))


def _rounds_setting(result: SolverRunResult) -> list[str]:
    return [setting.value for setting in result.settings if setting.name == "rounds"]


def _target_first(scenario: ExactPlannerScenario) -> ExactPlannerScenario:
    return replace(scenario, target_fidelity=pac_models.ExactTargetFidelity(kind="target_first", distance_weight=None))


def test_a_stopped_first_stage_resumes_the_same_search(monkeypatch: pytest.MonkeyPatch) -> None:
    """Three rounds of one search: each goes on from where the last one stopped. The nodes and the seconds add up, the
    bound never falls, the plan never gets worse, and the paused model is only ever asked to go on: a new objective or a
    freed problem would start it again."""
    scenario, _view = scenario_of(make(**V["5x2"]))
    view, search, calls = _pausable(monkeypatch, scenario)
    results = [search.run_round(_ROUND_SECONDS)]
    search.node_limit = _MORE_NODES
    results += [search.run_round(_ROUND_SECONDS) for _ in range(2)]
    first_stages = [result.stages[0] for result in results]
    assert search.open and [stage.scip_status for stage in first_stages] == ["nodelimit"] * 3, f"PREMISE: the nodes stop every round: {first_stages}"

    nodes, seconds, bounds = ([getattr(stage, name) for stage in first_stages] for name in ("nodes", "solving_seconds", "dual"))
    assert nodes[0] < nodes[1] < nodes[2] and seconds[0] < seconds[1] < seconds[2], (nodes, seconds)
    assert bounds == sorted(bounds), f"the lower bound fell: {bounds}"
    keys = [_solver_key(scenario, view, result) for result in results]
    assert keys[0] >= keys[1] >= keys[2], "a round made the plan worse"
    assert _asked(calls, search.program.model) == ["setObjective", "optimize", "optimize", "optimize"], "the same search, asked to go on"
    assert [_rounds_setting(result) for result in results] == [[], ["2"], ["3"]], "named only from the second round"


def test_the_tail_on_a_copy_leaves_the_search_resumable(monkeypatch: pytest.MonkeyPatch) -> None:
    """The stages after the paused one run, on a second model of their own: the paused one keeps its nodes and its plans,
    takes no pin, and searches on in the next round."""
    scenario, _view = scenario_of(make(**V["5x2"]))
    _view, search, calls = _pausable(monkeypatch, scenario)
    result = search.run_round(_ROUND_SECONDS)
    paused = search.program.model

    assert (result.stages[0].status, result.stages[0].scip_status) == ("unfinished", "nodelimit"), result.stages[0]
    later = [(stage.stage, stage.status, stage.scope, stage.primal is not None) for stage in result.stages[1:]]
    assert later and all(facts[1:] == ("unfinished", "incumbent_face", True) for facts in later), f"the tail did not run: {later}"
    assert result.anomaly is None

    assert len(_copies(calls, search)) == 1, "one copy a round"
    assert _asked(calls, paused) == ["setObjective", "optimize"], "the tail touched the paused search"
    assert (paused.getStatus(), paused.getNNodes()) == ("nodelimit", result.stages[0].nodes) and paused.getNSols() > 0

    search.node_limit = _MORE_NODES
    assert search.run_round(_ROUND_SECONDS).stages[0].nodes > result.stages[0].nodes


def test_the_tail_on_a_copy_starts_from_the_stored_plans(monkeypatch: pytest.MonkeyPatch) -> None:
    """The copy is given the plans SCIP would have kept had the paused search been freed: its ten best, value by value,
    before it searches. Without them the tail would start from nothing."""
    scenario, _view = scenario_of(make(**V["5x2"]))
    _view, search, calls = _pausable(monkeypatch, scenario)
    search.run_round(_ROUND_SECONDS)
    paused = search.program.model
    kept = paused.getSols()[: paused.getParam("limits/maxorigsol")]
    assert len(kept) > 1, "PREMISE: the paused search holds several plans"

    (copy,) = _copies(calls, search)
    asked = _asked(calls, copy)
    assert "addSol" not in asked[asked.index("optimize") :], "every plan is given before the search"
    offered = [detail for owner, name, detail in calls if owner is copy and name == "addSol"]
    assert [plan for plan, _stored in offered] == [{variable.name: paused.getSolVal(plan, variable) for variable in paused.getVars()} for plan in kept]
    assert offered[0][1], "SCIP keeps the best plan it is given"


@pytest.mark.parametrize("name", ["5x1", "1x2"])
def test_a_search_that_closes_in_its_first_round_is_todays(monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    """A search that needs no second round is the one-round search: same plan, same stages, same settings, on its own
    model alone."""
    scenario, view = scenario_of(make(**V[name]))
    today = solve_policy_program(compile_policy_program(scenario, view), time_budget_seconds=_ROUND_SECONDS, seed=3)
    _view, search, calls = _pausable(monkeypatch, scenario, node_limit=None)
    result = search.run_round(_ROUND_SECONDS)

    assert not search.open
    assert _copies(calls, search) == []
    assert result.candidate == today.candidate
    assert [replace(stage, solving_seconds=0.0) for stage in result.stages] == [replace(stage, solving_seconds=0.0) for stage in today.stages]
    assert (result.outcome, result.anomaly, result.settings, result.tolerances, result.finished_stage_count) == (today.outcome, today.anomaly, today.settings, today.tolerances, today.finished_stage_count)


def test_a_search_that_closes_later_proves_its_plan(monkeypatch: pytest.MonkeyPatch) -> None:
    """Stopped, then closed: the round that closes the score runs the rest of the cascade on the search's own model and its
    answer is a proof, the very optimum of a search that was never stopped."""
    scenario, _view = scenario_of(make(**V["2x2"]))
    whole = solve_policy_program(compile_policy_program(scenario, build_exact_policy_view(scenario)), time_budget_seconds=_ROUND_SECONDS, seed=3)
    view, search, calls = _pausable(monkeypatch, scenario)
    codes = list(_objective_codes(view))

    first = search.run_round(_ROUND_SECONDS)
    assert search.open, "PREMISE: one node does not close it"
    assert not isinstance(conclude_with_solver(first, objective_codes=codes, published=first.candidate), OptimalProvenConclusion)

    search.node_limit = 10_000
    calls.clear()
    last = search.run_round(_ROUND_SECONDS)
    assert not search.open
    assert (last.anomaly, {stage.status for stage in last.stages}) == (None, {"finished"}), [(stage.stage, stage.status) for stage in last.stages]
    assert isinstance(conclude_with_solver(last, objective_codes=codes, published=last.candidate), OptimalProvenConclusion)
    assert _copies(calls, search) == [], "the last round needs no copy"
    assert _solver_key(scenario, view, last) == _solver_key(scenario, view, whole)
    assert _rounds_setting(last) == ["2"]


def test_target_first_goes_on_from_its_second_objective(monkeypatch: pytest.MonkeyPatch) -> None:
    """«Target first» has two objectives. One node a round closes the distance first, then stops on the money lost: the
    search goes on from there, the distance stays closed, and the copy of each round holds the distance's pin."""
    scenario = _target_first(scenario_of(make(**V["5x2_disjoint"]))[0])
    view, search, calls = _pausable(monkeypatch, scenario)
    assert _objective_codes(view)[:2] == ("target_distance", "wealth_loss")
    for _round in range(20):
        calls.clear()
        result = search.run_round(_ROUND_SECONDS)
        if result.stages[0].status == "finished":
            break
    distance, money = result.stages[:2]
    assert (distance.status, money.status, money.scip_status) == ("finished", "unfinished", "nodelimit"), f"PREMISE: the round closes the first objective and stops on the second: {result.stages[:2]}"
    assert search.open, "the first objective closed, the second did not: the search goes on"

    paused = search.program.model
    (pin,) = [detail for owner, name, detail in calls if owner is paused and name == "pin:target_distance"]

    def pins_of_the_copy() -> dict[str, object]:
        (copy,) = _copies(calls, search)
        return {name: detail for owner, name, detail in calls if owner is copy and name.startswith("pin:")}

    assert pins_of_the_copy()["pin:target_distance"] == pin

    calls.clear()
    following = search.run_round(_ROUND_SECONDS)
    assert _asked(calls, paused) == ["optimize"], "the second objective goes on; the first is not searched again"
    assert following.stages[0] == distance, "the closed stage keeps its report"
    assert following.stages[1].nodes > money.nodes
    assert pins_of_the_copy()["pin:target_distance"] == pin
    assert _solver_key(scenario, view, following) <= _solver_key(scenario, view, result)


def test_resumed_time_limit_adds_to_the_time_spent(monkeypatch: pytest.MonkeyPatch) -> None:
    """SCIP's clock runs from the start of the search, so a round's share goes on top of what the earlier ones spent. The
    paused model says it has worked a thousand seconds: a limit of the round alone would stop it before its first node."""
    scenario, _view = scenario_of(make(**V["5x2"]))
    _view, search, calls = _pausable(monkeypatch, scenario)
    paused = search.program.model
    paused.extra_seconds = 1000.0
    spent = search.run_round(_ROUND_SECONDS).stages[0].solving_seconds
    assert spent > 1000.0, "PREMISE: the clock is the bent one"

    calls.clear()
    search.run_round(_ROUND_SECONDS)
    (limit,) = [detail for owner, name, detail in calls if owner is paused and name == "limits/time"]
    share = _ROUND_SECONDS - solver_module.stage_one_reserve_seconds(_ROUND_SECONDS)
    # A little less than the share, by the moments between the start of the round and this call.
    assert spent + share / 2 < limit <= spent + share, (spent, limit)


def _cut_with_no_plan(*_args: object, **_options: object) -> solver_module._StageObservation:
    """A stage the clock stopped before it found a plan."""
    return solver_module._StageObservation(scip_status="timelimit", has_solution=False, primal=None, dual=None, absolute_gap=None, relative_gap=None, solving_seconds=1.0, nodes=0)


def test_a_round_that_finds_only_a_worse_plan_keeps_the_one_shown(monkeypatch: pytest.MonkeyPatch) -> None:
    """The user has seen a plan: a later round, its search still open, never takes it back for a worse one. Here the second
    round finds only «do nothing»."""
    scenario, _view = scenario_of(make(**V["5x2"]))
    view, search, _calls = _pausable(monkeypatch, scenario)
    shown = search.run_round(_ROUND_SECONDS)
    assert shown.candidate is not None and any(_quanta(shown.candidate).values()), "PREMISE: the plan shown does something"
    real = solver_module._extract_candidate
    idle: list[CandidateActionVector] = []

    def do_nothing(*args: object) -> CandidateActionVector:
        found = real(*args)
        idle.append(replace(found, decisions=tuple(replace(decision, quanta=0) for decision in found.decisions)))
        return idle[-1]

    monkeypatch.setattr(solver_module, "_extract_candidate", do_nothing)
    result = search.run_round(_ROUND_SECONDS)
    assert search.open and idle, "PREMISE: the second round found its plans and stays open"
    assert _solver_key(scenario, view, replace(result, candidate=idle[0])) > _solver_key(scenario, view, shown), "PREMISE: doing nothing is worse"
    assert result.candidate == shown.candidate


def test_a_last_round_cut_in_its_tie_breaks_keeps_the_better_plan_already_shown(monkeypatch: pytest.MonkeyPatch) -> None:
    """The second round closes the score, then the clock leaves nothing to the stages after it. SCIP's own optimum has the
    same score and loses on the tie-breaks to the plan already shown, a whole cascade's: the user keeps the one shown.

    The score closes in 4 or 5 nodes, with SCIP's aggregation separator or without: the limit only stops a lost search."""
    scenario, _view = scenario_of(make(**V["2x2"]))
    view, search, _calls = _pausable(monkeypatch, scenario)
    search.run_round(_ROUND_SECONDS)
    assert search.open, "PREMISE: one node does not close it"
    shown = solve_policy_program(compile_policy_program(scenario, view), time_budget_seconds=_ROUND_SECONDS)
    assert {stage.status for stage in shown.stages} == {"finished"}, "PREMISE: no plan beats the one shown"
    search.show(shown.candidate)

    search.node_limit = 10_000
    monkeypatch.setattr(solver_module, "_run_stage", _cut_with_no_plan)  # the resumed score does not pass here
    own: list[SolverRunResult] = []
    keep = solver_module.PausableSearch._keep_a_better_shown_plan

    def note_and_keep(self: solver_module.PausableSearch) -> None:
        own.append(replace(shown, candidate=self._cascade.best))
        keep(self)

    monkeypatch.setattr(solver_module.PausableSearch, "_keep_a_better_shown_plan", note_and_keep)
    last = search.run_round(_ROUND_SECONDS)
    assert not search.open and [stage.status for stage in last.stages[:2]] == ["finished", "unfinished"], "PREMISE: the score closed, the next stage was cut"
    assert _solver_key(scenario, view, own[0]) > _solver_key(scenario, view, shown), "PREMISE: the round's own plan is worse"
    assert last.candidate == shown.candidate


def test_a_plan_finished_after_a_round_is_the_one_the_next_round_must_beat(monkeypatch: pytest.MonkeyPatch) -> None:
    """Plan §9.16 of release 1.5: the planner may finish a round's plan with its orders held. The next round keeps that plan
    unless its own is at least as good; it never goes back to the one the search found."""
    scenario, _view = scenario_of(make(**V["5x2"]))
    view, search, _calls = _pausable(monkeypatch, scenario)
    first = search.run_round(_ROUND_SECONDS)
    _view, longer, _more = _pausable(monkeypatch, scenario, node_limit=200)
    better = longer.run_round(_ROUND_SECONDS)
    assert _solver_key(scenario, view, better) < _solver_key(scenario, view, first), "PREMISE"
    search.show(better.candidate)
    second = search.run_round(_ROUND_SECONDS)
    assert search.open, "PREMISE: the search is still cut"
    assert _solver_key(scenario, view, second) <= _solver_key(scenario, view, better)


def test_a_resumed_stage_with_no_plan_yet_spends_the_reserve_too(monkeypatch: pytest.MonkeyPatch) -> None:
    """As stage 1 of a single round: stopped by the clock with no plan, it takes the time kept for the stages after it,
    since without a plan they have nothing to do. Both limits count from the seconds already spent."""
    limits: list[float] = []

    class Recorder:
        def setParam(self, _name: str, value: float) -> None:
            limits.append(value)

    nothing = _cut_with_no_plan()
    answers = iter([nothing, replace(nothing, has_solution=True)])
    monkeypatch.setattr(solver_module, "_optimize", lambda _model, _stage: True)
    monkeypatch.setattr(solver_module, "_observe", lambda _model: next(answers))
    observation = solver_module._resume_stage(Recorder(), None, replace(nothing, solving_seconds=100.0), 5.0, 8.0, None, None)
    assert observation.has_solution
    assert limits == [105.0, 108.0]


def test_a_stage_started_at_the_last_moment_never_gets_a_limit_below_zero(monkeypatch: pytest.MonkeyPatch) -> None:
    """The time left is read once a stage, before its pin frees the model: read again after it, it could be below zero, and
    SCIP refuses that limit with an error that would lose the plan in hand."""
    scenario, view = scenario_of(make(**V["5x1"]))
    left = itertools.chain([_ROUND_SECONDS, 0.001], itertools.repeat(-1.0))
    monkeypatch.setattr(solver_module._Clock, "remaining", lambda _clock: next(left))
    result = solve_policy_program(compile_policy_program(scenario, view), time_budget_seconds=_ROUND_SECONDS, seed=3)
    assert result.candidate is not None
    assert result.stages[0].status == "finished"
    assert {stage.scip_status for stage in result.stages[2:]} == {"budget_exhausted"}
