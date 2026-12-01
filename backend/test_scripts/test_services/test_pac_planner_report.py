"""Contract tests for the PAC planner wire projection (Step 3, Stage 5a).

``planner_report.py`` re-expresses an already-exact evaluation as the frozen
wire contract of the ``schemas/pac_allocator/`` package. It computes no economics; its
one piece of arithmetic is the exposure projection, and even there it only
aggregates quantities the solve already decided. These tests lock the
non-obvious properties of that projection — the ones a reader of the code
could plausibly "simplify" away without a failing test to stop them:

* **Exposure closes to exactly one by identity, never by normalisation.** The
  schema validator (``validate_weight_availability``), not the type union, is
  the specification: with a nonzero denominator every weight must be available
  and the dimension must sum to *exactly* 1; with a zero denominator every
  weight must be unavailable carrying ``zero_final_invested``. The
  uncategorised remainder is published as its own row so real categories keep
  their true weight and the gap becomes a named fact rather than an inferred
  absence.
* **Provenance is deduplicated in canonical order, contained by construction,
  and fails closed on an empty union naming the offending assets.**
* **Tie stages are filtered from solver evidence** because the wire objective
  enum cannot express them — a schema consequence, not a choice.
* **``stop_reason`` is determined by the stage statuses** (an ``infeasible``
  first stage is SCIP's verdict, so it ends a ``completed`` search), and
  cross-section action sequences come from a single shared allocator so they
  are globally unique *and* each section stays internally ascending.
* **FX actions are grouped into one conversion per (Broker, source,
  destination)**, in that canonical order whatever order the engine met the
  pairs in, with exact debit and spread sums and the *posted* credit sum. A
  manual conversion takes the next shared sequence, between funding and
  orders; an automatic one carries none and consumes none.
* **A ledger's rounding residual is an exact number, never fixed-decimal
  text.** USD→EUR at the reciprocal of a stored EUR/USD leaves a residual that
  repeats (−47/21700), which fixed-decimal text cannot spell: the projection
  used to raise ``WireNumberTooLargeError`` and turn a sound plan into a
  failure. A repeating residual is an ``exact_ratio``; a terminating one, zero
  included, a ``finite_decimal``.
* **A zero solver observation publishes as ``0``, whatever its float sign.**
  SCIP reports its bounds as floats, and a float zero carries a sign; the
  wire's fixed-decimal text refuses ``-0``, so that spelling would turn a
  valid plan into a result that fails validation (C-75).

The headline gate is a genuine end-to-end assembly: a real
``build_exact_policy_view -> compile -> solve -> replay -> conclude -> project``
run whose output is judged by pydantic and the validators, with an
uncategorised asset deliberately present.

These are pure in-process tests (``isolation="pure"``): no server, no
database, no clock, no sleeps, no network. Exact domain values compare with
``==`` on ``ExactRatio``; SCIP floats are never compared exactly. Candidate
and stage counts are read off the live result objects, never hardcoded.
Fixtures are reused from the sibling suites exactly the way they already share
them, with exposure variants built via ``dataclasses.replace``.
"""

from __future__ import annotations

import random
from dataclasses import replace
from decimal import ROUND_HALF_EVEN, Context, Decimal
from fractions import Fraction

import pytest
from pydantic import ValidationError

from backend.app.schemas.pac_allocator.evidence import OptimalProvenProof, ReportedFloatingSolverEvidence, SolverStageEvidence, SolverStatusWitness
from backend.app.schemas.pac_allocator.exact import ExactRatio as WireExactRatio
from backend.app.schemas.pac_allocator.exact import FiniteDecimal, exact_fraction, validate_weight_availability
from backend.app.schemas.pac_allocator.results import PacPlannerReadyIncumbentResult
from backend.app.schemas.pac_allocator.solutions import DeploymentUnavailable, PacIncumbentSolution
from backend.app.services.pac_allocator import models as pac_models
from backend.app.services.pac_allocator import planner as PL
from backend.app.services.pac_allocator import planner_report as PR
from backend.app.services.pac_allocator import rebalancer_report as RR
from backend.app.services.pac_allocator.compiler import compile_policy_program
from backend.app.services.pac_allocator.evaluation.evaluator import build_exact_policy_view, evaluate_exact_candidate
from backend.app.services.pac_allocator.evaluation.scenario import build_scenario_index, to_valuation
from backend.app.services.pac_allocator.models import CandidateActionVector, CandidateDecision, ExactExposure
from backend.app.services.pac_allocator.proof import OptimalProvenConclusion, conclude_with_solver
from backend.app.services.pac_allocator.solver import solve_policy_program
from backend.test_scripts.test_services import _reb_small_cases as cases
from backend.test_scripts.test_services import test_pac_planner_evaluator as ev
from backend.test_scripts.test_services._pac_fx_decisions import fx_id
from backend.test_scripts.test_services.test_pac_planner_evaluator import (
    ONE,
    PROVENANCE_ID,
    R,
    _asset,
    _broker,
    _capability,
    _cash,
    _fee,
    _fx_rate,
    _order_route,
    _pac_scenario,
    _pac_scenario_with_asset_minimum,
    _scenario,
)
from backend.test_scripts.test_services.test_pac_planner_oracle import _coarse_funding_fx_scenario, _two_asset_pac_scenario

# --------------------------------------------------------------------------
# Helpers — real pipeline, exposure variants via dataclasses.replace
# --------------------------------------------------------------------------


def _exposure(dimension: str, category: str, weight: R, *, label: str | None = None, provenance: str = PROVENANCE_ID) -> ExactExposure:
    return ExactExposure(dimension=dimension, category=category, label=label or category, weight=weight, provenance_id=provenance)


def _with_exposures(asset, *exposures: ExactExposure):
    """Attach exposures to a fixture asset, canonically ordered.

    ``ExactAsset`` requires its exposures tuple to be unique and sorted by
    ``(dimension, category)``, so this sorts rather than trusting call order.
    """
    ordered = tuple(sorted(exposures, key=lambda exposure: (exposure.dimension, exposure.category)))
    return replace(asset, exposures=ordered)


def _scenario_with_asset_exposures(exposures_a: tuple[ExactExposure, ...], exposures_b: tuple[ExactExposure, ...]):
    """Two-asset PAC scenario with per-asset sector exposures replaced.

    Asset ``asset:a`` and ``asset:b`` keep their identity, prices and target
    weights; only their exposure declarations change, which is exactly the
    dimension these tests vary.
    """
    base = _two_asset_pac_scenario()
    asset_a, asset_b = base.assets
    return replace(base, assets=(_with_exposures(asset_a, *exposures_a), _with_exposures(asset_b, *exposures_b)))


def _evaluate(scenario, *, quanta: dict[str, int] | None = None):
    """Replay a candidate through the real evaluator (no solver required).

    Defaults every decision to its ``upper_quanta`` — the maximal buy, which
    is feasible in these small scenarios — so the evaluation carries real
    orders, accounting and costs. ``quanta`` overrides specific decisions
    (used to force the all-zero, zero-denominator candidate).
    """
    view = build_exact_policy_view(scenario, purpose="primary")
    overrides = quanta or {}
    candidate = CandidateActionVector(
        view_id=view.view_id,
        candidate_id="candidate:test",
        decisions=tuple(CandidateDecision(decision_id=decision.decision_id, quanta=overrides.get(decision.decision_id, decision.upper_quanta)) for decision in view.decisions),
    )
    return view, evaluate_exact_candidate(scenario, view, candidate)


def _all_zero_quanta(scenario) -> dict[str, int]:
    view = build_exact_policy_view(scenario, purpose="primary")
    return {decision.decision_id: 0 for decision in view.decisions}


def _solve(scenario):
    """Compile and solve a fresh model — a genuine ``SolverRunResult``.

    A fresh ``compile_policy_program`` per call keeps every solve on its own
    ``Model`` (the PySCIPOpt reuse trap the sibling suites document).
    """
    view = build_exact_policy_view(scenario, purpose="primary")
    result = solve_policy_program(compile_policy_program(scenario, view))
    return view, result


def _dimension_rows(rows, dimension: str):
    return [row for row in rows if row.dimension == dimension]


def _exact_target_total(rows) -> R:
    return sum((PR._exact_of(row.target_weight) for row in rows), R(0))


def _exact_final_total(rows) -> R:
    return sum((PR._exact_of(row.final_weight.value) for row in rows), R(0))


def _assert_dimension_closes(rows, dimension: str, *, check_final: bool) -> None:
    """Assert the closure identity in exact ``ExactRatio`` arithmetic.

    This deliberately re-sums the *emitted* rows rather than trusting the
    production guard: a closure identity that silently passes because it never
    actually evaluates is the exact shape a regression would hide behind, so
    the assertion genuinely adds the projected weights and compares to one.
    """
    dim_rows = _dimension_rows(rows, dimension)
    assert dim_rows, f"expected exposure rows for dimension {dimension!r}"
    assert _exact_target_total(dim_rows) == R(1)
    if check_final:
        assert _exact_final_total(dim_rows) == R(1)


def _assert_schema_accepts_exposure(rows, final_invested: R) -> None:
    """Feed the emitted rows through the real schema validator.

    The validator is the specification, so this calls
    ``validate_weight_availability`` directly (plus the unconditional
    ``target_weight`` closure the exposure projection validator imposes),
    exactly as the wire assembly would — a green here means the projection is
    emittable, not merely internally consistent.
    """
    dimensions: dict[str, list] = {}
    for row in rows:
        dimensions.setdefault(row.dimension, []).append(row)
    total = Fraction(final_invested.numerator, final_invested.denominator)
    for dimension, dim_rows in dimensions.items():
        target_sum = sum((exact_fraction(row.target_weight) for row in dim_rows), Fraction())
        assert target_sum == 1, f"{dimension} targets sum to {target_sum}, not 1"
        validate_weight_availability([row.final_weight for row in dim_rows], total, "zero_final_invested", f"{dimension} final exposure")


def _build_primary_solution(scenario, view, evaluation, *, sequence: PR._SequenceAllocator | None = None) -> PacIncumbentSolution:
    """Assemble every solution projection into the wire ``PacIncumbentSolution``.

    Shares one ``_SequenceAllocator`` across the funding/conversion/order
    builders, called in execution order exactly as ``_build_solution_parts``
    calls them, so the produced sequences obey the schema's cross-section
    uniqueness and per-section ordering rules.
    """
    allocator = sequence or PR._SequenceAllocator()
    funding_actions = PR.build_funding_actions(scenario, evaluation, allocator)
    conversions = PR.build_conversions(scenario, evaluation, allocator)
    order_rows = PR.build_order_rows(scenario, evaluation, allocator)
    return PacIncumbentSolution(
        solution_id="solution:primary",
        solution_kind="primary",
        validation="decimal_verified",
        asset_rows=PR.build_asset_rows(scenario, evaluation),
        cash_rows=PR.build_cash_rows(scenario, evaluation),
        funding_actions=funding_actions,
        conversions=conversions,
        order_rows=order_rows,
        ledger_rows=PR.build_ledger_rows(evaluation),
        rounding_top_ups=[],  # every caller asserts a feasible replay, and a feasible replay has no top-up
        exposure_rows=PR.build_exposure_rows(scenario, evaluation),
        accounting=PR.build_accounting(scenario, evaluation),
        costs=PR.build_costs(scenario, evaluation),
        plan_accounts=PR.build_plan_accounts(scenario, evaluation),
        objectives=PR.build_objective_results(scenario, view, evaluation),
    )


