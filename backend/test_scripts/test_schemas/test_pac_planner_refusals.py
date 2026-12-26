"""What the planner's results refuse: a plan whose figures do not add up is never published.

One table per validator of ``schemas/pac_allocator/``, and of the portfolio facts a draft copies (``planner_source.py``).
Each starts from a whole result of the two Tools, or from a row of one, and changes the figures of one rule; where the
rules before it would speak first, the edit keeps those satisfied.
The rules with a test of their own next to the feature they came with are in the other ``test_pac_planner_*`` files.
"""

from fractions import Fraction
from typing import Any

import pytest
from pydantic import TypeAdapter

from backend.app.schemas.pac_allocator.evidence import ReportedFloatingSolverEvidence, SolverStageEvidence
from backend.app.schemas.pac_allocator.exact import ExactFxRate, ExactNumberAvailability, ExactPrice, validate_weight_availability
from backend.app.schemas.pac_allocator.preview import FidelityLevelWeights, PacPreviewReadyResult, PlannerPreviewNeedsInputResult, RebalancerPreviewReadyResult
from backend.app.schemas.pac_allocator.request import PacPlannerRequest
from backend.app.schemas.pac_allocator.results import PacPlannerReadyIncumbentResult, PacPlannerReadyNoOpResult, RebalancerPlannerReadyIncumbentResult
from backend.app.schemas.pac_allocator.rows import (
    EstimatedExactRatioQuantity,
    ExactEconomicQuantity,
    ObjectiveStageResult,
    PacExposurePlanRow,
    PlannerBuyOrderRow,
    PlannerCatalogs,
    PlannerCurrencyCash,
    PlannerLedgerRow,
    PlannerObjectiveResults,
    PlannerPlanAccounts,
    PlannerSellOrderRow,
    RebalancerExposureCategoryRow,
    RebalancerScoreSummary,
    RebalancerUninvestedRow,
)
from backend.app.schemas.pac_allocator.solutions import PacIncumbentSolution, PacNoOpSolution, RebalancerNoOpSolution
from backend.app.schemas.portfolio.planner_source import (
    PortfolioPlannerCurrentDistribution,
    PortfolioPlannerCurrentWeight,
    PortfolioPlannerSourceIssue,
    PortfolioPlannerSourceProvenance,
    PortfolioPlannerSourceRequest,
    PortfolioPlannerSourceSnapshot,
)
from backend.test_scripts.refusal_tables import Refusal, RefusalTable, assert_refused, edited, refusal_cases
from backend.test_scripts.test_schemas.test_pac_planner_schemas import _available, _compact_pac_request, _failure_result, _finite, _money, _pac_incumbent_result, _pac_no_op_result, _rebalancer_incumbent_result, _rebalancer_no_op_result

_PAC = _pac_incumbent_result()
_PAC_NO_OP = _pac_no_op_result()
_REBALANCER = _rebalancer_incumbent_result()
_REBALANCER_NO_OP = _rebalancer_no_op_result()
_PLAN = _REBALANCER["primary_solution"]
_GHOST = "broker-ghost"
_UNAVAILABLE = {"kind": "unavailable", "reason": "not_applicable"}


def _amounts(at: str, **amounts: str) -> dict[str, Any]:
    """The edit that writes each amount, in EUR, under ``at``."""
    return {f"{at}.{name}": _money(amount) for name, amount in amounts.items()}


def _basis_and_accounting(**amounts: str) -> dict[str, Any]:
    """The totals of the scenario, which a result writes twice and must write the same."""
    return {**_amounts("scenario_basis", **amounts), **_amounts("primary_solution.accounting", **amounts)}


# --- Rows and numbers -------------------------------------------------------------------------------------------------

_SELL, _BUY, _BUY_USD, _BUY_WHOLE = _PLAN["order_rows"]
_USD = "USD"


def _prices(names: tuple[str, ...], **change: Any) -> dict[str, Any]:
    return {f"{name}.{field}": value for name in names for field, value in change.items()}


