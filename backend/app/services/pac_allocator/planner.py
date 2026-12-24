"""Planner orchestration for the two Tools: the PAC and the Rebalancer.

Two service functions, ``plan_pac_allocation`` and ``plan_rebalancing``
(B3 of project 67): validate the request, normalize it, and either return a
failure result or run the plan and project it onto the wire. Both run one
body, ``_plan`` and ``plan_exact_scenario``; the product is chosen in one
place, a ``_Product`` that names the wire classes and the projection of the
solution.

This module runs the search and decides what to publish; ``planner_composition`` writes it on the wire.

The pipeline, and the reason each hop exists:

    normalize -> build_exact_policy_view -> compile -> SCIP
              -> evaluate_exact_candidate replay -> proof -> planner_report

SCIP is the only production search engine, and its own status is the proof
(D-X1, developer decision of 2026-09-24): every stage closed ``optimal`` is
``optimal_proven``, a first stage closed ``infeasible`` is
``infeasibility_proven``, and a limit is ``not_proven`` with the best plan
found, or with none. The exhaustive oracle is a test instrument
(``backend/test_scripts``); production cannot reach it.

One check stands between SCIP and ``infeasibility_proven``: doing nothing is
a plan too. If the exact replay accepts it, SCIP's verdict is contradicted,
and ``SolverInfeasibilityContradictedError`` is raised instead
(``_no_incumbent_result``).

``evaluate_exact_candidate`` is **always** on the path, and its verdict is
authoritative. SCIP's incumbent is a floating proposal that has to survive
exact arithmetic before a single number of it is published. The one deficit
the replay tolerates is rounding (QX1-b, developer decision of 2026-09-25): a
plan whose postings, rounded against the plan, leave a cash pool (broker x
currency) at most N minor units short, N being the pool's postings that carry
a quantum, is published with one top-up per such pool — "this broker/currency
needs D more".
``evaluator.rounding_top_ups`` decides. Any other rejection raises
``ExactReplayRejectedError`` in its run: publishing an unverified plan is the
one outcome this package exists to prevent, and a SCIP plan the replay
rejects is a defect, not a result. On the path of the three seeded runs
(``seed_runs``) that run counts as failed, its class and code site logged,
and the plan comes from the others; only when no run can be published does
the planner raise ``SeededRunsFailedError``, which the Tool reports as
``execution_failed``, retryable, with that error's message as ``reason``, not
the replay's. A single run (one seed, as a test asks) raises the replay's
error to the Tool. One
rejection is answered «no plan» instead: the plan the solver held for want of
another, already refused by its own replay, when the cascade ends on it (R1-A
of project 67, ``_refused_plan``; logged). Before that answer the search is made
once more, finer, in the time left (``_searched_again``, release 1.5).

Both functions are exported. What a plan may do is decided by its request:
the schema refuses every route its Tool does not plan (S1), so an operation
the engine does not model never reaches it.

Tool registration (``ToolService``/``ToolOperationPolicy``) is **not** done
here; this module ships service functions only, and
``tool_plugins/pac_allocator/plugin.py`` owns the dispatch.

``plan_pac_allocation`` (and ``plan_rebalancing``) is deliberately **not** re-exported from the package
``__init__``, and that absence is load-bearing rather than an oversight. The
import chain is ``planner -> compiler -> pyscipopt`` (``compiler.py`` imports
``Model`` at module level, because unlike ``constraints``/``objectives`` it
actually instantiates one). Re-exporting it would drag SCIP into every
consumer of the package at import time, for a solver most of them never call.

Verified rather than asserted: importing ``backend.app.services.pac_allocator``
leaves ``pyscipopt`` absent from ``sys.modules``, while importing this module
puts it there. A subprocess test pins that property, because in-process the
module is already loaded by sibling tests and the assertion would be vacuous.
Import ``plan_pac_allocation`` from this module by path; do not "fix" the
missing package-level export.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, replace
from decimal import Decimal
from fractions import Fraction
from functools import partial
from typing import Any, Literal

from backend.app.config import planner as planner_config
from backend.app.logging_config import get_logger
from backend.app.schemas.pac_allocator.evidence import NotProvenProof, ProofMargin
from backend.app.schemas.pac_allocator.issues import PlannerIssue
from backend.app.schemas.pac_allocator.request import PacPlannerRequest, RebalancerPlannerRequest
from backend.app.schemas.pac_allocator.results import PacPlannerResult, PlannerResultSnapshot, RebalancerPlannerResult
from backend.app.services.pac_allocator.compiler import compile_policy_program
from backend.app.services.pac_allocator.evaluation.errors import ExactReplayRejectedError
from backend.app.services.pac_allocator.evaluation.evaluator import build_exact_policy_view, cash_limit_overshoots, evaluate_exact_candidate, rounding_top_ups
from backend.app.services.pac_allocator.evaluation.limits import LimitEntry, limited_entries
from backend.app.services.pac_allocator.evaluation.solver_view import solver_view_objectives
from backend.app.services.pac_allocator.issues import cash_limit_exceeded_by_rounding_issue, solver_numerical_error_issue
from backend.app.services.pac_allocator.models import CandidateActionVector, Checkpoint, ExactEvaluation, ExactPlannerScenario, ExactPolicyView, check_budget
from backend.app.services.pac_allocator.normalize import normalize_pac_plan, normalize_rebalancer_plan
from backend.app.services.pac_allocator.numeric import ExactRatio, post_ceiling, post_half_up
from backend.app.services.pac_allocator.planner_composition import SolverInfeasibilityContradictedError as SolverInfeasibilityContradictedError
from backend.app.services.pac_allocator.planner_composition import _conclude, _failure_result, _no_incumbent_result, _objective_codes, _pac_product, _Product, _ready_result, _rebalancer_product, _Search
from backend.app.services.pac_allocator.planner_composition import _executable_steps as _executable_steps
from backend.app.services.pac_allocator.planner_composition import _pac_solution_parts as _pac_solution_parts
from backend.app.services.pac_allocator.planner_composition import _rebalancer_solution_parts as _rebalancer_solution_parts
from backend.app.services.pac_allocator.planner_report import build_stop_reason
from backend.app.services.pac_allocator.progress import ProgressReporter, report_phase
from backend.app.services.pac_allocator.proof import PROOF_NOT_CONFIRMED_REASON, OptimalProvenConclusion, SeededRunVote, UnprovenConclusion, merge_seeded_runs, seeded_margin
from backend.app.services.pac_allocator.refinement import REFINEMENT_MINIMUM_SECONDS, REFINEMENT_SECONDS, refine_plan
from backend.app.services.pac_allocator.seed_runs import AnsweredRun, PausedRun, SeedRounds, fresh_seeds, run_seeds
from backend.app.services.pac_allocator.solver import DEFAULT_SOLVER_TIME_BUDGET_SECONDS, PausableSearch, SolverStageError, score_against_bounds, solve_policy_program
from backend.app.services.pac_allocator.wide_question import WideQuestion, wide_model_holds_more
from backend.app.utils.runtime.errors import code_site

__all__ = ["plan_pac_allocation", "plan_rebalancing"]

logger = get_logger(__name__)

#: How far past its limit a run may still be in the finishing pass: three of the five seconds of ``seed_runs``' grace. A run
#: beside others is waited for half a second more.
_REFINEMENT_GRACE_SECONDS = 3.0

#: The most the wide model gets past a run's limit when the prudent one closes «infeasible» at the end of it, build included: a
#: tenth of the limit, but never near the five seconds of ``seed_runs``' grace, where the run would be stopped with no answer.
_LATE_WIDE_MODEL_SECONDS = 3.0

#: R1-A of project 67: the line of a search that ended holding only a plan the exact replay refuses (``_refused_plan``).
REFUSED_PLAN_EVENT = "Planner held only a plan the exact replay refuses"
#: PN-SALDO of release 1.5: the line of the search made again before that answer (``_searched_again``).
SEARCHED_AGAIN_EVENT = "Planner searches again, finer, after a plan the exact replay refuses"


@dataclass(frozen=True, slots=True)
class PlanReport:
    """A plan's wire result and what the wire cannot carry yet.

    ``limited_entries`` is the internal list of M20 (A3, project 67): the entries that carry a limit, when the result is
    ``ready_infeasible`` and the request has at least one limit; empty otherwise, and always empty with ``ready_no_incumbent``
    (a search that ran out of time says nothing about the limits). The result of contract 2.0.0 (A4) carries it as one
    ``allocation.bounds_unsatisfiable`` warning per entry (``_no_incumbent_result``).
    """

    result: PacPlannerResult | RebalancerPlannerResult
    limited_entries: tuple[LimitEntry, ...] = ()


@dataclass(frozen=True, slots=True)
class RoundBudget:
    """One more round: each run's limit, and the whole window of its turns (None: the limit itself)."""

    time_budget_seconds: float
    window_seconds: float | None = None