def _referenced_provenance_ids(solution: PacIncumbentSolution) -> set[str]:
    rows = [*solution.funding_actions, *solution.conversions, *solution.order_rows, *solution.exposure_rows]
    return {provenance_id for row in rows for provenance_id in row.provenance_ids}


def _numbered_steps(funding, conversions, orders) -> list[int]:
    """The execution steps in section order: funding, manual conversions, orders.

    An automatic conversion carries no sequence (the Broker converts while the
    orders execute), so it is not a step the user numbers.
    """
    return [*(row.sequence for row in funding), *(row.sequence for row in conversions if row.sequence is not None), *(row.sequence for row in orders)]


def _with_conversion_mode(scenario, broker_id: str, mode: str):
    """The same scenario with one Broker's conversion mode replaced.

    ``ExactBroker.__post_init__`` runs again under ``dataclasses.replace``, so
    the mode is validated exactly as normalisation would validate it.
    """
    assert any(broker.broker_id == broker_id for broker in scenario.brokers), f"no Broker {broker_id!r} to switch"
    return replace(scenario, brokers=tuple(replace(broker, conversion_mode=mode) if broker.broker_id == broker_id else broker for broker in scenario.brokers))


# Concrete exposure scenarios, named for the shape they exercise.
def _coordinator_scenario():
    """Asset A fully Tech, asset B undeclared (the coordinator's case)."""
    return _scenario_with_asset_exposures((_exposure("sector", "tech", R(1)),), ())


def _partial_scenario():
    """Asset A declares 60% Tech and nothing else; asset B undeclared."""
    return _scenario_with_asset_exposures((_exposure("sector", "tech", R(3, 5)),), ())


def _uniform_scenario():
    """Nobody declares anything in any dimension."""
    return _scenario_with_asset_exposures((), ())


def _full_coverage_scenario():
    """Asset A fully Tech, asset B fully Health — the sector is fully covered."""
    return _scenario_with_asset_exposures((_exposure("sector", "tech", R(1)),), (_exposure("sector", "health", R(1)),))


# --------------------------------------------------------------------------
# Exposure — the five shapes, each judged by the schema validator
# --------------------------------------------------------------------------


def test_undeclared_asset_emits_uncategorised_residual_preserving_real_weight() -> None:
    """One asset fully Tech, one undeclared -> Tech keeps its true weight and
    the uncovered part becomes a named uncategorised residual row.

    Asset A is genuinely a real slice of the portfolio, so its Tech weight
    must be *preserved*, not rescaled away to make the numbers add up; the
    dimension closes to exactly one because the algebra says so, with the
    residual carrying asset B's whole contribution. Both the target and final
    vectors close in exact arithmetic, and the schema accepts the result.
    """
    scenario = _coordinator_scenario()
    view, evaluation = _evaluate(scenario)
    rows = PR.build_exposure_rows(scenario, evaluation)

    sector = _dimension_rows(rows, "sector")
    categories = {row.category_id for row in sector}
    assert "tech" in categories
    assert PR.UNCATEGORISED_EXPOSURE_CATEGORY_ID in categories

    _assert_dimension_closes(rows, "sector", check_final=True)

    tech_row = next(row for row in sector if row.category_id == "tech")
    assert PR._exact_of(tech_row.final_weight.value) > R(0), "Tech's real weight was destroyed, not preserved"

    # The residual row carries real, byte-reproducible provenance (asset B's
    # quote is the fact its weight was computed from): non-empty and
    # sorted-unique so the published row is stable across runs.
    residual_row = next(row for row in sector if row.category_id == PR.UNCATEGORISED_EXPOSURE_CATEGORY_ID)
    assert residual_row.provenance_ids
    assert residual_row.provenance_ids == sorted(set(residual_row.provenance_ids))

    _assert_schema_accepts_exposure(rows, evaluation.accounting.final_invested)


def test_partial_declaration_routes_the_undeclared_remainder_to_the_residual() -> None:
    """An asset declaring 60% Tech contributes 40%*w to the residual.

    ``normalize.py`` validates each exposure's range and ``(dimension,
    category)`` uniqueness but never requires a per-asset dimension to close,
    so a 60%-only declaration is real input, not a corner case. The Tech
    target is exactly ``w_A * 3/5`` and the residual is exactly
    ``w_A * 2/5 + w_B`` — asserted as an exact identity on the evaluation's own
    target weights, never on a float.
    """
    scenario = _partial_scenario()
    view, evaluation = _evaluate(scenario)
    rows = PR.build_exposure_rows(scenario, evaluation)

    sector = _dimension_rows(rows, "sector")
    assert {row.category_id for row in sector} == {"tech", PR.UNCATEGORISED_EXPOSURE_CATEGORY_ID}
    _assert_dimension_closes(rows, "sector", check_final=True)

    target_by_asset = {row.asset_id: row.target_weight for row in evaluation.assets}
    tech_row = next(row for row in sector if row.category_id == "tech")
    residual_row = next(row for row in sector if row.category_id == PR.UNCATEGORISED_EXPOSURE_CATEGORY_ID)
    assert PR._exact_of(tech_row.target_weight) == target_by_asset["asset:a"] * R(3, 5)
    assert PR._exact_of(residual_row.target_weight) == target_by_asset["asset:a"] * R(2, 5) + target_by_asset["asset:b"] * R(1)

    _assert_schema_accepts_exposure(rows, evaluation.accounting.final_invested)


def test_uniform_rule_emits_the_residual_alone_when_nobody_declares() -> None:
    """When no asset declares anything in a dimension, the residual is emitted
    *alone at weight one* — the same rule as every other case, with no special
    branch. Suppressing the dimension exactly when the data is at its worst
    (no classification at all) would invert the signal, turning "we know
    nothing" into "there is nothing".
    """
    scenario = _uniform_scenario()
    view, evaluation = _evaluate(scenario)
    rows = PR.build_exposure_rows(scenario, evaluation)

    sector = _dimension_rows(rows, "sector")
    assert len(sector) == 1
    assert sector[0].category_id == PR.UNCATEGORISED_EXPOSURE_CATEGORY_ID
    _assert_dimension_closes(rows, "sector", check_final=True)
    _assert_schema_accepts_exposure(rows, evaluation.accounting.final_invested)


def test_full_coverage_emits_no_residual_row() -> None:
    """When every asset's declarations already close the dimension, no residual
    row is emitted — the remainder is genuinely zero, so publishing an
    uncategorised slice would be noise.
    """
    scenario = _full_coverage_scenario()
    view, evaluation = _evaluate(scenario)
    rows = PR.build_exposure_rows(scenario, evaluation)

    sector = _dimension_rows(rows, "sector")
    assert {row.category_id for row in sector} == {"tech", "health"}
    assert PR.UNCATEGORISED_EXPOSURE_CATEGORY_ID not in {row.category_id for row in sector}
    _assert_dimension_closes(rows, "sector", check_final=True)
    _assert_schema_accepts_exposure(rows, evaluation.accounting.final_invested)


def test_zero_denominator_marks_every_weight_unavailable_yet_targets_still_close() -> None:
    """With nothing invested, *every* final weight is unavailable carrying
    ``zero_final_invested`` — a weight is genuinely undefined, not merely
    unknown, when the denominator is zero. Targets do not depend on the
    denominator, so they still close to exactly one, and the schema accepts
    the zero-invested world.
    """
    scenario = _coordinator_scenario()
    view, evaluation = _evaluate(scenario, quanta=_all_zero_quanta(scenario))
    assert evaluation.accounting.final_invested == R(0)

    rows = PR.build_exposure_rows(scenario, evaluation)
    sector = _dimension_rows(rows, "sector")
    assert sector, "the dimension must still be published when nothing is invested"
    assert all(row.final_weight.kind == "unavailable" for row in sector)
    assert all(row.final_weight.reason == "zero_final_invested" for row in sector)

    # Targets close even though every final weight is unavailable.
    assert _exact_target_total(sector) == R(1)
    _assert_schema_accepts_exposure(rows, evaluation.accounting.final_invested)


def test_exposure_closure_is_an_exact_identity_across_every_emitted_dimension() -> None:
    """The closure identity, asserted directly on the emitted rows for every
    dimension the projection produced.

    Σ_categories (Σ_assets w*e) + Σ_assets w*(1 - Σ_categories e) = Σ_assets w = 1

    holds by algebra, never by rescaling — rescaling is forbidden because it
    would convert a data-quality gap into an invisible one. This test exists
    specifically so that a change which breaks the identity (or a residual
    derivation that no longer accounts for the whole remainder) is caught here
    in exact arithmetic, independently of the production guard.
    """
    scenario = _coordinator_scenario()
    view, evaluation = _evaluate(scenario)
    rows = PR.build_exposure_rows(scenario, evaluation)

    emitted_dimensions = {row.dimension for row in rows}
    assert emitted_dimensions, "the projection emitted no exposure rows at all"
    for dimension in emitted_dimensions:
        _assert_dimension_closes(rows, dimension, check_final=True)


# --------------------------------------------------------------------------
# Provenance — dedup in canonical order, total containment, fail-closed
# --------------------------------------------------------------------------


def test_shared_provenance_records_are_deduplicated_in_canonical_order() -> None:
    """Two assets in one category with distinct provenance records -> the
    category row lists both, sorted; two assets sharing one record -> a single
    id. ``_validate_ready_solution`` enforces per-row uniqueness (several
    assets legitimately share one ``market_data``/``portfolio`` record), and
    sorting additionally makes the row byte-reproducible across runs rather
    than merely valid today.
    """
    distinct = _scenario_with_asset_exposures(
        (_exposure("sector", "tech", R(1), provenance="provenance:mmm"),),
        (_exposure("sector", "tech", R(1), provenance="provenance:aaa"),),
    )
    view, evaluation = _evaluate(distinct)
    tech_row = next(row for row in PR.build_exposure_rows(distinct, evaluation) if row.category_id == "tech")
    assert tech_row.provenance_ids == ["provenance:aaa", "provenance:mmm"]
    assert tech_row.provenance_ids == sorted(set(tech_row.provenance_ids))

    shared = _scenario_with_asset_exposures(
        (_exposure("sector", "tech", R(1), provenance="provenance:shared"),),
        (_exposure("sector", "tech", R(1), provenance="provenance:shared"),),
    )
    view2, evaluation2 = _evaluate(shared)
    shared_row = next(row for row in PR.build_exposure_rows(shared, evaluation2) if row.category_id == "tech")
    assert shared_row.provenance_ids == ["provenance:shared"]


