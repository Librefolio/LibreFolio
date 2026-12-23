"""The taxes of a plan in the exact replay («Invest and sell», lot PN-C2 of release 1.5): one tax for the whole plan, by scope and
basket, posted on the cells that pay it. The model against this replay is in ``test_pac_planner_taxes_model.py``; the
formulas alone in ``test_financial_math/test_taxes.py``.

The cases are the ones computed by hand in the specification (REB §11): T3, T7 with taxes, T8, T9, T10.
"""

from __future__ import annotations

from dataclasses import replace

import pytest
from pydantic import TypeAdapter

from backend.app.schemas.pac_allocator.evidence import NumericObjectiveUnit, objective_unit_kind
from backend.app.services.pac_allocator import models as pac_models
from backend.app.services.pac_allocator import planner_report
from backend.app.services.pac_allocator.evaluation.evaluator import build_exact_policy_view
from backend.app.services.pac_allocator.evaluation.scenario import build_scenario_index
from backend.app.services.pac_allocator.evaluation.tax_lines import tax_lines
from backend.test_scripts.test_services import _reb_small_cases as cases
from backend.test_scripts.test_services.test_pac_planner_sales import BUY_B, SELL_A, SELL_A_ON_Y, _objectives, replay

R, ZERO, RATE, OTHER = cases.R, cases.ZERO, cases.RATE, cases.OTHER
X, Y = cases.BROKER, cases.BROKER_Y
SELL_FUND, SELL_STOCK = cases.sell_decision("asset:fund"), cases.sell_decision("asset:stock")
WHOLE = {SELL_FUND: 10, SELL_STOCK: 10}


def _posted(evaluation) -> dict[str, tuple]:
    """Every tax posting: its id, with its exact and its posted amount."""
    return {item.posting_id: (item.exact_amount, item.posted_amount) for item in evaluation.postings if item.family.endswith("tax")}


def _scopes(evaluation) -> dict:
    return {(scope.broker_id, basket.basket_id): basket.result for scope in evaluation.tax_scopes for basket in scope.baskets}


def _shares(scenario) -> dict[tuple[str, str], str]:
    """The tax-share decision of every cell that has one."""
    return {(share.broker_id, share.currency): share.decision_id for charge in tax_lines(scenario, build_scenario_index(scenario)).charges for share in charge.shares}


def _both_brokers(**fields):
    """T7 at 26 % with everything in one basket: A gains 20 a share on X and loses 20 a share on Y."""
    base = cases.t7()
    return cases.with_taxes(base, rules={"asset:a": {"tax_rate": RATE, "gain_basket_id": OTHER, "loss_basket_id": OTHER}}, baskets={OTHER: RATE}, **fields)


# --------------------------------------------------------------------------
# One tax for the plan
# --------------------------------------------------------------------------


def test_a_gain_and_a_loss_of_one_basket_offset_on_a_withholding_broker() -> None:
    """T8: sold alone the stock pays 78; with the fund's loss, nothing, and nothing is posted."""
    alone = replay(cases.t8(), {SELL_STOCK: 10})
    assert alone.costs.broker_withheld_tax == R(78) and alone.ledgers[0].final_spendable == R(922)
    both = replay(cases.t8(), WHOLE)
    assert _posted(both) == {} and both.ledgers[0].final_spendable == R(2000)
    result = _scopes(both)[(X, OTHER)]
    assert (result.gains, result.losses, result.losses_used, result.taxable, result.tax, result.loss_left) == (R(300), R(300), R(300), ZERO, ZERO, ZERO)


def test_a_gain_no_basket_takes_is_taxed_whole_and_the_loss_is_left() -> None:
    """T9: 78 on the fund, although the stock lost as much."""
    evaluation = replay(cases.t9(), WHOLE)
    assert _posted(evaluation) == {"broker-withheld-tax:route:sell:asset:fund": (R(78), R(78))}
    (scope,) = evaluation.tax_scopes
    assert scope.loose_tax == R(78) and _scopes(evaluation)[(X, OTHER)].loss_left == R(300)


