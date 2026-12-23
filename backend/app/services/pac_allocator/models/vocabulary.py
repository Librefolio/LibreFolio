"""The closed vocabularies of the exact planner domain."""

from __future__ import annotations

from typing import Literal

type PlannerProduct = Literal["pac", "rebalancer"]
type PlannerPolicy = Literal["proportional", "min_fragmentation", "invest_only", "invest_and_sell"]
type IdentityKind = Literal["domain", "manual"]
type ConversionMode = Literal["manual", "automatic"]
type ProvenanceKind = Literal["manual", "domain_copy"]
type CapabilityKind = Literal["whole_quantity", "monetary_amount"]
type OrderSide = Literal["buy", "sell"]
type OrderMinimumKind = Literal["none", "whole_quantity", "monetary_amount"]
type OrderCapKind = Literal["quantity", "notional"]
type ConstraintPhase = Literal["normalization", "exact", "solver", "publication"]
type ConstraintEnforcement = Literal["normalizer", "exact_only", "solver_and_exact", "publication_gate"]
type ObjectiveSense = Literal["min"]
type DecisionFamily = Literal["funding_transfer", "fx_debit", "buy_quantum", "sell_quantum", "broker_transfer", "tax_share"]
type DecisionMode = Literal["disabled", "mutable", "frozen_exact", "additive_only"]
type ExactPolicyPurpose = Literal["primary", "deployment"]
type ExactUnitKind = Literal["boolean", "count", "ratio", "asset_quantity", "native_money", "valuation_money", "valuation_money_squared", "ordinal_penalty", "minor_units", "canonical_key"]
type ExactObjectiveCode = Literal[
    "fixed_l2",
    "shortfall",
    # The Rebalancer (B1 of project 67, specifica §6): one score J, or the chain distance then money lost.
    "plan_score",
    "target_distance",
    "wealth_loss",
    "operation_count",
    # Only where a declared tax may be set aside in more than one cell (plan §9.16 of release 1.5).
    "reserve_outside_sales",
    "explicit_cost",
    "incremental_cost",
    "split_asset_count",
    "active_order_rows",
    "incremental_order_rows",
    "route_priority",
]
type ExactConstraintCode = Literal[
    "SELECTED_WITHIN_AVAILABLE",
    "FUNDING_WITHIN_SELECTED",
    "FUNDING_SOURCE_CONSERVATION",
    "FUNDING_NO_OPPOSITE_LANES",
    "NO_SELF_TRANSFER",
    "ROUTE_DECLARED",
    "NO_DOUBLE_COUNT",
    "FX_DEBIT_CREDIT_COUPLED",
    "FX_CREDIT_POSITIVE",
    "FX_RATE_ORDER_SAFE",
    "FX_SOURCE_CASH",
    "FX_NATIVE_QUANTUM",
    "FX_NO_RELAY",
    "TRANSFER_NO_RELAY",
    "ENTRY_VALUE_WITHIN_LIMITS",
    "ORDER_QUANTIZED",
    "ORDER_MIN_IF_ACTIVE",
    "ORDER_CAP",
    "ORDER_SIDE_ALLOWED",
    "NO_IMPLICIT_ROUTE",
    "SPENDABLE_CASH_NONNEGATIVE",
    "PHYSICAL_CASH_RECONCILED",
    "COST_NOT_INVESTMENT",
    "SELL_POSTED_ONCE",
    "ROUNDING_BOUND",
    "ACCOUNTING_IDENTITY",
    "FINAL_QUANTITY_NONNEGATIVE",
    "FINAL_VALUE_NONNEGATIVE",
    "SELL_WITHIN_INVENTORY",
    "TAX_SHARES_COVER",
    "TAX_SHARE_WITHIN_GAINS",
    "BUY_DEBIT_POSITIVE",
    "SELL_CREDIT_POSITIVE",
    "NO_ASSET_BUY_AND_SELL",
    "NO_SHORT_OR_LEVERAGE",
    "REBALANCER_NONEMPTY",
]
type LedgerPostingDirection = Literal["credit", "debit"]
type LedgerPostingFamily = Literal[
    "initial_selected",
    "funding_in",
    "funding_out",
    "fx_debit",
    "fx_credit",
    "buy_debit",
    "gross_sell_credit",
    "buy_fee",
    "sell_fee",
    "foreign_withholding_tax",
    "broker_withheld_tax",
    "self_reserved_tax",
    "transfer_in",
    "transfer_out",
]