def test_canonical_provenance_ids_sorts_the_union() -> None:
    """The canonicaliser returns a sorted, deduplicated list. Byte-reproducible
    ordering is the property under test: the same set of contributors must
    always yield the same row.
    """
    ids = {"provenance:c", "provenance:a", "provenance:b"}
    assert PR._canonical_provenance_ids(ids, context="unit", asset_ids=("asset:a",)) == ["provenance:a", "provenance:b", "provenance:c"]


def test_empty_provenance_union_fails_closed_naming_the_assets() -> None:
    """An empty provenance union raises ``ExposureProvenanceError`` and names
    the offending assets. ``min_length=1`` on the wire would catch the empty
    list too, but late and opaquely — pointing at a row rather than at the
    assets that produced it. The named exception is the legible diagnosis.
    """
    with pytest.raises(PR.ExposureProvenanceError) as excinfo:
        PR._canonical_provenance_ids(set(), context="sector uncategorised exposure residual", asset_ids=("asset:x", "asset:y"))
    message = str(excinfo.value)
    assert "asset:x" in message
    assert "asset:y" in message


def test_published_provenance_totally_contains_referenced_ids() -> None:
    """Containment is total *by construction*, and this asserts it directly.

    ``build_planner_provenance`` publishes the scenario's whole provenance
    list rather than a used-only subset, so every id any row references is
    necessarily present. That is a structural property, not a coincidence of
    this fixture: it deliberately replaced a conditional failure mode that
    only surfaced on scenarios with uncategorised assets. So this fixture
    keeps an uncategorised asset present and still expects containment to
    hold. A future "optimisation" that filters the published list back down to
    used-only would break this test — which is the point.
    """
    scenario = _coordinator_scenario()  # asset B is uncategorised
    view, evaluation = _evaluate(scenario)
    assert evaluation.feasible
    solution = _build_primary_solution(scenario, view, evaluation)

    published = {record.provenance_id for record in PR.build_planner_provenance(scenario)}
    referenced = _referenced_provenance_ids(solution)
    assert referenced, "the projected rows must reference some provenance"
    assert referenced <= published

    assert any(row.category_id == PR.UNCATEGORISED_EXPOSURE_CATEGORY_ID for row in solution.exposure_rows)


# --------------------------------------------------------------------------
# Solver evidence — tie stages filtered, tie-break published once
# --------------------------------------------------------------------------


def test_tie_stages_are_filtered_from_solver_evidence() -> None:
    """The solver runs one ``tie:<decision_id>`` stage per canonical tie-break
    entry, but the wire ``ObjectiveCode`` enum has no ``tie:*`` member, so
    those stages simply cannot be expressed as evidence. A reader seeing fewer
    evidence rows than the solver ran is *not* looking at data loss — the
    tie-break is published exactly once as ``objectives.tie_break``.

    Counts are read off the live objects: the solver ran strictly more stages
    than the evidence carries, and the evidence carries exactly one row per
    published objective.
    """
    view, result = _solve(_two_asset_pac_scenario())
    evidence = PR.build_solver_evidence(_two_asset_pac_scenario(), view, result)

    assert all(not stage.objective_code.startswith("tie") for stage in evidence.stages)
    objective_codes = {ref.code for ref in view.objectives}
    assert all(stage.objective_code in objective_codes for stage in evidence.stages)
    assert len(evidence.stages) == len(view.objectives)
    assert len(result.stages) > len(evidence.stages), "the solver ran no tie stages, so there is nothing to prove filtered"


def test_tie_break_is_published_exactly_once_in_objective_results() -> None:
    """The canonical tie-break vector lives on ``objectives.tie_break`` (the
    one place it is published), carrying the view's own ordered decision ids —
    not hidden inside the solver evidence stage list.
    """
    scenario = _two_asset_pac_scenario()
    view, evaluation = _evaluate(scenario)
    objectives = PR.build_objective_results(scenario, view, evaluation)

    assert objectives.tie_break.code == "canonical_key"
    assert objectives.tie_break.ordered_keys == list(view.tie_breaks[0].decision_ids)


# --------------------------------------------------------------------------
# stop_reason — determined by stage statuses, not chosen
# --------------------------------------------------------------------------


def test_stop_reason_is_completed_iff_no_stage_is_unfinished() -> None:
    """``_validate_stop_evidence`` requires ``completed`` iff no stage is
    unfinished, so ``build_stop_reason`` is a determined mapping, not a choice.
    A real fully-solved run reports ``completed``; forcing an unfinished stage
    (by doctoring a genuine result's stage status) flips the mapping, and
    *which* limit stopped it is read from the stage that actually stopped —
    never assumed to be the clock.
    """
    view, result = _solve(_two_asset_pac_scenario())
    assert all(stage.status == "finished" for stage in result.stages)
    assert PR.build_stop_reason(result) == "completed"

    node_limited = replace(result, stages=(replace(result.stages[0], status="unfinished", scip_status="nodelimit"), *result.stages[1:]))
    assert PR.build_stop_reason(node_limited) == "node_limit"

    time_limited = replace(result, stages=(replace(result.stages[0], status="unfinished", scip_status="timelimit"), *result.stages[1:]))
    assert PR.build_stop_reason(time_limited) == "time_limit"


def test_infeasible_first_stage_is_a_verdict_that_completes_the_search() -> None:
    """When SCIP closes the first, global stage ``infeasible`` (D-X1), that is
    a verdict, not an interruption. ``build_stop_reason`` must call the run
    ``completed``: ``_validate_stop_evidence`` keys ``completed`` on the
    absence of *unfinished* stages, and ``infeasible`` is not one. And
    ``build_solver_evidence`` must carry that single stage with none of the four
    observations filled in, because SCIP reported none.

    This is a real run, not a doctored one: the route cap (3 units, EUR30) is
    below the Asset's minimum (EUR50) while EUR100 of cash makes the minimum itself plausible, so no candidate can
    exist and the planner could publish this state.
    """
    scenario = _pac_scenario_with_asset_minimum(R(50), route_cap=R(3))
    view, result = _solve(scenario)
    assert result.outcome == "reported_infeasible"

    assert PR.build_stop_reason(result) == "completed"

    evidence = PR.build_solver_evidence(scenario, view, result)
    assert evidence.kind == "reported_floating"
    (stage,) = evidence.stages
    first = min(view.objectives, key=lambda ref: ref.ordinal)
    assert (stage.objective_code, stage.ordinal, stage.scope, stage.status) == (first.code, 1, "global", "infeasible")
    assert (stage.primal, stage.dual, stage.absolute_gap, stage.relative_gap) == (None, None, None, None)


# --------------------------------------------------------------------------
# Cross-section sequence allocation — two properties at once
# --------------------------------------------------------------------------


@pytest.mark.parametrize("mode", ["manual", "automatic"])
def test_cross_section_sequences_are_globally_unique_and_densely_shared(mode: str) -> None:
    """A single shared ``_SequenceAllocator`` across the funding/conversion/order
    sections yields globally-unique sequences that are dense from one, in
    execution order: funding, then manual conversions, then orders.

    Density is what distinguishes the shared allocator from per-section
    counters: those would each start at one and collide on row one, producing
    ``[1, 1, 1]``; the shared allocator produces a contiguous ``[1, 2, ..., n]``.
    The coarse funding+FX+buy scenario exercises every section at once. With
    its FX Broker in manual mode the conversion is a numbered step between
    funding and orders; in automatic mode the Broker converts while the orders
    execute, so the conversion carries no sequence, consumes none, and the
    orders follow funding directly.
    """
    scenario = _with_conversion_mode(_coarse_funding_fx_scenario(), "broker:destination", mode)
    view, evaluation = _evaluate(scenario)
    allocator = PR._SequenceAllocator()
    funding = PR.build_funding_actions(scenario, evaluation, allocator)
    conversions = PR.build_conversions(scenario, evaluation, allocator)
    orders = PR.build_order_rows(scenario, evaluation, allocator)

    # Every section is genuinely populated, so the cross-section rule has
    # something to prove.
    assert funding and conversions and orders
    assert {conversion.mode for conversion in conversions} == {mode}
    if mode == "automatic":
        assert all(conversion.sequence is None for conversion in conversions)

    sequences = _numbered_steps(funding, conversions, orders)
    assert len(sequences) == len(set(sequences)), "sequences collide across sections"
    assert sequences == list(range(1, len(sequences) + 1)), "sequences are not the dense, execution-ordered range a shared allocator produces"


def test_each_action_section_is_internally_ascending() -> None:
    """Each section stays internally sequence-ordered. Proven on a section with
    more than one row (the two-asset scenario's two BUY orders) so the
    ordering is a real assertion, not vacuously true — a later change that
    renumbers per section would break exactly this while leaving global
    uniqueness intact.
    """
    scenario = _two_asset_pac_scenario()
    view, evaluation = _evaluate(scenario)
    allocator = PR._SequenceAllocator()
    funding = PR.build_funding_actions(scenario, evaluation, allocator)
    conversions = PR.build_conversions(scenario, evaluation, allocator)
    orders = PR.build_order_rows(scenario, evaluation, allocator)

    assert len(orders) >= 2, "need a multi-row section for a non-vacuous ordering check"
    for section in (funding, [row for row in conversions if row.sequence is not None], orders):
        section_sequences = [row.sequence for row in section]
        assert section_sequences == sorted(section_sequences)


# --------------------------------------------------------------------------
# Conversions — the engine's FX decisions, one row per Broker and ordered currency pair
# --------------------------------------------------------------------------

_ALPHA_BROKER_ID = "broker:alpha"
_BETA_BROKER_ID = "broker:beta"
_SECOND_ALPHA_USD_PROVENANCE_ID = "provenance:route:c:alpha"
# EUR debited per FX decision, one per (Broker, destination currency) since A2, in whole EUR (the scenario's EUR quantum
# is one). Alpha's USD decision serves its two USD routes, b and c.
_MULTI_CONVERSION_FX_DEBITS = {(_BETA_BROKER_ID, "USD"): 4, (_ALPHA_BROKER_ID, "USD"): 8, (_ALPHA_BROKER_ID, "GBP"): 5}