@pytest.mark.parametrize(("withholding", "family"), [((X,), "broker_withheld_tax"), ((), "self_reserved_tax")])
def test_foreign_withholding_comes_first_and_leaves_the_account_whoever_pays_the_tax(withholding, family: str) -> None:
    """T10: 100 abroad, then 234 of the 900 left. On a Broker that withholds nothing at home, the 100 are gone all the same,
    while the 234 stay on the account and cannot be spent."""
    evaluation = replay(cases.t10(withholding=withholding), {SELL_STOCK: 10})
    (row,) = evaluation.ledgers
    assert (row.foreign_withholding_tax, getattr(row, family)) == (R(100), R(234))
    assert row.final_spendable == R(666)
    assert row.final_physical == (R(666) if withholding else R(900))
    assert evaluation.accounting.wealth_loss == R(334) and evaluation.accounting.identity_delta == ZERO
    (order,) = evaluation.orders
    assert (order.realized_gain, order.exact_foreign_withholding, order.exact_tax) == (R(1000), R(100), R(234))


def test_reserved_tax_is_physical_cash_and_not_spendable() -> None:
    """The money set aside buys nothing: 922 of C is the most, 923 leaves the cell short."""
    scenario = cases.t9(withholding=(), amount_step=cases.ONE)
    buy = cases.buy_decision("asset:c")
    for bought, accepted in ((922, True), (923, False)):
        evaluation = replay(scenario, {SELL_FUND: 1000, buy: bought})
        assert evaluation.feasible is accepted, bought
        assert evaluation.ledgers[0].final_physical - evaluation.ledgers[0].final_spendable == R(78)


def test_a_carried_loss_offsets_the_basket_tax_before_the_plans_own() -> None:
    """300 gained, 100 carried: 200 taxable, 52. With 250 carried and 300 lost in the plan, the carried go first."""
    evaluation = replay(cases.t8(carried={(X, OTHER): R(100)}), {SELL_STOCK: 10})
    result = _scopes(evaluation)[(X, OTHER)]
    assert (result.carried_used, result.taxable, result.tax) == (R(100), R(200), R(52)) and evaluation.costs.broker_withheld_tax == R(52)
    result = _scopes(replay(cases.t8(carried={(X, OTHER): R(250)}), WHOLE))[(X, OTHER)]
    assert (result.carried_used, result.losses_used, result.loss_left) == (R(250), R(50), R(250))


def test_losses_weigh_by_the_rate_of_their_asset() -> None:
    """A loss at 12.5 % saves 12.5 % of itself: 78 − 37.50."""
    base = cases.t8()
    context = base.sell_context
    scenario = replace(base, sell_context=replace(context, asset_tax=tuple(replace(item, tax_rate=R(1, 8)) if item.asset_id == "asset:fund" else item for item in context.asset_tax)))
    assert replay(scenario, WHOLE).costs.broker_withheld_tax == R(81, 2)


# --------------------------------------------------------------------------
# Scopes and cells
# --------------------------------------------------------------------------


def test_a_scope_is_each_withholding_broker_and_the_declared_income_together() -> None:
    """Ten shares gain 200 on X, ten lose 200 on Y. Two Brokers that withhold never see each other: X keeps 52, and Y's 200 are
    left. Declared together they offset. One of each kind: two scopes."""
    quanta = {SELL_A: 10, SELL_A_ON_Y: 10}
    apart = replay(_both_brokers(withholding=(X, Y)), quanta)
    assert apart.costs.broker_withheld_tax == R(52)
    assert {key: (item.tax, item.loss_left) for key, item in _scopes(apart).items()} == {(X, OTHER): (R(52), ZERO), (Y, OTHER): (ZERO, R(200))}
    together = replay(_both_brokers(), quanta)
    assert _posted(together) == {} and together.feasible
    assert {key: item.tax for key, item in _scopes(together).items()} == {(None, OTHER): ZERO}
    mixed = replay(_both_brokers(withholding=(X,)), quanta)
    assert mixed.costs.broker_withheld_tax == R(52)
    assert set(_scopes(mixed)) == {(X, OTHER), (None, OTHER)}


def test_a_loss_carried_at_one_broker_does_not_help_another() -> None:
    quanta = {SELL_A: 10}
    assert replay(_both_brokers(withholding=(X, Y), carried={(Y, OTHER): R(1000)}), quanta).costs.broker_withheld_tax == R(52)
    assert replay(_both_brokers(withholding=(X, Y), carried={(X, OTHER): R(1000)}), quanta).costs.broker_withheld_tax == ZERO