ROW_TABLES = [
    RefusalTable("validate_positive_value", ExactPrice.model_validate, _BUY["mid_price"], [Refusal("a-price-of-zero", {"value": _finite("0")})], "ExactPrice"),
    RefusalTable(
        "validate_rate",
        ExactFxRate.model_validate,
        _PLAN["conversions"][0]["spot_rate"],
        [Refusal("a-currency-into-itself", {"destination_currency": "EUR"}), Refusal("a-rate-of-zero", {"value": _finite("0")})],
    ),
    RefusalTable("validate_positive_value", ExactEconomicQuantity.model_validate, _SELL["economic_quantity"], [Refusal("nothing-sold", {"value": _finite("0")})], "ExactEconomicQuantity"),
    RefusalTable("validate_positive_value", EstimatedExactRatioQuantity.model_validate, _BUY["economic_quantity"], [Refusal("less-than-nothing-bought", {"value.numerator": "-3"})], "EstimatedExactRatioQuantity"),
    RefusalTable("validate_catalog_ids", PlannerCatalogs.model_validate, _REBALANCER["catalogs"], [Refusal("a-minor-unit-of-zero", {"currencies.0.minor_unit": "0"})]),
    RefusalTable(
        "validate_parts",
        RebalancerUninvestedRow.model_validate,
        _PLAN["uninvested_row"],
        [Refusal("a-part-in-another-currency", {"costs.final_value.currency": _USD})],
    ),
    RefusalTable(
        "validate_order_values",
        PlannerBuyOrderRow.model_validate,
        _BUY,
        [
            Refusal("a-price-in-another-currency", {"mid_price.currency": _USD}),
            Refusal("a-price-for-another-quantity", {"mid_price.quote_base_quantity": "100"}),
            Refusal("charged-below-the-mid-price", {"charge_price.value": _finite("19")}),
            Refusal("a-fee-in-another-currency", {"fee.currency": _USD}),
            Refusal("an-amount-in-another-currency", {"instruction.amount.currency": _USD}),
            Refusal("a-step-in-another-currency", {"instruction.order_amount_step.currency": _USD}),
            Refusal("worth-nothing", {"mid_value": _money("0")}),
            Refusal("a-margin-below-zero", {"execution_margin_cost": _money("-1")}),
        ],
    ),
    RefusalTable(
        "_validate_sell_currencies",
        PlannerSellOrderRow.model_validate,
        _SELL,
        [
            Refusal("a-price-in-another-currency", {"mid_price.currency": _USD}),
            Refusal("a-price-for-another-quantity", {"mid_price.quote_base_quantity": "100"}),
            Refusal("a-gain-in-another-currency-than-its-cost", {"realized_gain.currency": _USD}),
            Refusal(
                "an-amount-in-another-currency",
                {"instruction": {"kind": "monetary_amount", "amount": {"amount": "30", "currency": _USD}, "order_amount_step": {"amount": "0.01", "currency": _USD}}},
            ),
        ],
    ),
    RefusalTable(
        "validate_order_value",
        PlannerSellOrderRow.model_validate,
        _SELL,
        [
            Refusal("sold-above-the-mid-price", {"sell_price.value": _finite("11")}),
            Refusal("a-cost-below-zero", {"cost_basis": _money("-24")}),
            Refusal("worth-nothing", {"mid_value": _money("0")}),
            Refusal("a-margin-below-zero", {"execution_margin_cost": _money("-1")}),
        ],
    ),
    RefusalTable("validate_ledger_identity", PlannerLedgerRow.model_validate, _PLAN["ledger_rows"][0], [Refusal("the-tax-set-aside-left-out-of-the-account", {"final_physical": "5"})]),
    RefusalTable(
        "validate_weights",
        PacExposurePlanRow.model_validate,
        _PAC["primary_solution"]["exposure_rows"][0],
        [
            Refusal("a-target-below-zero", {"target_weight": _finite("-0.1")}),
            Refusal("a-target-over-one", {"target_weight": _finite("1.1")}),
            Refusal("a-weight-below-zero", {"final_weight": _available("-0.1")}),
            Refusal("a-weight-over-one", {"final_weight": _available("1.1")}),
        ],
        "PacExposurePlanRow",
    ),
    RefusalTable(
        "validate_weights",
        RebalancerExposureCategoryRow.model_validate,
        _PLAN["exposure_rows"][0],
        [
            Refusal("a-target-below-zero", {"target_weight": _finite("-0.1")}),
            Refusal("a-target-over-one", {"target_weight": _finite("1.1")}),
            Refusal("a-weight-before-over-one", {"before_weight": _available("1.1")}),
            Refusal("a-weight-after-below-zero", {"final_weight": _available("-0.1")}),
        ],
        "RebalancerExposureCategoryRow",
    ),
    RefusalTable("validate_objective_unit_and_value", ObjectiveStageResult.model_validate, _PLAN["objectives"]["stages"][0], [Refusal("a-score-counted-as-things", {"unit": {"kind": "count"}})]),
    RefusalTable(
        "validate_stage_order",
        PlannerObjectiveResults.model_validate,
        _PLAN["objectives"],
        [
            Refusal("stages-out-of-order", {"stages": lambda stages: stages[::-1]}),
            Refusal("a-place-twice", {"stages.1.ordinal": 1}),
            Refusal("an-objective-twice", {"stages.2.objective_code": "operation_count", "stages.2.unit": {"kind": "count"}}),
        ],
        "objectives",
    ),
    RefusalTable("validate_cash", PlannerCurrencyCash.model_validate, _PLAN["plan_accounts"]["cash_by_currency"][0], [Refusal("an-amount-in-another-currency", {"initial.currency": _USD})]),
    RefusalTable(
        "validate_accounts",
        PlannerPlanAccounts.model_validate,
        _PLAN["plan_accounts"],
        [
            Refusal("an-amount-in-another-currency", {"final_cash.currency": _USD}),
            Refusal("a-wealth-below-zero", {"initial_wealth": _money("-200"), "final_wealth": _money("-201.43")}),
            Refusal("a-fee-below-zero", {"money_lost.buy_fees": _money("-1"), "final_wealth": _money("199.57")}),
        ],
    ),
    RefusalTable(
        "validate_score",
        RebalancerScoreSummary.model_validate,
        _PLAN["score"],
        [
            Refusal("a-distance-that-weighs-nothing", {"distance_weight": _finite("0"), "plan_score": _money("1.43")}),
            Refusal("a-distance-below-zero", {"distance_per_wealth": _money("-1"), "plan_score": _money("0.43")}),
            Refusal("a-deviation-over-one", {"largest_deviation_before": _finite("1.2")}),
            Refusal("a-deviation-below-zero", {"largest_deviation_after": _finite("-0.05")}),
        ],
    ),
    RefusalTable(
        "validate_objective_unit",
        SolverStageEvidence.model_validate,
        _REBALANCER["solver_evidence"]["stages"][0],
        [
            Refusal("a-score-counted-as-things", {"unit": {"kind": "count"}}),
            *(Refusal(f"finished-without-{name}", {name: None}) for name in ("primal", "dual", "absolute_gap", "relative_gap")),
            Refusal("a-gap-smaller-than-the-difference", {"dual": "1"}),
        ],
    ),
    RefusalTable(
        "validate_stage_order",
        ReportedFloatingSolverEvidence.model_validate,
        _REBALANCER["solver_evidence"],
        [
            Refusal("stages-out-of-order", {"stages": lambda stages: stages[::-1]}),
            Refusal("a-place-twice", {"stages.1.ordinal": 1}),
            Refusal("an-objective-twice", {"stages.2.objective_code": "operation_count", "stages.2.unit": {"kind": "count"}}),
        ],
        "evidence",
    ),
]

