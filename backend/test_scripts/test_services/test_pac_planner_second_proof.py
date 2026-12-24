"""The second proof of the PAC's «Target first» (release 1.5, plan §9.51): no plan is called proven while a better one exists.

SCIP can close the distance of an ordinary PAC, traded in cents, on a plan that is not the best: a relaxation comes back a hair
too high and becomes a false bound (journal ``01_planner/notes/diagnosi-prova-falsa.md``). Counting the distance in thousandths
makes it rare, not impossible. So when a search closes both objectives, the distance is proven again on a model of its own, with
stricter settings and the plan's own distance as the limit (``solver._prove_again``):

- the known false proofs, each against a valid plan that is better: a run may publish it or a better one, never call a worse one
  proven;
- the second proof alone, asked about plans made worse on purpose and about the best one;
- its three ends seen from the page's result: confirmed, a better plan found, no time left;
- a search that pauses goes on with the same second proof;
- who never has one: the Rebalancer, the PAC with a fidelity level or with small orders (``objectives.FINE_DISTANCE_STEPS``),
  the wide model, the finishing pass.
"""

from __future__ import annotations

import math
import time
from dataclasses import replace
from fractions import Fraction

import pytest

from backend.app.schemas.pac_allocator.request import PacPlannerRequest
from backend.app.services.pac_allocator import objectives, planner, solver
from backend.app.services.pac_allocator.compiler import compile_policy_program
from backend.app.services.pac_allocator.evaluation.evaluator import build_exact_policy_view, evaluate_exact_candidate
from backend.app.services.pac_allocator.evaluation.solver_view import solver_view_objectives
from backend.app.services.pac_allocator.models import CandidateActionVector, CandidateDecision, ExactPlannerScenario, ExactPolicyView, ExactTargetFidelity
from backend.app.services.pac_allocator.normalize import normalize_pac_plan
from backend.app.services.pac_allocator.proof import conclude_with_solver
from backend.app.services.pac_allocator.refinement import refine_plan
from backend.app.services.pac_allocator.seed_runs import AnsweredRun
from backend.app.services.pac_allocator.solver import solve_policy_program
from backend.test_scripts.test_services import _reb_small_cases as cases
from backend.test_scripts.test_services import test_pac_planner_pac_cash as pac
from backend.test_scripts.test_services._pac_synthetic_requests import V, amount_limit, asset_entry, cash_entry, make, scenario_of


def _worse(one: Fraction, other: Fraction) -> bool:
    """Whether distance ``one`` is above ``other`` by more than a cent, in the euros the page shows (a distance is their square)."""
    return math.sqrt(one) > math.sqrt(other) + 0.01


def _in_cents(payload: dict) -> dict:
    """``payload`` «Target first», its orders placed by amount, in cents, with neither minimum nor cap."""
    for broker in payload["brokers"]:
        capability_id = broker["capabilities"][0]["capability_id"]
        broker["capabilities"] = [{"kind": "monetary_amount", "capability_id": capability_id, "order_amount_step": {"amount": "0.01", "currency": "EUR"}}]
    for route in payload["order_routes"]:
        route |= {"minimum_if_active": {"kind": "monetary_amount", "amount": {"amount": "0", "currency": "EUR"}}, "cap": {"kind": "none"}}
    return payload | {"target_fidelity": {"kind": "target_first"}}


def _split(shape: str, cash: str) -> dict:
    """A shape of the synthetic grid, with ``cash`` at each of two Brokers."""
    return _in_cents(make(**(V[shape] | {"cash": (cash, cash)})))


def _deposit(amount: str) -> dict:
    """Two ETFs, both sold by two Brokers, and one deposit the plan may split between them."""
    payload = make(**(V["2x2"] | {"cash": ("0", "0")}))
    money = {"amount": amount, "currency": "EUR"}
    payload["existing_cash"] = []
    payload["contributions"] = [{"contribution_id": "salary", "label": "Salary", "amount": money, "provenance_id": "prov-manual"}]
    payload["funding_routes"] = [
        {"funding_route_id": f"to-{broker_id}", "source": {"kind": "contribution", "contribution_id": "salary"}, "broker_id": broker_id, "currency": "EUR", "priority": rank, "transfer_cap": money, "provenance_id": "prov-manual"} for rank, broker_id in enumerate(("broker-00", "broker-01"), start=1)
    ]
    return _in_cents(payload)


