"""A weight on cash in the PAC (lot PN-CASSA of release 1.5): a Broker's cash in one currency as a target, like an Asset.

The weight is a share of the plan's money ``R``, never of the user's wealth. The requests are in euros at a price of 1 EUR a
unit, whole units and no fee, at «Target first», so every expected figure is a sum done by hand.
"""

from __future__ import annotations

import copy
from decimal import Decimal
from fractions import Fraction
from typing import get_args

import pytest

from backend.app.schemas.pac_allocator.base import PlannerIssueCode
from backend.app.schemas.pac_allocator.exact import exact_fraction, money_fraction
from backend.app.schemas.pac_allocator.request import PacPlannerRequest
from backend.app.services.pac_allocator.normalize import normalize_pac_plan
from backend.app.services.pac_allocator.numeric import ExactRatio
from backend.app.services.pac_allocator.planner import plan_pac_allocation
from backend.app.services.pac_allocator.preview import preview_pac_allocation
from backend.test_scripts.test_services._pac_synthetic_requests import amount_limit, asset_entry, cash_entry, fx_conversion_request, set_exposures

ETF_A, ETF_B = "asset-1", "asset-2"
TRAPPED, UNREACHABLE = "pac_allocator.cash_weight_trapped", "pac_allocator.cash_weight_unreachable"


def _request(*entries: dict, deposits: dict[str, dict[str, str]], held: dict[tuple[str, str], str] | None = None, moves: dict[tuple[str, str], str] | None = None, usd: bool = False) -> dict:
    """A PAC whose ETFs are bought on Directa alone; Fineco only holds cash.

    ``deposits``: each deposit, as the cap of its route to each Broker (its amount is their sum). ``held``: the selected cash by
    (Broker, currency). ``moves``: the cap of a route from a Broker's euro cash to another Broker. ``usd`` declares EUR/USD at 1.
    """
    names = sorted({entry["asset_id"] for entry in entries if entry["kind"] == "asset"})
    payload = fx_conversion_request("pac-cash", funding_currency="EUR", assets=[("EUR", "1")] * len(names), fx_rates={"EUR/USD": "1"} if usd else {})
    broker, contribution, road = payload["brokers"][0], payload["contributions"][0], payload["funding_routes"][0]
    payload["target_fidelity"] = {"kind": "target_first"}
    payload["target_weights"] = list(entries)
    payload["brokers"] = []
    for broker_id in ("directa", "fineco"):
        row = copy.deepcopy(broker) | {"broker_id": broker_id, "identity": {"kind": "manual_broker", "name": broker_id}}
        row["capabilities"][0]["capability_id"] = f"cap-{broker_id}"
        payload["brokers"].append(row)
    for route in payload["order_routes"]:
        route |= {"broker_id": "directa", "capability_id": "cap-directa"}
        route["cap"]["quantity"] = "100000"
    payload["contributions"] = [contribution | {"contribution_id": name, "label": name, "amount": _eur(sum(map(Decimal, caps.values())))} for name, caps in deposits.items()]
    payload["funding_routes"] = [road | {"funding_route_id": f"{name}-to-{to}", "source": {"kind": "contribution", "contribution_id": name}, "broker_id": to, "transfer_cap": _eur(cap)} for name, caps in deposits.items() for to, cap in caps.items()]
    payload["existing_cash"] = [{"cash_id": f"cash-{at}-{currency}", "broker_id": at, "available": _eur(amount, currency), "selected": _eur(amount, currency), "provenance_id": "prov-manual"} for (at, currency), amount in (held or {}).items()]
    payload["funding_routes"] += [road | {"funding_route_id": f"{at}-to-{to}", "source": {"kind": "existing_cash", "cash_id": f"cash-{at}-EUR"}, "broker_id": to, "transfer_cap": _eur(cap)} for (at, to), cap in (moves or {}).items()]
    return payload


def _eur(amount, currency: str = "EUR") -> dict:
    return {"amount": str(amount), "currency": currency}


def _normalized(payload: dict):
    return normalize_pac_plan(PacPlannerRequest.model_validate(payload))


def _codes(payload: dict) -> list[str]:
    return [issue.code for issue in _normalized(payload).issues]


def _solution(payload: dict):
    result = plan_pac_allocation(PacPlannerRequest.model_validate(payload), solver_time_budget_seconds=10.0, seeds=(1, 2, 3))
    assert result.result_state == "ready_incumbent", [issue.code for issue in result.issues]
    return result.primary_solution


