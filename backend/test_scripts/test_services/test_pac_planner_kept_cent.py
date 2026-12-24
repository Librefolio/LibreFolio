"""A plan that uses the money to the cent is found, whatever could have rounded (lot PN-RISERVA of release 1.5, plan §9.72).

The prudent model keeps a cent for every posting that could round against the plan. When a plan's own amounts are whole
cents that cent is not needed, but the model keeps it all the same: the plan is hidden, and a worse one, a whole share short,
is called proven. One case for each kind of posting: a purchase, the credit of an exchange, a fee, the proceeds of a sale.
"""

from __future__ import annotations

import time

import pytest

from backend.app.schemas.pac_allocator.preview import REBALANCER_TOOL_INPUT_ADAPTER, PacPlannerRequest
from backend.app.services.pac_allocator import planner
from backend.app.services.pac_allocator.numeric import ExactRatio as R
from backend.app.services.pac_allocator.proof import PROOF_NOT_CONFIRMED_REASON
from backend.app.services.pac_allocator.seed_runs import RUN_GRACE_SECONDS
from backend.test_scripts.test_services import _reb_small_requests as reb
from backend.test_scripts.test_services import test_pac_planner_cash_rule as cash_rule
from backend.test_scripts.test_services import test_pac_planner_idle_cash as idle
from backend.test_scripts.test_services import test_pac_planner_pac_cash as pac
from backend.test_scripts.test_services._pac_synthetic_requests import amount_limit, asset_entry, cash_entry, fx_conversion_request


def _purchase(deposit: str, minimum: str, price: str) -> dict:
    """A PAC of one ETF in whole shares, with a minimum left in cash on its Broker."""
    cash = cash_entry("directa", "EUR", weight="0", minimum=amount_limit(minimum))
    payload = pac._request(asset_entry(pac.ETF_A, "1"), cash, deposits={"salary": {"directa": deposit}})
    payload["assets"][0]["quote"]["amount"] = price
    return payload


def _exchange(euros: str, price: str, rate: str) -> dict:
    """A PAC of one ETF in dollars, in whole shares, paid with euros."""
    return fx_conversion_request("kept-cent", funding_currency="EUR", assets=[("USD", price)], fx_rates={"EUR/USD": rate}, amount=euros)


def _free_orders(payload: dict, rate: str = "0") -> dict:
    for schedule in payload["brokers"][0]["fee_schedules"]:
        schedule["fixed_fee"]["amount"], schedule["rate"] = "0", rate
    return payload


def _fee(cash: str, step: str, rate: str) -> dict:
    """A Rebalancer that buys by amount, in steps of ``step`` €, with a fee in percent."""
    return _free_orders(reb.request("kept-cent-fee", holdings={"asset-a": "1"}, cash=cash, weights={"asset-a": "1"}, amount_step=step), rate)


def _sale(quantity: str, price: str, bought_price: str, *, cost: str | None = None, tax_rate: str = "0") -> dict:
    """A Rebalancer that sells all of A, in whole shares, to buy B with the proceeds, less the tax on the gain over ``cost``."""
    both = {"asset-a": price, "asset-b": bought_price}
    payload = reb.request("kept-cent-sale", holdings={"asset-a": quantity}, cash="0", weights={"asset-a": "0", "asset-b": "1"}, prices=both, whole_units=frozenset(both))
    return _free_orders(reb.selling(payload, assets=("asset-a",), costs={"asset-a": cost or price}, tax_rate=tax_rate))


# The request, and the orders of the best plan. Each amount is a whole number of cents, though it comes from three decimals, a
# rate or a percentage. Every «round» twin could not round at all, and was right before too.
CASES = {
    "purchase": (lambda: _purchase("3999", "2000", "9.995"), {"buy": 200}),
    "purchase-small-minimum": (lambda: _purchase("2000", "1", "9.995"), {"buy": 200}),
    "purchase-round": (lambda: _purchase("3999", "2000", "19.99"), {"buy": 100}),
    "exchange": (lambda: _exchange("1000.00", "110.00", "1.1"), {"buy": 10}),
    "exchange-small": (lambda: _exchange("100.00", "21.70", "1.085"), {"buy": 5}),
    "fee": (lambda: _fee("1000.15", "100", "0.00015"), {"buy": 1000}),
    "fee-round": (lambda: _fee("1001", "100", "0.001"), {"buy": 1000}),
    "sale": (lambda: _sale("200", "9.995", "19.99"), {"sell": 200, "buy": 100}),
    "taxed-sale": (lambda: _sale("200", "9.995", "17.39", cost="4.995", tax_rate="0.26"), {"sell": 200, "buy": 100}),
    "sale-round": (lambda: _sale("200", "9.99", "19.98"), {"sell": 200, "buy": 100}),
}