# --- Previews ---------------------------------------------------------------------------------------------------------

_LEVELS = {name: _finite("1") for name in ("cost_aware", "balanced", "faithful")}
_INPUT_ISSUE = _failure_result("PAC", "needs_input")["issues"][0]
_LIMIT_ISSUE = {**_INPUT_ISSUE, "code": "allocation.bound_min_above_max", "kind": "invalid"}
_PREVIEW = {
    "operation": "preview",
    "result_state": "preview_ready",
    "availability": "ready",
    "snapshot": _REBALANCER["snapshot"],
    "valuation_currency": "EUR",
    "total": _money("200"),
    "issues": [],
    "limit_problems": [_LIMIT_ISSUE],
    "fidelity_level_weights": _LEVELS,
}
_REBALANCER_PREVIEW = {
    **_PREVIEW,
    "items": [
        {"kind": "asset", "asset_id": "asset-a", "value": _money("150"), "weight": _finite("0.75")},
        {"kind": "other_cash", "value": _money("50"), "weight": _finite("0.25")},
    ],
    "positions": [{"holding_id": "holding-a", "unrealized_gain": {"kind": "available", "value": _money("12")}}],
}

PREVIEW_TABLES = [
    RefusalTable("validate_positive", FidelityLevelWeights.model_validate, _LEVELS, [Refusal(f"{level}-at-zero", {level: _finite("0")}) for level in _LEVELS]),
    RefusalTable(
        "validate_controlling_issue",
        PlannerPreviewNeedsInputResult.model_validate,
        {"operation": "preview", "result_state": "preview_needs_input", "availability": "needs_input", "snapshot": _REBALANCER["snapshot"], "issues": [_INPUT_ISSUE]},
        [Refusal("nothing-is-missing", {"issues.0.kind": "invalid"}), Refusal("what-is-missing-is-only-a-warning", {"issues.0.severity": "warning"})],
    ),
    RefusalTable(
        "validate_total",
        PacPreviewReadyResult.model_validate,
        _PREVIEW,
        [
            Refusal("ready-with-an-error", {"issues": [_INPUT_ISSUE]}),
            Refusal("a-limit-problem-about-something-else", {"limit_problems": [_INPUT_ISSUE]}),
            Refusal("a-total-in-another-currency", {"total": _money("200", _USD)}),
            Refusal("a-total-below-zero", {"total": _money("-1")}),
        ],
    ),
    RefusalTable(
        "validate_items",
        RebalancerPreviewReadyResult.model_validate,
        _REBALANCER_PREVIEW,
        [
            Refusal("a-total-of-zero", {"total": _money("0"), "items": []}),
            Refusal("an-item-in-another-currency", {"items.0.value.currency": _USD}),
            Refusal("a-gain-in-another-currency", {"positions.0.unrealized_gain.value.currency": _USD}),
            Refusal("a-weight-that-is-not-the-value-over-the-total", {"items.0.weight": _finite("0.7")}),
        ],
    ),
]