#: Asked between two rounds, with the result to show while the searches wait in memory: the next round, or None to stop.
type BetweenRounds = Callable[[PacPlannerResult | RebalancerPlannerResult], RoundBudget | None]


def plan_pac_allocation(
    request: PacPlannerRequest,
    *,
    checkpoint: Checkpoint | None = None,
    solver_time_budget_seconds: float | None = None,
    solver_window_seconds: float | None = None,
    progress: ProgressReporter | None = None,
    seeds: tuple[int, ...] | None = None,
    between_rounds: BetweenRounds | None = None,
) -> PacPlannerResult:
    """Plan a PAC allocation and return a wire result.

    The PAC is the common engine's «Invest only» problem (SLIP of project 67, specification §17): no holdings, the money
    moves only on the routes the request declares, and the reference is ``R = fixed_reference``. It plans as the
    Rebalancer does: three seeded runs (``seeds``, as ``plan_rebalancing``), each with ``solver_time_budget_seconds``,
    inside ``solver_window_seconds``.

    Never raises on a planning outcome: an infeasible scenario and an exhausted
    budget are *results*, each with its own ``result_state``. A genuine
    contract violation propagates, and so do two defects of the search, which
    are not outcomes to answer with: ``ExactReplayRejectedError``, a SCIP plan
    the exact replay rejects for more than rounding (save the one the solver
    held for want of another, answered «no plan», R1-A), and
    ``SolverInfeasibilityContradictedError``, an infeasibility verdict on a
    scenario where doing nothing is a valid plan. With the three seeded runs
    each defect fails its own run only (``seed_runs``); what propagates is
    ``SeededRunsFailedError``, when no run can be published.

    ``solver_time_budget_seconds`` is the engine window the caller has already
    claimed. It matters more than it looks: the lexicographic cascade is what
    decides between plans, so a budget that truncates it at a different stage
    on a slower machine yields a *different plan for the same input*. Even a
    cascade that completes gives the same plan only when its canonical
    tie-break closes, since every request draws fresh seeds
    (``planner_report.build_stop_reason``). Leaving it
    ``None`` keeps ``solver.py``'s own default, which is only correct for a
    caller that has no window to claim — every Tool caller has one.
    """
    product = _pac_product(request.target_fidelity)
    return _plan(request, normalize_pac_plan, product, checkpoint=checkpoint, solver_time_budget_seconds=solver_time_budget_seconds, solver_window_seconds=solver_window_seconds, progress=progress, seeds=seeds, between_rounds=between_rounds)


def plan_rebalancing(
    request: RebalancerPlannerRequest,
    *,
    checkpoint: Checkpoint | None = None,
    solver_time_budget_seconds: float | None = None,
    solver_window_seconds: float | None = None,
    progress: ProgressReporter | None = None,
    seeds: tuple[int, ...] | None = None,
    between_rounds: BetweenRounds | None = None,
) -> RebalancerPlannerResult:
    """Plan a rebalancing and return a wire result: ``plan_pac_allocation``'s body, with the Rebalancer's product.

    The same promises: a planning outcome is a result, never an exception; the same two defects of the search propagate;
    ``solver_time_budget_seconds`` is one run's limit and ``solver_window_seconds`` the whole window of its turns (lot
    TURNI; None: the limit itself). The basis publishes the request's fidelity as the request
    wrote it (a level, a custom ``λ``, «Target first»), which the exact scenario keeps only as ``λ``. ``seeds`` fixes the
    three runs' seeds (lot SEEDS, ``plan_exact_scenario``); None draws them.
    """
    product = _rebalancer_product(request.target_fidelity)
    return _plan(request, normalize_rebalancer_plan, product, checkpoint=checkpoint, solver_time_budget_seconds=solver_time_budget_seconds, solver_window_seconds=solver_window_seconds, progress=progress, seeds=seeds, between_rounds=between_rounds)


