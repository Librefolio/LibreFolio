"""«All the cash» as a target (release 1.5, plan §9.57 and §9.59): one entry, with a weight and limits, for the cash that has no
target of its own, on whichever Broker and in whichever currency it is.

- the request: one entry at most, its weight with the others to one, an empty one worth nothing;
- in the PAC a weight here makes all the selected money the plan's: the cash that reaches no purchase, the contribution with no
  route and the part beyond its cap included; with limits alone the base stays what it was;
- a cash entry at 0 % is inside it, in the plan, in the checks and in the preview;
- the checks before the calculation: minimums, maximums, and a weight no money can take;
- its row, the largest deviation and what the result refuses;
- the distance: against every plan walked one by one SCIP's is the best, and losing money never comes nearer.

The PAC's requests are those of ``test_pac_planner_pac_cash``: 1 € a unit, whole units, no fee, «Target first».
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import replace
from fractions import Fraction
from itertools import product

import pytest
from pydantic import ValidationError

from backend.app.schemas.pac_allocator.exact import exact_fraction, money_fraction
from backend.app.schemas.pac_allocator.preview import PAC_TOOL_INPUT_ADAPTER, REBALANCER_TOOL_INPUT_ADAPTER
from backend.app.schemas.pac_allocator.rows import OtherCashEntryRow, OtherCashItemRow, PacCashEntryRow
from backend.app.services.pac_allocator.evaluation.evaluator import build_exact_policy_view, cash_limit_overshoots, evaluate_exact_candidate
from backend.app.services.pac_allocator.models import CandidateActionVector, CandidateDecision, ExactLimit, ExactOtherCashEntry, ExactPlannerScenario, ExactTargetFidelity
from backend.app.services.pac_allocator.normalize import normalize_rebalancer_plan
from backend.app.services.pac_allocator.planner import plan_rebalancing
from backend.app.services.pac_allocator.preview import preview_pac_allocation, preview_rebalancing
from backend.test_scripts.test_services import _reb_small_cases as cases
from backend.test_scripts.test_services import _reb_small_requests as reb
from backend.test_scripts.test_services import test_pac_planner_pac_cash as pac
from backend.test_scripts.test_services import test_pac_planner_wasted_fee as walked
from backend.test_scripts.test_services._pac_synthetic_requests import amount_limit, asset_entry, cash_entry, share_limit

R = cases.R
ETF, OTHER_ETF = pac.ETF_A, pac.ETF_B
UNREACHABLE = "pac_allocator.cash_weight_unreachable"


def _other(weight: str = "0", *, minimum: dict | None = None, maximum: dict | None = None) -> dict:
    return {"kind": "other_cash", "weight": weight} | ({} if minimum is None else {"minimum": minimum}) | ({} if maximum is None else {"maximum": maximum})


def _extra_deposit(payload: dict, amount: str, *, more_on: str | None = None) -> dict:
    """``amount`` more euros deposited: as a contribution with no route, or on the contribution ``more_on``, beyond its caps."""
    if more_on is None:
        payload["contributions"].append(payload["contributions"][0] | {"contribution_id": "savings", "label": "savings", "amount": pac._eur(amount)})
    else:
        (item,) = [item for item in payload["contributions"] if item["contribution_id"] == more_on]
        item["amount"] = pac._eur(Fraction(item["amount"]["amount"]) + Fraction(amount))
    return payload


def _problems(result) -> list[tuple[str, str, str, str | None]]:
    """Every issue as its code, its entry and its field."""
    return [(issue.code, issue.path.entity_kind, issue.path.entity_id, getattr(issue.path, "field", None)) for issue in result.issues]


def _amounts(row, *fields: str) -> list[Fraction]:
    return [money_fraction(getattr(row, field)) for field in fields]


# -- the request ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("entries", "codes"),
    [
        pytest.param([asset_entry(ETF, "0.9"), _other("0.1")], [], id="to-one"),
        pytest.param([asset_entry(ETF, "0.8"), cash_entry("directa", "EUR", weight="0.1"), _other("0.1")], [], id="beside-a-cash-of-its-own"),
        pytest.param([asset_entry(ETF, "1"), _other("0.1")], ["allocation.target_total_not_one"], id="over-one"),
        pytest.param([asset_entry(ETF, "0"), _other("1.1")], ["allocation.target_weight_out_of_range"], id="out-of-range"),
        pytest.param([asset_entry(ETF, "0.8"), _other("0.1"), _other("0.1")], ["allocation.duplicate_id"], id="twice"),
    ],
)
def test_the_weight_counts_with_the_others(entries: list[dict], codes: list[str]) -> None:
    result = pac._normalized(pac._request(*entries, deposits={"salary": {"directa": "1000"}}))

    assert [issue.code for issue in result.issues] == codes
    assert result.ready is not bool(codes)


def test_an_entry_that_says_nothing_changes_nothing() -> None:
    """At 0 % and with no limit it leaves the scenario of the same request without it."""
    deposits = {"salary": {"directa": "1000"}}
    with_it, without = (pac._normalized(pac._request(asset_entry(ETF, "1"), *extra, deposits=deposits)).normalized for extra in ([_other()], []))

    assert with_it == without
    assert with_it.other_cash is None


# -- the PAC's money -----------------------------------------------------------------------


def _nothing_more(payload: dict) -> dict:
    return payload


@pytest.mark.parametrize(
    ("held", "more"),
    [
        pytest.param({("fineco", "EUR"): "500"}, _nothing_more, id="cash-with-no-road"),
        pytest.param({}, lambda payload: _extra_deposit(payload, "500"), id="contribution-with-no-route"),
        pytest.param({}, lambda payload: _extra_deposit(payload, "500", more_on="salary"), id="contribution-beyond-its-cap"),
    ],
)
def test_a_weight_makes_all_the_money_the_plan_s(held: dict, more) -> None:
    """1 000 € that can buy the ETF and 500 that cannot. 60 % and 40 % are of 1 500: the ETF 900, the cash 600. With limits
    alone nothing changes: the base is 1 000 and the 500 are only read by the limits."""
    deposits = {"salary": {"directa": "1000"}}
    weighted = pac._solution(more(pac._request(asset_entry(ETF, "0.6"), _other("0.4"), deposits=deposits, held=held)))
    limited = pac._solution(more(pac._request(asset_entry(ETF, "1"), _other(minimum=amount_limit("700")), deposits=deposits, held=held)))

    assert money_fraction(weighted.accounting.fixed_reference) == 1500
    assert pac._bought(weighted) == {ETF: 900}
    row = weighted.other_cash_row
    assert isinstance(row, OtherCashItemRow)
    assert _amounts(row, "before_value", "target_value", "final_value", "residual") == [1500, 600, 600, 0]
    assert [exact_fraction(value) for value in (row.before_weight, row.target_weight, row.final_weight)] == [1, Fraction(2, 5), Fraction(2, 5)]
    assert money_fraction(weighted.score.distance_per_wealth) == 0

    assert money_fraction(limited.accounting.fixed_reference) == 1000
    assert pac._bought(limited) == {ETF: 800}
    assert isinstance(limited.other_cash_row, OtherCashEntryRow)
    assert _amounts(limited.other_cash_row, "final_value", "minimum") == [700, 700]
    assert money_fraction(limited.uninvested_row.final_value) == 200


def test_a_cash_of_its_own_is_outside_it() -> None:
    """900 € for Directa and 100 for Fineco: ETF 80 %, Directa's euros 10 %, all the other cash 10 %."""
    solution = pac._solution(pac._request(asset_entry(ETF, "0.8"), cash_entry("directa", "EUR", weight="0.1"), _other("0.1"), deposits={"salary": {"directa": "900", "fineco": "100"}}))

    assert pac._bought(solution) == {ETF: 800}
    (own,) = solution.cash_rows
    assert [_amounts(row, "target_value", "final_value") for row in (own, solution.other_cash_row)] == [[100, 100], [100, 100]]


