"""Sales in the Rebalancer's SCIP model («Invest and sell», lot PN-C1 of release 1.5): every row a sale adds, against the exact
replay, and the hand-computed plans that need a sale (specifica-REB §11, T2 and T7). The money of a sale that travels is in ``test_pac_planner_sales_cash.py``, what the
plan publishes in ``test_pac_planner_sales_plan.py``.

The rule of every test here: the replay is the truth. The prudent model holds only plans the replay accepts, the wide model
(``outer``) holds all of them, and where nothing rounds the three agree. No tax in this file: a taxed sale fails closed until
the taxes are modelled.
"""

from __future__ import annotations

from dataclasses import replace
from fractions import Fraction
from itertools import product

import pytest

from backend.app.services.financial_math.fees import calculate_fee
from backend.app.services.pac_allocator import models as pac_models
from backend.app.services.pac_allocator.compiler import CompiledProgram, compile_policy_program
from backend.app.services.pac_allocator.evaluation.bounds import transfer_decision_id
from backend.app.services.pac_allocator.evaluation.evaluator import build_exact_policy_view, evaluate_exact_candidate
from backend.app.services.pac_allocator.evaluation.solver_view import solver_view_objectives
from backend.app.services.pac_allocator.models import CandidateActionVector, CandidateDecision, ExactLimit, ExactPlannerScenario, ExactPolicyView
from backend.app.services.pac_allocator.posting_reserve import posting_reserves
from backend.app.services.pac_allocator.solver import solve_policy_program
from backend.test_scripts.test_services import _reb_small_cases as cases
from backend.test_scripts.test_services._pac_exhaustive_oracle import run_exhaustive_oracle

R = cases.R
A, B = "asset:a", "asset:b"
SELL_A, SELL_B = cases.sell_decision(A), cases.sell_decision(B)
BUY_A, BUY_B = cases.buy_decision(A), cases.buy_decision(B)
SELL_A_ON_Y = cases.sell_decision(A, cases.T7_ON_Y)
X, Y = cases.BROKER, cases.BROKER_Y
HALF = cases.HALF
_TARGET_FIRST = pac_models.ExactTargetFidelity(kind="target_first", distance_weight=None)


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------


def _candidate(view: ExactPolicyView, quanta: dict[str, int]) -> CandidateActionVector:
    assert set(quanta) <= {access.decision_id for access in view.decisions}, "a decision the scenario does not have"
    return CandidateActionVector(view_id=view.view_id, candidate_id="candidate:sales", decisions=tuple(CandidateDecision(decision_id=access.decision_id, quanta=quanta.get(access.decision_id, 0)) for access in view.decisions))


def replay(scenario: ExactPlannerScenario, quanta: dict[str, int]):
    view = build_exact_policy_view(scenario)
    return evaluate_exact_candidate(scenario, view, _candidate(view, quanta))


def _pinned(scenario: ExactPlannerScenario, quanta: dict[str, int], *, outer: bool = False) -> CompiledProgram:
    """A fresh model with every decision fixed: ``quanta``, zero elsewhere. A transfer is fixed as its cells' balances, which is
    how the model holds it; a value outside a variable's box becomes a row, so the box is never widened."""
    view = build_exact_policy_view(scenario)
    program = compile_policy_program(scenario, view, outer=outer)
    model, pool = program.model, program.variables.pool
    lanes = {transfer_decision_id(lane): lane for lane in scenario.transfer_lanes}
    fixed = [(program.variables.quanta[access.decision_id], quanta.get(access.decision_id, 0)) for access in view.decisions if access.decision_id not in lanes]
    if pool is not None:
        net = dict.fromkeys(pool.net, 0)
        for decision_id, lane in lanes.items():
            net[(lane.source_broker_id, lane.currency)] -= quanta.get(decision_id, 0)
            net[(lane.destination_broker_id, lane.currency)] += quanta.get(decision_id, 0)
        fixed += [(pool.net[cell], value) for cell, value in net.items()]
    for variable, value in fixed:
        if variable.getLbOriginal() <= value <= variable.getUbOriginal():
            model.chgVarLb(variable, value)
            model.chgVarUb(variable, value)
        else:
            model.addCons(variable == value)
    return program


