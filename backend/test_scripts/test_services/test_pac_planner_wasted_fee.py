"""Paying a cost never brings a plan nearer its target (release 1.5, plan §9.60).

A cash with a weight can end above it, with nowhere free to send the excess. Until 1.4 a fee paid from there took money away
from where it was too much and put it in the «uninvested» part, where it weighed less: the distance went down, and the plan
split an order in two only to pay a second fee. Now the money lost counts as if it were still in a cash, the one where it
weighs most, so ``D`` is the worst case among the ways of giving it back:

- the three smallest cases the defect was seen on, each solved for real: one fee less;
- the property itself, on the formula and on every plan of small cases of both Tools: with the same Assets, burning money from
  any cash never comes nearer;
- without a cash with a weight nothing moves: the same distance, the same model;
- the model reads the same distance as the exact replay, the PAC's cash with no road to a purchase included;
- against every plan walked one by one, SCIP's is the best.
"""

from __future__ import annotations

import random
from collections import defaultdict
from dataclasses import dataclass, replace
from fractions import Fraction
from itertools import product

import pytest
from pydantic import ValidationError

from backend.app.schemas.pac_allocator.exact import money_fraction
from backend.app.schemas.pac_allocator.request import PacPlannerRequest
from backend.app.services.pac_allocator.compiler import compile_policy_program
from backend.app.services.pac_allocator.evaluation.economics import final_cash_by_cell
from backend.app.services.pac_allocator.evaluation.evaluator import build_exact_policy_view, evaluate_exact_candidate
from backend.app.services.pac_allocator.evaluation.facts import rebalancer_score_of
from backend.app.services.pac_allocator.evaluation.limits import plan_reference
from backend.app.services.pac_allocator.evaluation.scenario import build_scenario_index
from backend.app.services.pac_allocator.evaluation.solver_view import solver_view_objectives
from backend.app.services.pac_allocator.models import CandidateActionVector, CandidateDecision, ExactCashEntry, ExactEvaluation, ExactLimit, ExactPlannerScenario, ExactPolicyView, ExactTargetFidelity, ExactTransferLane
from backend.app.services.pac_allocator.planner import plan_pac_allocation
from backend.app.services.pac_allocator.solver import solve_policy_program
from backend.test_scripts.test_services import _reb_small_cases as cases
from backend.test_scripts.test_services import test_pac_planner_pac_cash as pac
from backend.test_scripts.test_services._pac_synthetic_requests import amount_limit, asset_entry, cash_entry

R = cases.R
X, Y = cases.BROKER, cases.BROKER_Y
TARGET_FIRST = ExactTargetFidelity(kind="target_first", distance_weight=None)
FAITHFUL = ExactTargetFidelity(kind="weighted", distance_weight=R(4))
FIDELITIES = [pytest.param(TARGET_FIRST, id="target-first"), pytest.param(FAITHFUL, id="faithful"), pytest.param(cases.pac_models.BALANCED_FIDELITY, id="balanced")]


def _fraction(value) -> Fraction:
    return Fraction(value.numerator, value.denominator)


def _row(broker_id: str, weight) -> ExactCashEntry:
    return ExactCashEntry(broker_id=broker_id, currency="EUR", weight=weight, minimum=None, maximum=None)


def _aim(scenario: ExactPlannerScenario, weight, rows: tuple[ExactCashEntry, ...], *, at_most: dict[str, object] | None = None) -> ExactPlannerScenario:
    """Every Asset at ``weight`` and the cash ``rows``, with a maximum in euros on some Assets. The model keeps a hair below the
    maximum of an Asset with several routes (``constraints.limits``), so each stays half a step above the round amount."""
    limits = {asset_id: ExactLimit(kind="amount", value=amount) for asset_id, amount in (at_most or {}).items()}
    return replace(scenario, cash_entries=rows, target_weights=tuple(replace(item, weight=weight, maximum=limits.get(item.asset_id)) for item in scenario.target_weights))


