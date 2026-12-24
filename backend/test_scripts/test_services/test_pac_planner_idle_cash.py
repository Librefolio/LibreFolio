"""The idle cash of a PAC buys nothing (lot PN-ESITO of release 1.5, plan §9.67; the developer, 24/12/2026).

Idle cash is selected cash that, from where it is, reaches no target: no purchase there, and no transfer. The plan moves the
cash it can move; it never buys with the rest, and a limit only that rest could honour has no solution. Every purchase on that
Broker is paid by the plan's money that is there or gets there.

Unless a case says otherwise: ETF A is bought on Directa and is the whole target, ETF B at 0 % on Fineco alone; 500 € are
deposited on Directa and 1 000 € are on Fineco. A unit is worth 1 €, with no fee, so every figure is a sum done by hand.
"""

from __future__ import annotations

import copy
import random
from dataclasses import replace
from fractions import Fraction
from itertools import product

import pytest

from backend.app.schemas.pac_allocator.preview import PAC_TOOL_OUTPUT_ADAPTER, REBALANCER_TOOL_INPUT_ADAPTER, REBALANCER_TOOL_OUTPUT_ADAPTER
from backend.app.schemas.pac_allocator.request import PacPlannerRequest
from backend.app.services.pac_allocator import planner
from backend.app.services.pac_allocator.compiler import compile_policy_program
from backend.app.services.pac_allocator.evaluation.evaluator import build_exact_policy_view, evaluate_exact_candidate
from backend.app.services.pac_allocator.evaluation.idle_cash import idle_groups
from backend.app.services.pac_allocator.evaluation.scenario import build_scenario_index
from backend.app.services.pac_allocator.models import ExactEvaluation, ExactPlannerScenario
from backend.app.services.pac_allocator.numeric import ExactRatio as R
from backend.app.services.pac_allocator.planner import plan_pac_allocation, plan_rebalancing
from backend.test_scripts.test_services import _reb_small_requests as reb
from backend.test_scripts.test_services import test_pac_planner_pac_cash as pac
from backend.test_scripts.test_services import test_pac_planner_wasted_fee as walked
from backend.test_scripts.test_services._pac_exhaustive_oracle import run_exhaustive_oracle
from backend.test_scripts.test_services._pac_synthetic_requests import amount_limit, asset_entry, cash_entry, share_limit
from backend.test_scripts.test_services.test_pac_planner_cash_rule import _candidate

A, B = pac.ETF_A, pac.ETF_B
FIDELITIES = [{"kind": "target_first"}, {"kind": "level", "level": "balanced"}, {"kind": "level", "level": "faithful"}]
FINECO = ("fineco", "EUR")


def _on(payload: dict, asset: str, *brokers: str) -> dict:
    """The one purchase route of ``asset`` as one route on each of ``brokers``."""
    (route,) = [item for item in payload["order_routes"] if item["asset_id"] == asset]
    payload["order_routes"].remove(route)
    payload["order_routes"] += [copy.deepcopy(route) | {"route_id": f"{route['route_id']}-{broker}", "broker_id": broker, "capability_id": f"cap-{broker}"} for broker in brokers]
    return payload


def _with_broker(payload: dict, name: str) -> dict:
    row = copy.deepcopy(payload["brokers"][0]) | {"broker_id": name, "identity": {"kind": "manual_broker", "name": name}}
    row["capabilities"][0]["capability_id"] = f"cap-{name}"
    payload["brokers"].append(row)
    return payload


def _with_fee(payload: dict, broker: str, amount: int) -> dict:
    (row,) = [item for item in payload["brokers"] if item["broker_id"] == broker]
    row["fee_schedules"] = [{"fee_schedule_id": f"fee-{broker}", "capability_id": f"cap-{broker}", "side": "buy", "fixed_fee": pac._eur(amount), "rate": "0"}]
    for route in payload["order_routes"]:
        if route["broker_id"] == broker:
            route["fee_schedule_id"] = f"fee-{broker}"
    return payload


def _case(*, held: dict | None = None, deposits: dict | None = None, moves: dict | None = None, cash: tuple = (), usd: bool = False, **limits) -> dict:
    """The case above; ``limits`` are ETF B's."""
    payload = pac._request(asset_entry(A, "1"), asset_entry(B, "0", **limits), *cash, deposits=deposits or {"salary": {"directa": "500"}}, held={FINECO: "1000"} if held is None else held, moves=moves, usd=usd)
    return _on(payload, B, "fineco")


