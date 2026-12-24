"""What a plan's result says on the wire, for both Tools.

``planner`` runs the search and decides what to publish; this module writes it: the product (the wire classes of the PAC
and of the Rebalancer), the ready, no-incumbent and failure results, the solution's rows with their steps numbered in an
order the balances can follow, and the proof. ``_Search``, what the search hands over, is defined here so that the
imports go one way: ``planner`` imports this module, never the reverse.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from decimal import Decimal
from fractions import Fraction
from typing import Literal

from backend.app.schemas.pac_allocator.evidence import InfeasibilityProvenProof, NotProvenProof, RebalancerOptimalProvenProof, SolverStatusWitness
from backend.app.schemas.pac_allocator.issues import PlannerIssue
from backend.app.schemas.pac_allocator.results import (
    PacPlannerInvalidResult,
    PacPlannerNeedsInputResult,
    PacPlannerReadyIncumbentResult,
    PacPlannerReadyInfeasibleResult,
    PacPlannerReadyNoIncumbentResult,
    PacPlannerReadyNoOpResult,
    PacPlannerUnsupportedResult,
    PlannerResultSnapshot,
    RebalancerPlannerInvalidResult,
    RebalancerPlannerNeedsInputResult,
    RebalancerPlannerReadyIncumbentResult,
    RebalancerPlannerReadyInfeasibleResult,
    RebalancerPlannerReadyNoIncumbentResult,
    RebalancerPlannerReadyNoOpResult,
    RebalancerPlannerUnsupportedResult,
)
from backend.app.schemas.pac_allocator.solutions import PacIncumbentSolution, PacNoOpSolution, RebalancerIncumbentSolution, RebalancerNoOpSolution
from backend.app.services.pac_allocator import plan_sequence, rebalancer_report, tax_report
from backend.app.services.pac_allocator import planner_report as report
from backend.app.services.pac_allocator.compiler import CompiledProgram
from backend.app.services.pac_allocator.evaluation.errors import ExactEvaluatorError
from backend.app.services.pac_allocator.evaluation.evaluator import evaluate_do_nothing
from backend.app.services.pac_allocator.evaluation.limits import limited_entries
from backend.app.services.pac_allocator.issues import bounds_unsatisfiable_issue
from backend.app.services.pac_allocator.models import CandidateActionVector, ExactEvaluation, ExactObjectiveCode, ExactPlannerScenario, ExactPolicyView, ExactRoundingTopUp
from backend.app.services.pac_allocator.progress import ProgressReporter, report_phase
from backend.app.services.pac_allocator.proof import InfeasibilityProvenConclusion, OptimalProvenConclusion, PlanConclusion, SolverStatusWitnessFacts, UnprovenConclusion, conclude_with_solver
from backend.app.services.pac_allocator.solver import SolverRunResult


class SolverInfeasibilityContradictedError(ExactEvaluatorError):
    """SCIP reported the scenario infeasible, but doing nothing passes the exact replay.

    Doing nothing is itself a plan. If exact arithmetic accepts it, the
    scenario has a plan, and SCIP's verdict is wrong: its float arithmetic
    lost precision, as it can with amounts of around ten billion units of a
    currency. Publishing ``infeasibility_proven`` would state something false,
    so the run fails, as with ``ExactReplayRejectedError``: one of the three
    seeded runs counts as failed, and the Tool sees ``SeededRunsFailedError``
    only when no run can be published; a single run raises this error to the
    Tool, which reports ``execution_failed``. The message names no amounts.
    """


@dataclass(frozen=True, slots=True)
class _Search:
    """What the search stage found, before any of it is trusted."""

    candidate: CandidateActionVector | None
    solver: SolverRunResult
    program: CompiledProgram | None = None
    #: ``candidate`` is not the solver's own plan but that one finished, with the score the solver proved (``planner._finished``).
    same_score: bool = False
    #: The search this one was made after, all it held being a plan the replay refuses (``planner._searched_again``).
    refused: _Search | None = None
    #: Why a closed search is not proven yet, or not at all (``wide_question``): the wide model has still to be asked for a better
    #: plan, or it answered with one the replay refuses.
    doubt: Literal["unasked", "refused"] | None = None


@dataclass(frozen=True, slots=True)
class _Product:
    """What differs between the two Tools, in one place: the wire classes of every result state and solution, the scenario
    basis, the solution's projection and what «no operation» means. Everything else is the shared body."""

    needs_input: type
    invalid: type
    unsupported: type
    no_op: type
    incumbent: type
    infeasible: type
    no_incumbent: type
    no_op_solution: type
    incumbent_solution: type
    basis: Callable[[ExactPlannerScenario, ExactEvaluation], object]
    solution_parts: Callable[[ExactPlannerScenario, ExactPolicyView, ExactEvaluation, tuple[ExactRoundingTopUp, ...], SolverRunResult], dict]
    is_no_op: Callable[[ExactEvaluation], bool]