def _bought(solution) -> dict[str, Fraction]:
    return {row.asset_id: money_fraction(row.final_value) for row in solution.asset_rows}


# -- the request ---------------------------------------------------------------------------


def test_a_pac_cash_entry_takes_a_weight() -> None:
    """The weight reaches the exact entry, with the limits beside it."""
    result = _normalized(_request(asset_entry(ETF_A, "0.9"), cash_entry("directa", "EUR", weight="0.1", maximum=amount_limit("500")), deposits={"salary": {"directa": "1000"}}))

    assert result.ready, [issue.code for issue in result.issues]
    (entry,) = result.normalized.cash_entries
    assert (entry.broker_id, entry.currency, entry.weight) == ("directa", "EUR", ExactRatio(1, 10))
    assert entry.maximum is not None


@pytest.mark.parametrize(("asset", "cash", "fits"), [("0.9", "0.1", True), ("1", "0", True), ("0.9", "0", False), ("1", "0.1", False)])
def test_pac_weights_of_assets_and_cash_total_one(asset: str, cash: str, fits: bool) -> None:
    codes = _codes(_request(asset_entry(ETF_A, asset), cash_entry("directa", "EUR", weight=cash), deposits={"salary": {"directa": "1000"}}))

    assert codes == ([] if fits else ["allocation.target_total_not_one"])


def test_the_issue_codes_follow_the_lot() -> None:
    codes = set(get_args(PlannerIssueCode))

    assert "pac_allocator.cash_weight_unsupported" not in codes
    assert {TRAPPED, UNREACHABLE} <= codes


# -- the two refusals (decision D1) --------------------------------------------------------


@pytest.mark.parametrize(
    ("held", "moves"),
    [
        pytest.param({("fineco", "EUR"): "500"}, None, id="no-road"),
        pytest.param({("fineco", "EUR"): "500"}, {("fineco", "directa"): "200"}, id="a-road-for-a-part"),
        # 500 USD beside the euro cell: a conversion can bring them in, and they are no more in the plan's money than euros there.
        pytest.param({("fineco", "USD"): "500"}, None, id="convertible-into-the-cell"),
    ],
)
def test_cash_with_no_road_in_a_weighted_cell_is_refused(held, moves) -> None:
    """Case 1: 1 000 EUR deposited, 500 on Fineco with no road to a purchase, ETF 90 % and Fineco 10 %. The engine would buy 700
    instead of 900 and answer «not invested −200»."""
    entries = (asset_entry(ETF_A, "0.9"), cash_entry("fineco", "EUR", weight="0.1"))
    roads = {"salary": {"directa": "900", "fineco": "100"}}
    result = _normalized(_request(*entries, deposits=roads, held=held, moves=moves, usd=True))

    assert [issue.code for issue in result.issues] == [TRAPPED]
    (issue,) = result.issues
    assert not result.ready
    assert issue.path.model_dump() == {"kind": "field", "section": "targets", "entity_kind": "cash", "entity_id": "fineco:EUR", "field": "weight"}
    # The way out the sentence names: without that selection the same plan is accepted.
    assert _codes(_request(*entries, deposits=roads, usd=True)) == []


def test_cash_that_can_be_spent_may_sit_in_a_weighted_cell() -> None:
    """Never stricter than reality: the 500 EUR on Directa can buy the ETF there, so they are plan money like the deposit."""
    solution = _solution(_request(asset_entry(ETF_A, "0.9"), cash_entry("directa", "EUR", weight="0.1"), deposits={"salary": {"directa": "500"}}, held={("directa", "EUR"): "500"}))

    assert _bought(solution) == {ETF_A: 900}


def test_a_weighted_cash_no_money_reaches_is_refused() -> None:
    """Case 2: the one deposit goes to Directa. The engine would buy 950 instead of 900 to make up for an empty Fineco."""
    entries = (asset_entry(ETF_A, "0.9"), cash_entry("fineco", "EUR", weight="0.1"))
    result = _normalized(_request(*entries, deposits={"salary": {"directa": "1000"}}))

    assert [issue.code for issue in result.issues] == [UNREACHABLE]
    (issue,) = result.issues
    assert not result.ready
    assert issue.path.model_dump() == {"kind": "field", "section": "targets", "entity_kind": "cash", "entity_id": "fineco:EUR", "field": "weight"}