def test_a_declared_tax_is_set_aside_on_any_declared_cell_and_must_be_covered() -> None:
    """52 to set aside, on X, on Y or on both; not a cent less, and at most one cent per cell more."""
    scenario = _both_brokers()
    shares = _shares(scenario)
    assert set(shares) == {(X, "EUR"), (Y, "EUR")}
    for on_x, on_y, accepted in ((5200, 0, True), (2000, 3200, True), (5199, 0, False), (2600, 2602, True), (2601, 2602, False)):
        # Y has cash of its own only if it sells: ten shares there, whose loss would offset. So Y's part needs a transfer.
        lane = next(item for item in build_exact_policy_view(scenario).decisions if item.family == "broker_transfer" and item.entity_refs[1].entity_id == Y)
        evaluation = replay(scenario, {SELL_A: 10, shares[(X, "EUR")]: on_x, shares[(Y, "EUR")]: on_y, lane.decision_id: on_y})
        assert evaluation.feasible is accepted, (on_x, on_y, evaluation.conflict_codes)
        assert ("TAX_SHARES_COVER" in evaluation.conflict_codes) is not accepted
        by_cell = {(row.broker_id, row.currency): row.self_reserved_tax for row in evaluation.ledgers}
        assert by_cell == {(X, "EUR"): R(on_x, 100), (Y, "EUR"): R(on_y, 100)}


def test_the_split_of_a_tax_is_not_a_tie_break() -> None:
    view = build_exact_policy_view(_both_brokers())
    assert {item.family for item in view.decisions} >= {"tax_share"}
    assert not [decision_id for decision_id in view.tie_breaks[0].decision_ids if decision_id.startswith("tax:")]


def test_a_tax_with_one_cell_adds_no_decision_and_no_rule() -> None:
    for scenario in (cases.t3(), cases.t3(withholding=(X,)), cases.t8(), cases.t2()):
        view = build_exact_policy_view(scenario)
        assert not [item for item in view.decisions if item.family == "tax_share"]
        assert not [item for item in view.constraints if item.code.startswith("TAX_")]


def two_currencies(*, withholding: tuple[str, ...] = (X,), carried=None, quantum=None, rate=RATE, **fields):
    """A sold in euros and U in dollars on one Broker, 10 EUR a unit each and a cost of 5, both gains in «other»: a tax that two
    cells can pay. ``quantum`` makes the money coarser, for the enumeration."""
    base = cases.scenario(
        "two-currencies",
        **(
            {
                "holdings": {"asset:a": R(10), "asset:u": R(10)},
                "cash": ZERO,
                "weights": {"asset:a": cases.HALF, "asset:b": cases.HALF, "asset:u": ZERO},
                "prices": {"asset:a": R(10), "asset:b": R(10), "asset:u": R(10)},
                "whole_units": frozenset({"asset:a", "asset:b"}),
                "usd_asset": "asset:u",
                "fixed_fee": ZERO,
                "sells": ("asset:a", "asset:u"),
                "costs": {"holding:asset:a": R(5), "holding:asset:u": R(5)},
            }
            | fields
        ),
    )
    if quantum is not None:
        base = replace(base, currency_specs=tuple(replace(item, minor_unit=quantum) for item in base.currency_specs))
    rules = dict.fromkeys(("asset:a", "asset:u"), {"tax_rate": rate, "gain_basket_id": OTHER, "loss_basket_id": OTHER})
    return cases.with_taxes(base, rules=rules, baskets={OTHER: rate}, withholding=withholding, carried=carried)


def test_a_withholding_broker_takes_from_a_cell_no_more_than_its_gains_owe() -> None:
    """13 on the euros and 13 on the dollars; 50 carried save 13. The 13 left may leave either cell or both, never 14 from one,
    and never a cell that credited no gain."""
    scenario = two_currencies(carried={(X, OTHER): R(50)})
    shares = _shares(scenario)
    sold = {cases.sell_decision("asset:a"): 10, cases.sell_decision("asset:u"): 10}
    for euros, dollars, accepted in ((1300, 0, True), (0, 1300, True), (650, 650, True), (649, 650, False), (1302, 0, False)):
        evaluation = replay(scenario, {**sold, shares[(X, "EUR")]: euros, shares[(X, "USD")]: dollars})
        assert evaluation.feasible is accepted, (euros, dollars, evaluation.conflict_codes)
    wrong_cell = replay(two_currencies(), {cases.sell_decision("asset:a"): 10, shares[(X, "USD")]: 1300})
    assert "TAX_SHARE_WITHIN_GAINS" in wrong_cell.conflict_codes