def _with_fee(scenario: ExactPlannerScenario, amount: int) -> ExactPlannerScenario:
    fee = cases.money(R(amount))
    return replace(scenario, brokers=tuple(replace(broker, fee_schedules=tuple(replace(item, fixed_fee=fee) for item in broker.fee_schedules)) for broker in scenario.brokers))


def split_purchase(fidelity: ExactTargetFidelity = TARGET_FIRST, *, rows: tuple[str, ...] = (X, Y), step: int = 1) -> ExactPlannerScenario:
    """100 € of one ETF, sold by two Brokers with 500 € each and 5 € an order: 300 € at most of it, 10 % in cash per row."""
    base = cases.scenario("split-purchase", holdings={"asset:a": R(100)}, cash=R(500), weights={"asset:a": cases.ONE}, amount_step=R(step), target_fidelity=fidelity)
    (broker,), (route,), (cash,) = base.brokers, base.order_routes, base.existing_cash
    both_ways = tuple(ExactTransferLane(source_broker_id=source, destination_broker_id=destination, currency="EUR") for source, destination in ((X, Y), (Y, X)))
    second = replace(
        base,
        brokers=(broker, replace(broker, broker_id=Y, name=Y)),
        existing_cash=(cash, replace(cash, cash_id="cash:y:eur", broker_id=Y)),
        order_routes=(route, replace(route, route_id=f"{route.route_id}:y", broker_id=Y)),
        transfer_lanes=both_ways,
    )
    return _aim(second, R(10 - len(rows), 10), tuple(_row(broker_id, R(1, 10)) for broker_id in rows), at_most={"asset:a": R(300) + R(step, 2)})


def split_sale(fidelity: ExactTargetFidelity = TARGET_FIRST) -> ExactPlannerScenario:
    """The page's own shape, 10 000 €: A on two Brokers, 4 000 € at most of it; B takes 100 € more; 5 % in cash on each Broker
    and 5 € an order."""
    base = _with_fee(cases.t7(amount_step=R(100), caps={"asset:b": R(100)}, target_fidelity=fidelity), 5)
    return _aim(base, R(45, 100), (_row(X, R(5, 100)), _row(Y, R(5, 100))), at_most={"asset:a": R(4050)})


def pac_two_routes(fidelity: ExactTargetFidelity = TARGET_FIRST, *, stuck: int = 0, step: int = 1) -> ExactPlannerScenario:
    """1 000 € already on Directa, an ETF with two purchase routes of 5 € each and 500 € at most, 10 % in cash there; ``stuck``
    euros on Fineco reach nothing."""
    held = {("directa", "EUR"): "1000"} | ({("fineco", "EUR"): str(stuck)} if stuck else {})
    result = pac._normalized(pac._request(asset_entry(pac.ETF_A, "0.9"), cash_entry("directa", "EUR", weight="0.1"), deposits={}, held=held))
    assert result.ready, [issue.code for issue in result.issues]
    scenario = _with_fee(replace(result.normalized, target_fidelity=fidelity), 5)
    (route,) = scenario.order_routes
    capability = lambda item: replace(item, order_step=R(step)) if item.kind == "whole_quantity" else item  # noqa: E731
    scenario = replace(
        scenario,
        brokers=tuple(replace(broker, capabilities=tuple(capability(item) for item in broker.capabilities)) for broker in scenario.brokers),
        order_routes=(route, replace(route, route_id=f"{route.route_id}:second")),
    )
    return _aim(scenario, R(9, 10), scenario.cash_entries, at_most={pac.ETF_A: R(500) + R(step, 2)})


def _solve(scenario: ExactPlannerScenario, seed: int = 1) -> tuple[ExactPolicyView, ExactEvaluation, dict[str, int]]:
    view = build_exact_policy_view(scenario)
    result = solve_policy_program(compile_policy_program(scenario, view), time_budget_seconds=30.0, seed=seed)
    assert (result.outcome, result.anomaly) == ("incumbent", None)
    evaluation = evaluate_exact_candidate(scenario, view, result.candidate)
    assert (evaluation.candidate_valid, evaluation.feasible) == (True, True), evaluation.conflict_codes
    return view, evaluation, {item.decision_id: item.quanta for item in result.candidate.decisions if item.quanta}