def _multi_conversion_scenario(*, alpha_mode: str = "manual", beta_mode: str = "manual"):
    """Three EUR-funded FX decisions, one per conversion (A2: one decision per Broker and pair).

    Broker alpha converts EUR into USD for two BUY routes (assets a and b), one decision for both, and
    into GBP for a third (asset c); Broker beta converts EUR into USD on its
    own route for asset a. Route IDs sort beta's route first; the engine's FX
    evaluations come in canonical (Broker, source, destination) order all the
    same. A whole-unit quantum makes a posted credit visibly differ from the
    exact one where it is not whole. The second alpha USD route cites its own
    (published) provenance record: under contract 1.0.0 the action names the
    representative route (the first in id order, b), so its provenance is b's.
    """
    capability = _capability("capability:whole")
    usd_fee = _fee("fee:buy:usd", capability.capability_id, "buy", currency="USD")
    gbp_fee = _fee("fee:buy:gbp", capability.capability_id, "buy", currency="GBP")
    alpha = _broker(_ALPHA_BROKER_ID, (capability,), (usd_fee, gbp_fee), conversion_mode=alpha_mode)
    beta = _broker(_BETA_BROKER_ID, (capability,), (usd_fee,), conversion_mode=beta_mode)

    def buy(route_id: str, broker_id: str, asset_id: str, fee_id: str):
        return _order_route(route_id, broker_id=broker_id, asset_id=asset_id, capability=capability, fee_id=fee_id, side="buy")

    base = _scenario(
        "scenario:multi-conversion",
        product="pac",
        policy="proportional",
        assets=(
            _asset("asset:a", price=R(5), currency="USD"),
            _asset("asset:b", price=R(10), currency="USD"),
            _asset("asset:c", price=R(4), currency="GBP"),
        ),
        brokers=(alpha, beta),
        existing_cash=(_cash("cash:alpha", _ALPHA_BROKER_ID, R(20)), _cash("cash:beta", _BETA_BROKER_ID, R(20))),
        order_routes=(
            buy("route:a:beta", _BETA_BROKER_ID, "asset:a", usd_fee.fee_schedule_id),
            buy("route:b:alpha", _ALPHA_BROKER_ID, "asset:a", usd_fee.fee_schedule_id),
            replace(buy("route:c:alpha", _ALPHA_BROKER_ID, "asset:b", usd_fee.fee_schedule_id), provenance_id=_SECOND_ALPHA_USD_PROVENANCE_ID),
            buy("route:d:alpha", _ALPHA_BROKER_ID, "asset:c", gbp_fee.fee_schedule_id),
        ),
        fx_rates=(_fx_rate("EUR", "USD", R(5, 4)), _fx_rate("EUR", "GBP", R(4, 5))),
        fx_spread_rate=R(1, 10),
        currency_quantums=(("EUR", ONE), ("GBP", ONE), ("USD", ONE)),
    )
    second_record = replace(base.provenance[0], provenance_id=_SECOND_ALPHA_USD_PROVENANCE_ID, label="second alpha USD route")
    return replace(base, provenance=tuple(sorted((*base.provenance, second_record), key=lambda record: record.provenance_id)))


def _evaluate_multi_conversion(scenario):
    """Replay the candidate that debits only FX: every other decision is zero.

    The report builders read ``evaluation.fx`` whatever the candidate's
    feasibility, so no BUY is needed to exercise them; the guard proves every
    FX decision exists in the view and carried its quanta, so an override
    silently ignored by ``_evaluate`` cannot pass for a projection.
    """
    fx_quanta = {fx_id(scenario, source="EUR", destination=destination, broker_id=broker_id): debit for (broker_id, destination), debit in _MULTI_CONVERSION_FX_DEBITS.items()}
    view, evaluation = _evaluate(scenario, quanta={**_all_zero_quanta(scenario), **fx_quanta})
    assert evaluation.candidate_valid
    assert {((exact.broker_id, exact.destination_currency), exact.quanta) for exact in evaluation.fx} == set(_MULTI_CONVERSION_FX_DEBITS.items())
    return evaluation


def _amount(money) -> R:
    """A wire fixed-decimal amount read back as an exact ratio."""
    return R.from_decimal(Decimal(str(money.amount)))


def test_each_conversion_is_one_engine_decision() -> None:
    """One conversion per (Broker, source, destination), in that canonical order, each the engine's own FX decision.

    A conversion's debit is the exact amount converted, its credit the *posted* credit the ledger reconciles against, its spread
    the exact cost. Alpha's USD decision serves two routes and converts 8 EUR at once: an exact 9 USD that posts 9, where two
    halves would have posted 4 + 4 (each 4.5 floored, a credit is rounded against the plan). Beta's 4.5 USD credit posts 4 and
    alpha's 3.6 GBP posts 3. Rates are the pair's, and the provenance is the Broker's.
    """
    scenario = _multi_conversion_scenario()
    evaluation = _evaluate_multi_conversion(scenario)

    conversions = PR.build_conversions(scenario, evaluation, PR._SequenceAllocator())

    canonical_pairs = [(_ALPHA_BROKER_ID, "EUR", "GBP"), (_ALPHA_BROKER_ID, "EUR", "USD"), (_BETA_BROKER_ID, "EUR", "USD")]
    engine_pairs = [(exact.broker_id, exact.source_currency, exact.destination_currency) for exact in evaluation.fx]
    assert engine_pairs == canonical_pairs, "the engine's FX evaluations are one per pair, in canonical order"
    assert len(conversions) == len(evaluation.fx)
    assert [(row.broker_id, row.source_debit.currency, row.destination_credit.currency) for row in conversions] == canonical_pairs
    assert [row.conversion_id for row in conversions] == [f"conversion:{broker}:{source}:{destination}" for broker, source, destination in canonical_pairs]

    expected = {
        # conversion_id: (debit EUR, posted credit, spread EUR)
        "conversion:broker:alpha:EUR:GBP": (R(5), R(3), R(1, 2)),
        "conversion:broker:alpha:EUR:USD": (R(8), R(9), R(4, 5)),
        "conversion:broker:beta:EUR:USD": (R(4), R(4), R(2, 5)),
    }
    by_id = {row.conversion_id: row for row in conversions}
    for exact in evaluation.fx:
        row = by_id[f"conversion:{exact.broker_id}:{exact.source_currency}:{exact.destination_currency}"]
        debit, credit, spread = expected[row.conversion_id]
        assert (_amount(row.source_debit), _amount(row.destination_credit)) == (debit, credit) == (exact.source_debit, exact.posted_destination_credit)
        assert (PR._exact_of(row.spread_loss.value), row.spread_loss.currency) == (spread, scenario.valuation_currency)
        assert PR._exact_of(row.spot_rate.value) == exact.approved_rate and PR._exact_of(row.effective_rate.value) == exact.effective_rate
        assert (row.spot_rate.source_currency, row.spot_rate.destination_currency) == (row.source_debit.currency, row.destination_credit.currency)
        assert row.provenance_ids == [next(broker.provenance_id for broker in scenario.brokers if broker.broker_id == exact.broker_id)]
    alpha_usd = next(exact for exact in evaluation.fx if (exact.broker_id, exact.destination_currency) == (_ALPHA_BROKER_ID, "USD"))
    assert (alpha_usd.exact_destination_credit, alpha_usd.posted_destination_credit) == (R(9), R(9))


@pytest.mark.parametrize(
    ("alpha_mode", "beta_mode", "expected_sequences", "next_free"),
    [
        pytest.param("manual", "manual", [3, 4, 5], 6, id="all-manual"),
        pytest.param("automatic", "manual", [None, None, 3], 4, id="alpha-automatic"),
        pytest.param("manual", "automatic", [3, 4, None], 5, id="beta-automatic"),
        pytest.param("automatic", "automatic", [None, None, None], 3, id="all-automatic"),
    ],
)
def test_manual_conversions_take_the_next_step_and_automatic_ones_none(alpha_mode: str, beta_mode: str, expected_sequences: list[int | None], next_free: int) -> None:
    """A manual conversion is a step the user takes, so it draws the next
    sequence from the shared allocator; an automatic one happens inside the
    orders, carries none and consumes none. The allocator is primed as if two
    funding actions had been numbered already, and the canonical order is
    (alpha GBP, alpha USD, beta USD).

    The mode is presentation only: every figure of a conversion is the same
    whichever mode its Broker declares.
    """
    scenario = _multi_conversion_scenario(alpha_mode=alpha_mode, beta_mode=beta_mode)
    evaluation = _evaluate_multi_conversion(scenario)
    allocator = PR._SequenceAllocator()
    assert [allocator.next(), allocator.next()] == [1, 2]

    conversions = PR.build_conversions(scenario, evaluation, allocator)

    mode_by_broker = {_ALPHA_BROKER_ID: alpha_mode, _BETA_BROKER_ID: beta_mode}
    assert [row.mode for row in conversions] == [mode_by_broker[row.broker_id] for row in conversions]
    assert [row.sequence for row in conversions] == expected_sequences
    assert allocator.next() == next_free

    manual_scenario = _multi_conversion_scenario()
    manual_evaluation = _evaluate_multi_conversion(manual_scenario)
    manual = PR.build_conversions(manual_scenario, manual_evaluation, PR._SequenceAllocator())
    presentation = {"mode", "sequence"}
    assert [row.model_dump(mode="json", exclude=presentation) for row in conversions] == [row.model_dump(mode="json", exclude=presentation) for row in manual]


# --------------------------------------------------------------------------
# Rounding top-ups — a pure projection of what the classifier decided
# --------------------------------------------------------------------------


def test_rounding_top_ups_are_projected_not_recomputed() -> None:
    """``build_rounding_top_ups`` only re-expresses the classifier's dataclasses.

    The amount goes out as fixed-decimal text in the pool's own currency; the
    valuation, already computed by the classifier, as money in the scenario's
    valuation currency: ``finite_decimal`` when it terminates (EUR 1/100),
    ``exact_ratio`` when it does not (USD 0.01 valued at EUR 1/120). The input
    order is deliberately not the canonical (broker, currency) one, so "order
    preserved" is a real assertion: a projection never re-sorts.
    """
    scenario = _pac_scenario()
    assert scenario.valuation_currency == "EUR"
    top_ups = (
        pac_models.ExactRoundingTopUp(broker_id="broker:b", currency="USD", amount=R(1, 100), rounded_postings=2, valuation_amount=R(1, 120)),
        pac_models.ExactRoundingTopUp(broker_id="broker:a", currency="EUR", amount=R(1, 100), rounded_postings=1, valuation_amount=R(1, 100)),
    )

    rows = PR.build_rounding_top_ups(scenario, top_ups)

    assert [(row.broker_id, row.currency, row.rounded_postings) for row in rows] == [("broker:b", "USD", 2), ("broker:a", "EUR", 1)]
    assert [Decimal(row.amount) for row in rows] == [Decimal("0.01"), Decimal("0.01")]
    assert [row.model_dump(mode="json")["amount"] for row in rows] == ["0.01", "0.01"]
    usd, eur = rows
    assert (eur.valuation_amount.currency, eur.valuation_amount.value.kind) == ("EUR", "finite_decimal")
    assert exact_fraction(eur.valuation_amount.value) == Fraction(1, 100)
    assert (usd.valuation_amount.currency, usd.valuation_amount.value.kind) == ("EUR", "exact_ratio")
    assert exact_fraction(usd.valuation_amount.value) == Fraction(1, 120)


# --------------------------------------------------------------------------
# Ledger rounding residual — an exact number, whatever its expansion
# (FX conversion fix)
# --------------------------------------------------------------------------


