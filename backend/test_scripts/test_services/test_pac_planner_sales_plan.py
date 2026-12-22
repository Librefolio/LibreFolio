"""What a plan with sales publishes (lot PN-C1 of release 1.5): the sale's row, its place among the numbered steps, the whole
result of a request, and the preview of the same request."""

from __future__ import annotations

from dataclasses import replace
from fractions import Fraction

import pytest

from backend.app.schemas.pac_allocator.exact import exact_fraction, money_fraction
from backend.app.schemas.pac_allocator.preview import REBALANCER_TOOL_INPUT_ADAPTER, REBALANCER_TOOL_OUTPUT_ADAPTER
from backend.app.schemas.pac_allocator.results import REBALANCER_PLAN_INPUT_ADAPTER, REBALANCER_PLAN_OUTPUT_ADAPTER
from backend.app.services.pac_allocator import models as pac_models
from backend.app.services.pac_allocator import planner_report as report
from backend.app.services.pac_allocator.models import ExactPlannerScenario
from backend.app.services.pac_allocator.plan_sequence import PlanStepFlow, assert_executable, executable_order, step_flows
from backend.app.services.pac_allocator.planner import plan_exact_scenario, plan_rebalancing
from backend.app.services.pac_allocator.preview import preview_rebalancing
from backend.test_scripts.test_services import _reb_small_cases as cases
from backend.test_scripts.test_services import _reb_small_requests as reb
from backend.test_scripts.test_services.test_pac_planner_sales import HALF, SELL_A, A, B, R, X, replay, rounding_sales, with_limits


def _order_rows(scenario: ExactPlannerScenario, quanta: dict[str, int]) -> dict[str, object]:
    evaluation = replay(scenario, quanta)
    assert evaluation.feasible, evaluation.conflict_codes
    return {row.route_id: row for row in report.build_order_rows(scenario, evaluation, report._SequenceAllocator())}


def test_sell_order_row_projects_posted_gross_fee_and_net() -> None:
    """The row says what the ledger posts: 3 units of A at 9.995 EUR are 29.985, credited 29.98; the fee is 5.0569715, charged
    5.06; 24.92 is left. The cost and the gain are exact, in the valuation currency, the fee inside the gain."""
    scenario = rounding_sales(costs={"holding:asset:a": R(8)})
    row = _order_rows(scenario, {SELL_A: 3})[f"route:sell:{A}"]
    assert (row.kind, row.order_id, row.asset_id, row.broker_id) == ("sell", f"order:route:sell:{A}", A, X)
    assert (row.instruction.kind, row.instruction.quantity) == ("whole_quantity", "3")
    amounts = {name: (getattr(row, name).amount, getattr(row, name).currency) for name in ("gross_credit", "fee", "foreign_withholding_tax", "tax", "net_credit")}
    assert amounts == {"gross_credit": ("29.98", "EUR"), "fee": ("5.06", "EUR"), "foreign_withholding_tax": ("0", "EUR"), "tax": ("0", "EUR"), "net_credit": ("24.92", "EUR")}
    assert (money_fraction(row.cost_basis), money_fraction(row.realized_gain)) == (24, Fraction("29.985") - Fraction("5.0569715") - 24)
    assert (exact_fraction(row.sell_price.value), exact_fraction(row.mid_price.value)) == (Fraction("9.995"), Fraction("9.995"))
    assert (row.tax_handling, row.reason, row.explanation_keys) == ("reserved", "rebalancing", [])


def test_sell_order_row_of_a_foreign_asset_values_its_gain_in_the_valuation_currency() -> None:
    """A dollar Asset at 1.25 USD a euro, 10 USD a unit, bought at 6 EUR: one unit is 8 EUR of proceeds, 2 of gain. The cash is
    in dollars, the cost and the gain in euros; the Broker withholds."""
    base = cases.scenario("usd-sale", holdings={"asset:usd": R(10), B: R(100)}, cash=cases.ZERO, weights={"asset:usd": HALF, B: HALF}, prices={"asset:usd": R(10)}, usd_asset="asset:usd", fixed_fee=cases.ZERO, sells=("asset:usd",), costs={"holding:asset:usd": R(6)})
    context = replace(base.sell_context, broker_tax=tuple(replace(item, tax_regime="administered") for item in base.sell_context.broker_tax))
    scenario = replace(base, fx_rates=(pac_models.ExactFxRate(pair_first="EUR", pair_second="USD", rate=R(5, 4)),), sell_context=context)
    row = _order_rows(scenario, {cases.sell_decision("asset:usd"): 1})["route:sell:asset:usd"]
    assert (row.gross_credit.amount, row.gross_credit.currency, row.net_credit.currency) == ("10", "USD", "USD")
    assert (money_fraction(row.cost_basis), row.cost_basis.currency, money_fraction(row.realized_gain), row.realized_gain.currency) == (6, "EUR", 2, "EUR")
    assert row.tax_handling == "withheld"


