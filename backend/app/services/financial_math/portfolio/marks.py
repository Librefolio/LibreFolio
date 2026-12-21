"""The price of an asset on a day as the replay values it (MF6-1): ``marked_price`` and ``AssetMarks``, the reader the
engine's result carries.

Lane K8 of 1.5 cut it out of ``daily_state.py``, bodies unchanged.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date as date_type
from decimal import Decimal

from backend.app.services.financial_math.portfolio.models import (
    SplitHistory,
    ValuationSource,
)
from backend.app.services.financial_math.price_marks import AssetPriceSeries, ResolvedMark


def _cumulative_split_ratio(history: SplitHistory, reference_date: date_type, valuation_date: date_type) -> tuple[Decimal, bool]:
    """Return product of split ratios in (reference_date, valuation_date]."""

    ratio = Decimal("1")
    adjusted = False
    for split in history:
        if reference_date < split.date <= valuation_date:
            ratio *= split.ratio
            adjusted = True
    return ratio, adjusted


@dataclass(frozen=True, slots=True)
class MarkedPrice:
    """An asset's mark on a day as the portfolio values it, in the mark's own currency (MF6-1, T-U5).

    ``unit_price`` is the price ``compute_holding_value`` multiplies: on the market × quote_base_quantity axis, a trade
    mark restated to current units through the splits since it was observed. ``reference_unit_price`` is the price as
    its observation reported it.
    """

    mark: ResolvedMark
    unit_price: Decimal
    currency: str
    source: ValuationSource
    reference_unit_price: Decimal
    split_adjusted: bool


def marked_price(series: AssetPriceSeries | None, splits: SplitHistory, quote_base: int | None, day: date_type, default_currency: str) -> MarkedPrice | None:
    """The mark of an asset on ``day`` (None when it has none): the one rule of the valuation
    (:meth:`DailyStateBuilder._market_value_for`) and of the engine's price reader (:class:`AssetMarks`)."""
    if series is None:
        return None
    mark = series.resolve(day)
    if mark.is_missing:
        return None
    if not mark.estimated:
        return MarkedPrice(mark=mark, unit_price=mark.unit_price, currency=mark.currency or default_currency, source=ValuationSource.MARKET_PRICE, reference_unit_price=mark.unit_price, split_adjusted=False)
    # Trade-derived mark: restate the observed unit price to current units through any intervening splits (real
    # asset-system quotes already sit on the current-unit axis). Trade observations were lifted onto the market
    # ×quote_base_quantity axis at ingestion (price_marks); the reference price goes back to the source per-unit axis,
    # as it appeared in the trade record.
    split_ratio, split_adjusted = _cumulative_split_ratio(splits, mark.as_of_date, day)
    scale = Decimal(quote_base if quote_base and quote_base > 0 else 1)
    return MarkedPrice(
        mark=mark,
        unit_price=mark.unit_price / split_ratio,
        currency=mark.currency or default_currency,
        source=ValuationSource.LAST_TRADE_PRICE,
        reference_unit_price=mark.unit_price / scale,
        split_adjusted=split_adjusted,
    )


@dataclass(frozen=True, slots=True)
class AssetMarks:
    """The price of an asset on a day as the engine values it (MF6-1, T-U5): the one home of «the price at a date» for a
    reader of the engine's result. Read-only: the result that holds it is shared by the requests of the blob cache.

    It answers on the engine's days only, ``first_day`` … ``last_day``: the rates it converts with are the ones the
    engine asked (``AskedDayRates``), so a day outside them has no price, in any currency. An asset's price is the
    replay's from the day before its first movement on: the engine loads its quotes from there (L10), so an earlier day
    may have none. A position is never held before it.
    """

    mark_series: Mapping[int, AssetPriceSeries]
    split_history: Mapping[int, SplitHistory]
    quote_base_map: Mapping[int, int | None]
    fx_rate_map: Mapping[tuple[str, str, date_type], Decimal]
    target_currency: str
    first_day: date_type
    last_day: date_type

    def _inside(self, day: date_type) -> bool:
        return self.first_day <= day <= self.last_day

    def price_at(self, asset_id: int, day: date_type) -> MarkedPrice | None:
        """The asset's mark on ``day``, as the valuation reads it; None without one."""
        if not self._inside(day):
            return None
        return marked_price(self.mark_series.get(asset_id), self.split_history.get(asset_id, ()), self.quote_base_map.get(asset_id), day, self.target_currency)

    def last_market_price_at(self, asset_id: int, day: date_type) -> MarkedPrice | None:
        """The asset's last market quote on or before ``day`` (a trade observed after it does not move it); None without one."""
        series = self.mark_series.get(asset_id)
        quote_day = series.last_market_date(day) if series is not None and self._inside(day) else None
        if quote_day is None:
            return None
        return marked_price(series, self.split_history.get(asset_id, ()), self.quote_base_map.get(asset_id), quote_day, self.target_currency)

    def in_target(self, amount: Decimal, currency: str, day: date_type) -> Decimal | None:
        """``amount`` in ``currency`` at ``day``'s rate in the target currency, as the valuation converts a mark; None
        without a rate or outside the engine's days."""
        if not self._inside(day):
            return None
        if currency == self.target_currency:
            return amount
        rate = self.fx_rate_map.get((currency, self.target_currency, day))
        return amount * rate if rate is not None else None