def _plan(request, normalize, product: _Product, *, checkpoint: Checkpoint | None, solver_time_budget_seconds: float | None, solver_window_seconds: float | None = None, progress: ProgressReporter | None = None, seeds: tuple[int, ...] | None = None, between_rounds: BetweenRounds | None = None):
    """The one body of both service functions: normalize, then a failure result or the plan. ``progress`` hears the phases
    (V2, ``progress.py``); a failure stops at ``validate``, the phase it is born in."""
    check_budget(checkpoint)
    report_phase(progress, "validate")
    normalized = normalize(request)
    # A failure has no exact scenario, so no scenario fingerprint: the field is empty, never the snapshot identifier (§6).
    snapshot = PlannerResultSnapshot(snapshot_id=request.snapshot.snapshot_id, request_fingerprint="")

    if not normalized.ready or normalized.normalized is None:
        return _failure_result(normalized.availability, snapshot, list(normalized.issues), product)

    return plan_exact_scenario(normalized.normalized, issues=tuple(normalized.issues), checkpoint=checkpoint, solver_time_budget_seconds=solver_time_budget_seconds, solver_window_seconds=solver_window_seconds, product=product, progress=progress, seeds=seeds, between_rounds=between_rounds).result


def plan_exact_scenario(
    scenario: ExactPlannerScenario,
    *,
    issues: tuple[PlannerIssue, ...] = (),
    checkpoint: Checkpoint | None = None,
    solver_time_budget_seconds: float | None = None,
    solver_window_seconds: float | None = None,
    product: _Product | None = None,
    progress: ProgressReporter | None = None,
    seeds: tuple[int, ...] | None = None,
    between_rounds: BetweenRounds | None = None,
) -> PlanReport:
    """Plan an already normalized scenario: search, replay, publish, and say which limits a «no solution» concerns.

    ``plan_pac_allocation`` is this after normalization. It is also the way in for a scenario the request cannot yet build
    (entry limits, until contract 2.0.0). Whether the limits are the cause of an infeasible model is known without searching
    again, because without limits doing nothing is always a valid plan (M20), and the
    ``SolverInfeasibilityContradictedError`` guard keeps that honest.

    Lot ZB of project 67 (specification §16.16): the model is prudent (row 6's reserves, the margins of the limit rows), so
    when it closes infeasible the solver runs once more, on the wide model, which holds every plan the replay could
    accept. Its «infeasible» is published as proven. Its plan is published, not proven, even when the rounding ends a cash
    cell beyond its limit by at most one minor unit per rounded posting, with a note on that cell
    (``allocation.cash_limit_exceeded_by_rounding``); the limit is read once the rounding top-ups are added (lot ZB-c), so
    a cell the top-up brings back inside its band carries the top-up alone. A plan the replay refuses beyond that is «no
    plan found», not proven.

    Lot SEEDS of project 67 (specification §16.11, §16.16): the Rebalancer plans three times, each run the whole path
    above with its own seed, in parallel (``seed_runs``), and publishes the run ``proof.merge_seeded_runs`` chooses: the
    lowest plan, «proven» only when two runs closed on it. ``seeds`` fixes them; None takes the test configuration's or
    three fresh random ones. One seed, or none, is one run, as before. The PAC plans the same way since SLIP.

    Lot TURNI of project 67 (specification §16.22): ``solver_time_budget_seconds`` is one run's limit and
    ``solver_window_seconds`` the whole window its turns live in; a run that starts later has the smaller of its limit and
    the time left in the window (``seed_runs``). None for the window is the limit itself: a later run has the time left.

    Lot PN-P1 of release 1.5: with ``between_rounds`` the search may go on in rounds (``_plan_in_rounds``). Without it, and
    with fewer than two seeds, nothing changes.
    """
    product = product or (_rebalancer_product(None) if scenario.product == "rebalancer" else _pac_product(None))
    report_phase(progress, "model")
    view = build_exact_policy_view(scenario, purpose="primary")
    check_budget(checkpoint)
    run_seeds_of = _seeds_for(scenario, seeds)
    if len(run_seeds_of) < 2:
        answer = _single_run(scenario, view, issues, checkpoint, solver_time_budget_seconds, product, progress, seed=run_seeds_of[0] if run_seeds_of else None)
        return (answer.finish() if isinstance(answer, AnsweredRun) else answer).report
    budget = DEFAULT_SOLVER_TIME_BUDGET_SECONDS if solver_time_budget_seconds is None else solver_time_budget_seconds

    if between_rounds is not None:
        return _plan_in_rounds(scenario, view, issues, checkpoint, RoundBudget(budget, solver_window_seconds), product, progress, run_seeds_of, between_rounds)

    def one_run(seed: int, forward: ProgressReporter | None, run_budget: float) -> _RunOutcome | AnsweredRun:
        # ``run_budget`` is this run's own limit: the whole limit in its turn, or what the window has left (lot TURNI).
        return _single_run(scenario, view, issues, None, run_budget, product, forward, seed=seed)

    # «Impossible» needs two runs: after one, the next starts even with no time left (lot SEEDS-c).
    runs = run_seeds(one_run, seeds=run_seeds_of, time_budget_seconds=budget, window_seconds=solver_window_seconds, checkpoint=checkpoint, progress=progress, start_next_after=_answered_impossible, settle_seconds=_REFINEMENT_GRACE_SECONDS + 0.5)
    report_phase(progress, "verify")
    check_budget(checkpoint)
    published = _merged_outcome(runs, scenario).report
    report_phase(progress, "report")
    return published


