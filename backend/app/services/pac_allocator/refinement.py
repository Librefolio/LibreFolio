"""The finishing pass: the tie-breaks a search had no time for, on the plan it found (plan §9.16 of release 1.5).

A search that stops on its limit in the score's stage leaves its tie-breaks three seconds on the whole model, and they do not
close: the plan may keep a transfer nobody needs, or set a tax aside in another currency, at the very same score. With its
orders held, the same model is small: the same cascade closes in a fraction of a second, and settles deposits, conversions,
transfers and reserves around those orders.

What it never does: it moves no order, it proves nothing (its stages speak of one set of orders, so the search's own report
and bound stay the plan's), and it never returns a plan worse than the one found.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from fractions import Fraction

from backend.app.services.pac_allocator.compiler import compile_policy_program
from backend.app.services.pac_allocator.evaluation.errors import ExactReplayRejectedError
from backend.app.services.pac_allocator.evaluation.evaluator import evaluate_exact_candidate, rounding_top_ups
from backend.app.services.pac_allocator.evaluation.solver_view import solver_view_objectives
from backend.app.services.pac_allocator.models import CandidateActionVector, Checkpoint, ExactPlannerScenario, ExactPolicyView
from backend.app.services.pac_allocator.numeric import ExactRatio
from backend.app.services.pac_allocator.solver import solve_policy_program

__all__ = ["REFINEMENT_MINIMUM_SECONDS", "REFINEMENT_SECONDS", "refine_plan"]

#: The solver's own cap in the pass, outside the search's limit. Measured on 22/12/2026 on the four plans that asked for it (two
#: Brokers, two currencies, two contributions): 0.2 to 0.4 s.
REFINEMENT_SECONDS = 2.0
#: Under this the pass is not worth its model: building it took 0.1 to 0.15 s on 8 Assets at 3 Brokers (22/12/2026).
REFINEMENT_MINIMUM_SECONDS = 0.2

_ORDER_FAMILIES = frozenset({"buy_quantum", "sell_quantum"})
#: What a plan is worth, before every tie-break.
_SCORE_CODES = frozenset({"plan_score", "target_distance", "wealth_loss"})


def refine_plan(
    scenario: ExactPlannerScenario, view: ExactPolicyView, found: CandidateActionVector, *, seed: int | None = None, time_budget_seconds: float = REFINEMENT_SECONDS, deadline: float | None = None, checkpoint: Checkpoint | None = None, strict: bool = False
) -> CandidateActionVector | None:
    """The plan with ``found``'s orders that the tie-breaks prefer, or ``None`` to keep ``found``.

    The model is a new one, of the prudent kind: a paused search goes on with its own. For a plan that only the wide model
    holds (``wide_question``) it is that one, ``strict``. ``None`` too when the time leaves no
    better plan or when the replay refuses it: ``found`` is already a plan to publish. A failure is the caller's to catch.

    ``time_budget_seconds`` caps the solver alone; ``deadline``, on ``time.monotonic``'s clock, ends the whole pass. On a very
    large request the model and the replays take longer than the solver, so the clock is read again after each, and the solver
    gets what they leave, less two more replays: its own on its last plan, and the comparison's.
    """

    def solver_seconds(reserved: float) -> float:
        return time_budget_seconds if deadline is None else min(time_budget_seconds, deadline - reserved - time.monotonic())

    started = time.monotonic()
    if solver_seconds(0.0) < REFINEMENT_MINIMUM_SECONDS:
        return None
    before = _values(scenario, view, found, strict=strict)
    replays = 2 * (time.monotonic() - started)
    if before is None or solver_seconds(replays) < REFINEMENT_MINIMUM_SECONDS:
        return None
    quanta = {decision.decision_id: decision.quanta for decision in found.decisions}
    program = compile_policy_program(scenario, view, outer=strict, strict=strict)
    for access in view.decisions:
        if access.family in _ORDER_FAMILIES:
            program.model.fixVar(program.variables.quanta[access.decision_id], quanta[access.decision_id])
    seconds = solver_seconds(replays)
    if seconds < REFINEMENT_MINIMUM_SECONDS:
        return None
    # No second proof: this pass proves nothing, and that one would search the whole request again.
    refined = solve_policy_program(program, time_budget_seconds=seconds, seed=seed, checkpoint=checkpoint, second_proof=False).candidate
    after = None if refined is None else _values(scenario, view, refined, strict=strict)
    if after is None:
        return None
    return refined if after.published <= before.published and after.stages < before.stages else None


@dataclass(frozen=True, slots=True)
class _PlanValues:
    """A plan's exact values. ``stages``: the whole cascade in its order, as the solver compares its own plans
    (``solver._take_candidate``). ``published``: the score, or the «Target first» chain, as the result publishes it. The two
    differ by the reserves the solver keeps for roundings, so a tie of one can be a fraction of a cent of the other."""

    stages: tuple[Fraction, ...]
    published: tuple[Fraction, ...]


def _values(scenario: ExactPlannerScenario, view: ExactPolicyView, candidate: CandidateActionVector, *, strict: bool) -> _PlanValues | None:
    """``candidate``'s exact values, ``None`` for a plan that cannot be published, or not as it is when ``strict``."""
    evaluation = evaluate_exact_candidate(scenario, view, candidate)
    if not evaluation.candidate_valid or (strict and not evaluation.feasible):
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