def _values(view: ExactPolicyView, evaluation: ExactEvaluation) -> dict[str, Fraction]:
    by_ref = {item.ref_id: _fraction(item.value) for item in evaluation.objectives}
    return {ref.code: by_ref[ref.ref_id] for ref in view.objectives}


@dataclass(frozen=True)
class _Plan:
    """One feasible plan, replayed exactly: its Assets, its cash by cell, the two objectives, and ``T − V`` of the cash with no road."""

    assets: tuple[Fraction, ...]
    cash: dict[tuple[str, str], Fraction]
    distance: Fraction
    lost: Fraction
    reference: Fraction
    stuck_missing: Fraction


def _every_plan(scenario: ExactPlannerScenario) -> list[_Plan]:
    """Every feasible plan of a small case, counted «Target first». A plan that sends money both ways between two Brokers is not
    walked: the cash rule refuses it."""
    scenario = replace(scenario, target_fidelity=TARGET_FIRST)
    view, index = build_exact_policy_view(scenario), build_scenario_index(scenario)
    boxes = [range(access.lower_quanta, access.upper_quanta + 1) for access in view.decisions]
    lanes = [at for at, access in enumerate(view.decisions) if access.family == "broker_transfer"]
    plans = []
    for quanta in product(*boxes):
        if sum(quanta[at] > 0 for at in lanes) > 1:
            continue
        decisions = tuple(CandidateDecision(decision_id=access.decision_id, quanta=amount) for access, amount in zip(view.decisions, quanta, strict=True))
        evaluation = evaluate_exact_candidate(scenario, view, CandidateActionVector(view_id=view.view_id, candidate_id="walk", decisions=decisions))
        if not evaluation.feasible:
            continue
        values, accounting = _values(view, evaluation), evaluation.accounting
        plans.append(
            _Plan(
                assets=tuple(_fraction(item.final_value) for item in evaluation.assets),
                cash={cell: _fraction(value) for cell, value in final_cash_by_cell(index, evaluation.ledgers).items()},
                distance=values["target_distance"],
                lost=values["wealth_loss"],
                reference=_fraction(plan_reference(scenario, accounting)),
                stuck_missing=_fraction(accounting.trapped_funding) - _fraction(accounting.no_road_value),
            )
        )
    return plans


# -- the three smallest cases ---------------------------------------------------------------


@pytest.mark.parametrize("fidelity", FIDELITIES)
def test_a_purchase_is_not_split_to_pay_a_second_fee(fidelity: ExactTargetFidelity) -> None:
    """Both cashes end above their 110 €. Bought on one Broker the 200 € cost 5 €; until 1.4 «Target first» and «Faithful» bought
    them on two, for 10 €."""
    _view, evaluation, plan = _solve(split_purchase(fidelity))

    assert _fraction(evaluation.assets[0].final_value) == 300
    assert len([name for name in plan if name.startswith("buy:")]) == 1
    assert _fraction(evaluation.accounting.wealth_loss) == 5


@pytest.mark.parametrize("fidelity", FIDELITIES)
def test_a_sale_is_not_split_to_pay_a_second_fee(fidelity: ExactTargetFidelity) -> None:
    """20 shares of A to sell, on either Broker, and 100 € of B to buy: two orders, 10 €. Until 1.4 the sale was split, 15 €."""
    _view, evaluation, plan = _solve(split_sale(fidelity))

    assert [_fraction(item.final_value) for item in evaluation.assets] == [4000, 4100]
    assert len([name for name in plan if name.startswith("sell:")]) == 1
    assert _fraction(evaluation.accounting.wealth_loss) == 10