def holds(scenario: ExactPlannerScenario, quanta: dict[str, int], *, outer: bool = False) -> bool:
    program = _pinned(scenario, quanta, outer=outer)
    program.model.setObjective(0)
    program.model.optimize()
    status = program.model.getStatus()
    assert status in {"optimal", "infeasible"}, status
    return status == "optimal"


def solve(scenario: ExactPlannerScenario, *, seconds: float = 30.0):
    view = build_exact_policy_view(scenario)
    result = solve_policy_program(compile_policy_program(scenario, view), time_budget_seconds=seconds)
    assert result.outcome == "incumbent" and result.candidate is not None and result.anomaly is None, (result.outcome, result.anomaly)
    evaluation = evaluate_exact_candidate(scenario, view, result.candidate)
    assert (evaluation.candidate_valid, evaluation.feasible) == (True, True), evaluation.conflict_codes
    plan = {item.decision_id: item.quanta for item in result.candidate.decisions if item.quanta}
    return view, result, evaluation, plan


def _objectives(view: ExactPolicyView, evaluation) -> dict[str, Fraction]:
    by_ref = {item.ref_id: item.value for item in evaluation.objectives}
    return {ref.code: Fraction(by_ref[ref.ref_id].numerator, by_ref[ref.ref_id].denominator) for ref in view.objectives}


def _constraint_names(scenario: ExactPlannerScenario, *, outer: bool = False) -> set[str]:
    # The program is held while its rows are read: PySCIPOpt gives empty names once the model is gone.
    program = compile_policy_program(scenario, build_exact_policy_view(scenario), outer=outer)
    names = {item.name for item in program.model.getConss()}
    assert "" not in names, "PREMISE: every row has a name"
    return names


def with_limits(scenario: ExactPlannerScenario, asset_id: str, *, minimum=None, maximum=None) -> ExactPlannerScenario:
    limits = {"minimum": None if minimum is None else ExactLimit("amount", minimum), "maximum": None if maximum is None else ExactLimit("amount", maximum)}
    return replace(scenario, target_weights=tuple(replace(item, **limits) if item.asset_id == asset_id else item for item in scenario.target_weights))


def rounding_sales(**fields) -> ExactPlannerScenario:
    """A at 9.995 EUR a unit, sold and bought by whole units, B by 10 EUR steps, a 0.19 % fee over the 5 EUR fixed one: a sale's
    credit and its fee both miss the cent, so both keep a reserve."""
    return cases.scenario(
        "rounding-sales",
        **(
            {
                "holdings": {A: R(12), B: R(100)},
                "cash": cases.ZERO,
                "weights": {A: HALF, B: HALF},
                "prices": {A: R(1999, 200)},
                "whole_units": frozenset({A}),
                "amount_step": R(10),
                "fee_rate": R(19, 10_000),
                "sells": (A, B),
            }
            | fields
        ),
    )


def _two_routes_on_one_holding(*, second: str = "amount", steps: tuple = (cases.ONE, cases.ONE)) -> ExactPlannerScenario:
    """T7 with a second way to sell A on ``broker:x``, whose 30 shares both routes draw on: by amount (100 EUR steps) or again
    by whole quantity, each route with its own step."""
    base = cases.t7(amount_step=R(100))
    broker = base.brokers[0]
    capabilities = list(broker.capabilities)
    fees = list(broker.fee_schedules)
    (first,) = (route for route in base.order_routes if route.route_id == f"route:sell:{A}")
    if second == "amount":
        other = replace(first, route_id=f"route:sell:{A}:second", capability_id="capability:eur-amount", fee_schedule_id="fee:sell:capability:eur-amount")
    else:
        (units,) = (item for item in capabilities if item.capability_id == "capability:eur-units")
        (fee,) = (item for item in fees if item.fee_schedule_id == "fee:sell:capability:eur-units")
        capabilities += [replace(units, capability_id=f"capability:step-{index}", order_step=step) for index, step in enumerate(steps)]
        fees += [replace(fee, fee_schedule_id=f"fee:sell:step-{index}", capability_id=f"capability:step-{index}") for index in range(len(steps))]
        first, other = (replace(first, route_id=route_id, capability_id=f"capability:step-{index}", fee_schedule_id=f"fee:sell:step-{index}") for index, route_id in enumerate((first.route_id, f"route:sell:{A}:second")))
    broker = replace(broker, capabilities=tuple(sorted(capabilities, key=lambda item: item.capability_id)), fee_schedules=tuple(sorted(fees, key=lambda item: (item.capability_id, item.side, item.fee_schedule_id))))
    routes = [route for route in base.order_routes if route.route_id != first.route_id]
    return replace(base, brokers=(broker, *base.brokers[1:]), order_routes=tuple(sorted((*routes, first, other), key=lambda item: item.route_id)))