def _plan(payload: dict, fidelity: dict):
    payload |= {"target_fidelity": fidelity}
    if "contributions" not in payload:
        return planner.plan_rebalancing(REBALANCER_TOOL_INPUT_ADAPTER.validate_python(payload), solver_time_budget_seconds=20.0, seeds=(1, 2, 3))
    return planner.plan_pac_allocation(PacPlannerRequest.model_validate(payload), solver_time_budget_seconds=20.0, seeds=(1, 2, 3))


def _orders(result) -> dict[str, float]:
    """What each order asks: shares, or euros for one by amount."""
    orders = ((row.kind, row.instruction) for row in result.primary_solution.order_rows)
    return {kind: float(order.quantity if order.kind == "whole_quantity" else order.amount.amount) for kind, order in orders}


@pytest.mark.parametrize("fidelity", idle.FIDELITIES, ids=["target-first", "balanced", "faithful"])
@pytest.mark.parametrize("case", CASES)
def test_the_money_is_used_to_the_cent(case: str, fidelity: dict) -> None:
    build, best = CASES[case]

    result = _plan(build(), fidelity)

    assert _orders(result) == best
    assert result.proof.kind == "optimal_proven"


def _two_etfs(deposit: str, minimum: str, first: str, second: str) -> dict:
    """A PAC of two ETFs, 35 % and 65 %, in whole shares, with a minimum left in cash."""
    cash = cash_entry("directa", "EUR", weight="0", minimum=amount_limit(minimum))
    payload = pac._request(asset_entry(pac.ETF_A, "0.35"), asset_entry(pac.ETF_B, "0.65"), cash, deposits={"salary": {"directa": deposit}})
    prices = {pac.ETF_A: first, pac.ETF_B: second}
    for asset in payload["assets"]:
        asset["quote"]["amount"] = prices[asset["asset_id"]]
    return payload


# The money, the minimum, the two prices; the shares of each; whether the wide model can say that nothing is better. A cent
# short of the best plan, the wide model still holds it and the replay refuses it: the plan stays, without the word.
TWO_ETFS = {
    "to-the-cent": (("30.00", "0", "9.995", "19.995"), (1, 1), True),
    "a-cent-short": (("29.99", "0", "9.995", "19.995"), (0, 1), False),
    "to-the-cent-with-a-minimum": (("349.99", "100", "49.995", "99.995"), (1, 2), True),
    "a-cent-short-with-a-minimum": (("349.98", "100", "49.995", "99.995"), (0, 2), False),
}


@pytest.mark.parametrize("case", TWO_ETFS)
def test_a_cent_short_of_the_best_plan_the_plan_stays_and_loses_the_word_proven(case: str) -> None:
    request, shares, proven = TWO_ETFS[case]

    result = _plan(_two_etfs(*request), idle.FIDELITIES[0])

    bought = {row.asset_id: int(row.instruction.quantity) for row in result.primary_solution.order_rows}
    assert (bought.get(pac.ETF_A, 0), bought.get(pac.ETF_B, 0)) == shares
    assert not result.primary_solution.rounding_top_ups and not result.issues
    assert result.stop_reason == "completed"
    assert (result.proof.kind, getattr(result.proof, "reason_code", None)) == (("optimal_proven", None) if proven else ("not_proven", PROOF_NOT_CONFIRMED_REASON))


def test_a_wide_model_asked_at_the_end_of_the_time_answers_before_the_run_is_stopped(monkeypatch: pytest.MonkeyPatch) -> None:
    """The prudent model may close «infeasible» on its last second. The wide one then gets a tenth of the run's time more: above
    50 s that was longer than the grace, all three runs were stopped, and a request with a plan failed."""
    cash, price, _, _ = cash_rule._ZERO_BAND_CASES["far, B rounds"]
    scenario = cash_rule._cash_band_scenario("zero-band", cash, price, R(2000), R(2000))
    real, given = planner._search, []

    def search(scenario, view, *, outer=False, solver_time_budget_seconds=None, **options):
        given.append((outer, solver_time_budget_seconds))
        return real(scenario, view, outer=outer, solver_time_budget_seconds=5.0, **options)

    monkeypatch.setattr(planner, "_search", search)
    limit = 60.0
    found = real(scenario, planner.build_exact_policy_view(scenario), checkpoint=None, solver_time_budget_seconds=5.0, seed=1)
    planner._publish_run(scenario, planner.build_exact_policy_view(scenario), (), None, limit, planner._rebalancer_product(None), None, found, started=time.monotonic() - limit, seed=1)

    assert [outer for outer, _seconds in given] == [True], "PREMISE: the prudent model is infeasible"
    assert given[0][1] < RUN_GRACE_SECONDS