@pytest.mark.parametrize("stuck", [0, 500])
def test_a_pac_does_not_split_a_purchase_either(stuck: int) -> None:
    """500 € of the ETF on one route, 5 €, with or without cash that reaches nothing; until 1.4 on two, 10 €."""
    _view, evaluation, plan = _solve(pac_two_routes(stuck=stuck))

    assert _fraction(evaluation.assets[0].final_value) == 500
    assert len(plan) == 1
    assert _fraction(evaluation.accounting.wealth_loss) == 5


# -- the property ---------------------------------------------------------------------------


def _distance_of(cash: list[Fraction], rest: Fraction, costs: Fraction) -> Fraction:
    """The formula on plain amounts: how far each cash with a weight is from it, the other cash, the money lost."""
    ratios = tuple(R(item.numerator, item.denominator) for item in cash)
    uninvested = rest + costs
    score = rebalancer_score_of(
        TARGET_FIRST,
        (),
        ratios,
        uninvested=R(uninvested.numerator, uninvested.denominator),
        costs=R(costs.numerator, costs.denominator),
        wealth_loss=R(costs.numerator, costs.denominator),
        reference=cases.ONE,
    )
    return _fraction(score["target_distance"])


def test_the_formula_is_the_worst_way_of_giving_the_money_back() -> None:
    """«Uninvested» 100, 30 of them lost. The money lost goes back where it weighs most: to the cash 90 above its weight, not to
    the one below it, nor to the rest."""
    assert _distance_of([], Fraction(70), Fraction(30)) == 100**2
    assert _distance_of([Fraction(-40)], Fraction(70), Fraction(30)) == 40**2 + 100**2
    assert _distance_of([Fraction(90), Fraction(-40)], Fraction(70), Fraction(30)) == 120**2 + 40**2 + 70**2


def test_burning_money_from_any_cash_never_shortens_the_formula() -> None:
    draw = random.Random(20261224)
    amount = lambda low, high: Fraction(draw.randrange(low * 100, high * 100), 100)  # noqa: E731
    for _ in range(3_000):
        cash = [amount(-500, 500) for _ in range(draw.randrange(4))]
        rest, costs, burnt = amount(0, 500), amount(0, 100), amount(0, 100)
        before = _distance_of(cash, rest, costs)
        assert _distance_of(cash, rest - min(burnt, rest), costs + min(burnt, rest)) >= before
        for paying in range(len(cash)):
            assert _distance_of([item - burnt if index == paying else item for index, item in enumerate(cash)], rest, costs + burnt) >= before


def _in_steps(scenario: ExactPlannerScenario, minor_units: dict[str, int], fee: int) -> ExactPlannerScenario:
    """``scenario`` with its money in large steps, so that every plan can be walked, and ``fee`` an order."""
    return _with_fee(replace(scenario, currency_specs=tuple(replace(item, minor_unit=R(minor_units[item.currency])) for item in scenario.currency_specs)), fee)


def small_purchase(rows: tuple[str, ...] = (X, Y)) -> ExactPlannerScenario:
    """The split purchase in hundreds: 400 € on each Broker, 100 € an order."""
    base = split_purchase(rows=rows, step=100)
    cash = tuple(replace(item, available=cases.money(R(400)), selected=cases.money(R(400))) for item in base.existing_cash)
    return _in_steps(replace(base, existing_cash=cash), {"EUR": 100}, 100)


def small_sale(rows: tuple[str, ...] = (X, Y)) -> ExactPlannerScenario:
    """T7 made small: shares of 100 € on two Brokers, money in fifties, 50 € an order."""
    base = _in_steps(cases.t7(amount_step=R(100), shares=R(3), held_b=R(200), caps={"asset:a": R(1), "asset:b": R(200)}), {"EUR": 50}, 50)
    return _aim(base, R(10 - len(rows), 20), tuple(_row(broker_id, R(1, 10)) for broker_id in rows))