def _objective_codes(view: ExactPolicyView) -> tuple[ExactObjectiveCode, ...]:
    """The view's objectives in cascade order, as ``build_objective_results`` publishes them."""
    return tuple(ref.code for ref in sorted(view.objectives, key=lambda ref: ref.ordinal))


def _conclude(view: ExactPolicyView, search: _Search, *, published: CandidateActionVector | None) -> PlanConclusion:
    """Decide the proof, which only ``proof.py`` may do.

    ``published`` is the candidate this result publishes — SCIP's, after the
    Decimal replay accepted it — or ``None`` when nothing is published.
    """
    return conclude_with_solver(search.solver, objective_codes=_objective_codes(view), published=published, outer_model=search.program is not None and search.program.outer and not search.program.strict, same_score=search.same_score, doubted=search.doubt is not None)


def _ready_result(
    scenario: ExactPlannerScenario,
    view: ExactPolicyView,
    search: _Search,
    evaluation: ExactEvaluation,
    conclusion: PlanConclusion,
    issues: list[PlannerIssue],
    top_ups: tuple[ExactRoundingTopUp, ...],
    product: _Product,
):
    common = _common_ready_fields(scenario, view, search, evaluation, issues, product)
    proof = _wire_proof(conclusion)
    parts = product.solution_parts(scenario, view, evaluation, top_ups, search.solver)

    # The no-op decision is made *before* choosing the solution model, not
    # after: an incumbent solution requires at least one step while a no-op
    # solution requires every action list to be empty, so the two are
    # mutually exclusive shapes over the same projected rows rather than one
    # being convertible into the other.
    if product.is_no_op(evaluation):
        return product.no_op(result_state="ready_no_op", outcome="no_op", proof=proof, primary_solution=product.no_op_solution(**parts), **common)
    return product.incumbent(result_state="ready_incumbent", outcome="incumbent_found", proof=proof, primary_solution=product.incumbent_solution(**parts), **common)


def _no_incumbent_result(scenario: ExactPlannerScenario, view: ExactPolicyView, search: _Search, issues: list[PlannerIssue], product: _Product, progress: ProgressReporter | None = None):
    """No publishable plan: SCIP proved there is none, or found none in time.

    ``ready_infeasible`` needs an ``InfeasibilityProvenProof``, and only
    ``proof.conclude_with_solver`` can conclude one: SCIP closed the first,
    still-global stage ``infeasible``. Its ``stop_reason`` is ``completed``
    because the search ended on that verdict, and ``build_stop_reason``
    already says so — an infeasible stage is not an unfinished one.

    That verdict is checked before it is published. The do-nothing plan is
    evaluated here anyway, for the scenario basis; if exact arithmetic finds
    it valid and feasible, the scenario does have a plan, and
    ``SolverInfeasibilityContradictedError`` is raised instead.

    Everything else is ``ready_no_incumbent`` with ``not_proven``: a limit that
    left no solution. A SCIP plan the Decimal replay rejects lands here only
    when the solver held it for want of another (R1-A, ``_refused_plan``);
    otherwise it is published with its rounding top-ups, or the run raises
    ``ExactReplayRejectedError`` (a failed run, on the seeded path).

    With no plan there is no score to say how the fixed order ended, or which tie-break the exact comparison refused: the
    stop reason is read from the published stages alone (``_told_by_its_stages``).
    """
    evaluation = evaluate_do_nothing(scenario, view)
    conclusion = _conclude(view, search, published=None)
    if isinstance(conclusion, InfeasibilityProvenConclusion) and evaluation.candidate_valid and evaluation.feasible:
        raise SolverInfeasibilityContradictedError("the solver reported the scenario infeasible, but the do-nothing plan passes the exact replay")

    if isinstance(conclusion, InfeasibilityProvenConclusion):
        # M20: a proven «no solution» with limits in the request names every entry that carries one; no second search says which is the cause.
        issues = [*issues, *(bounds_unsatisfiable_issue(entry.kind, entry.entity_id) for entry in limited_entries(scenario))]
    report_phase(progress, "report")
    common = _common_ready_fields(scenario, view, replace(search, solver=_told_by_its_stages(view, search.solver)), evaluation, issues, product)
    if isinstance(conclusion, InfeasibilityProvenConclusion):
        return product.infeasible(result_state="ready_infeasible", outcome="infeasible_proven", proof=_wire_infeasibility(conclusion), **common)

    return product.no_incumbent(result_state="ready_no_incumbent", outcome="no_incumbent", proof=NotProvenProof(kind="not_proven", reason_code=UnprovenConclusion().reason_code), **common)