def test_a_maximum_reads_the_cash_of_every_broker() -> None:
    """At most 150 € in cash, 100 of them stuck on Fineco: the plan buys 950 of its 1 000."""
    solution = pac._solution(pac._request(asset_entry(ETF, "0.5"), _other("0.5", maximum=amount_limit("150")), deposits={"salary": {"directa": "1000"}}, held={("fineco", "EUR"): "100"}))

    assert pac._bought(solution) == {ETF: 950}
    assert _amounts(solution.other_cash_row, "final_value", "maximum") == [150, 150]


def test_a_cash_at_zero_with_limits_is_inside_it() -> None:
    """Directa keeps at least 300 € of the 1 000, all the cash should be 20 %: the 300 are its cash, 100 over the 200."""
    solution = pac._solution(pac._request(asset_entry(ETF, "0.8"), cash_entry("directa", "EUR", minimum=amount_limit("300")), _other("0.2"), deposits={"salary": {"directa": "1000"}}))

    assert pac._bought(solution) == {ETF: 700}
    (inside,) = solution.cash_rows
    assert isinstance(inside, PacCashEntryRow)
    assert _amounts(solution.other_cash_row, "target_value", "final_value", "residual") == [200, 300, 100]


# -- the checks before the calculation -----------------------------------------------------