def _plan_in_rounds(
    scenario: ExactPlannerScenario,
    view: ExactPolicyView,
    issues: tuple[PlannerIssue, ...],
    checkpoint: Checkpoint | None,
    budget: RoundBudget,
    product: _Product,
    progress: ProgressReporter | None,
    seeds: tuple[int, ...],
    between_rounds: BetweenRounds,
) -> PlanReport:
    """The seeded runs, a round at a time (lot PN-P1 of release 1.5, the 1.4 decision on «keep searching» and «this is fine»).

    After a round, ``between_rounds`` is asked only when going on can improve what is shown: the plan published is the
    prudent model's, it is not proven, and a search is still open. A proven plan, «impossible», «no plan» and a plan of the
    wide model are final, as without rounds. Every round merges the runs' latest answers (``proof.merge_seeded_runs``).
    Whichever way this ends, an exception included, no search is left alive.
    """

    def one_run(seed: int, forward: ProgressReporter | None, run_budget: float) -> _RunOutcome | AnsweredRun | PausedRun:
        started = time.monotonic()
        search = PausableSearch(compile_policy_program(scenario, view), seed=seed)
        return _run_round(scenario, view, issues, product, search, seed, forward, run_budget, started=started)

    with SeedRounds(one_run, seeds=seeds, start_next_after=_answered_impossible) as rounds:
        while True:
            runs = rounds.run_round(time_budget_seconds=budget.time_budget_seconds, window_seconds=budget.window_seconds, checkpoint=checkpoint, progress=progress)
            report_phase(progress, "verify")
            check_budget(checkpoint)
            merged = _merged_outcome(runs, scenario)
            report_phase(progress, "report")
            if merged.origin != "prudent" or merged.report.result.proof.kind != "not_proven" or not rounds.open:
                return merged.report
            following = between_rounds(merged.report.result)
            if following is None:
                return merged.report
            budget = following


def _run_round(
    scenario: ExactPlannerScenario,
    view: ExactPolicyView,
    issues: tuple[PlannerIssue, ...],
    product: _Product,
    search: PausableSearch,
    seed: int,
    progress: ProgressReporter | None,
    budget: float,
    *,
    started: float | None = None,
    after_a_refusal: bool = False,
) -> _RunOutcome | AnsweredRun | PausedRun:
    """One round of one run, in its own process: ``_single_run`` on a search that can go on while it is open. ``started``: when
    the run did, if before this call (the first round builds the model). ``after_a_refusal``: the round before ended on a plan
    the replay refuses with no time to search again (``_searched_again``), so this one starts with the finer search."""
    started = time.monotonic() if started is None else started
    if after_a_refusal:
        logger.warning(SEARCHED_AGAIN_EVENT, seed=seed, next_round=True)
        search = PausableSearch(compile_policy_program(scenario, view, fine=True), seed=seed)
    solver = search.run_round(budget, progress=progress)
    found = _Search(candidate=solver.candidate, solver=solver, program=search.program)
    finer: PausableSearch | None = None

    def again(seconds: float) -> _Search:
        nonlocal finer
        finer = PausableSearch(compile_policy_program(scenario, view, fine=True), seed=seed)
        solved = finer.run_round(seconds)
        return _Search(candidate=solved.candidate, solver=solved, program=finer.program)

    kept = _searched_again(scenario, view, found, again, until=started + budget, seed=seed)
    if kept is not found:
        search, found = finer, kept
    publish = partial(_publish_run, scenario, view, issues, None, budget, product, started=started, seed=seed)

    def going_on(outcome: _RunOutcome) -> _RunOutcome | PausedRun:
        following = partial(_run_round, scenario, view, issues, product, search, seed, after_a_refusal=outcome.refused and not search.program.fine)
        return PausedRun(outcome, following) if search.open else outcome

    # The finished plan is the one to show, and the one the next round must beat.
    return _answered(scenario, view, found, publish, progress, budget=budget, started=started, seed=seed, show=search.show, last_word=going_on, release=search.release)


@dataclass(frozen=True, slots=True)
class _RunOutcome:
    """One run of ``plan_exact_scenario``'s path, and what the merge of the seeded runs reads of it (lot SEEDS)."""

    report: PlanReport
    origin: Literal["prudent", "wide", "none"] = "none"
    closed: bool = False
    value: Fraction | None = None
    band: Fraction = Fraction(0)
    #: Lot MG: the prudent model's first-stage lower bound (SCIP's dual) in the unit of ``value``, None without one; and the
    #: scale that makes money of that unit (1 for a score in euros, 1/F for «Target first»).
    bound: Fraction | None = None
    scale: Fraction = Fraction(1)
    #: R1-A: the run's search ended holding only a plan the exact replay refuses, answered «no plan» (``_refused_plan``).
    refused: bool = False
    #: Its plan would be proven, but the wide model has still to be asked for a better one (``wide_question``).
    unasked: bool = False


class SeededRunsFailedError(RuntimeError):
    """Lot SEEDS: no run of the three could be published, in either Tool since SLIP of project 67 (all failed, or a single «impossible» stood alone:
    the contract cannot publish an infeasible run as «no plan», lot SEEDS-b). The Tool reports it as ``execution_failed``,
    retryable; the message names no amounts."""


def _answered_impossible(outcome: _RunOutcome) -> bool:
    return outcome.report.result.result_state == "ready_infeasible"


def _seeds_for(scenario: ExactPlannerScenario, seeds: tuple[int, ...] | None) -> tuple[int, ...]:
    """The runs' seeds, the same for both Tools (the PAC since SLIP of project 67, which retired T7, «the PAC stays one
    search»): the caller's, the test configuration's, or three fresh random ones."""
    if seeds is not None:
        return seeds
    fixed = planner_config.planner_fixed_seeds()
    return fresh_seeds() if fixed is None else fixed


def _margin_money(margin: Fraction, scale: Fraction, quantum: Fraction) -> Fraction:
    """Lot MG: a margin in the first stage's unit, in the valuation currency (euros for a score, D/F for
    «Target first»), posted up to the currency's minor unit, never zero: a margin at most zero reads one minor unit."""
    money = margin * scale
    if money <= 0:
        return quantum
    posted = post_ceiling(ExactRatio(money.numerator, money.denominator), ExactRatio(quantum.numerator, quantum.denominator)).posted
    return Fraction(posted.numerator, posted.denominator)


