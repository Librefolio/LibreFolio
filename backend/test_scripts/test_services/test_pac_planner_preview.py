"""B4 of project 67: the scenario preview of both Tools (contract §11, decisioni-REB §7.3, §11.2).

``preview_pac_allocation`` and ``preview_rebalancing`` (``services/pac_allocator/preview.py``) read the request of ``plan``
with the engine's normalizer and exact arithmetic, and return the numbers the screen shows before the calculation: the
total of the plan; for the Rebalancer today's value and weight of every target entry and the λ of the three fidelity
levels. No optimizer: the module never imports SCIP.

The table «maximum acceptable cost» and the «custom» fidelity are the page's since R1-F (b) of project 67 (developer
decision of 21/11/2026): their cases (B4 tests 3–6, 12 and the consultant's Q1) live in the Vitest of
``frontend/src/lib/features/tools/pac-allocator/planner/acceptableCost.ts``. Here the preview gives what the page counts
them on, and nothing it answers depends on the target fidelity.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from copy import deepcopy
from dataclasses import replace
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction

import pytest
from structlog.testing import capture_logs

from backend.app.schemas.pac_allocator.exact import exact_fraction
from backend.app.schemas.pac_allocator.preview import PAC_TOOL_INPUT_ADAPTER, PAC_TOOL_OUTPUT_ADAPTER, REBALANCER_TOOL_INPUT_ADAPTER, REBALANCER_TOOL_OUTPUT_ADAPTER
from backend.app.services.pac_allocator import preview as preview_module
from backend.app.services.pac_allocator.evaluation.evaluator import build_exact_policy_view
from backend.app.services.pac_allocator.evaluation.reachability import fx_decision_specs
from backend.app.services.pac_allocator.evaluation.scenario import build_scenario_index
from backend.app.services.pac_allocator.models import FIDELITY_LEVEL_WEIGHTS, ExactPlannerScenario, ExactTransferLane
from backend.app.services.pac_allocator.normalize import normalize_pac_plan, normalize_rebalancer_plan
from backend.app.services.pac_allocator.planner import plan_rebalancing
from backend.app.services.pac_allocator.preview import preview_pac_allocation, preview_rebalancing
from backend.app.services.tool_plugins.pac_allocator.plugin import PacAllocatorTool
from backend.app.services.tools.base import ToolExecutionContext, ToolExecutionError
from backend.test_scripts.test_schemas.test_pac_planner_schemas import _pac_request
from backend.test_scripts.test_services import _reb_small_requests as reb
from backend.test_scripts.test_services import test_pac_planner_evaluator as exact
from backend.test_scripts.test_services._pac_synthetic_requests import make


def _money(money) -> Fraction:
    return exact_fraction(money.value)


def _rebalancer_preview(payload: dict, **extra):
    request = REBALANCER_TOOL_INPUT_ADAPTER.validate_python({**payload, "operation": "preview", **extra})
    result = preview_rebalancing(request)
    # The real gate: every preview survives its service's output union, both ways.
    assert REBALANCER_TOOL_OUTPUT_ADAPTER.validate_json(REBALANCER_TOOL_OUTPUT_ADAPTER.dump_json(result), strict=True) == result
    # G5-2: the items cover F whole, «other cash» included (the screen's «Now» column sums to 100 %).
    if result.result_state == "preview_ready":
        assert sum((_money(item.value) for item in result.items), Fraction(0)) == _money(result.total)
    return result


def _twenty_thousand(**fields) -> dict:
    """A scenario worth F = 20 000 EUR: A 10 000, B 9 000, cash 1 000."""
    return reb.request("f-20000", holdings={"asset-a": "10000", "asset-b": "9000"}, cash="1000", weights={"asset-a": "0.5", "asset-b": "0.5"}, **fields)


def test_preview_gives_the_levels_lambda_and_no_table() -> None:
    """R1-F (b) of project 67 (was B4 test 3): F and the λ of the three levels as the plan's normalizer reads them (cost aware
    ¼, balanced 1, faithful 4), the page's columns; no table and no «custom» fidelity in the answer."""
    result = _rebalancer_preview(_twenty_thousand())
    assert result.result_state == "preview_ready" and _money(result.total) == 20_000
    weights = result.fidelity_level_weights
    assert (exact_fraction(weights.cost_aware), exact_fraction(weights.balanced), exact_fraction(weights.faithful)) == (Fraction(1, 4), 1, 4)
    assert {level: exact_fraction(getattr(weights, level)) for level in FIDELITY_LEVEL_WEIGHTS} == {level: Fraction(weight.numerator, weight.denominator) for level, weight in FIDELITY_LEVEL_WEIGHTS.items()}
    assert not hasattr(result, "table") and not hasattr(result, "custom")


@pytest.mark.parametrize(
    "fidelity",
    [
        pytest.param({"kind": "level", "level": "cost_aware"}, id="cost-aware"),
        pytest.param({"kind": "level", "level": "faithful"}, id="faithful"),
        pytest.param({"kind": "target_first"}, id="target-first"),
        pytest.param({"kind": "custom", "lambda": "0.6"}, id="custom"),
        pytest.param({"kind": "custom", "lambda": "1234570000"}, id="custom-large"),
    ],
)
def test_preview_numbers_do_not_depend_on_the_fidelity(fidelity: dict) -> None:
    """R1-F (b) of project 67: the page keys the preview without the target fidelity (a level chosen or a figure typed asks
    nothing) and sends «Balanced». That is right only if no field of the answer depends on the fidelity: every field is the
    same as with «Balanced», but the request's own fingerprint."""
    balanced = _rebalancer_preview(_twenty_thousand()).model_dump(mode="json")
    other = _rebalancer_preview(_twenty_thousand(fidelity=fidelity)).model_dump(mode="json")
    assert balanced["snapshot"].pop("request_fingerprint") != other["snapshot"].pop("request_fingerprint")
    assert other == balanced


def test_preview_current_values_and_weights_per_item() -> None:
    """B4 test 7: T4 with a cash entry — A 5 000, B 4 800, cash 200 on F = 10 000: weights 1/2, 12/25, 1/50."""
    payload = reb.t4()
    payload["target_weights"] = [
        {"kind": "asset", "asset_id": "asset-a", "weight": "0.5", "minimum": None, "maximum": None},
        {"kind": "asset", "asset_id": "asset-b", "weight": "0.48", "minimum": None, "maximum": None},
        {"kind": "cash", "broker_id": reb.BROKER, "currency": "EUR", "weight": "0.02", "minimum": None, "maximum": None},
    ]
    result = _rebalancer_preview(payload)
    by_entry = {(item.kind, getattr(item, "asset_id", None) or f"{item.broker_id}:{item.currency}"): (_money(item.value), exact_fraction(item.weight)) for item in result.items if item.kind != "other_cash"}
    assert by_entry == {
        ("asset", "asset-a"): (5_000, Fraction(1, 2)),
        ("asset", "asset-b"): (4_800, Fraction(12, 25)),
        ("cash", f"{reb.BROKER}:EUR"): (200, Fraction(1, 50)),
    }