def _told_by_its_stages(view: ExactPolicyView, run: SolverRunResult) -> SolverRunResult:
    """``run`` as a result with no plan can tell it (plan §9.67 of release 1.5): without the stages of the fixed order, which
    are not published, and with a refused tie-break ``finished``, since SCIP closed it and no limit stopped it."""
    published = {objective.code for objective in view.objectives}
    return replace(run, stages=tuple(replace(stage, status="finished", rejected=False) if stage.rejected else stage for stage in run.stages if stage.objective_code in published))


def _common_ready_fields(scenario, view, search: _Search, evaluation: ExactEvaluation, issues: list[PlannerIssue], product: _Product) -> dict:
    return {
        "operation": "plan",
        "availability": "ready",
        "snapshot": report.build_result_snapshot(scenario, view),
        "catalogs": report.build_planner_catalogs(scenario),
        "provenance": report.build_planner_provenance(scenario),
        "scenario_basis": product.basis(scenario, evaluation),
        "stop_reason": report.build_stop_reason(search.solver),
        "solver_evidence": report.build_solver_evidence(scenario, view, search.solver),
        "issues": issues,
    }


def _executable_steps(scenario: ExactPlannerScenario, ledger_rows: list, top_up_rows: list, funding_actions: list, transfers: list, conversions: list, order_rows: list) -> tuple[list, list, list, list]:
    """Number the plan's steps in an order the balances can follow (contract §6.3, specification §15 n. 7; F4a of project
    67): the builders number in a fixed order of kinds, this renumbers from the ledger's initial balances
    (``plan_sequence``), keeps each section ascending as the schema wants, and checks the invariant on the result: replayed
    in its numbers, the plan never takes a balance below zero and ends at the ledger's final balances. A plan no order can
    pay raises ``PlanNotExecutableError``: a defect, never a plan to publish. A rounding top-up is cash the user adds to its
    cell for the plan to execute (``PlannerRoundingTopUp``): it counts from the start, and the cell ends at zero instead of
    the ledger's negative balance."""
    cells = {cash.cash_id: (cash.broker_id, cash.selected.currency) for cash in scenario.existing_cash}
    added = {(row.broker_id, row.currency): Fraction(Decimal(row.amount)) for row in top_up_rows}
    initial = {(row.broker_id, row.currency): Fraction(Decimal(row.initial_selected)) + added.get((row.broker_id, row.currency), Fraction(0)) for row in ledger_rows}
    final = {(row.broker_id, row.currency): Fraction(Decimal(row.final_physical)) + added.get((row.broker_id, row.currency), Fraction(0)) for row in ledger_rows}
    flows = plan_sequence.step_flows(funding_actions, transfers, conversions, order_rows, cells)
    number = {flow.key: position for position, flow in enumerate(plan_sequence.executable_order(initial, flows), start=1)}

    def renumber(rows: list, key: str) -> list:
        renumbered = [row.model_copy(update={"sequence": number[getattr(row, key)]}) if getattr(row, key) in number else row for row in rows]
        numbered = sorted((row for row in renumbered if row.sequence is not None), key=lambda row: row.sequence)
        return numbered + [row for row in renumbered if row.sequence is None]

    funding_actions, transfers, conversions, order_rows = renumber(funding_actions, "action_id"), renumber(transfers, "transfer_id"), renumber(conversions, "conversion_id"), renumber(order_rows, "order_id")
    plan_sequence.assert_executable(initial, plan_sequence.step_flows(funding_actions, transfers, conversions, order_rows, cells), final)
    return funding_actions, transfers, conversions, order_rows


