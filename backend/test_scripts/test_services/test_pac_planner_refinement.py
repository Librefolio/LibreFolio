"""The finishing pass of a plan the search left on its time limit (plan §9.16 of release 1.5): the orders stay, everything that
serves them is settled by the tie-breaks. The plan found is given by hand, never by a timed search.
"""

from __future__ import annotations

import os
import time
from dataclasses import replace
from types import SimpleNamespace

import psutil
import pytest

from backend.app.services.pac_allocator import planner, refinement, seed_runs
from backend.app.services.pac_allocator.evaluation.evaluator import build_exact_policy_view
from backend.app.services.pac_allocator.models import CandidateActionVector, CandidateDecision
from backend.app.services.pac_allocator.refinement import refine_plan
from backend.test_scripts.test_services import _reb_small_cases as cases
from backend.test_scripts.test_services.test_pac_planner_sales import _objectives, replay
from backend.test_scripts.test_services.test_pac_planner_taxes import _both_brokers, _shares

R, ZERO = cases.R, cases.ZERO
X, Y = cases.BROKER, cases.BROKER_Y
SELL_A, BUY_B = cases.sell_decision("asset:a"), cases.buy_decision("asset:b")
TO_EUROS = "fx:8:broker:x:USD:EUR"
IN_EUROS, IN_DOLLARS = "tax:8:broker:x:EUR", "tax:8:broker:x:USD"


def tie_scenario(*, spread=ZERO):
    """A sold in euros with a tax to set aside, B bought in euros, and dollars in cash that the plan converts."""
    base = cases.scenario(
        "reserve-tie",
        holdings={"asset:a": R(5600), "asset:b": R(4400)},
        cash=R(1),
        weights={"asset:a": cases.HALF, "asset:b": cases.HALF, "asset:u": ZERO},
        usd_asset="asset:u",
        fixed_fee=ZERO,
        sells=("asset:a",),
        costs={"holding:asset:a": R(1, 2)},
    )
    return cases.with_taxes(cases.with_cash(replace(base, fx_spread_rate=spread), {"USD": R(400)}), rules={"asset:a": {"tax_rate": cases.RATE}}, withholding=())


def _found(scenario, quanta: dict[str, int]) -> CandidateActionVector:
    view = build_exact_policy_view(scenario)
    assert set(quanta) <= {item.decision_id for item in view.decisions}, "PREMISE"
    assert replay(scenario, quanta).feasible, "PREMISE"
    return CandidateActionVector(view_id=view.view_id, candidate_id="candidate:found", decisions=tuple(CandidateDecision(decision_id=item.decision_id, quanta=quanta.get(item.decision_id, 0)) for item in view.decisions))


def _refined(scenario, quanta: dict[str, int], **fields) -> dict[str, int] | None:
    found = refine_plan(scenario, build_exact_policy_view(scenario), _found(scenario, quanta), seed=1, **fields)
    return None if found is None else {item.decision_id: item.quanta for item in found.decisions if item.quanta}


def test_a_reserve_found_in_dollars_goes_home_with_the_same_orders() -> None:
    """38 of A sold at a cost of half owe 4.94. The plan found keeps them in dollars; in euros the score is the same."""
    scenario = tie_scenario()
    found = {SELL_A: 38, BUY_B: 434, TO_EUROS: 39500, IN_DOLLARS: 494}
    refined = _refined(scenario, found)
    assert refined == {SELL_A: 38, BUY_B: 434, TO_EUROS: refined[TO_EUROS], IN_EUROS: 494}
    view = build_exact_policy_view(scenario)
    before, after = _objectives(view, replay(scenario, found)), _objectives(view, replay(scenario, refined))
    assert after["plan_score"] == before["plan_score"] and after["operation_count"] == before["operation_count"]
    assert (before["reserve_outside_sales"], after["reserve_outside_sales"]) == (494, 0)


