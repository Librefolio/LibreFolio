"""How the question to the wide model ends, and what the run says then (lot PN-RISERVA of release 1.5, plan §9.72).

``test_pac_planner_kept_cent`` has the plans the question finds. Here: when it is asked, each way it can end, the rounds, and
what it may never cost, the plan and the run's vote.
"""

from __future__ import annotations

import os
import time
from dataclasses import replace
from fractions import Fraction

import pytest

from backend.app.schemas.pac_allocator.preview import REBALANCER_TOOL_INPUT_ADAPTER
from backend.app.services.pac_allocator import planner, seed_runs, solver, wide_question
from backend.app.services.pac_allocator.compiler import compile_policy_program
from backend.app.services.pac_allocator.evaluation.evaluator import build_exact_policy_view
from backend.app.services.pac_allocator.normalize import normalize_rebalancer_plan
from backend.app.services.pac_allocator.planner_composition import _Search
from backend.app.services.pac_allocator.proof import PROOF_NOT_CONFIRMED_REASON
from backend.app.services.pac_allocator.seed_runs import AnsweredRun, PausedRun
from backend.test_scripts.test_services import _reb_small_requests as reb
from backend.test_scripts.test_services import test_pac_planner_idle_cash as idle
from backend.test_scripts.test_services import test_pac_planner_kept_cent as kept
from backend.test_scripts.test_services import test_pac_planner_limit_margin as margin
from backend.test_scripts.test_services import test_pac_planner_pac_cash as pac
from backend.test_scripts.test_services._pac_synthetic_requests import asset_entry

_BUY = "buy:route-asset-1-buy"


def _scenario(payload: dict):
    payload.setdefault("target_fidelity", idle.FIDELITIES[0])
    normalized = pac._normalized(payload) if "contributions" in payload else normalize_rebalancer_plan(REBALANCER_TOOL_INPUT_ADAPTER.validate_python(payload))
    assert normalized.ready, [issue.code for issue in normalized.issues]
    return normalized.normalized, build_exact_policy_view(normalized.normalized)


def _hidden():
    """199 shares for the prudent model, 200 for the wide one."""
    return _scenario(kept._purchase("3999", "2000", "9.995") | {"target_fidelity": idle.FIDELITIES[0]})


def _nothing_hidden():
    """The same with 5 EUR to spare: 200 shares for both, and the question confirms them."""
    return _scenario(kept._purchase("4004", "2000", "9.995") | {"target_fidelity": idle.FIDELITIES[0]})


def _shares_that_miss_their_targets():
    """Weights whole shares cannot meet: the best plan is some way from its targets, for both models."""
    payload = pac._request(asset_entry(pac.ETF_A, "0.5"), asset_entry(pac.ETF_B, "0.5"), deposits={"salary": {"directa": "101"}})
    for asset, price in zip(payload["assets"], ("29.995", "39.995"), strict=True):
        asset["quote"]["amount"] = price
    return _scenario(payload)


def _forty_thousand():
    """39 980 EUR for one ETF: 3 999 shares for the prudent model, 4 000 for the wide one."""
    payload = pac._request(asset_entry(pac.ETF_A, "1"), deposits={"salary": {"directa": "39980"}})
    payload["assets"][0]["quote"]["amount"] = "9.995"
    return _scenario(payload)


def _a_cent_short():
    return _scenario(kept._two_etfs(*kept.TWO_ETFS["a-cent-short"][0]) | {"target_fidelity": idle.FIDELITIES[0]})


def _closed(scenario, view, seed: int = 1, **options) -> _Search:
    program = compile_policy_program(scenario, view, **options)
    found = solver.solve_policy_program(program, time_budget_seconds=20.0, seed=seed)
    return _Search(candidate=found.candidate, solver=found, program=program)


def _first_and_last(scenario, view, seed: int = 1, seconds: float = 20.0):
    """What a run answers before it asks, and what it says after."""
    answer = planner._single_run(scenario, view, (), None, seconds, planner._pac_product(None), None, seed=seed)
    assert isinstance(answer, AnsweredRun), "PREMISE: the run has the question to ask"
    return answer.result, answer.finish()