def test_preview_other_cash_is_an_item_of_its_own() -> None:
    """G5-2 of project 67: «Altra cassa», the cash outside the cash entries, has its value and weight today, from the engine
    (the frontend may not subtract, N1). T4 (A 5 000, B 4 800, cash 200): without a cash entry the 200 are other cash, 1/50
    of F; with the entry on that cell there is none left, 0."""
    payload = reb.t4()
    payload["target_weights"] = [
        {"kind": "asset", "asset_id": "asset-a", "weight": "0.5", "minimum": None, "maximum": None},
        {"kind": "asset", "asset_id": "asset-b", "weight": "0.5", "minimum": None, "maximum": None},
    ]
    other = [item for item in _rebalancer_preview(payload).items if item.kind == "other_cash"]
    assert [(_money(item.value), exact_fraction(item.weight)) for item in other] == [(200, Fraction(1, 50))]

    payload["target_weights"] = [*payload["target_weights"][:1], {**payload["target_weights"][1], "weight": "0.48"}, {"kind": "cash", "broker_id": reb.BROKER, "currency": "EUR", "weight": "0.02", "minimum": None, "maximum": None}]
    other = [item for item in _rebalancer_preview(payload).items if item.kind == "other_cash"]
    assert [(_money(item.value), exact_fraction(item.weight)) for item in other] == [(0, 0)]


def test_preview_other_cash_counts_the_contributions_and_every_cash_entry_has_its_now() -> None:
    """G5-2: a contribution is money of F without a target of its own, so it is «other cash» too. T4 plus 300 of
    contribution: F = 10 300; without a cash entry other cash is 500. A cash entry still at 0 % (no weight, no limit: the
    engine leaves it out of the scenario) shows its 200 today all the same, and other cash keeps the 300."""
    payload = reb.t4()
    payload["contributions"] = [{"contribution_id": "salary", "label": "Salary", "amount": {"amount": "300", "currency": "EUR"}, "provenance_id": reb.PROVENANCE}]
    result = _rebalancer_preview(payload)
    assert _money(result.total) == 10_300
    assert [_money(item.value) for item in result.items if item.kind == "other_cash"] == [500]

    payload["target_weights"] = [*payload["target_weights"], {"kind": "cash", "broker_id": reb.BROKER, "currency": "EUR", "weight": "0", "minimum": None, "maximum": None}]
    items = _rebalancer_preview(payload).items
    assert [(item.broker_id, _money(item.value)) for item in items if item.kind == "cash"] == [(reb.BROKER, 200)]
    assert [_money(item.value) for item in items if item.kind == "other_cash"] == [300]


def test_preview_counts_a_positions_only_broker_in_f_and_today() -> None:
    """Q-F3a-5b of project 67: a position at a Broker outside the scenario counts in F and in «Now». T4 (A 5 000, B 4 800,
    cash 200) plus 1 000 of A at a positions-only Broker: F = 11 000, A today 6 000."""
    result = _rebalancer_preview(reb.with_positions_only_broker(reb.t4()))

    assert result.result_state == "preview_ready" and _money(result.total) == 11_000
    by_asset = {item.asset_id: _money(item.value) for item in result.items if item.kind == "asset"}
    assert by_asset == {"asset-a": 6_000, "asset-b": 4_800}


def test_pac_preview_total_is_the_cash_to_invest() -> None:
    """B4 test 8: the PAC's total is the cash it invests (the min fixture's 5 EUR, its R). Since SLIP-C of project 67 the PAC
    has the Rebalancer's fidelity, so its preview gives the λ of the three levels too: the Strategy step's table reads them."""
    request = PAC_TOOL_INPUT_ADAPTER.validate_python({**_pac_request(), "operation": "preview"})
    result = preview_pac_allocation(request)
    assert PAC_TOOL_OUTPUT_ADAPTER.validate_json(PAC_TOOL_OUTPUT_ADAPTER.dump_json(result), strict=True) == result
    assert (result.result_state, _money(result.total)) == ("preview_ready", 5)
    weights = result.fidelity_level_weights
    assert {level: exact_fraction(getattr(weights, level)) for level in FIDELITY_LEVEL_WEIGHTS} == {level: Fraction(weight.numerator, weight.denominator) for level, weight in FIDELITY_LEVEL_WEIGHTS.items()}
    assert not hasattr(result, "items")


def test_preview_counts_targets_that_do_not_sum_to_one_and_the_plan_still_refuses_them() -> None:
    """F3a step 8 of project 67: the preview counts while the user is still typing the targets (the plan's «even incomplete»).
    F, today's items and the levels' λ do not depend on the weights: with A and B at 30 % each (total 60 %) T4 still previews
    F = 10 000 (the screen shows the control total itself: the ready preview carries no error); the plan refuses the same
    request as before, with `allocation.target_total_not_one`."""
    payload = reb.t4()
    for entry in payload["target_weights"]:
        entry["weight"] = "0.3"
    # A cash entry with a weight only (no limit) is still an entry of the counted scenario.
    payload["target_weights"].append({"kind": "cash", "broker_id": reb.BROKER, "currency": "EUR", "weight": "0.1", "minimum": None, "maximum": None})

    result = _rebalancer_preview(payload)

    assert result.result_state == "preview_ready" and _money(result.total) == 10_000
    assert {item.asset_id: _money(item.value) for item in result.items if item.kind == "asset"} == {"asset-a": 5_000, "asset-b": 4_800}
    assert [(item.broker_id, _money(item.value)) for item in result.items if item.kind == "cash"] == [(reb.BROKER, 200)]
    assert result.issues == []
    plan = plan_rebalancing(REBALANCER_TOOL_INPUT_ADAPTER.validate_python(payload))
    assert (plan.availability, [issue.code for issue in plan.issues]) == ("invalid", ["allocation.target_total_not_one"])


def test_preview_numbers_do_not_depend_on_the_weights() -> None:
    """What the preview answers reads no weight: the same scenario with complete weights and with 30 % + 30 % gives the same
    total, items, levels' λ and limit problems (the counted scenario's neutral weights never show)."""
    complete = reb.t4()
    complete["target_weights"][0]["maximum"] = {"kind": "amount", "amount": {"amount": "100", "currency": "EUR"}}
    incomplete = reb.t4()
    incomplete["target_weights"][0]["maximum"] = {"kind": "amount", "amount": {"amount": "100", "currency": "EUR"}}
    for entry in incomplete["target_weights"]:
        entry["weight"] = "0.3"

    left, right = _rebalancer_preview(complete), _rebalancer_preview(incomplete)

    assert (left.total, left.items, left.fidelity_level_weights, [issue.code for issue in left.limit_problems]) == (right.total, right.items, right.fidelity_level_weights, [issue.code for issue in right.limit_problems])
    assert [issue.code for issue in left.limit_problems] == ["allocation.bound_max_below_current"]