# The page shows a margin on a scale: a plan this share of its base below the best one sits at the end of it (release 1.5, plan
# §9.61). 40 000 € end at 10 €.
_MARGIN_SCALE_SHARE = Fraction(25, 100_000)


def _margin_scale_end(base: Fraction, quantum: Fraction) -> Fraction:
    """Where the scale of a plan's margin ends: ``_MARGIN_SCALE_SHARE`` of ``base``, to the nearest minor unit, a half up, and
    never below one."""
    end = base * _MARGIN_SCALE_SHARE
    posted = post_half_up(ExactRatio(end.numerator, end.denominator), ExactRatio(quantum.numerator, quantum.denominator)).posted
    return max(quantum, Fraction(posted.numerator, posted.denominator))


def _proof_margin(margin: Fraction, scale: Fraction, base: Fraction, scenario: ExactPlannerScenario) -> ProofMargin:
    unit = next(item.minor_unit for item in scenario.currency_specs if item.currency == scenario.valuation_currency)
    quantum = Fraction(unit.numerator, unit.denominator)
    amount, end = (format(Decimal(money.numerator) / Decimal(money.denominator), "f") for money in (_margin_money(margin, scale, quantum), _margin_scale_end(base, quantum)))
    return ProofMargin(amount=amount, scale_end=end, currency=scenario.valuation_currency)


def _merged_outcome(runs, scenario: ExactPlannerScenario) -> _RunOutcome:
    """Publish the run ``proof.merge_seeded_runs`` chooses, its own «proven» downgraded when no second run confirms it, and a
    plan not proven with its margin (lot MG) when two runs bound it."""
    votes = []
    for run in runs:
        outcome = run.result
        if run.failure is not None or outcome is None:
            votes.append(SeededRunVote(seed=run.seed, failed=True))
            continue
        infeasible = outcome.report.result.result_state == "ready_infeasible"
        votes.append(SeededRunVote(seed=run.seed, origin=outcome.origin, closed=outcome.closed, infeasible=infeasible, value=outcome.value, band=outcome.band, bound=outcome.bound))
    verdict = merge_seeded_runs(votes)
    margin = seeded_margin(votes, verdict)
    # No amount on the line (lot LOGS of project 67): a run's value and bound, and the margin, are money of the user's
    # portfolio. Which run closed, and how long each took, is what a diagnosis of the seeds reads.
    logger.info(
        "Rebalancer seeded runs",
        runs=[{"seed": vote.seed, "origin": vote.origin, "closed": vote.closed, "infeasible": vote.infeasible, "refused": run.result is not None and run.result.refused, "seconds": run.seconds, "failure": run.failure} for vote, run in zip(votes, runs, strict=True)],
        state=verdict.state,
        chosen=None if verdict.index is None else votes[verdict.index].seed,
        downgrade=verdict.downgrade,
    )
    if verdict.index is None:
        raise SeededRunsFailedError(f"no run of the Rebalancer could be published ({verdict.state})")
    outcome = runs[verdict.index].result
    chosen = outcome.report
    if not verdict.downgrade and margin is None:
        return outcome
    result = chosen.result
    reason = PROOF_NOT_CONFIRMED_REASON if verdict.downgrade else result.proof.reason_code
    published = None if margin is None else _proof_margin(margin, outcome.scale, result.primary_solution.weight_reference(), scenario)
    proof = NotProvenProof(kind="not_proven", reason_code=reason, margin=published)
    return replace(outcome, report=PlanReport(result=type(result).model_validate(result.model_dump() | {"proof": proof.model_dump()}), limited_entries=chosen.limited_entries))


def _single_run(
    scenario: ExactPlannerScenario,
    view: ExactPolicyView,
    issues: tuple[PlannerIssue, ...],
    checkpoint: Checkpoint | None,
    solver_time_budget_seconds: float | None,
    product: _Product,
    progress: ProgressReporter | None,
    *,
    seed: int | None = None,
) -> _RunOutcome | AnsweredRun:
    """One run of the path ``plan_exact_scenario`` describes: the prudent model, the wide one if needed, the replay, the
    result (and the finishing pass still to do, ``_answered``); with ``seed`` set on SCIP and published, or SCIP's own."""
    started = time.monotonic()
    search = _search(scenario, view, checkpoint=checkpoint, solver_time_budget_seconds=solver_time_budget_seconds, progress=progress, seed=seed)
    budget = DEFAULT_SOLVER_TIME_BUDGET_SECONDS if solver_time_budget_seconds is None else solver_time_budget_seconds
    search = _searched_again(scenario, view, search, lambda seconds: _search(scenario, view, checkpoint=checkpoint, solver_time_budget_seconds=seconds, seed=seed, fine=True), until=started + budget, seed=seed)
    publish = partial(_publish_run, scenario, view, issues, checkpoint, solver_time_budget_seconds, product, started=started, seed=seed)
    return _answered(scenario, view, search, publish, progress, budget=budget, started=started, seed=seed, checkpoint=checkpoint)