def test_a_transfer_made_only_for_the_reserve_goes_away() -> None:
    """Ten of A sold on X owe 52, both Brokers declared. The plan found sends 32 to Y to set them aside there."""
    scenario = _both_brokers()
    shares = _shares(scenario)
    lane = next(item.decision_id for item in build_exact_policy_view(scenario).decisions if item.family == "broker_transfer" and item.entity_refs[1].entity_id == Y)
    found = {SELL_A: 10, shares[(X, "EUR")]: 2000, shares[(Y, "EUR")]: 3200, lane: 3200}
    assert _refined(scenario, found) == {SELL_A: 10, shares[(X, "EUR")]: 5200}


def test_the_score_decides_before_the_reserve() -> None:
    """With a spread, bringing the reserve home converts 4.94 more and costs money: it stays in dollars."""
    scenario = tie_scenario(spread=R(1, 100))
    found = {SELL_A: 38, BUY_B: 430, TO_EUROS: 39500, IN_DOLLARS: 494}
    refined = _refined(scenario, found) or found
    assert refined.get(IN_DOLLARS) == 494 and IN_EUROS not in refined


def test_a_plan_with_nothing_to_settle_is_kept() -> None:
    scenario = tie_scenario()
    settled = _refined(scenario, {SELL_A: 38, BUY_B: 434, TO_EUROS: 39500, IN_DOLLARS: 494})
    assert _refined(scenario, settled) is None


def test_a_pass_that_finds_no_plan_or_a_worse_one_keeps_the_plan_found(monkeypatch: pytest.MonkeyPatch) -> None:
    """Whatever the solver returns, only a plan no worse in exact arithmetic, stage by stage, may replace the one found."""
    scenario = tie_scenario()
    good, bad = {SELL_A: 38, BUY_B: 434, TO_EUROS: 40000, IN_EUROS: 494}, {SELL_A: 38, BUY_B: 434, TO_EUROS: 39500, IN_DOLLARS: 494}
    solve = refinement.solve_policy_program
    monkeypatch.setattr(refinement, "solve_policy_program", lambda *args, **kwargs: replace(solve(*args, **kwargs), candidate=_found(scenario, bad)))
    assert _refined(scenario, good) is None
    monkeypatch.setattr(refinement, "solve_policy_program", lambda *args, **kwargs: replace(solve(*args, **kwargs), candidate=None))
    assert _refined(scenario, bad) is None


def test_the_published_score_may_not_get_worse_either(monkeypatch: pytest.MonkeyPatch) -> None:
    """The solver's score leaves room for roundings, so it can call a tie, or a gain, what the published score calls a loss."""
    scenario = tie_scenario()
    found = {SELL_A: 38, BUY_B: 434, TO_EUROS: 39500, IN_DOLLARS: 494}
    assert _refined(scenario, found) is not None, "PREMISE"
    replayed = refinement.evaluate_exact_candidate

    def a_cent_worse(scenario, view, candidate):
        evaluation = replayed(scenario, view, candidate)
        if candidate.candidate_id == "candidate:found":
            return evaluation
        return replace(evaluation, objectives=tuple(replace(item, value=item.value + R(1, 100)) if item.ref_id.endswith(":plan_score") else item for item in evaluation.objectives))

    seen = refinement.solver_view_objectives
    monkeypatch.setattr(refinement, "evaluate_exact_candidate", a_cent_worse)
    monkeypatch.setattr(refinement, "solver_view_objectives", lambda scenario, view, evaluation: seen(scenario, view, evaluation) | {"plan_score": ZERO})
    assert _refined(scenario, found) is None


def test_the_orders_and_the_cap_reach_the_solver(monkeypatch: pytest.MonkeyPatch) -> None:
    scenario, asked = tie_scenario(), []
    solve = refinement.solve_policy_program

    def spy(program, **kwargs):
        asked.append((kwargs["time_budget_seconds"], {key: (program.variables.quanta[key].getLbGlobal(), program.variables.quanta[key].getUbGlobal()) for key in (SELL_A, BUY_B, TO_EUROS)}))
        return solve(program, **kwargs)

    monkeypatch.setattr(refinement, "solve_policy_program", spy)
    _refined(scenario, {SELL_A: 38, BUY_B: 434, TO_EUROS: 39500, IN_DOLLARS: 494})
    ((budget, bounds),) = asked
    assert budget == refinement.REFINEMENT_SECONDS == 2.0
    assert bounds[SELL_A] == (38, 38) and bounds[BUY_B] == (434, 434) and bounds[TO_EUROS][0] < bounds[TO_EUROS][1]