def test_plan_refusal_of_incomplete_targets_is_unchanged() -> None:
    """The counted scenario is the preview's only: ``plan`` answers incomplete targets exactly as before, with the target
    total's issue alone (no limit cross check is run for it)."""
    payload = reb.t4()
    payload["target_weights"][0]["maximum"] = {"kind": "amount", "amount": {"amount": "100", "currency": "EUR"}}
    for entry in payload["target_weights"]:
        entry["weight"] = "0.3"

    plan = plan_rebalancing(REBALANCER_TOOL_INPUT_ADAPTER.validate_python(payload))

    assert (plan.availability, [issue.code for issue in plan.issues]) == ("invalid", ["allocation.target_total_not_one"])


def test_pac_preview_counts_targets_that_do_not_sum_to_one() -> None:
    """The same for the PAC: its total is the cash it invests, whatever the weights say so far."""
    payload = _pac_request()
    for entry in payload["target_weights"]:
        entry["weight"] = "0.1"
    request = PAC_TOOL_INPUT_ADAPTER.validate_python({**payload, "operation": "preview"})

    result = preview_pac_allocation(request)

    assert (result.result_state, _money(result.total)) == ("preview_ready", 5)
    assert result.issues == []


def _without_a_price(payload: dict) -> dict:
    payload["assets"][0]["quote"] = None
    return payload


@pytest.mark.parametrize("product", ["pac", "rebalancer"])
def test_preview_without_a_price_answers_needs_input(product: str) -> None:
    """B4 test 9: a missing price answers ``needs_input`` with the code of ``plan``, and no number."""
    if product == "pac":
        result = preview_pac_allocation(PAC_TOOL_INPUT_ADAPTER.validate_python({**_without_a_price(_pac_request()), "operation": "preview"}))
        assert PAC_TOOL_OUTPUT_ADAPTER.validate_python(result.model_dump(mode="python")) == result
    else:
        result = _rebalancer_preview(_without_a_price(reb.t4()))
    assert (result.result_state, result.availability) == ("preview_needs_input", "needs_input")
    assert "allocation.price_missing" in {issue.code for issue in result.issues}
    assert not hasattr(result, "total")


def test_the_rebalancer_preview_counts_with_no_money_at_all() -> None:
    """PN-SENZA-CASSA of release 1.5: a step does not stop on a choice made later. The Rebalancer opens on «Invest only» and
    its strategy step comes after the targets, so with no cash and no contribution its preview counts as it does with a cash
    row of 0 EUR. The plan still asks for money, and so does the PAC's preview, which always invests some."""
    without = _rebalancer_preview(reb.t1(cash=None))
    at_zero = _rebalancer_preview(reb.t1(cash="0"))

    assert without.result_state == "preview_ready" and without.issues == []
    assert (without.total, without.items, without.positions) == (at_zero.total, at_zero.items, at_zero.positions)

    plan = plan_rebalancing(REBALANCER_TOOL_INPUT_ADAPTER.validate_python(reb.t1(cash=None)))
    assert (plan.result_state, [issue.code for issue in plan.issues]) == ("needs_input", ["allocation.no_selected_funding"])

    pac = preview_pac_allocation(PAC_TOOL_INPUT_ADAPTER.validate_python({**_pac_request(), "existing_cash": [], "operation": "preview"}))
    assert pac.result_state == "preview_needs_input"
    assert "allocation.no_selected_funding" in {issue.code for issue in pac.issues}


def test_the_rebalancer_preview_checks_the_limits_with_no_money_at_all() -> None:
    """PN-SENZA-CASSA: with no money the limits are checked too: a maximum under today's value is named on the Targets step,
    before the user reaches the strategy that can respect it."""
    result = _rebalancer_preview(_with_limits(reb.t1(cash=None), maximum="4000"))

    assert result.result_state == "preview_ready"
    assert [(problem.code, problem.path.entity_id) for problem in result.limit_problems] == [("allocation.bound_max_below_current", "asset-a")]


def test_preview_with_zero_total_has_no_total() -> None:
    """B4 test 10: a portfolio worth nothing has no total to scale the page's table on: no total, and the answer says why
    with its code."""
    payload = reb.t4()
    payload["existing_cash"] = []
    for holding in payload["holdings"]:
        holding["planning_quantity"] = "0"
    result = _rebalancer_preview(payload)
    assert result.result_state == "preview_needs_input"
    assert "portfolio_rebalancer.nonpositive_current_portfolio" in {issue.code for issue in result.issues}
    assert not hasattr(result, "total") and not hasattr(result, "fidelity_level_weights")


_NO_SCIP_PROBE = """
import sys
from backend.app.schemas.pac_allocator.preview import REBALANCER_TOOL_INPUT_ADAPTER
from backend.app.services.pac_allocator.preview import preview_rebalancing
request = REBALANCER_TOOL_INPUT_ADAPTER.validate_json(sys.stdin.read())
result = preview_rebalancing(request)
assert result.result_state == "preview_ready", result
assert "pyscipopt" not in sys.modules, "the preview imported SCIP"
assert "backend.app.services.pac_allocator.solver" not in sys.modules, "the preview imported the solver"
print("PREVIEW-WITHOUT-SCIP-OK")
"""


def test_preview_never_imports_or_calls_scip() -> None:
    """B4 test 11 (model: the SCIP isolation test of the planner): in a fresh interpreter the preview of T4 runs to
    ``ready`` with neither ``pyscipopt`` nor the solver module ever imported."""
    payload = json.dumps({**reb.t4(), "operation": "preview"})
    completed = subprocess.run([sys.executable, "-c", _NO_SCIP_PROBE], input=payload, capture_output=True, text=True, timeout=120, check=False)
    assert completed.returncode == 0, completed.stderr[-2_000:]
    assert "PREVIEW-WITHOUT-SCIP-OK" in completed.stdout


def test_preview_with_a_total_that_does_not_terminate() -> None:
    """A USD Asset at 1.085 USD a EUR makes ``F`` a ratio with no decimal form: the preview is still ready, survives the
    output union both ways, and gives ``F`` as that exact ratio (the page's table reads its numerator and denominator; its
    half of this case is in the Vitest of ``acceptableCost.ts``)."""
    payload = reb.request("f-usd", holdings={"asset-a": "5000", "asset-b": "40"}, cash="300", weights={"asset-a": "0.5", "asset-b": "0.5"}, prices={"asset-b": "100"})
    payload["assets"][1]["quote"]["currency"] = "USD"
    payload["fx_rates"] = {"EUR/USD": "1.085"}
    payload["brokers"][0]["capabilities"].append({"kind": "monetary_amount", "capability_id": "cap-usd-amount", "order_amount_step": {"amount": "1", "currency": "USD"}})
    payload["brokers"][0]["fee_schedules"].append({"fee_schedule_id": "fee-cap-usd-amount", "capability_id": "cap-usd-amount", "side": "buy", "fixed_fee": {"amount": "5", "currency": "USD"}, "rate": "0"})
    route = next(route for route in payload["order_routes"] if route["asset_id"] == "asset-b")
    route.update(capability_id="cap-usd-amount", fee_schedule_id="fee-cap-usd-amount")
    result = _rebalancer_preview(payload)
    total = _money(result.total)
    assert result.result_state == "preview_ready" and total == 5_300 + Fraction(4_000_000, 1_085)
    # 1 085 = 5 · 7 · 31: the 7 and the 31 stay in the denominator, so no decimal holds F.
    assert total.denominator % 217 == 0