@pytest.mark.parametrize(
    ("asset_id", "cost", "reason"),
    [
        pytest.param(A, R(2), "rebalancing", id="loss-above-target"),
        pytest.param(B, R(1, 2), "rebalancing", id="gain-below-target"),
        pytest.param(B, R(2), "loss_offset", id="loss-below-target"),
    ],
)
def test_the_reason_of_a_sale_is_loss_offset_only_at_a_loss_and_not_above_the_target(asset_id: str, cost, reason: str) -> None:
    """T2: A is above its target before the plan, B below. Selling B at a loss moves away from the targets, so only the loss can
    explain it; every other sale is the rebalancing's."""
    scenario = cases.t2(costs={f"holding:{asset_id}": cost})
    assert _order_rows(scenario, {cases.sell_decision(asset_id): 100})[f"route:sell:{asset_id}"].reason == reason


def test_a_sale_that_costs_more_than_it_brings_is_published_with_a_negative_net() -> None:
    """One euro sold for a 5 EUR fee, paid with the cell's cash: a limit can force such a sale, and the row says so."""
    row = _order_rows(cases.t4(sells=(A,)), {SELL_A: 1})[f"route:sell:{A}"]
    assert row.net_credit.amount == "-4"
    (flow,) = step_flows([], [], [], [row], {})
    assert (flow.kind, flow.debits, flow.credits) == ("sell", (((X, "EUR"), Fraction(4)),), ())


def test_plan_steps_put_sells_before_conversions_and_buys() -> None:
    """The kinds in order: deposits, sales, conversions, transfers, purchases. A sale counts after a deposit that pays its fee,
    before the exchange that spends its proceeds."""
    eur, usd = (X, "EUR"), (X, "USD")
    flows = [
        PlanStepFlow("buy", "order", ((usd, Fraction(90)),), ()),
        PlanStepFlow("exchange", "conversion", ((eur, Fraction(95)),), ((usd, Fraction(90)),)),
        PlanStepFlow("sale", "sell", (), ((eur, Fraction(95)),)),
        PlanStepFlow("costly-sale", "sell", ((usd, Fraction(4)),), ()),
        PlanStepFlow("deposit", "funding", (), ((usd, Fraction(4)),)),
    ]
    ordered = executable_order({}, flows)
    assert [flow.key for flow in ordered] == ["deposit", "sale", "costly-sale", "exchange", "buy"]
    assert_executable({}, [replace(flow, sequence=number) for number, flow in enumerate(ordered, start=1)], {eur: Fraction(0), usd: Fraction(0)})


def _plan(payload: dict):
    result = plan_rebalancing(REBALANCER_PLAN_INPUT_ADAPTER.validate_python(payload))
    assert REBALANCER_PLAN_OUTPUT_ADAPTER.validate_json(REBALANCER_PLAN_OUTPUT_ADAPTER.dump_json(result), strict=True) == result
    return result


def test_plan_rebalancing_invest_and_sell_t2() -> None:
    """The whole way, from the request to the published plan: T2 sells 605 of A, then buys 595 of B, proven best; with no
    rate nothing is owed or set aside, the two fees are the money lost, and the fee of the sale is its loss."""
    result = _plan(reb.t2())
    assert (result.result_state, result.proof.kind, result.scenario_basis.policy) == ("ready_incumbent", "optimal_proven", "invest_and_sell")
    solution = result.primary_solution
    assert [(row.sequence, row.kind, row.asset_id, row.instruction.amount.amount) for row in solution.order_rows] == [(1, "sell", "asset-a", "605"), (2, "buy", "asset-b", "595")]
    assert {row.asset_id: money_fraction(row.final_value) for row in solution.asset_rows} == {"asset-a": 4_995, "asset-b": 4_995}
    (ledger,) = solution.ledger_rows
    assert (ledger.gross_sell_credit, ledger.sell_fees, ledger.buy_debit, ledger.buy_fees, ledger.final_spendable) == ("605", "5", "595", "5", "0")
    assert (money_fraction(solution.costs.sell_fees), money_fraction(solution.costs.buy_fees)) == (5, 5)
    assert (solution.tax_basket_rows, solution.tax_reserves) == ([], [])
    assert [(row.scope.kind, row.nets_across_currencies) for row in solution.tax_scope_rows] == [("declared", False)]
    (by_type,) = solution.asset_type_tax_rows
    assert (by_type.asset_class, money_fraction(by_type.realized_gain), money_fraction(by_type.realized_loss), money_fraction(by_type.tax)) == ("equity", 0, 5, 0)


