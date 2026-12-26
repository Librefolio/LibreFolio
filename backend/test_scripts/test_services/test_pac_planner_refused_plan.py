"""A search that ends on a plan the exact replay refuses runs once more, finer (lot PN-SALDO of release 1.5, plan §9.74).

SCIP accepts a row broken by a millionth: with 60 000 € to invest its best plan can spend 60 000.03 €. The replay refuses it,
rightly, and the planner answered «no plan» to a request that has thousands. The real requests come first; which of them SCIP
gets wrong depends on its version and on the rows of the model, so the rest of the file refuses the first search's plan itself.
"""

from __future__ import annotations

import time
from dataclasses import replace

import pytest
from structlog.testing import capture_logs

from backend.app.schemas.pac_allocator.preview import PacPlannerRequest
from backend.app.services.pac_allocator import planner, solver
from backend.app.services.pac_allocator.compiler import compile_policy_program
from backend.app.services.pac_allocator.evaluation.evaluator import build_exact_policy_view
from backend.app.services.pac_allocator.numeric import ExactRatio as R
from backend.test_scripts.test_services import test_pac_planner_cash_rule as cash_rule
from backend.test_scripts.test_services import test_pac_planner_idle_cash as idle
from backend.test_scripts.test_services import test_pac_planner_limit_margin as margin
from backend.test_scripts.test_services import test_pac_planner_pac_cash as pac
from backend.test_scripts.test_services import test_pac_planner_second_proof as second_proof
from backend.test_scripts.test_services._pac_synthetic_requests import amount_limit, asset_entry

A, B = pac.ETF_A, pac.ETF_B
FINE = ("numerics/feastol", "1e-07")
PRODUCTS = pytest.mark.parametrize("product", ["pac", "rebalancer"])


# -- requests SCIP answers with a plan a few cents dearer than the money there is ----------


def _large_deposit(deposit: str, road: str, prices: tuple[str, str], weights: tuple[str, str], fidelity: dict, **limits: str) -> dict:
    """``deposit`` € to either Broker, at most ``road`` to each; A in shares on Directa or by amount on Fineco, B on Directa."""
    entry = asset_entry(A, weights[0], **{side: amount_limit(amount) for side, amount in limits.items()})
    payload = pac._request(entry, asset_entry(B, weights[1]), deposits={"salary": {"directa": road, "fineco": road}})
    payload["contributions"][0]["amount"]["amount"] = deposit
    payload = margin._priced(payload, a=prices[0], b=prices[1])
    return margin.on_two_brokers_by_amount(payload, ("fineco",), ("0.0025", "0.0025")) | {"target_fidelity": fidelity}


_TARGET_FIRST, _BALANCED, _FAITHFUL = idle.FIDELITIES
REFUSED_AT_FIRST = {
    "a-minimum": (lambda: _large_deposit("80000", "60000", ("369.2164", "9.16"), ("0.1", "0.9"), _FAITHFUL, minimum="24000.25"), (2, 4)),
    "no-limit": (lambda: _large_deposit("206040.36", "206040.36", ("268.25", "1.342"), ("0.5", "0.5"), _TARGET_FIRST), (1,)),
}


@pytest.mark.parametrize("case", REFUSED_AT_FIRST)
def test_a_large_deposit_always_has_a_plan(case: str) -> None:
    build, seeds = REFUSED_AT_FIRST[case]
    request = PacPlannerRequest.model_validate(build())
    phases: list[list[str]] = [[] for _seed in seeds]
    with capture_logs() as lines:
        results = [planner.plan_pac_allocation(request, solver_time_budget_seconds=10.0, seeds=(seed,), progress=lambda phase, step=None, total=None, seen=seen: seen.append(phase)) for seed, seen in zip(seeds, phases, strict=True)]

    assert [result.result_state for result in results] == ["ready_incumbent"] * len(seeds)
    again = [line for line in lines if line["event"] == planner.SEARCHED_AGAIN_EVENT]
    assert {line["log_level"] for line in lines if "refuses" in line["event"]} <= {"warning"}, "an error is for a plan refused twice"
    assert again, "PREMISE: SCIP's first plan is refused; another SCIP or another model may need another request here"
    assert all("search" in seen and "search" not in seen[seen.index("verify") :] for seen in phases), "the page's bar never goes back"
    assert all(line["reason"] and not any(digit in line["reason"] for digit in "0123456789") for line in again), "no amount in the log"