def _run(payload: dict):
    result = plan_pac_allocation(PacPlannerRequest.model_validate(payload), solver_time_budget_seconds=10.0, seeds=(1, 2, 3))
    assert PAC_TOOL_OUTPUT_ADAPTER.validate_json(PAC_TOOL_OUTPUT_ADAPTER.dump_json(result), strict=True) == result
    return result


def _final_cash(solution, broker: str) -> Fraction:
    return sum((Fraction(row.final_spendable) for row in solution.ledger_rows if row.broker_id == broker), Fraction())


def _bought(result) -> dict[str, Fraction]:
    assert (result.result_state, result.proof.kind) == ("ready_incumbent", "optimal_proven"), [issue.code for issue in result.issues]
    return pac._bought(result.primary_solution)


def _refused(result) -> list[str]:
    """The entries a «no solution with these limits» names."""
    assert result.result_state == "ready_infeasible"
    assert {issue.code for issue in result.issues} == {"allocation.bounds_unsatisfiable"}
    return [issue.path.entity_id for issue in result.issues]


# -- a limit the idle cash alone could honour (1a, 1b) -------------------------------------


@pytest.mark.parametrize("fidelity", FIDELITIES, ids=["target-first", "balanced", "faithful"])
@pytest.mark.parametrize("minimum", [amount_limit("300"), share_limit("0.6")], ids=["amount", "share"])
def test_a_minimum_only_idle_cash_could_buy_has_no_solution(minimum: dict, fidelity: dict) -> None:
    """At least 300 € of B, bought on Fineco alone, and no road takes the deposit there: the 1 000 € there are not the plan's."""
    assert _refused(_run(_case(minimum=minimum) | {"target_fidelity": fidelity})) == [B]


@pytest.mark.parametrize("entry", [cash_entry("fineco", "EUR", weight="0", maximum=amount_limit("500")), {"kind": "other_cash", "weight": "0", "minimum": None, "maximum": amount_limit("500")}], ids=["one-cash", "all-the-cash"])
def test_a_maximum_only_a_purchase_with_idle_cash_could_honour_has_no_solution(entry: dict) -> None:
    assert _refused(_run(_case(cash=(entry,)))) == ["fineco:EUR" if entry["kind"] == "cash" else "other_cash"]


# -- the cash that can be moved is the plan's ----------------------------------------------


@pytest.mark.parametrize(
    ("road", "limits", "bought"),
    [
        pytest.param(1000, {}, {A: 1500, B: 0}, id="moves-it-all"),
        pytest.param(1000, {"minimum": amount_limit("300")}, {A: 1200, B: 300}, id="keeps-what-the-minimum-costs"),
        # 300 € have no road and stay: 700 are the plan's, 300 of them buy B and 400 are moved.
        pytest.param(700, {"minimum": amount_limit("300")}, {A: 900, B: 300}, id="a-road-for-enough"),
        pytest.param(300, {"minimum": amount_limit("300")}, {A: 500, B: 300}, id="a-road-for-just-enough"),
    ],
)
def test_a_minimum_is_paid_by_the_cash_that_could_leave(road: int, limits: dict, bought: dict) -> None:
    result = _run(_case(moves={("fineco", "directa"): str(road)}, **limits))

    assert _bought(result) == bought
    assert _final_cash(result.primary_solution, "fineco") == 1000 - road


def test_a_road_for_less_than_the_minimum_has_no_solution() -> None:
    """200 € could leave Fineco, so 200 € are all the plan can spend there."""
    assert _refused(_run(_case(moves={("fineco", "directa"): "200"}, minimum=amount_limit("300")))) == [B]


@pytest.mark.parametrize("road", [1000, 500])
def test_a_maximum_on_a_cash_moves_it_where_there_is_a_road(road: int) -> None:
    result = _run(_case(moves={("fineco", "directa"): str(road)}, cash=(cash_entry("fineco", "EUR", weight="0", maximum=amount_limit("500")),)))

    assert _bought(result) == {A: 500 + road, B: 0}