def _bought(outcome) -> int:
    return sum(int(row.instruction.quantity) for row in outcome.report.result.primary_solution.order_rows)


def _says(outcome) -> tuple:
    result = outcome.report.result
    return result.proof.kind, getattr(result.proof, "reason_code", None), result.stop_reason


NOT_CONFIRMED = ("not_proven", PROOF_NOT_CONFIRMED_REASON, "completed")
LEFT_OPEN = ("not_proven", "allocation.exact_proof_not_established", "time_limit")
PROVEN = ("optimal_proven", None, "completed")


# --- when it is asked ----------------------------------------------------------------------------------------------------


def _written(program, path) -> str:
    program.model.writeProblem(str(path), verbose=False)
    return path.read_text()


def _taxed(whole: bool) -> dict:
    both = {"asset-a": "10.00", "asset-b": "20.00"}
    payload = reb.request("same-models", holdings={"asset-a": "200"}, cash="0", weights={"asset-a": "0.5", "asset-b": "0.5"}, prices=both, whole_units=frozenset(both) if whole else frozenset())
    return kept._free_orders(reb.selling(payload, assets=("asset-a",), costs={"asset-a": "5.00"}, tax_rate="0.26"))


def _on_two_brokers(price: str) -> dict:
    payload = idle._on(pac._request(asset_entry(pac.ETF_A, "1"), deposits={"salary": {"directa": "1999", "fineco": "1999"}}), pac.ETF_A, "directa", "fineco")
    payload["contributions"][0]["amount"]["amount"] = "1999"
    payload["assets"][0]["quote"]["amount"] = price
    return payload


SAME_MODELS = {
    "whole-shares-with-a-cash-minimum": lambda: kept._purchase("3999", "2000", "19.99"),
    "two-brokers": lambda: _on_two_brokers("19.99"),
    "amounts-with-a-fee-in-whole-cents": lambda: kept._fee("1001", "100", "0.001"),
    "a-taxed-sale-in-whole-shares": lambda: _taxed(whole=True),
    "a-taxed-sale-by-amount": lambda: _taxed(whole=False),
}


