"""Exact fiscal facts of the sales: cost basis, tax baskets, how an Asset is taxed, who pays, losses carried from earlier years."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from backend.app.services.pac_allocator.models.inputs import ExactMoney
from backend.app.services.pac_allocator.models.validation import _require_canonical_tuple, _require_nonnegative, _require_unit_interval
from backend.app.services.pac_allocator.numeric import ExactRatio

type TaxRegime = Literal["administered", "declarative"]


@dataclass(frozen=True, slots=True)
class ExactCostBasis:
    """The average unit cost of one holding, in the valuation currency."""

    holding_id: str
    average_unit_cost: ExactMoney
    provenance_id: str

    def __post_init__(self) -> None:
        _require_nonnegative(self.average_unit_cost.amount, "average_unit_cost")


@dataclass(frozen=True, slots=True)
class ExactTaxBasket:
    """Gains and losses that offset each other; the reference rate values the losses carried from earlier years."""

    basket_id: str
    reference_rate: ExactRatio

    def __post_init__(self) -> None:
        _require_unit_interval(self.reference_rate, "reference_rate")


@dataclass(frozen=True, slots=True)
class ExactAssetTax:
    """How the sales of one Asset are taxed; a basket of ``None`` means that side offsets nothing."""

    asset_id: str
    gain_basket_id: str | None
    loss_basket_id: str | None
    tax_rate: ExactRatio
    foreign_withholding_rate: ExactRatio
    provenance_id: str

    def __post_init__(self) -> None:
        _require_unit_interval(self.tax_rate, "tax_rate")
        _require_unit_interval(self.foreign_withholding_rate, "foreign_withholding_rate")


@dataclass(frozen=True, slots=True)
class ExactBrokerTax:
    """Who pays the tax of a Broker's sales: ``administered``, the Broker withholds it; ``declarative``, the plan sets it aside."""

    broker_id: str
    tax_regime: TaxRegime
    provenance_id: str


@dataclass(frozen=True, slots=True)
class ExactCarriedLoss:
    """Losses carried into one basket of one scope: a Broker that withholds, or ``None``, the income the user declares."""

    broker_id: str | None
    basket_id: str
    amount: ExactMoney
    provenance_id: str

    def __post_init__(self) -> None:
        _require_nonnegative(self.amount.amount, "carried loss")


@dataclass(frozen=True, slots=True)
class ExactSellContext:
    cost_basis: tuple[ExactCostBasis, ...] = ()
    baskets: tuple[ExactTaxBasket, ...] = ()
    asset_tax: tuple[ExactAssetTax, ...] = ()
    broker_tax: tuple[ExactBrokerTax, ...] = ()
    carried_losses: tuple[ExactCarriedLoss, ...] = ()

    def __post_init__(self) -> None:
        _require_canonical_tuple(self.cost_basis, lambda item: item.holding_id, "cost basis")
        _require_canonical_tuple(self.baskets, lambda item: item.basket_id, "tax baskets")
        _require_canonical_tuple(self.asset_tax, lambda item: item.asset_id, "asset tax")
        _require_canonical_tuple(self.broker_tax, lambda item: item.broker_id, "broker tax")
        # The declared income comes first: no Broker ID is empty.
        _require_canonical_tuple(self.carried_losses, lambda item: (item.broker_id or "", item.basket_id), "carried losses")