# --- Whole solutions --------------------------------------------------------------------------------------------------

SOLUTION_TABLES = [
    RefusalTable(
        "validate_pac_rows",
        PacIncumbentSolution.model_validate,
        _PAC["primary_solution"],
        [Refusal("an-asset-held-before", {"asset_rows.0.before_value": _money("5")}), Refusal("a-sale", {"asset_rows.0.sell_mid_value": _money("5")})],
    ),
    RefusalTable("_validate_no_op_common", PacNoOpSolution.model_validate, _PAC_NO_OP["primary_solution"], [Refusal("nothing-done-and-something-rounded", {"accounting.rounding_delta": _money("0.01")})]),
    RefusalTable(
        "_validate_pac_no_op",
        PacNoOpSolution.model_validate,
        _PAC_NO_OP["primary_solution"],
        [Refusal("nothing-done-and-something-invested", {"accounting.final_invested": _money("1"), "plan_accounts.final_cash": _money("4")})],
    ),
    RefusalTable(
        "_validate_rebalancer_no_op",
        RebalancerNoOpSolution.model_validate,
        _REBALANCER_NO_OP["primary_solution"],
        [Refusal("nothing-done-and-more-invested", {"accounting.final_invested": _money("160"), "plan_accounts.final_cash": _money("40")})],
    ),
]

# --- Whole results ----------------------------------------------------------------------------------------------------


def _at_plan(edit: dict[str, Any]) -> dict[str, Any]:
    return {f"primary_solution.{path}": value for path, value in edit.items()}