def test_a_weighted_cash_a_conversion_reaches_is_accepted() -> None:
    """Never stricter than reality: a dollar cell on Directa is filled by converting the euros deposited there."""
    solution = _solution(_request(asset_entry(ETF_A, "0.9"), cash_entry("directa", "USD", weight="0.1"), deposits={"salary": {"directa": "1000"}}, usd=True))

    assert _bought(solution) == {ETF_A: 900}
    assert [(row.source_debit.currency, row.destination_credit.currency) for row in solution.conversions] == [("EUR", "USD")]


# -- the plan and its cash row -------------------------------------------------------------


def test_the_example_keeps_a_hundred_on_directa() -> None:
    """The plan's own example (§2.3): 1 000 EUR, ETF A 60 %, ETF B 30 %, Directa's euros 10 %. The cash is a row of the 100 %."""
    solution = _solution(_request(asset_entry(ETF_A, "0.6"), asset_entry(ETF_B, "0.3"), cash_entry("directa", "EUR", weight="0.1"), deposits={"salary": {"directa": "1000"}}))

    assert _bought(solution) == {ETF_A: 600, ETF_B: 300}
    (cash,) = solution.cash_rows
    assert (cash.broker_id, cash.currency) == ("directa", "EUR")
    assert [money_fraction(value) for value in (cash.target_value, cash.final_value, cash.residual)] == [100, 100, 0]
    assert [exact_fraction(weight) for weight in (cash.target_weight, cash.final_weight)] == [Fraction(1, 10), Fraction(1, 10)]
    assert money_fraction(solution.uninvested_row.final_value) == 0


def test_a_cash_entry_with_limits_alone_keeps_its_row() -> None:
    """The gate «the PAC does not move»: with no weight the answer has today's fields and nothing more."""
    solution = _solution(_request(asset_entry(ETF_A, "1"), cash_entry("directa", "EUR", minimum=amount_limit("50")), deposits={"salary": {"directa": "1000"}}))

    (cash,) = solution.model_dump()["cash_rows"]
    assert set(cash) == {"broker_id", "currency", "final_value", "minimum", "maximum"}


# -- the plan's money: what can reach a purchase or a cash with a weight ------------------


@pytest.mark.parametrize(
    "deposits",
    [pytest.param({"salary": {"directa": "900"}, "savings": {"fineco": "100"}}, id="a-deposit-for-the-cash-alone"), pytest.param({"salary": {"directa": "900", "fineco": "100"}}, id="one-deposit-two-capped-roads")],
)
def test_money_for_the_weighted_cash_alone_is_plan_money(deposits) -> None:
    """900 EUR for the ETF's Broker and 100 for the savings account, 90 % and 10 %: 900 and 100, not 810 and 90."""
    solution = _solution(_request(asset_entry(ETF_A, "0.9"), cash_entry("fineco", "EUR", weight="0.1"), deposits=deposits))

    assert money_fraction(solution.accounting.fixed_reference) == 1000
    assert _bought(solution) == {ETF_A: 900}
    (cash,) = solution.cash_rows
    assert money_fraction(cash.final_value) == 100


def test_everything_in_cash_deposits_everything() -> None:
    """Case 3: nothing is bought and the deposit goes in. SCIP reads the squared distance within its tolerance, so a few cents
    may stay at home."""
    solution = _solution(_request(asset_entry(ETF_A, "0"), cash_entry("directa", "EUR", weight="1"), deposits={"salary": {"directa": "1000"}}))

    assert solution.order_rows == []
    (cash,) = solution.cash_rows
    assert Fraction(99995, 100) <= money_fraction(cash.final_value) <= 1000
    # Nothing is invested, so there is no exposure to show.
    assert solution.exposure_rows == []


def test_everything_in_a_cash_that_already_holds_money_is_accepted() -> None:
    """No Asset has a weight, so no purchase is falsified: 2 000 EUR already on Directa with no road out, 500 deposited there.
    ``R`` is 2 500 and the plan makes that one transfer."""
    solution = _solution(_request(asset_entry(ETF_A, "0"), cash_entry("fineco", "EUR", weight="1"), deposits={"salary": {"fineco": "500"}}, held={("fineco", "EUR"): "2000"}))

    assert money_fraction(solution.accounting.fixed_reference) == 2500
    assert (solution.order_rows, len(solution.funding_actions)) == ([], 1)
    (cash,) = solution.cash_rows
    # The cents SCIP's tolerance may leave at home, as in the test above.
    assert (money_fraction(cash.target_value), Fraction(249995, 100) <= money_fraction(cash.final_value) <= 2500) == (2500, True)