@pytest.mark.parametrize(
    ("etf", "whole", "named"),
    [
        # 700 + 300 fit in the 1 000 €: the 200 of all the cash are inside those 300, never added to them.
        pytest.param("700", "200", [], id="covered-by-the-minimum-inside"),
        pytest.param("701", "200", [("asset", ETF), ("cash", "directa:EUR")], id="the-one-inside-is-the-larger"),
        pytest.param("600", "401", [("asset", ETF), ("other_cash", "other_cash")], id="its-own-is-the-larger"),
    ],
)
def test_of_the_minimums_inside_and_its_own_only_the_larger_counts(etf: str, whole: str, named: list[tuple[str, str]]) -> None:
    entries = (asset_entry(ETF, "0.9", minimum=amount_limit(etf)), cash_entry("directa", "EUR", minimum=amount_limit("300")), _other("0.1", minimum=amount_limit(whole)))
    result = pac._normalized(pac._request(*entries, deposits={"salary": {"directa": "1000"}}))

    assert _problems(result) == [("allocation.bounds_min_sum_exceeds_reference", *entity, "minimum") for entity in named]


@pytest.mark.parametrize(("minimum", "fits"), [("1500", True), ("1501", False)])
def test_the_money_with_no_road_covers_its_minimum_first(minimum: str, fits: bool) -> None:
    """Limits alone, base 1 000 €: 300 € stuck on Fineco and 200 of contribution with no route are already in it."""
    payload = _extra_deposit(pac._request(asset_entry(ETF, "1"), _other(minimum=amount_limit(minimum)), deposits={"salary": {"directa": "1000"}}, held={("fineco", "EUR"): "300"}), "200")

    assert _problems(pac._normalized(payload)) == ([] if fits else [("allocation.bounds_min_sum_exceeds_reference", "other_cash", "other_cash", "minimum")])


@pytest.mark.parametrize(("maximum", "fits"), [("500", True), ("499", False)])
def test_the_minimums_inside_cannot_pass_its_maximum(maximum: str, fits: bool) -> None:
    """300 € at least on Directa and 200 on Fineco. The weighted dollars are not inside, so their minimum is not counted."""
    entries = (
        asset_entry(ETF, "0.8"),
        cash_entry("directa", "EUR", minimum=amount_limit("300")),
        cash_entry("directa", "USD", weight="0.1", minimum=amount_limit("50")),
        cash_entry("fineco", "EUR", minimum=amount_limit("200")),
        _other("0.1", maximum=amount_limit(maximum)),
    )
    result = pac._normalized(pac._request(*entries, deposits={"salary": {"directa": "1000", "fineco": "300"}}, usd=True))

    code = "allocation.bound_min_above_max"
    assert _problems(result) == ([] if fits else [(code, "cash", "directa:EUR", "minimum"), (code, "cash", "fineco:EUR", "minimum"), (code, "other_cash", "other_cash", "maximum")])