def _searched_again(scenario: ExactPlannerScenario, view: ExactPolicyView, found: _Search, again: Callable[[float], _Search], *, until: float, seed: int | None) -> _Search:
    """``found``, or the same search made ``again`` with a finer tolerance, when all it holds is a plan the exact replay refuses.

    PN-SALDO of release 1.5 (plan §9.74). SCIP lets a row be broken by a millionth: with 60 000 EUR to invest its best plan can
    spend 60 000.03, and the replay rightly refuses it, though there are good plans. So the search runs once more, same model
    and same seed (``CompiledProgram.fine``), in the time left ``until`` the run's limit. Once only, and only here: a search
    that ends on a plan the replay accepts costs nothing more.

    ``found`` stays when it is a finer search already, when no time is left, when the second search fails, and when it finds
    nothing either. If the prudent model closes «infeasible» this time, the wide one is asked next, as always
    (``_publish_run``), but only for a plan: a run that held one, though refused, never answers «impossible, proven». The same
    goes for the wide model's own second search.
    """
    left = until - time.monotonic()
    if found.solver.held_unpublishable_at is None or found.program.fine or left < REFINEMENT_MINIMUM_SECONDS:
        return found
    logger.warning(SEARCHED_AGAIN_EVENT, seed=seed, reason=_refusal(scenario, view, found), stage_ordinal=found.solver.held_unpublishable_at, wide=found.program.outer)
    try:
        second = again(left)
    except SolverStageError as exc:  # a numerical failure of SCIP before any plan: the first answer stands
        logger.warning("The finer search failed, the first one's answer stands", seed=seed, error_type=type(exc).__name__, **code_site(exc))
        return found
    asks_the_wide_model = second.solver.outcome == "reported_infeasible" and not found.program.outer
    return replace(second, refused=found) if second.candidate is not None or asks_the_wide_model else found


def _refusal(scenario: ExactPlannerScenario, view: ExactPolicyView, search: _Search) -> str | None:
    """Why the replay refuses the plan ``search`` holds: rules, cells and pools, never amounts."""
    try:
        evaluation = evaluate_exact_candidate(scenario, view, search.candidate)
        top_ups = rounding_top_ups(scenario, evaluation, tolerated=frozenset({"ENTRY_VALUE_WITHIN_LIMITS"}) if search.program.outer else frozenset())
        if search.program.outer:
            cash_limit_overshoots(scenario, evaluation, top_ups)
    except ExactReplayRejectedError as exc:
        return str(exc)
    return None


def _answered(
    scenario: ExactPlannerScenario,
    view: ExactPolicyView,
    search: _Search,
    publish: Callable[[ProgressReporter | None, _Search], _RunOutcome],
    progress: ProgressReporter | None,
    *,
    budget: float,
    started: float,
    seed: int | None,
    checkpoint: Checkpoint | None = None,
    show: Callable[[CandidateActionVector], None] | None = None,
    last_word: Callable[[_RunOutcome], Any] = lambda outcome: outcome,
    release: Callable[[], None] | None = None,
) -> Any:
    """What a run of ``budget`` seconds, begun at ``started``, answers after ``search``: what ``publish`` makes of it and, when a
    limit cut its plan before the last tie-break, the finishing pass still to do (``AnsweredRun``).

    The pass is optional and the plan is not, so the plan is answered first: a run lost in its pass has already given its plan
    and its vote. The pass has a deadline: the first part of the grace a run has to come back, less the time ``publish`` takes,
    measured on the plan found. A run forced after an «impossible», with one second and half a one to answer, gets none.
    ``last_word`` turns the outcome into what the run returns; ``show`` hears the finished plan.

    A plan that would be proven is answered as not confirmed, and the wide model is asked for a better one in the time left
    (``_ask_the_wide_model``). ``release``, of a run that works in rounds, lets the closed search's model go first.
    """
    if search.candidate is not None and wide_model_holds_more(search):
        search = replace(search, doubt="unasked")
    before = time.monotonic()
    found = publish(progress, search)
    if found.unasked:
        if release is not None:
            release()
        question = WideQuestion(search, seed=seed, checkpoint=checkpoint)
        return AnsweredRun(found, partial(_ask_the_wide_model, scenario, view, question, publish, found, seed=seed, checkpoint=checkpoint, in_rounds=release is not None, budget=budget, started=started))
    deadline = started + budget + _REFINEMENT_GRACE_SECONDS - (time.monotonic() - before)
    seconds = min(REFINEMENT_SECONDS, budget / 10)
    # Nothing to finish: no plan, one the replay refused, one whose cascade closed; or no time.
    if search.candidate is None or found.refused or build_stop_reason(search.solver) == "completed" or seconds < REFINEMENT_MINIMUM_SECONDS:
        return last_word(found)

    def finish() -> Any:
        outcome = found
        try:
            finished = _finished(scenario, view, search, seconds=seconds, deadline=deadline, seed=seed, checkpoint=checkpoint)
            if finished is not search:
                refined = publish(None, finished)  # the phases were already told, for the plan found
                if show is not None:
                    show(finished.candidate)
                outcome = refined
        except Exception as exc:  # an isolation boundary: whatever happens to the pass, the plan found stands
            if checkpoint is not None:
                check_budget(checkpoint)  # a cancellation or the request's own deadline is the caller's, not the pass's
            # The class and the code site, never ``exc_info``: the message can carry the user's amounts (the LOGS rule).
            logger.warning("The finishing pass of a plan failed, the plan found is kept", seed=seed, error_type=type(exc).__name__, **code_site(exc))
        return last_word(outcome)

    return AnsweredRun(found, finish)


def _ask_the_wide_model(
    scenario: ExactPlannerScenario,
    view: ExactPolicyView,
    question: WideQuestion,
    publish: Callable[[ProgressReporter | None, _Search], _RunOutcome],
    standing: _RunOutcome,
    progress: ProgressReporter | None = None,
    budget: float = DEFAULT_SOLVER_TIME_BUDGET_SECONDS,
    *,
    seed: int | None,
    checkpoint: Checkpoint | None,
    in_rounds: bool,
    started: float | None = None,
) -> _RunOutcome | PausedRun:
    """What a run says after ``question``, asked until ``budget`` seconds from ``started``, or from now in a later round; with the
    finishing pass of ``_answered`` where a limit cut the tie-breaks. ``standing`` is what the run has already answered: it
    stands if anything here fails. While the question is open, the next round goes on with it."""
    started = time.monotonic() if started is None else started
    outcome = standing

    def published(search: _Search) -> _RunOutcome:
        said = publish(None, search)  # the phases were already told, for the plan found
        # The search's own bound counts the prudent model's plans only, and a merge that finds no second vote would show it.
        return said if question.bound is None or said.bound is None else replace(said, bound=min(said.bound, question.bound))

    try:
        question.ask(started + budget)
        search = question.answer()
        before = time.monotonic()
        outcome = published(search)
        deadline = started + budget + _REFINEMENT_GRACE_SECONDS - (time.monotonic() - before)
        seconds = min(REFINEMENT_SECONDS, budget / 10)
        if question.leaves_tie_breaks and seconds >= REFINEMENT_MINIMUM_SECONDS:
            finished = _finished(scenario, view, search, seconds=seconds, deadline=deadline, seed=seed, checkpoint=checkpoint)
            if finished is not search:
                outcome = published(finished)
                question.hold(finished.candidate)
    except Exception as exc:  # an isolation boundary: whatever happens to the question, the plan answered stands
        if checkpoint is not None:
            check_budget(checkpoint)
        logger.warning("The wide model could not be asked for a better plan, the answer given stands", seed=seed, error_type=type(exc).__name__, **code_site(exc))
        return outcome
    if not in_rounds or not question.open:
        return outcome
    return PausedRun(outcome, partial(_ask_the_wide_model, scenario, view, question, publish, outcome, seed=seed, checkpoint=checkpoint, in_rounds=True))


