"""The taxes in the SCIP model («Invest and sell», lot PN-C2 of release 1.5), against the exact replay of
``test_pac_planner_taxes.py``: a pinned plan holds in the model exactly when the replay accepts it, no tax variable may leave
the value the replay posts, and the solver's plan is the best of all of them.
"""

from __future__ import annotations

from dataclasses import replace
from fractions import Fraction
from itertools import product

import pytest

from backend.app.services.pac_allocator.evaluation.evaluator import build_exact_policy_view
from backend.app.services.pac_allocator.evaluation.scenario import build_scenario_index
from backend.app.services.pac_allocator.evaluation.tax_lines import tax_lines
from backend.app.services.pac_allocator.planner import plan_exact_scenario
from backend.app.services.pac_allocator.posting_reserve import posting_reserves, shared_tax_steps
from backend.test_scripts.test_services import _pac_exhaustive_oracle as oracle_module
from backend.test_scripts.test_services import _reb_small_cases as cases
from backend.test_scripts.test_services._pac_exhaustive_oracle import estimate_oracle_domain_size
from backend.test_scripts.test_services.test_pac_planner_sales import _TARGET_FIRST, BUY_B, SELL_A, SELL_A_ON_Y, _constraint_names, _objectives, _pinned, assert_solver_equals_oracle, holds, replay, solve
from backend.test_scripts.test_services.test_pac_planner_taxes import SELL_FUND, SELL_STOCK, _both_brokers, _shares, two_currencies

R, ZERO, RATE, OTHER = cases.R, cases.ZERO, cases.RATE, cases.OTHER
X, Y = cases.BROKER, cases.BROKER_Y
BUY_C = cases.buy_decision("asset:c")


def _float(value) -> float:
    return value.numerator / value.denominator


def _range_of(scenario, quanta: dict[str, int], prefix: str) -> dict[str, tuple[float, float]]:
    """The least and the most every variable called ``prefix…`` can be on a pinned plan."""
    reading = _pinned(scenario, quanta)
    names = [variable.name for variable in reading.model.getVars() if variable.name.startswith(prefix)]
    found: dict[str, tuple[float, float]] = {}
    for name in names:
        ends = []
        for sense in ("minimize", "maximize"):
            program = _pinned(scenario, quanta)
            (variable,) = [item for item in program.model.getVars() if item.name == name]
            program.model.setObjective(variable, sense)
            program.model.optimize()
            assert program.model.getStatus() == "optimal", (name, sense)
            ends.append(program.model.getObjVal())
        found[name] = (ends[0], ends[1])
    return found


# --------------------------------------------------------------------------
# One value for every tax
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("carried", "quanta", "tax"),
    [
        pytest.param(None, {SELL_STOCK: 10}, 78, id="gain-alone"),
        pytest.param(None, {SELL_FUND: 5, SELL_STOCK: 10}, 39, id="partly-offset"),
        pytest.param(None, {SELL_FUND: 10, SELL_STOCK: 10}, 0, id="offset"),
        pytest.param(None, {SELL_FUND: 10, SELL_STOCK: 3}, 0, id="more-loss-than-gain"),
        pytest.param(100, {SELL_STOCK: 10}, 52, id="carried"),
        pytest.param(100, {}, 0, id="nothing-sold"),
    ],
)
def test_the_tax_of_a_basket_has_one_value_from_below_and_from_above(carried: int | None, quanta: dict[str, int], tax: int) -> None:
    """Pushed down and pushed up, the variable gives the replay's tax: a plan can neither hide it nor inflate it."""
    scenario = cases.t8(carried=None if carried is None else {(X, OTHER): R(carried)})
    evaluation = replay(scenario, quanta)
    assert _float(evaluation.costs.broker_withheld_tax) == tax, "PREMISE"
    ((least, most),) = _range_of(scenario, quanta, "basket_tax:").values()
    assert least == pytest.approx(tax, abs=1e-4) and most == pytest.approx(tax, abs=1e-4)