SELL_A_SECOND = cases.sell_decision(A, ":second")


# --------------------------------------------------------------------------
# The cash of a sale: gross in, fee out, each less its reserve
# --------------------------------------------------------------------------


def test_the_model_and_the_replay_agree_on_every_sale_that_does_not_round() -> None:
    """T2 in 100 EUR steps, a 5 EUR fee an order: 100 more sold than bought pays both fees, anything less leaves the cell below
    zero. The model with its decisions fixed holds a plan exactly when the replay accepts it, buying and selling one Asset
    included, and so does the wide model."""
    scenario = cases.t2(amount_step=R(100), sell_caps={A: R(400), B: R(200)}, caps={A: R(200), B: R(400)})
    seen = set()
    for sold_a, sold_b, bought_a, bought_b in product(range(0, 5, 2), range(0, 3), (0, 1), range(0, 5)):
        quanta = {SELL_A: sold_a, SELL_B: sold_b, BUY_A: bought_a, BUY_B: bought_b}
        accepted = replay(scenario, quanta).feasible
        assert holds(scenario, quanta) == accepted == holds(scenario, quanta, outer=True), quanta
        seen.add(accepted)
    assert seen == {True, False}


def test_a_sale_that_rounds_is_prudent_in_the_model_and_whole_in_the_wide_one() -> None:
    """A's price and the proportional fee miss the cent: the prudent model holds only plans the replay accepts, the wide one
    holds every one of them; the two differ somewhere, or the reserves would do nothing."""
    scenario = rounding_sales(amount_step=cases.CENT)
    accepted_only_by_the_wide = 0
    seen = set()
    for sold in range(2, 13):
        (cell,) = replay(scenario, {SELL_A: sold}).ledgers
        # What the sale leaves, less the purchase's own fee: the last cents the purchase can spend.
        left = (cell.final_spendable - R(5)) / R(10_019, 10_000) / cases.CENT
        edge = left.numerator // left.denominator
        for bought in range(edge - 4, edge + 4):
            quanta = {SELL_A: sold, BUY_B: bought}
            accepted = replay(scenario, quanta).feasible
            prudent, wide = holds(scenario, quanta), holds(scenario, quanta, outer=True)
            assert (not prudent or accepted) and (not accepted or wide), (quanta, prudent, accepted, wide)
            accepted_only_by_the_wide += accepted and not prudent
            seen.add(accepted)
    assert seen == {True, False} and accepted_only_by_the_wide > 0


def test_posted_sell_credit_rounds_down_and_sell_fee_rounds_up() -> None:
    """The reserve of a sale: one cent on a credit and one on a fee that can miss the cent, zero where neither can."""
    reserves = posting_reserves(rounding_sales())
    assert (reserves[f"gross-sell-credit:route:sell:{A}"], reserves[f"sell-fee:route:sell:{A}"]) == (cases.CENT, cases.CENT)
    assert (reserves[f"gross-sell-credit:route:sell:{B}"], reserves[f"sell-fee:route:sell:{B}"]) == (cases.ZERO, cases.CENT)
    whole = posting_reserves(cases.t2())
    assert {whole[f"{family}:route:sell:{asset_id}"] for family in ("gross-sell-credit", "sell-fee") for asset_id in (A, B)} == {cases.ZERO}
    evaluation = replay(rounding_sales(), {SELL_A: 1})
    posted = {posting.posting_id: (posting.exact_amount, posting.posted_amount) for posting in evaluation.postings}
    assert posted[f"gross-sell-credit:route:sell:{A}"] == (R(1999, 200), R(999, 100))
    assert posted[f"sell-fee:route:sell:{A}"][1] == R(502, 100)


