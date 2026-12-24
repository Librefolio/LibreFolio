"""A plan exactly on a limit can win, whatever the amounts (lot PN-MARGINE of release 1.5, plan §9.71).

SCIP accepts a row broken by a millionth of what it holds. The rows of the limits kept a margin against it, and the best plan was
out of the model whenever it met the limit to the cent: the planner bought one share less, or one more, and called that plan
proven. Round numbers do it, the ones a person types. No fee, one currency unless a case says otherwise: every figure is a sum
done by hand.
"""

from __future__ import annotations

from dataclasses import replace
from fractions import Fraction

import pytest
from pyscipopt import Model

from backend.app.schemas.pac_allocator.preview import REBALANCER_TOOL_INPUT_ADAPTER
from backend.app.services.pac_allocator.constraints.exact_rows import add_decision_rows
from backend.app.services.pac_allocator.evaluation.evaluator import build_exact_policy_view
from backend.app.services.pac_allocator.models import ExactPlannerScenario
from backend.app.services.pac_allocator.normalize import normalize_rebalancer_plan
from backend.app.services.pac_allocator.numeric import ExactRatio as R
from backend.test_scripts.test_services import _reb_small_requests as reb
from backend.test_scripts.test_services import test_pac_planner_idle_cash as idle
from backend.test_scripts.test_services import test_pac_planner_pac_cash as pac
from backend.test_scripts.test_services import test_pac_planner_wasted_fee as walked
from backend.test_scripts.test_services._pac_exhaustive_oracle import run_exhaustive_oracle
from backend.test_scripts.test_services._pac_synthetic_requests import amount_limit, asset_entry, cash_entry

A, B = pac.ETF_A, pac.ETF_B
SCORES = ("target_distance", "wealth_loss", "plan_score")
FIDELITIES = pytest.mark.parametrize("fidelity", idle.FIDELITIES, ids=["target-first", "balanced", "faithful"])


def _priced(payload: dict, **prices: object) -> dict:
    """``payload`` with the price of a share of ``a`` and of ``b``."""
    by_asset = {A: prices.get("a"), B: prices.get("b")}
    for asset in payload["assets"]:
        if by_asset.get(asset["asset_id"]) is not None:
            asset["quote"]["amount"] = str(by_asset[asset["asset_id"]])
    return payload


def _plan(payload: dict, fidelity: dict) -> tuple[dict[str, Fraction], object]:
    result = idle._run(payload | {"target_fidelity": fidelity})
    return idle._bought(result), result.primary_solution


# -- an ETF two Brokers sell, any amount ---------------------------------------------------


@FIDELITIES
@pytest.mark.parametrize(
    ("price", "weight", "limits", "bought"),
    [
        pytest.param(500, "1", {"maximum": 1000}, 1000, id="maximum-of-two-shares"),
        pytest.param(250, "1", {"maximum": 1000}, 1000, id="maximum-of-four-shares"),
        pytest.param(100, "1", {"maximum": 1000}, 1000, id="maximum-of-ten-shares"),
        pytest.param(1, "1", {"maximum": 50}, 50, id="a-small-maximum"),
        pytest.param(500, "0.1", {"minimum": 1000}, 1000, id="minimum-above-the-target"),
    ],
)
def test_an_etf_sold_by_two_brokers_ends_on_its_limit(price: int, weight: str, limits: dict, bought: int, fidelity: dict) -> None:
    """2 000 € to invest, on either Broker. ETF B takes the rest of the target, or has a maximum of zero."""
    rest = asset_entry(B, "0", maximum=amount_limit("0")) if weight == "1" else asset_entry(B, "0.9")
    entry = asset_entry(A, weight, **{side: amount_limit(str(amount)) for side, amount in limits.items()})
    payload = _priced(pac._request(entry, rest, deposits={"salary": {"directa": "2000", "fineco": "2000"}}), a=price)
    payload["contributions"][0]["amount"]["amount"] = "2000"

    result = idle._run(idle._on(payload, A, "directa", "fineco") | {"target_fidelity": fidelity})

    assert pac._bought(result.primary_solution)[A] == bought
    # Two shares, «Faithful»: SCIP may close the count of the operations on a plan with more of them, and the right plan stays
    # unproven. It is not the limit's doing.
    assert result.proof.kind == "optimal_proven" or (price, fidelity) == (500, idle.FIDELITIES[2])