def test_its_own_minimum_cannot_pass_its_maximum() -> None:
    result = pac._normalized(pac._request(asset_entry(ETF, "0.9"), _other("0.1", minimum=share_limit("0.3"), maximum=share_limit("0.2")), deposits={"salary": {"directa": "1000"}}))

    assert _problems(result) == [("allocation.bound_min_above_max", "other_cash", "other_cash", "minimum")]


OWN_AND_OTHER = (asset_entry(ETF, "0.8"), cash_entry("directa", "EUR", weight="0.1"), _other("0.1"))


@pytest.mark.parametrize(
    "ways",
    [
        pytest.param({"moves": {("directa", "fineco"): "100"}}, id="a-road-to-another-broker"),
        pytest.param({"held": {("directa", "EUR"): "1000", ("fineco", "EUR"): "1"}}, id="cash-on-another-broker"),
        pytest.param({"deposits": {"salary": {"directa": "1"}}}, id="a-contribution"),
    ],
)
def test_a_weight_no_money_can_take_is_refused_in_the_pac(ways: dict) -> None:
    """1 000 € on Directa, whose euros have a weight of their own, and nowhere else to be in cash. Any other place will do."""
    alone = {"deposits": {}, "held": {("directa", "EUR"): "1000"}}

    assert _problems(pac._normalized(pac._request(*OWN_AND_OTHER, **alone))) == [(UNREACHABLE, "other_cash", "other_cash", "weight")]
    assert _problems(pac._normalized(pac._request(*OWN_AND_OTHER, **(alone | ways)))) == []


def test_limits_alone_or_no_money_at_all_are_never_refused() -> None:
    held = {("directa", "EUR"): "1000"}
    limited = pac._request(asset_entry(ETF, "0.9"), cash_entry("directa", "EUR", weight="0.1"), _other(maximum=amount_limit("10")), deposits={}, held=held)

    assert _problems(pac._normalized(limited)) == []
    assert UNREACHABLE not in pac._codes(pac._request(*OWN_AND_OTHER, deposits={}, held={("directa", "EUR"): "0"}))


def _t4(*, own: str | None = None, other: dict | None = None, assets: tuple[str, str] = ("0.5", "0.5"), **fields) -> dict:
    """T4: A 5 000 €, B 4 800, 200 in cash on one Broker, 5 € an order; ``own`` is the weight of that cash."""
    payload = reb.t4(**fields)
    payload["target_weights"] = [asset_entry(asset_id, weight) for asset_id, weight in zip(("asset-a", "asset-b"), assets, strict=True)]
    payload["target_weights"] += ([] if own is None else [cash_entry(reb.BROKER, "EUR", weight=own)]) + ([] if other is None else [other])
    return payload


def _rebalanced(payload: dict):
    result = plan_rebalancing(REBALANCER_TOOL_INPUT_ADAPTER.validate_python(payload), solver_time_budget_seconds=10.0, seeds=(1, 2, 3))
    assert result.result_state in ("ready_incumbent", "ready_no_op"), [issue.code for issue in result.issues]
    return result


def test_a_weight_no_money_can_take_is_refused_in_the_rebalancer() -> None:
    """One Broker, one currency, and that cash has its own weight. A second currency there, or a contribution, would do."""
    payload = _t4(own="0.02", other=_other("0.02"), assets=("0.5", "0.46"))
    with_deposit = payload | {"contributions": [{"contribution_id": "salary", "label": "Salary", "amount": {"amount": "300", "currency": "EUR"}, "provenance_id": reb.PROVENANCE}]}

    assert _problems(normalize_rebalancer_plan(REBALANCER_TOOL_INPUT_ADAPTER.validate_python(payload))) == [(UNREACHABLE, "other_cash", "other_cash", "weight")]
    assert _problems(normalize_rebalancer_plan(REBALANCER_TOOL_INPUT_ADAPTER.validate_python(with_deposit))) == []


# -- the Rebalancer's result ---------------------------------------------------------------


