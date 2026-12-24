"""What a plan publishes about its taxes (lot PN-C2 of release 1.5): the taxes on each sale's row, the summary by scope and
basket, the money set aside, the gains and losses by type of Asset, and the note on currencies (K1)."""

from __future__ import annotations

from dataclasses import replace
from fractions import Fraction

import pytest

from backend.app.schemas.pac_allocator.exact import money_fraction
from backend.app.schemas.pac_allocator.results import REBALANCER_PLAN_INPUT_ADAPTER, REBALANCER_PLAN_OUTPUT_ADAPTER
from backend.app.services.pac_allocator import models as pac_models
from backend.app.services.pac_allocator import planner_report as report
from backend.app.services.pac_allocator import tax_report
from backend.app.services.pac_allocator.evaluation.evaluator import build_exact_policy_view
from backend.app.services.pac_allocator.plan_sequence import step_flows
from backend.app.services.pac_allocator.planner import plan_exact_scenario, plan_rebalancing
from backend.test_scripts.test_services import _reb_small_cases as cases
from backend.test_scripts.test_services import _reb_small_requests as reb
from backend.test_scripts.test_services.test_pac_planner_sales import SELL_A, SELL_A_ON_Y, replay
from backend.test_scripts.test_services.test_pac_planner_taxes import SELL_FUND, SELL_STOCK, WHOLE, _both_brokers, _shares, two_currencies

R, ZERO, RATE, OTHER = cases.R, cases.ZERO, cases.RATE, cases.OTHER
X, Y = cases.BROKER, cases.BROKER_Y
SELL_U = cases.sell_decision("asset:u")
NOTE = tax_report.OFFSET_ACROSS_CURRENCIES_KEY


def _rows(scenario, quanta: dict[str, int]) -> tuple[list, dict[str, list]]:
    """The order rows and the tax parts of a plan the replay accepts."""
    evaluation = replay(scenario, quanta)
    assert evaluation.feasible, evaluation.conflict_codes
    orders = tax_report.sales_in_publication_order(evaluation)
    keys = {order.route_id: tax_report.sale_explanation_keys(scenario, evaluation, order) for order in orders if order.side == "sell"}
    return report.build_order_rows(scenario, evaluation, report._SequenceAllocator(), orders=orders, sale_keys=keys), tax_report.build_tax_parts(scenario, evaluation)


def _basket(row) -> dict[str, Fraction]:
    names = ("weighted_gains", "weighted_losses", "carried_losses_used", "taxable", "tax", "loss_left")
    return {name: money_fraction(getattr(row, name)) for name in names}


def _by_type(parts: dict[str, list]) -> dict:
    return {row.asset_class: tuple(money_fraction(getattr(row, name)) for name in ("realized_gain", "realized_loss", "tax")) for row in parts["asset_type_tax_rows"]}


def _typed(scenario, types: dict[str, dict[str, object]]):
    """``scenario`` with the composition by type of some of its Assets."""

    def exposures(asset_id: str) -> tuple:
        return tuple(pac_models.ExactExposure(dimension="asset_type", category=category, label=category, weight=weight, provenance_id=cases.PROVENANCE) for category, weight in sorted(types.get(asset_id, {}).items()))

    return replace(scenario, assets=tuple(replace(asset, exposures=exposures(asset.asset_id)) for asset in scenario.assets))


def test_a_sale_row_carries_both_taxes_and_what_is_left() -> None:
    """T10: 1 000 credited, 100 kept abroad, 234 withheld: 666 left."""
    rows, _parts = _rows(cases.t10(), {SELL_STOCK: 10})
    (row,) = rows
    assert (row.gross_credit.amount, row.foreign_withholding_tax.amount, row.tax.amount, row.net_credit.amount, row.tax_handling) == ("1000", "100", "234", "666", "withheld")


@pytest.mark.parametrize(("withholding", "arrives"), [((X,), 666), ((), 900)])
def test_a_tax_set_aside_stays_on_the_account(withholding, arrives: int) -> None:
    """The step of a sale brings in what the ledger finds there: the 234 leave only a Broker that withholds."""
    rows, parts = _rows(cases.t10(withholding=withholding), {SELL_STOCK: 10})
    (flow,) = step_flows([], [], [], rows, {})
    assert flow.credits == (((X, "EUR"), arrives),)
    assert [(row.broker_id, row.amount.amount, row.amount.currency) for row in parts["tax_reserves"]] == ([] if withholding else [(X, "234", "EUR")])