def test_with_cash_weights_alone_a_cell_that_cannot_be_emptied_shows_its_gap() -> None:
    """Half and half, 2 000 EUR stuck on Fineco and 500 deposited on Directa: nothing is refused, and the table says it."""
    solution = _solution(_request(asset_entry(ETF_A, "0"), cash_entry("directa", "EUR", weight="0.5"), cash_entry("fineco", "EUR", weight="0.5"), deposits={"salary": {"directa": "500"}}, held={("fineco", "EUR"): "2000"}))

    rows = {row.broker_id: (money_fraction(row.target_value), money_fraction(row.final_value)) for row in solution.cash_rows}
    assert rows == {"directa": (1250, 500), "fineco": (1250, 2000)}


# -- the exposure targets are on the invested part ---------------


def test_exposure_targets_are_shares_of_the_assets_alone() -> None:
    """60 % and 30 % beside 10 % of cash: two thirds and one third of what is invested, the base of the final weights."""
    payload = _request(asset_entry(ETF_A, "0.6"), asset_entry(ETF_B, "0.3"), cash_entry("directa", "EUR", weight="0.1"), deposits={"salary": {"directa": "1000"}})
    for asset, category in zip(payload["assets"], ("north", "south"), strict=True):
        set_exposures(payload, asset["asset_id"], [{"dimension": "geography", "category_id": category, "label": category, "weight": "1", "provenance_id": "prov-manual"}])
    rows = {row.category_id: row for row in _solution(payload).exposure_rows if row.dimension == "geography"}

    assert {category: exact_fraction(row.target_weight) for category, row in rows.items()} == {"north": Fraction(2, 3), "south": Fraction(1, 3)}
    assert {category: exact_fraction(row.final_weight.value) for category, row in rows.items()} == {"north": Fraction(2, 3), "south": Fraction(1, 3)}


# -- the preview, while the weights are typed ----------------------------------------------


def _preview(payload: dict):
    return preview_pac_allocation(PacPlannerRequest.model_validate(payload | {"operation": "preview"}))


@pytest.mark.parametrize("asset", ["0.9", "0.8"], ids=["weights-whole", "weights-still-short"])
def test_the_preview_counts_the_money_of_a_weighted_cash(asset: str) -> None:
    """The total says 1 000 EUR whether or not the weights make 100 % yet, so it does not jump while the user types."""
    result = _preview(_request(asset_entry(ETF_A, asset), cash_entry("fineco", "EUR", weight="0.1"), deposits={"salary": {"directa": "900", "fineco": "100"}}))

    assert result.result_state == "preview_ready"
    assert money_fraction(result.total) == 1000


@pytest.mark.parametrize("asset", ["1", "0.8"], ids=["weights-whole", "weights-still-short"])
def test_the_preview_leaves_out_the_money_of_a_cash_with_limits_alone(asset: str) -> None:
    """The gate «the PAC does not move»: a limit makes no destination, so 900 EUR as before."""
    result = _preview(_request(asset_entry(ETF_A, asset), cash_entry("fineco", "EUR", maximum=amount_limit("50")), deposits={"salary": {"directa": "900", "fineco": "100"}}))

    assert result.result_state == "preview_ready"
    assert money_fraction(result.total) == 900


@pytest.mark.parametrize("asset", ["0.9", "0.8"], ids=["weights-whole", "weights-still-short"])
def test_the_preview_refuses_a_weight_the_plan_refuses(asset: str) -> None:
    result = _preview(_request(asset_entry(ETF_A, asset), cash_entry("fineco", "EUR", weight="0.1"), deposits={"salary": {"directa": "1000"}}))

    assert result.result_state == "preview_invalid"
    assert UNREACHABLE in [issue.code for issue in result.issues]


def test_a_weighted_cash_with_nothing_to_place_is_not_refused() -> None:
    """No money selected yet: nothing is missing a road, so no sentence about roads."""
    assert _codes(_request(asset_entry(ETF_A, "0.9"), cash_entry("fineco", "EUR", weight="0.1"), deposits={"salary": {"directa": "0"}})) == []