@pytest.mark.parametrize("fidelity", [pytest.param(pac_models.BALANCED_FIDELITY, id="weighted"), pytest.param(_TARGET_FIRST, id="target-first")])
@pytest.mark.parametrize(
    ("build", "quanta"),
    [
        pytest.param(cases.t2, {SELL_A: 605, BUY_B: 595}, id="t2"),
        pytest.param(cases.t2, {SELL_A: 605}, id="t2-sale-alone"),
        pytest.param(cases.t7, {SELL_A: 10, BUY_B: 1000}, id="t7-on-x"),
        pytest.param(rounding_sales, {SELL_A: 3, BUY_B: 1}, id="rounding"),
        pytest.param(lambda **fields: rounding_sales(fee_cap=R(1, 100), **fields), {SELL_A: 3, BUY_B: 1}, id="rounding-fee-cap"),
    ],
)
def test_every_stage_of_a_plan_with_sales_equals_thereplay(build, quanta: dict[str, int], fidelity) -> None:
    """Every decision fixed, each named stage of SCIP is the replay's value as the solver sees it: the sale leaves its Asset at
    the mid price, its money enters the cell, and the operation counts."""
    scenario = build(target_fidelity=fidelity)
    evaluation = replay(scenario, quanta)
    assert evaluation.feasible, evaluation.conflict_codes
    exact = solver_view_objectives(scenario, build_exact_policy_view(scenario), evaluation)
    codes = [stage.code for stage in _pinned(scenario, quanta).objective_stages if not stage.code.startswith("tie:")]
    for code in codes:
        program = _pinned(scenario, quanta)
        stage = next(item for item in program.objective_stages if item.code == code)
        program.model.setObjective(stage.expression, sense="minimize")
        program.model.optimize()
        assert program.model.getStatus() == "optimal", code
        assert program.model.getObjVal() == pytest.approx(float(stage.scale * Fraction(exact[code].numerator, exact[code].denominator)), rel=1e-9, abs=1e-6), code


@pytest.mark.parametrize("sense", ["minimize", "maximize"])
@pytest.mark.parametrize("sold", [1, 40, 100, 500])
def test_sell_fee_epigraph_matches_calculate_fee(sold: int, sense: str) -> None:
    """The fee of a sale has one value, the house's formula on the gross proceeds: minimum, proportional part and cap, pushed
    from below and from above."""
    base = cases.t4(fee_rate=R(1, 100), fee_cap=R(3), sells=(A,))
    brokers = tuple(replace(broker, fee_schedules=tuple(replace(item, minimum_fee=cases.money(R(1, 2))) for item in broker.fee_schedules)) for broker in base.brokers)
    scenario = replace(base, brokers=brokers)
    program = _pinned(scenario, {SELL_A: sold})
    program.model.setObjective(program.variables.sell_fee[f"route:sell:{A}"], sense=sense)
    program.model.optimize()
    expected = calculate_fee(notional=R(sold), fixed=R(5), rate=R(1, 100), floor=R(1, 2), cap=R(3))
    assert program.model.getStatus() == "optimal"
    assert program.model.getObjVal() == pytest.approx(expected.numerator / expected.denominator, abs=1e-6)


def test_sell_is_zero_or_at_least_its_active_minimum() -> None:
    base = cases.t2(amount_step=R(100))
    minimum = pac_models.ExactOrderMinimum(kind="monetary_amount", value=R(300), currency="EUR")
    scenario = replace(base, order_routes=tuple(replace(route, minimum_if_active=minimum) if route.route_id == f"route:sell:{A}" else route for route in base.order_routes))
    for sold, expected in ((0, True), (1, False), (2, False), (3, True), (4, True)):
        assert replay(scenario, {SELL_A: sold}).feasible is expected, sold
        assert holds(scenario, {SELL_A: sold}) is expected, sold


