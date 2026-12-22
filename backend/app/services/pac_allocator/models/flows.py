"""Exact money flows of a replayed plan: postings and the funding, FX, order and Broker ledger evaluations."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from backend.app.services.pac_allocator.models.decisions import EntityRef
from backend.app.services.pac_allocator.models.validation import _require_canonical_tuple, _require_currency, _require_nonnegative, _require_positive, _require_text
from backend.app.services.pac_allocator.models.vocabulary import CapabilityKind, LedgerPostingDirection, LedgerPostingFamily, OrderSide
from backend.app.services.pac_allocator.numeric import ExactRatio


@dataclass(frozen=True, slots=True)
class ExactLedgerPosting:
    posting_id: str
    family: LedgerPostingFamily
    direction: LedgerPostingDirection
    broker_id: str
    currency: str
    entity_refs: tuple[EntityRef, ...]
    exact_amount: ExactRatio
    posted_amount: ExactRatio
    quantum: ExactRatio | None
    rounding_delta: ExactRatio

    def __post_init__(self) -> None:
        _require_text(self.posting_id, "posting_id")
        _require_text(self.broker_id, "posting broker_id")
        _require_currency(self.currency, "posting currency")
        _require_canonical_tuple(
            self.entity_refs,
            lambda item: (item.kind, item.entity_id),
            "posting entity_refs",
        )
        _require_nonnegative(self.exact_amount, "posting exact_amount")
        _require_nonnegative(self.posted_amount, "posting posted_amount")
        if self.rounding_delta != self.posted_amount - self.exact_amount:
            raise ValueError("posting rounding_delta must equal posted minus exact")
        if self.quantum is None:
            if self.rounding_delta != ExactRatio(0):
                raise ValueError("unrounded postings must have zero rounding delta")
        else:
            _require_positive(self.quantum, "posting quantum")

    @property
    def accounting_rounding_adjustment(self) -> ExactRatio:
        """Return the debit-positive contribution used by ``A_round``."""
        if self.direction == "debit":
            return self.rounding_delta
        return -self.rounding_delta


@dataclass(frozen=True, slots=True)
class ExactFundingTransferEvaluation:
    decision_id: str
    route_id: str
    source_kind: Literal["existing_cash", "contribution"]
    source_id: str
    destination_broker_id: str
    currency: str
    quanta: int
    amount: ExactRatio

    def __post_init__(self) -> None:
        _require_text(self.decision_id, "funding decision_id")
        _require_text(self.route_id, "funding route_id")
        _require_text(self.source_id, "funding source_id")
        _require_text(self.destination_broker_id, "funding destination_broker_id")
        _require_currency(self.currency, "funding currency")
        if isinstance(self.quanta, bool) or not isinstance(self.quanta, int) or self.quanta < 0:
            raise ValueError("funding quanta must be a nonnegative integer")
        _require_nonnegative(self.amount, "funding amount")


@dataclass(frozen=True, slots=True)
class ExactFundingSourceEvaluation:
    source_kind: Literal["existing_cash", "contribution"]
    source_id: str
    source_broker_id: str | None
    currency: str
    selected: ExactRatio
    transferred: ExactRatio
    remaining: ExactRatio
    structurally_reachable_amount: ExactRatio
    structurally_trapped_amount: ExactRatio

    def __post_init__(self) -> None:
        _require_text(self.source_id, "funding source_id")
        _require_currency(self.currency, "funding source currency")
        _require_nonnegative(self.selected, "selected funding")
        _require_nonnegative(self.transferred, "transferred funding")
        if self.remaining != self.selected - self.transferred:
            raise ValueError("funding remaining must reconcile selected and transferred")
        _require_nonnegative(self.structurally_reachable_amount, "structurally_reachable_amount")
        _require_nonnegative(self.structurally_trapped_amount, "structurally_trapped_amount")
        # `remaining` may go negative on an overcommitted source (transferred >
        # selected, flagged separately by FUNDING_WITHIN_SELECTED); the reachable/
        # trapped split is always nonnegative, so it reconciles against the
        # nonnegative floor of `remaining`, not `remaining` itself.
        if self.structurally_reachable_amount + self.structurally_trapped_amount != max(self.remaining, ExactRatio(0)):
            raise ValueError("structurally reachable and trapped amounts must reconcile with remaining funding")


@dataclass(frozen=True, slots=True)
class ExactFxEvaluation:
    decision_id: str
    broker_id: str
    source_currency: str
    destination_currency: str
    quanta: int
    source_debit: ExactRatio
    approved_rate: ExactRatio
    effective_rate: ExactRatio
    exact_destination_credit: ExactRatio
    posted_destination_credit: ExactRatio
    spread_loss: ExactRatio

    def __post_init__(self) -> None:
        _require_text(self.decision_id, "FX decision_id")
        _require_text(self.broker_id, "FX broker_id")
        _require_currency(self.source_currency, "FX source_currency")
        _require_currency(self.destination_currency, "FX destination_currency")
        if self.source_currency == self.destination_currency:
            raise ValueError("FX evaluation must be nonidentity")
        if isinstance(self.quanta, bool) or not isinstance(self.quanta, int) or self.quanta < 0:
            raise ValueError("FX quanta must be a nonnegative integer")
        for field, value in (
            ("source_debit", self.source_debit),
            ("exact_destination_credit", self.exact_destination_credit),
            ("posted_destination_credit", self.posted_destination_credit),
            ("spread_loss", self.spread_loss),
        ):
            _require_nonnegative(value, field)
        _require_positive(self.approved_rate, "approved_rate")
        _require_positive(self.effective_rate, "effective_rate")
        if self.effective_rate > self.approved_rate:
            raise ValueError("effective FX rate cannot exceed approved rate")


@dataclass(frozen=True, slots=True)
class ExactOrderEvaluation:
    decision_id: str
    route_id: str
    side: OrderSide
    broker_id: str
    asset_id: str
    capability_kind: CapabilityKind
    native_currency: str
    source_currency: str
    source_quote_base_quantity: ExactRatio
    quanta: int
    order_measure: ExactRatio
    economic_quantity: ExactRatio
    source_unit_price: ExactRatio
    mid_unit_price: ExactRatio
    execution_unit_price: ExactRatio
    exact_cash_amount: ExactRatio
    posted_cash_amount: ExactRatio
    exact_fee: ExactRatio
    posted_fee: ExactRatio
    mid_value: ExactRatio
    execution_margin_loss: ExactRatio
    # A sale only (zero on a purchase). The cost and the gain, negative for a loss, in the valuation currency, exact: the taxes
    # are counted there. ``exact_foreign_withholding`` and ``exact_tax`` too; the posted ones are in the native currency.
    cost_basis: ExactRatio
    realized_gain: ExactRatio
    exact_foreign_withholding: ExactRatio
    posted_foreign_withholding: ExactRatio
    exact_tax: ExactRatio
    posted_tax: ExactRatio
    withholding_kind: Literal["broker_withheld", "self_reserved"] | None

    def __post_init__(self) -> None:
        _require_text(self.decision_id, "order decision_id")
        _require_text(self.route_id, "order route_id")
        _require_text(self.broker_id, "order broker_id")
        _require_text(self.asset_id, "order asset_id")
        _require_currency(self.native_currency, "order native_currency")
        _require_currency(self.source_currency, "order source_currency")
        if isinstance(self.quanta, bool) or not isinstance(self.quanta, int) or self.quanta <= 0:
            raise ValueError("active order quanta must be a positive integer")
        for field, value in (
            ("order_measure", self.order_measure),
            ("economic_quantity", self.economic_quantity),
            (
                "source_quote_base_quantity",
                self.source_quote_base_quantity,
            ),
            ("source_unit_price", self.source_unit_price),
            ("mid_unit_price", self.mid_unit_price),
            ("execution_unit_price", self.execution_unit_price),
            ("exact_cash_amount", self.exact_cash_amount),
            ("posted_cash_amount", self.posted_cash_amount),
            ("exact_fee", self.exact_fee),
            ("posted_fee", self.posted_fee),
            ("mid_value", self.mid_value),
            ("execution_margin_loss", self.execution_margin_loss),
            ("cost_basis", self.cost_basis),
            ("exact_foreign_withholding", self.exact_foreign_withholding),
            ("posted_foreign_withholding", self.posted_foreign_withholding),
            ("exact_tax", self.exact_tax),
            ("posted_tax", self.posted_tax),
        ):
            _require_nonnegative(value, field)
        _require_positive(
            self.source_quote_base_quantity,
            "source_quote_base_quantity",
        )
        if self.side == "buy":
            if self.mid_unit_price > self.execution_unit_price:
                raise ValueError("BUY execution price cannot be below mid")
            if any(
                value != ExactRatio(0)
                for value in (
                    self.cost_basis,
                    self.realized_gain,
                    self.exact_foreign_withholding,
                    self.posted_foreign_withholding,
                    self.exact_tax,
                    self.posted_tax,
                )
            ):
                raise ValueError("BUY evaluations cannot carry SELL tax values")
            if self.withholding_kind is not None:
                raise ValueError("BUY evaluations cannot carry withholding")
        elif self.execution_unit_price > self.mid_unit_price:
            raise ValueError("SELL execution price cannot exceed mid")
        elif self.withholding_kind is None:
            raise ValueError("SELL evaluations require withholding kind")


@dataclass(frozen=True, slots=True)
class ExactBrokerLedgerEvaluation:
    broker_id: str
    currency: str
    initial_selected: ExactRatio
    funding_in: ExactRatio
    funding_out: ExactRatio
    fx_debit: ExactRatio
    fx_credit: ExactRatio
    buy_debit: ExactRatio
    gross_sell_credit: ExactRatio
    buy_fees: ExactRatio
    sell_fees: ExactRatio
    broker_withheld_tax: ExactRatio
    self_reserved_tax: ExactRatio
    raw_rounding_delta: ExactRatio
    accounting_rounding_adjustment: ExactRatio
    final_spendable: ExactRatio
    final_physical: ExactRatio
    # A2 (project 67): money moved between Brokers, exact both ways. Defaults keep every hand-built row valid.
    transfer_in: ExactRatio = ExactRatio(0)
    transfer_out: ExactRatio = ExactRatio(0)
    # PN-C2: what a foreign source kept of a sale's gain; it never reaches the cell, so it is in neither balance.
    foreign_withholding_tax: ExactRatio = ExactRatio(0)

    def __post_init__(self) -> None:
        _require_text(self.broker_id, "ledger broker_id")
        _require_currency(self.currency, "ledger currency")
        for field in (
            "initial_selected",
            "funding_in",
            "funding_out",
            "fx_debit",
            "fx_credit",
            "buy_debit",
            "gross_sell_credit",
            "buy_fees",
            "sell_fees",
            "broker_withheld_tax",
            "self_reserved_tax",
            "transfer_in",
            "transfer_out",
            "foreign_withholding_tax",
        ):
            _require_nonnegative(getattr(self, field), field)
        expected_spendable = (
            self.initial_selected + self.funding_in + self.fx_credit + self.gross_sell_credit + self.transfer_in - self.funding_out - self.fx_debit - self.buy_debit - self.buy_fees - self.sell_fees - self.foreign_withholding_tax - self.broker_withheld_tax - self.self_reserved_tax - self.transfer_out
        )
        if self.final_spendable != expected_spendable:
            raise ValueError("ledger final_spendable does not reconcile")
        if self.final_physical != self.final_spendable + self.self_reserved_tax:
            raise ValueError("ledger final_physical does not reconcile")