# The deposit, which Brokers take an amount, the price of a share of ETF A, its minimum and the margin of each route: one share, or
# a cent, is worth thousands of the row's steps, and a decision a millionth away from whole was worth many.
_BY_AMOUNT = {
    "shares-and-an-amount": ("2000", ("fineco",), "534.87", "1500.16", ("0.0025", "0.0025")),
    "shares-and-an-amount-cheaper": ("2000", ("fineco",), "433.66", "1500.59", ("0.0025", "0.0025")),
    "two-amounts": ("2000", ("directa", "fineco"), "521.42", "1500.35", ("0.001", "0.0025")),
    "two-large-amounts": ("60000", ("directa", "fineco"), "58.57", "45000.14", ("0.001", "0.0025")),
}


def on_two_brokers_by_amount(payload: dict, by_amount: tuple[str, ...], margins: tuple[str, str]) -> dict:
    """``payload`` with ETF A on both Brokers, in amounts of a cent on those of ``by_amount``; ``margins``: the execution margin of
    every route on Directa, then on Fineco."""
    payload = idle._on(payload, A, "directa", "fineco")
    for broker in payload["brokers"]:
        if broker["broker_id"] in by_amount:
            capability = {"kind": "monetary_amount", "capability_id": f"cap-amount-{broker['broker_id']}", "order_amount_step": {"amount": "0.01", "currency": "EUR"}}
            broker["capabilities"].append(capability)
    for route in payload["order_routes"]:
        route["execution_margin_rate"] = margins[route["broker_id"] == "fineco"]
        if route["asset_id"] == A and route["broker_id"] in by_amount:
            route["capability_id"] = f"cap-amount-{route['broker_id']}"
            route.pop("minimum_if_active", None)
            route.pop("cap", None)
    return payload


def _by_amount(case: str, fidelity: dict) -> tuple[dict, Fraction]:
    """The PAC of ``case`` and the minimum of its ETF A, which is above its target."""
    deposit, brokers, price, minimum, margins = _BY_AMOUNT[case]
    entry = asset_entry(A, "0.1", minimum=amount_limit(minimum))
    payload = _priced(pac._request(entry, asset_entry(B, "0.9"), deposits={"salary": {"directa": deposit, "fineco": deposit}}), a=price)
    payload["contributions"][0]["amount"]["amount"] = deposit
    return on_two_brokers_by_amount(payload, brokers, margins) | {"target_fidelity": fidelity}, Fraction(minimum)


@FIDELITIES
@pytest.mark.parametrize("case", _BY_AMOUNT)
def test_an_etf_bought_by_amount_on_one_of_two_brokers_has_a_plan_at_its_minimum(case: str, fidelity: dict) -> None:
    """The plan ends on the minimum or one cent above: never without a plan, never below."""
    payload, minimum = _by_amount(case, fidelity)

    result = idle._run(payload)

    assert result.result_state == "ready_incumbent"
    assert minimum <= pac._bought(result.primary_solution)[A] <= minimum + Fraction(1, 100)


@pytest.mark.parametrize("seed", [2, 4, 5])
def test_every_search_of_two_large_amounts_finds_a_plan(seed: int) -> None:
    """The digits alone say the limit exactly, and SCIP lost itself in them: tens of thousands of nodes, and no plan."""
    payload, _minimum = _by_amount("two-large-amounts", idle.FIDELITIES[2])

    result = idle.plan_pac_allocation(idle.PacPlannerRequest.model_validate(payload), solver_time_budget_seconds=5.0, seeds=(seed,))

    assert result.result_state == "ready_incumbent"


