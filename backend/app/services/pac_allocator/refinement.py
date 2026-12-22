"""The finishing pass: the tie-breaks a search had no time for, on the plan it found (plan §9.16 of release 1.5).

A search that stops on its limit in the score's stage leaves its tie-breaks three seconds on the whole model, and they do not
close: the plan may keep a transfer nobody needs, or set a tax aside in another currency, at the very same score. With its
orders held, the same model is small: the same cascade closes in a fraction of a second, and settles deposits, conversions,
transfers and reserves around those orders.

What it never does: it moves no order, it proves nothing (its stages speak of one set of orders, so the search's own report
and bound stay the plan's), and it never returns a plan worse than the one found.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from backend.app.logging_config import get_logger
from backend.app.services.pac_allocator.compiler import compile_policy_program
from backend.app.services.pac_allocator.evaluation.errors import ExactReplayRejectedError
from backend.app.services.pac_allocator.evaluation.evaluator import evaluate_exact_candidate, rounding_top_ups
from backend.app.services.pac_allocator.evaluation.solver_view import solver_view_objectives
from backend.app.services.pac_allocator.models import CandidateActionVector, Checkpoint, ExactPlannerScenario, ExactPolicyView
from backend.app.services.pac_allocator.numeric import ExactRatio
from backend.app.services.pac_allocator.solver import SolverStageError, solve_policy_program

__all__ = ["REFINEMENT_SECONDS", "refine_plan"]

logger = get_logger(__name__)

#: The pass's own cap, outside the search's limit (``planner._refinement_seconds`` shortens it). Measured on 22/12/2026 on the four plans that asked for it (two Brokers,
#: two currencies, two contributions): 0.2 to 0.4 s.
REFINEMENT_SECONDS = 2.0

_ORDER_FAMILIES = frozenset({"buy_quantum", "sell_quantum"})
#: What a plan is worth, before every tie-break.
_SCORE_CODES = frozenset({"plan_score", "target_distance", "wealth_loss"})


def refine_plan(scenario: ExactPlannerScenario, view: ExactPolicyView, found: CandidateActionVector, *, seed: int | None = None, time_budget_seconds: float = REFINEMENT_SECONDS, checkpoint: Checkpoint | None = None) -> CandidateActionVector | None:
    """The plan with ``found``'s orders that the tie-breaks prefer, or ``None`` to keep ``found``.

    The model is a new one, of the prudent kind: a paused search goes on with its own. ``None`` too when the cap leaves no
    better plan, when the replay refuses it, or when SCIP fails: ``found`` is already a plan to publish.
    """
    quanta = {decision.decision_id: decision.quanta for decision in found.decisions}
    program = compile_policy_program(scenario, view)
    for access in view.decisions:
        if access.family in _ORDER_FAMILIES:
            program.model.fixVar(program.variables.quanta[access.decision_id], quanta[access.decision_id])
    try:
        refined = solve_policy_program(program, time_budget_seconds=time_budget_seconds, seed=seed, checkpoint=checkpoint).candidate
    except SolverStageError as error:
        logger.warning("The finishing pass of a plan failed, the plan found is kept", exc_info=error)
        return None
    if refined is None:
        return None
    before, after = _values(scenario, view, found), _values(scenario, view, refined)
    if before is None or after is None:
        return None
    return refined if after.published <= before.published and after.stages < before.stages else None


@dataclass(frozen=True, slots=True)
class _PlanValues:
    """A plan's exact values. ``stages``: the whole cascade in its order, as the solver compares its own plans
    (``solver._take_candidate``). ``published``: the score, or the «Target first» chain, as the result publishes it. The two
    differ by the reserves the solver keeps for roundings, so a tie of one can be a fraction of a cent of the other."""

    stages: tuple[Fraction, ...]
    published: tuple[Fraction, ...]


def _values(scenario: ExactPlannerScenario, view: ExactPolicyView, candidate: CandidateActionVector) -> _PlanValues | None:
    """``candidate``'s exact values, ``None`` for a plan that cannot be published."""
    evaluation = evaluate_exact_candidate(scenario, view, candidate)
    if not evaluation.candidate_valid:
        return None
    try:
        rounding_top_ups(scenario, evaluation)
    except ExactReplayRejectedError:
        # The answer itself: this plan breaks a rule for more than its rounding.
        return None
    seen = solver_view_objectives(scenario, view, evaluation)
    posted = {item.ref_id: item.value for item in evaluation.objectives}
    quanta = {decision.decision_id: decision.quanta for decision in candidate.decisions}
    return _PlanValues(
        stages=(*(_fraction(seen[item.code]) for item in view.objectives), *(Fraction(quanta[decision_id]) for decision_id in view.tie_breaks[0].decision_ids)),
        published=tuple(_fraction(posted[item.ref_id]) for item in view.objectives if item.code in _SCORE_CODES),
    )


def _fraction(value: ExactRatio) -> Fraction:
    return Fraction(value.numerator, value.denominator)