def small_pac_stuck(deposit: int, at_most: int, *, moved: int = 200) -> ExactPlannerScenario:
    """The ETF and a cash of 10 % on Directa. On Fineco 1 000 USD with no road, and 200 € with a road for ``moved`` of them; at
    least 300 € have to stay there, and a dollar becomes half a euro: whoever pays that conversion, the plan or the cash with no
    road, depends on how much of the road the plan takes."""
    request = pac._request(
        asset_entry(pac.ETF_A, "0.9"),
        cash_entry("directa", "EUR", weight="0.1"),
        cash_entry("fineco", "EUR", minimum=amount_limit("300")),
        deposits={"salary": {"directa": str(deposit)}},
        held={("fineco", "USD"): "1000", ("fineco", "EUR"): "200"},
        moves={("fineco", "directa"): str(moved)},
        usd=True,
    )
    result = pac._normalized(request)
    assert result.ready, [issue.code for issue in result.issues]
    scenario = _in_steps(replace(result.normalized, fx_spread_rate=R(1, 2)), {"EUR": 50, "USD": 100}, 50)
    in_fifties = tuple(replace(broker, capabilities=tuple(replace(item, order_step=R(50)) for item in broker.capabilities)) for broker in scenario.brokers)
    capped = tuple(replace(route, cap=replace(route.cap, value=R(at_most))) for route in scenario.order_routes)
    return replace(scenario, brokers=in_fifties, order_routes=capped)


def small_pac_deposit() -> ExactPlannerScenario:
    """The ETF and a cash of 10 % on Directa, 1 000 USD with no road on Fineco. Of a deposit of 400 € Directa takes 200 at most,
    so 200 have no road; Fineco takes up to 300, and at least 300 € have to be there: past the 200, what it gets is the
    plan's money, against dollars that lose a part when converted."""
    request = pac._request(
        asset_entry(pac.ETF_A, "0.9"),
        cash_entry("directa", "EUR", weight="0.1"),
        cash_entry("fineco", "EUR", minimum=amount_limit("300")),
        deposits={"salary": {"directa": "200", "fineco": "300"}},
        held={("fineco", "USD"): "1000"},
        usd=True,
    )
    request["contributions"][0]["amount"]["amount"] = "400"
    result = pac._normalized(request)
    assert result.ready, [issue.code for issue in result.issues]
    scenario = _in_steps(replace(result.normalized, fx_spread_rate=R(1, 2)), {"EUR": 50, "USD": 100}, 50)
    in_fifties = tuple(replace(broker, capabilities=tuple(replace(item, order_step=R(50)) for item in broker.capabilities)) for broker in scenario.brokers)
    return replace(scenario, brokers=in_fifties, order_routes=tuple(replace(route, cap=replace(route.cap, value=R(200))) for route in scenario.order_routes))


SMALL_CASES = {
    "purchase-two-rows": small_purchase,
    "purchase-one-row": lambda: small_purchase((X,)),
    "sale-two-rows": small_sale,
    "sale-one-row": lambda: small_sale((X,)),
    "pac": lambda: pac_two_routes(step=50),
    "pac-stuck": lambda: pac_two_routes(step=50, stuck=500),
    "pac-stuck-and-a-road": lambda: small_pac_stuck(300, 100),
    "pac-deposit-half-stuck": small_pac_deposit,
}
# Where the cash with no road can lose, or gain from the plan's money: its loss has two sides.
TWO_SIDED = ("pac-stuck-and-a-road", "pac-deposit-half-stuck")
_WALKED: dict[str, list[_Plan]] = {}


def _walked(case: str) -> list[_Plan]:
    """Every plan of a small case, walked once for all the tests that read it."""
    if case not in _WALKED:
        _WALKED[case] = _every_plan(SMALL_CASES[case]())
    return _WALKED[case]


@pytest.mark.parametrize("case", [case for case in SMALL_CASES if case not in TWO_SIDED])
def test_no_plan_comes_nearer_by_burning_money(case: str) -> None:
    """The strong form: among the plans that end with the same Assets, one with less money in some cash, more in none, is never
    nearer the target than the other."""
    same_assets = defaultdict(list)
    for plan in _walked(case):
        same_assets[plan.assets].append(plan)
    poorer = [(rich, poor) for plans in same_assets.values() for rich, poor in product(plans, repeat=2) if rich.cash != poor.cash and all(poor.cash[cell] <= rich.cash[cell] for cell in rich.cash)]

    assert poorer, "PREMISE: some plan only loses money against another"
    assert [pair for pair in poorer if pair[1].distance < pair[0].distance] == []