def test_a_minimum_is_bought_where_the_plan_has_money() -> None:
    """B is on Directa too: 300 € of the deposit buy it there."""
    result = _run(_on(_case(minimum=amount_limit("300")), B, "fineco", "directa"))

    assert _bought(result) == {A: 200, B: 300}
    assert _final_cash(result.primary_solution, "fineco") == 1000


def test_a_deposit_that_can_reach_the_broker_pays_the_minimum() -> None:
    """The rule to the letter: of the 500 € of new money 300 go to Fineco and buy B, beside 1 000 € that stay as they were."""
    payload = _case(deposits={"salary": {"directa": "500", "fineco": "300"}}, minimum=amount_limit("300"))
    payload["contributions"][0]["amount"]["amount"] = "500"
    result = _run(payload)

    assert _bought(result) == {A: 200, B: 300}
    assert _final_cash(result.primary_solution, "fineco") == 1000


def test_a_deposit_with_no_other_road_is_idle_too() -> None:
    """300 € that can only go to Fineco reach no target from there: depositing them does not make them the plan's money."""
    assert _refused(_run(_case(deposits={"salary": {"directa": "500"}, "gift": {"fineco": "300"}}, minimum=amount_limit("300")))) == [B]


@pytest.mark.parametrize(("road", "solved"), [(500, True), (499, False)])
def test_only_what_a_deposit_could_take_elsewhere_is_the_plans(road: int, solved: bool) -> None:
    """Of a deposit of 500 €, Directa takes 200 at most, so 300 are idle wherever they are. A purchase of 200 € on Fineco needs
    the 300 there first: with a road for one euro less, the last euro would be idle cash."""
    payload = _case(held={}, deposits={"salary": {"directa": "200", "fineco": str(road)}}, minimum=amount_limit("200"))
    payload["contributions"][0]["amount"]["amount"] = "500"
    result = _run(payload)

    if not solved:
        assert _refused(result) == [B]
        return
    assert _bought(result) == {A: 0, B: 200}
    assert _final_cash(result.primary_solution, "fineco") == 300


@pytest.mark.parametrize("limits", [{"minimum": amount_limit("300")}, {}], ids=["minimum", "maximum"])
def test_money_parked_on_a_third_broker_does_not_pay_for_idle_cash(limits: dict) -> None:
    """The deposit can also go to Trade, which buys nothing. Leaving 300 € there would bring the idle cash of all the Brokers
    together back to where it was: each Broker answers for its own."""
    cash = () if limits else (cash_entry("fineco", "EUR", weight="0", maximum=amount_limit("500")),)
    payload = _with_broker(_case(deposits={"salary": {"directa": "500", "trade": "500"}}, held={FINECO: "1000", ("trade", "EUR"): "10"}, cash=cash, **limits), "trade")

    payload["contributions"][0]["amount"]["amount"] = "500"

    assert _refused(_run(payload)) == (["fineco:EUR"] if cash else [B])


# -- a purchase nobody asked for (1d) ------------------------------------------------------


@pytest.mark.parametrize("fee", [5, 20])
@pytest.mark.parametrize("fidelity", FIDELITIES, ids=["target-first", "balanced", "faithful"])
def test_idle_cash_never_buys_to_make_up_for_a_cost(fidelity: dict, fee: int) -> None:
    """No limit, and a fee on Directa: the plan bought some of B with the idle cash, whose loss came off the plan's costs."""
    result = _run(_with_fee(_case(), "directa", fee) | {"target_fidelity": fidelity})

    assert _bought(result) == {A: 500 - fee, B: 0}
    assert _final_cash(result.primary_solution, "fineco") == 1000


@pytest.mark.parametrize("fidelity", FIDELITIES, ids=["target-first", "balanced", "faithful"])
@pytest.mark.parametrize("road", [None, 300], ids=["no-road", "a-road-for-300"])
def test_two_idle_currencies_never_buy_to_make_up_for_a_cost(road: int | None, fidelity: dict) -> None:
    """1 000 € and 100 USD on Fineco, 5 % lost in each conversion, and B in dollars. The row does not charge the plan for a
    conversion made there: that must not make a purchase of B worth it, with or without money of the plan on Fineco."""
    payload = _with_fee(_b_in_dollars(_case(held={FINECO: "1000", ("fineco", "USD"): "100"}, moves={("fineco", "directa"): str(road)} if road else None, usd=True)), "directa", 20)
    payload["fx_spread_rate"] = "0.05"
    result = _run(payload | {"target_fidelity": fidelity})

    assert _bought(result) == {A: 480 + (road or 0), B: 0}
    assert _final_cash(result.primary_solution, "fineco") == 1100 - (road or 0)
    assert not result.primary_solution.conversions


