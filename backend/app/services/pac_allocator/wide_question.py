"""Is there a plan better than the one a search closed on? The question asked of the wide model before a plan is called proven
(lot PN-RISERVA of release 1.5, plan §9.72).

The prudent model keeps a minor unit for every posting that could round against the plan. When a plan's own amounts are round
that unit is not needed, but the model keeps it all the same: with exactly the money for 200 shares it held 199, and called
them proven. The wide model holds every plan the exact replay can accept, and some it refuses. So, once a search has closed:

* the wide model finds nothing better: the plan is proven, for both models;
* it finds a better plan that can be paid as it is: that is the plan now, and the question is asked again of it;
* it finds one the replay refuses: the question is asked once more with a finer tolerance (``CompiledProgram.fine``), and if
  the answer is another refusal the plan stays, not proven;
* it finds one it takes for better, and that is worth no more than the plan held: the finer question too, since a plan that is
  really better may stand behind it (``_read_the_answer``), and the plan stays, not proven, if the finer one says the same;
* the time ends first: the plan stays, not proven, and the next round goes on with the question.

«Better» is by ``WIDE_QUESTION_THRESHOLD`` of the first stage at least, and the first stage only: the score, or the distance of
«Target first». The money lost that follows the distance is never asked about, but for a plan the question changed, whose later
stages all run again on the wide model.

The run has given its plan and its vote before it asks (``planner._answered``): the question can cost the word «proven», never
the plan.
"""

from __future__ import annotations

import time
from dataclasses import replace
from fractions import Fraction
from typing import Literal

from pyscipopt import Model

from backend.app.logging_config import get_logger
from backend.app.services.pac_allocator.compiler import CompiledProgram, compile_policy_program
from backend.app.services.pac_allocator.evaluation.evaluator import Checkpoint
from backend.app.services.pac_allocator.evaluation.solver_view import posting_reserves
from backend.app.services.pac_allocator.models.decisions import CandidateActionVector
from backend.app.services.pac_allocator.objectives import proves_distance_twice
from backend.app.services.pac_allocator.planner_composition import _Search
from backend.app.services.pac_allocator.planner_report import build_stop_reason
from backend.app.services.pac_allocator.solver import (
    _NOT_STARTED,
    _RESUMABLE_STATUSES,
    _TAIL_MINIMUM_SECONDS,
    BOUND_CHECK_TOLERANCE,
    SolverRunResult,
    SolverStageReport,
    _apply_engine_settings,
    _Cascade,
    _Clock,
    _exact_pin_value,
    _exact_stage_values,
    _extract_candidate,
    _not_reached,
    _read_tolerances,
    _replay,
    _resume_stage,
    _run_cascade,
    _run_result,
    _StageObservation,
    score_against_bounds,
    without_model,
)

logger = get_logger(__name__)

#: A plan is better only by this much of the first stage: a thousandth of a euro of the score, a tenth of a cent. Below it the
#: wide model mostly moves a cent from an account to another. A share kept out weighs less in the score as the money grows (0.005
#: with 40 000 EUR), so a whole cent would have left the defect there (measured on 24/12/2026).
WIDE_QUESTION_THRESHOLD = Fraction(1, 1000)

WIDE_QUESTION_EVENT = "Planner asked the wide model for a better plan"


def wide_model_holds_more(search: _Search) -> bool:
    """Whether the wide model can hold a plan the prudent one of ``search`` does not: a posting that can round, or a tax paid by
    several cells, whose rows differ too. Otherwise the two are the same model, and its proof is already the wide one's."""
    program = search.program
    return not program.outer and (bool(program.facts.shared_tax_steps) or any(reserve.numerator for reserve in posting_reserves(program.scenario).values()))