def test_the_rebalancer_leaves_the_cash_that_is_its_target() -> None:
    """T4 with 2 % in cash, the 200 € there are: nothing to do, and no distance. Until now B bought 195."""
    result = _rebalanced(_t4(other=_other("0.02"), assets=("0.5", "0.48")))

    assert result.result_state == "ready_no_op"
    solution = result.primary_solution
    assert _amounts(solution.other_cash_row, "before_value", "target_value", "final_value", "residual") == [200, 200, 200, 0]
    assert money_fraction(solution.score.distance_per_wealth) == 0
    assert {exact_fraction(row.target_weight) for row in solution.exposure_rows if row.kind == "cash"} == {Fraction(1, 50)}


def test_the_largest_deviation_can_be_all_the_cash() -> None:
    """Before the plan A and B are 4 points over their 46 % and 44 %, the cash 8 under its 10 %."""
    score = _rebalanced(_t4(other=_other("0.1"), assets=("0.46", "0.44"))).primary_solution.score

    assert exact_fraction(score.largest_deviation_before) == Fraction(2, 25)
    assert score.largest_deviation_before_item.model_dump() == {"kind": "other_cash"}


def test_without_the_entry_the_result_has_no_row() -> None:
    assert _rebalanced(_t4()).primary_solution.other_cash_row is None


@pytest.mark.parametrize("weight", ["0", "0.02"])
def test_the_result_refuses_a_row_that_is_not_the_cash_left(weight: str) -> None:
    result = _rebalanced(_t4(other=_other(weight, maximum=amount_limit("5000")), assets=("0.5", "0.5" if weight == "0" else "0.48")))
    told = result.model_dump(mode="json")
    row = told["primary_solution"]["other_cash_row"]
    row["final_value"] = told["primary_solution"]["accounting"]["final_invested"]

    with pytest.raises(ValidationError):
        type(result).model_validate(told)


# -- the preview ---------------------------------------------------------------------------


def test_the_preview_puts_a_cash_at_zero_inside_it() -> None:
    """Where the request has the entry, with a weight or without, a cash at 0 % has no item of its own: the plan counts it there."""
    for other in (_other(), _other("0.02")):
        items = preview_rebalancing(REBALANCER_TOOL_INPUT_ADAPTER.validate_python(_t4(own="0", other=other) | {"operation": "preview"})).items
        assert [money_fraction(item.value) for item in items if item.kind == "other_cash"] == [200]
        assert [item for item in items if item.kind == "cash"] == []

    deposit = {"contributions": [{"contribution_id": "salary", "label": "Salary", "amount": {"amount": "300", "currency": "EUR"}, "provenance_id": reb.PROVENANCE}]}
    own = preview_rebalancing(REBALANCER_TOOL_INPUT_ADAPTER.validate_python(_t4(own="0.01", other=_other("0.01")) | {"operation": "preview"} | deposit)).items
    assert [(item.kind, money_fraction(item.value)) for item in own if item.kind != "asset"] == [("cash", 200), ("other_cash", 300)]


@pytest.mark.parametrize(("other", "total"), [(None, 1000), (_other(minimum=amount_limit("1")), 1000), (_other("0.1"), 1500)])
def test_the_pac_preview_counts_all_the_money_only_with_a_weight(other: dict | None, total: int) -> None:
    """The weights are still being typed (they make 110 % here): the total is right all the same."""
    payload = pac._request(asset_entry(ETF, "1"), *([] if other is None else [other]), deposits={"salary": {"directa": "1000"}}, held={("fineco", "EUR"): "500"})
    result = preview_pac_allocation(PAC_TOOL_INPUT_ADAPTER.validate_python(payload | {"operation": "preview"}))

    assert money_fraction(result.total) == total


# -- the distance --------------------------------------------------------------------------


def _entry(weight=R(0), *, minimum: int | None = None, maximum: int | None = None) -> ExactOtherCashEntry:
    limit = lambda amount: None if amount is None else ExactLimit(kind="amount", value=R(amount))  # noqa: E731
    return ExactOtherCashEntry(weight=weight, minimum=limit(minimum), maximum=limit(maximum))


def _with_other(scenario: ExactPlannerScenario, entry: ExactOtherCashEntry) -> ExactPlannerScenario:
    """``scenario`` with «all the cash», its weight taken from the first Asset's."""
    first, *others = scenario.target_weights
    return replace(scenario, other_cash=entry, target_weights=(replace(first, weight=first.weight - entry.weight), *others))