def test_preview_result_fits_its_byte_cap_on_a_large_request() -> None:
    """The preview answers one row per target entry, smaller than the entry in the request: on 120 Assets and 10 cash entries,
    with ratio weights, the result is smaller than the request, so the result cap, larger than the parameter cap, holds any
    preview a request can ask for."""
    weights = {f"asset-{index:03d}": "0.0075" for index in range(120)}
    payload = reb.request("large", holdings={asset: str(37 + index) for index, asset in enumerate(weights)}, cash="1234.57", weights=weights)
    payload["target_weights"] += [{"kind": "cash", "broker_id": reb.BROKER, "currency": currency, "weight": "0.01", "minimum": None, "maximum": None} for currency in ("EUR", "USD", "CHF", "GBP", "JPY", "SEK", "NOK", "DKK", "PLN", "CZK")]
    payload["fx_rates"] = dict.fromkeys(("EUR/USD", "CHF/EUR", "EUR/GBP", "EUR/JPY", "EUR/SEK", "EUR/NOK", "DKK/EUR", "EUR/PLN", "CZK/EUR"), "1.1")
    result = _rebalancer_preview(payload)
    assert result.result_state == "preview_ready", [issue.code for issue in result.issues]
    size = len(REBALANCER_TOOL_OUTPUT_ADAPTER.dump_json(result))
    assert size < len(json.dumps({**payload, "operation": "preview"})), size


# --------------------------------------------------------------------------
# The consultant's answer to the B4 checkpoint: Q2 (limit problems). Q1, the custom λ, is the page's since R1-F (b).
# --------------------------------------------------------------------------


def _with_limits(payload: dict, *, minimum: str | None = None, maximum: str | None = None) -> dict:
    entry = next(entry for entry in payload["target_weights"] if entry.get("asset_id") == "asset-a")
    if minimum is not None:
        entry["minimum"] = {"kind": "amount", "amount": {"amount": minimum, "currency": "EUR"}}
    if maximum is not None:
        entry["maximum"] = {"kind": "amount", "amount": {"amount": maximum, "currency": "EUR"}}
    return payload


LIMIT_PROBLEM_CASES = (
    pytest.param({"minimum": "6000", "maximum": "5500"}, "allocation.bound_min_above_max", id="min-above-max"),
    pytest.param({"minimum": "20000"}, "allocation.bounds_min_sum_exceeds_reference", id="min-over-the-total"),
    pytest.param({"maximum": "4000"}, "allocation.bound_max_below_current", id="max-below-current"),
)


@pytest.mark.parametrize(("limits", "code"), LIMIT_PROBLEM_CASES)
def test_preview_keeps_its_numbers_with_limit_problems(limits: dict, code: str) -> None:
    """Q2: the three cross checks of the limits keep the preview ready, with the total and today's items, and name the
    problem in ``limit_problems`` (same code, same entry); the plan still answers ``invalid``."""
    result = _rebalancer_preview(_with_limits(reb.t4(), **limits))
    assert result.result_state == "preview_ready"
    assert _money(result.total) == 10_000 and result.items
    assert {(problem.code, problem.path.entity_id) for problem in result.limit_problems} >= {(code, "asset-a")}
    assert not [issue for issue in result.issues if issue.severity == "error"]

    plan = plan_rebalancing(REBALANCER_TOOL_INPUT_ADAPTER.validate_python(_with_limits(reb.t4(), **limits)))
    assert plan.result_state == "invalid" and code in {issue.code for issue in plan.issues}


def test_a_limit_of_the_wrong_shape_still_makes_the_preview_invalid() -> None:
    """Q2: a single limit of the wrong shape (here a share over 100 %) stays ``preview_invalid``."""
    payload = reb.t4()
    payload["target_weights"][0]["maximum"] = {"kind": "share", "share": "1.5"}
    result = _rebalancer_preview(payload)
    assert result.result_state == "preview_invalid"
    assert "allocation.target_weight_out_of_range" in {issue.code for issue in result.issues}


def _sum_figures(issues) -> set[tuple]:
    """The money params of every ``bounds_min_sum_exceeds_reference`` issue, as (name, amount, currency) per issue."""
    return {tuple(sorted((param.name, param.value.amount, param.value.currency) for param in issue.params)) for issue in issues if issue.code == "allocation.bounds_min_sum_exceeds_reference"}


def test_the_sum_of_the_minimums_carries_its_two_figures() -> None:
    """TL-4 of project 67: the problem says the sum it counted and the base it used, in the valuation currency. The base reads
    the same as the preview's ``total`` (the Rebalancer's ``F``), and the plan's refusal carries the same figures."""
    payload = _with_limits(reb.t4(), minimum="20000")
    result = _rebalancer_preview(payload)
    assert result.result_state == "preview_ready"
    assert result.total.value.kind == "finite_decimal"
    assert _sum_figures(result.limit_problems) == {(("minimums", "20000", "EUR"), ("reference", result.total.value.value, "EUR"))}

    plan = plan_rebalancing(REBALANCER_TOOL_INPUT_ADAPTER.validate_python(_with_limits(reb.t4(), minimum="20000")))
    assert _sum_figures(plan.issues) == _sum_figures(result.limit_problems)


def test_pac_preview_keeps_its_total_with_a_limit_problem() -> None:
    """Q2 for the PAC: a minimum over the cash it invests keeps the total and names the problem."""
    payload = {**_pac_request(), "operation": "preview"}
    payload["target_weights"][0]["minimum"] = {"kind": "amount", "amount": {"amount": "50", "currency": "EUR"}}
    result = preview_pac_allocation(PAC_TOOL_INPUT_ADAPTER.validate_python(payload))
    assert PAC_TOOL_OUTPUT_ADAPTER.validate_python(result.model_dump(mode="python")) == result
    assert result.result_state == "preview_ready" and _money(result.total) == 5
    assert "allocation.bounds_min_sum_exceeds_reference" in {problem.code for problem in result.limit_problems}
    # TL-4 of project 67: the base in the sentence is the PAC's own total, the cash the plan can invest.
    assert _sum_figures(result.limit_problems) == {(("minimums", "50", "EUR"), ("reference", result.total.value.value, "EUR"))}