def test_the_summary_reconciles_by_scope_and_basket() -> None:
    """300 gained and 100 carried: 200 taxable, 52; and with the fund's 300 lost too, 100 carried and 200 of the plan used, 100
    left. What a basket gains is offset by what it used and taxed for the rest."""
    scenario = cases.t8(carried={(X, OTHER): R(100)})
    (row,) = _rows(scenario, {SELL_STOCK: 10})[1]["tax_basket_rows"]
    assert (row.scope.kind, row.scope.broker_id, row.basket_id) == ("broker", X, OTHER)
    assert _basket(row) == {"weighted_gains": 300, "weighted_losses": 0, "carried_losses_used": 100, "taxable": 200, "tax": 52, "loss_left": 0}
    (row,) = _rows(scenario, WHOLE)[1]["tax_basket_rows"]
    assert _basket(row) == {"weighted_gains": 300, "weighted_losses": 300, "carried_losses_used": 100, "taxable": 0, "tax": 0, "loss_left": 100}


def test_a_gain_no_basket_takes_has_a_row_of_its_own() -> None:
    """«No offsetting», the starting choice: 300 gained outside every basket, 78 owed, one row that names no basket. With the
    stock's loss of 300 in «other» beside it, that basket keeps its own row."""
    alone = _rows(cases.t9(), {SELL_FUND: 10})[1]
    (row,) = alone["tax_basket_rows"]
    assert (row.scope.kind, row.scope.broker_id, row.basket_id) == ("broker", X, None)
    assert _basket(row) == {"weighted_gains": 300, "weighted_losses": 0, "carried_losses_used": 0, "taxable": 300, "tax": 78, "loss_left": 0}
    beside = _rows(cases.t9(), WHOLE)[1]["tax_basket_rows"]
    assert [(row.basket_id, money_fraction(row.tax), money_fraction(row.loss_left)) for row in beside] == [(OTHER, 0, 300), (None, 78, 0)]


def test_the_row_with_no_basket_counts_the_gain_the_foreign_source_left() -> None:
    """As in a basket, the gain is the one the rate is applied to: T10 gains 1 000, 100 stay abroad, 26 % of 900 is 234."""
    (row,) = _rows(cases.t10(), {SELL_STOCK: 10})[1]["tax_basket_rows"]
    assert (row.basket_id, *(money_fraction(value) for value in (row.weighted_gains, row.taxable, row.tax))) == (None, 900, 900, 234)


def test_with_no_basket_a_gain_at_rate_zero_has_a_row_and_a_loss_has_none() -> None:
    """T9 with no basket anywhere: the fund gains 300 at 0 %, the stock loses 300. Only the gain is listed, and it owes nothing."""
    outside = {"gain_basket_id": None, "loss_basket_id": None}
    rules = {"asset:fund": {"tax_rate": ZERO} | outside, "asset:stock": {"tax_rate": RATE} | outside}
    scenario = cases.with_taxes(cases.t9(), rules=rules, withholding=(X,))
    (row,) = _rows(scenario, WHOLE)[1]["tax_basket_rows"]
    assert (row.basket_id, money_fraction(row.taxable), money_fraction(row.tax), money_fraction(row.loss_left)) == (None, 300, 0, 0)
    assert _rows(scenario, {SELL_STOCK: 10})[1]["tax_basket_rows"] == []


def test_two_withholding_brokers_have_two_scopes_and_the_declared_income_one() -> None:
    apart = _rows(_both_brokers(withholding=(X, Y)), {SELL_A: 10, SELL_A_ON_Y: 10})[1]
    assert [(row.scope.broker_id, money_fraction(row.tax), money_fraction(row.loss_left)) for row in apart["tax_basket_rows"]] == [(X, 52, 0), (Y, 0, 200)]
    together = _rows(_both_brokers(), {SELL_A: 10, SELL_A_ON_Y: 10})[1]
    assert [row.scope.kind for row in together["tax_basket_rows"]] == ["declared"] and together["tax_reserves"] == []


def test_a_scope_without_a_sale_is_not_listed() -> None:
    """Y carries a loss and sells nothing: only X is in the summary."""
    parts = _rows(_both_brokers(withholding=(X, Y), carried={(Y, OTHER): R(50)}), {SELL_A: 10})[1]
    assert [row.scope.broker_id for row in parts["tax_scope_rows"]] == [X] == [row.scope.broker_id for row in parts["tax_basket_rows"]]