def _candidate(view: ExactPolicyView, quanta: dict[str, int]) -> CandidateActionVector:
    assert set(quanta) <= {access.decision_id for access in view.decisions}, "PREMISE: the plan names this request's decisions"
    return CandidateActionVector(view_id=view.view_id, candidate_id="known-plan", decisions=tuple(CandidateDecision(decision_id=access.decision_id, quanta=quanta.get(access.decision_id, 0)) for access in view.decisions))


def _distance(scenario: ExactPlannerScenario, view: ExactPolicyView, candidate: CandidateActionVector) -> Fraction:
    evaluation = evaluate_exact_candidate(scenario, view, candidate)
    assert (evaluation.candidate_valid, evaluation.feasible) == (True, True), "PREMISE: a valid plan"
    value = solver_view_objectives(scenario, view, evaluation)["target_distance"]
    return Fraction(value.numerator, value.denominator)


def _codes(view: ExactPolicyView) -> tuple[str, ...]:
    return tuple(ref.code for ref in view.objectives)


def _run(scenario: ExactPlannerScenario, view: ExactPolicyView, seed: int, seconds: float = 60.0) -> planner._RunOutcome:
    """One of the plan's three searches, as the Tool runs it, published on the wire."""
    answer = planner._single_run(scenario, view, (), None, seconds, planner._pac_product(None), None, seed=seed)
    return answer.finish() if isinstance(answer, AnsweredRun) else answer