# --------------------------------------------------------------------------
# Inside the planner: a search stopped on its limit
# --------------------------------------------------------------------------

IN_DOLLARS_PLAN = {SELL_A: 38, BUY_B: 434, TO_EUROS: 39500, IN_DOLLARS: 494}


def _stopped_on_its_limit(result, scenario, *, score: str = "cut", shift: float = 0.0):
    """``result`` as a search the clock stopped, holding the plan with its reserve in dollars: in the score's stage, or, with
    ``score`` "closed", in the tie-breaks alone. ``shift`` moves the bounds the score closed on."""

    def cut(stage):
        if score == "cut" or stage.tie_break:
            return replace(stage, status="unfinished", scip_status="timelimit", rejected=False)
        return replace(stage, primal=stage.primal + shift, dual=stage.dual + shift)

    return replace(result, candidate=_found(scenario, IN_DOLLARS_PLAN), stages=tuple(cut(stage) for stage in result.stages))


def _stop_the_searches(monkeypatch: pytest.MonkeyPatch, scenario, **options) -> None:
    """Both ways the planner searches answer as stopped on their limit; the runs are forked, so they inherit it."""
    solve, pausable = planner.solve_policy_program, planner.PausableSearch

    class Stopped(pausable):
        def run_round(self, *args, **kwargs):
            result = super().run_round(*args, **kwargs)
            self.open = options.get("score", "cut") == "cut"
            return _stopped_on_its_limit(result, scenario, **options)

    monkeypatch.setattr(planner, "solve_policy_program", lambda *args, **kwargs: _stopped_on_its_limit(solve(*args, **kwargs), scenario, **options))
    monkeypatch.setattr(planner, "PausableSearch", Stopped)


def _reserves(result) -> list[tuple[str, str]]:
    return [(item.amount.amount, item.amount.currency) for item in result.primary_solution.tax_reserves]


@pytest.mark.parametrize("way", ["one search", "three searches", "a pause"])
@pytest.mark.parametrize(("score", "proof"), [("cut", "not_proven"), ("closed", "optimal_proven")])
def test_a_plan_the_limit_cut_is_published_finished_with_the_proof_of_its_search(monkeypatch: pytest.MonkeyPatch, way: str, score: str, proof: str) -> None:
    """The same published score, orders and proof, margin included; only what serves the orders is settled. A search cut in
    its tie-breaks alone stays proven: the proof is about the score, which the finished plan has too (the consultant's §9.17).
    The pause, which asks about a plan not proven, already shows the finished one."""
    scenario, shown, steps = tie_scenario(), [], []
    _stop_the_searches(monkeypatch, scenario, score=score)
    options = {"solver_time_budget_seconds": 20, "solver_window_seconds": 20, "seeds": (1,) if way == "one search" else (1, 2, 3), "between_rounds": shown.append if way == "a pause" else None}
    with monkeypatch.context() as without:
        without.setattr(planner, "refine_plan", lambda *args, **kwargs: None)
        plain = planner.plan_exact_scenario(scenario, **options).result
    assert _reserves(plain) == [("4.94", "USD")] and plain.proof.kind == proof, "PREMISE"
    shown.clear()
    result = planner.plan_exact_scenario(scenario, **options, progress=lambda phase, step=None, total=None: steps.append((phase, step, total))).result
    assert _reserves(result) == [("4.94", "EUR")]
    assert result.proof == plain.proof and result.primary_solution.score.plan_score == plain.primary_solution.score.plan_score
    assert [(row.kind, row.instruction) for row in result.primary_solution.order_rows] == [(row.kind, row.instruction) for row in plain.primary_solution.order_rows]
    assert result.solver_evidence.stages == plain.solver_evidence.stages, "the pass reports nothing of its own"
    assert shown == ([result] if way == "a pause" and score == "cut" else [])


