"""Exact input facts: money, assets, brokers, holdings, cash, routes and transfer lanes."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from backend.app.services.pac_allocator.models.validation import _require_canonical_tuple, _require_currency, _require_nonnegative, _require_positive, _require_text, _require_unique_values, _require_unit_interval
from backend.app.services.pac_allocator.models.vocabulary import CapabilityKind, ConversionMode, IdentityKind, OrderCapKind, OrderMinimumKind, OrderSide, ProvenanceKind
from backend.app.services.pac_allocator.numeric import ExactRatio


@dataclass(frozen=True, slots=True)
class ExactMoney:
    amount: ExactRatio
    currency: str

    def __post_init__(self) -> None:
        _require_currency(self.currency)


@dataclass(frozen=True, slots=True)
class ExactSnapshot:
    snapshot_id: str
    draft_revision: int
    captured_at: datetime

    def __post_init__(self) -> None:
        _require_text(self.snapshot_id, "snapshot_id")
        if self.draft_revision < 0:
            raise ValueError("draft_revision must be nonnegative")
        if self.captured_at.tzinfo is None or self.captured_at.utcoffset() is None:
            raise ValueError("captured_at must include a timezone")


@dataclass(frozen=True, slots=True)
class ExactCurrencySpec:
    currency: str
    minor_unit: ExactRatio

    def __post_init__(self) -> None:
        _require_currency(self.currency)
        if self.minor_unit <= ExactRatio(0):
            raise ValueError("minor_unit must be positive")


@dataclass(frozen=True, slots=True)
class ExactProvenance:
    provenance_id: str
    kind: ProvenanceKind
    label: str | None
    entered_at: datetime | None
    domain: str | None
    source_ref: str | None
    source_label: str | None
    captured_at: datetime | None

    def __post_init__(self) -> None:
        _require_text(self.provenance_id, "provenance_id")


@dataclass(frozen=True, slots=True)
class ExactFxRate:
    """One canonical global FX fact: 1 unit of pair_first equals `rate` units of pair_second."""

    pair_first: str
    pair_second: str
    rate: ExactRatio

    def __post_init__(self) -> None:
        _require_currency(self.pair_first, "pair_first")
        _require_currency(self.pair_second, "pair_second")
        if self.pair_first >= self.pair_second:
            raise ValueError("FX rate pair must name two distinct currencies in ascending alphabetical order")
        _require_positive(self.rate, "FX rate")

    @property
    def pair_key(self) -> str:
        return f"{self.pair_first}/{self.pair_second}"


@dataclass(frozen=True, slots=True)
class ExactExposure:
    dimension: Literal["asset_type", "sector", "geography"]
    category: str
    label: str
    weight: ExactRatio
    provenance_id: str

    def __post_init__(self) -> None:
        _require_unit_interval(self.weight, "exposure weight")


@dataclass(frozen=True, slots=True)
class ExactAssetQuote:
    price: ExactMoney
    quote_base_quantity: ExactRatio
    provenance_id: str

    def __post_init__(self) -> None:
        _require_positive(self.price.amount, "asset price")
        _require_positive(self.quote_base_quantity, "quote_base_quantity")


@dataclass(frozen=True, slots=True)
class ExactAsset:
    asset_id: str
    identity_kind: IdentityKind
    source_asset_id: str | None
    name: str
    ticker: str | None
    asset_class: str | None
    quote: ExactAssetQuote
    exposures: tuple[ExactExposure, ...]

    def __post_init__(self) -> None:
        if (self.identity_kind == "domain") != (self.source_asset_id is not None):
            raise ValueError("domain Asset identity requires source_asset_id and manual identity forbids it")
        _require_canonical_tuple(self.exposures, lambda exposure: (exposure.dimension, exposure.category), "asset exposures")


@dataclass(frozen=True, slots=True)
class ExactOrderCapability:
    capability_id: str
    kind: CapabilityKind
    order_step: ExactRatio

    def __post_init__(self) -> None:
        _require_positive(self.order_step, "order_step")


@dataclass(frozen=True, slots=True)
class ExactFeeSchedule:
    fee_schedule_id: str
    capability_id: str
    side: OrderSide
    fixed_fee: ExactMoney
    proportional_rate: ExactRatio
    minimum_fee: ExactMoney
    maximum_fee: ExactMoney | None

    def __post_init__(self) -> None:
        _require_nonnegative(self.fixed_fee.amount, "fixed_fee")
        _require_unit_interval(self.proportional_rate, "proportional_rate")
        _require_nonnegative(self.minimum_fee.amount, "minimum_fee")
        currencies = {self.fixed_fee.currency, self.minimum_fee.currency}
        if self.maximum_fee is not None:
            _require_nonnegative(self.maximum_fee.amount, "maximum_fee")
            if self.minimum_fee.amount > self.maximum_fee.amount:
                raise ValueError("minimum_fee cannot exceed maximum_fee")
            currencies.add(self.maximum_fee.currency)
        if len(currencies) != 1:
            raise ValueError("fee amounts must use one currency")


@dataclass(frozen=True, slots=True)
class ExactBroker:
    broker_id: str
    identity_kind: IdentityKind
    source_broker_id: str | None
    name: str
    active: bool | None
    provenance_id: str
    capabilities: tuple[ExactOrderCapability, ...]
    fee_schedules: tuple[ExactFeeSchedule, ...]
    # Presentation only: how the report shows this Broker's conversions. No
    # constraint or objective reads it, so the computed plan does not depend on it.
    conversion_mode: ConversionMode

    def __post_init__(self) -> None:
        if (self.identity_kind == "domain") != (self.source_broker_id is not None):
            raise ValueError("domain Broker identity requires source_broker_id and manual identity forbids it")
        if self.conversion_mode not in ("manual", "automatic"):
            raise ValueError(f"unknown Broker conversion mode {self.conversion_mode!r}")
        _require_canonical_tuple(self.capabilities, lambda capability: capability.capability_id, "broker capabilities")
        _require_canonical_tuple(self.fee_schedules, lambda schedule: (schedule.capability_id, schedule.side, schedule.fee_schedule_id), "broker fee schedules")
        _require_unique_values(
            tuple(schedule.fee_schedule_id for schedule in self.fee_schedules),
            "broker fee schedule IDs",
        )


@dataclass(frozen=True, slots=True)
class ExactHolding:
    holding_id: str
    asset_id: str
    broker_id: str
    custody_quantity: ExactRatio
    economic_share: ExactRatio
    economic_quantity: ExactRatio
    planning_quantity: ExactRatio
    provenance_id: str

    def __post_init__(self) -> None:
        _require_nonnegative(self.custody_quantity, "custody_quantity")
        _require_unit_interval(self.economic_share, "economic_share")
        if self.economic_quantity != self.custody_quantity * self.economic_share:
            raise ValueError("economic_quantity must equal custody_quantity times economic_share")
        _require_nonnegative(self.planning_quantity, "planning_quantity")


@dataclass(frozen=True, slots=True)
class ExactExistingCash:
    cash_id: str
    broker_id: str
    available: ExactMoney
    selected: ExactMoney
    provenance_id: str

    def __post_init__(self) -> None:
        if self.available.currency != self.selected.currency:
            raise ValueError("available and selected cash currencies must match")
        _require_nonnegative(self.available.amount, "available cash")
        _require_nonnegative(self.selected.amount, "selected cash")
        if self.selected.amount > self.available.amount:
            raise ValueError("selected cash cannot exceed available cash")


@dataclass(frozen=True, slots=True)
class ExactContribution:
    contribution_id: str
    label: str
    amount: ExactMoney
    provenance_id: str

    def __post_init__(self) -> None:
        _require_nonnegative(self.amount.amount, "contribution")


@dataclass(frozen=True, slots=True)
class ExactFundingRoute:
    route_id: str
    broker_id: str
    source_kind: Literal["existing_cash", "contribution"]
    source_id: str
    currency: str
    transfer_cap: ExactMoney
    priority: int
    provenance_id: str

    def __post_init__(self) -> None:
        _require_currency(self.currency)
        if self.transfer_cap.currency != self.currency:
            raise ValueError("transfer cap currency must match funding route")
        _require_nonnegative(self.transfer_cap.amount, "transfer_cap")
        if self.priority < 0:
            raise ValueError("funding route priority must be nonnegative")


@dataclass(frozen=True, slots=True)
class ExactOrderMinimum:
    kind: OrderMinimumKind
    value: ExactRatio
    currency: str | None

    def __post_init__(self) -> None:
        _require_nonnegative(self.value, "order minimum")
        if self.kind == "none":
            if self.value != ExactRatio(0) or self.currency is not None:
                raise ValueError("none order minimum must be zero and currencyless")
        elif self.kind == "whole_quantity":
            if self.currency is not None:
                raise ValueError("whole-quantity minimum cannot carry currency")
        elif self.currency is None:
            raise ValueError("monetary minimum requires currency")
        else:
            _require_currency(self.currency)


@dataclass(frozen=True, slots=True)
class ExactOrderCap:
    kind: OrderCapKind
    value: ExactRatio
    currency: str | None

    def __post_init__(self) -> None:
        _require_positive(self.value, "order cap")
        if self.kind == "quantity":
            if self.currency is not None:
                raise ValueError("quantity cap cannot carry currency")
        elif self.currency is None:
            raise ValueError("notional cap requires currency")
        else:
            _require_currency(self.currency)


@dataclass(frozen=True, slots=True)
class ExactOrderRoute:
    route_id: str
    broker_id: str
    asset_id: str
    capability_id: str
    fee_schedule_id: str
    side: OrderSide
    minimum_if_active: ExactOrderMinimum
    # None: no cap of its own; a buy stays bounded by the resources, a sell by the holding.
    cap: ExactOrderCap | None
    execution_margin_rate: ExactRatio
    priority: int
    provenance_id: str

    def __post_init__(self) -> None:
        if not ExactRatio(0) <= self.execution_margin_rate < ExactRatio(1):
            raise ValueError("execution margin must lie in the half-open unit interval")
        if self.priority < 0:
            raise ValueError("order route priority must be nonnegative")


@dataclass(frozen=True, slots=True)
class ExactTransferLane:
    """A lane for moving cash between two Brokers in one currency (A2, project 67): one ``broker_transfer`` decision.

    Free and instant (``decisioni-REB.md`` §11.1). The normalizer fills the lanes for the Rebalancer only (block B); a PAC
    scenario has none (specification §15 n. 2), except one a test builds by hand (D4 a).
    """

    source_broker_id: str
    destination_broker_id: str
    currency: str

    def __post_init__(self) -> None:
        _require_text(self.source_broker_id, "transfer source_broker_id")
        _require_text(self.destination_broker_id, "transfer destination_broker_id")
        _require_currency(self.currency, "transfer currency")