# -- the first search's plan refused by the test -------------------------------------------


def _refused(found, view, quanta):
    """``found`` as if the replay had refused its plan: one that spends money there is not, held for want of another."""
    plan = cash_rule._candidate(view, quanta(view))
    stage = replace(found.stages[0], status="finished", scip_status="optimal")
    return replace(found, outcome="incumbent", candidate=plan, stages=(stage,), anomaly="refused for the test", held_unpublishable_at=1)


def _refuse(monkeypatch: pytest.MonkeyPatch, quanta, *, second: str = "accepted") -> list[tuple[bool, float]]:
    """The first search refused; the ``second`` one real, or refused too, or failed, or ended with nothing. Returns the searches
    made: whether each was the finer one, and its limit."""
    real, made = planner._search, []

    def search(scenario, view, *, fine=False, solver_time_budget_seconds=None, **options):
        made.append((fine, solver_time_budget_seconds))
        if fine and second == "failed":
            raise solver.SolverStageError("failed for the test")
        found = real(scenario, view, fine=fine, solver_time_budget_seconds=solver_time_budget_seconds, **options)
        if fine and second == "nothing":
            stage = replace(found.solver.stages[0], status="unfinished", scip_status="timelimit")
            return planner._Search(candidate=None, solver=replace(found.solver, outcome="no_incumbent", candidate=None, stages=(stage,)), program=found.program)
        if fine and second == "accepted":
            return found
        run = _refused(found.solver, view, quanta)
        return planner._Search(candidate=run.candidate, solver=run, program=found.program)

    monkeypatch.setattr(planner, "_search", search)
    return made


def _last_word(answer):
    return answer.finish() if isinstance(answer, planner.AnsweredRun) else answer


def _run(scenario, product, seconds: float = 5.0):
    return _last_word(planner._single_run(scenario, build_exact_policy_view(scenario), (), None, seconds, product, None, seed=1))


@PRODUCTS
def test_a_refused_plan_is_searched_again_once_finer_in_the_time_left(monkeypatch: pytest.MonkeyPatch, product: str) -> None:
    scenario, product_of, quanta = cash_rule._short_case(product)
    plain = _run(scenario, product_of).report.result
    made = _refuse(monkeypatch, quanta)

    outcome = _run(scenario, product_of)
    result = outcome.report.result

    assert [fine for fine, _seconds in made] == [False, True] and 0 < made[1][1] < made[0][1]
    assert (result.result_state, result.proof.kind, outcome.refused) == ("ready_incumbent", "optimal_proven", False)
    assert result.primary_solution.score == plain.primary_solution.score, "the plan a search with nothing refused finds"
    settings = [{(item.name, item.value) for item in answer.solver_evidence.stages[0].settings} for answer in (plain, result)]
    assert settings[1] - settings[0] >= {FINE} and FINE not in settings[0]


@PRODUCTS
@pytest.mark.parametrize("second", ["refused", "failed", "nothing"])
def test_a_second_search_without_a_plan_is_no_plan(monkeypatch: pytest.MonkeyPatch, product: str, second: str) -> None:
    """Twice and never a third time: the answer is the one a refused plan has always had, with its line in the log."""
    scenario, product_of, quanta = cash_rule._short_case(product)
    made = _refuse(monkeypatch, quanta, second=second)
    with capture_logs() as lines:
        outcome = _run(scenario, product_of)

    result = outcome.report.result
    assert (result.result_state, result.proof.kind, outcome.refused) == ("ready_no_incumbent", "not_proven", True)
    assert [fine for fine, _seconds in made] == [False, True]
    assert [line["event"] for line in lines].count(planner.REFUSED_PLAN_EVENT) == 1


@PRODUCTS
def test_no_second_search_without_time(monkeypatch: pytest.MonkeyPatch, product: str) -> None:
    scenario, product_of, quanta = cash_rule._short_case(product)
    made = _refuse(monkeypatch, quanta)
    first = planner._search

    def slow(*args, **options):
        found = first(*args, **options)
        time.sleep(0.4)  # the search ate its half second: what is under test is the clock itself
        return found

    monkeypatch.setattr(planner, "_search", slow)
    outcome = _run(scenario, product_of, 0.5)

    assert outcome.report.result.result_state == "ready_no_incumbent" and outcome.refused
    assert len(made) == 1


