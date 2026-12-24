"""Lexicographic SCIP search adapter for the PAC/Rebalancer planner (Step 3, Stage 3).

Takes a ``CompiledProgram`` from ``compiler.py`` and runs the cascade
``plan_score`` (or, with «Target first», ``target_distance -> wealth_loss``)
``-> operation_count -> route_priority -> canonical tie-breaks`` as a genuine
lexicographic search: solve stage *k*, freeze its optimum as a hard
constraint, then solve stage *k+1* on that face. The stage order is whatever
``compiler.build_objective_cascade`` produced from the view's own
``ordinal`` values — never re-sorted or hardcoded here.

**This module never decides anything about proof.** It returns a candidate
plus the solver's own, floating facts — per-stage statuses, bounds and gaps.
Feasibility and every published number come from ``evaluate_exact_candidate``
replay, and whether SCIP's statuses amount to a proof — ``optimal_proven``
when every stage closed at the optimum, ``infeasibility_proven`` when the
first stage closed infeasible (D-X1) — is ``proof.py``'s decision alone. That
separation is why ``SolverRunResult.outcome`` uses report vocabulary
(``reported_infeasible``, never ``infeasibility_proven``).

The search does replay its own candidates in exact arithmetic, for three
narrow jobs that need true values while it is still running. None of them
is a proof, and the planner still replays the returned candidate itself:

* **A pin never sits below the exact value.** A stage is frozen at the
  larger of SCIP's value and the exact value of the best plan so far. SCIP's
  float value can sit a hair *below* the true one, and a pin there cuts the
  best plan out of every later stage.
* **A limit does not end the search.** Stage 1 holds back a reserve
  (``stage_one_reserve_seconds``). When a stage stops on a limit with a plan
  in hand, that plan is pinned and the later stages still run inside the
  pins, each reported ``unfinished`` on the ``incumbent_face``. A plan they
  find replaces the best one only if it is at least as good, stage by stage
  in cascade order, in exact arithmetic. When stage 1 stops on the clock
  with no plan at all, the reserve pays for one more attempt at stage 1.
* **A contradiction is flagged.** At the end, the exact value of the
  returned candidate is checked against the bounds SCIP reported for every
  finished stage. A disagreement beyond SCIP's tolerance sets ``anomaly``,
  and ``proof.py`` then refuses to call the plan optimal.

**The PAC's «Target first» proves its distance twice** (``_prove_again``, release
1.5), when its largest order counts ``objectives.FINE_DISTANCE_STEPS`` steps or
more. SCIP can close that stage on a plan that is not the best. So, once both
objectives have closed, a second model with stricter settings looks for a plan
nearer to the targets than the one held, in the time left. It runs after the
named tie-breaks and before the fixed order of the decisions. None exists: the
proof stands. One exists: it is published, not proven. The time ends first: the
plan held is published, not proven.

**A search may work in rounds** (``PausableSearch``, lot PN-P1 of release 1.5).
A search stopped at its limit on an objective stage keeps its model, and a
second ``optimize()`` goes on from there. The later stages would free that
search, so for a plan shown between two rounds they run on a copy: a second
model of the same problem, with the same pins, started from the plans the
search has stored. ``solve_policy_program`` is one round with no pause, and
runs them on the search's own model.

Cancellation (Step3 §16.4 risk 1, measured 2026-09-16): a Python-thread
``interruptSolve()`` did **not** preempt ``optimize()``. The primary guard
is therefore SCIP-native ``limits/time``/``limits/nodes``, re-armed before
every stage with that stage's share of the remaining budget; the hard cancel
remains the Tool executor's process boundary. ``check_budget(checkpoint)`` is
polled only between ``optimize()`` calls — between stages, before the stage-1
retry and inside each exact replay — and is documented here as insufficient
on its own rather than quietly relied upon.

Three empirically-verified PySCIPOpt traps this module is built around
(probed against pyscipopt 6.2.1 / SCIP 10.0, not taken from documentation):

1. ``getVal(var)`` after ``freeTransform()`` silently returns the *previous*
   stage's value instead of raising. Every observation is therefore read
   immediately after its own ``optimize()``, before the next stage's
   ``freeTransform()``.
2. ``getObjVal()`` can return a finite but meaningless number when a stage
   stops on a limit with **zero** solutions (observed: ``134.0`` at
   ``status='timelimit'``, ``getNSols()==0``). ``getNSols() > 0`` is the only
   gate used here for "an incumbent exists".
3. Missing bounds are reported as ``±1e+20`` (``Model.infinity()``), not as
   ``None``/``inf``, so every bound is filtered through ``_finite_or_none``.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, field, replace
from fractions import Fraction
from typing import Literal

from pyscipopt import Model

from backend.app.logging_config import get_logger
from backend.app.services.pac_allocator.compiler import CompiledProgram, compile_policy_program
from backend.app.services.pac_allocator.constraints.pool import derive_transfer_quanta
from backend.app.services.pac_allocator.evaluation.errors import ExactReplayRejectedError
from backend.app.services.pac_allocator.evaluation.evaluator import cash_limit_overshoots, evaluate_exact_candidate, rounding_top_ups
from backend.app.services.pac_allocator.evaluation.solver_view import solver_view_objectives
from backend.app.services.pac_allocator.models import (
    CandidateActionVector,
    CandidateDecision,
    Checkpoint,
    check_budget,
)
from backend.app.services.pac_allocator.objectives import ObjectiveStage, largest_order_steps, proves_distance_twice
from backend.app.services.pac_allocator.progress import ProgressReporter, report_phase

logger = get_logger(__name__)

__all__ = [
    "DEFAULT_SOLVER_TIME_BUDGET_SECONDS",
    "ENGINE_NAME",
    "STAGE_PIN_RELATIVE_SLACK",
    "PausableSearch",
    "SolverRunResult",
    "SolverSetting",
    "SolverStageReport",
    "SolverTolerances",
    "solve_policy_program",
    "stage_one_reserve_seconds",
]

ENGINE_NAME = "SCIP"

# Fallback budget for a caller with no engine window to claim — tests and
# probes. **Not** the product budget: the Tool passes `engine_timeout_ms`
# (30 000 ms as of 2026-09-21) via
# `plan_pac_allocation(solver_time_budget_seconds=…)`, and that is the number
# that governs a user-facing plan.
#
# Historical note, because the value looks arbitrary and its old justification
# was exact but obsolete: 3.5 was tuned by the 2026-09-16 probe inside a **4 s**
# Tool envelope, where a 4 s budget produced a ~4.05-4.08 s wall and left too
# little room under a 5 s hard deadline once serialize/replay/report/cleanup
# were added. That envelope no longer exists — planner v2 raised it to 30 000 ms
# — so the number survives only as a conservative fallback, not as a measured
# optimum for today's system.
DEFAULT_SOLVER_TIME_BUDGET_SECONDS = 3.5

# From this many steps of its largest order up, the PAC runs without SCIP's aggregation separator (``_apply_engine_settings``).
# An order counts in its own steps: whole units, or cents when it is placed by amount. Measured on 22 and 23/12/2026, on
# invented requests: the separator closed the first stage on a worse plan only with large orders (the smallest PAC it misled
# reaches 472 000 steps), while switching it off slows small ones: five ETFs on two Brokers without fees, orders of 150
# steps, went from 0.66 to 9.2 s. Deposits and conversions do not count: always in cents, they would pass this number at
# 1 000 €, and slow the same shape. The Rebalancer has no threshold: it was not measured on small orders, and no cost was
# seen without the separator.
LARGE_ORDER_STEPS = 100_000

# Not an economic or policy epsilon. A stage pin must never fall below the
# exact value of the plan that produced it, and SCIP's own value is not safe
# for that. Each ``fixed_l2`` row ``residual_sq >= residual**2`` is nonlinear,
# and SCIP accepts it with an ABSOLUTE ``numerics/feastol`` (1e-6, unscaled),
# so the stage value can sit up to that much per target weight below the
# exact one: measured 474.9999988 for an exact 475, on 5 assets with 2
# brokers each. A pin there cuts equally good plans out, and in a
# path-dependent way: the final solution check accepts them, because it
# compares linear rows relatively, while the LP relaxation, which compares
# absolutely, prunes them. Hence the pin is the larger of SCIP's value and the
# exact value of the best plan (``_exact_pin_value``), plus this relative
# slack, which only covers the float rounding of that exact value. A later
# stage can still worsen a pinned one within the solver's tolerances. The
# slack is never applied to a provably integral stage (see
# ``_is_integral_stage``).
STAGE_PIN_RELATIVE_SLACK = 1e-12

# Stage codes whose expression is provably integral: ``route_priority`` sums
# ``int`` route priorities times binaries, ``operation_count`` sums binaries
# (as ``active_order_rows`` did in the old cascade, still accepted by the exact
# model), and every ``tie:*`` stage is one integer decision variable. These are pinned
# at their exact rounded value, so the lexicographic contract is exact — not
# merely tolerant — for that part of the cascade.
_INTEGRAL_STAGE_CODES = frozenset({"route_priority", "active_order_rows", "operation_count"})
_TIE_STAGE_PREFIX = "tie:"

# A stage that ended on one of these ran out of its allowance rather than
# proving anything; it is always reported ``unfinished``.
_LIMIT_STATUSES = frozenset(
    {
        "timelimit",
        "nodelimit",
        "totalnodelimit",
        "stallnodelimit",
        "gaplimit",
        "sollimit",
        "bestsollimit",
        "memlimit",
        "restartlimit",
        "userinterrupt",
        "interrupted",
        "terminate",
        "unknown",
    }
)

# The limits a paused search can go on from (``PausableSearch``): raised, a
# second ``optimize()`` carries on the same search.
_RESUMABLE_STATUSES = frozenset({"timelimit", "nodelimit"})

# The share of the budget that stage 1 leaves unused, with a cap. If stage 1
# stops on a limit with a plan, the reserve pays for the later stages, which
# refine that plan inside its pins; if it stops on the clock with no plan at
# all, the reserve pays for one more attempt at stage 1.
#
# Why 3 s at the 30 s product budget (measured 2026-10-06): after a limit,
# the later stages wanted about 3.2 s, while a 5-asset scenario with 2 brokers
# per asset finished stage 1 at 23.5 s. A 6 s reserve left that stage 24 s —
# 0.49 s from losing its proof — and the machine's ordinary load lost it.
# 3 s leaves 27 s. Under 30 s the reserve shrinks with the budget, so a short
# budget is not eaten by it.
_STAGE_ONE_RESERVE_CAP_SECONDS = 3.0
_STAGE_ONE_RESERVE_SHARE = 0.1

# After a limit, each later objective stage gets half of what is left and
# each tie-break stage all of it: there are at most five objective stages
# (two with «Target first», then ``operation_count``, ``reserve_outside_sales``
# where a declared tax has a choice of cells, and ``route_priority``),
# but there can be dozens of tie-breaks, each a single integer variable (measured: the 30
# tie-breaks of a 10-asset, 3-broker scenario took 1.85 s together). The floor
# lets SCIP at least re-check the plans it carries over before it stops.
_TAIL_OBJECTIVE_SHARE = 0.5
_TAIL_MINIMUM_SECONDS = 0.05

# How far the exact value of the returned plan may stray from a bound SCIP
# reported before it counts as a contradiction: SCIP's default
# ``numerics/feastol``, relative to the bound with a floor of 1. A search made
# again after a refusal runs finer (``_FINE_FEASIBILITY``) and is held to the
# same. The distance ``D`` inside ``plan_score`` and ``target_distance`` sums one
# squared term per target weight, each evaluated in float, so its band widens by
# one tolerance per term. Integral stages are compared exactly against the
# rounded bounds.
_BOUND_CHECK_TOLERANCE = 1e-6
# The ``numerics/feastol`` of a search made again because its plan was refused (``planner._searched_again``): SCIP's own, ten times
# finer. Its default lets a purchase of 60 000 EUR cost 6 cents more than there are, which the exact replay refuses. Never
# from the start: finer still, at 1e-9, SCIP failed in 3 questions of 192 (24/12/2026), and nobody else needs it.
_FINE_FEASIBILITY = 1e-7
#: The bound check's relative tolerance, public for the merge of the Rebalancer's seeded runs (``proof.seeded_runs_agree``).
BOUND_CHECK_TOLERANCE = _BOUND_CHECK_TOLERANCE


@dataclass(frozen=True, slots=True)
class SolverSetting:
    """One solver setting actually applied, for the wire evidence block."""

    name: str
    value: str


@dataclass(frozen=True, slots=True)
class SolverTolerances:
    """The tolerances the engine actually ran with, read back from SCIP."""

    feasibility: float
    integrality: float
    absolute_gap: float
    relative_gap: float


@dataclass(frozen=True, slots=True)
class SolverStageReport:
    """Floating facts about one cascade stage, as SCIP reported them.

    Mirrors ``schemas/pac_allocator/evidence.SolverStageEvidence`` field for field so
    ``planner_report.py`` can project it without re-deriving anything, but
    stays a plain dataclass: this module must not import wire schemas.
    ``infeasible`` is reserved for SCIP's verdict on the first, still-global
    stage; a later empty face is ``unfinished`` plus an anomaly, except in the
    fixed order (``empty_face``). A stage that
    runs after a limit is ``unfinished`` on the ``incumbent_face`` too, even
    when SCIP closes it: it closes only inside pins nobody proved.
    """

    stage: str
    objective_code: str
    ordinal: int
    status: Literal["finished", "unfinished", "infeasible"]
    scope: Literal["global", "incumbent_face"]
    sense: Literal["min"]
    primal: float | None
    dual: float | None
    absolute_gap: float | None
    relative_gap: float | None
    scip_status: str
    solving_seconds: float
    nodes: int
    # SCIP minimizes ``scale ×`` the view's objective (D2 of the step-2 plan of project 67): ``primal``, ``dual`` and
    # ``absolute_gap`` above are in SCIP's units, and the report divides them by this to publish the objective's own unit.
    scale: Fraction = Fraction(1)
    # The stage is a tie-break of the Rebalancer (``ObjectiveStage.tie_break``): a named one or one of the canonical vector.
    tie_break: bool = False
    # D4: SCIP closed the stage, but its plan was worse in exact arithmetic on what precedes the tie-breaks, so the plan of
    # the stage before stays the best one. Such a stage is reported ``unfinished``.
    rejected: bool = False
    # SLIP-P of project 67: a stage of the fixed order that SCIP found infeasible on its own face, every named stage closed
    # (``_empty_fixed_order_face``). It is reported ``unfinished``, it is no anomaly, and the stages after it never ran.
    empty_face: bool = False


@dataclass(frozen=True, slots=True)
class SolverRunResult:
    """What the search found, in the solver's own vocabulary.

    ``outcome`` is never a proof claim; ``proof.py`` alone reads one out of it:

    * ``incumbent`` — a candidate was extracted: the best plan of the cascade
      (``_take_candidate``). It still has to survive
      ``evaluate_exact_candidate`` replay before anyone may publish it.
    * ``reported_infeasible`` — SCIP closed the *first*, still-global stage
      as infeasible: that stage is reported ``infeasible`` and nothing runs
      after it. A later-stage infeasibility is an anomaly of the pins, or a
      tie-break left open (``_empty_fixed_order_face``), never a scenario
      verdict (see ``_stop_anomaly``).
    * ``no_incumbent`` — limits were exhausted before any solution existed,
      stage 1's one retry on its reserve included (``_run_stage``).

    ``anomaly`` keeps the first fact that contradicts the search: a later
    face that came back empty (but for the fixed order's, above), an
    unexpected SCIP status, a plan that failed
    its exact replay, or an exact value outside the bounds SCIP reported for
    a finished stage. With an anomaly, ``proof.py`` never concludes
    ``optimal_proven``.

    ``exact_replay_required`` exists purely so a caller cannot forget: it is
    always ``True``.
    """

    view_id: str
    outcome: Literal["incumbent", "reported_infeasible", "no_incumbent"]
    candidate: CandidateActionVector | None
    stages: tuple[SolverStageReport, ...]
    engine: str
    version: str
    settings: tuple[SolverSetting, ...]
    tolerances: SolverTolerances
    wall_seconds: float
    finished_stage_count: int
    anomaly: str | None
    #: R1-A of project 67: the ordinal of the stage that found ``candidate`` when it is the plan held for want of another,
    #: which its exact replay refused (``_take_candidate``); None when the plan held is publishable, or there is none. The
    #: planner answers «no plan» on it instead of raising. Internal: never on the wire.
    held_unpublishable_at: int | None = None
    #: The run owes a second proof (``_owes_a_second_proof``) that did not confirm its plan: ``proof.py`` never calls it proven.
    unconfirmed: bool = False
    exact_replay_required: Literal[True] = True


def _is_integral_stage(stage: ObjectiveStage) -> bool:
    return stage.integral or stage.code in _INTEGRAL_STAGE_CODES or stage.code.startswith(_TIE_STAGE_PREFIX)


def _objective_code(stage: ObjectiveStage) -> str:
    """The wire ``ObjectiveCode`` a stage reports under.

    Tie-break stages are not wire objectives — they carry the decision id
    instead, and ``planner_report.build_solver_evidence`` excludes them from
    ``ReportedFloatingSolverEvidence.stages`` (which admits only real
    ``ObjectiveCode`` values).
    """
    return stage.code


def _finite_or_none(model: Model, value: float) -> float | None:
    """SCIP reports a missing bound as ``±1e+20``, never as ``None``."""
    if value is None:
        return None
    if model.isInfinity(value) or model.isInfinity(-value):
        return None
    return float(value)


def _read_tolerances(model: Model) -> SolverTolerances:
    return SolverTolerances(
        feasibility=float(model.getParam("numerics/feastol")),
        integrality=float(model.getParam("numerics/epsilon")),
        absolute_gap=float(model.getParam("limits/absgap")),
        relative_gap=float(model.getParam("limits/gap")),
    )


def _extract_candidate(model: Model, program: CompiledProgram, sequence: int) -> CandidateActionVector:
    """Read the incumbent's decision values *now*, before any
    ``freeTransform()`` makes ``getVal`` silently stale (trap 1).

    Values are rounded because SCIP returns integer variables within
    ``numerics/epsilon`` of an integer, not exactly on it. No clamping to the
    declared bounds is applied on purpose: if a rounded value ever escaped
    its own box, that is a real anomaly and
    ``evaluate_exact_candidate`` must be allowed to say so loudly rather than
    have it silently repaired here.
    """
    quanta = {access.decision_id: round(model.getVal(program.variables.quanta[access.decision_id])) for access in program.view.decisions}
    pool = program.variables.pool
    if pool is not None:
        # The Rebalancer's transfers are read off the cash rule's balances (lot CR of project 67): its lanes are zero in SCIP.
        quanta |= derive_transfer_quanta(program.scenario.transfer_lanes, {cell: round(model.getVal(balance)) for cell, balance in pool.net.items()})
    return CandidateActionVector(
        view_id=program.view.view_id,
        candidate_id=f"solver:{program.view.view_id}:{sequence}",
        decisions=tuple(CandidateDecision(decision_id=access.decision_id, quanta=quanta[access.decision_id]) for access in program.view.decisions),
    )


def _pin_value(stage: ObjectiveStage, value: float) -> float:
    """The pin of ``stage`` from SCIP's value alone: the fallback of ``_next_pin``.

    Used only when the best plan has no exact values because it failed its
    exact replay — already an anomaly, so that plan is never called optimal.
    Otherwise ``_exact_pin_value`` sets the pin. Integral stages are pinned
    exactly (their expression cannot take a fractional value, so rounding is
    lossless). Continuous stages get ``STAGE_PIN_RELATIVE_SLACK`` — see that
    constant's comment.
    """
    if _is_integral_stage(stage):
        return float(round(value))
    return value + abs(value) * STAGE_PIN_RELATIVE_SLACK


def _unfinished_report(stage: ObjectiveStage, ordinal: int, scope: Literal["global", "incumbent_face"], scip_status: str) -> SolverStageReport:
    """A stage that never ran: no observations at all, rather than zeros."""
    return SolverStageReport(
        stage=stage.code,
        objective_code=_objective_code(stage),
        ordinal=ordinal,
        status="unfinished",
        scope=scope,
        sense="min",
        primal=None,
        dual=None,
        absolute_gap=None,
        relative_gap=None,
        scip_status=scip_status,
        solving_seconds=0.0,
        nodes=0,
        scale=stage.scale,
        tie_break=stage.tie_break,
    )


def _apply_engine_settings(program: CompiledProgram, time_budget_seconds: float, node_limit: int | None, *, seed: int | None = None) -> list[SolverSetting]:
    """Apply the settings that survive the whole run, and report only those.

    ``limits/time`` is deliberately **not** listed here: it is re-armed before
    every stage with that stage's own share of the remaining budget
    (`_stage_time_limit`), so a single value reported at the top would
    describe a configuration that was never executed. The overall budget is
    reported separately as ``time_budget``.

    Both Tools set ``expr/pow/expandmaxexponent`` to 1 (row 6 of lot CR,
    specification §16.8; the PAC since SLIP): SCIP never expands the square of
    its distance back into products after simplifying. Without it, on G5 «one
    route» with money continuous, 4 closures of 10 were «optimal» up to 0.98 €
    above a plan of the same model; with it, 10 of 10 closed on the same value.

    On large amounts traded in cents the cMIR cuts of SCIP's aggregation separator asked a yes/no variable for at least 1.001:
    the root closed on whatever plan was held, «optimal» (release 1.5). The Rebalancer always runs without it, the PAC from
    ``LARGE_ORDER_STEPS`` up.

    A second error of SCIP 10.0, seen in the Rebalancer on an ordinary taxed sale in cents (release 1.5): for the square of a
    whole-number variable, its convex handler draws a line through the two whole numbers around the relaxation's value. About
    1e-9 above a whole number, rounding takes the same one twice: the line loses its variable and says, everywhere, «the square
    is at least what it is here». Each fidelity has the cure that keeps its proofs (measured on 23/12/2026):

    * a level («Balanced»…): the residual is marked so that it never becomes the order (``objectives._rebalancer_parts``).
      Without the handler, five Assets on two Brokers with taxes lost the proof of one search in two;
    * «Target first»: ``nlhdlr/convex/enabled`` is off. With the mark, each residual has a tolerance of its own, its square
      sits further below the truth than the band, and the exact check withdrew three times as many proofs.

    A ``fine`` program runs with ``_FINE_FEASIBILITY``: a search made again after a refusal, and every model it opens.

    The PAC keeps the handler, but for its second proof (``_prove_again``). There that false line was not seen; without the
    handler the last false bound of the measured searches went away, for a reason not proven.
    """
    model = program.model
    settings = [SolverSetting(name="time_budget", value=f"{time_budget_seconds:g}")]
    if node_limit is not None:
        model.setParam("limits/nodes", node_limit)
        settings.append(SolverSetting(name="limits/nodes", value=str(node_limit)))
    if program.fine:
        model.setParam("numerics/feastol", _FINE_FEASIBILITY)
        settings.append(SolverSetting(name="numerics/feastol", value=f"{_FINE_FEASIBILITY:g}"))
    model.setParam("expr/pow/expandmaxexponent", 1)
    settings.append(SolverSetting(name="expr/pow/expandmaxexponent", value="1"))
    if program.scenario.product == "rebalancer" or largest_order_steps(program.view) >= LARGE_ORDER_STEPS:
        model.setParam("separating/aggregation/freq", -1)
        settings.append(SolverSetting(name="separating/aggregation/freq", value="-1"))
    fidelity = program.scenario.target_fidelity
    if program.second_proof or (program.scenario.product == "rebalancer" and fidelity is not None and fidelity.kind == "target_first"):
        model.setParam("nlhdlr/convex/enabled", False)
        settings.append(SolverSetting(name="nlhdlr/convex/enabled", value="false"))
    if seed is not None:
        # Lot SEEDS of project 67: one of the Rebalancer's runs, its seed on record so the run can be replayed.
        model.setParam("randomization/randomseedshift", seed)
        settings.append(SolverSetting(name="randomization/randomseedshift", value=str(seed)))
    return settings


def solve_policy_program(
    program: CompiledProgram,
    *,
    time_budget_seconds: float = DEFAULT_SOLVER_TIME_BUDGET_SECONDS,
    node_limit: int | None = None,
    checkpoint: Checkpoint | None = None,
    progress: ProgressReporter | None = None,
    seed: int | None = None,
    second_proof: bool = True,
) -> SolverRunResult:
    """Run the lexicographic cascade over ``program`` and return a candidate.

    ``seed`` sets SCIP's ``randomization/randomseedshift`` and publishes it among the settings (lot SEEDS of project 67);
    None leaves SCIP's own: the planner passes one to every run of both Tools (``planner._seeds_for``), so None comes only
    from a caller that asks for no seed.

    ``second_proof`` False leaves out the PAC's (``_prove_again``), for a caller that asks for a plan and not for a proof:
    the run is then ``unconfirmed``.

    The returned candidate is a *proposal*: it has not been checked in exact
    arithmetic and must be replayed through ``evaluate_exact_candidate``
    before any of it is published. Never raises on a solver outcome — a
    failed or limited search is data (``outcome``/``anomaly``), not an
    exception. SCIP failing inside a stage is data too once a plan is held
    (the stage reads ``solver_error``, with an anomaly); before any plan it
    raises ``SolverStageError`` (lot CR of project 67).
    """
    model = program.model
    settings = _apply_engine_settings(program, time_budget_seconds, node_limit, seed=seed)
    tolerances = _read_tolerances(model)
    started = time.monotonic()
    cascade = _Cascade(program=program, checkpoint=checkpoint, reports=[], second_proof=second_proof)
    _run_cascade(cascade, _Clock(started, time_budget_seconds), progress, node_limit=node_limit)
    return _run_result(cascade, settings, tolerances, time.monotonic() - started)


def stage_one_reserve_seconds(budget_seconds: float) -> float:
    """The seconds stage 1 leaves unused out of ``budget_seconds``.

    See ``_STAGE_ONE_RESERVE_CAP_SECONDS`` for why. Never negative: a zero
    or negative budget holds nothing back.
    """
    return max(0.0, min(_STAGE_ONE_RESERVE_CAP_SECONDS, _STAGE_ONE_RESERVE_SHARE * budget_seconds))


@dataclass(frozen=True, slots=True)
class _StageObservation:
    """What SCIP said about one stage, read right after its ``optimize()``."""

    scip_status: str
    has_solution: bool
    primal: float | None
    dual: float | None
    absolute_gap: float | None
    relative_gap: float | None
    solving_seconds: float
    nodes: int


@dataclass(slots=True)
class _SecondProof:
    """The second proof of a cascade (``_prove_again``): its model, None before it is built, and what SCIP last said of it."""

    program: CompiledProgram | None = None
    observation: _StageObservation | None = None
    #: The plan it found nearer to the targets than the one to confirm, with its exact stage values.
    better: tuple[CandidateActionVector, tuple[Fraction, ...]] | None = None


@dataclass(slots=True)
class _Cascade:
    """The state of one run of the cascade, shared by its helpers."""

    program: CompiledProgram
    checkpoint: Checkpoint | None
    reports: list[SolverStageReport]
    best: CandidateActionVector | None = None
    # The exact value of every stage on ``best``, in cascade order. ``None``
    # when there is no best plan yet, or when it failed its exact replay.
    best_values: tuple[Fraction, ...] | None = None
    # The ordinal of the stage that found ``best`` when the replay refused it (held for want of another), else None.
    held_unpublishable_at: int | None = None
    outcome: Literal["incumbent", "reported_infeasible", "no_incumbent"] = "no_incumbent"
    anomaly: str | None = None
    pending_pin: tuple[ObjectiveStage, float] | None = None
    # True from the first stage that stopped on a limit with a plan in hand.
    in_tail: bool = False
    # D4: the ordinals of the tie-break stages whose plan was rejected by the exact comparison.
    rejected: set[int] = field(default_factory=set)
    # The pins on the model so far, in cascade order: a copy of a paused search takes them all.
    pins: list[tuple[ObjectiveStage, float]] = field(default_factory=list)
    # False for a run that asks for no second proof (``solve_policy_program``).
    second_proof: bool = True
    # The second proof while it is open, and whether it confirmed the plan.
    second: _SecondProof | None = None
    confirmed: bool = False
    # What the second proof runs with, where it differs from the search: published beside the search's own settings.
    second_settings: list[SolverSetting] = field(default_factory=list)
    # The stage the cascade started from: it leaves the reserve to the later ones (``_optimize_stage``).
    first: int = 0

    def flag(self, anomaly: str) -> None:
        """Keep the first anomaly: every later fact descends from it."""
        if self.anomaly is None:
            self.anomaly = anomaly


def _observe(model: Model) -> _StageObservation:
    """Read a stage before the next ``freeTransform()`` (trap 1), gated on ``getNSols`` (trap 2)."""
    has_solution = model.getNSols() > 0
    primal = _finite_or_none(model, model.getPrimalbound()) if has_solution else None
    dual = _finite_or_none(model, model.getDualbound())
    return _StageObservation(
        scip_status=model.getStatus(),
        has_solution=has_solution,
        primal=primal,
        dual=dual,
        absolute_gap=abs(primal - dual) if primal is not None and dual is not None else None,
        relative_gap=_finite_or_none(model, model.getGap()) if has_solution else None,
        solving_seconds=float(model.getSolvingTime()),
        nodes=int(model.getNNodes()),
    )


def _exact_stage_values(cascade: _Cascade, candidate: CandidateActionVector) -> tuple[Fraction, ...] | None:
    """The exact value of every stage's expression on ``candidate``, in cascade order.

    ``None`` when the candidate fails its exact replay *as a candidate* —
    outside its own box or its view — so it has no values to pin or compare
    with. A plan that merely breaks a rule is still valid here: the planner
    decides later whether rounding explains it. A named stage takes its
    objective's exact value times the stage's scale, SCIP's own unit (D2 of the
    step-2 plan of project 67): pins and bound checks compare like with like. A
    tie-break stage is the quanta of one decision, which is all its expression is.
    The Rebalancer's money objectives are taken «as the solver sees them»
    (``evaluation.solver_view``): continuous, each posting less its reserve,
    as SCIP's model has them; the published values stay the replay's.
    """
    return _replay(cascade, candidate)[0]


def _replay(cascade: _Cascade, candidate: CandidateActionVector) -> tuple[tuple[Fraction, ...] | None, bool]:
    """``candidate``'s exact stage values (``_exact_stage_values``) and whether the plan can be published: its replay is
    feasible, or only a rounding left cash short, which top-ups repair (``evaluator.rounding_top_ups``, the planner's own
    rule). On the wide model (lot ZB) a cash limit missed by the plan's rounding, within its postings' reserves, is a note
    the planner publishes, not a refusal (``evaluator.cash_limit_overshoots``). A ``strict`` program takes neither: only a plan
    feasible as it is. One replay serves both."""
    program = cascade.program
    evaluation = evaluate_exact_candidate(program.scenario, program.view, candidate, checkpoint=cascade.checkpoint)
    if not evaluation.candidate_valid:
        return None, False
    if program.strict:
        return _stage_values(cascade, candidate, evaluation), evaluation.feasible
    try:
        # The wide model's plans may miss a cash limit by their rounding, a note the planner publishes (lot ZB, §16.16).
        if program.outer:
            cash_limit_overshoots(program.scenario, evaluation, rounding_top_ups(program.scenario, evaluation, tolerated=frozenset({"ENTRY_VALUE_WITHIN_LIMITS"})))
        else:
            rounding_top_ups(program.scenario, evaluation)
    except ExactReplayRejectedError:
        publishable = False
    else:
        publishable = True
    return _stage_values(cascade, candidate, evaluation), publishable


def _stage_values(cascade: _Cascade, candidate: CandidateActionVector, evaluation) -> tuple[Fraction, ...]:
    program = cascade.program
    # The Rebalancer's money stages as the solver sees them (row 6 of lot CR): SCIP's model keeps money continuous, each
    # posting less its reserve, so pins, D4 and the bound check compare like with like. The PAC's are the replay's own.
    value_by_code = solver_view_objectives(program.scenario, program.view, evaluation)
    quanta = {decision.decision_id: decision.quanta for decision in candidate.decisions}
    values = []
    for stage in program.objective_stages:
        if stage.code.startswith(_TIE_STAGE_PREFIX):
            values.append(Fraction(quanta[stage.code.removeprefix(_TIE_STAGE_PREFIX)]))
        else:
            ratio = value_by_code[stage.code]
            values.append(stage.scale * Fraction(ratio.numerator, ratio.denominator))
    return tuple(values)


def _take_candidate(cascade: _Cascade, candidate: CandidateActionVector, ordinal: int) -> None:
    """Make ``candidate`` the best plan, or keep the current one.

    Up to the first stage stopped by a limit, each stage's plan replaces the
    previous one, as it always has: it was found inside every earlier pin.
    After that, a plan replaces the best one only if its exact stage values
    are no worse, compared one stage at a time in cascade order; a plan that
    fails its exact replay never does.

    A plan the replay refuses, and that no rounding top-up repairs, never
    replaces a plan already held, wherever it is found (the consultant's
    «cashmax», lot CR of project 67: a tie-break's plan a cent above a cash
    maximum became the best one, and the planner raised instead of publishing
    the plan it held). It is flagged as an anomaly. Found first, it is held
    without values, like a plan that fails its replay: any publishable plan
    found later replaces it. The stage that found it is kept
    (``held_unpublishable_at``): a cascade that ends on it is «no plan» for
    the planner, never a failure (R1-A of project 67).

    A ``strict`` program is a wide one: that some of its plans cannot be paid is what it is, no anomaly. A tie-break that
    picks one is rejected like one that is worse (D4), and the plan held keeps its proof, which is about the score.
    """
    values, publishable = _replay(cascade, candidate)
    if cascade.program.strict and not publishable and cascade.best_values is not None and cascade.program.objective_stages[ordinal - 1].tie_break:
        cascade.rejected.add(ordinal)
        return
    if values is None or not publishable:
        cascade.flag(f"the plan found at stage ordinal {ordinal} failed its exact replay")
        if cascade.in_tail or cascade.best is not None:
            return
        values = None  # held for want of another, never a yardstick: any publishable plan replaces it
        cascade.held_unpublishable_at = ordinal
    elif cascade.in_tail and cascade.best_values is not None and values > cascade.best_values:
        return
    elif cascade.best_values is not None and _worse_before_tie_break(cascade.program.objective_stages, ordinal, values, cascade.best_values):
        cascade.rejected.add(ordinal)
        return
    if values is not None:
        cascade.held_unpublishable_at = None
    cascade.best = candidate
    cascade.best_values = values
    cascade.outcome = "incumbent"


def _worse_before_tie_break(stages: tuple[ObjectiveStage, ...], ordinal: int, values: tuple[Fraction, ...], best: tuple[Fraction, ...]) -> bool:
    """D4 (step-2 plan of project 67): a tie-break chooses only among plans no worse on what precedes it.

    After its pin a tie-break stage may pick a plan whose objectives, within SCIP's tolerance of the pin, are a hair worse
    in exact arithmetic. Such a plan never replaces the best one: the objectives before the tie-breaks are compared exactly,
    in order. Stages that are not tie-breaks (all the PAC's) keep the rule of the cascade.
    """
    if not stages[ordinal - 1].tie_break:
        return False
    prefix = [index for index in range(ordinal - 1) if not stages[index].tie_break]
    return tuple(values[index] for index in prefix) > tuple(best[index] for index in prefix)


def _exact_pin_value(stage: ObjectiveStage, primal: float | None, exact: Fraction) -> float:
    """The pin of ``stage``: ``_pin_value``, but never below the best plan's exact value.

    ``primal`` is SCIP's value for the stage, or ``None`` when the stage found
    no plan of its own. Integral stages stay exact; continuous ones keep the
    ``STAGE_PIN_RELATIVE_SLACK`` on top.
    """
    if _is_integral_stage(stage):
        pinned = math.ceil(exact) if primal is None else max(round(primal), math.ceil(exact))
        return float(pinned)
    anchor = float(exact) if primal is None else max(primal, float(exact))
    return anchor + abs(anchor) * STAGE_PIN_RELATIVE_SLACK


def _next_pin(cascade: _Cascade, stage: ObjectiveStage, index: int, primal: float | None) -> float:
    if cascade.best_values is None:
        # The best plan failed its exact replay, which is already an anomaly,
        # and only a finished stage gets here then: pin on SCIP's value, as before.
        return _pin_value(stage, primal)
    return _exact_pin_value(stage, primal, cascade.best_values[index])


def _stage_time_limit(cascade: _Cascade, stage: ObjectiveStage, index: int, remaining: float, reserve: float) -> float:
    if cascade.in_tail:
        share = remaining if stage.code.startswith(_TIE_STAGE_PREFIX) else remaining * _TAIL_OBJECTIVE_SHARE
        return max(share, _TAIL_MINIMUM_SECONDS)
    if index == 0 and remaining > reserve:
        return remaining - reserve
    # While stages finish, each gets everything that is left, as before.
    return remaining


def _run_stage(model: Model, stage: ObjectiveStage, limit: float, retry_limit: float | None, checkpoint: Checkpoint | None) -> _StageObservation:
    """Optimize one stage, and retry it once up to ``retry_limit`` if the clock stopped it with no plan.

    The retry is stage 1 spending its reserve. ``limits/time`` is measured
    on SCIP's solving clock, which starts again only when the problem is
    transformed again; nothing frees it in between, so the second
    ``optimize()`` carries on the same search, with the reserve as extra time.
    """
    model.setParam("limits/time", limit)
    model.setObjective(stage.expression, "minimize")
    if not _optimize(model, stage):
        return _SOLVER_ERROR
    observation = _observe(model)
    if retry_limit is not None and observation.scip_status == "timelimit" and not observation.has_solution:
        check_budget(checkpoint)
        model.setParam("limits/time", retry_limit)
        if not _optimize(model, stage):
            return _SOLVER_ERROR
        observation = _observe(model)
    return observation


def _resume_stage(model: Model, stage: ObjectiveStage, before: _StageObservation, limit: float, retry_limit: float | None, node_limit: int | None, checkpoint: Checkpoint | None) -> _StageObservation:
    """Go on with a stage a limit stopped, for ``limit`` more seconds and ``node_limit`` more nodes: the same search.

    SCIP counts both since the search began, and nothing may free the problem or set its objective again. The retry is
    ``_run_stage``'s. Then the node limit goes back to one stage's, for the stages after it.
    """
    if node_limit is not None:
        model.setParam("limits/nodes", before.nodes + node_limit)
    observation = before
    for more in (limit, retry_limit):
        if more is None or (observation is not before and (observation.scip_status != "timelimit" or observation.has_solution)):
            break
        check_budget(checkpoint)
        model.setParam("limits/time", before.solving_seconds + more)
        if not _optimize(model, stage):
            return _SOLVER_ERROR
        observation = _observe(model)
    if node_limit is not None:
        model.setParam("limits/nodes", node_limit)
    return observation


class SolverStageError(RuntimeError):
    """SCIP failed inside a stage before the cascade held any plan: nothing to publish, a defect for the administrator."""


# The settings only the second proof has (``_apply_engine_settings``); the others are the search's.
_SECOND_PROOF_SETTINGS = ("nlhdlr/convex/enabled",)

# What a search that never ran would say: ``_resume_stage`` starts it from here (``_prove_again``).
_NOT_STARTED = _StageObservation(scip_status="not_started", has_solution=False, primal=None, dual=None, absolute_gap=None, relative_gap=None, solving_seconds=0.0, nodes=0)

# A stage SCIP could not finish because it failed inside (lot CR of project 67: G5 seed 5 met «unresolved numerical
# troubles in LP» in a tie-break): no observation can be read off a model in that state.
_SOLVER_ERROR = _StageObservation(scip_status="solver_error", has_solution=False, primal=None, dual=None, absolute_gap=None, relative_gap=None, solving_seconds=0.0, nodes=0)


def _optimize(model: Model, stage: ObjectiveStage) -> bool:
    """Run SCIP on the stage; ``False`` when SCIP itself failed (its LP solver, for one).

    PySCIPOpt raises a bare ``Exception`` for any SCIP error code, so this is an isolation boundary: the failure is
    logged once, here (its class and the stage, no traceback), and becomes data, as the module promises (``solve_policy_program`` never raises on a solver
    outcome). The stage is then reported with the status ``solver_error``; ``_stop_anomaly`` flags it and the cascade
    ends on the best plan so far, which the exact replay still referees. With no plan held yet there is nothing to keep:
    ``_optimize_stage`` raises ``SolverStageError``, and the run fails as it did before.
    """
    try:
        model.optimize()
    except Exception as exc:  # noqa: BLE001 - isolation boundary: any SCIP error code, see the docstring
        # Class and stage only, as ``tool_plugins.pac_allocator.plugin._log_engine_failure`` logs: the worker never configures
        # logging, and a rendered traceback could show local values (the user's amounts).
        logger.warning("SCIP failed inside a planner stage; the cascade stops on the best plan so far", stage=stage.code, error_type=type(exc).__qualname__)
        return False
    return True


def _scope(index: int) -> Literal["global", "incumbent_face"]:
    return "global" if index == 0 else "incumbent_face"


def _stage_report(stage: ObjectiveStage, index: int, observation: _StageObservation, status: Literal["finished", "unfinished", "infeasible"], *, rejected: bool = False, empty_face: bool = False) -> SolverStageReport:
    return SolverStageReport(
        stage=stage.code,
        objective_code=_objective_code(stage),
        ordinal=index + 1,
        status=status,
        scope=_scope(index),
        sense="min",
        primal=observation.primal,
        dual=observation.dual,
        absolute_gap=observation.absolute_gap,
        relative_gap=observation.relative_gap,
        scip_status=observation.scip_status,
        solving_seconds=observation.solving_seconds,
        nodes=observation.nodes,
        scale=stage.scale,
        tie_break=stage.tie_break,
        rejected=rejected,
        empty_face=empty_face,
    )


def _not_reached(stages: tuple[ObjectiveStage, ...], after_index: int) -> list[SolverStageReport]:
    return [_unfinished_report(later, later_index + 1, "incumbent_face", "not_reached") for later_index, later in enumerate(stages[after_index + 1 :], start=after_index + 1)]


def _empty_fixed_order_face(cascade: _Cascade, stage: ObjectiveStage, scip_status: str) -> bool:
    """SLIP-P of project 67 (the consultant's rule, SLIP-0 §11): whether the stage is a tie-break of the fixed order that
    could not be applied, to leave open, rather than an anomaly.

    A plan may sit in the model only within SCIP's tolerance, by one quantum, and the exact replay accept it. The pins of the
    fixed order then inherit that quantum, and a later stage finds its face empty although the plan it holds is valid. The
    score says nothing about the fixed order, so its proof stands. Only when all of these hold:

    - the stage is a tie-break of the fixed order (``tie:``): «fewer operations» and «route priority» mean something to the
      user. Today's PAC marks no stage ``tie_break``, and keeps the anomaly;
    - SCIP said ``infeasible``: any other unexpected status is an anomaly;
    - every named stage closed at its optimum. A named tie-break that SCIP closed and the exact comparison rejected (D4)
      counts as closed: the cascade kept the plan before it, which the score's proof is about (REB-MEASURE point 1 of
      project 67, option (a), the developer's decision of 09/12/2026). A named stage cut by a limit does not;
    - the plan held passed its exact replay.
    """
    if scip_status != "infeasible" or not stage.tie_break or not stage.code.startswith(_TIE_STAGE_PREFIX):
        return False
    named_closed = all(report.status == "finished" or (report.rejected and report.tie_break) for report in cascade.reports if not report.stage.startswith(_TIE_STAGE_PREFIX))
    return named_closed and cascade.best_values is not None


def _stop_anomaly(cascade: _Cascade, stage: ObjectiveStage, index: int, scip_status: str) -> str | None:
    """Why an unfinished stage must end the cascade, or ``None`` when it may go on."""
    ordinal = index + 1
    if scip_status == "infeasible":
        # The face carved out by earlier pins came back empty. That is a
        # pin/tolerance anomaly, never a scenario verdict: the best plan so
        # far is still a valid candidate.
        previous = cascade.program.objective_stages[index - 1]
        return f"stage {stage.code!r} (ordinal {ordinal}) reported infeasible on a face that stage {previous.code!r} had already satisfied"
    if scip_status in _LIMIT_STATUSES or (cascade.in_tail and scip_status == "optimal"):
        return None
    return f"stage {stage.code!r} (ordinal {ordinal}) ended with unexpected solver status {scip_status!r}"


def _may_go_on(cascade: _Cascade, stage: ObjectiveStage, index: int, scip_status: str) -> bool:
    """Whether the cascade goes on after an unfinished stage, which puts it in the tail."""
    anomaly = _stop_anomaly(cascade, stage, index, scip_status)
    if anomaly is not None:
        cascade.flag(anomaly)
        return False
    if cascade.best_values is None:
        # No plan to refine, or one that failed its exact replay: the
        # cascade ends here, as it did before there was a tail.
        return False
    cascade.in_tail = True
    return True


def _close_stage(cascade: _Cascade, stage: ObjectiveStage, index: int, observation: _StageObservation) -> bool:
    """Report a stage that ran and queue its pin. ``False`` ends the cascade.

    A stage after a limit is never ``finished``: when SCIP closes it, it is
    closed only inside pins that were not proven, so it is reported
    ``unfinished`` on the ``incumbent_face``, with its real observations.
    """
    finished = not cascade.in_tail and observation.scip_status == "optimal" and observation.has_solution
    # Only the first, still-global stage can say anything about the scenario itself.
    verdict = index == 0 and observation.scip_status == "infeasible"
    # D4: a tie-break whose plan the exact comparison rejected is reported unfinished; the cascade goes on as after a
    # finished stage, pinned on the plan it kept.
    rejected = finished and index + 1 in cascade.rejected
    status = "unfinished" if rejected else "finished" if finished else "infeasible" if verdict else "unfinished"
    empty_face = not finished and not verdict and _empty_fixed_order_face(cascade, stage, observation.scip_status)
    cascade.reports.append(_stage_report(stage, index, observation, status, rejected=rejected, empty_face=empty_face))
    if verdict:
        # A verdict, not an interruption: no face exists for a later stage
        # to run on, so none is run and none is reported.
        cascade.outcome = "reported_infeasible"
        return False
    if empty_face:
        # The stage only, never an amount: without the anomaly this line is the one trace of it.
        logger.warning("A fixed-order tie-break found its face empty; the cascade ends on the plan it holds, its objective proof untouched", stage=stage.code, ordinal=index + 1)
    if empty_face or (not finished and not _may_go_on(cascade, stage, index, observation.scip_status)):
        cascade.reports.extend(_not_reached(cascade.program.objective_stages, index))
        return False
    cascade.pending_pin = (stage, _next_pin(cascade, stage, index, observation.primal))
    return True


def _wants_a_second_proof(program: CompiledProgram) -> bool:
    """The requests of ``proves_distance_twice``, on the prudent model: nothing the wide one returns is ever proven
    (``proof.py``)."""
    return not program.outer and proves_distance_twice(program.scenario, program.view)


def _owes_a_second_proof(cascade: _Cascade) -> bool:
    """Whether ``cascade``, at the fixed order of the decisions, would call its plan proven and must prove the distance again
    first. Only the objectives count: a tie-break may stay open without touching the proof."""
    if not cascade.second_proof or cascade.confirmed or not _wants_a_second_proof(cascade.program):
        return False
    # A plan its own bounds contradict is not proven already: this check is the last one's, made early.
    _flag_contradicted_bounds(cascade)
    closed = all(report.status == "finished" for stage, report in zip(cascade.program.objective_stages, cascade.reports, strict=False) if not stage.tie_break)
    return cascade.anomaly is None and cascade.best_values is not None and closed


def _prove_again(cascade: _Cascade, clock: _Clock, node_limit: int | None) -> Literal["confirmed", "better", "refused", "open"]:
    """Look, in the time left, for a plan nearer to the targets than the one held, which the cascade closed its objectives on.

    Why (measured on 23/12/2026, invented PACs of 300 to 3 000 € in cents, journal ``01_planner/notes/diagnosi-prova-falsa.md``):
    a relaxation can come back a hair too high, and the distance closes on a worse plan. In thousandths
    (``objectives._DISTANCE_UNITS``) three known searches still did, by up to 0.14 €. The settings that stopped it, finer units
    and no convex handler, cost too much for a whole search, and are not sound by construction either: one search with them
    closed on a plan 0.66 € worse. Asked only whether a nearer plan exists, on a model of their own, they confirmed 5 of 1 540
    plans made worse on purpose, each 1.2 cents from the best: that one spent a last cent the model keeps for the rounding of
    the cash, and the search alone is as prudent. None of the known false proofs passed both.

    The plan's exact distance is SCIP's objective limit, so «infeasible» means that no plan is nearer. ``open``: the clock or
    another limit stopped it; ``cascade.second`` keeps the model, and a second call goes on from there. ``refused``: the nearer
    plan fails its exact replay, so the plan held stays, not proven.
    """
    # ``proof.py`` reads this module, so its rule for «equal» values is imported here.
    from backend.app.services.pac_allocator.proof import seeded_runs_agree  # noqa: PLC0415

    program = cascade.program
    main = program.objective_stages[0]
    held = cascade.best_values[0] / main.scale
    if cascade.second is None:
        cascade.second = _SecondProof()
    second = cascade.second
    if clock.remaining() <= _TAIL_MINIMUM_SECONDS:
        return "open"
    if second.program is None:
        second.program = compile_policy_program(program.scenario, program.view, second_proof=True, fine=program.fine)
        stage = second.program.objective_stages[0]
        applied = _apply_engine_settings(second.program, clock.budget, node_limit, seed=program.model.getParam("randomization/randomseedshift"))
        cascade.second_settings = [SolverSetting(name=f"second_proof/{setting.name}", value=setting.value) for setting in applied if setting.name in _SECOND_PROOF_SETTINGS]
        cascade.second_settings.append(SolverSetting(name="second_proof/distance_units", value=str(stage.units)))
        second.program.model.setObjective(stage.expression, "minimize")
        second.program.model.setObjlimit(float(held * stage.scale))
    stage = second.program.objective_stages[0]
    remaining = clock.remaining()
    if remaining <= _TAIL_MINIMUM_SECONDS:
        return "open"
    observation = _resume_stage(second.program.model, stage, second.observation or _NOT_STARTED, remaining, None, node_limit, cascade.checkpoint)
    second.observation = observation
    nearer = refused = False
    if observation.has_solution:
        candidate = _extract_candidate(second.program.model, second.program, 1)
        values, publishable = _replay(cascade, candidate)
        found = None if values is None else values[0] / main.scale
        nearer = found is not None and found < held and not seeded_runs_agree(held, found, found, band=Fraction(stage.band) / stage.scale)
        refused = values is None or (nearer and not publishable)
        if nearer and publishable:
            second.better = (candidate, values)
    if observation.scip_status not in ("optimal", "infeasible"):
        return "open"
    return "refused" if refused else "better" if nearer else "confirmed"


def _second_report(cascade: _Cascade, status: Literal["finished", "unfinished"]) -> SolverStageReport:
    """The distance's report after a second proof that did not confirm it, in the main model's units: its bound is the second
    proof's, since the first one's is the bound in doubt; without one, there is none."""
    first, second = cascade.reports[0], cascade.second
    seen = second.observation
    if seen is None:
        return replace(first, status=status, dual=None, absolute_gap=None, relative_gap=None, scip_status="budget_exhausted")
    main = cascade.program.objective_stages[0]
    rescaled = float(main.scale / second.program.objective_stages[0].scale)
    primal = first.primal if second.better is None else float(second.better[1][0]) if seen.primal is None else seen.primal * rescaled
    dual = None if seen.dual is None else min(seen.dual * rescaled, primal)
    return replace(
        first,
        status=status,
        primal=primal,
        dual=dual,
        absolute_gap=None if dual is None else primal - dual,
        relative_gap=None if second.better is None else seen.relative_gap,
        scip_status=seen.scip_status,
        solving_seconds=first.solving_seconds + seen.solving_seconds,
        nodes=first.nodes + seen.nodes,
    )


def _hold_the_better_plan(cascade: _Cascade) -> None:
    cascade.best, cascade.best_values = cascade.second.better


def _start_again_from_the_better_plan(cascade: _Cascade, clock: _Clock, node_limit: int | None) -> None:
    """The second proof closed on a nearer plan: it is the plan now, never proven, since the search that called another one
    the best was wrong. The objective after the distance and the tie-breaks run again on it, with the usual settings and a
    model of their own, given this plan: the pins of the old one can keep it out."""
    program, report = cascade.program, _second_report(cascade, "finished")
    logger.warning("A second proof found a better plan than the one a search had closed on; it is published, not proven")
    cascade.flag("a second proof of the first stage found a better plan than the one it had closed on")
    _hold_the_better_plan(cascade)
    fresh = compile_policy_program(program.scenario, program.view, fine=program.fine)
    _apply_engine_settings(fresh, clock.budget, node_limit, seed=program.model.getParam("randomization/randomseedshift"))
    _offer_stored_plans(cascade.second.program.model, fresh.model)
    cascade.program, cascade.second, cascade.first, cascade.in_tail = fresh, None, 1, False
    cascade.reports[:] = [report]
    cascade.pins.clear()
    cascade.rejected.clear()
    stage = fresh.objective_stages[0]
    cascade.pending_pin = (stage, _exact_pin_value(stage, None, cascade.best_values[0]))


def _leave_unproven(cascade: _Cascade) -> None:
    """The time ended with the second proof still open: the plan held, or the nearer one it found, is the best found. Neither
    objective is closed. The plan held has had the tie-breaks the reader sees; a nearer one has not, and the finishing pass
    (``refinement``) redoes only what serves its orders."""
    stages, count = cascade.program.objective_stages, len(cascade.reports)
    better = cascade.second.better is not None
    distance = _second_report(cascade, "unfinished")
    # The later objectives were valued on the plan held: with another plan their numbers say nothing.
    # Otherwise they stand, unfinished as after any stage a limit left open: «rejected» is said only while the proof holds.
    later = _not_reached(stages[:count], 0) if better else [replace(report, status="unfinished", rejected=False) for report in cascade.reports[1:]]
    if better:
        _hold_the_better_plan(cascade)
    cascade.reports[:] = [distance, *later, *_not_reached(stages, count - 1)]
    cascade.in_tail = True


def _outside_reported_bounds(report: SolverStageReport, value: Fraction, stage: ObjectiveStage) -> bool:
    if _is_integral_stage(stage):
        below = report.dual is not None and value < math.ceil(report.dual - _BOUND_CHECK_TOLERANCE)
        above = report.primal is not None and value > round(report.primal)
        return below or above
    # The band the stage declares from its quadratic rows (D3): today's `fixed_l2` declares one tolerance per target weight.
    extra = stage.band
    below = report.dual is not None and value < Fraction(report.dual) - Fraction(_BOUND_CHECK_TOLERANCE * max(stage.units, abs(report.dual)) + extra)
    above = report.primal is not None and value > Fraction(report.primal) + Fraction(_BOUND_CHECK_TOLERANCE * max(stage.units, abs(report.primal)) + extra)
    return below or above


def score_against_bounds(program: CompiledProgram, result: SolverRunResult, candidate: CandidateActionVector) -> Literal["inside", "below", "above"]:
    """Where ``candidate``'s exact score lies against the bounds SCIP closed it on in ``result``, by the rule the search uses
    for its own plans (``_outside_reported_bounds``). Every stage before the tie-breaks counts; one that is above decides.

    A closed score proves a value, not a plan: a plan ``inside`` has it too, one ``below`` refutes it.
    """
    values = _exact_stage_values(_Cascade(program=program, checkpoint=None, reports=[]), candidate)
    if values is None:
        return "above"
    below = False
    for report in result.stages:
        value, stage = values[report.ordinal - 1], program.objective_stages[report.ordinal - 1]
        if not report.tie_break and _outside_reported_bounds(report, value, stage):
            if report.primal is not None and value > Fraction(report.primal):
                return "above"
            below = True
    return "below" if below else "inside"


def _flag_contradicted_bounds(cascade: _Cascade) -> None:
    """Flag the first finished stage whose bounds the returned plan's exact value contradicts.

    Silent when there is no exact value to check. Tie-break stages are
    skipped: their value is one decision's quanta, read straight off the plan.
    """
    if cascade.best is None or cascade.best_values is None:
        return
    stages = cascade.program.objective_stages
    for report in cascade.reports:
        if report.status != "finished" or report.stage.startswith(_TIE_STAGE_PREFIX):
            continue
        if _outside_reported_bounds(report, cascade.best_values[report.ordinal - 1], stages[report.ordinal - 1]):
            cascade.flag(f"stage {report.stage!r} (ordinal {report.ordinal}): the exact value of the returned plan lies outside the bounds the solver reported")
            return


@dataclass(frozen=True, slots=True)
class _Clock:
    """One round's time: when it started and its budget."""

    started: float
    budget: float

    def remaining(self) -> float:
        return self.budget - (time.monotonic() - self.started)


@dataclass(frozen=True, slots=True)
class _Pause:
    """Where a pausable cascade stopped: an objective stage at its limit, and what SCIP last said of it (None when the
    round's time was over before the stage started)."""

    index: int
    observation: _StageObservation | None


def _add_pin(cascade: _Cascade, pinned_stage: ObjectiveStage, pinned_value: float) -> None:
    # A stage with no variable (SLIP of project 67: the routes' priority of a Rebalancer with no route) has one value
    # whatever the plan: nothing to pin, and SCIP refuses a constant as a row.
    if not isinstance(pinned_stage.expression, (int, float)):
        cascade.program.model.addCons(pinned_stage.expression <= pinned_value, name=f"pin:{pinned_stage.code}")
    cascade.pins.append((pinned_stage, pinned_value))


def _optimize_stage(cascade: _Cascade, index: int, remaining: float, reserve: float, resumed: _Pause | None, node_limit: int | None) -> _StageObservation:
    """Run stage ``index`` inside the pin of the one before, or go on with it when ``resumed`` says what SCIP last reached."""
    model = cascade.program.model
    stage = cascade.program.objective_stages[index]
    if cascade.pending_pin is not None:
        model.freeTransform()
        _add_pin(cascade, *cascade.pending_pin)
        cascade.pending_pin = None
    before = None if resumed is None else resumed.observation
    # A resumed stage leaves the reserve whatever its rank, for the stages after it, as stage 1 does; so does the stage the
    # cascade starts again from on a better plan (``_start_again_from_the_better_plan``).
    leaves_reserve = index == cascade.first or before is not None
    limit = _stage_time_limit(cascade, stage, 0 if leaves_reserve else index, remaining, reserve)
    retry_limit = remaining if leaves_reserve and limit < remaining else None
    if before is None:
        observation = _run_stage(model, stage, limit, retry_limit, cascade.checkpoint)
    else:
        observation = _resume_stage(model, stage, before, limit, retry_limit, node_limit, cascade.checkpoint)
    if observation is _SOLVER_ERROR and cascade.best is None:
        # No plan to fall back on: the run fails as it did before (``execution_failed``), rather than reading as «no
        # plan within the time limit», which would tell the user to raise a budget that is not the cause.
        raise SolverStageError(f"SCIP failed inside stage {stage.code!r} before holding any plan")
    return observation


def _settle_the_proof(cascade: _Cascade, clock: _Clock, progress: ProgressReporter | None, index: int, node_limit: int | None, pausable: bool) -> tuple[bool, _Pause | None]:
    """Prove the distance again and act on the answer: whether the cascade goes on with the fixed order of the decisions, from
    ``index``, and, when it does not, where it paused (None: it ended)."""
    verdict = _prove_again(cascade, clock, node_limit)
    if verdict == "open":
        seen = cascade.second.observation
        if pausable and (seen is None or seen.scip_status in _RESUMABLE_STATUSES):
            return False, _Pause(index, None)
        _leave_unproven(cascade)
        return False, None
    if verdict == "better":
        _start_again_from_the_better_plan(cascade, clock, node_limit)
        return False, _run_cascade(cascade, clock, progress, first=cascade.first, node_limit=node_limit)
    if verdict == "refused":
        cascade.flag("the plan the second proof found failed its exact replay")
    cascade.confirmed, cascade.second = verdict == "confirmed", None
    return True, None


def _run_cascade(cascade: _Cascade, clock: _Clock, progress: ProgressReporter | None, *, first: int = 0, resumed: _Pause | None = None, node_limit: int | None = None, pausable: bool = False) -> _Pause | None:
    """Run the cascade on its program's model, from stage ``first`` on.

    ``pausable`` stops it at the first objective stage a limit cut, with the model as SCIP left it, and returns where;
    ``resumed`` is that stop, to go on from it with ``node_limit`` more nodes. None is a cascade that ended.
    """
    stages = cascade.program.objective_stages
    reserve = stage_one_reserve_seconds(clock.budget)
    # The second proof comes after the tie-breaks the reader sees (fewer operations: 0.2 s at most in 95 searches of 100), and
    # before the fixed order of the decisions, which only chooses the same plan every time and may take many seconds.
    fixed_order = next((index for index, stage in enumerate(stages) if stage.code.startswith(_TIE_STAGE_PREFIX)), len(stages))
    # V2 (project 67): the phase ``search`` counts the named stages only; the canonical vector is one stage per decision.
    named_total = sum(1 for stage in stages if not stage.code.startswith(_TIE_STAGE_PREFIX))

    for index, stage in enumerate(stages[first:], start=first):
        # Cooperative polling happens between stages only; it cannot preempt a
        # running optimize() (module docstring, Step3 §16.4 risk 1).
        check_budget(cascade.checkpoint)
        # And so does the phase report (V2): between stages, never from inside SCIP.
        if index < named_total:
            report_phase(progress, "search", index + 1, named_total)
        if index == fixed_order and _owes_a_second_proof(cascade):
            goes_on, pause = _settle_the_proof(cascade, clock, progress, index, node_limit, pausable)
            if not goes_on:
                return pause
        may_pause = pausable and not stage.tie_break
        here = resumed if resumed is not None and resumed.index == index else None
        # Read once, before the pin is added: a second reading could hand SCIP a limit below zero.
        remaining = clock.remaining()
        if remaining <= 0.0:
            if may_pause:
                return here or _Pause(index, None)
            cascade.reports.append(_unfinished_report(stage, index + 1, _scope(index), "budget_exhausted"))
            continue
        observation = _optimize_stage(cascade, index, remaining, reserve, here, node_limit)
        if may_pause and observation.scip_status in _RESUMABLE_STATUSES:
            return _Pause(index, observation)
        if observation.has_solution:
            _take_candidate(cascade, _extract_candidate(cascade.program.model, cascade.program, index + 1), index + 1)
        if not _close_stage(cascade, stage, index, observation):
            break

    _flag_contradicted_bounds(cascade)
    return None


def without_model(program: CompiledProgram) -> CompiledProgram:
    """``program`` as its reports still need it, once its search is over: scales, bands and codes, and no SCIP model, whose
    memory goes with the last program that holds it."""
    stages = tuple(replace(stage, expression=0.0) for stage in program.objective_stages)
    return replace(program, model=None, variables=None, objective_stages=stages)


def _run_result(cascade: _Cascade, settings: list[SolverSetting], tolerances: SolverTolerances, wall_seconds: float) -> SolverRunResult:
    return SolverRunResult(
        view_id=cascade.program.view.view_id,
        outcome=cascade.outcome,
        candidate=cascade.best,
        stages=tuple(cascade.reports),
        engine=ENGINE_NAME,
        version=str(cascade.program.model.version()),
        settings=(*settings, *cascade.second_settings),
        tolerances=tolerances,
        wall_seconds=wall_seconds,
        finished_stage_count=sum(1 for report in cascade.reports if report.status == "finished"),
        anomaly=cascade.anomaly,
        held_unpublishable_at=cascade.held_unpublishable_at,
        unconfirmed=_wants_a_second_proof(cascade.program) and not cascade.confirmed,
    )


class PausableSearch:
    """One search that works a round at a time and keeps its model in between (lot PN-P1 of release 1.5).

    ``run_round`` goes on with the first objective stage not closed yet: the score, or the stage of the «Target first»
    chain the limit cut, or its second proof (``_not_confirmed_yet``). While it stops at its limit the search stays ``open``,
    and the round's plan gets the later stages on a copy (``_finish_on_a_copy``). Once the objective stages close, the rest of
    the cascade runs on the search's own model, as in ``solve_policy_program``: that answer is final. A tie-break cut by a
    limit does not keep a search open, since it does not touch the proof.

    From a round to the next, SCIP's bound never falls and the plan never gets worse in exact arithmetic: a round that
    stops keeps the plan already shown unless its own is at least as good, stage by stage. Only a round that closes every
    stage publishes SCIP's own optimum whatever came before, equal to it within SCIP's tolerance.

    SCIP counts its time and its nodes since the search began, so each round adds its share to them, and the stage's
    report carries the whole.
    """

    def __init__(self, program: CompiledProgram, *, node_limit: int | None = None, seed: int | None = None, checkpoint: Checkpoint | None = None) -> None:
        self.program = program
        #: The nodes one round may add, read at every round; None for no limit.
        self.node_limit = node_limit
        self.open = True
        self._seed = seed
        self._checkpoint = checkpoint
        self._rounds = 0
        self._wall_seconds = 0.0
        self._pause: _Pause | None = None
        #: The cascade on the search's own model: the stages it closed, never the tail's.
        self._cascade = _Cascade(program=program, checkpoint=checkpoint, reports=[])
        #: The plan the last round returned and its exact stage values: never its cascade, which would keep the copy alive.
        self._shown: tuple[CandidateActionVector | None, tuple[Fraction, ...] | None] = (None, None)

    def run_round(self, time_budget_seconds: float, *, progress: ProgressReporter | None = None) -> SolverRunResult:
        """Search for one more round and return the plan so far, a proposal as ``solve_policy_program``'s."""
        if not self.open:
            raise RuntimeError("a search that closed has no further round")
        clock = _Clock(time.monotonic(), time_budget_seconds)
        self._rounds += 1
        settings = _apply_engine_settings(self.program, time_budget_seconds, self.node_limit, seed=self._seed)
        if self._rounds > 1:
            settings.append(SolverSetting(name="rounds", value=str(self._rounds)))
        # A round that fails leaves a model nobody can go on from.
        self.open = False
        self._pause = _run_cascade(self._cascade, clock, progress, first=0 if self._pause is None else self._pause.index, resumed=self._pause, node_limit=self.node_limit, pausable=True)
        published = self._cascade if self._pause is None else self._not_confirmed_yet() if self._cascade.second is not None else self._finish_on_a_copy(self._pause, clock, progress)
        if self._pause is None:
            self._keep_a_better_shown_plan()
        self._shown = (published.best, published.best_values)
        self.open = self._pause is not None
        self._wall_seconds += time.monotonic() - clock.started
        return _run_result(published, settings, _read_tolerances(self.program.model), self._wall_seconds)

    def show(self, candidate: CandidateActionVector) -> None:
        """The caller shows ``candidate`` in place of the round's plan, which it finished with the orders held
        (``refinement``): the next round keeps it unless its own plan is at least as good."""
        self._shown = (candidate, _exact_stage_values(self._cascade, candidate))

    def release(self) -> None:
        """Let the model of a closed search go: nobody works on it again."""
        if self.open:
            raise RuntimeError("an open search still needs its model")
        self.program = without_model(self.program)
        self._cascade = _Cascade(program=self.program, checkpoint=self._checkpoint, reports=[])

    def _keep_a_better_shown_plan(self) -> None:
        """A last round a limit cut in its tie-breaks may end on a plan worse than the one already shown: that one stays."""
        cascade, (best, values) = self._cascade, self._shown
        if values is None or all(report.status == "finished" for report in cascade.reports):
            return
        if cascade.best_values is None or values < cascade.best_values:
            cascade.best, cascade.best_values, cascade.outcome, cascade.held_unpublishable_at = best, values, "incumbent", None

    def _not_confirmed_yet(self) -> _Cascade:
        """The round's plan when its time ended in the second proof, which the next round goes on with (``_prove_again``)."""
        published = replace(self._cascade, reports=list(self._cascade.reports))
        _leave_unproven(published)
        best, values = self._shown
        if values is not None and values < published.best_values:
            published.best, published.best_values = best, values
        return published

    def _finish_on_a_copy(self, pause: _Pause, clock: _Clock, progress: ProgressReporter | None) -> _Cascade:
        """The round's plan, with the stages after the paused one run on a second model of the same problem.

        They pin and free the model they run on, which would end the paused search. The copy takes the search's pins and
        the plans SCIP would keep if the search were freed (``limits/maxorigsol``), so it starts where the search's own
        model would (measured on 19/11/2026: the same plan in 15 pauses of 15).
        """
        paused = self._cascade
        copy = compile_policy_program(paused.program.scenario, paused.program.view, outer=paused.program.outer, fine=paused.program.fine)
        # The copy's own stages from here on: an expression of the search's model inside the copy crashes SCIP.
        stage = copy.objective_stages[pause.index]
        _apply_engine_settings(copy, clock.budget, self.node_limit, seed=self._seed)
        tail = _Cascade(program=copy, checkpoint=self._checkpoint, reports=list(paused.reports), best=paused.best, best_values=paused.best_values, held_unpublishable_at=paused.held_unpublishable_at, outcome=paused.outcome, anomaly=paused.anomaly)
        for (_stage, value), copied in zip(paused.pins, copy.objective_stages, strict=False):
            _add_pin(tail, copied, value)
        best, values = self._shown
        if values is not None:
            # The plan already shown stays unless this round's is at least as good (``_take_candidate``'s rule in the tail).
            tail.best, tail.best_values, tail.outcome, tail.held_unpublishable_at, tail.in_tail = best, values, "incumbent", None, True
        if pause.observation is None:
            tail.reports.append(_unfinished_report(stage, pause.index + 1, _scope(pause.index), "budget_exhausted"))
        else:
            if pause.observation.has_solution:
                _take_candidate(tail, _extract_candidate(paused.program.model, paused.program, pause.index + 1), pause.index + 1)
                _offer_stored_plans(paused.program.model, copy.model)
            if not _close_stage(tail, stage, pause.index, pause.observation):
                return tail
        _run_cascade(tail, clock, progress, first=pause.index + 1)
        return tail


def _offer_stored_plans(source: Model, target: Model) -> None:
    """Give ``target``, a copy of ``source``'s problem, the plans SCIP would keep if ``source`` were freed, best first."""
    names = [variable.name for variable in source.getVars()]
    variables = dict(zip(names, source.getVars(), strict=True))
    copied = target.getVars()
    for stored in source.getSols()[: source.getParam("limits/maxorigsol")]:
        solution = target.createSol()
        for variable in copied:
            target.setSolVal(solution, variable, source.getSolVal(stored, variables[variable.name]))
        target.addSol(solution)