def _finished(scenario: ExactPlannerScenario, view: ExactPolicyView, search: _Search, *, seconds: float, deadline: float, seed: int | None, checkpoint: Checkpoint | None = None) -> _Search:
    """``search``, which a limit stopped before its last tie-break, with its plan finished (``refinement.refine_plan``, plan §9.16
    of release 1.5); itself when the pass keeps the plan. Only the plan changes: the stages, their bounds and the margin stay the
    search's.

    A score that closed stays proven (§9.17): the proof is about the value, which the finished plan has too. If exact
    arithmetic puts that plan below the bounds SCIP closed, SCIP's «best» was not: the better plan is published, not proven.
    """
    refined = refine_plan(scenario, view, search.candidate, seed=seed, time_budget_seconds=seconds, deadline=deadline, checkpoint=checkpoint, strict=search.program.strict)
    if refined is None:
        return search
    if any(stage.status != "finished" for stage in search.solver.stages if not stage.tie_break):
        return replace(search, candidate=refined)
    against = score_against_bounds(search.program, search.solver, refined)
    if against == "above":
        return search
    if against == "below":
        logger.warning("A finished plan is better than the best the search had proven; it is published as not proven", seed=seed)
    return replace(search, candidate=refined, same_score=against == "inside")


def _publish_run(
    scenario: ExactPlannerScenario,
    view: ExactPolicyView,
    issues: tuple[PlannerIssue, ...],
    checkpoint: Checkpoint | None,
    solver_time_budget_seconds: float | None,
    product: _Product,
    progress: ProgressReporter | None,
    search: _Search,
    *,
    started: float,
    seed: int | None,
) -> _RunOutcome:
    """What a run publishes of its prudent ``search``, begun at ``started``: the wide model when that one is infeasible, the
    replay, the result."""
    issue_list = list(issues)
    if search.candidate is None and search.solver.outcome == "reported_infeasible":
        # Lot ZB (specification §16.16): the model is prudent, so its «infeasible» says nothing about the request; the wide
        # model's does.
        budget = DEFAULT_SOLVER_TIME_BUDGET_SECONDS if solver_time_budget_seconds is None else solver_time_budget_seconds
        before = time.monotonic()
        limit = max(budget - (before - started), min(budget / 10, _LATE_WIDE_MODEL_SECONDS))
        outer = _search(scenario, view, checkpoint=checkpoint, solver_time_budget_seconds=limit, progress=progress, outer=True, seed=seed, until=before + limit)
        outer = _searched_again(scenario, view, outer, lambda seconds: _search(scenario, view, checkpoint=checkpoint, solver_time_budget_seconds=seconds, outer=True, seed=seed, fine=True), until=before + limit, seed=seed)
        if outer.candidate is not None:
            evaluation = evaluate_exact_candidate(scenario, view, outer.candidate, checkpoint=checkpoint)
            try:
                # A cash limit missed by the plan's rounding, at most one minor unit per rounded posting, is a note.
                # Lot ZB-c: the limits are read on the cash once the top-ups are added, so the top-ups come first.
                top_ups = rounding_top_ups(scenario, evaluation, tolerated=frozenset({"ENTRY_VALUE_WITHIN_LIMITS"}))
                overshoots = cash_limit_overshoots(scenario, evaluation, top_ups)
            except ExactReplayRejectedError:
                # The wide model admits plans the replay refuses: this one is «no plan found», never a failure.
                outer = _Search(candidate=None, solver=outer.solver, program=outer.program)
            else:
                # A plan of the wide model is published; ``proof.py`` says nothing proves it the best.
                issue_list.extend(cash_limit_exceeded_by_rounding_issue(item.broker_id, item.currency, _fixed_decimal(item.amount)) for item in overshoots)
                _note_solver_error(outer, issue_list)
                report_phase(progress, "verify")
                conclusion = _conclude(view, outer, published=outer.candidate)
                check_budget(checkpoint)
                report_phase(progress, "report")
                published = PlanReport(result=_ready_result(scenario, view, outer, evaluation, conclusion, issue_list, top_ups, product))
                return _RunOutcome(report=published, origin="wide", value=_first_stage_value(scenario, view, evaluation))
        # A run that held a plan, though refused, is «no plan», never «impossible» (``_searched_again``).
        search = search.refused if outer.candidate is None and search.refused is not None else outer
    _note_solver_error(search, issue_list)

    if search.candidate is None:
        report_phase(progress, "verify")
        result = _no_incumbent_result(scenario, view, search, issue_list, product, progress)
        # Only a proven «no solution» names the limits; a search that ran out of time says nothing about them.
        return _RunOutcome(report=PlanReport(result=result, limited_entries=limited_entries(scenario) if isinstance(result, product.infeasible) else ()))

    # The single non-negotiable hop: nothing is published that exact
    # arithmetic has not re-derived from the candidate itself. Its verdict is
    # final: a rounding deficit within the threshold comes back as top-ups,
    # any other rejection raises, save one: the plan the solver itself held for
    # want of another, refused by its replay already (R1-A of project 67).
    report_phase(progress, "verify")
    evaluation = evaluate_exact_candidate(scenario, view, search.candidate, checkpoint=checkpoint)
    try:
        top_ups = rounding_top_ups(scenario, evaluation)
    except ExactReplayRejectedError as exc:
        if search.solver.held_unpublishable_at is None:
            raise
        return _refused_plan(scenario, view, search, exc, issue_list, product, progress)

    conclusion = _conclude(view, search, published=search.candidate)
    check_budget(checkpoint)
    report_phase(progress, "report")
    published = PlanReport(result=_ready_result(scenario, view, search, evaluation, conclusion, issue_list, top_ups, product))
    bound, scale = _first_stage_bound(search)
    unasked = search.doubt == "unasked" and isinstance(conclusion, UnprovenConclusion) and conclusion.reason_code == PROOF_NOT_CONFIRMED_REASON
    return _RunOutcome(
        report=published,
        origin="prudent",
        closed=isinstance(conclusion, OptimalProvenConclusion),
        value=_first_stage_value(scenario, view, evaluation),
        band=_first_stage_band(search),
        # A closed search bounds the prudent model's plans only: until the wide one is asked, no bound says how far the best is.
        bound=None if unasked else bound,
        scale=scale,
        unasked=unasked,
    )