def test_the_money_set_aside_is_listed_where_the_plan_keeps_it() -> None:
    """A tax of 52 kept on X and Y: one row each, and together the tax."""
    scenario = _both_brokers()
    shares = _shares(scenario)
    lane = next(item.decision_id for item in build_exact_policy_view(scenario).decisions if item.family == "broker_transfer" and item.entity_refs[1].entity_id == Y)
    _orders, parts = _rows(scenario, {SELL_A: 10, shares[(X, "EUR")]: 2000, shares[(Y, "EUR")]: 3200, lane: 3200})
    assert [(row.broker_id, row.amount.amount) for row in parts["tax_reserves"]] == [(X, "20"), (Y, "32")]


def test_sales_list_the_losses_before_the_gains_of_each_broker() -> None:
    rows, _parts = _rows(cases.t9(), WHOLE)
    assert [row.asset_id for row in rows] == ["asset:stock", "asset:fund"]
    assert [money_fraction(row.realized_gain) for row in rows] == [-300, 300]
    rows, _parts = _rows(_both_brokers(), {SELL_A: 10, SELL_A_ON_Y: 10})
    assert [row.broker_id for row in rows] == [X, Y], "the Broker comes before the sign"


def test_the_card_by_type_splits_each_sale_by_its_composition() -> None:
    """The fund (60 % bonds, 40 % shares) gains 300 and owes 78 alone; the stock, all shares, loses 300. A quarter of the fund
    without a type goes to the row of the Assets without one."""
    whole = _typed(cases.t9(), {"asset:fund": {"bond": R(3, 5), "stock": R(2, 5)}, "asset:stock": {"stock": cases.ONE}})
    assert _by_type(_rows(whole, WHOLE)[1]) == {"bond": (180, 0, Fraction("46.8")), "stock": (120, 300, Fraction("31.2"))}
    partial = _typed(cases.t9(), {"asset:fund": {"bond": R(3, 4)}})
    assert _by_type(_rows(partial, {SELL_FUND: 10})[1]) == {"bond": (225, 0, Fraction("58.5")), None: (75, 0, Fraction("19.5"))}


def test_the_card_by_type_keeps_the_category_ids_of_the_composition() -> None:
    """A type is the composition's ``category_id`` as the request carries it, so the catalogue's stay upper case: an Asset of
    one type, one of two, and the part of an Asset without one, which is null."""
    mixed = _typed(cases.t9(), {"asset:fund": {"BOND": R(3, 5), "ETF": R(2, 5)}, "asset:stock": {"ETF": cases.ONE}})
    assert _by_type(_rows(mixed, WHOLE)[1]) == {"BOND": (180, 0, Fraction("46.8")), "ETF": (120, 300, Fraction("31.2"))}
    partial = _typed(cases.t9(), {"asset:fund": {"ETF": R(3, 4)}})
    assert _by_type(_rows(partial, {SELL_FUND: 10})[1]) == {"ETF": (225, 0, Fraction("58.5")), None: (75, 0, Fraction("19.5"))}


def test_the_tax_of_a_basket_is_split_among_the_types_by_their_gains() -> None:
    """20 gained in euros and 50 in dollars at one rate, 35 carried: half of the tax is left, split two to five."""
    scenario = _typed(two_currencies(costs={"holding:asset:a": R(8), "holding:asset:u": R(5)}, carried={(X, OTHER): R(35)}), {"asset:a": {"stock": cases.ONE}, "asset:u": {"bond": cases.ONE}})
    quanta = {cases.sell_decision("asset:a"): 10, SELL_U: 10, _shares(scenario)[(X, "USD")]: 910}
    assert _by_type(_rows(scenario, quanta)[1]) == {"bond": (50, 0, Fraction("6.5")), "stock": (20, 0, Fraction("2.6"))}


@pytest.mark.parametrize(
    ("fields", "quanta", "noted", "nets"),
    [
        pytest.param({"carried": {(X, OTHER): R(50)}}, {"a": 10, "u": 10, "EUR": 1300}, True, True, id="offset-in-two-currencies"),
        pytest.param({}, {"a": 10, "u": 10, "EUR": 1300, "USD": 1300}, False, False, id="nothing-to-offset"),
        pytest.param({"carried": {(X, OTHER): R(20)}}, {"a": 10, "EUR": 780}, False, False, id="one-currency"),
        pytest.param({"carried": {(None, OTHER): R(50)}, "withholding": ()}, {"a": 10, "u": 10, "EUR": 1300}, False, True, id="declared"),
    ],
)
def test_the_note_on_currencies_is_for_a_withholding_broker_with_an_offset_in_two(fields: dict, quanta: dict[str, int], noted: bool, nets: bool) -> None:
    """The scope says whether it nets across currencies, whoever pays; the note is on the sales of a Broker that withholds."""
    scenario = two_currencies(**fields)
    shares = {currency: decision_id for (_broker, currency), decision_id in _shares(scenario).items()}
    decision = {"a": cases.sell_decision("asset:a"), "u": SELL_U, **shares}
    rows, parts = _rows(scenario, {decision[key]: value for key, value in quanta.items()})
    assert [row.explanation_keys for row in rows] == [[NOTE] if noted else []] * len(rows)
    assert [row.nets_across_currencies for row in parts["tax_scope_rows"]] == [nets]