def test_the_rows_of_a_withheld_tax_add_up_to_the_ledger() -> None:
    """Two stocks of one basket on one cell: the tax is posted once, and their rows split it in whole cents."""
    base = cases.scenario("rows", holdings={"asset:a": R(100), "asset:b": R(100)}, cash=ZERO, weights={"asset:a": cases.HALF, "asset:b": cases.HALF}, fixed_fee=ZERO, sells=("asset:a", "asset:b"), costs={"holding:asset:a": R(1, 3), "holding:asset:b": R(5, 7)})
    scenario = cases.with_taxes(base, rules=dict.fromkeys(("asset:a", "asset:b"), {"tax_rate": RATE, "gain_basket_id": OTHER}), baskets={OTHER: RATE}, withholding=(X,), carried={(X, OTHER): R(10)})
    evaluation = replay(scenario, {SELL_A: 77, cases.sell_decision("asset:b"): 61})
    (posting,) = [item for item in evaluation.postings if item.family == "broker_withheld_tax"]
    rows = [order.posted_tax for order in evaluation.orders]
    assert sum(rows, ZERO) == posting.posted_amount == evaluation.ledgers[0].broker_withheld_tax
    assert all((row / cases.CENT).denominator == 1 and row > ZERO for row in rows)
    assert ZERO <= posting.posted_amount - posting.exact_amount < cases.CENT
    assert sum((order.exact_tax for order in evaluation.orders), ZERO) == posting.exact_amount == _scopes(evaluation)[(X, OTHER)].tax


# --------------------------------------------------------------------------
# The hand-computed plans
# --------------------------------------------------------------------------