def _solution_parts(scenario: ExactPlannerScenario, view: ExactPolicyView, evaluation: ExactEvaluation, top_ups: tuple[ExactRoundingTopUp, ...], solver: SolverRunResult, *, cash_rows: list, exposure_rows: list) -> dict:
    """Assemble a solution of the common form (contract §6; the PAC since SLIP of project 67): the rows of the steps, the
    items on ``R``, the transfers, the plan accounts and the score. One step counter, in an order the balances can follow
    (``_executable_steps``): an exchange before a transfer that spends its proceeds, a transfer before the exchange or
    purchase that spends what it brings. The tax parts are
    ``tax_report``'s, empty for a plan that sells nothing. The cash and
    exposure rows are the product's: in the Rebalancer the cash items on ``F`` and the whole portfolio with its cash; in the
    PAC the cash items on ``R``, the rows of the cash with limits alone, and the invested value (SLIP-0 §5.2.1, §5.2.2)."""
    sequence = report._SequenceAllocator()
    ledger_rows = report.build_ledger_rows(evaluation)
    top_up_rows = report.build_rounding_top_ups(top_ups)
    funding_actions = report.build_funding_actions(scenario, evaluation, sequence)
    transfers = rebalancer_report.build_transfers(evaluation, sequence)
    conversions = report.build_conversions(scenario, evaluation, sequence)
    orders = tax_report.sales_in_publication_order(evaluation)
    sale_keys = {order.route_id: tax_report.sale_explanation_keys(scenario, evaluation, order) for order in orders if order.side == "sell"}
    order_rows = report.build_order_rows(scenario, evaluation, sequence, orders=orders, sale_keys=sale_keys)
    funding_actions, transfers, conversions, order_rows = _executable_steps(scenario, ledger_rows, top_up_rows, funding_actions, transfers, conversions, order_rows)
    return {
        "validation": "decimal_verified",
        "asset_rows": rebalancer_report.build_rebalancer_asset_rows(scenario, evaluation),
        "cash_rows": cash_rows,
        "other_cash_row": rebalancer_report.build_other_cash_row(scenario, evaluation),
        "uninvested_row": rebalancer_report.build_uninvested_row(scenario, evaluation),
        "funding_actions": funding_actions,
        "conversions": conversions,
        "transfers": transfers,
        "order_rows": order_rows,
        "ledger_rows": ledger_rows,
        "rounding_top_ups": top_up_rows,
        "exposure_rows": exposure_rows,
        "accounting": report.build_accounting(scenario, evaluation),
        "costs": report.build_costs(scenario, evaluation),
        "plan_accounts": report.build_plan_accounts(scenario, evaluation),
        "score": rebalancer_report.build_score(scenario, view, evaluation, solver),
        **tax_report.build_tax_parts(scenario, evaluation),
        "objectives": report.build_objective_results(scenario, view, evaluation),
    }


def _is_no_op(evaluation: ExactEvaluation) -> bool:
    return not evaluation.orders and not evaluation.funding_transfers and not evaluation.fx


def _rebalancer_solution_parts(scenario: ExactPlannerScenario, view: ExactPolicyView, evaluation: ExactEvaluation, top_ups: tuple[ExactRoundingTopUp, ...], solver: SolverRunResult) -> dict:
    """A Rebalancer solution: the common form, its exposures on the whole portfolio with the cash row."""
    return _solution_parts(scenario, view, evaluation, top_ups, solver, cash_rows=rebalancer_report.build_cash_item_rows(scenario, evaluation), exposure_rows=rebalancer_report.build_rebalancer_exposure_rows(scenario, evaluation, top_ups))


def _pac_solution_parts(scenario: ExactPlannerScenario, view: ExactPolicyView, evaluation: ExactEvaluation, top_ups: tuple[ExactRoundingTopUp, ...], solver: SolverRunResult) -> dict:
    """A PAC solution: the common form, its own cash rows (an item when it has a weight, else value and limits) and its exposures on the invested value (SLIP-0
    §5.2.1, §5.2.2: product rules)."""
    return _solution_parts(scenario, view, evaluation, top_ups, solver, cash_rows=rebalancer_report.build_pac_cash_rows(scenario, evaluation), exposure_rows=report.build_exposure_rows(scenario, evaluation))


def _is_rebalancer_no_op(evaluation: ExactEvaluation) -> bool:
    """A plan of transfers alone is not «no operation» (contract §6.3)."""
    return _is_no_op(evaluation) and not any(posting.family == "transfer_out" and posting.exact_amount > 0 for posting in evaluation.postings)