def _either_sign(**fields):
    """The stock's fee decides whether its sale gains: 100 EUR a step at a cost of 0.97, a fee of 5 EUR. One step loses, two
    gain."""
    return cases.fund_and_stock(fund_cost=R(13, 10), stock_cost=R(97, 100), fund={"loss_basket_id": OTHER}, stock={"gain_basket_id": OTHER, "loss_basket_id": OTHER}, **({"fixed_fee": R(5)} | fields))


@pytest.mark.parametrize("steps", [0, 1, 2, 10])
def test_a_sale_is_never_a_gain_and_a_loss_at_once(steps: int) -> None:
    """Both could grow together and leave their difference alone; the loss would then offset another gain for free."""
    scenario = _either_sign()
    evaluation = replay(scenario, {SELL_STOCK: steps})
    gain = _float(evaluation.orders[0].realized_gain) if steps else 0.0
    for name, expected in (("sale_gain:", max(gain, 0.0)), ("sale_loss:", max(-gain, 0.0))):
        ((least, most),) = _range_of(scenario, {SELL_STOCK: steps}, name).values()
        assert least == pytest.approx(expected, abs=1e-4) and most == pytest.approx(expected, abs=1e-4), name


def test_a_sign_binary_only_where_the_data_do_not_say_the_sign() -> None:
    """The fund always loses, whatever the size of its sale; the stock at a cost of 0.70 always gains; at 0.97 it depends."""
    signs = {item.route_id: (item.can_gain, item.can_lose) for item in tax_lines(_either_sign(), build_scenario_index(_either_sign())).sales}
    assert signs == {"route:sell:asset:fund": (False, True), "route:sell:asset:stock": (True, True)}
    assert {name for name in _constraint_names(_either_sign()) if name.startswith("sale_gain_side")} == {"sale_gain_side:route:sell:asset:stock"}
    assert not [name for name in _constraint_names(cases.t8()) if name.startswith("sale_gain_side")]


def test_a_basket_nothing_can_offset_needs_no_binary() -> None:
    assert not [name for name in _constraint_names(cases.t3()) if name.startswith("basket_tax")]
    assert [name for name in _constraint_names(cases.t8()) if name.startswith("basket_tax_upper")]


def test_a_scenario_that_owes_nothing_gets_no_tax_row() -> None:
    prefixes = ("sale_", "basket_", "tax_")
    for scenario in (cases.t2(), cases.t4(), cases.t7()):
        assert not [name for name in _constraint_names(scenario) if name.startswith(prefixes)]


# --------------------------------------------------------------------------
# The model and the replay accept the same plans
# --------------------------------------------------------------------------


def test_the_model_spends_no_tax_and_no_more_than_it() -> None:
    """T9 with the tax set aside: 922 of C can be bought and 923 cannot. By the euro a sale's tax may fall between two cents
    (0.078 a euro), so the prudent model keeps a cent and stops at 921; the wide one reaches 922."""
    scenario = cases.t9(withholding=(), amount_step=cases.ONE)
    for bought, prudent, exact in ((921, True, True), (922, False, True), (923, False, False)):
        quanta = {SELL_FUND: 1000, BUY_C: bought}
        assert replay(scenario, quanta).feasible is exact is holds(scenario, quanta, outer=True), bought
        assert holds(scenario, quanta) is prudent, bought


def test_the_model_covers_a_shared_tax_as_the_replay_asks() -> None:
    """Shares that cover the tax to the cent hold, a cent less does not, on declared cells and on a withholding Broker's."""
    declared = _both_brokers()
    shares = _shares(declared)
    for on_x in (5199, 5200, 5201, 5203):
        quanta = {SELL_A: 10, shares[(X, "EUR")]: on_x}
        assert holds(declared, quanta) is replay(declared, quanta).feasible, on_x
    withheld = two_currencies(carried={(X, OTHER): R(50)})
    shares = _shares(withheld)
    sold = {cases.sell_decision("asset:a"): 10, cases.sell_decision("asset:u"): 10}
    for euros, dollars in ((1300, 0), (0, 1300), (650, 650), (649, 650), (1302, 0)):
        quanta = {**sold, shares[(X, "EUR")]: euros, shares[(X, "USD")]: dollars}
        assert holds(withheld, quanta) is replay(withheld, quanta).feasible, (euros, dollars)