class WideQuestion:
    """The question about one closed ``search``, which goes on from a round to the next while it is ``open``."""

    def __init__(self, search: _Search, *, seed: int | None = None, checkpoint: Checkpoint | None = None) -> None:
        #: The search asked about, without its model: the memory is the whole job's, and the question brings a model of its own.
        self.search = replace(search, program=without_model(search.program), doubt=None)
        #: Whether the plan held came from the question.
        self.swapped = False
        self.exit: Literal["confirmed", "refused", "failed"] | None = None
        self._held = search.candidate
        self._fine = search.program.fine
        self._seed = seed
        self._checkpoint = checkpoint
        self._seconds = 0.0
        # The model being asked, what SCIP last said of it, the held plan's first stage in its units, how much is «better» and
        # how far SCIP's own value of a plan may be from the exact one.
        self._program: CompiledProgram | None = None
        self._observation: _StageObservation | None = None
        self._value = self._threshold = self._tolerance = Fraction(0)
        # The values of the plan the question changed to, by the variable's name, and the stages after the first run on it.
        self._stored: dict[str, float] = {}
        self._finished: _Search | None = None

    @property
    def open(self) -> bool:
        """Whether more time could still say something: the question itself, or the stages after it on a changed plan."""
        return self.exit is None or (self.exit != "failed" and self.swapped and not self._stages_closed())

    @property
    def leaves_tie_breaks(self) -> bool:
        """Whether a limit cut the plan's tie-breaks, for the finishing pass (``refinement``)."""
        ran = self._finished if self.swapped else self.search
        return ran is None or build_stop_reason(ran.solver) != "completed"

    @property
    def bound(self) -> Fraction | None:
        """What the question proved of the first stage, in the unit of its value: no plan is below. None before it has."""
        if self.exit != "confirmed":
            return None
        return max(Fraction(0), (self._value - self._threshold) / Fraction(self._program.objective_stages[0].scale))

    def ask(self, until: float) -> None:
        """Ask until the clock (``time.monotonic``) says ``until``."""
        started = time.monotonic()
        while self.exit is None and until - time.monotonic() > _TAIL_MINIMUM_SECONDS:
            if self._program is None:
                self._build(until - started)
            left = until - time.monotonic()
            if left <= _TAIL_MINIMUM_SECONDS:
                break
            self._observation = _resume_stage(self._program.model, self._program.objective_stages[0], self._observation or _NOT_STARTED, left, None, None, self._checkpoint)
            if self._observation.scip_status in _RESUMABLE_STATUSES:
                break
            self._read_the_answer()
        if self.exit in ("confirmed", "refused") and self.swapped and not self._stages_closed() and until - time.monotonic() > _TAIL_MINIMUM_SECONDS:
            self._run_the_later_stages(until)
        self._seconds += time.monotonic() - started
        logger.info(WIDE_QUESTION_EVENT, seed=self._seed, exit=self.exit or "open", changed_plan=self.swapped, finer=self._fine, seconds=round(self._seconds, 3))

    def hold(self, candidate: CandidateActionVector) -> None:
        """The plan shown is ``candidate``, the held one with its tie-breaks finished: the next round goes on from it."""
        if self.swapped:
            self._held, self._stored = candidate, {}
            return
        self.search = replace(self.search, candidate=candidate, same_score=score_against_bounds(self.search.program, self.search.solver, candidate) == "inside")
        self._held = candidate

    def answer(self) -> _Search:
        """The search to publish after the question: its plan, and reports that say no more than the wide model does."""
        doubt = "refused" if self.exit == "refused" else None
        if self.swapped:
            if self._finished is not None:
                return replace(self._finished, doubt=doubt)
            solver, stages = self.search.solver, self.search.program.objective_stages
            return replace(self.search, candidate=self._held, solver=replace(solver, candidate=self._held, stages=(self._first_report(), *_not_reached(stages, 0))), program=replace(self.search.program, outer=True, strict=True), same_score=False, doubt=doubt)
        if self.exit == "confirmed":
            return self.search
        reports = [self._first_report(), *self.search.solver.stages[1:]]
        if self.exit != "refused":
            # Nothing is closed while the first stage is not, as after a second proof left open (``solver._leave_unproven``).
            reports[1:] = [replace(report, status="unfinished", rejected=False) for report in reports[1:]]
        return replace(self.search, solver=replace(self.search.solver, stages=tuple(reports)), doubt=doubt)

    def _build(self, budget: float) -> None:
        scenario, view = self.search.program.scenario, self.search.program.view
        # A PAC whose distance is proven twice gives the question the same finer units and settings (``solver._prove_again``).
        self._program = program = compile_policy_program(scenario, view, outer=True, strict=True, fine=self._fine, second_proof=proves_distance_twice(scenario, view))
        _apply_engine_settings(program, budget, None, seed=self._seed)
        stage = program.objective_stages[0]
        self._value = _exact_stage_values(self._state(program), self._held)[0]
        tolerance = Fraction(BOUND_CHECK_TOLERANCE) * max(Fraction(stage.units), abs(self._value)) + Fraction(stage.band)
        self._tolerance, self._threshold = tolerance, max(WIDE_QUESTION_THRESHOLD * Fraction(stage.units), tolerance)
        self._observation = None
        program.model.setObjective(stage.expression, "minimize")
        program.model.setObjlimit(float(self._value - self._threshold))

    def _state(self, program: CompiledProgram) -> _Cascade:
        return _Cascade(program=program, checkpoint=self._checkpoint, reports=[])

    def _read_the_answer(self) -> None:
        """SCIP ended: settle the question, or make ready the next one."""
        if self._observation.scip_status == "infeasible":
            self._settle("confirmed")
            return
        if self._observation.scip_status != "optimal":
            self._settle("failed")
            return
        program = self._program
        candidate = _extract_candidate(program.model, program, 1)
        values, payable = _replay(self._state(program), candidate)
        # The threshold first: a plan this close is not a better one, whatever the replay says of it. But SCIP breaks the row of a
        # square by a millionth of its side: where it took that plan for much better, it stopped before a real one it may have
        # seen next (0.0034 of score, on a third of the seeds of one request). With the finer tolerance it goes on to it; if even then
        # it takes the plan for much better, nothing is confirmed.
        close = values is not None and self._value - values[0] < self._threshold
        if close and self._value - Fraction(self._observation.primal) < self._threshold + self._tolerance:
            self._settle("confirmed")
        elif payable and not close:
            self.swapped, self._held, self._stored = True, candidate, _stored_values(program.model)
            self._program = self._observation = None
        elif self._fine:
            self._settle("refused")
        else:
            self._fine, self._program, self._observation = True, None, None

    def _settle(self, verdict: Literal["confirmed", "refused", "failed"]) -> None:
        self.exit = verdict
        # Its numbers stay for the report; its model does not.
        self._program = without_model(self._program)

    def _stages_closed(self) -> bool:
        return self._finished is not None and all(report.status == "finished" for report in self._finished.solver.stages if not report.tie_break)

    def _run_the_later_stages(self, until: float) -> None:
        """The stages after the first on the plan the question changed to, on the wide model: where only that one holds it, and
        where the money lost and the tie-breaks may still change its orders."""
        started = time.monotonic()
        base = self.search.program
        program = compile_policy_program(base.scenario, base.view, outer=True, strict=True, fine=self._fine)
        clock = _Clock(started, until - started)
        settings = _apply_engine_settings(program, clock.budget, None, seed=self._seed)
        cascade = replace(self._state(program), reports=[self._first_report()], best=self._held, best_values=_exact_stage_values(self._state(program), self._held), outcome="incumbent", first=1)
        stage = program.objective_stages[0]
        cascade.pending_pin = (stage, _exact_pin_value(stage, None, cascade.best_values[0]))
        _offer_plan(program.model, self._stored)
        _run_cascade(cascade, clock, None, first=1)
        result: SolverRunResult = _run_result(cascade, settings, _read_tolerances(program.model), self.search.solver.wall_seconds + self._seconds + time.monotonic() - started)
        self._held = cascade.best
        self._finished = _Search(candidate=cascade.best, solver=result, program=without_model(program))

    def _first_report(self) -> SolverStageReport:
        """The first stage's report, in the search's own units. Its bound is the wide model's, the only one that counts the plans
        the prudent one leaves out: the threshold below the plan once nothing better exists, else what SCIP reached, or none."""
        first, stage = self.search.solver.stages[0], self.search.program.objective_stages[0]
        seen = self._observation
        if self.swapped or seen is None:
            primal = float(self._held_value())
        else:
            primal = first.primal
        dual = None
        if self.exit == "confirmed":
            dual = primal - float(self._threshold * stage.scale / self._program.objective_stages[0].scale)
        elif seen is not None and seen.dual is not None:
            dual = seen.dual * float(stage.scale / self._program.objective_stages[0].scale)
        if dual is not None:
            # No first stage is ever below zero.
            dual = max(0.0, dual)
        gap = None if dual is None else primal - dual
        settled = self.exit in ("confirmed", "refused")
        return replace(
            first,
            status="finished" if settled else "unfinished",
            primal=primal,
            dual=dual,
            absolute_gap=gap,
            relative_gap=None if gap is None else gap / primal if gap else 0.0,
            scip_status="optimal" if settled else "budget_exhausted" if seen is None else seen.scip_status,
            solving_seconds=first.solving_seconds + (0.0 if seen is None else seen.solving_seconds),
            nodes=first.nodes + (0 if seen is None else seen.nodes),
        )

    def _held_value(self) -> Fraction:
        return _exact_stage_values(self._state(self.search.program), self._held)[0]


def _stored_values(model: Model) -> dict[str, float]:
    best = model.getBestSol()
    return {variable.name: model.getSolVal(best, variable) for variable in model.getVars()}


def _offer_plan(model: Model, values: dict[str, float]) -> None:
    """Give ``model`` the plan with these values of its variables; nothing without them."""
    if not values:
        return
    solution = model.createSol()
    for variable in model.getVars():
        model.setSolVal(solution, variable, values[variable.name])
    model.addSol(solution)