def test_a_finer_search_is_never_made_again(monkeypatch: pytest.MonkeyPatch) -> None:
    """A round that starts with the finer search and is refused: the same search again would find the same plan."""
    scenario, _product, quanta = cash_rule._short_case("pac")
    view = build_exact_policy_view(scenario)
    fine = planner._search(scenario, view, checkpoint=None, seed=1, solver_time_budget_seconds=5.0, fine=True)
    run = _refused(fine.solver, view, quanta)
    refused = replace(fine, candidate=run.candidate, solver=run)

    kept = planner._searched_again(scenario, view, refused, lambda seconds: pytest.fail("searched again"), until=time.monotonic() + 60, seed=1)

    assert kept is refused


# -- the wide model ------------------------------------------------------------------------


@pytest.mark.parametrize(("second", "state"), [("a plan", "ready_incumbent"), ("infeasible", "ready_no_incumbent")])
def test_the_wide_models_refused_plan_is_searched_again_too(monkeypatch: pytest.MonkeyPatch, second: str, state: str) -> None:
    """The prudent model is infeasible, and the wide one ends on a refused plan. A plan of its second search is published, never
    proven; an «infeasible» after a first answer is not «impossible, proven»."""
    cash, price, _, _ = cash_rule._ZERO_BAND_CASES["far, B rounds"]
    scenario = cash_rule._cash_band_scenario("zero-band", cash, price, R(2000), R(2000))
    real, made = planner._search, []

    def search(scenario, view, *, outer=False, fine=False, **options):
        found = real(scenario, view, outer=outer, fine=fine, **options)
        made.append((outer, fine))
        if outer and not fine:
            return replace(found, solver=replace(found.solver, held_unpublishable_at=1), candidate=cash_rule._candidate(view, {cash_rule.cases.buy_decision("asset:b"): 10**6}))
        if outer and second == "infeasible":
            stage = replace(found.solver.stages[0], status="infeasible", scip_status="infeasible", ordinal=1, scope="global")
            return replace(found, candidate=None, solver=replace(found.solver, outcome="reported_infeasible", candidate=None, anomaly=None, stages=(stage,)))
        return found

    monkeypatch.setattr(planner, "_search", search)
    result = _run(scenario, planner._rebalancer_product(None), 10.0).report.result

    assert made == [(False, False), (True, False), (True, True)], "PREMISE: the prudent model is infeasible"
    assert (result.result_state, result.proof.kind) == (state, "not_proven")


def test_a_run_that_held_a_refused_plan_never_says_impossible(monkeypatch: pytest.MonkeyPatch) -> None:
    """A refused plan, then «infeasible» from the prudent model and from the wide one: «no plan»."""
    scenario, product_of, quanta = cash_rule._short_case("rebalancer")
    real, made = planner._search, []

    def search(scenario, view, *, outer=False, fine=False, **options):
        found = real(scenario, view, outer=outer, fine=fine, **options)
        made.append((outer, fine))
        if not outer and not fine:
            run = _refused(found.solver, view, quanta)
            return replace(found, candidate=run.candidate, solver=run)
        stage = replace(found.solver.stages[0], status="infeasible", scip_status="infeasible", ordinal=1, scope="global")
        return replace(found, candidate=None, solver=replace(found.solver, outcome="reported_infeasible", candidate=None, anomaly=None, stages=(stage,)))

    monkeypatch.setattr(planner, "_search", search)
    outcome = _run(scenario, product_of)

    assert made == [(False, False), (False, True), (True, False)]
    assert (outcome.report.result.result_state, outcome.refused) == ("ready_no_incumbent", True)


# -- a search that can pause ---------------------------------------------------------------


@PRODUCTS
def test_a_round_goes_on_with_the_finer_search(monkeypatch: pytest.MonkeyPatch, product: str) -> None:
    """The later rounds must go on with the search that has the plan, not with the refused one."""
    scenario, product_of, quanta = cash_rule._short_case(product)
    view = build_exact_policy_view(scenario)
    made: list = []

    class Search(planner.PausableSearch):
        def run_round(self, *args, **options):
            result = super().run_round(*args, **options)
            made.append(self)
            self.open = len(made) < 3
            return result if self.program.fine else _refused(result, view, quanta)

    monkeypatch.setattr(planner, "PausableSearch", Search)
    monkeypatch.setattr(Search, "_keep_a_better_shown_plan", lambda _self: None)
    # These searches are closed and called open: no question of theirs to the wide model.
    monkeypatch.setattr(planner, "wide_model_holds_more", lambda _search: False)
    first = Search(compile_policy_program(scenario, view), seed=1)
    answer = _last_word(planner._run_round(scenario, view, (), product_of, first, 1, None, 5.0))

    assert answer.result.report.result.result_state == "ready_incumbent"
    assert [search.program.fine for search in made] == [False, True]
    assert answer.resume.args[4] is made[1]