def test_plan_rebalancing_with_a_maximum_below_what_is_held() -> None:
    """«Invest only» refuses a maximum under today's value; «Invest and sell» sells down to it."""
    maximum = {"kind": "amount", "amount": {"amount": "5000", "currency": "EUR"}}
    for payload, state in ((reb.t2(), "ready_incumbent"), (reb.t4() | {"holdings": reb.t2()["holdings"]}, None)):
        payload["target_weights"][0]["maximum"] = maximum
        result = plan_rebalancing(REBALANCER_PLAN_INPUT_ADAPTER.validate_python(payload))
        if state is None:
            assert "allocation.bound_max_below_current" in {issue.code for issue in result.issues}
        else:
            assert result.result_state == state
            assert next(money_fraction(row.final_value) for row in result.primary_solution.asset_rows if row.asset_id == "asset-a") <= 5_000


def test_plan_steps_of_a_sale_on_another_broker_are_numbered_in_an_order_the_balances_can_follow() -> None:
    """T7 with the sale only on Y: sell on Y, move the money to X, buy there."""
    base = cases.t7()
    scenario = replace(base, order_routes=tuple(route for route in base.order_routes if route.route_id != f"route:sell:{A}"))
    solution = plan_exact_scenario(scenario, solver_time_budget_seconds=20).result.primary_solution
    steps = {row.sequence: row.kind for row in solution.order_rows} | {row.sequence: "transfer" for row in solution.transfers}
    assert [steps[number] for number in sorted(steps)] == ["sell", "transfer", "buy"]


def test_preview_accepts_an_invest_and_sell_request() -> None:
    """The preview reads the same request: today's total and values are those of the same portfolio that only buys."""
    result = preview_rebalancing(REBALANCER_TOOL_INPUT_ADAPTER.validate_python(reb.t2() | {"operation": "preview"}))
    assert REBALANCER_TOOL_OUTPUT_ADAPTER.validate_json(REBALANCER_TOOL_OUTPUT_ADAPTER.dump_json(result), strict=True) == result
    assert result.result_state == "preview_ready" and exact_fraction(result.total.value) == 10_000
    assert [exact_fraction(item.value.value) for item in result.items][:2] == [5_600, 4_400]


def _published(scenario: ExactPlannerScenario):
    """The plan of ``scenario`` through the whole report, wire checks and executable steps included."""
    result = plan_exact_scenario(scenario, solver_time_budget_seconds=20).result
    assert REBALANCER_PLAN_OUTPUT_ADAPTER.validate_json(REBALANCER_PLAN_OUTPUT_ADAPTER.dump_json(result), strict=True) == result
    return result.primary_solution


def test_a_sale_into_a_cell_with_no_road_out_is_published_and_leaves_its_cash_there() -> None:
    """A maximum forces the sale of a dollar Asset, and nothing is bought: no purchase route, no other Broker. The dollars
    stay in their cell, uninvested; the plan says so instead of failing."""
    base = cases.scenario("no-road", holdings={"asset:usd": R(100), A: R(100)}, cash=cases.ZERO, weights={"asset:usd": HALF, A: HALF}, usd_asset="asset:usd", fixed_fee=cases.ZERO, sells=("asset:usd",))
    scenario = with_limits(replace(base, order_routes=tuple(route for route in base.order_routes if route.side == "sell")), "asset:usd", maximum=R(90))
    solution = _published(scenario)
    (row,) = solution.order_rows
    assert (row.kind, row.instruction.quantity, row.net_credit.amount, row.net_credit.currency) == ("sell", "10", "10", "USD")
    assert (solution.conversions, solution.transfers) == ([], [])
    assert {(ledger.currency, ledger.final_spendable) for ledger in solution.ledger_rows if ledger.final_spendable != "0"} == {("USD", "10")}
    assert money_fraction(solution.uninvested_row.final_value) == 10


def test_a_sale_forced_at_a_loss_is_paid_by_the_cash_of_its_cell() -> None:
    """A maximum one euro under what is held: one euro of A, all its cap allows, goes for a 5 EUR fee, before the purchase that spends the rest of the
    cash. The published plan carries the negative net and its steps can be followed."""
    solution = _published(with_limits(cases.t4(sells=(A,), sell_caps={A: R(1)}), A, maximum=R(4_999)))
    sale, purchase = sorted(solution.order_rows, key=lambda row: row.sequence)
    assert (sale.kind, sale.net_credit.amount, purchase.kind, purchase.asset_id) == ("sell", "-4", "buy", B)
    assert money_fraction(solution.accounting.final_invested) == 9_799 + money_fraction(purchase.mid_value)