def test_a_sale_credits_at_least_one_minor_unit() -> None:
    """A sale whose proceeds floor to zero gives an Asset away for nothing: the replay and both models refuse it, as they
    refuse a conversion that credits zero. At exactly one cent it is a sale."""
    dust = {"holdings": {A: R(4), B: R(100)}, "cash": R(10), "prices": {A: R(1, 250)}, "fixed_fee": cases.ZERO, "fee_rate": cases.ZERO}
    scenario = rounding_sales(**dust)
    for sold, expected in ((0, True), (1, False), (2, False), (3, True)):  # 0.004, 0.008 and 0.012 EUR
        evaluation = replay(scenario, {SELL_A: sold})
        assert evaluation.feasible is expected, sold
        assert holds(scenario, {SELL_A: sold}) is expected and holds(scenario, {SELL_A: sold}, outer=True) is expected, sold
        assert evaluation.conflict_codes == (() if expected else ("SELL_CREDIT_POSITIVE",))
    exact_cent = rounding_sales(**dust | {"prices": {A: R(1, 100)}})
    assert replay(exact_cent, {SELL_A: 1}).feasible and holds(exact_cent, {SELL_A: 1})


# --------------------------------------------------------------------------
# What may be sold
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("build", "steps"),
    [
        pytest.param(_two_routes_on_one_holding, (1, 1), id="units-and-amount"),
        pytest.param(lambda: _two_routes_on_one_holding(second="units", steps=(R(3), R(5))), (3, 5), id="steps-3-and-5"),
    ],
)
def test_inventory_row_adds_every_sell_route_of_a_pair_in_quantity(build, steps: tuple[int, int]) -> None:
    """Two routes sell the same 30 shares: together they never sell more, counted in shares whatever each route is ordered in.
    Selling exactly all of them stays possible."""
    scenario = build()
    seen = set()
    for first, second in product(range(0, 30 // steps[0] + 1), range(0, 30 // steps[1] + 1)):
        total = first * steps[0] + second * steps[1]
        if not 24 <= total <= 34:
            continue
        quanta = {SELL_A: first, SELL_A_SECOND: second}
        accepted = replay(scenario, quanta).feasible
        assert accepted is (total <= 30), quanta
        assert holds(scenario, quanta) == accepted == holds(scenario, quanta, outer=True), quanta
        seen.add(total)
    assert 30 in seen and max(seen) > 30


def test_a_holding_of_millions_of_shares_can_be_sold_whole_by_two_routes() -> None:
    """3 000 000 shares, above what SCIP compares exactly in one row: all of them can go, and not one more. With a target of
    zero the plan sells every one, and the 30 on the other Broker."""
    base = _two_routes_on_one_holding(second="units", steps=(cases.ONE, cases.ONE))
    held = {"custody_quantity": R(3_000_000), "economic_quantity": R(3_000_000), "planning_quantity": R(3_000_000)}
    scenario = replace(base, holdings=tuple(replace(item, **held) if (item.asset_id, item.broker_id) == (A, base.brokers[0].broker_id) else item for item in base.holdings))
    for over in (-1, 0, 1):
        quanta = {SELL_A: 1_500_000, SELL_A_SECOND: 1_500_000 + over}
        accepted = replay(scenario, quanta).feasible
        assert accepted is (over <= 0)
        assert holds(scenario, quanta) == accepted == holds(scenario, quanta, outer=True), over

    goal = replace(scenario, target_weights=tuple(replace(item, weight=R(0) if item.asset_id == A else R(1)) for item in scenario.target_weights))
    _view, _result, _evaluation, plan = solve(goal)
    assert (plan.get(SELL_A, 0) + plan.get(SELL_A_SECOND, 0), plan[SELL_A_ON_Y], plan[BUY_B]) == (3_000_000, 30, 3_000_030)


def test_two_routes_by_amount_on_a_repeating_price_never_sell_more_than_the_holding() -> None:
    """A at 3 EUR sold by the euro: a third of a share an order step, so the row in shares is not whole. The models hold the
    plans the replay accepts and no other."""
    base = _two_routes_on_one_holding()
    scenario = replace(base, assets=tuple(replace(asset, quote=replace(asset.quote, price=cases.money(R(3)))) if asset.asset_id == A else asset for asset in base.assets))
    scenario = replace(scenario, brokers=tuple(replace(broker, capabilities=tuple(replace(item, order_step=cases.ONE) for item in broker.capabilities)) for broker in scenario.brokers))
    for units, euros in product((0, 10, 29, 30), (0, 1, 2, 3, 4, 59, 60, 61)):
        quanta = {SELL_A: units, SELL_A_SECOND: euros}
        accepted = replay(scenario, quanta).feasible
        assert accepted is (3 * units + euros <= 90), quanta
        assert holds(scenario, quanta) == accepted == holds(scenario, quanta, outer=True), quanta


def test_buy_or_sell_binary_only_for_assets_with_both_sides() -> None:
    """One plan never buys and sells one Asset, on any Broker. The rows exist only where both are possible: T7 buys A on X and
    sells it on X and Y, and never sells B."""
    scenario = cases.t7()
    program = compile_policy_program(scenario, build_exact_policy_view(scenario))
    assert set(program.variables.asset_side) == {A}
    names = {item.name for item in program.model.getConss()}
    assert {name for name in names if name.startswith("asset_side")} == {f"asset_side_buy:route:buy:{A}", f"asset_side_sell:route:sell:{A}", f"asset_side_sell:route:sell:{A}{cases.T7_ON_Y}"}
    lane = transfer_decision_id(scenario.transfer_lanes[1])
    both = {SELL_A_ON_Y: 1, BUY_A: 1, lane: 10_000}
    assert not replay(scenario, both).feasible and not holds(scenario, both) and not holds(scenario, both, outer=True)
    assert not compile_policy_program(cases.t4(), build_exact_policy_view(cases.t4())).variables.asset_side


def test_a_scenario_without_sales_gets_no_row_of_theirs() -> None:
    names = _constraint_names(cases.t4())
    assert not [name for name in names if "sell" in name or name.startswith(("asset_side", "inventory"))]


# --------------------------------------------------------------------------
# Limits on an Asset that can be sold
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("minimum", "maximum"),
    [
        pytest.param(None, R(5_300), id="maximum-below-today"),
        pytest.param(R(5_300), None, id="minimum-below-today"),
        pytest.param(R(5_800), None, id="minimum-above-today"),
        pytest.param(R(5_400), R(5_700), id="band-around-today"),
        pytest.param(R(5_250), R(5_350), id="band-below-today"),
        pytest.param(R(5_710), R(5_790), id="band-no-step-reaches"),
    ],
)
def test_limits_on_an_asset_with_both_sides_hold_exactly(minimum, maximum) -> None:
    """A holds 5 600 EUR and moves by 100 either way. On every plan the model and the replay agree, the plan exactly on a
    limit included: with one route a side the limits are whole bounds, not a rounded row."""
    scenario = with_limits(cases.t2(amount_step=R(100), caps={A: R(400), B: R(400)}, sell_caps={A: R(400), B: R(400)}), A, minimum=minimum, maximum=maximum)
    plans = [{SELL_A: sold} for sold in range(0, 5)] + [{SELL_B: bought + 1, BUY_A: bought} for bought in range(1, 4)]
    for quanta in plans:
        accepted = replay(scenario, quanta).feasible
        assert holds(scenario, quanta) == accepted == holds(scenario, quanta, outer=True), quanta


def test_a_maximum_under_what_is_held_forces_the_sale_to_the_exact_unit() -> None:
    """A maximum of 5 000 on an A worth 5 600: at least 600 must go. The solver sells, and lands within the maximum."""
    scenario = with_limits(cases.t2(), A, maximum=R(4_999))
    program = compile_policy_program(scenario, build_exact_policy_view(scenario))
    assert (program.variables.quanta[SELL_A].getLbOriginal(), program.variables.quanta[BUY_A].getUbOriginal()) == (601, 0)
    _view, _result, evaluation, plan = solve(scenario)
    assert plan[SELL_A] >= 601
    assert next(item.final_value for item in evaluation.assets if item.asset_id == A) <= R(4_999)


def test_a_limit_over_two_sale_routes_admits_what_the_replay_does_and_no_more() -> None:
    """A sold on two Brokers: the limit reads both sales, on one row as for two purchases. Ten sold end exactly on it."""
    scenario = with_limits(cases.t7(), A, maximum=R(5_000))
    lane = transfer_decision_id(scenario.transfer_lanes[1])
    for on_x, on_y in ((0, 0), (5, 4), (5, 5), (6, 6)):
        quanta = {SELL_A: on_x, SELL_A_ON_Y: on_y, lane: 0}
        accepted = replay(scenario, quanta).feasible
        assert accepted is (on_x + on_y >= 10)
        assert holds(scenario, quanta) is accepted, quanta
        assert holds(scenario, quanta, outer=True) is accepted, quanta


# --------------------------------------------------------------------------
# The solver: hand-computed plans and the exhaustive oracle
# --------------------------------------------------------------------------


def test_t2_scip_plan_matches_the_hand_value() -> None:
    """T2: 605 of A sold, 595 of B bought, both Assets at 4 995; J = 10 + 150/10 000."""
    view, result, evaluation, plan = solve(cases.t2())
    assert plan == {SELL_A: 605, BUY_B: 595}
    assert _objectives(view, evaluation)["plan_score"] == Fraction(10_015, 1000)
    assert all(stage.status == "finished" for stage in result.stages)


def test_t7_scip_reaches_zero_within_each_broker_inventory() -> None:
    """T7 with no tax: ten shares of A, wherever they are held, become 1 000 EUR of B; J = 0."""
    view, _result, evaluation, plan = solve(cases.t7())
    assert _objectives(view, evaluation)["plan_score"] == 0
    assert plan.get(SELL_A, 0) + plan.get(SELL_A_ON_Y, 0) == 10 and plan[BUY_B] == 1000


def _reduced_t2(**fields) -> ExactPlannerScenario:
    return cases.t2(amount_step=R(100), sell_caps={A: R(1000), B: R(500)}, caps={A: R(500), B: R(1000)}, **fields)


def reduced_t7() -> ExactPlannerScenario:
    """T7 at a fifteenth of its size, its money in whole hundreds, so that the oracle walks the transfers too."""
    base = cases.t7(amount_step=R(100), shares=R(2), held_b=R(200), caps={A: R(1), B: R(300)})
    return replace(base, currency_specs=tuple(replace(item, minor_unit=R(100)) for item in base.currency_specs))


def assert_solver_equals_oracle(scenario: ExactPlannerScenario) -> None:
    """Every plan walked one by one: SCIP's is the best, objectives and tie-breaks included."""
    view, _result, evaluation, plan = solve(scenario)
    oracle = run_exhaustive_oracle(scenario, view)
    assert oracle.best_candidate is not None
    assert plan == {item.decision_id: item.quanta for item in oracle.best_candidate.decisions if item.quanta}
    assert _objectives(view, evaluation) == _objectives(view, oracle.best_evaluation)
    assert any(decision_id.startswith("sell:") for decision_id in plan), "PREMISE: the best plan sells"


@pytest.mark.parametrize(
    "build",
    [
        pytest.param(_reduced_t2, id="t2-reduced"),
        pytest.param(lambda: _reduced_t2(target_fidelity=_TARGET_FIRST), id="t2-reduced-target-first"),
        pytest.param(lambda: with_limits(_reduced_t2(), A, maximum=R(5_300)), id="t2-reduced-maximum"),
        pytest.param(reduced_t7, id="t7-reduced"),
    ],
)
def test_the_solver_equals_the_exhaustive_oracle_with_sales(build) -> None:
    assert_solver_equals_oracle(build())


def test_t6_with_sell_routes_publishes_no_conversion_and_no_sell() -> None:
    """T6 with every sale open and a dollar Asset out of reach: the plan buys the one unit it bought before."""
    scenario = cases.t6(with_usd=True, sells=(A,), target_fidelity=pac_models.ExactTargetFidelity(kind="weighted", distance_weight=R(4)))
    view, _result, evaluation, plan = solve(scenario)
    assert plan == {BUY_A: 1}
    assert _objectives(view, evaluation)["plan_score"] == 3_205