def test_no_share_is_asked_when_the_losses_cover_the_gains() -> None:
    """The hair the cover row asks over the tax must not turn a tax of zero into a cent."""
    scenario = _both_brokers()
    assert replay(scenario, {SELL_A: 10, SELL_A_ON_Y: 10}).feasible
    assert holds(scenario, {SELL_A: 10, SELL_A_ON_Y: 10})


def test_a_tax_keeps_a_reserve_only_where_it_can_round() -> None:
    """By the euro the tax of T3 may fall between two cents, and its posting keeps one; T8 by the hundred is in whole cents."""
    assert posting_reserves(cases.t3())["self-reserved-tax:route:sell:asset:a"] == cases.CENT
    assert not any(posting_reserves(cases.t8()).values())


def test_a_shared_tax_that_cannot_round_is_covered_to_the_cent() -> None:
    """The cover row asks its hair only where the tax may fall between two minor units: otherwise it would cost one more."""
    assert shared_tax_steps(two_currencies(carried={(X, OTHER): R(50)})) == {"8:broker:x:basket:other": cases.CENT}
    assert shared_tax_steps(two_currencies(costs={"holding:asset:a": R(16, 3), "holding:asset:u": R(5)}))["8:broker:x:basket:other"] < cases.CENT


def _reduced_two_currencies(**fields):
    """Money in whole units, so that every split of the tax near its value can be tried."""
    return two_currencies(quantum=cases.ONE, **({"holdings": {"asset:a": R(4), "asset:u": R(4)}} | fields))


@pytest.mark.parametrize("carried", [None, {(X, OTHER): R(7)}], ids=["none", "carried"])
def test_every_split_the_model_accepts_the_replay_accepts(carried) -> None:
    """Prudent ⊆ replay ⊆ wide, on every pair of shares around the tax, at each quantity sold."""
    scenario = _reduced_two_currencies(carried=carried)
    shares = _shares(scenario)
    accepted = 0
    for sold_a, sold_u, euros, dollars in ((*sold, *split) for sold in ((0, 0), (1, 0), (4, 3), (4, 4)) for split in product(range(7), repeat=2)):
        quanta = {cases.sell_decision("asset:a"): sold_a, cases.sell_decision("asset:u"): sold_u, shares[(X, "EUR")]: euros, shares[(X, "USD")]: dollars}
        evaluation = replay(scenario, quanta)
        if not evaluation.candidate_valid:
            continue
        prudent, wide = holds(scenario, quanta), holds(scenario, quanta, outer=True)
        assert prudent <= evaluation.feasible <= wide, (quanta, evaluation.conflict_codes)
        accepted += prudent
    assert accepted > 4, "PREMISE: the model must accept some splits at most quantities"


# --------------------------------------------------------------------------
# The plans of the solver
# --------------------------------------------------------------------------


def test_t3_scip_plan_matches_the_fixed_integers() -> None:
    """Every euro tried by hand gives 414 and 373 (``test_t3_exact_plan_matches_the_fixed_integers``), a plan that spends its
    last cent. The model keeps a cent for the rounding of the tax, so it takes the second of that list, one euro less of each
    and 0.3 cents of score worse."""
    scenario = cases.t3()
    view, _result, evaluation, plan = solve(scenario)
    assert plan == {SELL_A: 413, BUY_B: 372}
    assert evaluation.ledgers[0].self_reserved_tax == R(3092, 100)
    best = replay(scenario, {SELL_A: 414, BUY_B: 373})
    assert 0 < _objectives(view, evaluation)["plan_score"] - _objectives(view, best)["plan_score"] < Fraction(3, 1000)


def test_t7_scip_sells_on_the_broker_with_the_higher_cost() -> None:
    """At 26 % ten shares sold on Y lose and reach the target with no tax; on X they would owe 52."""
    scenario = cases.t7(tax_rate=RATE)
    view, _result, evaluation, plan = solve(scenario)
    assert plan[SELL_A_ON_Y] == 10 and SELL_A not in plan
    assert evaluation.costs.self_reserved_tax == ZERO and _objectives(view, evaluation)["plan_score"] == 0