# --------------------------------------------------------------------------
# PN-PL (release 1.5): the unrealized gain of every position, row by row, whatever the rest of the draft says
# --------------------------------------------------------------------------


def _in_dollars(payload: dict, asset_id: str, rate: str = "1.085") -> dict:
    """``asset_id`` quoted in USD, bought in USD, at ``rate`` USD a EUR."""
    next(asset for asset in payload["assets"] if asset["asset_id"] == asset_id)["quote"]["currency"] = "USD"
    payload["fx_rates"] = {"EUR/USD": rate}
    (broker,) = payload["brokers"]
    if not any(item["capability_id"] == "cap-usd-amount" for item in broker["capabilities"]):
        broker["capabilities"].append({"kind": "monetary_amount", "capability_id": "cap-usd-amount", "order_amount_step": {"amount": "1", "currency": "USD"}})
    next(route for route in payload["order_routes"] if route["asset_id"] == asset_id).update(capability_id="cap-usd-amount", fee_schedule_id=None)
    return payload


def _with_costs(payload: dict, **costs: str) -> dict:
    """The average cost of the holdings of the named Assets («asset_a» is ``asset-a``), in EUR."""
    rows = [{"holding_id": f"holding-{name.replace('_', '-')}", "average_unit_cost": {"amount": cost, "currency": "EUR"}, "provenance_id": reb.PROVENANCE} for name, cost in costs.items()]
    payload["tax"] = {**payload.get("tax", {}), "cost_bases": rows}
    return payload


def _apple(*, quantity: str = "20", price: str = "316.16", rate: str = "1.085", cost: str = "220") -> dict:
    """The plan's example (§9.6): 20 AAPL at 316.16 USD, 1 EUR = 1.0850 USD, average cost 220.00 EUR."""
    payload = reb.request("aapl", holdings={"aapl": "20"}, cash="300", weights={"aapl": "1"}, prices={"aapl": price})
    payload["holdings"][0]["planning_quantity"] = quantity
    return _with_costs(_in_dollars(payload, "aapl", rate), aapl=cost)


def _gains(result) -> dict[str, Fraction | str]:
    """Each position's gain as an exact fraction, or the reason it has none."""
    rows = {}
    for row in result.positions:
        gain = row.unrealized_gain
        if gain.kind == "available":
            assert gain.value.currency == "EUR"
        rows[row.holding_id] = _money(gain.value) if gain.kind == "available" else gain.reason
    assert len(rows) == len(result.positions)
    return rows


def test_the_unrealized_gain_of_the_plan_s_example() -> None:
    """20 × 316.16 USD ÷ 1.0850 − 20 × 220.00 EUR = +1,427.83 EUR: exact on the wire, those cents once rounded."""
    result = _rebalancer_preview(_apple())

    assert result.result_state == "preview_ready"
    assert _gains(result) == {"holding-aapl": Fraction("6323.20") / Fraction("1.0850") - 4_400}
    shown = result.positions[0].unrealized_gain.value.value.display_decimal
    assert Decimal(shown).quantize(Decimal("0.01"), ROUND_HALF_UP) == Decimal("1427.83")


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        pytest.param({"quantity": "10"}, 10 * (Fraction("316.16") / Fraction("1.085") - 220), id="quantity"),
        pytest.param({"price": "200"}, 20 * (200 / Fraction("1.085") - 220), id="price-a-loss"),
        pytest.param({"cost": "0"}, 20 * Fraction("316.16") / Fraction("1.085"), id="cost-of-a-free-reward"),
        pytest.param({"rate": "1.25"}, 20 * (Fraction("316.16") / Fraction("1.25") - 220), id="rate"),
        pytest.param({"quantity": "0"}, Fraction(0), id="nothing-held"),
    ],
)
def test_the_gain_follows_the_draft(change: dict, expected: Fraction) -> None:
    """Each figure the user can change in the draft moves the gain."""
    assert _gains(_rebalancer_preview(_apple(**change))) == {"holding-aapl": expected}


def test_the_gain_reads_the_quote_s_base_and_the_edited_quantity() -> None:
    """A bond at 98.50 per 100 of nominal, average cost 0.95 per unit: 5,000 of nominal gain 175 EUR. The quantity is the
    editable one, not the custody's."""
    payload = _with_costs(reb.request("bond", holdings={"bond": "9999"}, cash="300", weights={"bond": "1"}, prices={"bond": "98.50"}), bond="0.95")
    payload["assets"][0]["quote"]["quote_base_quantity"] = "100"
    payload["holdings"][0]["planning_quantity"] = "5000"
    assert _gains(_rebalancer_preview(payload)) == {"holding-bond": 175}


def test_the_gains_stand_on_the_values_the_plan_counts() -> None:
    """One reading of quantity, price and rate: on a ready preview each Asset's gains plus its costs are its value today, the
    one the engine's replay gives, a position at a positions-only Broker included."""
    payload = _in_dollars(reb.t4(), "asset-b")
    payload = _with_costs(reb.with_positions_only_broker(payload), asset_a="0.7", asset_b="1.2")
    outside = next(row["holding_id"] for row in payload["holdings"] if row["broker_id"] != reb.BROKER)
    # Custody, share and the edited quantity all differ: both readings take the edited one.
    payload["holdings"][0].update(custody_quantity="9000", economic_share="0.5", planning_quantity="4321.5")
    payload["tax"]["cost_bases"].append({"holding_id": outside, "average_unit_cost": {"amount": "0.4", "currency": "EUR"}, "provenance_id": reb.PROVENANCE})
    result = _rebalancer_preview(payload)

    assert result.result_state == "preview_ready"
    cost_of = {row["holding_id"]: Fraction(row["average_unit_cost"]["amount"]) for row in payload["tax"]["cost_bases"]}
    gains = _gains(result)
    assert len(gains) == 3
    values: dict[str, Fraction] = {}
    for holding in payload["holdings"]:
        values[holding["asset_id"]] = values.get(holding["asset_id"], Fraction(0)) + gains[holding["holding_id"]] + Fraction(holding["planning_quantity"]) * cost_of[holding["holding_id"]]
    assert values == {item.asset_id: _money(item.value) for item in result.items if item.kind == "asset"}


def _three_positions() -> dict:
    """A 5,000 at a cost of 0.80, B 4,800 at 1.10, C 100 at 0.50; one EUR a unit."""
    payload = reb.request("three", holdings={"asset-a": "5000", "asset-b": "4800", "asset-c": "100"}, cash="200", weights={"asset-a": "0.5", "asset-b": "0.3", "asset-c": "0.2"})
    return _with_costs(payload, asset_a="0.80", asset_b="1.10", asset_c="0.50")


def _asset_b(payload: dict) -> dict:
    return next(asset for asset in payload["assets"] if asset["asset_id"] == "asset-b")


def _holding_b(payload: dict) -> dict:
    return next(row for row in payload["holdings"] if row["holding_id"] == "holding-asset-b")