@pytest.mark.parametrize("sign", [1, -1], ids=["bought", "sold"])
@pytest.mark.parametrize(
    ("worths", "side"),
    [
        pytest.param((21_448_287, 400), 60_156_416, id="a-share-and-a-cent"),
        pytest.param((2_005, 2_002), 301_120_996, id="two-amounts"),
        pytest.param((779_672_900_727, 40_000_000), 1_006_160_355_572, id="a-price-with-four-decimals"),
        pytest.param((7, 5), 1_000_001, id="a-large-side-of-small-decisions"),
        pytest.param((3, 2), 1_000, id="a-small-side"),
    ],
)
def test_a_sum_of_decisions_is_compared_to_the_step(worths: tuple[int, int], side: int, sign: int) -> None:
    """The nearest sum on the allowed side of the bound, found by SCIP alone after its presolve, is the one found by hand."""
    shares = range(2)
    if sign == 1:
        best = min(worths[0] * a + worths[1] * -(-(side - worths[0] * a) // worths[1]) for a in shares if worths[0] * a <= side)
    else:
        best = max(worths[0] * a + worths[1] * ((side - worths[0] * a) // worths[1]) for a in shares if worths[0] * a <= side)
    model = Model()
    model.hideOutput()
    a, b = model.addVar(vtype="I", lb=0, ub=1), model.addVar(vtype="I", lb=0, ub=10**7)
    # What is sold is a sum of negative amounts: at most ``side`` sold is a sum of at least ``-side``.
    add_decision_rows(model, [(R(sign * worths[0]), a), (R(sign * worths[1]), b)], least=R(sign * side), name_least="row")
    model.setObjective(worths[0] * a + worths[1] * b, "minimize" if sign == 1 else "maximize")
    model.optimize()

    found = [round(model.getVal(variable)) for variable in (a, b)]

    assert worths[0] * found[0] + worths[1] * found[1] == best


# -- a cash of more than 10 000 € ----------------------------------------------------------


@FIDELITIES
@pytest.mark.parametrize(
    ("held", "limit", "price", "bought"),
    [
        pytest.param(9000, {"minimum": 5000}, 500, 4500, id="below-ten-thousand"),
        pytest.param(20000, {"minimum": 5000}, 1, 15500, id="one-euro-a-share"),
        pytest.param(20000, {"minimum": 5000}, 500, 15500, id="a-minimum"),
        pytest.param(30000, {"minimum": 10000}, 500, 20500, id="a-larger-minimum"),
        pytest.param(3000000, {"minimum": 500000}, 500, 2500500, id="millions"),
    ],
)
def test_a_large_cash_is_spent_down_to_its_minimum(held: int, limit: dict, price: int, bought: int, fidelity: dict) -> None:
    """``held`` € on Fineco can all move to Directa, where 500 € arrive and ETF A, the whole target, is bought."""
    entry = cash_entry("fineco", "EUR", weight="0", **{side: amount_limit(str(amount)) for side, amount in limit.items()})
    payload = idle._case(held={idle.FINECO: str(held)}, moves={("fineco", "directa"): str(held)}, cash=(entry,))

    plan, solution = _plan(_priced(payload, a=price), fidelity)

    assert plan == {A: bought, B: 0}
    assert idle._final_cash(solution, "fineco") == limit["minimum"]


@FIDELITIES
def test_a_large_cash_ends_on_its_maximum(fidelity: dict) -> None:
    """20 000 € already on Directa, 90 % of the target and at most 15 000 €: ten shares of ETF A at 500 € are enough, though it
    is only 10 % of the target; eleven are too many. (Were the money still to be deposited, the distance would not feel a cent
    left behind, and the plan could stay unproven, with or without a limit's margin.)"""
    cash = cash_entry("directa", "EUR", weight="0.9", maximum=amount_limit("15000"))
    payload = pac._request(asset_entry(A, "0.1"), cash, deposits={"salary": {"directa": "1"}}, held={("directa", "EUR"): "19999"})

    plan, _solution = _plan(_priced(payload, a=500), fidelity)

    assert plan == {A: 5000}


# -- the money beside idle cash ------------------------------------------------------------


@FIDELITIES
def test_a_large_purchase_beside_idle_cash_uses_the_plans_money_to_the_cent(fidelity: dict) -> None:
    """21 000 € on Fineco, 20 000 of them the plan's. B, at 5 000 € a share, has a minimum of 15 000 €: the other 5 000 € move,
    and with the 500 € of the deposit they buy 11 shares of A."""
    payload = idle._case(held={idle.FINECO: "21000"}, moves={("fineco", "directa"): "20000"}, minimum=amount_limit("15000"))

    plan, solution = _plan(_priced(payload, a=500, b=5000), fidelity)

    assert plan == {A: 5500, B: 15000}
    assert idle._final_cash(solution, "fineco") == 1000


@pytest.mark.parametrize("amount", [10001, 20000, 90000])
def test_a_minimum_of_all_the_money_there_is_proven(amount: int) -> None:
    payload = idle._case(held={idle.FINECO: str(amount + 1000)}, moves={("fineco", "directa"): str(amount)}, minimum=amount_limit(str(amount)))

    assert idle._bought(idle._run(payload)) == {A: 500, B: amount}


@pytest.mark.parametrize(("road", "bought"), [(40000, {A: 0, B: 20000}), (39999, None)])
def test_a_large_deposit_idle_in_part_pays_with_the_rest_of_it(road: int, bought: dict | None) -> None:
    """Of a deposit of 40 000 €, Directa takes 20 000 at most, so 20 000 are idle wherever they are. A purchase of 20 000 € on
    Fineco needs those there first: with a road for one euro less, the last euro would be idle cash."""
    payload = idle._case(held={}, deposits={"salary": {"directa": "20000", "fineco": str(road)}}, minimum=amount_limit("20000"))
    payload["contributions"][0]["amount"]["amount"] = "40000"
    result = idle._run(payload)

    if bought is None:
        assert idle._refused(result) == [B]
        return
    assert idle._bought(result) == bought
    assert idle._final_cash(result.primary_solution, "fineco") == 20000


# -- all the cash, in two currencies -------------------------------------------------------


@FIDELITIES
@pytest.mark.parametrize(("held", "minimum", "bought"), [(2000, 1000, 1500), (20000, 5000, 15500)])
def test_all_the_cash_in_two_currencies_is_spent_down_to_its_minimum(held: int, minimum: int, bought: int, fidelity: dict) -> None:
    """100 USD on Fineco count too, as 100 €: the minimum is ``minimum`` + 100."""
    entry = {"kind": "other_cash", "weight": "0", "minimum": amount_limit(str(minimum + 100)), "maximum": None}
    payload = idle._case(held={idle.FINECO: str(held), ("fineco", "USD"): "100"}, moves={("fineco", "directa"): str(held)}, cash=(entry,), usd=True)

    plan, _solution = _plan(_priced(payload, a=500), fidelity)

    assert plan == {A: bought, B: 0}


# -- every plan of small cases -------------------------------------------------------------


def _two_brokers(price: int, weight: str, **limits: int) -> ExactPlannerScenario:
    """400 € for A, on either Broker, and B at 100 € a share on Directa; money in steps of 100."""
    entry = asset_entry(A, weight, **{side: amount_limit(str(amount)) for side, amount in limits.items()})
    payload = _priced(pac._request(entry, asset_entry(B, f"{1 - float(weight):.1f}"), deposits={"salary": {"directa": "400", "fineco": "400"}}), a=price, b=100)
    payload["contributions"][0]["amount"]["amount"] = "400"
    result = pac._normalized(idle._on(payload, A, "directa", "fineco"))
    assert result.ready, [issue.code for issue in result.issues]
    scenario = result.normalized
    routes = tuple(replace(route, cap=replace(route.cap, value=R(400, price if route.asset_id == A else 100))) for route in scenario.order_routes)
    return replace(scenario, order_routes=routes, currency_specs=tuple(replace(item, minor_unit=R(100)) for item in scenario.currency_specs))


def _all_in_one_broker(*, cash: str, cash_limits: dict | None = None, a_limits: dict | None = None, second_route: bool = False) -> ExactPlannerScenario:
    """A Rebalancer with 40 000 € in cash and money in cents: A at 4 000 € a unit, B at 5 000, 5 € an order. ``second_route``
    also buys A by amount, in steps of 2 000 €."""
    payload = reb.request("limits", holdings={"asset-a": "1", "asset-b": "1"}, cash="40000", weights={"asset-a": "0.5", "asset-b": "0.5"}, prices={"asset-a": "4000", "asset-b": "5000"}, whole_units=frozenset({"asset-a", "asset-b"}), amount_step="2000")
    share = f"{(1 - float(cash)) / 2:.3f}"
    limits = {side: amount_limit(str(amount)) for side, amount in (a_limits or {}).items()}
    bounds = {side: amount_limit(str(amount)) for side, amount in (cash_limits or {}).items()}
    payload["target_weights"] = [asset_entry("asset-a", share, **limits), asset_entry("asset-b", share), cash_entry(reb.BROKER, "EUR", weight=cash, **bounds)]
    if second_route:
        (route,) = [item for item in payload["order_routes"] if item["asset_id"] == "asset-a"]
        payload["order_routes"].append(route | {"route_id": "route-buy-asset-a-amount", "capability_id": "cap-eur-amount", "fee_schedule_id": "fee-cap-eur-amount"})
    result = normalize_rebalancer_plan(REBALANCER_TOOL_INPUT_ADAPTER.validate_python(payload))
    assert result.ready, [issue.code for issue in result.issues]
    return result.normalized


SMALL_CASES = {
    "pac-maximum": lambda: _two_brokers(100, "1.0", maximum=200),
    "pac-minimum": lambda: _two_brokers(200, "0.1", minimum=200),
    "pac-both": lambda: _two_brokers(100, "0.2", minimum=200, maximum=200),
    # Two orders and 25 000 € of purchases leave exactly 14 990 €: one unit more, or fewer orders, cannot.
    "cash-minimum": lambda: _all_in_one_broker(cash="0.1", cash_limits={"minimum": 14990}),
    "cash-maximum": lambda: _all_in_one_broker(cash="0.9", cash_limits={"maximum": 21990}),
    "asset-maximum-two-routes": lambda: _all_in_one_broker(cash="0.1", a_limits={"maximum": 14000}, second_route=True),
    "asset-minimum-two-routes": lambda: _all_in_one_broker(cash="0.8", a_limits={"minimum": 18000}, second_route=True),
}


@pytest.mark.parametrize("fidelity", walked.FIDELITIES, ids=["target-first", "balanced", "faithful"])
@pytest.mark.parametrize("name", list(SMALL_CASES))
def test_the_solver_finds_the_best_of_every_plan_within_the_limits(name: str, fidelity) -> None:
    scenario = replace(SMALL_CASES[name](), target_fidelity=fidelity)
    view = build_exact_policy_view(scenario)
    best = run_exhaustive_oracle(scenario, view)
    assert best.best_evaluation is not None, "PREMISE: a plan fits the limits"
    (limit,) = {reference.ref_id for reference in view.constraints if reference.code == "ENTRY_VALUE_WITHIN_LIMITS"}
    (fact,) = [item for item in best.best_evaluation.constraints if item.ref_id == limit]
    assert fact.value in (fact.lower_bound, fact.upper_bound), "PREMISE: the best plan is exactly on its limit, so a margin would leave it out"
    _view, evaluation, _plan = walked._solve(scenario)
    found, right = walked._values(view, evaluation), walked._values(view, best.best_evaluation)

    assert {code: value for code, value in found.items() if code in SCORES} == {code: value for code, value in right.items() if code in SCORES}