def _no_row(scenario: ExactPlannerScenario) -> ExactPlannerScenario:
    (asset,) = scenario.target_weights
    return replace(scenario, cash_entries=(), target_weights=(replace(asset, weight=cases.ONE),))


TENTH = R(1, 10)
SMALL_CASES = {
    "purchase": lambda: _with_other(walked.small_purchase(()), _entry(TENTH)),
    "purchase-more-cash-than-there-is": lambda: _with_other(walked.small_purchase(()), _entry(R(95, 100))),
    "purchase-one-row": lambda: _with_other(walked.small_purchase((walked.X,)), _entry(TENTH)),
    "purchase-one-row-much-other-cash": lambda: _with_other(walked.small_purchase((walked.X,)), _entry(R(7, 10))),
    "purchase-two-rows": lambda: _with_other(walked.small_purchase(), _entry(TENTH)),
    "sale": lambda: _with_other(walked.small_sale(()), _entry(R(1, 5))),
    "sale-one-row": lambda: _with_other(walked.small_sale((walked.X,)), _entry(R(1, 5))),
    "pac-no-row": lambda: _with_other(_no_row(walked.pac_two_routes(step=50, stuck=500)), _entry(R(1, 5))),
    "pac-stuck": lambda: _with_other(walked.pac_two_routes(step=50, stuck=500), _entry(R(1, 5))),
    # Dollars and euros under one limit: converting the dollars loses half of them, which is a way below the maximum. A limit in
    # several currencies is kept a hair inside, so each stands off the steps of 50 € the money moves in.
    "pac-two-currencies": lambda: _with_other(walked.small_pac_stuck(300, 100), _entry(R(2, 5))),
    "pac-two-currencies-at-most": lambda: _with_other(walked.small_pac_stuck(300, 100), _entry(R(2, 5), maximum=710)),
    "pac-two-currencies-at-least": lambda: _with_other(walked.small_pac_stuck(300, 100), _entry(R(2, 5), minimum=1240)),
    "pac-deposit-half-stuck": lambda: _with_other(walked.small_pac_deposit(), _entry(R(2, 5))),
    "sale-at-most": lambda: _with_other(walked.small_sale((walked.X,)), _entry(maximum=50)),
}
_WALKED: dict[str, list] = {}


def _plans(case: str) -> list:
    if case not in _WALKED:
        _WALKED[case] = walked._every_plan(SMALL_CASES[case]())
    return _WALKED[case]


@pytest.mark.parametrize("fidelity", walked.FIDELITIES)
@pytest.mark.parametrize("case", list(SMALL_CASES))
def test_the_solver_finds_the_best_of_every_plan(case: str, fidelity: ExactTargetFidelity) -> None:
    """No false «proven»: with no, one and two cash targets beside it, in both Tools."""
    view, evaluation, _plan = walked._solve(replace(SMALL_CASES[case](), target_fidelity=fidelity))
    values = walked._values(view, evaluation)
    found = (values["target_distance"], values["wealth_loss"]) if fidelity.kind == "target_first" else (values["plan_score"],)

    assert found == min(walked._score(plan, fidelity) for plan in _plans(case))


@pytest.mark.parametrize("case", ["purchase", "purchase-more-cash-than-there-is", "purchase-one-row-much-other-cash", "sale", "sale-one-row", "pac-stuck"])
def test_no_plan_comes_nearer_by_burning_money(case: str) -> None:
    """Among the plans that end with the same Assets, one with less money in some cash, more in none, is never nearer."""
    same_assets = defaultdict(list)
    for plan in _plans(case):
        same_assets[plan.assets].append(plan)
    poorer = [(rich, poor) for plans in same_assets.values() for rich, poor in product(plans, repeat=2) if rich.cash != poor.cash and all(poor.cash[cell] <= rich.cash[cell] for cell in rich.cash)]

    assert poorer, "PREMISE: some plan only loses money against another"
    assert [pair for pair in poorer if pair[1].distance < pair[0].distance] == []