def _t3_by_hand(sold: int) -> tuple:
    """T3 with the fee inside the gain: ``tax = 26 % × (0.3 x − 5)`` rounded up to the cent, and what is left after both 5 EUR
    fees buys B by the euro. ``J = [(600 − x)² + (600 − y)² + left²]/10 000 + tax + 10`` with ``left`` the cash not spent."""
    owed = RATE * (R(3, 10) * sold - R(5))
    cents = owed / cases.CENT
    tax = cases.CENT * -(-cents.numerator // cents.denominator)
    spendable = R(sold) - R(10) - tax
    bought = spendable.numerator // spendable.denominator
    left = spendable - R(bought)
    lost = R(10) + tax
    # Uninvested: the cash left and the money lost, on 10 000 of wealth.
    distance = (R(600) - R(sold)).square() + (R(600) - R(bought)).square() + (left + lost).square()
    return distance / R(10_000) + lost, bought, tax


def test_t3_exact_plan_matches_the_fixed_integers() -> None:
    """Every euro of A tried by hand: the best is 414 sold and 373 bought, 31.00 of tax. The replay gives the same score, and a
    euro more or less is worse."""
    best = min(range(100, 1000), key=lambda sold: _t3_by_hand(sold)[0])
    score, bought, tax = _t3_by_hand(best)
    assert (best, bought, tax) == (414, 373, R(31))
    scenario = cases.t3()
    for sold in (best - 1, best, best + 1):
        by_hand, purchase, owed = _t3_by_hand(sold)
        evaluation = replay(scenario, {SELL_A: sold, BUY_B: purchase})
        assert evaluation.feasible and evaluation.costs.self_reserved_tax <= owed
        value = _objectives(build_exact_policy_view(scenario), evaluation)["plan_score"]
        assert (value.numerator, value.denominator) == (by_hand.numerator, by_hand.denominator)
        assert by_hand >= score


def test_t7_with_tax_the_higher_cost_basis_scores_better() -> None:
    """Ten shares gain 200 on X and lose 200 on Y: sold on Y they reach the target with no tax."""
    scenario = cases.t7(tax_rate=RATE)
    shares = _shares(scenario)
    view = build_exact_policy_view(scenario)
    back = next(item for item in view.decisions if item.family == "broker_transfer" and item.entity_refs[1].entity_id == X)
    on_x = replay(scenario, {SELL_A: 10, BUY_B: 948, shares[(X, "EUR")]: 5200})
    on_y = replay(scenario, {SELL_A_ON_Y: 10, BUY_B: 1000, back.decision_id: 100_000})
    assert on_x.feasible and on_y.feasible, (on_x.conflict_codes, on_y.conflict_codes)
    assert _objectives(view, on_y)["plan_score"] == 0 < _objectives(view, on_x)["plan_score"]


def test_the_do_nothing_plan_and_a_plan_without_sales_owe_nothing() -> None:
    scenario = cases.t8(carried={(X, OTHER): R(100)})
    evaluation = replay(scenario, {})
    assert evaluation.feasible and evaluation.tax_scopes == () and _posted(evaluation) == {}
    assert replay(cases.t4(), {BUY_B: 100}).tax_scopes == ()
    assert tax_lines(cases.t4(), build_scenario_index(cases.t4())).charges == ()


def test_the_foreign_withholding_is_in_the_ledger_identity() -> None:
    row = replay(cases.t10(), {SELL_STOCK: 10}).ledgers[0]
    with pytest.raises(ValueError, match="final_spendable"):
        replace(row, foreign_withholding_tax=ZERO)
    with pytest.raises(ValueError, match="foreign_withholding_tax"):
        replace(row, foreign_withholding_tax=R(-1))
    assert isinstance(row, pac_models.ExactBrokerLedgerEvaluation)


# --------------------------------------------------------------------------
# Where the declared tax is set aside (plan §9.16 of release 1.5)
# --------------------------------------------------------------------------


def _outside(evaluation) -> object:
    """The one objective counted in reserves outside: the stage between the operations and the priorities."""
    (value,) = [item.value for item in evaluation.objectives if item.ref_id.endswith(":reserve_outside_sales")]
    return value


def test_a_reserve_counts_as_outside_only_beyond_what_the_sales_of_its_cell_owe() -> None:
    """13 on the euros and 13 on the dollars, both sold on X, whose tax the user declares. A cell may hold the full tax of its
    own gains and one cent per sale; every cent beyond it is outside, and so is all of it where the plan sells nothing."""
    scenario = two_currencies(withholding=())
    shares = _shares(scenario)
    both = {cases.sell_decision("asset:a"): 10, cases.sell_decision("asset:u"): 10}
    for euros, dollars, outside in ((1300, 1300, 0), (1301, 1300, 0), (1302, 1299, 1), (2600, 0, 1299), (0, 2600, 1299)):
        evaluation = replay(scenario, both | {shares[(X, "EUR")]: euros, shares[(X, "USD")]: dollars})
        assert evaluation.feasible, (euros, dollars, evaluation.conflict_codes)
        assert _outside(evaluation) == R(outside), (euros, dollars)
    # Only the euros are sold: the dollars hold nothing of theirs, though U could have been sold too.
    only = {cases.sell_decision("asset:a"): 10}
    assert _outside(replay(scenario, only | {shares[(X, "EUR")]: 1300})) == ZERO
    held = cases.with_cash(scenario, {"USD": R(20)})
    assert _outside(replay(held, only | {_shares(held)[(X, "USD")]: 1300})) == R(1300)


def test_the_reserve_outside_the_sales_is_counted_in_minor_units() -> None:
    """PN §9.37: the figure is not a number of things but the smallest units of each cell's currency, added up. The wire says
    so, so the page does not show «19760» as a bare count."""
    units = {item.code: item.unit for item in build_exact_policy_view(two_currencies(withholding=())).objectives}

    assert (units["reserve_outside_sales"].kind, units["operation_count"].kind) == ("minor_units", "count")
    assert objective_unit_kind("reserve_outside_sales") == "minor_units"
    assert planner_report._objective_unit(units["reserve_outside_sales"], "EUR").kind == "minor_units"
    assert TypeAdapter(NumericObjectiveUnit).validate_python({"kind": "minor_units"}).kind == "minor_units"


def test_only_a_declared_tax_with_a_choice_of_cells_has_the_reserve_stage() -> None:
    """The PAC, «Invest only», a Broker that withholds and a declared tax with one cell keep the stages they had."""
    codes = [item.code for item in build_exact_policy_view(two_currencies(withholding=())).objectives]
    assert codes == ["plan_score", "operation_count", "reserve_outside_sales", "route_priority"]
    for scenario in (two_currencies(), cases.t3(), cases.t2(), cases.t1()):
        assert [item.code for item in build_exact_policy_view(scenario).objectives] == ["plan_score", "operation_count", "route_priority"]