# The plan with «all the cash» as an item of target zero: before the plan it is the 50 EUR of the uninvested row's cash.
_ALL_THE_CASH = edited(
    _REBALANCER,
    _at_plan(
        {
            "other_cash_row": {
                **{name: _money(value) for name, value in (("before_value", "50"), ("target_value", "0"), ("final_value", "0"), ("residual", "0"))},
                **{name: _finite(value) for name, value in (("before_weight", "0.25"), ("target_weight", "0"), ("final_weight", "0"))},
                "minimum": None,
                "maximum": None,
            },
            "score.largest_deviation_before": _finite("0.25"),
            "score.largest_deviation_before_item": {"kind": "other_cash"},
        }
    ),
)
# The money lost below zero by a rounding of −2 EUR, with every total that reads it.
_A_LOSS_BELOW_ZERO = {
    "accounting.rounding_delta": _money("-2"),
    "accounting.free_cash": _money("5.57"),
    "plan_accounts.money_lost.rounding": _money("-2"),
    "plan_accounts.final_wealth": _money("200.57"),
    "plan_accounts.final_cash": _money("5.57"),
    "cash_rows.0.final_value": _money("5.57"),
    "cash_rows.0.final_weight": _finite("0.02785"),
    "cash_rows.0.residual": _money("-4.43"),
    **{f"uninvested_row.{part}final_value": _money("-0.57") for part in ("", "costs.")},
    **{f"uninvested_row.{part}final_weight": _finite("-0.00285") for part in ("", "costs.")},
    "score.wealth_loss": _money("-0.57"),
    "score.plan_score": _money("0.271949"),
}