def test_the_pass_reports_no_search_step(monkeypatch: pytest.MonkeyPatch) -> None:
    """The page reads «turn n of m» from the total of the ``search`` steps: steps of the pass would falsify it."""
    scenario = tie_scenario()
    _stop_the_searches(monkeypatch, scenario)
    finish, inside = planner.refine_plan, []
    steps: list[tuple] = []

    def watched(*args, **options):
        before = len(steps)
        refined = finish(*args, **options)
        inside.append((refined is not None, len(steps) - before))
        return refined

    monkeypatch.setattr(planner, "refine_plan", watched)
    planner.plan_exact_scenario(scenario, solver_time_budget_seconds=20, seeds=(1,), progress=lambda phase, step=None, total=None: steps.append((phase, step, total)))
    assert inside == [(True, 0)]
    assert len({step[2] for step in steps if step[0] == "search" and step[2] is not None}) == 1, steps


@pytest.mark.parametrize(
    ("shift", "reserve", "proof"),
    [
        pytest.param(1.0, "EUR", "not_proven", id="better-than-the-proven-best-refutes-the-proof"),
        pytest.param(-1.0, "USD", "not_proven", id="worse-than-the-proven-best-is-not-taken"),
    ],
)
def test_a_finished_plan_outside_the_bounds_the_score_closed_on_carries_no_proof(monkeypatch: pytest.MonkeyPatch, shift: float, reserve: str, proof: str) -> None:
    """The bounds moved by one euro stand for a score SCIP closed wrongly. The rule is the engine's own for its plans
    (``solver._outside_reported_bounds``). Below the bounds the finished plan is better than what was called the best: it is
    published, and nothing is called proven. Above them the plan found stays."""
    scenario = tie_scenario()
    _stop_the_searches(monkeypatch, scenario, score="closed", shift=shift)
    result = planner.plan_exact_scenario(scenario, solver_time_budget_seconds=20, seeds=(1,)).result
    assert _reserves(result) == [("4.94", reserve)]
    if reserve == "EUR":
        assert result.proof.kind == proof


@pytest.mark.parametrize("between", [None, lambda _result: None], ids=["no-pause", "pause"])
def test_a_search_that_closed_every_stage_gets_no_pass(monkeypatch: pytest.MonkeyPatch, between) -> None:
    def never(*args, **kwargs):
        raise AssertionError("a finished search was given to the finishing pass")

    monkeypatch.setattr(planner, "refine_plan", never)
    result = planner.plan_exact_scenario(tie_scenario(), solver_time_budget_seconds=20, seeds=(1, 2, 3), between_rounds=between).result
    assert result.proof.kind == "optimal_proven" and len(result.solver_evidence.stages) > 1


def _clocked(monkeypatch: pytest.MonkeyPatch, *, replay: float, model: float) -> list:
    """The pass on a clock of its own, that starts at 0 and moves only by what a replay and a model are said to take. The list
    gets what the pass does, the solver with its seconds."""
    now, did = [0.0], []
    monkeypatch.setattr(refinement, "time", SimpleNamespace(monotonic=lambda: now[0]))

    def taking(name: str, seconds: float):
        real = getattr(refinement, name)

        def slow(*args, **kwargs):
            now[0] += seconds
            did.append(name.split("_")[0])
            return real(*args, **kwargs)

        monkeypatch.setattr(refinement, name, slow)

    taking("evaluate_exact_candidate", replay)
    taking("compile_policy_program", model)
    solve = refinement.solve_policy_program
    monkeypatch.setattr(refinement, "solve_policy_program", lambda program, **kwargs: did.append(round(kwargs["time_budget_seconds"], 6)) or solve(program, **kwargs | {"time_budget_seconds": 20}))
    return did


@pytest.mark.parametrize(
    ("deadline", "replay", "model", "did"),
    [
        pytest.param(3.0, 0.01, 0.05, ["evaluate", "compile", 2.0, "evaluate"], id="an-ordinary-request-has-the-whole-cap"),
        pytest.param(3.0, 0.5, 0.75, ["evaluate", "compile", 0.75, "evaluate"], id="a-large-one-what-its-model-and-two-more-replays-leave"),
        pytest.param(3.0, 0.5, 1.4, ["evaluate", "compile"], id="a-model-that-took-too-long-is-not-solved"),
        pytest.param(3.0, 0.95, 0.0, ["evaluate"], id="replays-that-take-too-long-build-no-model"),
        pytest.param(0.1, 0.01, 0.05, [], id="a-run-already-late-does-nothing"),
    ],
)
def test_the_whole_pass_fits_its_deadline(monkeypatch: pytest.MonkeyPatch, deadline: float, replay: float, model: float, did: list) -> None:
    scenario = tie_scenario()
    seen = _clocked(monkeypatch, replay=replay, model=model)
    refined = _refined(scenario, IN_DOLLARS_PLAN, deadline=deadline)
    assert seen == did
    assert (refined is not None) == (did[-1:] == ["evaluate"] and len(did) > 1)


