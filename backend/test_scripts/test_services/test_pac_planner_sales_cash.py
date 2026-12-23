"""The Rebalancer's cash rule with sales (lot PN-C1 of release 1.5): what a sale brings in is the cell's own money, so it may
travel to another Broker in the currency it was paid in. The replay always allowed it; a model that does not would give no
error, only a worse plan."""

from __future__ import annotations

from dataclasses import replace

from backend.app.services.pac_allocator import models as pac_models
from backend.app.services.pac_allocator.compiler import compile_policy_program
from backend.app.services.pac_allocator.evaluation.bounds import transfer_decision_id
from backend.app.services.pac_allocator.evaluation.evaluator import build_exact_policy_view
from backend.app.services.pac_allocator.planner import plan_exact_scenario
from backend.test_scripts.test_services import _reb_small_cases as cases
from backend.test_scripts.test_services.test_pac_planner_sales import BUY_B, HALF, SELL_A, SELL_A_ON_Y, A, R, X, Y, assert_solver_equals_oracle, holds, reduced_t7, replay, solve


def test_the_proceeds_of_a_sale_travel_to_another_broker() -> None:
    """R2 lets a cell send its own money. What a sale brings in is its own: it was never converted. T7 sells ten shares on Y, which
    holds no cash, and X buys 1 000 EUR of B with the money."""
    scenario = cases.t7()
    lane = transfer_decision_id(next(lane for lane in scenario.transfer_lanes if lane.source_broker_id == Y))
    plan = {SELL_A_ON_Y: 10, lane: 100_000, BUY_B: 1000}
    assert replay(scenario, plan).feasible, "PREMISE: the replay accepts it"
    assert holds(scenario, plan) and holds(scenario, plan, outer=True)
    one_cent_more = plan | {lane: 100_001}
    assert not replay(scenario, one_cent_more).feasible
    assert not holds(scenario, one_cent_more) and not holds(scenario, one_cent_more, outer=True)


def test_the_balance_of_a_cell_is_bounded_by_its_gross_sales_not_by_its_net_ones() -> None:
    """The box of a balance must hold every plan: it counts the gross proceeds, floored, since a fee is known only with the
    plan. The row, not the box, takes the fee off."""
    scenario = cases.t7()
    program = compile_policy_program(scenario, build_exact_policy_view(scenario))  # held: its variables die with it
    pool = program.variables.pool
    assert pool is not None
    assert (pool.net[(Y, "EUR")].getLbOriginal(), pool.net[(X, "EUR")].getUbOriginal()) == (-300_000, 300_000)


def test_the_solver_equals_the_exhaustive_oracle_when_the_money_of_a_sale_has_to_travel() -> None:
    """T7 reduced, with no sale on X: the best plan sells on Y and buys on X."""
    base = reduced_t7()
    assert_solver_equals_oracle(replace(base, order_routes=tuple(route for route in base.order_routes if route.route_id != f"route:sell:{A}")))


def _sold_on_x_converted_and_spent_on_y() -> pac_models.ExactPlannerScenario:
    """A is sold on X in euros, the money goes to Y, and Y changes it into dollars to buy an Asset quoted there: the only way to
    the target, since X buys nothing and Y holds nothing."""
    base = cases.scenario("sale-transfer-conversion", holdings={A: R(100)}, cash=cases.ZERO, weights={A: HALF, "asset:usd": HALF}, usd_asset="asset:usd", fixed_fee=cases.ZERO, sells=(A,))
    broker_y = replace(base.brokers[0], broker_id=Y, name=Y)
    return replace(
        base,
        brokers=(*base.brokers, broker_y),
        order_routes=tuple(replace(route, broker_id=Y) if route.side == "buy" else route for route in base.order_routes),
        transfer_lanes=(pac_models.ExactTransferLane(source_broker_id=X, destination_broker_id=Y, currency="EUR"), pac_models.ExactTransferLane(source_broker_id=Y, destination_broker_id=X, currency="EUR")),
        sell_context=cases.sell_context(base.holdings, (X, Y)),
        target_fidelity=pac_models.ExactTargetFidelity(kind="weighted", distance_weight=R(100)),
    )


def test_sell_proceeds_are_converted_and_transferred_before_a_buy() -> None:
    scenario = _sold_on_x_converted_and_spent_on_y()
    _view, _result, _evaluation, plan = solve(scenario)
    lane = transfer_decision_id(scenario.transfer_lanes[0])
    assert set(plan) == {SELL_A, lane, f"fx:8:{Y}:EUR:USD", cases.buy_decision("asset:usd")}
    assert 0 < plan[lane] == plan[f"fx:8:{Y}:EUR:USD"] <= 100 * plan[SELL_A]


def test_the_published_steps_put_a_conversion_after_the_transfer_that_pays_it() -> None:
    """Conversions come before transfers only where the cash allows: Y holds nothing until the euros of the sale reach it. Read
    on the published rows, whose numbers are one counter (contract §6.3 of project 67)."""
    solution = plan_exact_scenario(_sold_on_x_converted_and_spent_on_y(), seeds=(1,), solver_time_budget_seconds=20).result.primary_solution
    steps = [(row.sequence, row.kind, row.broker_id) for row in solution.order_rows]
    steps += [(row.sequence, "transfer", row.destination_broker_id) for row in solution.transfers]
    steps += [(row.sequence, "conversion", row.broker_id) for row in solution.conversions]
    assert sorted(steps) == [(1, "sell", X), (2, "transfer", Y), (3, "conversion", Y), (4, "buy", Y)]