RESULT_TABLES = [
    RefusalTable(
        "_validate_result_catalogs",
        RebalancerPlannerReadyIncumbentResult.model_validate,
        _REBALANCER,
        [Refusal("rows-miscounted", {"scenario_basis.counts.assets": 5}), Refusal("a-valuation-currency-not-in-the-catalogue", {"scenario_basis.valuation_currency": "GBP"})],
    ),
    RefusalTable(
        "_validate_scenario_basis_financials",
        RebalancerPlannerReadyIncumbentResult.model_validate,
        _REBALANCER,
        [
            Refusal("a-total-in-another-currency", {"scenario_basis.current_invested.currency": _USD}),
            Refusal("a-total-below-zero", _amounts("scenario_basis", trapped_funding="-10", reachable_funding="60", fixed_reference="210")),
            Refusal("a-wealth-in-another-currency", {"scenario_basis.initial_wealth.currency": _USD}),
            Refusal("a-selection-that-is-not-its-parts", _amounts("scenario_basis", trapped_funding="10")),
            Refusal("a-reference-that-is-not-its-parts", _amounts("scenario_basis", fixed_reference="190")),
        ],
        "rebalancer",
    ),
    RefusalTable(
        "_validate_scenario_basis_financials",
        PacPlannerReadyIncumbentResult.model_validate,
        _PAC,
        [Refusal("something-held-before", _amounts("scenario_basis", current_invested="5", fixed_reference="15", initial_wealth="15"))],
        "pac",
    ),
    RefusalTable("_validate_solver_units", RebalancerPlannerReadyIncumbentResult.model_validate, _REBALANCER, [Refusal("a-score-in-another-currency", {"solver_evidence.stages.0.unit.currency_code": _USD})]),
    RefusalTable(
        "_validate_basis_solution",
        RebalancerPlannerReadyIncumbentResult.model_validate,
        _REBALANCER,
        [Refusal("another-wealth-before-the-plan", _amounts("primary_solution.plan_accounts", initial_wealth="201", final_wealth="199.57", final_cash="4.57"))],
    ),
    RefusalTable(
        "_validate_ready_solution",
        RebalancerPlannerReadyIncumbentResult.model_validate,
        _REBALANCER,
        [
            Refusal("an-asset-with-no-row", _at_plan({"asset_rows": lambda rows: rows[:-1]})),
            Refusal("the-ledger-of-an-unknown-broker", _at_plan({"ledger_rows.2.broker_id": _GHOST})),
            Refusal("a-deposit-at-an-unknown-broker", _at_plan({"funding_actions.0.destination_broker_id": _GHOST})),
            Refusal("a-conversion-at-an-unknown-broker", _at_plan({"conversions.0.broker_id": _GHOST})),
            Refusal("an-order-at-an-unknown-broker", _at_plan({"order_rows.0.broker_id": _GHOST})),
            Refusal("an-order-of-an-unknown-asset", _at_plan({"order_rows.0.asset_id": "asset-ghost"})),
            Refusal("a-currency-not-in-the-catalogue", _at_plan({"asset_type_tax_rows.0.tax.currency": "CHF"})),
        ],
    ),
    RefusalTable(
        "_validate_rebalancer_references",
        RebalancerPlannerReadyIncumbentResult.model_validate,
        _REBALANCER,
        [Refusal("a-tax-set-aside-at-an-unknown-broker", _at_plan({"tax_reserves": [{"broker_id": _GHOST, "amount": {"amount": "1", "currency": "EUR"}}]}))],
    ),
    RefusalTable(
        "_validate_solution_financials",
        RebalancerPlannerReadyIncumbentResult.model_validate,
        _REBALANCER,
        [Refusal("a-cost-below-zero", _at_plan({"costs.buy_fees": _money("-1")})), Refusal("an-objective-in-another-currency", _at_plan({"objectives.stages.0.unit.currency_code": _USD}))],
    ),
    RefusalTable(
        "_validate_accounting_summary",
        RebalancerPlannerReadyIncumbentResult.model_validate,
        _REBALANCER,
        [Refusal("less-than-nothing-invested", _at_plan({"accounting.final_invested": _money("-5"), "accounting.free_cash": _money("203.57"), "plan_accounts.final_cash": _money("203.57")}))],
    ),
    RefusalTable(
        "_validate_rebalancer_item_row",
        RebalancerPlannerReadyIncumbentResult.model_validate,
        _REBALANCER,
        [
            Refusal("a-target-over-one", _at_plan({"asset_rows.0.target_weight": _finite("1.25"), **_amounts("asset_rows.0", target_value="250", residual="-200")})),
            Refusal("a-value-before-below-zero", _at_plan({"asset_rows.0.before_weight": _finite("-0.4"), **_amounts("asset_rows.0", before_value="-80", sell_mid_value="0", buy_mid_value="130")})),
            Refusal("a-value-after-below-zero", _at_plan({"asset_rows.0.final_weight": _finite("-0.25"), **_amounts("asset_rows.0", final_value="-50", residual="-100", sell_mid_value="130")})),
            Refusal("bought-for-less-than-nothing", _at_plan(_amounts("asset_rows.0", buy_mid_value="-30", sell_mid_value="0"))),
            Refusal("a-value-after-that-is-not-its-steps", _at_plan(_amounts("asset_rows.0", buy_mid_value="5"))),
        ],
    ),
    RefusalTable(
        "_validate_rebalancer_items",
        RebalancerPlannerReadyIncumbentResult.model_validate,
        _REBALANCER,
        [
            Refusal("targets-that-do-not-make-the-whole", _at_plan({"asset_rows.0.target_weight": _finite("0.5"), **_amounts("asset_rows.0", target_value="100", residual="-50")})),
            Refusal("more-held-before-than-invested", _at_plan({"asset_rows.0.before_weight": _finite("0.45"), **_amounts("asset_rows.0", before_value="90", sell_mid_value="40")})),
            Refusal("more-held-after-than-invested", _at_plan({"asset_rows.0.final_weight": _finite("0.3"), **_amounts("asset_rows.0", final_value="60", residual="10", sell_mid_value="20")})),
        ],
        "rebalancer",
    ),
    RefusalTable(
        "_validate_rebalancer_items",
        PacPlannerReadyIncumbentResult.model_validate,
        _PAC,
        [
            Refusal(
                "a-purchase-on-a-reference-of-zero",
                {**_basis_and_accounting(reachable_funding="0", trapped_funding="10", fixed_reference="0"), **_at_plan({"accounting.final_invested": _money("0"), "plan_accounts.final_cash": _money("10")})},
            )
        ],
        "pac",
    ),
    RefusalTable(
        "_validate_rebalancer_uninvested",
        RebalancerPlannerReadyIncumbentResult.model_validate,
        _REBALANCER,
        [
            Refusal("a-weight-that-is-not-the-value-over-the-wealth", _at_plan({"uninvested_row.before_weight": _finite("0.5"), "uninvested_row.untargeted_cash.before_weight": _finite("0.5")})),
            Refusal("costs-below-zero", _at_plan(_A_LOSS_BELOW_ZERO)),
        ],
    ),
    RefusalTable(
        "_validate_other_cash",
        RebalancerPlannerReadyIncumbentResult.model_validate,
        _ALL_THE_CASH,
        [Refusal("another-cash-than-the-uninvested-row", _at_plan({"other_cash_row.before_value": _money("40"), "other_cash_row.before_weight": _finite("0.2")}))],
    ),
    RefusalTable(
        "_validate_rebalancer_score",
        RebalancerPlannerReadyIncumbentResult.model_validate,
        _REBALANCER,
        [
            Refusal(
                "a-loss-that-is-not-the-wealth-lost",
                _at_plan(
                    {
                        **_amounts("uninvested_row", **{"costs.final_value": "2.43", "untargeted_cash.final_value": "-1"}),
                        "uninvested_row.costs.final_weight": _finite("0.01215"),
                        "uninvested_row.untargeted_cash.final_weight": _finite("-0.005"),
                        **_amounts("score", wealth_loss="2.43", plan_score="3.271949"),
                        "objectives.stages.0.value": _finite("3.271949"),
                    }
                ),
            )
        ],
    ),
    RefusalTable(
        "_validate_rebalancer_exposure",
        RebalancerPlannerReadyIncumbentResult.model_validate,
        _REBALANCER,
        [Refusal("targets-that-do-not-make-the-whole", _at_plan({"exposure_rows.0.target_weight": _finite("0.9")}))],
    ),
    RefusalTable(
        "_validate_exposure_projection",
        PacPlannerReadyIncumbentResult.model_validate,
        _PAC,
        [Refusal("targets-that-do-not-make-the-whole", _at_plan({"exposure_rows.0.target_weight": _finite("0.5")}))],
    ),
    RefusalTable(
        "validate_weight_availability",
        PacPlannerReadyIncumbentResult.model_validate,
        _PAC,
        [
            Refusal("weights-that-do-not-make-the-whole", _at_plan({"exposure_rows.0.final_weight": _available("0.5")})),
        ],
        "invested",
    ),
    RefusalTable(
        "validate_weight_availability",
        lambda weights: validate_weight_availability(TypeAdapter(list[ExactNumberAvailability]).validate_python(weights), Fraction(100), "invested_total_zero", "final"),
        [_available("1"), _available("0")],
        [Refusal("no-weight-on-something-invested", {"1": _UNAVAILABLE})],  # the others make the whole without it
        "rows",
        raises=ValueError,
    ),
    RefusalTable(
        "validate_weight_availability",
        PacPlannerReadyNoOpResult.model_validate,
        _PAC_NO_OP,
        [
            Refusal("a-weight-on-nothing-invested", _at_plan({"exposure_rows.0.final_weight": _available("1")})),
            Refusal("no-weight-for-another-reason", _at_plan({"exposure_rows.0.final_weight": _UNAVAILABLE})),
        ],
        "nothing-invested",
    ),
]