@PRODUCTS
def test_a_refusal_with_no_time_left_starts_the_next_round_finer(monkeypatch: pytest.MonkeyPatch, product: str) -> None:
    scenario, product_of, quanta = cash_rule._short_case(product)
    view = build_exact_policy_view(scenario)
    made: list = []

    class Search(planner.PausableSearch):
        def run_round(self, seconds, **options):
            result = super().run_round(5.0, **options)
            made.append(self)
            self.open = True
            time.sleep(seconds)  # stopped on its limit
            return result if self.program.fine else _refused(result, view, quanta)

    monkeypatch.setattr(planner, "PausableSearch", Search)
    monkeypatch.setattr(planner, "wide_model_holds_more", lambda _search: False)
    first = _last_word(planner._run_round(scenario, view, (), product_of, Search(compile_policy_program(scenario, view), seed=1), 1, None, 0.1))
    assert (first.result.report.result.result_state, len(made)) == ("ready_no_incumbent", 1)

    second = _last_word(first.resume(None, 0.1))

    assert second.result.report.result.result_state == "ready_incumbent"
    assert [search.program.fine for search in made] == [False, True] and second.resume.args[4] is made[1]


# -- every model of a finer search is as fine ----------------------------------------------


def test_the_models_a_finer_search_opens_are_finer_too(monkeypatch: pytest.MonkeyPatch) -> None:
    """The second proof of a distance has a model of its own: with SCIP's default there, it could hand back the plan the finer
    search was made to avoid."""
    payload, _minimum = margin._by_amount("two-amounts", _TARGET_FIRST)
    scenario = pac._normalized(payload).normalized
    view = build_exact_policy_view(scenario)
    built: list = []

    def watched(*args, **options):
        built.append(compile_policy_program(*args, **options))
        return built[-1]

    monkeypatch.setattr(solver, "compile_policy_program", watched)
    found = solver.solve_policy_program(compile_policy_program(scenario, view, fine=True), time_budget_seconds=5.0, seed=1)

    assert built, "PREMISE: a second proof"
    assert [program.model.getParam("numerics/feastol") for program in built] == [1e-7] * len(built)
    assert found.tolerances.feasibility == 1e-7


def test_a_finer_search_starts_again_from_a_better_plan_as_fine(monkeypatch: pytest.MonkeyPatch) -> None:
    """Its second proof found a better plan: the search that starts again from it has a new model."""
    scenario, view = second_proof.scenario_of(second_proof._split("2x2", "450.00"))
    order = "buy:route-asset-00-broker-00-buy"
    worse = second_proof._candidate(view, second_proof._TWO_ETFS | {order: second_proof._TWO_ETFS[order] - 1000})
    cascade = second_proof._asked_about(scenario, view, worse)
    cascade.program = compile_policy_program(scenario, view, fine=True)
    cascade.reports = list(solver.solve_policy_program(compile_policy_program(scenario, view), seed=7, time_budget_seconds=60.0).stages[:1])
    clock = solver._Clock(time.monotonic(), 60.0)
    assert solver._prove_again(cascade, clock, None) == "better", "PREMISE"

    solver._start_again_from_the_better_plan(cascade, clock, None)

    assert cascade.program.model.getParam("numerics/feastol") == 1e-7


def test_a_paused_finer_search_finishes_its_plan_on_a_copy_as_fine(monkeypatch: pytest.MonkeyPatch) -> None:
    payload = _large_deposit("80000", "60000", ("369.2164", "9.16"), ("0.1", "0.9"), _FAITHFUL, minimum="24000.25")
    scenario = pac._normalized(payload).normalized
    view = build_exact_policy_view(scenario)
    built: list = []

    def watched(*args, **options):
        built.append(compile_policy_program(*args, **options))
        return built[-1]

    monkeypatch.setattr(solver, "compile_policy_program", watched)
    search = solver.PausableSearch(compile_policy_program(scenario, view, fine=True), node_limit=1, seed=1)
    search.run_round(5.0)

    assert search.open and built, "PREMISE: the search paused, and the later stages ran on a copy"
    assert all(program.fine for program in built)