def _harvest(rate, **fields):
    """The stock must go and gains 300; the fund is on target and at a loss: selling it moves away from the target and saves
    its share of the tax."""
    return cases.fund_and_stock(
        fund_cost=R(13, 10),
        stock_cost=R(7, 10),
        fund={"loss_basket_id": OTHER, "tax_rate": rate},
        stock={"gain_basket_id": OTHER, "tax_rate": rate},
        weights={"asset:c": cases.HALF, "asset:fund": cases.HALF, "asset:stock": ZERO},
        **fields,
    )


def test_a_loss_is_harvested_only_when_it_pays() -> None:
    """With no tax the fund stays; at 26 % part of it goes, and the plan pays less than it would without."""
    *_rest, plan = solve(_harvest(ZERO))
    assert plan[SELL_STOCK] == 10 and SELL_FUND not in plan
    view, _result, evaluation, plan = solve(_harvest(RATE))
    assert plan[SELL_STOCK] == 10 and plan[SELL_FUND] > 0
    kept = {key: value for key, value in plan.items() if key != SELL_FUND}
    kept[BUY_C] = 9
    without = replay(_harvest(RATE), kept)
    assert without.feasible
    assert _objectives(view, evaluation)["plan_score"] < _objectives(view, without)["plan_score"]


def _reduced_t3(**fields):
    return cases.t3(amount_step=R(50), sells=("asset:a",), caps={"asset:a": R(50), "asset:b": R(1000)}, sell_caps={"asset:a": R(1000)}, **fields)


def _two_cells(**fields):
    """Two units of each at half the gain in tax, money by the ten: conversions, purchases, sales and both shares walked.
    «Target first», so that the sales are worth their tax."""
    whole = frozenset({"asset:a", "asset:b", "asset:u"})
    return two_currencies(
        **({"quantum": R(10), "rate": cases.HALF, "holdings": {"asset:a": R(2), "asset:u": R(2)}, "costs": {"holding:asset:a": ZERO, "holding:asset:u": ZERO}, "whole_units": whole, "target_fidelity": _TARGET_FIRST, "caps": {"asset:a": cases.ONE, "asset:b": R(2), "asset:u": cases.ONE}} | fields)
    )


# Steps of 200 EUR: every case keeps its signs and offsets, on a sixth of the plans.
_COARSE = {"amount_step": R(200), "caps": {"asset:fund": R(200), "asset:stock": R(200)}}


@pytest.mark.parametrize(
    "build",
    [
        pytest.param(_reduced_t3, id="t3-reserved"),
        pytest.param(lambda: _reduced_t3(withholding=(X,)), id="t3-withheld"),
        pytest.param(lambda: cases.t8(**_COARSE), id="t8"),
        pytest.param(lambda: cases.t8(withholding=(), carried={(None, OTHER): R(100)}, **_COARSE), id="t8-declared-carried"),
        pytest.param(lambda: cases.t9(**_COARSE), id="t9"),
        pytest.param(lambda: cases.t10(**_COARSE), id="t10"),
        pytest.param(lambda: _either_sign(**_COARSE, fixed_fee=R(10)), id="either-sign"),
        pytest.param(lambda: _harvest(RATE, **_COARSE), id="harvest"),
    ],
)
def test_the_solver_equals_the_exhaustive_oracle_with_taxes(build) -> None:
    scenario = build()
    assert estimate_oracle_domain_size(build_exact_policy_view(scenario)) < 5_000
    assert_solver_equals_oracle(scenario)