def test_a_plan_without_sales_publishes_empty_tax_parts() -> None:
    evaluation = replay(cases.t8(carried={(X, OTHER): R(100)}), {})
    assert set(map(len, tax_report.build_tax_parts(cases.t8(), evaluation).values())) == {0}


# --------------------------------------------------------------------------
# The whole plan
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "build",
    [
        pytest.param(lambda: cases.t3(), id="t3"),
        pytest.param(lambda: cases.t8(), id="t8"),
        pytest.param(lambda: cases.t9(withholding=()), id="t9-declared"),
        pytest.param(lambda: cases.t10(), id="t10"),
        pytest.param(lambda: two_currencies(carried={(X, OTHER): R(50)}), id="two-currencies-withheld"),
        pytest.param(lambda: two_currencies(withholding=()), id="two-currencies-declared"),
        pytest.param(lambda: cases.t7(tax_rate=RATE), id="t7"),
    ],
)
def test_a_published_plan_passes_every_check_of_its_schema(build) -> None:
    """Built, validated and read back; the ledger's taxes are the rows' for a Broker that withholds, and the reserves' for the
    rest. The steps can be followed: the report refuses a plan whose balances go below zero."""
    result = plan_exact_scenario(build(), solver_time_budget_seconds=20).result
    assert result.result_state == "ready_incumbent"
    solution = result.primary_solution
    sales = [row for row in solution.order_rows if row.kind == "sell"]
    assert sales, "PREMISE: the plan sells"

    def total(values) -> Fraction:
        return sum((Fraction(value) for value in values), Fraction())

    assert total(row.tax.amount for row in sales if row.tax_handling == "withheld") == total(row.broker_withheld_tax for row in solution.ledger_rows)
    assert total(row.amount.amount for row in solution.tax_reserves) == total(row.self_reserved_tax for row in solution.ledger_rows)
    assert total(row.foreign_withholding_tax.amount for row in sales) == total(row.foreign_withholding_tax for row in solution.ledger_rows)
    lost = solution.plan_accounts.money_lost
    owed = sum((money_fraction(row.tax) for row in solution.asset_type_tax_rows), Fraction())
    paid = money_fraction(lost.broker_withheld_tax) + money_fraction(lost.self_reserved_tax)
    assert 0 <= paid - owed < Fraction(2, 100), "shares are paid in whole cents, one cell each"


def test_plan_rebalancing_invest_and_sell_t3() -> None:
    """The whole way from the request: T3 sells 414 of A, buys 373 of B and sets 31.00 aside, to the last cent: 414 − 5 − 31 = 378
    = 373 + 5. Found by hand; the prudent model, which keeps a cent for the tax, stops at 413 and 372."""
    result = plan_rebalancing(REBALANCER_PLAN_INPUT_ADAPTER.validate_python(reb.t2(costs={"asset-a": "0.7"}, tax_rate="0.26")))
    assert REBALANCER_PLAN_OUTPUT_ADAPTER.validate_json(REBALANCER_PLAN_OUTPUT_ADAPTER.dump_json(result), strict=True) == result
    solution = result.primary_solution
    assert [(row.kind, row.instruction.amount.amount) for row in solution.order_rows] == [("sell", "414"), ("buy", "373")]
    sale, _purchase = solution.order_rows
    assert (sale.tax.amount, sale.net_credit.amount, sale.tax_handling) == ("31", "378", "reserved")
    assert [(row.broker_id, row.amount.amount) for row in solution.tax_reserves] == [(reb.BROKER, "31")]
    (row,) = solution.tax_basket_rows
    assert (row.scope.kind, row.basket_id, money_fraction(row.taxable), money_fraction(row.tax)) == ("declared", None, Fraction("119.2"), Fraction("30.992"))
    (ledger,) = solution.ledger_rows
    assert Fraction(ledger.final_physical) - Fraction(ledger.final_spendable) == 31
