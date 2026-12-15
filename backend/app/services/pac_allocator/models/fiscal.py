"""Exact fiscal facts of a sale: cost basis, tax, withholding, sell context."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Literal

from backend.app.services.pac_allocator.models.inputs import ExactMoney
from backend.app.services.pac_allocator.models.validation import _require_canonical_tuple, _require_currency, _require_nonnegative, _require_unit_interval
from backend.app.services.pac_allocator.numeric import ExactRatio


@dataclass(frozen=True, slots=True)
class ExactCostBasis:
    holding_id: str
    average_unit_cost: ExactMoney
    reference_date: date
    provenance_id: str

    def __post_init__(self) -> None:
        _require_nonnegative(self.average_unit_cost.amount, "average_unit_cost")


@dataclass(frozen=True, slots=True)
class ExactAssetTax:
    asset_id: str
    fiscal_currency: str
    gain_tax_rate: ExactRatio
    provenance_id: str

    def __post_init__(self) -> None:
        _require_currency(self.fiscal_currency, "fiscal_currency")
        _require_unit_interval(self.gain_tax_rate, "gain_tax_rate")


@dataclass(frozen=True, slots=True)
class ExactWithholding:
    broker_id: str
    fiscal_currency: str
    carried_loss_available: ExactMoney
    withholding_kind: Literal["broker_withheld", "self_reserved"]
    reference_date: date
    provenance_id: str

    def __post_init__(self) -> None:
        _require_currency(self.fiscal_currency, "fiscal_currency")
        if self.carried_loss_available.currency != self.fiscal_currency:
            raise ValueError("carried loss currency must match fiscal currency")
        _require_nonnegative(self.carried_loss_available.amount, "carried_loss_available")


@dataclass(frozen=True, slots=True)
class ExactSellContext:
    cost_basis: tuple[ExactCostBasis, ...]
    asset_tax: tuple[ExactAssetTax, ...]
    withholding: tuple[ExactWithholding, ...]

    def __post_init__(self) -> None:
        _require_canonical_tuple(self.cost_basis, lambda item: item.holding_id, "cost basis")
        _require_canonical_tuple(self.asset_tax, lambda item: item.asset_id, "asset tax")
        _require_canonical_tuple(self.withholding, lambda item: item.broker_id, "withholding")