@pytest.fixture
def verdicts(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """What every second proof of the test answered, in order."""
    heard: list[str] = []
    prove = solver._prove_again

    def listen(*args, **kwargs):
        heard.append(prove(*args, **kwargs))
        return heard[-1]

    monkeypatch.setattr(solver, "_prove_again", listen)
    return heard


@pytest.mark.parametrize(
    ("payload", "seed", "better_plan"),
    [
        # Closed on a worse plan with the distance as it was written (1.4): by 0.09, 1.24 and 0.22 €.
        pytest.param(_split("2x2", "450.00"), 805, {"buy:route-asset-00-broker-00-buy": 44903, "buy:route-asset-01-broker-00-buy": 50, "buy:route-asset-01-broker-01-buy": 44854}, id="two-etfs-900"),
        pytest.param(_deposit("3000.00"), 810, {"buy:route-asset-00-broker-00-buy": 149849, "buy:route-asset-01-broker-00-buy": 149849, "funding:to-broker-00": 300000}, id="deposit-to-split"),
        pytest.param(
            _split("5x2_ratezero_fixed_both", "1500.00"),
            822,
            {
                "buy:route-asset-00-broker-00-buy": 59881,
                "buy:route-asset-01-broker-00-buy": 59879,
                "buy:route-asset-02-broker-00-buy": 29940,
                "buy:route-asset-02-broker-01-buy": 29939,
                "buy:route-asset-03-broker-01-buy": 59881,
                "buy:route-asset-04-broker-01-buy": 59880,
            },
            id="fixed-fees-3000",
        ),
        # Closed on a worse plan with the distance in thousandths: by one cent, one cent and 0.14 €.
        *(
            pytest.param(
                _split("5x2", "1500.00"),
                seed,
                {
                    "buy:route-asset-00-broker-01-buy": 59880,
                    "buy:route-asset-01-broker-00-buy": 59879,
                    "buy:route-asset-02-broker-00-buy": 59882,
                    "buy:route-asset-03-broker-00-buy": 30086,
                    "buy:route-asset-03-broker-01-buy": 29795,
                    "buy:route-asset-04-broker-01-buy": 59872,
                },
                id=f"five-etfs-3000-seed-{seed}",
            )
            for seed in (811, 828)
        ),
        pytest.param(
            _split("10x2", "1500.00"),
            840,
            {
                "buy:route-asset-00-broker-01-buy": 29920,
                "buy:route-asset-01-broker-01-buy": 29919,
                "buy:route-asset-02-broker-00-buy": 251,
                "buy:route-asset-02-broker-01-buy": 29666,
                "buy:route-asset-03-broker-00-buy": 29919,
                "buy:route-asset-04-broker-00-buy": 29918,
                "buy:route-asset-05-broker-01-buy": 29920,
                "buy:route-asset-06-broker-01-buy": 29920,
                "buy:route-asset-07-broker-00-buy": 29918,
                "buy:route-asset-08-broker-00-buy": 29919,
                "buy:route-asset-09-broker-00-buy": 29919,
            },
            id="ten-etfs-3000",
        ),
    ],
)
def test_no_run_calls_proven_a_plan_worse_than_one_that_exists(payload: dict, seed: int, better_plan: dict[str, int], verdicts: list[str], monkeypatch: pytest.MonkeyPatch) -> None:
    """Each seed called a worse plan proven, before the thousandths or before the second proof. No limit cuts either: the two
    close in 15 seconds at most on a free machine, and the time ends as soon as the second has answered."""
    remaining = solver._Clock.remaining
    monkeypatch.setattr(solver._Clock, "remaining", lambda clock: 0.0 if verdicts else remaining(clock))
    scenario, view = scenario_of(payload)
    known = _distance(scenario, view, _candidate(view, better_plan))
    outcome = _run(scenario, view, seed, 600.0)
    assert outcome.origin == "prudent" and outcome.value is not None
    assert len(verdicts) == 1, "PREMISE: the search closed both objectives, and its proof was checked"
    assert not (outcome.closed and _worse(outcome.value, known)), f"a plan proven the best at {float(outcome.value)}, and one at {float(known)} exists"


def _compiled(monkeypatch: pytest.MonkeyPatch) -> list:
    """The models the solver itself builds from here on, in order."""
    built = []

    def build(*args, **kwargs):
        built.append(compile_policy_program(*args, **kwargs))
        return built[-1]

    monkeypatch.setattr(solver, "compile_policy_program", build)
    return built


# -- the second proof alone -------------------------------------------------------------------------------------------------

_TWO_ETFS = {"buy:route-asset-00-broker-00-buy": 44903, "buy:route-asset-01-broker-00-buy": 50, "buy:route-asset-01-broker-01-buy": 44854}
_DEPOSIT = {"buy:route-asset-00-broker-00-buy": 149849, "buy:route-asset-01-broker-00-buy": 149849, "funding:to-broker-00": 300000}


def _asked_about(scenario: ExactPlannerScenario, view: ExactPolicyView, held: CandidateActionVector) -> solver._Cascade:
    """A search that would call ``held`` proven, at the point where the second proof starts."""
    cascade = solver._Cascade(program=compile_policy_program(scenario, view), checkpoint=None, reports=[], best=held)
    cascade.best_values, publishable = solver._replay(cascade, held)
    assert publishable, "PREMISE: a plan that can be published"
    return cascade


@pytest.mark.parametrize(("payload", "best", "order"), [pytest.param(_split("2x2", "450.00"), _TWO_ETFS, "buy:route-asset-00-broker-00-buy", id="two-etfs-900"), pytest.param(_deposit("3000.00"), _DEPOSIT, "buy:route-asset-01-broker-00-buy", id="deposit-to-split")])
@pytest.mark.parametrize("cents", [0, 1, 20, 100, 1000])
def test_the_second_proof_refuses_a_plan_made_worse_and_confirms_the_best(payload: dict, best: dict[str, int], order: str, cents: int) -> None:
    """The best plan with one order smaller by ``cents``: with none it is confirmed, with any other a nearer plan comes back. It
    need not be the best (20 cents on two ETFs: a cent short of it), which is why it is never called proven."""
    scenario, view = scenario_of(payload)
    known = _distance(scenario, view, _candidate(view, best))
    held = _candidate(view, best | {order: best[order] - cents})
    cascade = _asked_about(scenario, view, held)
    verdict = solver._prove_again(cascade, solver._Clock(time.monotonic(), 60.0), None)
    assert verdict == ("better" if cents else "confirmed")
    if cents:
        found, _values = cascade.second.better
        assert _worse(_distance(scenario, view, held), known), "PREMISE: the plan is worse by more than a cent"
        assert _distance(scenario, view, found) < _distance(scenario, view, held)


def test_the_second_proof_has_a_model_and_settings_of_its_own(monkeypatch: pytest.MonkeyPatch) -> None:
    """The main search counts in thousandths and keeps SCIP's convex handler; the second proof counts finer, without it, on the
    same seed."""
    built = _compiled(monkeypatch)
    scenario, view = scenario_of(_split("2x2", "450.00"))
    result = solve_policy_program(compile_policy_program(scenario, view), seed=7, time_budget_seconds=60.0)
    (second,) = built
    main = compile_policy_program(scenario, view)
    solver._apply_engine_settings(main, 60.0, None, seed=7)
    assert (result.anomaly, result.unconfirmed) == (None, False)
    published = {setting.name: setting.value for setting in result.settings}
    assert (published["second_proof/distance_units"], published["second_proof/nlhdlr/convex/enabled"]) == ("100000", "false")
    assert "nlhdlr/convex/enabled" not in published, "the search itself keeps the handler"
    seen = [(program.objective_stages[0].units, bool(program.model.getParam("nlhdlr/convex/enabled")), program.model.getParam("randomization/randomseedshift")) for program in (main, second)]
    assert seen == [(1000, True, 7), (100_000, False, 7)]


# -- its ends, as the page reads them ----------------------------------------------------------------------------------------


@pytest.fixture
def false_proof(monkeypatch: pytest.MonkeyPatch) -> tuple[ExactPlannerScenario, ExactPolicyView, int, Fraction]:
    """A search of a third of a second that closes on a worse plan: its distance written as 1.4 wrote it. Also the seed, and the
    distance of a better plan."""
    monkeypatch.setattr(objectives, "_DISTANCE_UNITS", 1)
    scenario, view = scenario_of(_split("2x2", "450.00"))
    return scenario, view, 805, _distance(scenario, view, _candidate(view, _TWO_ETFS))


def _cut(monkeypatch: pytest.MonkeyPatch, *, times: int | None = None) -> list[str]:
    """Let the second proof work, then say that the time ended there, for its first ``times`` calls (None: always)."""
    calls: list[str] = []
    resume = solver._resume_stage

    def stop(*args, **kwargs):
        observation = resume(*args, **kwargs)
        calls.append(observation.scip_status)
        return observation if times is not None and len(calls) > times else replace(observation, scip_status="timelimit")

    monkeypatch.setattr(solver, "_resume_stage", stop)
    return calls


def _statuses(outcome: planner._RunOutcome) -> list[tuple[str, str]]:
    return [(stage.objective_code, stage.status) for stage in outcome.report.result.solver_evidence.stages]


def test_a_confirmed_plan_stays_proven(verdicts: list[str]) -> None:
    scenario, view = scenario_of(_split("2x2", "450.00"))
    outcome = _run(scenario, view, 7)
    result = outcome.report.result
    assert verdicts == ["confirmed"]
    assert (result.proof.kind, result.stop_reason, outcome.closed) == ("optimal_proven", "completed", True)


def test_a_better_plan_is_published_as_the_best_found(false_proof, verdicts: list[str]) -> None:
    """Its tie-breaks are redone, no limit is blamed, and the bound of the distance is the second proof's: the first one's is above
    the plan published."""
    scenario, view, seed, known = false_proof
    outcome = _run(scenario, view, seed)
    result = outcome.report.result
    assert verdicts == ["better"], "PREMISE: the search closed on a worse plan"
    assert (result.proof.kind, result.stop_reason, outcome.closed) == ("not_proven", "completed", False)
    assert not _worse(outcome.value, known)
    assert not _worse(outcome.bound, outcome.value)
    statuses = _statuses(outcome)
    assert statuses[:3] == [("target_distance", "finished"), ("wealth_loss", "finished"), ("operation_count", "finished")]
    # A tie-break whose plan would worsen the distance is «unfinished»: it ran all the same.
    assert all(stage.primal is not None for stage in result.solver_evidence.stages), "every tie-break ran again on it"


def test_the_search_on_the_better_plan_forgets_the_rejections_of_the_first(monkeypatch: pytest.MonkeyPatch, verdicts: list[str]) -> None:
    """The first search rejected the plan of «fewer operations», the one on the better plan closes it: the page says so."""
    monkeypatch.setattr(objectives, "_DISTANCE_UNITS", 1)
    scenario, view = scenario_of(_split("5x2_ratezero_fixed_both", "1500.00"))
    result = solve_policy_program(compile_policy_program(scenario, view), seed=818, time_budget_seconds=60.0)
    assert verdicts == ["better"], "PREMISE"
    operations = {stage.stage: stage for stage in result.stages}["operation_count"]
    assert (operations.status, operations.rejected) == ("finished", False)


def test_a_better_plan_found_as_the_time_ends_is_published_too(false_proof, monkeypatch: pytest.MonkeyPatch) -> None:
    scenario, view, seed, known = false_proof
    assert not _cut(monkeypatch)
    outcome = _run(scenario, view, seed)
    result = outcome.report.result
    assert (result.proof.kind, result.stop_reason) == ("not_proven", "time_limit")
    assert not _worse(outcome.value, known)
    assert {status for _code, status in _statuses(outcome)} == {"unfinished"}


def test_with_no_time_for_the_second_proof_the_plan_is_the_best_found(monkeypatch: pytest.MonkeyPatch) -> None:
    """The plan stays the one a proven run would publish; only the word changes. The page reads no bound from the first proof,
    the one in doubt."""
    scenario, view = scenario_of(_split("2x2", "450.00"))
    proven = _run(scenario, view, 7)
    monkeypatch.setattr(solver, "_resume_stage", lambda *_args, **_kwargs: replace(solver._NOT_STARTED, scip_status="timelimit"))
    outcome = _run(scenario, view, 7)
    result = outcome.report.result
    assert (result.proof.kind, result.stop_reason, outcome.closed, outcome.bound) == ("not_proven", "time_limit", False, None)
    assert not _worse(outcome.value, proven.value) and not _worse(proven.value, outcome.value)
    assert {status for _code, status in _statuses(outcome)} == {"unfinished"}


def test_the_margin_never_reads_the_bound_in_doubt(false_proof, monkeypatch: pytest.MonkeyPatch) -> None:
    """The page's «within X €» is the plan less a bound. The first proof's bound is false here, above a plan that exists: with
    no second bound there is none, and the second proof's comes back from its finer units in the plan's own."""
    scenario, view, seed, known = false_proof
    with monkeypatch.context() as patch:
        patch.setattr(solver, "_wants_a_second_proof", lambda _program: False)
        patch.setattr(planner, "wide_model_holds_more", lambda _search: False)  # the question to the wide model would mend that bound
        assert _worse(_run(scenario, view, seed).bound, known), "PREMISE: the first proof's bound is above a plan that exists"
    with monkeypatch.context() as patch:
        patch.setattr(solver, "_resume_stage", lambda *_args, **_kwargs: replace(solver._NOT_STARTED, scip_status="timelimit"))
        assert _run(scenario, view, seed).bound is None
    _cut(monkeypatch)
    bound = _run(scenario, view, seed).bound
    assert not _worse(bound, known) and not _worse(known, bound), "the second proof had closed on the best plan when it was cut"


def test_a_better_plan_the_exact_check_refuses_withdraws_the_proof(false_proof, monkeypatch: pytest.MonkeyPatch) -> None:
    """The plan held stays, since the other cannot be carried out, but nothing calls it the best."""
    scenario, view, seed, known = false_proof
    prove, replay, inside = solver._prove_again, solver._replay, []

    def proving(*args, **kwargs):
        inside.append(True)
        try:
            return prove(*args, **kwargs)
        finally:
            inside.pop()

    monkeypatch.setattr(solver, "_prove_again", proving)
    monkeypatch.setattr(solver, "_replay", lambda *args: (replay(*args)[0], False) if inside else replay(*args))
    outcome = _run(scenario, view, seed)
    assert (outcome.report.result.proof.kind, outcome.report.result.stop_reason) == ("not_proven", "completed")
    assert _worse(outcome.value, known)


def test_scip_failing_inside_the_second_proof_leaves_the_plan_and_no_proof(monkeypatch: pytest.MonkeyPatch) -> None:
    """The plan was found before: it is published with the warning of a numerical error, and a paused search has nothing to go on
    with."""
    scenario, view = scenario_of(_split("2x2", "450.00"))
    proven = _run(scenario, view, 7)
    optimize = solver._optimize
    monkeypatch.setattr(solver, "_optimize", lambda model, stage: stage.units != objectives._SECOND_PROOF_UNITS and optimize(model, stage))
    outcome = _run(scenario, view, 7)
    result = outcome.report.result
    assert (result.result_state, result.proof.kind, outcome.closed, outcome.bound) == ("ready_incumbent", "not_proven", False, None)
    assert not _worse(outcome.value, proven.value)
    assert "allocation.solver_numerical_error" in {issue.code for issue in result.issues}
    search = solver.PausableSearch(compile_policy_program(scenario, view), seed=7)
    answer = search.run_round(60.0)
    assert (search.open, answer.unconfirmed, answer.candidate is not None) == (False, True, True)


def test_the_answers_without_a_plan_owe_no_second_proof(monkeypatch: pytest.MonkeyPatch) -> None:
    """«Impossible, proven» and «no plan» of a request the rule covers are the ones of a request it does not."""
    # At 1 € a unit, no whole number of units is worth between 15 000.20 and 15 000.80 €.
    limited = asset_entry(pac.ETF_A, "1", minimum=amount_limit("15000.20"), maximum=amount_limit("15000.80"))
    scenario = normalize_pac_plan(PacPlannerRequest.model_validate(pac._request(limited, deposits={"salary": {"directa": "20000"}}) | {"target_fidelity": {"kind": "target_first"}})).normalized
    free, free_view = scenario_of(_split("2x2", "450.00"))
    assert objectives.proves_distance_twice(scenario, build_exact_policy_view(scenario)) and objectives.proves_distance_twice(free, free_view), "PREMISE"

    def answers() -> list:
        impossible = planner.plan_exact_scenario(scenario, solver_time_budget_seconds=30.0, seeds=(1, 2, 3)).result
        nothing = solve_policy_program(compile_policy_program(free, free_view), seed=1, time_budget_seconds=1e-6)
        return [impossible.result_state, impossible.proof.kind, nothing.outcome, nothing.candidate, [stage.status for stage in nothing.stages], conclude_with_solver(nothing, objective_codes=_codes(free_view), published=None).kind]

    covered = answers()
    assert (covered[:2], covered[3], covered[5]) == (["ready_infeasible", "infeasibility_proven"], None, "not_proven")
    monkeypatch.setattr(objectives, "FINE_DISTANCE_STEPS", 10**12)
    assert answers() == covered


def test_a_run_that_owes_a_second_proof_is_never_proven() -> None:
    """The guard is the proof's, not the search's: whoever forgets the second proof loses the word, not the truth."""
    scenario, view = scenario_of(_split("2x2", "450.00"))
    result = solve_policy_program(compile_policy_program(scenario, view), seed=7, time_budget_seconds=60.0)
    codes = _codes(view)
    assert conclude_with_solver(result, objective_codes=codes, published=result.candidate).kind == "optimal_proven", "PREMISE"
    skipped = solve_policy_program(compile_policy_program(scenario, view), seed=7, time_budget_seconds=60.0, second_proof=False)
    assert (skipped.outcome, skipped.anomaly, skipped.unconfirmed) == ("incumbent", None, True)
    assert conclude_with_solver(skipped, objective_codes=codes, published=skipped.candidate).kind == "not_proven"


# -- after the tie-breaks the reader sees ------------------------------------------------------------------------------------


def _ties(scenario: ExactPlannerScenario, view: ExactPolicyView, candidate: CandidateActionVector) -> tuple[Fraction, Fraction]:
    values = solver_view_objectives(scenario, view, evaluate_exact_candidate(scenario, view, candidate))
    return tuple(Fraction(values[code].numerator, values[code].denominator) for code in ("operation_count", "route_priority"))


@pytest.mark.parametrize("rounds", [False, True], ids=["one-go", "paused"])
def test_a_second_proof_cut_by_the_time_leaves_no_order_too_many(rounds: bool, monkeypatch: pytest.MonkeyPatch) -> None:
    """Fewer operations and the route priorities come before the second proof, the fixed order of the decisions after it. On this
    request the two objectives close on a plan of seven operations, and six do the same."""
    scenario, view = scenario_of(_split("5x2_nofee", "150.00"))
    confirmed = solve_policy_program(compile_policy_program(scenario, view), seed=2, time_budget_seconds=60.0)
    assert not confirmed.unconfirmed, "PREMISE"
    monkeypatch.setattr(solver, "_resume_stage", lambda *_args, **_kwargs: replace(solver._NOT_STARTED, scip_status="timelimit"))
    program = compile_policy_program(scenario, view)
    cut = solver.PausableSearch(program, seed=2).run_round(60.0) if rounds else solve_policy_program(program, seed=2, time_budget_seconds=60.0)
    assert (cut.unconfirmed, cut.anomaly) == (True, None)
    assert _ties(scenario, view, cut.candidate) == _ties(scenario, view, confirmed.candidate)


def test_a_tie_break_left_open_does_not_take_the_second_proof_away(verdicts: list[str]) -> None:
    """The plan of «fewer operations» would worsen the distance here: it is rejected, and its stage stays «unfinished»."""
    scenario, view = scenario_of(_split("2x2", "450.00"))
    result = solve_policy_program(compile_policy_program(scenario, view), seed=2, time_budget_seconds=60.0)
    assert {stage.stage: stage.status for stage in result.stages}["operation_count"] == "unfinished", "PREMISE"
    assert (verdicts, result.unconfirmed) == (["confirmed"], False)


def test_a_tie_break_cut_by_the_time_leaves_the_second_proof_to_the_next_round(monkeypatch: pytest.MonkeyPatch) -> None:
    """A tie-break never keeps a search open; the second proof it left no time for does, and the next round gives it."""
    scenario, view = scenario_of(_split("2x2", "450.00"))
    optimize, remaining, ended = solver._optimize_stage, solver._Clock.remaining, []

    def cut(cascade, index, *args, **kwargs):
        observation = optimize(cascade, index, *args, **kwargs)
        if cascade.program.objective_stages[index].code != "operation_count":
            return observation
        ended.append(True)
        return replace(observation, scip_status="timelimit")

    monkeypatch.setattr(solver, "_optimize_stage", cut)
    monkeypatch.setattr(solver._Clock, "remaining", lambda clock: 0.0 if ended else remaining(clock))
    search = solver.PausableSearch(compile_policy_program(scenario, view), seed=7)
    first = search.run_round(60.0)
    assert (search.open, first.unconfirmed, first.anomaly) == (True, True, None)
    ended.clear()
    last = search.run_round(60.0)
    assert (search.open, last.unconfirmed) == (False, False)
    assert conclude_with_solver(last, objective_codes=_codes(view), published=last.candidate).kind == "optimal_proven"


# -- a search that pauses ----------------------------------------------------------------------------------------------------


def test_the_next_round_goes_on_with_the_second_proof(monkeypatch: pytest.MonkeyPatch) -> None:
    """Cut twice, the second proof keeps the search open and the plan unproven; the third round confirms it on the same model, and
    the plan is the one a search with no pause proves."""
    scenario, view = scenario_of(_split("2x2", "450.00"))
    whole = solve_policy_program(compile_policy_program(scenario, view), seed=7, time_budget_seconds=60.0)
    built = _compiled(monkeypatch)
    calls = _cut(monkeypatch, times=2)
    search = solver.PausableSearch(compile_policy_program(scenario, view), seed=7)
    for _round in range(2):
        paused = search.run_round(60.0)
        assert (search.open, paused.unconfirmed, paused.anomaly) == (True, True, None)
        assert {stage.status for stage in paused.stages} == {"unfinished"}
        assert (paused.candidate is not None, paused.stages[0].scip_status) == (True, "timelimit")
    last = search.run_round(60.0)
    assert (search.open, last.unconfirmed, len(calls), len(built)) == (False, False, 3, 1)
    assert conclude_with_solver(last, objective_codes=_codes(view), published=last.candidate).kind == "optimal_proven"
    assert [decision.quanta for decision in last.candidate.decisions] == [decision.quanta for decision in whole.candidate.decisions]


def test_the_second_proof_of_a_paused_search_adds_up(monkeypatch: pytest.MonkeyPatch) -> None:
    """Forty nodes a round: the second proof needs several, and each goes on from the nodes of the one before."""
    scenario, view = scenario_of(_split("3x2", "450.00"))
    search = solver.PausableSearch(compile_policy_program(scenario, view), node_limit=40, seed=7)
    nodes: list[int] = []
    prove = solver._prove_again

    def counting(cascade, *args):
        verdict = prove(cascade, *args)
        nodes.append(cascade.second.observation.nodes)
        return verdict

    monkeypatch.setattr(solver, "_prove_again", counting)
    for _round in range(40):
        result = search.run_round(60.0)
        if not search.open:
            break
    assert len(nodes) > 1 and nodes[0] == 40, f"PREMISE: the nodes cut the second proof: {nodes}"
    assert nodes == sorted(set(nodes)), "each round adds its nodes to the same search"
    assert conclude_with_solver(result, objective_codes=_codes(view), published=result.candidate).kind == "optimal_proven"


def test_a_better_plan_already_shown_stays_while_the_second_proof_is_open(false_proof, monkeypatch: pytest.MonkeyPatch) -> None:
    scenario, view, seed, known = false_proof
    monkeypatch.setattr(solver, "_resume_stage", lambda *_args, **_kwargs: replace(solver._NOT_STARTED, scip_status="timelimit"))
    search = solver.PausableSearch(compile_policy_program(scenario, view), seed=seed)
    first = search.run_round(60.0)
    assert search.open and _worse(_distance(scenario, view, first.candidate), known), "PREMISE: the round shows the worse plan"
    shown = _candidate(view, _TWO_ETFS)
    search.show(shown)
    assert search.run_round(60.0).candidate == shown


# -- who has none ------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(("deposit", "twice"), [pytest.param("9999", False, id="one-step-below"), pytest.param("10000", True, id="at-the-threshold")])
def test_the_second_proof_starts_at_ten_thousand_steps(deposit: str, twice: bool, verdicts: list[str]) -> None:
    """The largest order decides, at 1 € a unit here, for the thousandths and for the second proof together: below, no
    search was seen closing on a worse plan, and neither is spent."""
    payload = pac._request(asset_entry(pac.ETF_A, "0.9"), cash_entry("directa", "EUR", weight="0.1"), deposits={"salary": {"directa": deposit}}) | {"target_fidelity": {"kind": "target_first"}}
    scenario = normalize_pac_plan(PacPlannerRequest.model_validate(payload)).normalized
    program = compile_policy_program(scenario, build_exact_policy_view(scenario))
    assert objectives.largest_order_steps(program.view) == int(deposit), "PREMISE"
    result = solve_policy_program(program, seed=7, time_budget_seconds=30.0)
    assert (program.objective_stages[0].units, verdicts, result.unconfirmed) == ((1000, ["confirmed"], False) if twice else (1, [], False))


@pytest.mark.parametrize("who", ["rebalancer", "pac-with-a-level", "pac-wide-model"])
def test_no_other_search_has_a_second_proof(who: str, verdicts: list[str]) -> None:
    if who == "rebalancer":
        scenario = cases.t4(target_fidelity=ExactTargetFidelity(kind="target_first", distance_weight=None))
        view = build_exact_policy_view(scenario)
    else:
        scenario, view = scenario_of(_split("2x2", "450.00") | ({"target_fidelity": {"kind": "level", "level": "balanced"}} if who == "pac-with-a-level" else {}))
    result = solve_policy_program(compile_policy_program(scenario, view, outer=who == "pac-wide-model"), seed=7, time_budget_seconds=60.0)
    assert (result.outcome, result.unconfirmed, verdicts) == ("incumbent", False, [])


def test_the_finishing_pass_has_none(verdicts: list[str]) -> None:
    """The pass holds the plan's orders: a second proof would search the whole request again, in its two seconds."""
    scenario, view = scenario_of(_split("2x2", "450.00"))
    refine_plan(scenario, view, _candidate(view, _TWO_ETFS), seed=7)
    assert verdicts == []