@pytest.mark.parametrize("fidelity", FIDELITIES, ids=["target-first", "balanced", "faithful"])
def test_two_idle_brokers_joined_by_a_deposit_never_buy_to_make_up_for_a_cost(fidelity: dict) -> None:
    """800 € of which Directa takes 500 at most, so 300 are idle and can go to Fineco or to Trade, which hold idle cash and buy
    B: the two answer together, and the plan could park on one what it spends on the other."""
    payload = _with_broker(_case(deposits={"salary": {"directa": "500", "fineco": "800", "trade": "800"}}, held={FINECO: "1000", ("trade", "EUR"): "1000"}), "trade")
    payload = _with_fee(_on(payload, B, "fineco", "trade"), "directa", 20)
    payload["contributions"][0]["amount"]["amount"] = "800"
    normalized = pac._normalized(payload).normalized
    (group,) = idle_groups(normalized, build_scenario_index(normalized), None)
    assert group.cells == {FINECO, ("trade", "EUR")}, "PREMISE: one account for the two Brokers"
    result = _run(payload | {"target_fidelity": fidelity})

    assert _bought(result) == {A: 480, B: 0}


# -- its own conversions stay free ---------------------------------------------------------


def test_idle_cash_still_converts_for_the_minimum_of_a_cash() -> None:
    """At least 300 USD on Fineco, whose cash is all in euros at 1 to 1: a conversion of its own is no purchase."""
    payload = _case(cash=(cash_entry("fineco", "USD", weight="0", minimum=amount_limit("300")),), held={FINECO: "1000", ("fineco", "USD"): "1"}, usd=True)
    result = _run(payload)

    assert _bought(result) == {A: 500, B: 0}
    (conversion,) = result.primary_solution.conversions
    assert (Fraction(conversion.source_debit.amount), conversion.destination_credit.currency) == (299, "USD")


@pytest.mark.parametrize("fidelity", FIDELITIES, ids=["target-first", "balanced", "faithful"])
@pytest.mark.parametrize(
    ("limits", "bought"),
    [
        pytest.param({}, {A: 800, B: 0}, id="moves-it-all"),
        pytest.param({"minimum": amount_limit("300")}, {A: 500, B: 300}, id="spends-it-all"),
        pytest.param({"minimum": amount_limit("299")}, {A: 501, B: 299}, id="spends-and-moves-it-all"),
    ],
)
def test_in_two_currencies_the_plans_money_is_used_to_the_last_euro(limits: dict, bought: dict, fidelity: dict) -> None:
    """1 000 € and 100 USD on Fineco, B in dollars, and a road for 300 €: with a margin on its row the model kept one euro back
    and called that plan proven."""
    payload = _b_in_dollars(_case(held={FINECO: "1000", ("fineco", "USD"): "100"}, moves={("fineco", "directa"): "300"}, usd=True, **limits))
    result = _run(payload | {"target_fidelity": fidelity})

    assert _bought(result) == bought
    assert _final_cash(result.primary_solution, "fineco") == 800


# -- the model where the rule has nothing to say -------------------------------------------


@pytest.mark.parametrize(
    "payload",
    [
        pytest.param(lambda: _case(held={}), id="no-idle-cash"),
        pytest.param(lambda: _case(moves={("fineco", "directa"): "1000"}), id="a-road-for-all-of-it"),
        pytest.param(lambda: pac._request(asset_entry(A, "1"), deposits={"salary": {"directa": "500"}}, held={FINECO: "1000"}), id="nothing-to-buy-there"),
    ],
)
def test_the_model_is_untouched_where_no_idle_cash_can_buy(payload) -> None:
    result = pac._normalized(payload())
    assert result.ready, [issue.code for issue in result.issues]

    assert idle_groups(result.normalized, build_scenario_index(result.normalized), None) == ()
    assert not [name for name in walked._names(result.normalized) if name.startswith("idle_cash")]