@pytest.mark.parametrize("family", SAME_MODELS)
def test_where_nothing_can_round_the_two_models_are_the_same_and_the_wide_one_is_not_asked(family: str, tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    scenario, view = _scenario(SAME_MODELS[family]())
    prudent, wide = compile_policy_program(scenario, view), compile_policy_program(scenario, view, outer=True)
    assert _written(prudent, tmp_path / "prudent.cip") == _written(wide, tmp_path / "wide.cip")
    monkeypatch.setattr(planner, "WideQuestion", lambda *_args, **_options: pytest.fail("the wide model was asked"))
    outcome = planner._single_run(scenario, view, (), None, 20.0, (planner._pac_product if scenario.product == "pac" else planner._rebalancer_product)(None), None, seed=1)
    assert _says(outcome) == PROVEN


ROUNDING = {
    "purchase": lambda: kept._purchase("3999", "2000", "9.995"),
    "exchange": lambda: kept._exchange("1000.00", "110.00", "1.1"),
    "fee": lambda: kept._fee("1000.15", "100", "0.00015"),
    "sale": lambda: kept._sale("200", "9.995", "19.99"),
}


@pytest.mark.parametrize("posting", ROUNDING)
def test_one_posting_that_can_round_is_enough_to_ask(posting: str, tmp_path) -> None:
    scenario, view = _scenario(ROUNDING[posting]())
    prudent, wide = compile_policy_program(scenario, view), compile_policy_program(scenario, view, outer=True)
    assert _written(prudent, tmp_path / "prudent.cip") != _written(wide, tmp_path / "wide.cip")
    assert wide_question.wide_model_holds_more(_Search(candidate=None, solver=None, program=prudent))


def test_a_tax_several_cells_share_is_always_asked_about() -> None:
    """The rows of its shares differ between the two models whatever the reserves, and no comparison says when they do not."""
    scenario, view = _scenario(SAME_MODELS["a-taxed-sale-in-whole-shares"]())
    program = compile_policy_program(scenario, view)
    assert not wide_question.wide_model_holds_more(_Search(candidate=None, solver=None, program=program))
    shared = replace(program, facts=replace(program.facts, shared_tax_steps={"basket": planner.ExactRatio(1)}))
    assert wide_question.wide_model_holds_more(_Search(candidate=None, solver=None, program=shared))


# --- how it ends ---------------------------------------------------------------------------------------------------------


def test_the_plan_is_answered_unproven_before_the_question() -> None:
    """The answer stands if the run is lost while it asks: it has the plan, no word «proven» and no bound."""
    first, last = _first_and_last(*_nothing_hidden())
    assert (_says(first), first.closed, first.bound, _bought(first)) == (NOT_CONFIRMED, False, None, 200)
    assert (_says(last), last.closed, _bought(last)) == (PROVEN, True, 200)


def test_a_better_plan_takes_the_place_of_the_one_held_and_is_proven() -> None:
    first, last = _first_and_last(*_hidden())
    assert (_bought(first), _bought(last)) == (199, 200)
    assert (_says(last), last.closed, last.origin) == (PROVEN, True, "prudent")
    assert last.value < first.value and last.bound <= last.value


def test_a_better_plan_the_replay_refuses_twice_withdraws_the_word(monkeypatch: pytest.MonkeyPatch) -> None:
    """The second time the question is asked with the finer tolerance; then never again."""
    asked, build = [], wide_question.compile_policy_program
    monkeypatch.setattr(wide_question, "compile_policy_program", lambda *args, **options: asked.append(options["fine"]) or build(*args, **options))
    first, last = _first_and_last(*_a_cent_short())
    assert asked == [False, True]
    assert (_says(last), last.closed, last.report.result.primary_solution.order_rows) == (NOT_CONFIRMED, False, first.report.result.primary_solution.order_rows)
    # «Within X» counts the plan refused: the wide model's bound, not the prudent one's.
    assert last.bound < last.value - Fraction(1, 1000)


def test_a_plan_refused_once_and_not_by_the_finer_question_costs_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    replay = wide_question._replay
    monkeypatch.setattr(wide_question, "_replay", lambda cascade, plan: replay(cascade, plan) if cascade.program.fine else (replay(cascade, plan)[0], False))
    _first, last = _first_and_last(*_hidden())
    assert (_says(last), _bought(last)) == (PROVEN, 200)


def _solved_by_the_finer_question():
    """289 447.58 EUR on two Brokers: SCIP's better plan is one the replay refuses, and with the finer tolerance one it accepts."""
    entries = asset_entry(pac.ETF_A, "0.1"), asset_entry(pac.ETF_B, "0.9")
    payload = idle._on(pac._request(*entries, deposits={"salary": {"directa": "289447.58", "fineco": "289447.58"}}), pac.ETF_A, "directa", "fineco")
    payload["contributions"][0]["amount"]["amount"] = "289447.58"
    for asset, price in zip(payload["assets"], ("132.45", "6.893"), strict=True):
        asset["quote"]["amount"] = price
    for route in payload["order_routes"]:
        route["execution_margin_rate"] = "0.0037113"
    return _scenario(payload | {"target_fidelity": idle.FIDELITIES[1]})


def test_a_real_plan_refused_once_is_replaced_by_the_finer_question(monkeypatch: pytest.MonkeyPatch) -> None:
    payable, replay = [], wide_question._replay

    def listen(cascade, plan):
        said = replay(cascade, plan)
        payable.append((cascade.program.fine, said[1]))
        return said

    question = wide_question.WideQuestion(_closed(*_solved_by_the_finer_question()), seed=1)
    monkeypatch.setattr(wide_question, "_replay", listen)
    question.ask(time.monotonic() + 30.0)
    assert payable[:2] == [(False, False), (True, True)], "PREMISE: refused, then payable"
    assert (question.exit, question.swapped) == ("confirmed", True)


def test_a_search_made_again_after_a_refusal_asks_once_only(monkeypatch: pytest.MonkeyPatch) -> None:
    asked, build = [], wide_question.compile_policy_program
    monkeypatch.setattr(wide_question, "compile_policy_program", lambda *args, **options: asked.append(options["fine"]) or build(*args, **options))
    question = wide_question.WideQuestion(_closed(*_a_cent_short(), fine=True), seed=1)
    question.ask(time.monotonic() + 20.0)
    assert (question.exit, asked) == ("refused", [True])


@pytest.mark.parametrize(("better_by", "exit_"), [(Fraction(9, 10_000), "confirmed"), (Fraction(11, 10_000), "refused")])
def test_a_plan_better_by_less_than_a_thousandth_is_not_better_even_when_refused(better_by: Fraction, exit_: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """SCIP may close on a plan a hair past its limit. The threshold is read before the replay's verdict."""
    replay, resume = wide_question._replay, wide_question._resume_stage
    question = wide_question.WideQuestion(_closed(*_forty_thousand()), seed=1)
    a_hair_past = Fraction(1001, 1_000_000)
    monkeypatch.setattr(wide_question, "_resume_stage", lambda model, stage, *rest: replace(resume(model, stage, *rest), primal=float(question._value - a_hair_past * stage.units)))

    def near(cascade, plan):
        values, _payable = replay(cascade, plan)
        return (question._value - better_by * cascade.program.objective_stages[0].units, *values[1:]), False

    monkeypatch.setattr(wide_question, "_replay", near)
    question.ask(time.monotonic() + 20.0)
    assert (question.exit, question.swapped) == (exit_, False)


@pytest.mark.parametrize(("taken_for", "asked_"), [(Fraction(1001, 1_000_000), [False]), (Fraction(5, 1000), [False, True])], ids=["a-hair", "much-better"])
def test_a_plan_scip_took_for_much_better_and_is_not_hides_nothing(taken_for: Fraction, asked_: list[bool], monkeypatch: pytest.MonkeyPatch) -> None:
    """SCIP may stop on a plan it values too well, before one that is really better: the plan held is confirmed only after the
    finer question. Not when the two values differ by a hair, as they always may."""
    question = wide_question.WideQuestion(_closed(*_forty_thousand()), seed=1)
    asked, build, resume, replay = [], wide_question.compile_policy_program, wide_question._resume_stage, wide_question._replay
    monkeypatch.setattr(wide_question, "compile_policy_program", lambda *args, **options: asked.append(options["fine"]) or build(*args, **options))

    def flattered(model, stage, *rest):
        said = resume(model, stage, *rest)
        return said if question._fine else replace(said, primal=float(question._value - taken_for * stage.units))

    monkeypatch.setattr(wide_question, "_resume_stage", flattered)
    monkeypatch.setattr(wide_question, "_replay", lambda cascade, plan: replay(cascade, plan) if cascade.program.fine else ((question._value, *replay(cascade, plan)[0][1:]), True))
    question.ask(time.monotonic() + 20.0)
    assert (question.exit, question.swapped) == ("confirmed", asked_ == [False, True])
    assert asked[: len(asked_)] == asked_


def test_a_plan_the_finer_question_too_takes_for_much_better_confirms_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    question = wide_question.WideQuestion(_closed(*_nothing_hidden()), seed=1)
    resume, replay, asked = wide_question._resume_stage, wide_question._replay, []

    def flattered(model, stage, *rest):
        asked.append(question._fine)
        model.setObjlimit(1e9)  # any plan will do: it is valued below
        return replace(resume(model, stage, *rest), primal=float(question._value - Fraction(5, 1000) * stage.units))

    monkeypatch.setattr(wide_question, "_resume_stage", flattered)
    monkeypatch.setattr(wide_question, "_replay", lambda cascade, plan: ((question._value, *replay(cascade, plan)[0][1:]), True))
    question.ask(time.monotonic() + 20.0)
    assert (question.exit, question.swapped, asked) == ("refused", False, [False, True])


def test_the_bound_of_a_confirmed_plan_is_the_question_s() -> None:
    """The search closed its own bound on the plan, but that bound says nothing of the plans only the wide model holds."""
    scenario, view = _shares_that_miss_their_targets()
    first, last = _first_and_last(scenario, view)
    assert _says(last) == PROVEN and last.report.result.primary_solution == first.report.result.primary_solution
    assert (last.value - last.bound) * last.scale >= wide_question.WIDE_QUESTION_THRESHOLD


def test_a_share_of_forty_thousand_euros_is_above_the_threshold() -> None:
    """A share weighs less in the score as the money grows: 0.005 here, less than a cent, and still a whole share."""
    first, last = _first_and_last(*_forty_thousand())
    assert (_bought(first), _bought(last), _says(last)) == (3999, 4000, PROVEN)
    assert Fraction(1, 1000) < (first.value - last.value) * first.scale < Fraction(1, 100)


def _worth_nothing():
    """The wide model has a plan 0.00004 of score nearer: nobody can see it, and its orders are others."""
    entries = asset_entry(margin.A, "0.5", maximum=margin.amount_limit("1334.49")), asset_entry(margin.B, "0.5")
    payload = margin._priced(pac._request(*entries, deposits={"salary": {"directa": "2000", "fineco": "2000"}}), a="396.1961")
    payload["contributions"][0]["amount"]["amount"] = "2000"
    payload = margin.on_two_brokers_by_amount(payload, ("fineco",), ("0.0037113", "0"))
    for route in payload["order_routes"]:
        if route["asset_id"] == margin.B:
            route["execution_margin_rate"] = "0.001"
    return _scenario(payload | {"target_fidelity": idle.FIDELITIES[2]})


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_a_gain_nobody_can_see_changes_no_plan(seed: int, monkeypatch: pytest.MonkeyPatch) -> None:
    held = _closed(*_worth_nothing(), seed=seed)
    with monkeypatch.context() as patch:
        patch.setattr(wide_question, "WIDE_QUESTION_THRESHOLD", Fraction(0))
        question = wide_question.WideQuestion(held, seed=seed)
        question.ask(time.monotonic() + 20.0)
        assert question.swapped, "PREMISE: there is a better plan, by less than the threshold"
    first, last = _first_and_last(*_worth_nothing(), seed=seed)
    assert last.report.result.primary_solution == first.report.result.primary_solution
    assert _says(last) == PROVEN


def test_scip_failing_in_the_question_leaves_the_plan_and_no_proof(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(wide_question, "_resume_stage", lambda *_args: solver._SOLVER_ERROR)
    _first, last = _first_and_last(*_hidden())
    assert (_says(last), _bought(last), last.bound) == (LEFT_OPEN, 199, None)
    assert [issue.code for issue in last.report.result.issues] == ["allocation.solver_numerical_error"]


def test_scip_failing_in_the_question_ends_the_run(monkeypatch: pytest.MonkeyPatch) -> None:
    """Another round would ask the same model that failed: the run says its last word, and «keep searching» has nothing to offer."""
    scenario, view = _hidden()
    monkeypatch.setattr(wide_question, "_resume_stage", lambda *_args: solver._SOLVER_ERROR)
    search = solver.PausableSearch(compile_policy_program(scenario, view), seed=1)
    answer = planner._run_round(scenario, view, (), planner._pac_product(None), search, 1, None, 20.0)
    last = answer.finish()
    assert not isinstance(last, PausedRun) and _bought(last) == 199


def test_a_question_that_raises_leaves_the_answer_given(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(wide_question.WideQuestion, "ask", lambda *_args: (_ for _ in ()).throw(RuntimeError("made up")))
    first, last = _first_and_last(*_hidden())
    assert last is first


# --- the plan the question changed to ------------------------------------------------------------------------------------


def test_the_stages_after_the_first_choose_among_the_best_plans() -> None:
    """The question looks at the first stage alone. 200 shares can be bought on either Broker or half and half: one order is the
    plan whatever the seed, as when the prudent model finds it."""
    scenario, view = _scenario(_on_two_brokers("9.995"))
    plans = set()
    for seed in range(1, 6):
        _first, last = _first_and_last(scenario, view, seed)
        assert (_bought(last), _says(last)) == (200, PROVEN)
        plans.add(tuple((row.route_id, str(row.instruction.quantity)) for row in last.report.result.primary_solution.order_rows))
    assert len(plans) == 1 and len(next(iter(plans))) == 1


@pytest.mark.parametrize("cheaper", ["directa", "fineco"])
def test_on_target_first_a_changed_plan_goes_to_the_cheaper_broker(cheaper: str) -> None:
    """The money lost is a stage of its own there, after the distance: the question alone would take either Broker."""
    payload = _on_two_brokers("9.995")
    for route in payload["order_routes"]:
        route["execution_margin_rate"] = "0" if route["broker_id"] == cheaper else "0.01"
    scenario, view = _scenario(payload)
    for seed in (1, 2, 3):
        first, last = _first_and_last(scenario, view, seed)
        assert (_bought(first), _bought(last), _says(last)) == (199, 200, PROVEN)
        assert {row.broker_id for row in last.report.result.primary_solution.order_rows} == {cheaper}


def _a_small_share_behind_a_fee():
    """A share of B for 8 EUR and a fee of 2 beside 197 967 EUR of A: the distance is 0.0006 worse without it. All of A is hidden
    from the prudent model by a cent."""
    entries = asset_entry(pac.ETF_A, "0.99995959"), asset_entry(pac.ETF_B, "0.00004041")
    payload = idle._on(pac._request(*entries, deposits={"salary": {"directa": "197967", "fineco": "10"}}), pac.ETF_B, "fineco")
    for asset, price in zip(payload["assets"], ("29.995", "8.00"), strict=True):
        asset["quote"]["amount"] = price
    payload["brokers"][1]["fee_schedules"] = [{"fee_schedule_id": "fee-fineco", "capability_id": "cap-fineco", "side": "buy", "fixed_fee": {"amount": "2", "currency": "EUR"}}]
    payload["order_routes"][-1]["fee_schedule_id"] = "fee-fineco"
    return _scenario(payload)


def test_on_target_first_no_money_saved_is_worth_a_step_away_from_the_targets() -> None:
    """The threshold is for the question alone. The stages after it hold the distance as closely as a search does: with a
    thousandth of room they would leave the share of B out, to save its fee."""
    first, last = _first_and_last(*_a_small_share_behind_a_fee())
    assert (_bought(first), _bought(last), _says(last)) == (6600, 6601, PROVEN)


@pytest.mark.parametrize("ends", ["open", "refused"])
def test_a_changed_plan_whose_money_lost_is_not_settled_stays_and_is_not_proven(ends: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """The question has closed the distance; the money lost, an objective too, is left open or ends on a plan nobody can pay."""
    scenario, view = _hidden()
    question = wide_question.WideQuestion(_closed(scenario, view), seed=1)
    if ends == "open":
        optimize = solver._optimize_stage
        monkeypatch.setattr(solver, "_optimize_stage", lambda cascade, index, *rest: replace(optimize(cascade, index, *rest), **({"scip_status": "timelimit"} if index == 1 else {})))
    else:
        take, replay = solver._take_candidate, solver._replay

        def refused(cascade, candidate, ordinal):
            with monkeypatch.context() as patch:
                if ordinal == 2:
                    patch.setattr(solver, "_replay", lambda *args: (replay(*args)[0], False))
                take(cascade, candidate, ordinal)

        monkeypatch.setattr(solver, "_take_candidate", refused)
    question.ask(time.monotonic() + 20.0)
    search = question.answer()
    assert (question.exit, question.swapped) == ("confirmed", True)
    assert sum(decision.quanta for decision in search.candidate.decisions if decision.decision_id == _BUY) == 200
    assert planner._conclude(view, search, published=search.candidate).kind == "not_proven"


def test_three_searches_that_all_changed_plan_agree_and_prove_it() -> None:
    result = planner.plan_exact_scenario(_scenario(_on_two_brokers("9.995"))[0], solver_time_budget_seconds=10.0, seeds=(1, 2, 3)).result
    assert (result.proof.kind, result.stop_reason, sum(int(row.instruction.quantity) for row in result.primary_solution.order_rows)) == ("optimal_proven", "completed", 200)


def test_a_changed_plan_the_time_leaves_without_its_later_stages_gets_the_finishing_pass(monkeypatch: pytest.MonkeyPatch) -> None:
    """On the wide model, the only one that holds it."""
    strict, refine = [], planner.refine_plan
    monkeypatch.setattr(planner, "refine_plan", lambda *args, **options: strict.append(options["strict"]) or refine(*args, **options))
    monkeypatch.setattr(wide_question.WideQuestion, "_run_the_later_stages", lambda *_args: None)
    _first, last = _first_and_last(*_hidden())
    assert (_bought(last), _says(last), strict) == (200, ("not_proven", "allocation.exact_proof_not_established", "time_limit"), [True])


# --- the time, the rounds, the process -----------------------------------------------------------------------------------


def _stopped(monkeypatch: pytest.MonkeyPatch, times: int) -> list[float]:
    """The question's first ``times`` turns stop at their limit before they say anything."""
    resume, calls = wide_question._resume_stage, []

    def stop(model, stage, before, left, *rest):
        calls.append(left)
        return replace(before, scip_status="timelimit") if len(calls) <= times else resume(model, stage, before, left, *rest)

    monkeypatch.setattr(wide_question, "_resume_stage", stop)
    return calls


@pytest.mark.parametrize(("case", "shares"), [(_nothing_hidden, 200), (_hidden, 200)], ids=["confirmed", "changed"])
def test_a_question_the_time_leaves_open_goes_on_in_the_next_round(case, shares: int, monkeypatch: pytest.MonkeyPatch) -> None:
    scenario, view = case()
    _stopped(monkeypatch, 2)
    search = solver.PausableSearch(compile_policy_program(scenario, view), seed=1)
    answer = planner._run_round(scenario, view, (), planner._pac_product(None), search, 1, None, 20.0)
    for _round in range(2):
        paused = answer.finish() if isinstance(answer, AnsweredRun) else answer.resume(None, 20.0)
        assert isinstance(paused, PausedRun)
        assert (_says(paused.result), paused.result.bound, paused.result.closed) == (LEFT_OPEN, None, False)
        answer = paused
    last = answer.resume(None, 20.0)
    assert (_says(last), _bought(last)) == (PROVEN, shares)


def test_the_next_round_goes_on_from_the_plan_the_finishing_pass_left(monkeypatch: pytest.MonkeyPatch) -> None:
    """The page shows the finished plan: a later round that went back to the one before it would change the page for the worse."""
    scenario, view = _nothing_hidden()
    _stopped(monkeypatch, 1)
    monkeypatch.setattr(wide_question.WideQuestion, "leaves_tie_breaks", True)
    monkeypatch.setattr(planner, "_finished", lambda _scenario, _view, search, **_options: replace(search, candidate=replace(search.candidate, candidate_id="finished")))
    search = solver.PausableSearch(compile_policy_program(scenario, view), seed=1)
    paused = planner._run_round(scenario, view, (), planner._pac_product(None), search, 1, None, 20.0).finish()
    question = paused.resume.args[2]
    assert question.answer().candidate.candidate_id == "finished"


def test_later_stages_the_time_cuts_go_on_in_the_next_round(monkeypatch: pytest.MonkeyPatch) -> None:
    scenario, view = _hidden()
    question = wide_question.WideQuestion(_closed(scenario, view), seed=1)
    with monkeypatch.context() as patch:
        patch.setattr(wide_question.WideQuestion, "_run_the_later_stages", lambda *_args: None)
        question.ask(time.monotonic() + 20.0)
    assert (question.exit, question.swapped, question.open) == ("confirmed", True, True)
    question.ask(time.monotonic() + 20.0)
    assert not question.open and planner._conclude(view, question.answer(), published=question.answer().candidate).kind == "optimal_proven"


def test_a_question_with_no_time_left_is_not_started(monkeypatch: pytest.MonkeyPatch) -> None:
    question = wide_question.WideQuestion(_closed(*_hidden()), seed=1)
    monkeypatch.setattr(wide_question, "compile_policy_program", lambda *_args, **_options: pytest.fail("a model was built"))
    question.ask(time.monotonic())
    assert (question.exit, question.open) == (None, True)


def test_keep_searching_is_offered_for_an_open_question_and_not_after_a_refusal(monkeypatch: pytest.MonkeyPatch) -> None:
    offered = []
    options = {"solver_time_budget_seconds": 6.0, "seeds": (1, 2, 3), "between_rounds": lambda result: offered.append(result.proof.reason_code)}
    scenario, _view = _a_cent_short()
    assert planner.plan_exact_scenario(scenario, **options).result.proof.reason_code == PROOF_NOT_CONFIRMED_REASON
    assert offered == []
    _stopped(monkeypatch, 1)
    scenario, _view = _nothing_hidden()
    planner.plan_exact_scenario(scenario, **options)
    assert offered == ["allocation.exact_proof_not_established"]


def test_an_open_question_is_answered_when_the_search_goes_on(monkeypatch: pytest.MonkeyPatch) -> None:
    _stopped(monkeypatch, 1)
    scenario, _view = _hidden()
    seen = []

    def go_on(result):
        seen.append(result.stop_reason)
        return planner.RoundBudget(6.0, None)

    result = planner.plan_exact_scenario(scenario, solver_time_budget_seconds=6.0, seeds=(1, 2, 3), between_rounds=go_on).result
    assert (seen, result.proof.kind, int(result.primary_solution.order_rows[0].instruction.quantity)) == (["time_limit"], "optimal_proven", 200)


@pytest.mark.parametrize("in_rounds", [False, True], ids=["one-go", "rounds"])
def test_a_process_killed_in_the_question_costs_the_word_and_nothing_else(in_rounds: bool, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(seed_runs, "_GRACE_SECONDS", 1.0)
    monkeypatch.setattr(wide_question.WideQuestion, "ask", lambda *_args: os._exit(1))
    merged, seen = planner._merged_outcome, []
    monkeypatch.setattr(planner, "_merged_outcome", lambda runs, *args: seen.extend(runs) or merged(runs, *args))
    scenario, _view = _nothing_hidden()
    result = planner.plan_exact_scenario(scenario, solver_time_budget_seconds=6.0, seeds=(1, 2, 3), between_rounds=(lambda _result: None) if in_rounds else None).result
    assert [run.failure for run in seen] == [None] * 3
    assert (result.proof.kind, result.proof.reason_code, result.stop_reason, int(result.primary_solution.order_rows[0].instruction.quantity)) == (*NOT_CONFIRMED, 200)


def test_the_closed_search_lets_its_model_go_before_the_question(monkeypatch: pytest.MonkeyPatch) -> None:
    """The memory limit is the whole job's: three searches and three wide models together could end it."""
    scenario, view = _hidden()
    search = solver.PausableSearch(compile_policy_program(scenario, view), seed=1)
    with pytest.raises(RuntimeError, match="open search"):
        search.release()
    answer = planner._run_round(scenario, view, (), planner._pac_product(None), search, 1, None, 20.0)
    assert search.program.model is None and search._cascade.program.model is None
    question = answer.finish.args[2]
    assert question.search.program.model is None


# --- the late wide model -------------------------------------------------------------------------------------------------


def test_the_late_wide_model_counts_its_own_build(monkeypatch: pytest.MonkeyPatch) -> None:
    given, solve, build = [], planner.solve_policy_program, planner.compile_policy_program
    monkeypatch.setattr(planner, "solve_policy_program", lambda program, **options: given.append(options["time_budget_seconds"]) or solve(program, **options))
    monkeypatch.setattr(planner, "compile_policy_program", lambda *args, **options: time.sleep(0.5) or build(*args, **options))
    scenario, view = _hidden()
    planner._search(scenario, view, checkpoint=None, seed=1, outer=True, solver_time_budget_seconds=3.0, until=time.monotonic() + 3.0)
    assert 1.0 < given[0] <= 2.5