def _published_rounding_delta(value: R):
    """Publish a real evaluation whose one ledger carries the raw residual ``value``.

    The evaluation is genuine (a single ``broker:a``/EUR ledger) and only its
    residual is replaced, so the projection is the one variable. The published
    row is found by its (Broker, currency) key, never by position.
    """
    _, evaluation = _evaluate(_two_asset_pac_scenario())
    target = evaluation.ledgers[0]
    patched = replace(evaluation, ledgers=(replace(target, raw_rounding_delta=value), *evaluation.ledgers[1:]))
    (row,) = [row for row in PR.build_ledger_rows(patched) if (row.broker_id, row.currency) == (target.broker_id, target.currency)]
    return row.rounding_delta


def test_ledger_rounding_delta_that_does_not_terminate_is_published_as_an_exact_ratio() -> None:
    """A repeating residual is an ``exact_ratio``, not ``WireNumberTooLargeError``.

    −47/21700 is the residual of 97.75 USD credited as 90.09 EUR at the
    reciprocal of 1.085, and no decimal of any length spells it. The ratio
    keeps the exact value. Its display digits are a non-authoritative
    projection and deliberately not pinned here.
    """
    published = _published_rounding_delta(R(-47, 21700))

    assert isinstance(published, WireExactRatio), type(published).__name__
    assert published.display_authority == "non_authoritative"
    assert exact_fraction(published) == Fraction(-47, 21700)


@pytest.mark.parametrize(
    ("residual", "text"),
    (
        pytest.param(R(-21, 10000), "-0.0021", id="terminating"),
        pytest.param(R(0), "0", id="zero"),
    ),
)
def test_ledger_rounding_delta_that_terminates_is_a_finite_decimal_not_bare_text(residual: R, text: str) -> None:
    """A terminating residual, zero included, is the ``finite_decimal`` branch of the same exact number.

    The field has one type: a reader dispatches on ``kind`` and never has to
    guess whether it received text or an object.
    """
    assert _published_rounding_delta(residual) == FiniteDecimal(kind="finite_decimal", value=text)


# --------------------------------------------------------------------------
# Full end-to-end assembly — the real gate
# --------------------------------------------------------------------------


def test_full_ready_incumbent_result_validates_end_to_end_with_uncategorised_asset() -> None:
    """Build a genuine ``PacPlannerReadyIncumbentResult`` from a real solve and
    let pydantic and the validators judge it.

    The fixture deliberately includes an uncategorised asset (asset B), so the
    exposure residual and its provenance must survive all the way into the
    published result. The candidate is asserted feasible on replay *before*
    anything is assembled — a projection built from an infeasible replay would
    be meaningless. The proof is derived exactly as the product derives it —
    SCIP's own statuses, read by ``conclude_with_solver`` for the candidate
    SCIP returned — and wired as a ``solver_status`` proof, so the validators
    check its witness against the real solver evidence and the published
    objectives. The end-to-end assertions (containment, residual present, tie
    filter, sequence uniqueness, closed accounting identity) all read their
    counts off the live objects.
    """
    base = _two_asset_pac_scenario()
    asset_a, asset_b = base.assets
    scenario = replace(
        base,
        assets=(_with_exposures(asset_a, _exposure("sector", "tech", R(1), label="Tech")), _with_exposures(asset_b)),
    )

    view = build_exact_policy_view(scenario, purpose="primary")
    result = solve_policy_program(compile_policy_program(scenario, view))
    assert result.outcome == "incumbent"
    evaluation = evaluate_exact_candidate(scenario, view, result.candidate)
    assert evaluation.feasible is True

    solution = _build_primary_solution(scenario, view, evaluation)

    # Containment asserted on the builder outputs before pydantic also enforces
    # it, so a regression in the published provenance list surfaces here.
    published = {record.provenance_id for record in PR.build_planner_provenance(scenario)}
    referenced = _referenced_provenance_ids(solution)
    assert referenced <= published, f"referenced provenance not published: {referenced - published}"

    # SCIP closed every stage optimal on the candidate it returned: the view's
    # objectives, in cascade order, are what that proof is about.
    objective_codes = [ref.code for ref in sorted(view.objectives, key=lambda ref: ref.ordinal)]
    conclusion = conclude_with_solver(result, objective_codes=objective_codes, published=result.candidate)
    assert isinstance(conclusion, OptimalProvenConclusion)
    proof = OptimalProvenProof(
        kind="optimal_proven",
        proof_source="solver_status",
        witness=SolverStatusWitness(kind="solver_status", objective_codes=list(conclusion.witness.objective_codes)),
        tie_break_closed=True,
    )

    full = PacPlannerReadyIncumbentResult(
        operation="plan",
        availability="ready",
        result_state="ready_incumbent",
        outcome="incumbent_found",
        snapshot=PR.build_result_snapshot(scenario, view),
        catalogs=PR.build_planner_catalogs(scenario),
        provenance=PR.build_planner_provenance(scenario),
        scenario_basis=PR.build_scenario_basis(scenario, evaluation),
        stop_reason=PR.build_stop_reason(result),
        solver_evidence=PR.build_solver_evidence(scenario, view, result),
        issues=[],
        proof=proof,
        primary_solution=solution,
        deployment=DeploymentUnavailable(kind="unavailable", reason_code="allocation.deployment_omitted"),
    )

    # The uncategorised residual survived into the published solution.
    assert any(row.category_id == PR.UNCATEGORISED_EXPOSURE_CATEGORY_ID for row in full.primary_solution.exposure_rows)

    # Tie stages filtered; counts read off the live objects.
    assert len(full.solver_evidence.stages) == len(view.objectives)
    assert all(not stage.objective_code.startswith("tie") for stage in full.solver_evidence.stages)
    assert len(result.stages) > len(full.solver_evidence.stages)

    # Sequences globally unique across the numbered action sections.
    published_solution = full.primary_solution
    sequences = _numbered_steps(published_solution.funding_actions, published_solution.conversions, published_solution.order_rows)
    assert len(sequences) == len(set(sequences))

    # The accounting identity closes exactly.
    assert exact_fraction(full.primary_solution.accounting.identity_delta.value) == Fraction(0)


# --------------------------------------------------------------------------
# Solver robustness — an unfinished tie-break stays visible in the evidence,
# and the stop cause is read from the first stage that decided it.
# Solver robustness slice, 2026-10.
# --------------------------------------------------------------------------


def _two_asset_full_run():
    """A genuine ``two_asset_pac`` run on a 30 s budget, every stage finished."""
    scenario = _two_asset_pac_scenario()
    view = build_exact_policy_view(scenario, purpose="primary")
    result = solve_policy_program(compile_policy_program(scenario, view), time_budget_seconds=30.0)
    assert all(stage.status == "finished" for stage in result.stages), f"PREMISE: every stage finished, got {[(stage.stage, stage.status, stage.scip_status) for stage in result.stages]}"
    return scenario, view, result


def test_an_unfinished_tie_stage_marks_the_last_objective_row_unfinished() -> None:
    """Tie stages have no evidence row (the wire ``ObjectiveCode`` has no
    ``tie:*``), so a limit hit inside the tie-breaks would vanish from the
    evidence while the stop reason names it. The named row with the highest
    ordinal carries it: its status becomes ``unfinished``, every observation it
    holds stays as SCIP reported it, and no other row changes.
    """
    scenario, view, result = _two_asset_full_run()
    last = result.stages[-1]
    assert last.stage.startswith("tie:"), f"PREMISE: the last stage is a tie, got {last.stage}"
    cut = replace(last, status="unfinished", scip_status="budget_exhausted", primal=None, dual=None, absolute_gap=None, relative_gap=None, solving_seconds=0.0, nodes=0)
    doctored = replace(result, stages=(*result.stages[:-1], cut), finished_stage_count=result.finished_stage_count - 1)

    original_rows = list(PR.build_solver_evidence(scenario, view, result).stages)
    doctored_rows = list(PR.build_solver_evidence(scenario, view, doctored).stages)
    assert len(doctored_rows) == len(original_rows)
    top = max(range(len(original_rows)), key=lambda index: original_rows[index].ordinal)
    assert doctored_rows[top].status == "unfinished", doctored_rows[top]
    assert doctored_rows[top].model_copy(update={"status": original_rows[top].status}) == original_rows[top]
    assert doctored_rows[:top] + doctored_rows[top + 1 :] == original_rows[:top] + original_rows[top + 1 :]
    assert PR.build_stop_reason(doctored) == "time_limit"


@pytest.mark.parametrize(
    ("scip_statuses", "expected"),
    [
        pytest.param((None,) * 7, "completed", id="C1-all-finished"),
        pytest.param(("nodelimit", *("optimal",) * 6), "node_limit", id="C2-node-limit-on-stage-one"),
        pytest.param(("timelimit", "optimal", "nodelimit", *("optimal",) * 4), "time_limit", id="C3-clock-before-a-later-node-limit"),
        pytest.param(("timelimit", "optimal", "nodelimit", *("not_reached",) * 4), "time_limit", id="C4-clock-before-node-limit-and-not-reached"),
        pytest.param((None, "optimal", "nodelimit", *("optimal",) * 4), "node_limit", id="C5-node-limit-in-the-tail"),
        pytest.param((*(None,) * 6, "budget_exhausted"), "time_limit", id="C6-budget-gone-in-the-last-tie"),
        pytest.param((None, "infeasible", *("not_reached",) * 5), "time_limit", id="C7-empty-face"),
        pytest.param((None, *("optimal",) * 6), "time_limit", id="C8-no-deciding-stage"),
    ],
)
def test_stop_reason_is_read_from_the_first_deciding_stage(scip_statuses: tuple[str | None, ...], expected: str) -> None:
    """The stop is ``completed`` iff no stage is unfinished. Otherwise the
    first unfinished stage, ties included, that SCIP did not close
    ``optimal`` decided it: ``node_limit`` if it stopped on ``nodelimit``,
    else ``time_limit``; with no such stage, ``time_limit``.

    A node limit met by a later stage, after stage 1 already ran out of time,
    is not the cause: the clock is. Each case doctors one genuine
    7-stage run; ``None`` leaves a stage finished.
    """
    _scenario, _view, result = _two_asset_full_run()
    assert len(result.stages) == 7, f"PREMISE: two_asset_pac runs 5 named stages and 2 ties, got {len(result.stages)}"
    stages = tuple(stage if status is None else replace(stage, status="unfinished", scip_status=status) for stage, status in zip(result.stages, scip_statuses, strict=True))
    doctored = replace(result, stages=stages, finished_stage_count=sum(stage.status == "finished" for stage in stages))

    assert PR.build_stop_reason(doctored) == expected


# --------------------------------------------------------------------------
# Solver robustness — the published absolute gap is the exact difference of
# the published bounds, so the schema's exact check holds by construction.
# Solver robustness slice, 2026-10.
# --------------------------------------------------------------------------

_GAP_SWEEP_SEED = 20261006
_GAP_SWEEP_SIZE = 1000


def _last_named_stage(view, result):
    """The named stage with the highest ordinal: the last row the evidence publishes.

    Named means its code is one of the view's objectives, the very filter
    ``build_solver_evidence`` applies; a tie-break stage never qualifies.
    """
    named = {ref.code for ref in view.objectives}
    return max((stage for stage in result.stages if stage.objective_code in named), key=lambda stage: stage.ordinal)