# --- The rates a request declares ---------------------------------------------------------------------------------------

REQUEST_TABLES = [
    RefusalTable(
        "_validate_fx_rate_pair_keys",
        PacPlannerRequest.model_validate,
        _compact_pac_request(),
        [
            Refusal("a-pair-in-small-letters", {"fx_rates": {"eur/usd": "1.10"}}),
            Refusal("a-pair-upside-down", {"fx_rates": {"USD/EUR": "0.90"}}, rule="planner_canonical_fx_pair"),
        ],
    ),
]

# --- The portfolio facts a draft copies -------------------------------------------------------------------------------

_WEIGHT = {
    "weight_id": "weight-a",
    "asset_id": "asset-a",
    "held": True,
    "weight": "0.6",
    "valuation_source": "MARKET_PRICE",
    "valuation_reference_date": "2026-01-10",
    "valuation_days_before_requested": 0,
    "valuation_stale": False,
}
_DISTRIBUTION = {
    "status": "complete",
    "method": "portfolio_engine_market_value",
    "rounding": "largest_remainder",
    "weight_quantum": "0.0001",
    "as_of": "2026-01-10",
    "provenance_id": "prov-portfolio",
    "rows": [_WEIGHT, {**_WEIGHT, "weight_id": "weight-b", "asset_id": "asset-b", "weight": "0.4"}],
}
_NO_CLOCK = "2026-01-10T12:00:00"