@pytest.mark.parametrize("case", ["pac-no-row", "pac-stuck", "pac-two-currencies"])
def test_scip_reads_the_distance_of_the_replay_on_any_plan(case: str) -> None:
    """In the PAC, whose decisions are all the model's own: the Rebalancer's transfers are read from its cash rule."""
    walked._compare_with_the_replay(SMALL_CASES[case](), draws=15)


@pytest.mark.parametrize("case", ["pac-two-currencies-at-most", "pac-two-currencies-at-least"])
def test_the_limits_in_two_currencies_bite(case: str) -> None:
    """Premise: under the limit even the best plan is farther than without."""
    best = lambda name: min(walked._score(plan, walked.TARGET_FIRST) for plan in _plans(name))  # noqa: E731

    assert best(case) > best("pac-two-currencies")


def test_limits_alone_leave_the_distance_as_it_was() -> None:
    """The model gains the limit's row and nothing else."""
    without = walked._names(walked.small_sale())
    limited = walked._names(_with_other(walked.small_sale(), _entry(maximum=300)))

    assert limited - without == {"entry_limit_max:other_cash", "limit_zero"}
    assert without <= limited


def test_spending_everything_in_two_currencies_leaves_nothing() -> None:
    """At most 0 € in cash, euros and dollars, with a contribution to deposit. Each currency has its own row in whole cents: in
    one row at the rate a fraction of a cent passed SCIP's tolerance, and the replay refused the plan."""
    payload = reb.grid(3, 1, sells=True)
    payload["target_fidelity"] = {"kind": "target_first"}
    payload["contributions"] = [{"contribution_id": "salary", "label": "Salary", "amount": {"amount": "300.07", "currency": "EUR"}, "provenance_id": reb.PROVENANCE}]
    payload["target_weights"].append(_other(maximum=amount_limit("0")))
    result = _rebalanced(payload)

    assert [(row.source_debit.currency, row.destination_credit.currency) for row in result.primary_solution.conversions] == [("EUR", "USD")], "PREMISE: two currencies"
    assert money_fraction(result.primary_solution.other_cash_row.final_value) == 0


# -- the rounding --------------------------------------------------------------------------


def _two_of_b(maximum) -> tuple:
    """T4 with B at 9.995 € in whole units: two of them leave 175.01 € in cash, a cent of it from the rounding of B's debit."""
    base = cases.scenario(
        "other-cash-rounding",
        holdings={"asset:a": R(5000), "asset:b": R(480)},
        cash=R(200),
        weights={"asset:a": cases.HALF, "asset:b": cases.HALF},
        prices={"asset:b": R(1999, 200)},
        whole_units=frozenset({"asset:b"}),
    )
    scenario = replace(base, other_cash=ExactOtherCashEntry(weight=R(0), maximum=ExactLimit(kind="amount", value=maximum)))
    view = build_exact_policy_view(scenario)
    decisions = tuple(CandidateDecision(decision_id=access.decision_id, quanta=2 if access.decision_id == cases.buy_decision("asset:b") else 0) for access in view.decisions)
    return scenario, evaluate_exact_candidate(scenario, view, CandidateActionVector(view_id=view.view_id, candidate_id="two-of-b", decisions=decisions))


def test_a_maximum_missed_by_the_rounding_is_a_note_in_the_valuation_currency() -> None:
    (overshoot,) = cash_limit_overshoots(*_two_of_b(R(175)))

    assert (overshoot.broker_id, overshoot.currency, overshoot.side, overshoot.amount, overshoot.reserved_postings) == (None, "EUR", "maximum", R(1, 100), 1)


def test_spending_everything_carries_the_top_up_alone() -> None:
    """The consultant's case Y, its cash at most 0 €: the same plan and the same cent to add as with the limit on that cash."""
    payload = reb.y_top_up()
    payload["target_weights"][-1] = _other(maximum=amount_limit("0"))
    result = _rebalanced(payload)

    assert [(row.broker_id, row.amount) for row in result.primary_solution.rounding_top_ups] == [(reb.BROKER, "0.01")]
    assert [issue.code for issue in result.issues if issue.code == "allocation.cash_limit_exceeded_by_rounding"] == []