@pytest.mark.parametrize(
    ("budget", "seconds"),
    [pytest.param(30.0, 2.0, id="a-whole-search"), pytest.param(4.0, 0.4, id="a-short-search-gets-a-tenth"), pytest.param(1.0, None, id="a-forced-run-has-half-a-second-to-answer-none")],
)
def test_a_run_answers_first_and_its_pass_ends_inside_the_time_it_has_to_come_back(monkeypatch: pytest.MonkeyPatch, budget: float, seconds: float | None) -> None:
    """The deadline leaves the run the time its answer took to publish, since the finished plan is published again."""
    scenario, asked = tie_scenario(), []
    _stop_the_searches(monkeypatch, scenario)
    publish = planner._publish_run

    def slow(*args, **kwargs):
        time.sleep(0.3)
        return publish(*args, **kwargs)

    solve, searched = planner.solve_policy_program, []
    monkeypatch.setattr(planner, "solve_policy_program", lambda *args, **kwargs: searched.append(time.monotonic()) or solve(*args, **kwargs))
    monkeypatch.setattr(planner, "_publish_run", slow)
    monkeypatch.setattr(planner, "refine_plan", lambda *args, **kwargs: asked.append((kwargs["time_budget_seconds"], kwargs["deadline"])))
    before = time.monotonic()
    answer = planner._single_run(scenario, build_exact_policy_view(scenario), (), None, budget, planner._rebalancer_product(None), None, seed=1)
    after = time.monotonic()
    assert isinstance(answer, seed_runs.AnsweredRun) == (seconds is not None)
    if seconds is None:
        return
    assert not asked and _reserves(answer.result.report.result) == [("4.94", "USD")], "the plan found is answered before the pass starts"
    assert answer.finish() is answer.result
    ((given, deadline),) = asked
    assert given == pytest.approx(seconds)
    assert before + budget + 3.0 - (after - before) <= deadline <= searched[0] + budget + 3.0 - 0.3


def test_a_run_in_its_pass_is_waited_for_when_another_has_answered(monkeypatch: pytest.MonkeyPatch) -> None:
    """Without a pause the first answer leaves the others ``seed_runs._SETTLE_SECONDS``: too short for the pass, whose run
    would be stopped, its plan and its vote lost. The planner asks for the pass's own time."""
    scenario, seen = tie_scenario(), []
    _stop_the_searches(monkeypatch, scenario)
    merged, finish = planner._merged_outcome, planner.refine_plan

    def slow_but_for_the_first(*args, **options):
        time.sleep(0 if options["seed"] == 1 else 3.2)
        return finish(*args, **options)

    monkeypatch.setattr(planner, "refine_plan", slow_but_for_the_first)
    monkeypatch.setattr(planner, "_merged_outcome", lambda runs, *args: seen.extend(runs) or merged(runs, *args))
    # The searches end long before their limit: the others outlast it, and the usual half second, by their sleep alone.
    planner.plan_exact_scenario(scenario, solver_time_budget_seconds=2, solver_window_seconds=2, seeds=(1, 2, 3))
    assert [run.failure for run in seen] == [None] * 3


def _lose_the_pass(how: str) -> None:
    if how == "raises":
        raise RuntimeError("made up")
    if how == "dies":
        os._exit(1)
    time.sleep(60)