# -- every plan of small cases -------------------------------------------------------------


def _small(payload: dict, *, spread: R = R(0), most: int = 300, dollar_step: int = 50) -> ExactPlannerScenario:
    """A request with its money and its orders in steps of 50, so that every plan can be walked."""
    result = pac._normalized(payload)
    assert result.ready, [issue.code for issue in result.issues]
    scenario = result.normalized
    scenario = replace(scenario, fx_spread_rate=spread, currency_specs=tuple(replace(item, minor_unit=R(dollar_step if item.currency == "USD" else 50)) for item in scenario.currency_specs))
    brokers = tuple(replace(broker, capabilities=tuple(replace(item, order_step=R(50)) for item in broker.capabilities)) for broker in scenario.brokers)
    return replace(scenario, brokers=brokers, order_routes=tuple(replace(route, cap=replace(route.cap, value=R(most))) for route in scenario.order_routes))


def _b_in_dollars(payload: dict) -> dict:
    payload["assets"][1]["quote"]["currency"] = "USD"
    return payload


def _half_idle_deposit(road: int) -> dict:
    """400 € of which Directa takes 200 at most: 200 are idle, and what Fineco gets past them is the plan's."""
    payload = _case(held={FINECO: "100"}, deposits={"salary": {"directa": "200", "fineco": str(road)}}, minimum=amount_limit("200"))
    payload["contributions"][0]["amount"]["amount"] = "400"
    return payload


# The scenario, then the idle cash of Fineco counted by hand: what is there at the start, and the idle part of the deposit.
SMALL_CASES = {
    "fee": (lambda: _small(_with_fee(_case(deposits={"salary": {"directa": "300"}}, held={FINECO: "200"}), "directa", 100)), 200, 0),
    "minimum": (lambda: _small(_case(deposits={"salary": {"directa": "300"}}, held={FINECO: "200"}, minimum=amount_limit("100"))), 200, 0),
    "road": (lambda: _small(_with_fee(_case(deposits={"salary": {"directa": "100"}}, held={FINECO: "300"}, moves={("fineco", "directa"): "200"}, minimum=amount_limit("100")), "fineco", 50)), 100, 0),
    "deposit-half-idle": (lambda: _small(_half_idle_deposit(400)), 100, 200),
    "deposit-half-idle-too-little": (lambda: _small(_half_idle_deposit(350)), 100, 200),
    # 200 € and 50 USD on Fineco, B in dollars, and a conversion that loses half: 100 € of the 200 can leave.
    "two-currencies": (lambda: _small(_b_in_dollars(_case(deposits={"salary": {"directa": "100"}}, held={FINECO: "200", ("fineco", "USD"): "50"}, moves={("fineco", "directa"): "100"}, usd=True, minimum=amount_limit("50"))), spread=R(1, 2), most=100, dollar_step=25), 150, 0),
}


_WALKED: dict[str, list] = {}


def _walk(name: str) -> list[tuple[dict[str, int], ExactEvaluation]]:
    """Every plan of a small case no other rule refuses, with its replay."""
    if name in _WALKED:
        return _WALKED[name]
    scenario = SMALL_CASES[name][0]()
    view = build_exact_policy_view(scenario)
    plans = _WALKED.setdefault(name, [])
    for quanta in product(*(range(access.lower_quanta, access.upper_quanta + 1) for access in view.decisions)):
        plan = dict(zip((access.decision_id for access in view.decisions), quanta, strict=True))
        evaluation = evaluate_exact_candidate(scenario, view, _candidate(view, plan))
        if not set(evaluation.conflict_codes) - {"IDLE_CASH_KEPT"}:
            plans.append((plan, evaluation))
    return plans


def _idle_cash_left(evaluation: ExactEvaluation, idle_deposit: int) -> R:
    """What Fineco ends with, the other way round from the engine: its final cash, the idle deposit still to make, and what its
    conversions cost. Every rate is 1."""
    sent = sum((item.amount for item in evaluation.funding_transfers if item.source_kind == "contribution" and item.destination_broker_id == "fineco"), R(0))
    cash = sum((row.final_spendable for row in evaluation.ledgers if row.broker_id == "fineco"), R(0))
    return cash + max(R(0), R(idle_deposit) - sent) + sum((item.source_debit - item.posted_destination_credit for item in evaluation.fx), R(0))