# -- the model ------------------------------------------------------------------------------


def _score(plan: _Plan, fidelity: ExactTargetFidelity) -> tuple[Fraction, ...]:
    if fidelity.kind == "target_first":
        return plan.distance, plan.lost
    return (_fraction(fidelity.distance_weight) * plan.distance / plan.reference + plan.lost,)


@pytest.mark.parametrize("fidelity", FIDELITIES)
@pytest.mark.parametrize("case", list(SMALL_CASES))
def test_the_solver_finds_the_best_of_every_plan(case: str, fidelity: ExactTargetFidelity) -> None:
    """No false «proven»: SCIP's plan is as good as the best of all the plans walked one by one."""
    view, evaluation, _plan = _solve(replace(SMALL_CASES[case](), target_fidelity=fidelity))
    values = _values(view, evaluation)
    found = (values["target_distance"], values["wealth_loss"]) if fidelity.kind == "target_first" else (values["plan_score"],)

    assert found == min(_score(plan, fidelity) for plan in _walked(case))


def test_the_stuck_cash_case_has_its_best_plan_on_both_sides() -> None:
    """Premise of the case with a road: «Target first» lets the cash with no road pay the conversion, «Faithful» leaves the road
    half used, so that the plan's own money pays it."""
    plans = _walked("pac-stuck-and-a-road")

    assert min(plans, key=lambda plan: _score(plan, TARGET_FIRST)).stuck_missing > 0
    assert min(plans, key=lambda plan: _score(plan, FAITHFUL)).stuck_missing < 0


def test_a_deposit_with_no_road_for_a_part_is_kept_whole_or_as_sent() -> None:
    """Premise of that case: the best plan sends Fineco exactly the 200 € no other road takes, where the two rows of
    ``stuck_contribution`` meet."""
    scenario = small_pac_deposit()
    _view, _evaluation, plan = _solve(scenario)

    assert {"stuck_contribution:0", "stuck_contribution_sent:0", "stuck_loss_side"} <= _names(scenario)
    assert plan["funding:salary-to-fineco"] * 50 == 200


def _compare_with_the_replay(scenario: ExactPlannerScenario, *, draws: int) -> set[bool]:
    """Fix every decision of ``draws`` plans drawn at random: the model's distance is the exact one «as the solver sees it».
    Returns the sides of the stuck cash the plans were on."""
    view = build_exact_policy_view(scenario)
    boxes = [range(access.lower_quanta, access.upper_quanta + 1) for access in view.decisions]
    draw, compared, sides = random.Random(5), 0, set()
    while compared < draws:
        quanta = [draw.choice(box) for box in boxes]
        decisions = tuple(CandidateDecision(decision_id=access.decision_id, quanta=amount) for access, amount in zip(view.decisions, quanta, strict=True))
        evaluation = evaluate_exact_candidate(scenario, view, CandidateActionVector(view_id=view.view_id, candidate_id="drawn", decisions=decisions))
        if not evaluation.feasible:
            continue
        program = compile_policy_program(scenario, view)
        for access, amount in zip(view.decisions, quanta, strict=True):
            variable = program.variables.quanta[access.decision_id]
            program.model.chgVarLb(variable, amount)
            program.model.chgVarUb(variable, amount)
        stage = program.objective_stages[0]
        program.model.setObjective(stage.expression, "minimize")
        program.model.optimize()
        if program.model.getStatus() == "infeasible":
            continue  # the prudent model keeps a cent of reserve the replay did not need
        exact = _fraction(solver_view_objectives(scenario, view, evaluation)["target_distance"])
        assert program.model.getObjVal() / float(stage.scale) == pytest.approx(float(exact), rel=1e-6, abs=0.01)
        compared += 1
        sides.add(evaluation.accounting.trapped_funding > evaluation.accounting.no_road_value)
    return sides