def _clock_cut_last_named_stage(view, result, *, primal: float | None, dual: float | None):
    """``result`` as if the clock had stopped its last named stage on ``primal`` and ``dual``.

    The gaps are read the way the solver reads them off SCIP: the absolute one
    is the float ``abs(primal - dual)``, the relative one a nonnegative float,
    and both are absent unless both bounds are present. Earlier stages stay as
    SCIP finished them; every later one, the tie-breaks, is cut short as a
    budget spent in the tail leaves it, so finished stages still precede
    unfinished ones across the whole cascade.
    """
    target = _last_named_stage(view, result)
    absolute_gap = relative_gap = None
    if primal is not None and dual is not None:
        absolute_gap = abs(primal - dual)
        relative_gap = absolute_gap / max(abs(primal), abs(dual), 1.0)
    cut = {"status": "unfinished", "scip_status": "timelimit", "primal": primal, "dual": dual, "absolute_gap": absolute_gap, "relative_gap": relative_gap}
    spent = {"status": "unfinished", "scip_status": "budget_exhausted", "primal": None, "dual": None, "absolute_gap": None, "relative_gap": None, "solving_seconds": 0.0, "nodes": 0}
    stages = tuple(stage if stage.ordinal < target.ordinal else replace(stage, **(cut if stage.ordinal == target.ordinal else spent)) for stage in result.stages)
    return replace(result, stages=stages, finished_stage_count=sum(stage.status == "finished" for stage in stages))


def _evidence_row(evidence, stage):
    """The evidence row of ``stage``, found by code and ordinal, never by position."""
    row = next((candidate for candidate in evidence.stages if (candidate.objective_code, candidate.ordinal) == (stage.objective_code, stage.ordinal)), None)
    assert row is not None, f"no evidence row for {stage.stage} (ordinal {stage.ordinal})"
    return row


def _fixed_point_text(value: float) -> str:
    """The text a float bound publishes as, rebuilt without ``planner_report``.

    Its shortest repr in positional notation, trailing zeros and a bare
    trailing dot dropped, so a premise built on it does not lean on the code
    under test.
    """
    text = format(Decimal(str(value)), "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text or "0"


def _gap_sweep_pairs() -> list[tuple[float, float]]:
    """Deterministic ``(primal, dual)`` bounds of a minimisation stage, ``0 <= dual <= primal``.

    ``dual`` spans about 1e-9 to 1e6 and ``primal - dual`` about 1e-12 to 1e3,
    log-uniformly; every tenth pair has ``primal == dual`` and every fiftieth
    a zero dual. Every published text stays far below the schema's
    96-character limit.
    """
    rng = random.Random(_GAP_SWEEP_SEED)
    pairs = []
    for index in range(_GAP_SWEEP_SIZE):
        dual = 0.0 if index % 50 == 25 else 10 ** rng.uniform(-9, 6)
        delta = 0.0 if index % 10 == 0 else 10 ** rng.uniform(-12, 3)
        pairs.append((dual + delta, dual))
    return pairs


@pytest.mark.parametrize(
    ("primal", "dual", "primal_text", "dual_text", "gap_text"),
    [
        pytest.param(7.965, 7.770482487229448, "7.965", "7.770482487229448", "0.194517512770552", id="explicit-cost-pair"),
        pytest.param(18.000000000026, 11.817996292140588, "18.000000000026", "11.817996292140588", "6.182003707885412", id="route-priority-pair"),
    ],
)
def test_published_absolute_gap_is_the_exact_difference_of_the_published_bounds(primal: float, dual: float, primal_text: str, dual_text: str, gap_text: str) -> None:
    """The evidence publishes each bound as its shortest float text and the
    absolute gap as the exact difference of those two texts, so the schema's
    exact check ``absolute_gap >= |primal - dual|`` holds by construction.

    The float ``abs(primal - dual)`` is not that number: its own shortest
    text can fall about 1e-15 short of the difference of the texts, and the
    schema then rejects the whole evidence. Both pairs were observed on real
    SCIP runs of the PAC grids, on the stages their ids name; here each sits
    on the last named stage, stopped by the clock.
    """
    exact = abs(Fraction(Decimal(primal_text)) - Fraction(Decimal(dual_text)))
    assert (str(primal), str(dual), Fraction(Decimal(gap_text))) == (primal_text, dual_text, exact), "PREMISE: the bounds print as the real run published them, and the expected gap is their exact difference"
    assert Fraction(Decimal(str(abs(primal - dual)))) < exact, f"PREMISE: the float gap {abs(primal - dual)!r} prints below the exact difference {gap_text}"
    scenario, view, result = _two_asset_full_run()
    target = _last_named_stage(view, result)

    evidence = PR.build_solver_evidence(scenario, view, _clock_cut_last_named_stage(view, result, primal=primal, dual=dual))

    row = _evidence_row(evidence, target)
    assert (row.status, row.primal, row.dual, row.absolute_gap) == ("unfinished", primal_text, dual_text, gap_text)
    assert Fraction(Decimal(row.absolute_gap)) == abs(Fraction(Decimal(row.primal)) - Fraction(Decimal(row.dual)))


def test_published_absolute_gap_keeps_every_digit_of_a_long_difference() -> None:
    """The published absolute gap keeps every digit of the difference of the
    published bounds, however many it takes: a bound near 18 against a
    17-digit float near 1.2e-12 differ by a number of 30 significant digits.

    It guards the precision of that subtraction: a fix that subtracts the two
    texts in the default 28-digit Decimal context would still publish a
    rounded, too-small gap here.
    """
    primal, dual = 18.000000000026, 1.2345678901234567e-12
    primal_text, dual_text, gap_text = "18.000000000026", "0.0000000000012345678901234567", "18.0000000000247654321098765433"
    published = (_fixed_point_text(primal), _fixed_point_text(dual))
    assert published == (primal_text, dual_text), f"PREMISE: the bounds publish as {primal_text} and {dual_text}, got {published}"
    assert Fraction(Decimal(gap_text)) == abs(Fraction(Decimal(primal_text)) - Fraction(Decimal(dual_text))), "PREMISE: the expected gap is the exact difference of the published bounds"
    rounded = Context(prec=28, rounding=ROUND_HALF_EVEN).subtract(Decimal(primal_text), Decimal(dual_text))
    assert rounded < Decimal(gap_text), f"PREMISE: a 28-digit Decimal subtraction rounds the difference down, to {rounded}"
    scenario, view, result = _two_asset_full_run()
    target = _last_named_stage(view, result)

    evidence = PR.build_solver_evidence(scenario, view, _clock_cut_last_named_stage(view, result, primal=primal, dual=dual))

    row = _evidence_row(evidence, target)
    assert (row.status, row.primal, row.dual, row.absolute_gap) == ("unfinished", primal_text, dual_text, gap_text)
    assert Fraction(Decimal(row.absolute_gap)) == abs(Fraction(Decimal(row.primal)) - Fraction(Decimal(row.dual)))


def test_published_absolute_gap_is_exact_across_a_deterministic_sweep() -> None:
    """The same contract over a deterministic sweep of bounds: every pair
    publishes, and its absolute gap equals the difference of its published
    bounds exactly, not merely to within a float's reach of it.
    """
    scenario, view, result = _two_asset_full_run()
    target = _last_named_stage(view, result)
    pairs = _gap_sweep_pairs()
    rejected = []
    inexact = []
    for primal, dual in pairs:
        try:
            evidence = PR.build_solver_evidence(scenario, view, _clock_cut_last_named_stage(view, result, primal=primal, dual=dual))
        except ValidationError as error:
            rejected.append((str(primal), str(dual), str(abs(primal - dual)), error.title, "; ".join(item["msg"] for item in error.errors())))
        else:
            row = _evidence_row(evidence, target)
            if Fraction(Decimal(row.absolute_gap)) != abs(Fraction(Decimal(row.primal)) - Fraction(Decimal(row.dual))):
                inexact.append((row.primal, row.dual, row.absolute_gap))
    assert not rejected and not inexact, f"{len(rejected)} of {len(pairs)} pairs rejected and {len(inexact)} published an inexact absolute gap; first rejected (primal, dual, float gap, model, error): {rejected[:3]}; first inexact (primal, dual, published gap): {inexact[:3]}"


def test_absolute_gap_stays_absent_when_the_stage_has_no_primal() -> None:
    """A stage stopped before it found a plan reports a dual bound but no
    primal, hence no gap: the evidence keeps ``absolute_gap`` absent rather
    than deriving one from the dual alone.
    """
    scenario, view, result = _two_asset_full_run()
    target = _last_named_stage(view, result)

    evidence = PR.build_solver_evidence(scenario, view, _clock_cut_last_named_stage(view, result, primal=None, dual=7.770482487229448))

    row = _evidence_row(evidence, target)
    assert (row.status, row.primal, row.dual, row.absolute_gap, row.relative_gap) == ("unfinished", None, "7.770482487229448", None, None)


# --------------------------------------------------------------------------
# Solver robustness — a zero observation publishes as ``0`` whatever its
# float sign, so a bound SCIP reports as ``-0.0`` cannot fail the wire
# contract (C-75).
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("value", "nonnegative"),
    [
        pytest.param(-0.0, False, id="negative-zero-bound"),
        pytest.param(0.0, False, id="positive-zero-bound"),
        pytest.param(-0.0, True, id="negative-zero-gap"),
    ],
)
def test_float_text_writes_a_zero_of_either_sign_as_zero(value: float, nonnegative: bool) -> None:
    """A float zero carries a sign, and ``PlannerFixedDecimal`` refuses the
    text ``-0``: a zero bound or gap is published as ``0``, whatever its sign.
    """
    assert PR._float_text(value, nonnegative=nonnegative) == "0"


@pytest.mark.parametrize(
    "value",
    [
        pytest.param(Decimal("-0"), id="negative-zero"),
        pytest.param(Decimal("-0.000"), id="negative-zero-with-scale"),
        pytest.param(Decimal("-0E+3"), id="negative-zero-with-positive-exponent"),
        pytest.param(Decimal("0E-7"), id="zero-with-negative-exponent"),
    ],
)
def test_decimal_text_writes_a_zero_of_any_sign_or_exponent_as_zero(value: Decimal) -> None:
    """Every zero ``Decimal`` publishes as ``0``: no sign, no scale, no exponent."""
    assert PR._decimal_text(value) == "0"