def _pac_product(fidelity) -> _Product:
    """The PAC's product (SLIP of project 67): the common form with the PAC's classes. ``fidelity`` is the request's, as the
    request wrote it; without a request (a scenario built by hand) it is read back from the exact fidelity."""

    def basis(scenario: ExactPlannerScenario, evaluation: ExactEvaluation):
        return rebalancer_report.build_pac_scenario_basis(scenario, evaluation, fidelity if fidelity is not None else rebalancer_report.wire_fidelity(scenario.target_fidelity))

    return _Product(
        needs_input=PacPlannerNeedsInputResult,
        invalid=PacPlannerInvalidResult,
        unsupported=PacPlannerUnsupportedResult,
        no_op=PacPlannerReadyNoOpResult,
        incumbent=PacPlannerReadyIncumbentResult,
        infeasible=PacPlannerReadyInfeasibleResult,
        no_incumbent=PacPlannerReadyNoIncumbentResult,
        no_op_solution=PacNoOpSolution,
        incumbent_solution=PacIncumbentSolution,
        basis=basis,
        solution_parts=_pac_solution_parts,
        is_no_op=_is_no_op,
    )


def _rebalancer_product(fidelity) -> _Product:
    """The Rebalancer's product; ``fidelity`` is the request's, published by the basis as the request wrote it. Without a
    request (a scenario built by hand) it is read back from the exact fidelity, «Balanced» for ``λ`` = 1."""

    def basis(scenario: ExactPlannerScenario, evaluation: ExactEvaluation):
        return rebalancer_report.build_rebalancer_scenario_basis(scenario, evaluation, fidelity if fidelity is not None else rebalancer_report.wire_fidelity(scenario.target_fidelity))

    return _Product(
        needs_input=RebalancerPlannerNeedsInputResult,
        invalid=RebalancerPlannerInvalidResult,
        unsupported=RebalancerPlannerUnsupportedResult,
        no_op=RebalancerPlannerReadyNoOpResult,
        incumbent=RebalancerPlannerReadyIncumbentResult,
        infeasible=RebalancerPlannerReadyInfeasibleResult,
        no_incumbent=RebalancerPlannerReadyNoIncumbentResult,
        no_op_solution=RebalancerNoOpSolution,
        incumbent_solution=RebalancerIncumbentSolution,
        basis=basis,
        solution_parts=_rebalancer_solution_parts,
        is_no_op=_is_rebalancer_no_op,
    )


def _wire_proof(conclusion: PlanConclusion):
    """Project a published plan's conclusion onto the wire union (both Tools: the common form's optimum)."""
    if isinstance(conclusion, OptimalProvenConclusion):
        return RebalancerOptimalProvenProof(kind="optimal_proven", proof_source="solver_status", witness=_wire_solver_witness(conclusion.witness))
    return NotProvenProof(kind="not_proven", reason_code=conclusion.reason_code if isinstance(conclusion, UnprovenConclusion) else UnprovenConclusion().reason_code)


def _wire_infeasibility(conclusion: InfeasibilityProvenConclusion) -> InfeasibilityProvenProof:
    return InfeasibilityProvenProof(kind="infeasibility_proven", proof_source="solver_status", witness=_wire_solver_witness(conclusion.witness))


def _wire_solver_witness(witness: SolverStatusWitnessFacts) -> SolverStatusWitness:
    return SolverStatusWitness(kind="solver_status", objective_codes=list(witness.objective_codes))


def _failure_result(availability: str, snapshot: PlannerResultSnapshot, issues: list[PlannerIssue], product: _Product = None):
    """Return the failure result matching the normalizer's availability.

    The schema requires a failure result to carry an error issue whose kind
    matches its availability, so this never invents one: if normalization
    said ``invalid`` it also produced the controlling issue.
    """
    product = product or _pac_product(None)
    if availability == "needs_input":
        return product.needs_input(operation="plan", result_state="needs_input", availability="needs_input", snapshot=snapshot, issues=issues)
    if availability == "unsupported":
        return product.unsupported(operation="plan", result_state="unsupported", availability="unsupported", snapshot=snapshot, issues=issues)
    return product.invalid(operation="plan", result_state="invalid", availability="invalid", snapshot=snapshot, issues=issues)