@pytest.mark.parametrize("case", ["pac", "pac-stuck", *TWO_SIDED])
def test_scip_reads_the_distance_of_the_replay_on_any_plan(case: str) -> None:
    """On both sides of the stuck cash, where a road can change it."""
    sides = _compare_with_the_replay(SMALL_CASES[case](), draws=25)

    assert sides == ({True, False} if case in TWO_SIDED else {False})


def _names(scenario: ExactPlannerScenario) -> set[str]:
    # The program is held while its names are read: PySCIPOpt gives empty names once the model is gone.
    program = compile_policy_program(scenario, build_exact_policy_view(scenario))
    return {item.name for item in (*program.model.getVars(), *program.model.getConss())}


def test_the_model_changes_only_where_a_cash_has_a_weight() -> None:
    new = {name for name in _names(split_purchase()) if name.startswith("distance")}

    assert {name for name in new if name.startswith("distance_cash_way:")} == {"distance_cash_way:left", f"distance_cash_way:cash:{X}:EUR", f"distance_cash_way:cash:{Y}:EUR"}
    assert {name for name in new if name.startswith("distance_sq:")} == {f"distance_sq:{name}" for name in ("asset:asset:a", "uninvested", "left", *(f"cash:{broker_id}:EUR{suffix}" for broker_id in (X, Y) for suffix in ("", ":costs")))}
    assert {name for name in _names(cases.t4()) if name.startswith("distance")} == {f"distance_{kind}:{name}" for kind in ("res", "residual", "sq", "epigraph") for name in ("asset:asset:a", "asset:asset:b", "uninvested")}


def test_the_stuck_cash_has_a_switch_only_where_a_road_can_change_its_side() -> None:
    """With no road the stuck cash of the PAC can only lose, or nothing touches it: no binary. And no weighted cash, no question."""
    assert "stuck_loss_side" in _names(small_pac_stuck(300, 100))
    assert not [name for name in _names(pac_two_routes(stuck=500)) if name.startswith("stuck_loss")]
    with_weight = small_pac_stuck(300, 100)
    no_weight = _aim(with_weight, cases.ONE, tuple(entry for entry in with_weight.cash_entries if entry.minimum is not None))
    assert not [name for name in _names(no_weight) if name.startswith("stuck_")]


# -- the published result -------------------------------------------------------------------


def test_the_result_refuses_a_distance_that_forgets_the_costs() -> None:
    """1 000 € on Directa, 10 % in cash, 500 € of the ETF at most, 5 € an order: the page's result publishes the new distance,
    and refuses the one that left the fee in the «uninvested» row alone."""
    payload = pac._request(asset_entry(pac.ETF_A, "0.9", maximum=amount_limit("500")), cash_entry("directa", "EUR", weight="0.1"), deposits={}, held={("directa", "EUR"): "1000"})
    payload["brokers"][0]["fee_schedules"] = [{"fee_schedule_id": "fee-buy", "capability_id": "cap-directa", "side": "buy", "fixed_fee": {"amount": "5", "currency": "EUR"}, "rate": "0"}]
    payload["order_routes"][0]["fee_schedule_id"] = "fee-buy"
    result = plan_pac_allocation(PacPlannerRequest.model_validate(payload), solver_time_budget_seconds=10.0, seeds=(1, 2, 3))
    solution = result.primary_solution
    # The ETF 400 under its 900, the cash 395 over its 100 and the 5 € back in it, nothing elsewhere.
    assert money_fraction(solution.score.distance_per_wealth) == Fraction(400**2 + 400**2, 1000)

    told = result.model_dump(mode="json")
    # 400² + 395² + 5², over 1 000.
    told["primary_solution"]["score"]["distance_per_wealth"]["value"] = {"kind": "finite_decimal", "value": "316.05"}
    with pytest.raises(ValidationError, match="its costs counted where they weigh most"):
        type(result).model_validate(told)