@pytest.mark.parametrize(
    ("primal", "dual"),
    [
        pytest.param(-0.0, 0.0, id="negative-zero-primal"),
        pytest.param(0.0, -0.0, id="negative-zero-dual"),
        pytest.param(-0.0, -0.0, id="negative-zero-both"),
    ],
)
def test_a_negative_zero_bound_publishes_as_zero_and_the_evidence_validates(primal: float, dual: float) -> None:
    """The defect as a user would meet it: a run whose every stage finished,
    the last named one closing at zero on a bound SCIP reported as ``-0.0``.
    The evidence is built the way the report builds it for a ready plan, so
    each row is judged by ``SolverStageEvidence`` itself. A bound published as
    ``-0`` makes that model refuse the row, and a valid plan comes back as a
    result that fails validation.

    The doctored stage keeps its finished status; its observations are read
    the way ``solver._observe`` reads them, the absolute gap being the float
    ``abs(primal - dual)`` and, the two bounds being equal, the relative gap
    zero.
    """
    assert (primal, dual) == (0.0, 0.0) and "-0.0" in (str(primal), str(dual)), "PREMISE: both bounds are zero and at least one carries the negative sign"
    scenario, view, result = _two_asset_full_run()
    target = _last_named_stage(view, result)
    closed = replace(target, primal=primal, dual=dual, absolute_gap=abs(primal - dual), relative_gap=0.0)
    doctored = replace(result, stages=tuple(closed if stage.ordinal == target.ordinal else stage for stage in result.stages))

    evidence = PR.build_solver_evidence(scenario, view, doctored)

    row = _evidence_row(evidence, target)
    assert (row.status, row.primal, row.dual, row.absolute_gap, row.relative_gap) == ("finished", "0", "0", "0", "0")
    assert SolverStageEvidence.model_validate_json(row.model_dump_json()) == row
    assert ReportedFloatingSolverEvidence.model_validate_json(evidence.model_dump_json()) == evidence


@pytest.mark.parametrize(
    ("value", "nonnegative", "expected"),
    [
        pytest.param(-1.5, False, "-1.5", id="negative-bound-keeps-its-sign"),
        pytest.param(None, False, None, id="absent-observation-stays-absent"),
        pytest.param(-1e-12, True, "0", id="tiny-negative-gap-is-zero"),
    ],
)
def test_float_text_keeps_its_spelling_of_signed_and_absent_observations(value: float | None, nonnegative: bool, expected: str | None) -> None:
    """Guards around the zero spelling: a negative bound keeps its sign, an
    absent observation stays absent instead of becoming a measured zero, and
    a tiny negative gap, solver noise around zero, is still published as
    ``0``.
    """
    assert PR._float_text(value, nonnegative=nonnegative) == expected


def test_tolerance_text_spells_a_float_tolerance_positionally() -> None:
    """A SCIP tolerance such as ``1e-06`` is published positionally, as the wire pattern requires."""
    assert PR._tolerance_text(1e-06) == "0.000001"


def test_solver_evidence_bounds_use_the_published_unit() -> None:
    """B2-9, D2: the view's ``plan_score`` is ``J``. Since lot S1 of project 67 SCIP minimizes ``J`` itself, in euros
    (``λ·D/F + C``, the residuals over ``√F``): the stage's scale is 1, and the evidence publishes its primal, dual and gap
    divided by it, so they read in money next to the published ``J``."""
    scenario = cases.t4()
    view = build_exact_policy_view(scenario)
    result = solve_policy_program(compile_policy_program(scenario, view), time_budget_seconds=30.0)
    (report,) = [stage for stage in result.stages if stage.objective_code == "plan_score"]
    assert report.scale == Fraction(1)

    evidence = PR.build_solver_evidence(scenario, view, result)

    (published,) = [stage for stage in evidence.stages if stage.objective_code == "plan_score"]
    assert published.unit.kind == "valuation_money"
    assert float(published.primal) == pytest.approx(report.primal, rel=1e-12)
    assert float(published.primal) == pytest.approx(1_001 / 200, rel=1e-6)
    assert float(published.dual) == pytest.approx(report.dual, rel=1e-12)


# --------------------------------------------------------------------------
# B3 (project 67): the Rebalancer's report
# --------------------------------------------------------------------------


def _rebalancer_plan(scenario):
    """SCIP's plan for ``scenario``, replayed, and the run: what the report reads."""
    view, run = _solve(scenario)
    assert run.candidate is not None
    return view, evaluate_exact_candidate(scenario, view, run.candidate), run


def _wire_fraction(money) -> Fraction:
    return exact_fraction(money.value)


def test_rebalancer_item_rows_cover_assets_cash_items_and_uninvested() -> None:
    """B3 test 6 (contract §6.2): T4 with a cash item at 2 % — one row per Asset, one per cash item, and the uninvested row,
    every weight a share of ``F``, the items with the uninvested row adding up to ``F`` before and after."""
    scenario = cases.t4_cash_over_target()
    view, evaluation, _run = _rebalancer_plan(scenario)
    assets = RR.build_rebalancer_asset_rows(scenario, evaluation)
    cash = RR.build_cash_item_rows(scenario, evaluation)
    uninvested = RR.build_uninvested_row(scenario, evaluation)
    wealth = Fraction(10_100)
    assert [row.asset_id for row in assets] == ["asset:a", "asset:b"] and [(row.broker_id, row.currency) for row in cash] == [(cases.BROKER, "EUR")]
    for row in [*assets, *cash]:
        assert exact_fraction(row.target_weight) * wealth == _wire_fraction(row.target_value)
        assert exact_fraction(row.before_weight) * wealth == _wire_fraction(row.before_value)
        assert exact_fraction(row.final_weight) * wealth == _wire_fraction(row.final_value)
    assert (_wire_fraction(cash[0].before_value), _wire_fraction(uninvested.before_value)) == (300, 0)
    for side in ("before_value", "final_value"):
        assert sum((_wire_fraction(getattr(row, side)) for row in [*assets, *cash]), Fraction()) + _wire_fraction(getattr(uninvested, side)) == wealth


def test_rebalancer_objective_publishes_the_score_and_its_parts() -> None:
    """B3 test 7 (specifica §6): T4 — ``J`` = λ·D/F + money lost (1 × 50/10 000 + 5 = 1 001/200), the stage of the score
    equal to it, and the two tie-breaks by name, closed."""
    scenario = cases.t4()
    view, evaluation, run = _rebalancer_plan(scenario)
    score = RR.build_score(scenario, view, evaluation, run)
    assert (exact_fraction(score.distance_weight), exact_fraction(score.target_distance), _wire_fraction(score.wealth_loss)) == (1, 50, 5)
    assert _wire_fraction(score.plan_score) == Fraction(1_001, 200) == _wire_fraction(score.distance_per_wealth) + 5
    stages = {stage.objective_code: exact_fraction(stage.value) for stage in PR.build_objective_results(scenario, view, evaluation).stages}
    assert stages["plan_score"] == Fraction(1_001, 200)
    assert [(stage.objective_code, stage.status) for stage in score.tie_breaks] == [("operation_count", "closed"), ("route_priority", "closed"), ("canonical", "closed")]


_EMPTY_FACE = {"status": "unfinished", "scip_status": "infeasible", "empty_face": True}
_NOT_REACHED = {"status": "unfinished", "scip_status": "not_reached"}
_REJECTED = {"status": "unfinished", "rejected": True}
_CUT = {"status": "unfinished", "scip_status": "timelimit"}


@pytest.mark.parametrize(
    ("openings", "status", "stop"),
    [
        pytest.param([_EMPTY_FACE, _NOT_REACHED], "not_applied", "completed", id="empty-then-not-reached"),
        pytest.param([{}, _EMPTY_FACE], "not_applied", "completed", id="closed-then-empty"),
        pytest.param([_REJECTED, _EMPTY_FACE], "not_applied", "completed", id="rejected-then-empty"),
        pytest.param([_CUT, _EMPTY_FACE], "unfinished", "time_limit", id="a-limit-first"),
        pytest.param([_REJECTED, _REJECTED], "rejected", "completed", id="all-rejected"),
        pytest.param([_CUT, _NOT_REACHED], "unfinished", "time_limit", id="a-limit"),
        pytest.param([_REJECTED, _NOT_REACHED], "unfinished", "time_limit", id="budget-spent"),
    ],
)
def test_the_fixed_order_says_how_it_ended(openings: list[dict], status: str, stop: str) -> None:
    """SLIP-P: ``canonical`` and the stop reason read the same stages. A limit beats an empty face, which beats a rejection."""
    scenario = cases.t4()
    view, evaluation, run = _rebalancer_plan(scenario)
    ties = [stage.stage for stage in run.stages if stage.stage.startswith("tie:")]
    assert len(ties) >= len(openings), "PREMISE: T4 has enough stages of the fixed order"
    by_stage = dict(zip(ties[-len(openings) :], openings, strict=True))
    variant = replace(run, stages=tuple(replace(stage, **by_stage.get(stage.stage, {})) for stage in run.stages))
    assert RR.build_score(scenario, view, evaluation, variant).tie_breaks[-1].status == status
    assert PR.build_stop_reason(variant) == stop


def test_rebalancer_publishes_the_largest_deviation_before_and_after() -> None:
    """B3 test 20 (X14): T4, targets 50/50 on ``F`` = 10 000 — before B weighs 48 %, 2 points off; after the purchase of
    195 it weighs 49.95 %, 1/20 of a point. Exact fractions."""
    scenario = cases.t4()
    view, evaluation, run = _rebalancer_plan(scenario)
    score = RR.build_score(scenario, view, evaluation, run)
    assert (exact_fraction(score.largest_deviation_before), exact_fraction(score.largest_deviation_after)) == (Fraction(1, 50), Fraction(1, 2_000))


def _item(ref) -> tuple | None:
    """A published item reference as a tuple: ``("asset", id)``, ``("cash", Broker, currency)`` or None."""
    if ref is None:
        return None
    return ("asset", ref.asset_id) if ref.kind == "asset" else ("cash", ref.broker_id, ref.currency)


def test_rebalancer_names_the_item_of_the_largest_deviation() -> None:
    """X14, «which entry» (F4a step 4 of project 67): T4 names B, before (2 points off) and after (1/20 of a point)."""
    scenario = cases.t4()
    view, evaluation, run = _rebalancer_plan(scenario)
    score = RR.build_score(scenario, view, evaluation, run)
    assert (_item(score.largest_deviation_before_item), _item(score.largest_deviation_after_item)) == (("asset", "asset:b"), ("asset", "asset:b"))


def test_a_tie_of_the_largest_deviation_names_the_first_item() -> None:
    """Two items and no cash: A at 60 % and B at 40 % against 50/50 are ten points off each way, an exact tie. With nothing
    to invest the plan does nothing, so the tie stays after it. The first item in the published order, A, is named."""
    scenario = cases.scenario("tie", holdings={"asset:a": R(6000), "asset:b": R(4000)}, cash=R(0), weights={"asset:a": cases.HALF, "asset:b": cases.HALF})
    view, evaluation, run = _rebalancer_plan(scenario)
    score = RR.build_score(scenario, view, evaluation, run)
    assert (exact_fraction(score.largest_deviation_before), exact_fraction(score.largest_deviation_after)) == (Fraction(1, 10), Fraction(1, 10))
    assert (_item(score.largest_deviation_before_item), _item(score.largest_deviation_after_item)) == (("asset", "asset:a"), ("asset", "asset:a"))