def _cost_b(payload: dict) -> dict:
    return next(row for row in payload["tax"]["cost_bases"] if row["holding_id"] == "holding-asset-b")


def _in_dollars_without_a_rate(payload: dict) -> None:
    _in_dollars(payload, "asset-b")["fx_rates"] = {}


BROKEN_ROWS = (
    pytest.param(lambda p: _asset_b(p).update(quote=None), "allocation.price_missing", "preview_needs_input", id="no-price"),
    pytest.param(lambda p: p["tax"]["cost_bases"].remove(_cost_b(p)), "allocation.wac_missing", "preview_ready", id="no-cost"),
    pytest.param(_in_dollars_without_a_rate, "allocation.fx_rate_missing", "preview_needs_input", id="no-rate"),
    pytest.param(lambda p: _in_dollars(p, "asset-b", "0"), "allocation.fx_rate_missing", "preview_invalid", id="a-rate-of-zero"),
    pytest.param(lambda p: _asset_b(p)["quote"].update(amount="0"), "allocation.nonpositive_price", "preview_invalid", id="a-price-of-zero"),
    pytest.param(lambda p: _asset_b(p)["quote"].update(quote_base_quantity="0"), "allocation.invalid_quote_basis", "preview_invalid", id="a-quote-base-of-zero"),
    pytest.param(lambda p: _holding_b(p).update(planning_quantity="-1"), "allocation.planning_quantity_negative", "preview_invalid", id="a-negative-quantity"),
    pytest.param(lambda p: _holding_b(p).update(asset_id="asset-gone"), "allocation.reference_not_found", "preview_invalid", id="an-unknown-asset"),
    pytest.param(lambda p: _cost_b(p)["average_unit_cost"].update(amount="-1"), "portfolio_rebalancer.cost_basis_negative", "preview_ready", id="a-negative-cost"),
    pytest.param(lambda p: _cost_b(p)["average_unit_cost"].update(currency="USD"), "allocation.currency_mismatch", "preview_ready", id="a-cost-in-another-currency"),
    pytest.param(lambda p: p["tax"]["cost_bases"].append({**_cost_b(p), "average_unit_cost": {"amount": "9", "currency": "EUR"}}), "allocation.duplicate_id", "preview_ready", id="two-costs"),
    pytest.param(lambda p: p["assets"].append(deepcopy(_asset_b(p))), "allocation.duplicate_id", "preview_invalid", id="two-assets-with-one-id"),
)


@pytest.mark.parametrize(("break_it", "reason", "state"), BROKEN_ROWS)
def test_a_row_that_cannot_be_counted_says_why_and_leaves_the_others(break_it, reason: str, state: str) -> None:
    """One position without its figure, with the planner's own code for the reason; the other two keep theirs, whether the
    preview as a whole counts or not."""
    payload = _three_positions()
    break_it(payload)

    result = _rebalancer_preview(payload)

    assert result.result_state == state
    assert _gains(result) == {"holding-asset-a": 1_000, "holding-asset-b": reason, "holding-asset-c": 50}


def test_a_row_names_what_the_user_can_fix_first() -> None:
    """Price, then average cost (both in the Assets step), then the rate (the FX step)."""
    payload = _three_positions()
    _in_dollars_without_a_rate(payload)
    payload["tax"]["cost_bases"].remove(_cost_b(payload))
    quote = _asset_b(payload)["quote"]
    _asset_b(payload)["quote"] = None
    assert _gains(_rebalancer_preview(payload))["holding-asset-b"] == "allocation.price_missing"
    _asset_b(payload)["quote"] = quote
    assert _gains(_rebalancer_preview(payload))["holding-asset-b"] == "allocation.wac_missing"


def test_a_draft_still_at_the_assets_step_has_its_gains() -> None:
    """The Assets step comes before targets, routes, cash and strategy: with none of them the preview counts nothing else, and
    still gives every position's gain."""
    payload = _three_positions() | {"target_weights": [], "order_routes": [], "existing_cash": []}
    result = _rebalancer_preview(payload)
    assert result.result_state in ("preview_needs_input", "preview_invalid")
    assert _gains(result) == {"holding-asset-a": 1_000, "holding-asset-b": -480, "holding-asset-c": 50}


def test_an_unsupported_draft_keeps_the_gains_of_the_others() -> None:
    """A custody below zero makes the request «unsupported»; the gains, on the edited quantity, are there all the same."""
    payload = _three_positions()
    _holding_b(payload)["custody_quantity"] = "-1"
    result = _rebalancer_preview(payload)
    assert result.result_state == "preview_unsupported"
    assert _gains(result) == {"holding-asset-a": 1_000, "holding-asset-b": -480, "holding-asset-c": 50}


def test_a_portfolio_without_positions_has_no_rows() -> None:
    result = _rebalancer_preview(_three_positions() | {"holdings": []})
    assert result.result_state == "preview_needs_input" and result.positions == []


def test_the_average_costs_change_no_other_number_and_no_plan() -> None:
    """The costs travel with «Invest only» too, where the plan reads none: same preview but for the gains, same scenario (so the
    same plan), even when a cost is one a sale would refuse."""
    bare = reb.t4()
    costed = _with_costs(reb.t4(), asset_a="0.7", asset_b="-3")

    left, right = _rebalancer_preview(bare).model_dump(mode="json"), _rebalancer_preview(costed).model_dump(mode="json")
    assert left.pop("positions") != right.pop("positions")
    assert left == right
    scenarios = [normalize_rebalancer_plan(REBALANCER_TOOL_INPUT_ADAPTER.validate_python(payload)).normalized for payload in (bare, costed)]
    assert scenarios[0] is not None and scenarios[0] == scenarios[1]


def test_the_strategy_does_not_change_the_gains() -> None:
    """The table is a picture of the positions, not of the sales: the same gains with «Invest only» and with «Invest and sell»."""
    buying = _with_costs(reb.t4(), asset_a="0.7", asset_b="1.2")
    selling = reb.selling(reb.t4(), assets=("asset-a", "asset-b"), costs={"asset-a": "0.7", "asset-b": "1.2"})
    gains = _gains(_rebalancer_preview(buying))
    assert gains == {"holding-asset-a": 1_500, "holding-asset-b": -960}
    assert _gains(_rebalancer_preview(selling)) == gains


@pytest.mark.parametrize("ready", [True, False])
def test_the_pac_has_no_positions(ready: bool) -> None:
    payload = _pac_request() if ready else _without_a_price(_pac_request())
    result = preview_pac_allocation(PAC_TOOL_INPUT_ADAPTER.validate_python({**payload, "operation": "preview"}))
    assert result.result_state == ("preview_ready" if ready else "preview_needs_input")
    assert "positions" not in result.model_dump(mode="json")


# A price and a quantity of 90 digits each: a gain of 180, past the 96 characters of a decimal and, over 1.085, no ratio of 192.
_LONG_FIGURE = "7" * 90