@pytest.mark.parametrize(
    "fields",
    [
        pytest.param({}, id="withheld"),
        pytest.param({"carried": {(X, OTHER): R(10)}}, id="withheld-carried"),
        pytest.param({"withholding": ()}, id="declared"),
    ],
)
def test_the_solver_equals_the_oracle_where_two_cells_pay_one_tax(monkeypatch: pytest.MonkeyPatch, fields: dict) -> None:
    """Both shares walked with every sale and purchase. Conversions alone make the domain too large, and lose a unit out of two
    here: the oracle walks at most two of them, from the dollars to the euros B is bought with."""
    scenario = _two_cells(**fields)
    walked = oracle_module._decision_value_range

    def narrow(access):
        if access.decision_id.startswith("fx:"):
            return tuple(range(3)) if access.decision_id.endswith("USD:EUR") else (0,)
        return walked(access)

    monkeypatch.setattr(oracle_module, "_decision_value_range", narrow)
    view = build_exact_policy_view(scenario)
    assert estimate_oracle_domain_size(view) < 20_000
    _view, _result, evaluation, plan = solve(scenario)
    best = oracle_module.run_exhaustive_oracle(scenario, view)
    assert _objectives(view, evaluation) == _objectives(view, best.best_evaluation)
    assert any(decision_id.startswith("tax:") for decision_id in plan), "PREMISE: the best plan owes a tax"


# --------------------------------------------------------------------------
# Properties
# --------------------------------------------------------------------------


def test_a_higher_rate_never_improves_the_best_score() -> None:
    scores = []
    for rate in (ZERO, R(1, 8), RATE, cases.HALF):
        scenario = cases.with_taxes(cases.t2(amount_step=R(10), costs={"holding:asset:a": R(7, 10)}), rules={"asset:a": {"tax_rate": rate}})
        view, _result, evaluation, _plan = solve(scenario)
        scores.append(_objectives(view, evaluation)["plan_score"])
    assert scores == sorted(scores) and scores[0] < scores[-1]


def test_a_gain_cannot_feed_a_loss_into_another_basket() -> None:
    """The stock gains into no basket and would lose into «other», where the fund gains: a stock sale that gains leaves the fund's
    tax whole, in the model as in the replay."""
    scenario = cases.fund_and_stock(fund_cost=R(7, 10), stock_cost=R(97, 100), fund={"gain_basket_id": OTHER}, stock={"loss_basket_id": OTHER}, fixed_fee=R(5))
    quanta = {SELL_FUND: 10, SELL_STOCK: 10}
    evaluation = replay(scenario, quanta)
    expected = _float(evaluation.tax_scopes[0].baskets[0].result.tax)
    assert expected == pytest.approx(float(Fraction(26, 100) * 295)), "PREMISE: 300 less the fund's fee, untouched by the stock"
    ((least, most),) = _range_of(scenario, quanta, "basket_tax:").values()
    assert least == pytest.approx(expected, abs=1e-4) and most == pytest.approx(expected, abs=1e-4)


def test_a_declared_tax_stays_in_the_cell_of_the_sale_that_owes_it() -> None:
    """Plan §9.16 of release 1.5. A is sold in euros with a tax to set aside, and the Broker holds dollars that the plan turns
    into euros at no cost. Setting the tax aside in dollars and converting less scores the same with the same operations: only
    the reserve's own tie-break keeps it in euros. Proven, so no seed and no time limit decides it."""
    base = cases.scenario(
        "reserve-tie",
        holdings={"asset:a": R(5600), "asset:b": R(4400)},
        cash=R(1),
        weights={"asset:a": cases.HALF, "asset:b": cases.HALF, "asset:u": ZERO},
        usd_asset="asset:u",
        fixed_fee=ZERO,
        sells=("asset:a",),
        costs={"holding:asset:a": R(1, 2)},
    )
    scenario = cases.with_taxes(cases.with_cash(replace(base, fx_spread_rate=ZERO), {"USD": R(400)}), rules={"asset:a": {"tax_rate": cases.RATE}}, withholding=())
    result = plan_exact_scenario(scenario, solver_time_budget_seconds=30, seeds=(1, 2, 3)).result
    assert result.proof.kind == "optimal_proven", "PREMISE"
    solution = result.primary_solution
    assert [row.kind for row in solution.order_rows] == ["sell", "buy"] and len(solution.conversions) == 1, "PREMISE: one sale, one buy, one conversion"
    assert [item.amount.currency for item in solution.tax_reserves] == ["EUR"]