SOURCE_TABLES = [
    RefusalTable(
        "validate_generated_at",
        PortfolioPlannerSourceSnapshot.model_validate,
        {"as_of": "2026-01-10", "target_currency": "EUR", "generated_at": f"{_NO_CLOCK}Z"},
        [Refusal("no-timezone", {"generated_at": _NO_CLOCK})],
        loc=("generated_at",),
    ),
    RefusalTable(
        "validate_captured_at",
        PortfolioPlannerSourceProvenance.model_validate,
        {"provenance_id": "prov-portfolio", "kind": "domain_copy", "domain": "portfolio", "source_ref": "sample", "source_label": None, "captured_at": f"{_NO_CLOCK}Z"},
        [Refusal("no-timezone", {"captured_at": _NO_CLOCK})],
        loc=("captured_at",),
    ),
    RefusalTable("validate_weight_quantum", PortfolioPlannerCurrentWeight.model_validate, _WEIGHT, [Refusal("finer-than-the-step", {"weight": "0.60001"})], loc=("weight",)),
    RefusalTable(
        "validate_weights",
        PortfolioPlannerCurrentDistribution.model_validate,
        _DISTRIBUTION,
        [
            Refusal("an-asset-twice", {"rows.1.asset_id": "asset-a"}),
            Refusal("complete-with-a-weight-missing", {"rows.0.weight": "1", "rows.1.weight": None}),
            Refusal("weights-that-do-not-make-the-whole", {"rows.1.weight": "0.3"}),
            Refusal("incomplete-with-weights", {"status": "incomplete"}),
        ],
        "PortfolioPlannerCurrentDistribution",
    ),
    RefusalTable(
        "_validate_canonical_fx_pair",
        PortfolioPlannerSourceRequest.model_validate,
        {"as_of": "2026-09-16", "target_currency": "EUR", "requested_sections": ["fx_quotes"], "broker_ids": [1], "asset_ids": [2], "fx_pairs": ["EUR/USD"]},
        [
            Refusal("a-pair-that-is-a-number", {"fx_pairs.0": 7}),
            Refusal("one-currency-alone", {"fx_pairs.0": "EURUSD"}),
            Refusal("a-pair-upside-down", {"fx_pairs.0": "USD/EUR"}),
        ],
        loc=("fx_pairs", 0),
    ),
    RefusalTable(
        "validate_param_names",
        PortfolioPlannerSourceIssue.model_validate,
        {"code": "allocation.wac_missing", "kind": "missing", "severity": "warning", "path": {"kind": "root"}, "params": [{"kind": "text", "name": "asset", "value": "a"}, {"kind": "text", "name": "broker", "value": "b"}]},
        [Refusal("a-name-twice", {"params.1.name": "asset"})],
        loc=("params",),
    ),
]


@pytest.mark.parametrize(("table", "case"), refusal_cases([*REQUEST_TABLES, *SOURCE_TABLES, *ROW_TABLES, *PREVIEW_TABLES, *SOLUTION_TABLES, *RESULT_TABLES]))
def test_a_planner_answer_that_does_not_add_up_is_refused(table, case):
    assert_refused(table, case)