def _too_long() -> dict:
    payload = _in_dollars(_three_positions(), "asset-b", "1." + "3" * 60)
    _holding_b(payload).update(planning_quantity=_LONG_FIGURE)
    _asset_b(payload)["quote"]["amount"] = _LONG_FIGURE
    return payload


def _tool_preview(payload: dict):
    now = time.monotonic()
    context = ToolExecutionContext(execution_id="gains", soft_deadline=now + 60, hard_deadline=now + 70, cancelled=lambda: False)
    return PacAllocatorTool().compute("portfolio_rebalancer", REBALANCER_TOOL_INPUT_ADAPTER.validate_python({**payload, "operation": "preview"}), context)


def test_a_gain_too_long_for_the_contract_says_so_and_reaches_no_log() -> None:
    """A gain no wire number holds costs its own row, not the whole preview, and is written in no log line."""
    with capture_logs() as lines:
        result = _tool_preview(_too_long())
    assert _gains(result) == {"holding-asset-a": 1_000, "holding-asset-b": "allocation.coefficient_envelope_unsupported", "holding-asset-c": 50}
    assert lines == []


def test_a_failure_of_the_preview_logs_no_gain(monkeypatch: pytest.MonkeyPatch) -> None:
    """A preview that breaks after the gains were counted logs the class and the place, never a figure (``_log_engine_failure``),
    even when the exception's own message carries one."""

    def _broken(*_args, **_kwargs):
        raise ValueError("the gain is 1427.83 on 6323.2")

    monkeypatch.setattr(preview_module, "evaluate_do_nothing", _broken)
    with capture_logs() as lines, pytest.raises(ValueError, match="the gain is"):
        _tool_preview(_apple(cost="220.07"))
    assert [(line["event"], line["error_type"]) for line in lines] == [("PAC planner engine failure", "ValueError")]
    # With their decimals: a bare «220» could be a line number of the code locations.
    assert not [figure for figure in ("1427.8", "6323.2", "316.16", "220.07") if figure in repr(lines)]


def test_the_gains_of_a_large_portfolio_fit_the_byte_cap() -> None:
    """A gain over a rate of 15 digits has no decimal form and is the longest row of the answer: on 120 positions in dollars,
    each with its cost, the result is still smaller than the request, ready or not, so the cap that holds the request twice
    holds the answer."""
    weights = {f"asset-{index:03d}": "0.0075" for index in range(120)}
    payload = reb.request("gains", holdings={asset: f"{37 + index}.123456" for index, asset in enumerate(weights)}, cash="1234.57", weights=weights, prices=dict.fromkeys(weights, "316.1234"))
    for asset in weights:
        _in_dollars(payload, asset, "1.08512345678901")
    payload["tax"] = {"cost_bases": [{"holding_id": f"holding-{asset}", "average_unit_cost": {"amount": "220.123456", "currency": "EUR"}, "provenance_id": reb.PROVENANCE} for asset in weights]}
    for draft in (payload, payload | {"target_weights": []}):
        result = _rebalancer_preview(draft)
        assert all(row.unrealized_gain.value.value.kind == "exact_ratio" for row in result.positions) and len(result.positions) == 120
        size = len(REBALANCER_TOOL_OUTPUT_ADAPTER.dump_json(result))
        assert size < len(json.dumps({**draft, "operation": "preview"})), (result.result_state, size)


# --------------------------------------------------------------------------
# PN-ANTEPRIMA (release 1.5): how often the preview asks «cancelled? out of time?» (its ``checkpoint``)
# --------------------------------------------------------------------------


class _Questions:
    """A checkpoint that counts the questions it is asked and, from number ``stop_at`` on, answers «stop» as the Tool's own
    checkpoint does."""

    def __init__(self, stop_at: int | None = None) -> None:
        self.asked = 0
        self.stop_at = stop_at

    def __call__(self) -> None:
        self.asked += 1
        if self.stop_at is not None and self.asked >= self.stop_at:
            raise ToolExecutionError("execution_limit", retryable=True)


def _asked_preview(product: str, payload: dict, questions: _Questions):
    """The preview of ``payload`` with ``questions`` as its checkpoint."""
    adapter, preview = (PAC_TOOL_INPUT_ADAPTER, preview_pac_allocation) if product == "pac" else (REBALANCER_TOOL_INPUT_ADAPTER, preview_rebalancing)
    return preview(adapter.validate_python({**payload, "operation": "preview"}), checkpoint=questions)


def _elements(product: str, payload: dict) -> int:
    """The size of the scenario the preview counts on: every row it has to read at least once."""
    adapter, normalize = (PAC_TOOL_INPUT_ADAPTER, normalize_pac_plan) if product == "pac" else (REBALANCER_TOOL_INPUT_ADAPTER, normalize_rebalancer_plan)
    scenario = normalize(adapter.validate_python({**payload, "operation": "preview"})).normalized
    assert scenario is not None
    return sum(len(rows) for rows in (scenario.assets, scenario.brokers, scenario.holdings, scenario.existing_cash, scenario.funding_routes, scenario.order_routes, scenario.target_weights, scenario.transfer_lanes))


BROKERS = 5
QUESTIONS_PER_ELEMENT = 60
GRIDS = (
    pytest.param("rebalancer", lambda assets: reb.grid(assets, BROKERS), id="invest-only"),
    pytest.param("rebalancer", lambda assets: reb.grid(assets, BROKERS, sells=True), id="invest-and-sell"),
    pytest.param("pac", lambda assets: make(assets, BROKERS, fixed=("1.00",) * BROKERS, cash=("1500.00",) * BROKERS), id="pac"),
)


@pytest.mark.parametrize("assets", [15, 30, 60])
@pytest.mark.parametrize(("product", "build"), GRIDS)
def test_the_preview_asks_a_few_questions_per_element(product: str, build, assets: int) -> None:
    """The questions grow with the scenario's size, not with its square. In the Tool's worker each one polls a pipe, so their
    number is time the user waits; counting them needs no clock.

    The measure is questions per element (Assets, Brokers, holdings, cash, routes, target entries, lanes). The preview reads
    the scenario in some twenty passes that ask once an element, so 20-26 per element is normal at any size; 60 leaves room
    for twice as many. One reading of the whole scenario per buy route gives 490 or more at 15 Assets and 1 900 or more at 60.
    The bound holds at five Brokers: the lanes grow with the square of the Brokers, and a search over them may ask more."""
    payload = build(assets)
    questions = _Questions()
    result = _asked_preview(product, payload, questions)

    assert result.result_state == "preview_ready"
    elements = _elements(product, payload)
    assert questions.asked <= QUESTIONS_PER_ELEMENT * elements, f"{questions.asked} questions on {elements} elements: {questions.asked / elements:.0f} each"


