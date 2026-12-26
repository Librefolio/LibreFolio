"""What the planner's exact records refuse: facts that contradict each other never reach the model, nor a figure the report.

Two real scenarios are replayed, a Rebalancer that sells and a PAC that converts, and each table takes one record of theirs
and changes one figure; where an earlier rule of the same record would speak first, the edit keeps it satisfied. The
normaliser does not raise: it names the field in an issue, so its cases assert the code and the field.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import fields, replace
from typing import Any

import pytest

from backend.app.schemas.pac_allocator.issues import PlannerIssue
from backend.app.schemas.pac_allocator.results import PAC_PLAN_INPUT_ADAPTER, REBALANCER_PLAN_INPUT_ADAPTER
from backend.app.services.pac_allocator.constraints.pool import CashPoolContractError, derive_transfer_quanta
from backend.app.services.pac_allocator.evaluation.errors import ExactPolicyContractError, ExactScenarioContractError
from backend.app.services.pac_allocator.evaluation.evaluator import build_exact_policy_view, evaluate_exact_candidate
from backend.app.services.pac_allocator.evaluation.keys import exact_decision_id, floor_units
from backend.app.services.pac_allocator.evaluation.scenario import (
    build_scenario_index,
    exact_scenario_fingerprint,
    source_broker,
    source_selected,
    valuation_rate_of,
)
from backend.app.services.pac_allocator.issues import IssueDefinition, entity_path, field_path, issue_sort_key, normalization_availability, section_path
from backend.app.services.pac_allocator.models import (
    EntityRef,
    ExactCurrencySpec,
    ExactOrderCap,
    ExactOrderMinimum,
    ExactPlannerScenario,
    ExactPolicyView,
    ExactRoundingTopUp,
    ExactTargetFidelity,
    ExactTaxBasket,
    ExactTransferLane,
    ExactUnit,
)
from backend.app.services.pac_allocator.models.decisions import ConstraintRef
from backend.app.services.pac_allocator.models.fiscal import ExactCarriedLoss
from backend.app.services.pac_allocator.models.outcome import ExactCashLimitOvershoot, ExactCashTargetEvaluation, ExactOtherCashEvaluation
from backend.app.services.pac_allocator.models.targets import ExactOtherCashEntry
from backend.app.services.pac_allocator.normalize import normalize_pac_plan, normalize_planner_request, normalize_rebalancer_plan
from backend.app.services.pac_allocator.numeric import ExactRatio
from backend.app.services.pac_allocator.planner_report import build_costs, build_exposure_rows, build_plan_accounts, build_result_snapshot, scenario_basis_fields
from backend.app.services.pac_allocator.rebalancer_report import build_rebalancer_asset_rows
from backend.test_scripts.refusal_tables import Refusal, RefusalTable, assert_refused, edited, refusal_cases
from backend.test_scripts.test_services.test_pac_planner_evaluator import (
    PROVENANCE_ID,
    _broker,
    _by_id,
    _candidate,
    _cash,
    _funding_fx_scenario,
    _fx_rate,
    _invest_and_sell_scenario,
    _money,
)
from backend.test_scripts.test_services.test_pac_planner_normalize import PAC_FIXTURE, REBALANCER_FIXTURE, _fixture, _normalize_payload

R = ExactRatio
ZERO = R(0)
ONE = R(1)
GHOST = "ghost"


def _up(value: Any) -> Any:
    return value + 1


def _down(value: Any) -> Any:
    return value - 1


def _first(**change: Any) -> Callable[[tuple], tuple]:
    """The edit of the first row of a tuple of records."""
    return lambda rows: (replace(rows[0], **change), *rows[1:])


def _last(**change: Any) -> Callable[[tuple], tuple]:
    return lambda rows: (*rows[:-1], replace(rows[-1], **change))


def _record(record: Any, cases: list[Refusal], rule: str = "__post_init__") -> RefusalTable:
    """A record that refuses its own figures: it is built again from its fields, one of them changed."""
    return RefusalTable(rule, lambda values: type(record)(**values), {item.name: getattr(record, item.name) for item in fields(record)}, cases, type(record).__name__, raises=ValueError)


# --- The two plans ----------------------------------------------------------------------------------------------------


def _replayed(scenario: ExactPlannerScenario, quanta: dict[str, int]) -> tuple[Any, Any]:
    view = build_exact_policy_view(scenario)
    evaluation = evaluate_exact_candidate(scenario, view, _candidate(view, quanta))
    assert evaluation.feasible, evaluation.conflict_codes
    return view, evaluation


# Sells by amount and buys by whole quantity; the dollar is declared, so that a fact in dollars is only in the wrong place.
_SELLING = replace(
    _invest_and_sell_scenario(monetary_sell=True, tax_rate=R(1, 4)),
    currency_specs=(ExactCurrencySpec("EUR", R(1, 100)), ExactCurrencySpec("USD", R(1, 100))),
    fx_rates=(_fx_rate("EUR", "USD", R(6, 5)),),
)
_CONVERTING = _funding_fx_scenario()
_SELL_VIEW, _SELL = _replayed(_SELLING, {"buy:route:buy:b": 3, "funding:route:funding": 2000, "sell:route:sell:a": 20})
_CONVERT_VIEW, _CONVERT = _replayed(_CONVERTING, {"buy:route:buy:usd": 1, "funding:route:funding:eur": 20000, "fx:18:broker:destination:EUR:USD": 9000})

_BROKER = _SELLING.brokers[0]
_BUY_ROUTE = _by_id(_SELLING.order_routes, "route_id", "route:buy:a")
_FUNDING = _SELLING.funding_routes[0]
_SELL_ORDER = _by_id(_SELL.orders, "side", "sell")
_BUY_ORDER = _by_id(_SELL.orders, "side", "buy")
_BUY_DECISION = _by_id(_SELL_VIEW.decisions, "decision_id", "buy:route:buy:a")
_ROUNDED = next(posting for posting in _CONVERT.postings if posting.quantum is not None)
_EXACT_POSTING = next(posting for posting in _SELL.postings if posting.quantum is None)

# --- Scenario facts ---------------------------------------------------------------------------------------------------

INPUT_TABLES = [
    _record(_SELLING.snapshot, [Refusal("a-revision-before-the-first", {"draft_revision": -1}), Refusal("a-time-of-nowhere", {"captured_at": lambda at: at.replace(tzinfo=None)})]),
    _record(_SELLING.currency_specs[0], [Refusal("no-smallest-coin", {"minor_unit": ZERO})]),
    _record(_SELLING.currency_specs[0], [Refusal("small-letters", {"currency": "eur"}), Refusal("two-letters", {"currency": "EU"}), Refusal("a-digit", {"currency": "EU1"})], "_require_currency"),
    _record(_SELLING.assets[0], [Refusal("the-portfolio-s-without-its-source", {"identity_kind": "domain"})]),
    _record(_BROKER, [Refusal("the-portfolio-s-without-its-source", {"identity_kind": "domain"})]),
    _record(
        replace(_BROKER.fee_schedules[0], maximum_fee=_money(R(5))),
        [Refusal("a-floor-above-the-cap", {"minimum_fee": _money(R(6))}), Refusal("two-currencies", {"fixed_fee": _money(ONE, "USD")})],
    ),
    _record(_SELLING.holdings[0], [Refusal("more-than-the-owner-s-share", {"economic_quantity": _up})]),
    _record(_cash("cash:a", "broker:a", R(10)), [Refusal("two-currencies", {"selected": _money(R(10), "USD")})]),
    _record(_FUNDING, [Refusal("a-cap-in-another-currency", {"transfer_cap": _money(ONE, "USD")}), Refusal("a-priority-before-the-first", {"priority": -1})]),
    _record(_BUY_ROUTE, [Refusal("a-margin-as-large-as-the-price", {"execution_margin_rate": ONE}), Refusal("a-priority-before-the-first", {"priority": -1})]),
    _record(
        ExactOrderMinimum(kind="none", value=ZERO, currency=None),
        [
            Refusal("none-with-an-amount", {"value": ONE}),
            Refusal("none-with-a-currency", {"currency": "EUR"}),
            Refusal("a-quantity-with-a-currency", {"kind": "whole_quantity", "value": ONE, "currency": "EUR"}),
            Refusal("an-amount-without-a-currency", {"kind": "monetary_amount", "value": ONE}),
        ],
    ),
    _record(
        ExactOrderCap(kind="quantity", value=ONE, currency=None),
        [Refusal("a-quantity-with-a-currency", {"currency": "EUR"}), Refusal("an-amount-without-a-currency", {"kind": "notional"})],
    ),
    _record(ExactOtherCashEntry(weight=R(1, 10)), [Refusal("an-entry-that-says-nothing", {"weight": ZERO})]),
    _record(ExactOtherCashEntry(weight=R(1, 10)), [Refusal("more-than-everything", {"weight": R(11, 10)})], "_require_unit_interval"),
    _record(ExactTargetFidelity(kind="weighted", distance_weight=ONE), [Refusal("an-unknown-kind", {"kind": "whatever"})]),
    _record(
        _SELLING,
        [
            Refusal("a-spread-as-large-as-the-rate", {"fx_spread_rate": ONE}),
            Refusal("a-valuation-currency-nobody-describes", {"valuation_currency": "GBP"}),
            Refusal("a-target-for-an-unknown-asset", {"target_weights": _last(asset_id="asset:ghost")}),
        ],
    ),
    _record(
        _SELLING,
        [
            Refusal("the-other-product-s-policy", {"policy": "proportional"}),
            Refusal("sale-facts-in-a-plan-that-only-buys", {"policy": "invest_only"}),
            Refusal("a-plan-that-sells-without-its-facts", {"sell_context": None}),
        ],
        "_validate_product_shape",
    ),
]

# --- Decisions and the policy view ------------------------------------------------------------------------------------

_UNIT = ExactUnit(kind="count")

DECISION_TABLES = [
    _record(
        ExactUnit(kind="native_money", currency_code="EUR"),
        [Refusal("money-of-no-currency", {"currency_code": None}), Refusal("money-of-an-asset", {"asset_id": "asset:a"}), Refusal("a-count-of-euros", {"kind": "count"})],
    ),
    _record(ExactUnit(kind="asset_quantity", asset_id="asset:a"), [Refusal("a-quantity-of-no-asset", {"asset_id": None})]),
    _record(
        _BUY_DECISION,
        [
            Refusal("half-a-step", {"baseline_quanta": 0.5}),
            Refusal("frozen-at-half-a-step", {"mode": "frozen_exact", "frozen_quanta": 0.5}),
            Refusal("a-negative-lower-bound", {"lower_quanta": -1}),
            Refusal("a-baseline-past-the-bound", {"baseline_quanta": 11}),
        ],
    ),
    _record(
        _BUY_DECISION,
        [
            Refusal("disabled-but-free-to-move", {"mode": "disabled"}),
            Refusal("frozen-out-of-bounds", {"mode": "frozen_exact", "frozen_quanta": 11}),
            Refusal("frozen-nowhere", {"mode": "frozen_exact"}),
            Refusal("mutable-but-frozen", {"frozen_quanta": 1}),
            Refusal("additive-from-below-the-baseline", {"mode": "additive_only", "baseline_quanta": 1}),
        ],
        "_validate_decision_mode",
    ),
    _record(
        ConstraintRef("ref", "code", "exact", "scope", (EntityRef("asset", "asset:a"),), (_UNIT,), "hard", "source", None, "key"),
        [Refusal("a-unit-twice", {"units": (_UNIT, _UNIT)})],
    ),
    _record(_SELL_VIEW.objectives[0], [Refusal("before-the-first", {"ordinal": -1})]),
    _record(_SELL_VIEW.tie_breaks[0], [Refusal("before-the-first", {"ordinal": -1})]),
    _record(EntityRef("asset", "asset:a"), [Refusal("of-no-kind", {"kind": ""})], "_require_text"),
    _record(
        _SELL_VIEW,
        [
            Refusal("another-phase", {"phase": "sweep"}),
            Refusal("the-other-product", {"product": "pac"}),
            Refusal("an-objective-missing-in-the-middle", {"objectives": lambda stages: (stages[0], *stages[2:])}),
            Refusal("two-tie-breaks-in-one-place", {"tie_breaks": lambda rows: (*rows, replace(rows[-1], ref_id="tie:again"))}),
        ],
    ),
    _record(_SELL_VIEW, [Refusal("a-tie-break-blind-to-a-decision", {"tie_breaks": lambda rows: _first(decision_ids=rows[0].decision_ids[1:])(rows)})], "_validate_tie_break_coverage"),
]

# --- The replay's rows ------------------------------------------------------------------------------------------------

_TRUE_COUNT = Refusal("a-flag-for-a-count", {"quanta": True})

FLOW_TABLES = [
    _record(_ROUNDED, [Refusal("a-rounding-that-is-not-the-difference", {"rounding_delta": _up})]),
    _record(_EXACT_POSTING, [Refusal("a-rounding-nobody-made", {"posted_amount": _up, "rounding_delta": _up})]),
    _record(_CONVERT.funding_transfers[0], [_TRUE_COUNT, Refusal("less-than-nothing", {"quanta": -1})]),
    _record(
        _CONVERT.funding_sources[0],
        [Refusal("a-rest-that-is-not-what-is-left", {"remaining": _up, "structurally_trapped_amount": _up}), Refusal("a-rest-that-is-neither-reachable-nor-trapped", {"structurally_trapped_amount": _up})],
    ),
    _record(
        _CONVERT.fx[0],
        [
            Refusal("into-the-same-currency", {"destination_currency": "EUR"}),
            _TRUE_COUNT,
            Refusal("a-rate-better-than-the-approved", {"effective_rate": R(7, 5)}),
        ],
    ),
    _record(
        _BUY_ORDER,
        [
            _TRUE_COUNT,
            Refusal("an-order-of-nothing", {"quanta": 0}),
            Refusal("bought-below-the-mid-price", {"mid_unit_price": _up}),
            Refusal("a-purchase-that-pays-a-tax", {"exact_tax": ONE}),
            Refusal("a-purchase-that-withholds", {"withholding_kind": "self_reserved"}),
        ],
    ),
    _record(_SELL_ORDER, [Refusal("sold-above-the-mid-price", {"execution_unit_price": _up}), Refusal("a-sale-that-does-not-say-who-withholds", {"withholding_kind": None})]),
    _record(_SELL.ledgers[0], [Refusal("a-balance-without-the-reserved-tax", {"final_physical": _up})]),
]

_CASH_TARGET = ExactCashTargetEvaluation("broker:a", "EUR", R(1, 10), R(20), R(15), R(-5))
_OTHER_CASH = ExactOtherCashEvaluation(R(1, 10), R(20), R(15), R(-5))
_TOP_UP = ExactRoundingTopUp("broker:a", "EUR", R(1, 100), 1, R(1, 100))
_OVERSHOOT = ExactCashLimitOvershoot(None, "EUR", "minimum", R(1, 100), 1)

OUTCOME_TABLES = [
    _record(_SELL.holdings[0], [Refusal("a-quantity-from-nowhere", {"final_quantity": _up})]),
    _record(_SELL.assets[0], [Refusal("a-value-from-nowhere", {"final_value": _up, "residual": _up}), Refusal("a-distance-that-is-not-the-difference", {"residual": _up})]),
    _record(_CASH_TARGET, [Refusal("a-distance-that-is-not-the-difference", {"residual": _up})]),
    _record(_OTHER_CASH, [Refusal("a-distance-that-is-not-the-difference", {"residual": _up})]),
    _record(_TOP_UP, [Refusal("no-rounding-to-explain-it", {"rounded_postings": 0})]),
    _record(_OVERSHOOT, [Refusal("no-rounding-to-explain-it", {"reserved_postings": 0})]),
    _record(replace(_SELL.constraints[0], lower_bound=ZERO, upper_bound=ONE), [Refusal("bounds-upside-down", {"lower_bound": R(2)})]),
    _record(_SELL.costs, [Refusal("a-cost-without-a-cause", {"explicit_cost": _up})]),
    _record(
        _SELL.accounting,
        [
            Refusal("trapped-money-nobody-selected", {"trapped_funding": _up, "no_road_value": _up}),
            Refusal("a-reference-from-nowhere", {"fixed_reference": _up, "final_invested": _up}),
            Refusal("a-shortfall-that-is-not-the-difference", {"shortfall": _up, "free_cash": _up}),
            Refusal("an-identity-that-does-not-close", {"identity_delta": _up, "wealth_loss": _up, "final_wealth": _down}),
            Refusal("a-wealth-from-nowhere", {"initial_wealth": _up, "final_wealth": _up}),
            Refusal("a-loss-that-is-not-the-difference", {"final_wealth": _up}),
            Refusal("a-loss-without-a-cause", {"final_wealth": _down, "wealth_loss": _up}),
        ],
    ),
    _record(_SELL.accounting, [Refusal("a-loss-of-money-that-is-all-there", {"trapped_loss": _up})], "_require_trapped_loss"),
    _record(
        _SELL,
        [
            Refusal("a-negative-step-in-the-tie", {"canonical_tie_quanta": lambda quanta: (-1, *quanta[1:])}),
            Refusal("a-tie-with-a-decision-missing", {"canonical_tie_decision_ids": lambda ids: ids[1:]}),
            Refusal("a-conflict-nobody-found", {"conflict_codes": ("invented",)}),
            Refusal("feasible-against-its-own-constraint", {"constraints": _first(satisfied=False)}),
            Refusal("a-plan-without-its-costs", {"constraints": _first(satisfied=False), "feasible": False, "costs": None}),
            Refusal("results-of-an-unreadable-plan", {"candidate_valid": False, "feasible": False}),
        ],
    ),
]

# --- The references between the facts ---------------------------------------------------------------------------------

_LANE = ExactTransferLane("broker:a", "broker:ghost", "EUR")
_GHOST_LOSS = ExactCarriedLoss("broker:ghost", "basket:a", _money(ONE), PROVENANCE_ID)


def _index(rule: str, cases: list[Refusal]) -> RefusalTable:
    """``build_scenario_index`` on the plan that sells: ``fields`` of the scenario changed, each still valid by itself."""
    valid = {item.name: getattr(_SELLING, item.name) for item in fields(_SELLING)}
    return RefusalTable(rule, lambda values: build_scenario_index(ExactPlannerScenario(**values)), valid, cases, raises=ExactScenarioContractError)


def _sales(**change: Any) -> dict[str, Any]:
    """The edit of the sale facts; a callable receives the old rows."""
    return {"sell_context": lambda context: replace(context, **{name: rows(getattr(context, name)) if callable(rows) else rows for name, rows in change.items()})}


INDEX_TABLES = [
    _index("_validate_currency_coverage", [Refusal("a-currency-nobody-describes", {"currency_specs": lambda specs: specs[:1], "contributions": _first(amount=_money(ONE, "USD"))})]),
    _index(
        "_validate_static_entity_refs",
        [
            Refusal("a-holding-of-an-unknown-asset", {"holdings": _first(asset_id=GHOST)}),
            Refusal("cash-at-an-unknown-broker", {"existing_cash": (_cash("cash:a", GHOST, ONE),)}),
            Refusal("the-cost-of-an-unknown-holding", _sales(cost_basis=_last(holding_id="holding:ghost"))),
            Refusal("the-tax-of-an-unknown-asset", _sales(asset_tax=_last(asset_id="asset:ghost"))),
            Refusal("the-regime-of-an-unknown-broker", _sales(broker_tax=_last(broker_id="broker:ghost"))),
        ],
    ),
    _index(
        "_validate_tax_baskets",
        [
            Refusal("an-unknown-basket", _sales(asset_tax=_first(gain_basket_id="basket:ghost"))),
            Refusal("losses-of-an-unknown-broker", _sales(baskets=(ExactTaxBasket("basket:a", R(1, 4)),), carried_losses=(_GHOST_LOSS,))),
            Refusal("a-cost-in-another-currency", _sales(cost_basis=_first(average_unit_cost=_money(ONE, "USD")))),
        ],
    ),
    _index(
        "_validate_funding_route_refs",
        [
            Refusal("to-an-unknown-broker", {"funding_routes": _first(broker_id=GHOST)}),
            Refusal("from-an-unknown-source", {"funding_routes": _first(source_id=GHOST)}),
            Refusal("a-source-in-another-currency", {"contributions": _first(amount=_money(R(20), "USD"))}),
        ],
    ),
    _index(
        "_validate_transfer_lanes",
        [
            Refusal("to-an-unknown-broker", {"transfer_lanes": (_LANE,)}),
            Refusal("to-an-inactive-broker", {"transfer_lanes": (_LANE,), "brokers": lambda rows: (*rows, _broker("broker:ghost", active=False))}),
        ],
    ),
    _index(
        "_validate_order_route_refs",
        [
            Refusal("of-an-unknown-asset", {"order_routes": _first(asset_id=GHOST)}),
            Refusal("without-a-way-to-order", {"order_routes": _first(capability_id=GHOST)}),
            Refusal("with-the-fee-of-a-sale", {"order_routes": _first(fee_schedule_id="fee:sell")}),
        ],
    ),
    _index(
        "_validate_order_route_units",
        [
            Refusal("a-minimum-in-the-wrong-unit", {"order_routes": _first(minimum_if_active=ExactOrderMinimum("monetary_amount", ONE, "EUR"))}),
            Refusal("a-minimum-in-another-currency", {"order_routes": _last(minimum_if_active=ExactOrderMinimum("monetary_amount", ONE, "USD"))}),
            Refusal("a-cap-in-the-wrong-unit", {"order_routes": _first(cap=ExactOrderCap("notional", ONE, "EUR"))}),
            Refusal("a-cap-in-another-currency", {"order_routes": _last(cap=ExactOrderCap("notional", ONE, "USD"))}),
            Refusal("a-fee-in-another-currency", {"brokers": _first(fee_schedules=tuple(replace(fee, fixed_fee=_money(ZERO, "USD"), minimum_fee=_money(ZERO, "USD")) for fee in _BROKER.fee_schedules))}),
        ],
    ),
    _index(
        "_validate_sell_route_context",
        [
            Refusal("a-sale-of-nothing-held", {"holdings": lambda rows: rows[1:], **_sales(cost_basis=lambda rows: rows[1:])}),
            Refusal("a-sale-without-its-cost", _sales(cost_basis=lambda rows: rows[1:])),
        ],
    ),
    RefusalTable("exact_scenario_fingerprint", exact_scenario_fingerprint, _SELLING, [Refusal("not-a-scenario", {"": lambda _own: {"product": "pac"}})], raises=ExactScenarioContractError),
    RefusalTable("valuation_rate_of", lambda currency: valuation_rate_of(build_scenario_index(_SELLING), currency), "EUR", [Refusal("a-currency-without-a-rate", {"": "GBP"})], raises=ExactScenarioContractError),
    *(RefusalTable(read.__name__, lambda kind, read=read: read(build_scenario_index(_SELLING), kind, "contribution:a"), "contribution", [Refusal("an-unknown-kind", {"": "loan"})], raises=ExactScenarioContractError) for read in (source_selected, source_broker)),
]

# --- The view of a plan, and what is published of it ------------------------------------------------------------------

_BLIND_VIEW = {
    "decisions": lambda rows: rows[1:],
    "tie_breaks": lambda rows: tuple(replace(row, decision_ids=tuple(item for item in row.decision_ids if item != _SELL_VIEW.decisions[0].decision_id)) for row in rows),
}
_VIEW_FIELDS = {item.name: getattr(_SELL_VIEW, item.name) for item in fields(_SELL_VIEW)}
_UNREADABLE = evaluate_exact_candidate(_SELLING, _SELL_VIEW, _candidate(_SELL_VIEW, {"buy:route:buy:a": 11}))


def _policy(rule: str, cases: list[Refusal]) -> RefusalTable:
    """A view that is a view, but not of the plan that sells."""
    return RefusalTable(
        rule,
        lambda values: evaluate_exact_candidate(_SELLING, ExactPolicyView(**values), _candidate(ExactPolicyView(**values))),
        _VIEW_FIELDS,
        cases,
        raises=ExactPolicyContractError,
    )


PLAN_TABLES = [
    _policy("_validate_policy_view", [Refusal("another-policy", {"policy": "invest_only"})]),
    _policy("_validate_policy_decisions", [Refusal("a-decision-nobody-shows", _BLIND_VIEW)]),
    RefusalTable("exact_decision_id", lambda key: exact_decision_id(*key), ["buy_quantum", "route"], [Refusal("an-unknown-family", {"0": GHOST}), Refusal("a-decision-about-nothing", {"1": ""})], raises=ExactPolicyContractError),
    RefusalTable("floor_units", lambda key: floor_units(*key), [ONE, R(1, 100)], [Refusal("less-than-nothing", {"0": R(-1)}), Refusal("steps-of-nothing", {"1": ZERO})], raises=ExactPolicyContractError),
    RefusalTable(
        "derive_transfer_quanta",
        lambda nets: derive_transfer_quanta((_LANE,), nets),
        {("broker:a", "EUR"): -5, ("broker:ghost", "EUR"): 5},
        [
            Refusal("money-from-nowhere", {"": {("broker:a", "EUR"): -5, ("broker:ghost", "EUR"): 6}}),
            Refusal("no-lane-that-way", {"": {("broker:a", "EUR"): 5, ("broker:ghost", "EUR"): -5}}),
        ],
        raises=CashPoolContractError,
    ),
    *(
        RefusalTable(rule, lambda evaluation, project=project: project(_SELLING, evaluation), _SELL, [Refusal("a-plan-without-figures", {"": _UNREADABLE})], project.__name__, raises=ValueError)
        for rule, project in (
            ("scenario_basis_fields", scenario_basis_fields),
            ("build_exposure_rows", build_exposure_rows),
            ("build_costs", build_costs),
            ("_require_accounting", build_plan_accounts),
            ("_accounting", build_rebalancer_asset_rows),
        )
    ),
    RefusalTable("build_result_snapshot", lambda view: build_result_snapshot(_SELLING, view), _SELL_VIEW, [Refusal("the-view-of-another-plan", {"": _CONVERT_VIEW})], raises=ValueError),
]

# --- The issues -------------------------------------------------------------------------------------------------------


def _issue(path: Any, kind: str = "invalid") -> PlannerIssue:
    return PlannerIssue(code="allocation.duplicate_id", severity="error", kind=kind, path=path, params=[])


ISSUE_TABLES = [
    _record(
        IssueDefinition("allocation.duplicate_id", "invalid", "error", "w1_normalizer"),
        [Refusal("a-code-nobody-knows", {"code": "allocation.ghost"}), Refusal("another-kind", {"kind": "proof"}), Refusal("a-warning", {"severity": "warning"}), Refusal("another-producer", {"producer": "solver"})],
    ),
    RefusalTable("normalization_availability", lambda kind: normalization_availability([_issue(section_path("cash"), kind)]), "invalid", [Refusal("an-error-of-the-model", {"": "constraint"})], raises=ValueError),
]

TABLES = [*INPUT_TABLES, *DECISION_TABLES, *FLOW_TABLES, *OUTCOME_TABLES, *INDEX_TABLES, *PLAN_TABLES, *ISSUE_TABLES]


@pytest.mark.parametrize(("table", "case"), refusal_cases(TABLES))
def test_facts_that_contradict_each_other_are_refused(table: RefusalTable, case: Refusal) -> None:
    assert_refused(table, case)


def test_the_issues_of_a_section_go_from_the_whole_to_the_field() -> None:
    whole, row, cell = _issue(section_path("cash")), _issue(entity_path("cash", "cash", "cash:a")), _issue(field_path("cash", "cash", "cash:a", "selected"))
    assert sorted([cell, whole, row], key=issue_sort_key) == [whole, row, cell]


# --- The normaliser ---------------------------------------------------------------------------------------------------


def _money_text(amount: str, currency: str = "EUR") -> dict[str, str]:
    return {"amount": amount, "currency": currency}


def _funded_request() -> dict[str, Any]:
    """The smallest PAC, with a new deposit beside its cash and a way in for each of the two."""
    request = _fixture(PAC_FIXTURE)
    (cash,), (broker,) = request["existing_cash"], request["brokers"]
    common = {"broker_id": broker["broker_id"], "currency": "EUR", "priority": 0, "transfer_cap": _money_text("5"), "provenance_id": cash["provenance_id"]}
    return request | {
        "fx_rates": {"EUR/USD": "1.2"},
        "contributions": [{"contribution_id": "deposit", "label": "Deposit", "amount": _money_text("10"), "provenance_id": cash["provenance_id"]}],
        "funding_routes": [
            {"funding_route_id": "from-cash", "source": {"kind": "existing_cash", "cash_id": cash["cash_id"]}, **common},
            {"funding_route_id": "from-deposit", "source": {"kind": "contribution", "contribution_id": "deposit"}, **common},
        ],
    }


_REQUESTS = PAC_PLAN_INPUT_ADAPTER.validate_python(_fixture(PAC_FIXTURE)), REBALANCER_PLAN_INPUT_ADAPTER.validate_python(_fixture(REBALANCER_FIXTURE))


@pytest.mark.parametrize(
    ("read", "own", "other"),
    [
        pytest.param(normalize_planner_request, _REQUESTS[0], _SELLING, id="neither"),
        pytest.param(normalize_pac_plan, *_REQUESTS, id="pac"),
        pytest.param(normalize_rebalancer_plan, *reversed(_REQUESTS), id="rebalancer"),
    ],
)
def test_the_normaliser_reads_only_its_own_request(read: Callable[[Any], Any], own: Any, other: Any) -> None:
    assert_refused(RefusalTable(read.__name__, read, own, [], raises=TypeError), Refusal("the-other-tool-s", {"": other}))


_CASH_ID = _funded_request()["existing_cash"][0]["cash_id"]


def _route_field(route: str, name: str) -> Any:
    return field_path("funding", "funding_route", route, name)


@pytest.mark.parametrize(
    ("edit", "code", "path"),
    [
        pytest.param({"existing_cash.0.selected.currency": "USD"}, "allocation.currency_mismatch", field_path("cash", "cash", _CASH_ID, "selected"), id="cash-in-two-currencies"),
        pytest.param({"contributions.0.amount.amount": "-10"}, "allocation.negative_contribution", field_path("contributions", "contribution", "deposit", "amount"), id="a-negative-deposit"),
        pytest.param({"funding_routes.0.transfer_cap.amount": "-5"}, "allocation.funding_cap_negative", _route_field("from-cash", "transfer_cap"), id="a-negative-cap"),
        pytest.param({"funding_routes.0.transfer_cap.currency": "USD"}, "allocation.currency_mismatch", _route_field("from-cash", "transfer_cap"), id="a-cap-in-another-currency"),
        pytest.param({"funding_routes.0.priority": -1}, "allocation.route_priority_negative", _route_field("from-cash", "priority"), id="a-priority-before-the-first"),
        pytest.param({"funding_routes.0.source.cash_id": GHOST}, "allocation.reference_not_found", _route_field("from-cash", "source.cash_id"), id="from-cash-nobody-holds"),
        pytest.param({"funding_routes.1.source.contribution_id": GHOST}, "allocation.reference_not_found", _route_field("from-deposit", "source.contribution_id"), id="from-a-deposit-nobody-makes"),
        pytest.param({"funding_routes.0.currency": "USD"}, "allocation.currency_mismatch", _route_field("from-cash", "currency"), id="cash-that-changes-currency-on-the-way"),
        pytest.param({"funding_routes.1.currency": "USD"}, "allocation.currency_mismatch", _route_field("from-deposit", "currency"), id="a-deposit-that-changes-currency-on-the-way"),
    ],
)
def test_the_normaliser_names_the_field_of_a_wrong_way_in(edit: dict[str, Any], code: str, path: Any) -> None:
    request = _funded_request()
    assert _normalize_payload("pac", request).scenario is not None
    refused = _normalize_payload("pac", edited(request, edit))
    assert refused.scenario is None
    assert (code, path) in [(issue.code, issue.path) for issue in refused.issues]