@pytest.mark.parametrize(
    ("way", "how"),
    [("one search", "raises"), *((way, how) for way in ("three searches", "a pause") for how in ("raises", "dies", "never ends"))],
)
def test_a_pass_that_is_lost_loses_neither_the_plan_nor_a_vote(monkeypatch: pytest.MonkeyPatch, way: str, how: str) -> None:
    """The pass is optional: whatever happens to it, the plan the search found is published as if there had been none, with
    the vote of every search. On a very large request its model alone can outlast the time a run has to come back."""
    scenario, seen = tie_scenario(), []
    _stop_the_searches(monkeypatch, scenario)
    monkeypatch.setattr(seed_runs, "_GRACE_SECONDS", 1.0)
    monkeypatch.setattr(seed_runs, "_SETTLE_SECONDS", 1.0)
    monkeypatch.setattr(planner, "_REFINEMENT_GRACE_SECONDS", 0.5)
    merged = planner._merged_outcome
    monkeypatch.setattr(planner, "_merged_outcome", lambda runs, *args: seen.extend(runs) or merged(runs, *args))
    options = {"solver_time_budget_seconds": 3, "solver_window_seconds": 3, "seeds": (1,) if way == "one search" else (1, 2, 3), "between_rounds": (lambda _result: None) if way == "a pause" else None}
    with monkeypatch.context() as without:
        without.setattr(planner, "refine_plan", lambda *args, **kwargs: None)
        plain = planner.plan_exact_scenario(scenario, **options).result
    seen.clear()
    monkeypatch.setattr(planner, "refine_plan", lambda *args, **kwargs: _lose_the_pass(how))
    result = planner.plan_exact_scenario(scenario, **options).result
    assert [run.failure for run in seen] == [None] * (0 if way == "one search" else 3)
    assert result.primary_solution == plain.primary_solution and result.proof == plain.proof


def test_a_pass_that_fails_leaves_a_paused_search_able_to_go_on(monkeypatch: pytest.MonkeyPatch) -> None:
    scenario, seen = tie_scenario(), []
    _stop_the_searches(monkeypatch, scenario)
    monkeypatch.setattr(planner, "refine_plan", lambda *args, **kwargs: _lose_the_pass("raises"))
    merged = planner._merged_outcome
    monkeypatch.setattr(planner, "_merged_outcome", lambda runs, *args: seen.extend(runs) or merged(runs, *args))
    planner.plan_exact_scenario(scenario, solver_time_budget_seconds=20, seeds=(1, 2, 3), between_rounds=lambda _result: None)
    assert [(run.failure, run.paused) for run in seen] == [(None, True)] * 3


def test_a_cancellation_during_the_pass_of_one_search_reaches_the_caller(monkeypatch: pytest.MonkeyPatch) -> None:
    """One search runs in the caller's process, where the pass calls its checkpoint: what that raises is not the pass's failure."""

    class Cancelled(Exception):
        pass

    entered = []

    def checkpoint() -> None:
        if entered:
            raise Cancelled

    def cancelled(*args, **kwargs):
        entered.append(True)
        kwargs["checkpoint"]()

    scenario = tie_scenario()
    _stop_the_searches(monkeypatch, scenario)
    monkeypatch.setattr(planner, "refine_plan", cancelled)
    with pytest.raises(Cancelled):
        planner.plan_exact_scenario(scenario, checkpoint=checkpoint, solver_time_budget_seconds=20, seeds=(1,))


def test_a_cancellation_during_the_pass_ends_every_search_at_once(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    """The pass works where the search did: in a run's own process, which the caller stops without asking it."""

    class Cancelled(Exception):
        pass

    scenario = tie_scenario()
    _stop_the_searches(monkeypatch, scenario)

    def endless(*args, **kwargs):
        (tmp_path / str(os.getpid())).touch()
        time.sleep(60)

    monkeypatch.setattr(planner, "refine_plan", endless)
    entered: list[float] = []

    def cancel_once_all_are_in_the_pass() -> None:
        if len(list(tmp_path.iterdir())) == 3:
            entered.append(time.monotonic())
            raise Cancelled

    with pytest.raises(Cancelled):
        planner.plan_exact_scenario(scenario, checkpoint=cancel_once_all_are_in_the_pass, solver_time_budget_seconds=30, seeds=(1, 2, 3), between_rounds=lambda _result: None)
    assert time.monotonic() - entered[0] < 5
    assert not [path.name for path in tmp_path.iterdir() if psutil.pid_exists(int(path.name))]