@pytest.mark.parametrize("sells", [False, True], ids=["invest-only", "invest-and-sell"])
def test_the_preview_of_a_large_portfolio_ends_inside_its_limit(sells: bool) -> None:
    """60 Assets at 5 Brokers get their figures before the preview's soft limit, told without a clock: the time becomes a
    number of questions, and the checkpoint answers «stop» past it, as the Tool's does when the time is over.

    The soft limit is the plugin's own (4 000 ms, counted from the start of the calculation). A question costs about 10 µs, the
    poll of a pipe, measured in the Tool's worker. The questions may take half of the limit, 200 000 of them: a chosen
    margin, not a measure, which leaves the other half to everything else."""
    (soft_ms,) = {policy.soft_timeout_ms for service in PacAllocatorTool().services for policy in service.operations if policy.operation == "preview"}
    question_us = 10
    affordable = soft_ms // 2 * 1_000 // question_us

    result = _asked_preview("rebalancer", reb.grid(60, BROKERS, sells=sells), _Questions(stop_at=affordable + 1))

    assert result.result_state == "preview_ready"


@pytest.mark.parametrize("moment", ["first", "last"])
@pytest.mark.parametrize(("product", "build"), [pytest.param("rebalancer", reb.t4, id="rebalancer"), pytest.param("pac", _pac_request, id="pac")])
def test_a_cancelled_preview_stops_at_once(product: str, build, moment: str) -> None:
    """Few questions, but each one counts: a «stop» at the first question or at the very last one of a whole run (counted on a
    first run) comes out of the preview as it is, and nothing is asked after it."""
    whole = _Questions()
    assert _asked_preview(product, build(), whole).result_state == "preview_ready"
    assert whole.asked > 1
    stop_at = 1 if moment == "first" else whole.asked

    questions = _Questions(stop_at=stop_at)
    with pytest.raises(ToolExecutionError) as stopped:
        _asked_preview(product, build(), questions)

    assert stopped.value.code == "execution_limit"
    assert questions.asked == stop_at


def _every_pool_source_scenario() -> ExactPlannerScenario:
    """Two Brokers that both buy a USD Asset, and one currency for each way money can be at one of them.

    At the hub: EUR in cash, GBP from a contribution, CHF over a lane, JPY from a sale; also USD, the quote's own, and SEK,
    which has a rate to EUR (every currency has one) but none to USD. At the other Broker: NOK, DKK, AUD and PLN, in the same
    four ways."""
    capability = exact._capability("capability:whole")
    fees = [exact._fee(f"fee:{side}:{currency}", capability.capability_id, side, currency=currency) for side, currency in (("buy", "USD"), ("sell", "JPY"), ("sell", "PLN"))]
    hub, other = (exact._broker(broker_id, (capability,), fees) for broker_id in ("broker:hub", "broker:other"))
    holdings = (exact._holding("holding:jpy", "asset:jpy", hub.broker_id, exact.R(5)), exact._holding("holding:pln", "asset:pln", other.broker_id, exact.R(5)))

    def route(side: str, currency: str, broker_id: str):
        return exact._order_route(f"route:{side}:{currency}:{broker_id}", broker_id=broker_id, asset_id=f"asset:{currency.lower()}", capability=capability, fee_id=f"fee:{side}:{currency}", side=side)

    def funding(currency: str, broker_id: str):
        return exact._funding_route(f"funding:{currency}", broker_id=broker_id, source_kind="contribution", source_id=f"contribution:{currency}", amount=exact.R(20), currency=currency)

    scenario = exact._scenario(
        "scenario:every-pool-source",
        product="rebalancer",
        policy="invest_and_sell",
        assets=[exact._asset(f"asset:{currency.lower()}", currency=currency) for currency in ("JPY", "PLN", "USD")],
        brokers=(hub, other),
        holdings=holdings,
        existing_cash=[exact._cash(f"cash:{currency}", broker.broker_id, exact.R(50), currency=currency) for currency, broker in (("USD", hub), ("EUR", hub), ("SEK", hub), ("NOK", other))],
        contributions=[exact._contribution(f"contribution:{currency}", exact.R(20), currency=currency) for currency in ("GBP", "DKK")],
        funding_routes=(funding("GBP", hub.broker_id), funding("DKK", other.broker_id)),
        order_routes=(route("buy", "USD", hub.broker_id), route("sell", "JPY", hub.broker_id), route("buy", "USD", other.broker_id), route("sell", "PLN", other.broker_id)),
        fx_rates=[exact._fx_rate(*pair.split(), exact.R(1)) for pair in ("AUD EUR", "CHF EUR", "DKK EUR", "EUR GBP", "EUR JPY", "EUR NOK", "EUR PLN", "EUR SEK", "EUR USD", "AUD USD", "CHF USD", "DKK USD", "GBP USD", "JPY USD", "NOK USD", "PLN USD")],
        currency_quantums=[(currency, exact.CENT) for currency in ("AUD", "CHF", "DKK", "EUR", "GBP", "JPY", "NOK", "PLN", "SEK", "USD")],
        sell_context=exact._sell_context(holdings=holdings, asset_ids=("asset:jpy", "asset:pln"), broker_ids=(hub.broker_id, other.broker_id)),
    )
    lanes = (ExactTransferLane(source_broker_id=hub.broker_id, destination_broker_id=other.broker_id, currency="AUD"), ExactTransferLane(source_broker_id=other.broker_id, destination_broker_id=hub.broker_id, currency="CHF"))
    return replace(scenario, transfer_lanes=lanes)


def test_a_purchase_converts_only_what_its_own_broker_can_hold() -> None:
    """Which conversions exist, whatever way they are counted: a purchase may convert a currency its own Broker can hold, from
    cash, a funding route, a lane into it or a sale there. Never one only another Broker holds (a lane counts where it arrives,
    not where it leaves), never the quote's own currency, never one without a direct rate to it."""
    scenario = _every_pool_source_scenario()
    conversions = [(spec.broker_id, spec.source_currency, spec.destination_currency) for spec in fx_decision_specs(scenario, build_scenario_index(scenario), None)]
    assert conversions == [("broker:hub", source, "USD") for source in ("CHF", "EUR", "GBP", "JPY")] + [("broker:other", source, "USD") for source in ("AUD", "DKK", "NOK", "PLN")]


def test_a_conversion_s_limit_counts_every_purchase_it_can_pay() -> None:
    """The other reading of the same currencies, the plan's total resources, counts them once per purchase, not once per
    conversion: two USD purchases at one Broker that holds 20 EUR (1 EUR = 1.25 USD, both rounded to the unit). Each purchase
    adds half a dollar and one euro for the conversion (1.4 EUR) and two half dollars for its own two postings (0.8 EUR): 24.4
    EUR in all, so the one conversion goes up to 24 units. It would be 23 if the two shared the conversion's margin, 21 without it."""
    view = build_exact_policy_view(exact._shared_pair_scenario())
    (conversion,) = [item for item in view.decisions if item.family == "fx_debit"]
    assert conversion.upper_quanta == 24