def _refused_plan(scenario: ExactPlannerScenario, view: ExactPolicyView, search: _Search, error: ExactReplayRejectedError, issues: list[PlannerIssue], product: _Product, progress: ProgressReporter | None) -> _RunOutcome:
    """R1-A of project 67: the search ended holding only the plan it kept for want of another, which the exact replay
    refuses. That is «no plan» (not proven, the stop reason the stages give), as the wide model already answers, never a
    failure: the review's «execution_failed» on a valid draft. One log line says what was refused, a WARNING when stage 1
    stopped at a limit, an ERROR when it closed (then the prudent model's own optimum is refused, a defect of the model).
    The replay's message names rules, cells and pools, never amounts (``evaluator.rounding_top_ups``). A seeded run of the
    Rebalancer logs it in its own process; the merge's line carries the run as ``refused``."""
    stage_one_closed = bool(search.solver.stages) and search.solver.stages[0].status == "finished"
    log = logger.error if stage_one_closed else logger.warning
    log(REFUSED_PLAN_EVENT, error_type=type(error).__qualname__, reason=str(error), stage_ordinal=search.solver.held_unpublishable_at, stage_one_closed=stage_one_closed)
    result = _no_incumbent_result(scenario, view, _Search(candidate=None, solver=search.solver, program=search.program), issues, product, progress)
    return _RunOutcome(report=PlanReport(result=result), refused=True)


def _first_stage_value(scenario: ExactPlannerScenario, view: ExactPolicyView, evaluation: ExactEvaluation) -> Fraction:
    """The published plan's first objective, valued exactly as the solver sees it (``evaluation.solver_view``): the number
    the seeded runs compare (the consultant's definition of 17/11)."""
    code = _objective_codes(view)[0]
    value = solver_view_objectives(scenario, view, evaluation)[code]
    return Fraction(value.numerator, value.denominator)


def _first_stage_bound(search: _Search) -> tuple[Fraction | None, Fraction]:
    """Lot MG: the first stage's lower bound (SCIP's dual, None when it is not finite) in the unit of
    ``_first_stage_value``, and the scale that turns that unit into the money of the margin: the stage's own, without the
    ``units`` it has for SCIP's tolerances alone."""
    if not search.solver.stages:
        return None, Fraction(1)
    first = search.solver.stages[0]
    scale = Fraction(first.scale)
    units = search.program.objective_stages[0].units if search.program is not None and search.program.objective_stages else 1
    return (None if first.dual is None else Fraction(first.dual) / scale), scale / units


def _first_stage_band(search: _Search) -> Fraction:
    """How far below the truth SCIP's first-stage value may sit (its quadratic rows), in the unit of
    ``_first_stage_value``: SCIP minimizes ``scale ×`` the exact value, so its band is divided by the scale."""
    if search.program is None or not search.program.objective_stages:
        return Fraction(0)
    stage = search.program.objective_stages[0]
    return Fraction(stage.band) / stage.scale


def _note_solver_error(search: _Search, issues: list[PlannerIssue]) -> None:
    """Lot SE: SCIP failed inside a stage after a plan was held (``solver._optimize``); the wire names it."""
    if any(stage.scip_status == "solver_error" for stage in search.solver.stages):
        issues.append(solver_numerical_error_issue())


def _fixed_decimal(value: ExactRatio) -> str:
    """An exact amount with a finite decimal expansion, as the wire's ``PlannerFixedDecimal`` writes it."""
    return format(Decimal(value.numerator) / Decimal(value.denominator), "f")


def _search(
    scenario: ExactPlannerScenario,
    view: ExactPolicyView,
    *,
    checkpoint: Checkpoint | None,
    solver_time_budget_seconds: float | None = None,
    progress: ProgressReporter | None = None,
    outer: bool = False,
    seed: int | None = None,
    fine: bool = False,
    until: float | None = None,
) -> _Search:
    """Compile the view and run SCIP, the only production search engine (D-X1).

    There is no other route and no size threshold: the exhaustive oracle is a
    test instrument that production cannot reach, and SCIP's cost grows with
    the number of decisions, not with the size of the domain — and far faster
    when several brokers sell the same asset (see
    ``planner_report.build_stop_reason``). SCIP's candidate stays a proposal
    until the Decimal replay accepts it, and its statuses become a proof only
    through ``proof.conclude_with_solver``. ``fine``: the search made again (``_searched_again``).
    ``until``, on ``time.monotonic``'s clock, ends the search with the model's build counted in.
    """
    program = compile_policy_program(scenario, view, **({"outer": True} if outer else {}), **({"fine": True} if fine else {}))
    if until is not None:
        solver_time_budget_seconds = max(until - time.monotonic(), 0.0)
    solver = solve_policy_program(
        program,
        checkpoint=checkpoint,
        progress=progress,
        seed=seed,
        **({} if solver_time_budget_seconds is None else {"time_budget_seconds": solver_time_budget_seconds}),
    )
    return _Search(candidate=solver.candidate, solver=solver, program=program)