@pytest.mark.parametrize("build", [pytest.param(lambda: cases.t6(with_usd=True, target_fidelity=pac_models.ExactTargetFidelity(kind="weighted", distance_weight=R(4))), id="rebalancer-t6-usd"), pytest.param(_coarse_funding_fx_scenario, id="pac-fx")])
def test_plan_accounts_sum_the_money_lost_to_f_minus_w(build) -> None:
    """The shared accounts type (contract §6.1) read off the exact accounting and costs: the entries, rounding included,
    sum to ``F − W`` on a plan with a conversion spread and an FX credit rounded against the plan, for either product; the
    PAC's ``N`` is its shortfall plus its trapped cash."""
    scenario = build()
    view, evaluation = _evaluate(scenario)
    accounts = PR.build_plan_accounts(scenario, evaluation)
    lost = accounts.money_lost.total()
    assert lost == _wire_fraction(accounts.initial_wealth) - _wire_fraction(accounts.final_wealth)
    assert lost == Fraction(evaluation.accounting.wealth_loss.numerator, evaluation.accounting.wealth_loss.denominator)
    if scenario.product == "pac":
        accounting = evaluation.accounting
        expected = accounting.shortfall + accounting.trapped_funding
        assert _wire_fraction(accounts.uninvested) == Fraction(expected.numerator, expected.denominator)


def test_pac_plan_accounts_count_trapped_cash_as_uninvested() -> None:
    """The PAC's accounts on the wire (B3 of project 67): ``F`` counts every selected cash and contribution, trapped or not
    (10 reachable + 7 trapped + a 5 contribution no route reaches = 22), and ``N`` is the shortfall plus the trapped cash; no
    validator equates the uninvested with the shortfall alone."""
    capability = ev._capability("capability:buy")
    fee = ev._fee("fee:buy", capability.capability_id, "buy")
    broker_a, broker_b = ev._broker("broker:a", (capability,), (fee,)), ev._broker("broker:b")
    scenario = ev._scenario(
        "scenario:trapped",
        product="pac",
        policy="proportional",
        assets=(ev._asset("asset:a"),),
        brokers=(broker_a, broker_b),
        existing_cash=(ev._cash("cash:reachable", broker_a.broker_id, R(10)), ev._cash("cash:trapped", broker_b.broker_id, R(7))),
        contributions=(ev._contribution("contribution:trapped", R(5)),),
        order_routes=(ev._order_route("route:buy", broker_id=broker_a.broker_id, asset_id="asset:a", capability=capability, fee_id=fee.fee_schedule_id, side="buy"),),
    )
    view = build_exact_policy_view(scenario)
    evaluation = evaluate_exact_candidate(scenario, view, ev._candidate(view))
    accounts = PR.build_plan_accounts(scenario, evaluation)
    assert evaluation.accounting.trapped_funding == R(12)
    # Nothing is bought (the do-nothing candidate): the shortfall is the 10 reachable, the trapped 12 the rest.
    assert (_wire_fraction(accounts.initial_wealth), _wire_fraction(accounts.uninvested)) == (22, 10 + 12)


# =============================================================================
# TL-5 of project 67: the cash currency by currency, and the two parts of the uninvested row
# =============================================================================


def _cash_rows(accounts) -> list[tuple[str, Fraction, Fraction, Fraction]]:
    return [(row.currency, _wire_fraction(row.initial), _wire_fraction(row.final), _wire_fraction(row.unused_contributions)) for row in accounts.cash_by_currency]


def _valued(scenario, amount: Fraction, currency: str) -> Fraction:
    value = to_valuation(build_scenario_index(scenario), R(amount.numerator, amount.denominator), currency)
    return Fraction(value.numerator, value.denominator)


def test_cash_by_currency_on_t4_the_cash_spent_on_the_purchase() -> None:
    """T4: 200 EUR of cash, a purchase of 195 and 5 of fee — EUR 200 at the start, 0 at the end, no contribution. The
    uninvested row (200 before, the 5 of fee after) splits into the cash with no target (200 → 0) and the costs (0 → 5)."""
    scenario = cases.t4()
    _view, evaluation, _run = _rebalancer_plan(scenario)
    accounts = PR.build_plan_accounts(scenario, evaluation)
    assert _cash_rows(accounts) == [("EUR", 200, 0, 0)]
    assert _wire_fraction(accounts.final_cash) == 0
    row = RR.build_uninvested_row(scenario, evaluation)
    assert (_wire_fraction(row.before_value), _wire_fraction(row.final_value)) == (200, 5)
    parts = {name: (_wire_fraction(part.before_value), _wire_fraction(part.final_value)) for name, part in (("cash", row.untargeted_cash), ("costs", row.costs))}
    assert parts == {"cash": (200, 0), "costs": (0, 5)}
    wealth = Fraction(10_000)
    for part in (row.untargeted_cash, row.costs):
        assert exact_fraction(part.before_weight) * wealth == _wire_fraction(part.before_value)
        assert exact_fraction(part.final_weight) * wealth == _wire_fraction(part.final_value)


def test_cash_by_currency_counts_the_contribution_not_deposited_at_the_end() -> None:
    """The PAC with a contribution no route reaches (10 reachable + 7 trapped + 5 contributed, nothing bought): EUR 22 at the
    start and at the end, 5 of it the contribution not deposited. A contribution deposited would be in a ledger's
    ``funding_in`` already: only its remainder is added."""
    capability = ev._capability("capability:buy")
    fee = ev._fee("fee:buy", capability.capability_id, "buy")
    broker_a, broker_b = ev._broker("broker:a", (capability,), (fee,)), ev._broker("broker:b")
    scenario = ev._scenario(
        "scenario:trapped-contribution",
        product="pac",
        policy="proportional",
        assets=(ev._asset("asset:a"),),
        brokers=(broker_a, broker_b),
        existing_cash=(ev._cash("cash:reachable", broker_a.broker_id, R(10)), ev._cash("cash:trapped", broker_b.broker_id, R(7))),
        contributions=(ev._contribution("contribution:trapped", R(5)),),
        order_routes=(ev._order_route("route:buy", broker_id=broker_a.broker_id, asset_id="asset:a", capability=capability, fee_id=fee.fee_schedule_id, side="buy"),),
    )
    view = build_exact_policy_view(scenario)
    evaluation = evaluate_exact_candidate(scenario, view, ev._candidate(view))
    accounts = PR.build_plan_accounts(scenario, evaluation)
    assert _cash_rows(accounts) == [("EUR", 22, 22, 5)]
    assert _wire_fraction(accounts.final_cash) == 22


@pytest.mark.parametrize("build", [pytest.param(lambda: cases.t6(with_usd=True, target_fidelity=pac_models.ExactTargetFidelity(kind="weighted", distance_weight=R(4))), id="rebalancer-t6-usd"), pytest.param(_coarse_funding_fx_scenario, id="pac-fx")])
def test_cash_by_currency_closes_on_the_accounts(build) -> None:
    """Every currency in its own, valued in the valuation currency: the start sums to the cash chosen (``selected_funding``),
    the end to ``W`` less the Assets after the plan, the published ``final_cash``; the valuation currency first, then by code; no row with nothing at
    either end."""
    scenario = build()
    _view, evaluation = _evaluate(scenario)
    accounts = PR.build_plan_accounts(scenario, evaluation)
    rows = _cash_rows(accounts)
    accounting = evaluation.accounting
    assert sum((_valued(scenario, initial, code) for code, initial, _final, _unused in rows), Fraction()) == Fraction(accounting.selected_funding.numerator, accounting.selected_funding.denominator)
    held = accounting.final_wealth - accounting.final_invested
    assert sum((_valued(scenario, final, code) for code, _initial, final, _unused in rows), Fraction()) == Fraction(held.numerator, held.denominator) == _wire_fraction(accounts.final_cash)
    codes = [code for code, *_ in rows]
    assert codes[0] == scenario.valuation_currency and codes[1:] == sorted(codes[1:])
    assert all(initial != 0 or final != 0 for _code, initial, final, _unused in rows)


# =============================================================================
# TL-6 of project 67: the default conversion mode becomes «automatic»; the mode only presents the plan
# =============================================================================


def _dumped(value):
    if isinstance(value, list):
        return [_dumped(item) for item in value]
    return value.model_dump(mode="json") if hasattr(value, "model_dump") else value


def _without_presentation(parts: dict) -> dict:
    """A solution's parts with what the conversion mode decides taken out: the conversions' mode, and every step number."""
    data = {key: _dumped(value) for key, value in parts.items()}
    for row in data["conversions"]:
        row.pop("mode")
        row.pop("sequence")
    for section in ("funding_actions", "transfers", "order_rows"):
        for row in data.get(section, []):
            row.pop("sequence")
    return data


def test_the_conversion_mode_changes_no_figure_of_a_pac_plan() -> None:
    """The engine's plan replayed with the Broker converting by hand and by itself: every row, figure and account is the
    same; only the conversions' mode and the step numbers differ (TL-6: a Broker with no profile now reads «automatic»)."""
    base = _coarse_funding_fx_scenario()
    # The engine's plan, not the maximal candidate of ``_evaluate``, which no order of steps can pay.
    _view, run = _solve(base)
    assert run.candidate is not None
    parts = {}
    for mode in ("manual", "automatic"):
        scenario = _with_conversion_mode(base, "broker:destination", mode)
        view = build_exact_policy_view(scenario, purpose="primary")
        evaluation = evaluate_exact_candidate(scenario, view, replace(run.candidate, view_id=view.view_id))
        parts[mode] = PL._build_solution_parts(scenario, view, evaluation, ())
    assert parts["automatic"]["conversions"] and {row.mode for row in parts["automatic"]["conversions"]} == {"automatic"}
    assert all(row.sequence is None for row in parts["automatic"]["conversions"])
    assert all(row.sequence is not None for row in parts["manual"]["conversions"])
    assert _without_presentation(parts["manual"]) == _without_presentation(parts["automatic"])


def test_the_conversion_mode_changes_no_figure_of_a_rebalancer_plan() -> None:
    """The Rebalancer, one solver run, its plan (an exchange and a purchase) replayed under both modes: the same figures."""
    base = cases.scenario("fx-mode", holdings={"asset:a": R(5000), "asset:usd": R(0)}, cash=R(5000), weights={"asset:a": R(1, 2), "asset:usd": R(1, 2)}, prices={"asset:a": R(1), "asset:usd": R(10)}, usd_asset="asset:usd")
    _view, run = _solve(base)
    assert run.candidate is not None
    parts = {}
    for mode in ("manual", "automatic"):
        scenario = _with_conversion_mode(base, cases.BROKER, mode)
        view = build_exact_policy_view(scenario, purpose="primary")
        evaluation = evaluate_exact_candidate(scenario, view, replace(run.candidate, view_id=view.view_id))
        parts[mode] = PL._rebalancer_solution_parts(scenario, view, evaluation, (), run)
    assert parts["automatic"]["conversions"] and {row.mode for row in parts["automatic"]["conversions"]} == {"automatic"}
    assert parts["manual"]["order_rows"], "PREMISE: a purchase after the exchange"
    assert _without_presentation(parts["manual"]) == _without_presentation(parts["automatic"])