@pytest.mark.parametrize("name", list(SMALL_CASES))
def test_the_replay_refuses_the_plans_that_spend_idle_cash_and_no_other(name: str) -> None:
    _scenario, at_start, idle_deposit = SMALL_CASES[name]
    kept = {True: [], False: []}
    for _plan, evaluation in _walk(name):
        kept[evaluation.feasible].append(_idle_cash_left(evaluation, idle_deposit) >= R(at_start + idle_deposit))

    assert kept[False], "PREMISE: some plan spends idle cash and breaks no other rule"
    assert not any(kept[False]), "refused although the idle cash is whole"
    assert all(kept[True]), "accepted although idle cash was spent"


@pytest.mark.parametrize("name", list(SMALL_CASES))
def test_both_models_hold_the_plans_the_replay_accepts_and_no_other(name: str) -> None:
    """Every amount is a whole step, so no rounding tells the prudent model from the wide one."""

    def holds(program, plan: dict[str, int]) -> bool:
        # Fixed by rows: the model holds some purchases at zero by their bounds, which must stay.
        for decision_id, quanta in plan.items():
            program.model.addCons(program.variables.quanta[decision_id] == quanta)
        program.model.optimize()
        return program.model.getStatus() == "optimal"

    scenario = SMALL_CASES[name][0]()
    view = build_exact_policy_view(scenario)
    walked_plans = random.Random(7).sample(_walk(name), min(60, len(_walk(name))))
    for plan, evaluation in walked_plans:
        for outer in (False, True):
            assert holds(compile_policy_program(scenario, view, outer=outer), plan) == evaluation.feasible, (outer, plan)


@pytest.mark.parametrize("fidelity", walked.FIDELITIES, ids=["target-first", "balanced", "faithful"])
@pytest.mark.parametrize("name", list(SMALL_CASES))
def test_the_solver_answers_as_every_plan_walked(name: str, fidelity) -> None:
    """No false «proven» and no false «no solution»."""
    scenario = replace(SMALL_CASES[name][0](), target_fidelity=fidelity)
    view = build_exact_policy_view(scenario)
    result = run_exhaustive_oracle(scenario, view)
    outcome = planner.plan_exact_scenario(scenario, solver_time_budget_seconds=10.0).result
    if result.best_candidate is None:
        assert (outcome.result_state, outcome.proof.kind) == ("ready_infeasible", "infeasibility_proven")
        return
    _view, evaluation, _plan = walked._solve(scenario)
    named = [code for code in ("target_distance", "wealth_loss", "plan_score") if code in result.objective_codes]

    assert outcome.proof.kind == "optimal_proven"
    assert [walked._values(view, evaluation)[code] for code in named] == [walked._values(view, result.best_evaluation)[code] for code in named]


# -- the Rebalancer has no idle cash (1c) --------------------------------------------------


@pytest.mark.parametrize("limit", ["minimum", "maximum"])
def test_a_rebalancer_all_in_cash_buys_what_a_limit_asks(limit: str) -> None:
    """All the target is cash, and a limit asks for an ETF at 0 %: its base is all the wealth, so the purchase is a plan like
    any other. 100 € of the ETF are held, and the fee is 5 €."""
    payload = reb.request("all-in-cash", holdings={"asset-a": "100"}, cash="1000", weights={"asset-a": "1"}, fidelity={"kind": "target_first"})
    asset = asset_entry("asset-a", "0", minimum=amount_limit("300") if limit == "minimum" else None)
    payload["target_weights"] = [asset, cash_entry(reb.BROKER, "EUR", weight="1", maximum=amount_limit("700") if limit == "maximum" else None)]
    result = plan_rebalancing(REBALANCER_TOOL_INPUT_ADAPTER.validate_python(payload), solver_time_budget_seconds=10.0, seeds=(1, 2, 3))

    assert REBALANCER_TOOL_OUTPUT_ADAPTER.validate_json(REBALANCER_TOOL_OUTPUT_ADAPTER.dump_json(result), strict=True) == result
    assert result.result_state == "ready_incumbent", [issue.code for issue in result.issues]
    assert _bought(result) == {"asset-a": 300 if limit == "minimum" else 395}
