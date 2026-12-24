"""Histories of the lots analysis: value and return of each lot over time, the asset's market price line, and the per-day
snapshots they are built from."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date as date_type
from datetime import timedelta
from decimal import Decimal
from typing import Callable, Hashable, Sequence

from pydantic import BaseModel

from backend.app.schemas.portfolio.lots import LotReturnHistoryPoint, LotValueHistoryPoint, MarketPriceHistoryPoint
from backend.app.services.financial_math.fifo.models import FifoLot, FragmentInterval, LotClosure
from backend.app.services.financial_math.lots.conversions import ConvertedClosure, FxRateResolver, convert_closure
from backend.app.services.financial_math.lots.cost_basis import LotCostBasis
from backend.app.services.financial_math.lots.economic_events import NOTHING_WITHHELD, WithheldEconomics
from backend.app.services.financial_math.lots.prices import opening_reference_price
from backend.app.services.financial_math.lots.summary import lot_value, residual_cost
from backend.app.services.financial_math.price_marks import AssetPriceSeries
from backend.app.services.financial_math.returns import gain_loss_ratio, returns_from_first_value
from backend.app.services.financial_math.valuation import compute_holding_value


@dataclass(frozen=True, slots=True)
class _LotValueBasis:
    """What a lot's value series needs, in the target currency."""

    original_cost: Decimal
    # A short's cumulative proceeds; 0 for a long, whose proceeds come from its closures.
    short_proceeds: Decimal
    last_date: date_type
    # Running sums by close date: a long lot's proceeds, a short lot's buy-back costs (each empty for the other).
    proceeds_by_day: dict[date_type, Decimal]
    buybacks_by_day: dict[date_type, Decimal]


def known_realized_pnl(lot: FifoLot, closures: Sequence[LotClosure], fx_resolver: FxRateResolver) -> Decimal | None:
    """Realized P&L in the target currency, each closure's legs at their own dates; None when one has no rate."""
    total = Decimal("0")
    for closure in closures:
        realized = convert_closure(closure, lot, fx_resolver).realized_pnl
        if realized is None:
            return None
        total += realized
    return total


def known_cumulative_proceeds(lot: FifoLot, closures: Sequence[LotClosure], fx_resolver: FxRateResolver) -> Decimal | None:
    """Cumulative proceeds in the target currency; None when they, or one closure's, have no rate.

    A long lot's are its closures', each in its own currency at its date; a short lot's are its opening sale's.
    """
    if lot.direction == "SHORT":
        return fx_resolver.convert(lot.cumulative_proceeds, lot.currency, lot.opening_date)
    total = Decimal("0")
    for closure in closures:
        converted = convert_closure(closure, lot, fx_resolver).proceeds
        if converted is None:
            return None
        total += converted
    return total


def known_buyback_cost(lot: FifoLot, closures: Sequence[LotClosure], fx_resolver: FxRateResolver) -> Decimal | None:
    """What a short lot's closing purchases cost in the target currency, each at its date; 0 for a long lot.

    None when one of them has no rate. A short lot's P&L is its opening proceeds minus these minus its open value.
    """
    if lot.direction != "SHORT":
        return Decimal("0")
    total = Decimal("0")
    for closure in closures:
        cost = convert_closure(closure, lot, fx_resolver).cost
        if cost is None:
            return None
        total += cost
    return total


def build_value_history(
    *,
    selected_ids: Sequence[int],
    lots_by_id: dict[int, FifoLot],
    fragments_by_lot: dict[int, list[FragmentInterval]],
    closures_by_lot: dict[int, list[LotClosure]],
    market_prices: dict[date_type, Decimal | None],
    history_dates: Sequence[date_type],
    fx_resolver: FxRateResolver,
    income_prefix_by_lot: dict[int, dict[date_type, Decimal]],
    fees_prefix_by_lot: dict[int, dict[date_type, Decimal]],
    taxes_prefix_by_lot: dict[int, dict[date_type, Decimal]],
    at_cost_until: date_type | None,
    quote_base_quantity: int,
    withheld: WithheldEconomics = NOTHING_WITHHELD,
    cost_bases: Mapping[int, LotCostBasis] | None = None,
) -> list[LotValueHistoryPoint]:
    """Each lot's value on each day. EX-L1: a lot whose cost is not known keeps its value and has no cost and no P&L."""
    points: list[LotValueHistoryPoint] = []
    for lot_id in selected_ids:
        lot = lots_by_id[lot_id]
        cost_unknown = (cost_bases or {}).get(lot_id) is LotCostBasis.UNKNOWN
        basis = _lot_value_basis(lot, closures_by_lot.get(lot_id, []), history_dates[-1], fx_resolver)
        if basis is None:
            continue
        income_prefix = income_prefix_by_lot.get(lot_id, {})
        fees_prefix = fees_prefix_by_lot.get(lot_id, {})
        taxes_prefix = taxes_prefix_by_lot.get(lot_id, {})
        fragments = fragments_by_lot.get(lot_id, [])
        for current_date in history_dates:
            if current_date < lot.opening_date or current_date > basis.last_date:
                continue
            snapshot = _lot_snapshot_on_date(
                lot=lot,
                fragments=fragments,
                basis=basis,
                market_price=market_prices.get(current_date),
                current_date=current_date,
                at_cost=at_cost_until is not None and current_date <= at_cost_until,
                quote_base_quantity=quote_base_quantity,
            )
            if snapshot is None:
                continue
            open_value, proceeds, total_value, pnl = snapshot
            income, allocated_fees, allocated_taxes = _economics_on_date(lot_id, current_date, income_prefix, fees_prefix, taxes_prefix, withheld)
            points.append(
                LotValueHistoryPoint(
                    lot_id=lot_id,
                    date=current_date,
                    through=current_date,
                    open_value=open_value,
                    proceeds=proceeds,
                    total_value=total_value,
                    original_cost=None if cost_unknown else basis.original_cost,
                    pnl=None if cost_unknown else pnl,
                    income=income,
                    allocated_fees=allocated_fees,
                    allocated_taxes=allocated_taxes,
                    net_pnl=pnl - allocated_fees - allocated_taxes if not cost_unknown and allocated_fees is not None and allocated_taxes is not None else None,
                )
            )
    return points


def build_return_history(
    *,
    selected_ids: Sequence[int],
    lots_by_id: dict[int, FifoLot],
    fragments_by_lot: dict[int, list[FragmentInterval]],
    market_prices: dict[date_type, Decimal | None],
    price_series: AssetPriceSeries,
    fx_resolver: FxRateResolver,
    history_dates: Sequence[date_type],
    closures_by_lot: dict[int, list[LotClosure]],
    income_prefix_by_lot: dict[int, dict[date_type, Decimal]],
    fees_prefix_by_lot: dict[int, dict[date_type, Decimal]],
    taxes_prefix_by_lot: dict[int, dict[date_type, Decimal]],
    at_cost_until: date_type | None,
    quote_base_quantity: int,
    withheld: WithheldEconomics = NOTHING_WITHHELD,
    cost_bases: Mapping[int, LotCostBasis] | None = None,
) -> list[LotReturnHistoryPoint]:
    """Each lot's returns on each day. EX-L1: a free reward and a lot whose cost is not known have no return on cost."""
    points: list[LotReturnHistoryPoint] = []
    for lot_id in selected_ids:
        lot = lots_by_id[lot_id]
        return_on_cost = (cost_bases or {}).get(lot_id, LotCostBasis.KNOWN) is LotCostBasis.KNOWN
        raw_reference_price, raw_reference_currency, reference_date, reference_price_source = opening_reference_price(lot, price_series, quote_base_quantity)
        converted_reference = fx_resolver.convert(raw_reference_price, raw_reference_currency, reference_date)
        basis = _lot_value_basis(lot, closures_by_lot.get(lot_id, []), history_dates[-1], fx_resolver)
        if basis is None:
            continue
        income_prefix = income_prefix_by_lot.get(lot_id, {})
        fees_prefix = fees_prefix_by_lot.get(lot_id, {})
        taxes_prefix = taxes_prefix_by_lot.get(lot_id, {})
        fragments = fragments_by_lot.get(lot_id, [])
        for current_date in history_dates:
            if current_date < lot.opening_date or current_date > basis.last_date:
                continue
            market_price = market_prices.get(current_date)
            snapshot = _lot_snapshot_on_date(
                lot=lot,
                fragments=fragments,
                basis=basis,
                market_price=market_price,
                current_date=current_date,
                at_cost=at_cost_until is not None and current_date <= at_cost_until,
                quote_base_quantity=quote_base_quantity,
            )
            if snapshot is None:
                continue
            _open_value, _proceeds, total_value, _pnl = snapshot
            relative_return = None
            if market_price is not None and converted_reference not in (None, Decimal("0")):
                relative_return = (market_price / converted_reference) - Decimal("1")
            income, allocated_fees, allocated_taxes = _economics_on_date(lot_id, current_date, income_prefix, fees_prefix, taxes_prefix, withheld)
            # A short's total value is its P&L: it is read against the notional sold, as the lot summary reads
            # total P&L / opening value, so a short at break-even returns 0, not −100%.
            value_for_return = total_value if lot.direction == "LONG" else basis.original_cost + total_value
            total_return, net_total_return = _lot_returns(basis.original_cost, value_for_return, income, allocated_fees, allocated_taxes) if return_on_cost else (None, None)
            points.append(
                LotReturnHistoryPoint(
                    lot_id=lot_id,
                    date=current_date,
                    through=current_date,
                    total_return=total_return,
                    relative_return=relative_return,
                    reference_price_source=reference_price_source if relative_return is not None else None,
                    income=income,
                    net_total_return=net_total_return,
                )
            )
    return points


def _value_snapshot_on_date(
    *,
    lot: FifoLot,
    fragments: Sequence[FragmentInterval],
    proceeds_by_day: dict[date_type, Decimal],
    buybacks_by_day: dict[date_type, Decimal],
    market_price: Decimal,
    current_date: date_type,
    converted_original_cost: Decimal,
    converted_short_proceeds: Decimal,
    quote_base_quantity: int,
) -> tuple[Decimal, Decimal, Decimal, Decimal]:
    open_value = _open_value_on_date(fragments, market_price, current_date, quote_base_quantity)
    if lot.direction == "LONG":
        proceeds = _prefix_value_on_date(proceeds_by_day, current_date)
        total_value, pnl = lot_value(lot.direction, open_value, proceeds, Decimal("0"), converted_original_cost)
    else:
        proceeds = converted_short_proceeds
        total_value, pnl = lot_value(lot.direction, open_value, proceeds, _prefix_value_on_date(buybacks_by_day, current_date), converted_original_cost)
    return open_value, proceeds, total_value, pnl


def build_market_price_history(
    *,
    estimated_market_prices: dict[date_type, tuple[Decimal, bool]],
    history_dates: Sequence[date_type],
    target_currency: str,
) -> list[MarketPriceHistoryPoint]:
    """The asset's market price on each history date that has a converted mark, whatever lots are open (Y-30).

    One point a day, whatever lots are alive that day: the chart's price line keeps its days without a lot, and a FAILED replay, which withholds every lot, keeps the line. A date without a mark
    (no observation on or before it, or no rate to the target currency) has no point.
    """
    points: list[MarketPriceHistoryPoint] = []
    for current_date in history_dates:
        entry = estimated_market_prices.get(current_date)
        if entry is None:
            continue
        market_price, is_estimated = entry
        points.append(MarketPriceHistoryPoint(date=current_date, through=current_date, market_price=market_price, currency=target_currency, estimated=is_estimated))
    return points


def with_change_ratios[P: BaseModel](points: Sequence[P], *, value: Callable[[P], Decimal | None], key: Callable[[P], Hashable]) -> list[P]:
    """The steps of a chart line with each one's ``change_ratio``: its value as a return from its line's first non-zero
    value (:func:`returns.returns_from_first_value`), the line being the points of one ``key`` in order.

    Called on the steps as the response sends them, clipped to the range: the base is the first value the chart shows,
    as its percentage view reads it. ``value`` gives None for a point the line does not draw (an empty WAC pool): it has
    no ratio, and is never the base.
    """
    lines: dict[Hashable, list[int]] = {}
    for index, point in enumerate(points):
        lines.setdefault(key(point), []).append(index)
    ratios: list[Decimal | None] = [None] * len(points)
    for indexes in lines.values():
        for index, ratio in zip(indexes, returns_from_first_value([value(points[index]) for index in indexes]), strict=True):
            ratios[index] = ratio
    return [point.model_copy(update={"change_ratio": ratio}) for point, ratio in zip(points, ratios, strict=True)]


def drawn_average_cost(wac: Decimal, pool_qty: Decimal) -> Decimal | None:
    """The average cost a WAC line draws: none for an empty pool or a zero cost, which the line leaves out."""
    return None if wac == 0 or pool_qty == 0 else wac


def group_fragments(fragments: Sequence[FragmentInterval]) -> dict[int, list[FragmentInterval]]:
    grouped: dict[int, list[FragmentInterval]] = defaultdict(list)
    for fragment in fragments:
        grouped[fragment.lot_id].append(fragment)
    return grouped


def group_closures(closures: Sequence[LotClosure]) -> dict[int, list[LotClosure]]:
    grouped: dict[int, list[LotClosure]] = defaultdict(list)
    for closure in closures:
        grouped[closure.lot_id].append(closure)
    return grouped


def lot_history_end_date(
    lot: FifoLot,
    closures: Sequence[LotClosure],
    fallback_end: date_type,
    *,
    extend_closed: bool = False,
) -> date_type:
    if extend_closed or lot.open_quantity > 0:
        return fallback_end
    if not closures:
        return lot.opening_date
    return max(closure.close_date for closure in closures)


def _lot_value_basis(lot: FifoLot, closures: Sequence[LotClosure], history_end: date_type, fx_resolver: FxRateResolver) -> _LotValueBasis | None:
    """The converted cost, proceeds and last date of a lot's value series; None when the cost has no rate.

    Without its cost (or, for a short, its proceeds) in the target currency the lot gets no point: its P&L
    would mix currencies. The series stops the day before the first closure whose proceeds (a long lot) or
    buy-back cost (a short lot) has no rate. Same rule as the average-cost lines: a point that cannot be
    computed is omitted.
    """
    original_cost = fx_resolver.convert(lot.original_cost, lot.currency, lot.opening_date)
    short_proceeds = fx_resolver.convert(lot.cumulative_proceeds, lot.currency, lot.opening_date) if lot.direction == "SHORT" else Decimal("0")
    if original_cost is None or short_proceeds is None:
        return None
    last_date = lot_history_end_date(lot, closures, history_end, extend_closed=True)
    proceeds_by_day: dict[date_type, Decimal] = {}
    buybacks_by_day: dict[date_type, Decimal] = {}
    if lot.direction == "LONG":
        proceeds_by_day, unknown_from = _closure_prefix(lot, closures, fx_resolver, lambda converted: converted.proceeds)
    else:
        buybacks_by_day, unknown_from = _closure_prefix(lot, closures, fx_resolver, lambda converted: converted.cost)
    if unknown_from is not None:
        last_date = min(last_date, unknown_from - timedelta(days=1))
    return _LotValueBasis(original_cost=original_cost, short_proceeds=short_proceeds, last_date=last_date, proceeds_by_day=proceeds_by_day, buybacks_by_day=buybacks_by_day)


def _lot_snapshot_on_date(
    *,
    lot: FifoLot,
    fragments: Sequence[FragmentInterval],
    basis: _LotValueBasis,
    market_price: Decimal | None,
    current_date: date_type,
    at_cost: bool,
    quote_base_quantity: int,
) -> tuple[Decimal, Decimal, Decimal, Decimal] | None:
    """(open value, proceeds, total value, P&L) of a lot on a day; None when that day cannot be valued.

    With a market price, the open quantity at that price. Without one, a fully closed lot is worth its
    proceeds and a LONG lot on a day with no observation on or before it (``at_cost``) is estimated at cost,
    as the Dashboard values a holding (J-17); any other day — a price without a rate — is not valued.
    """
    if market_price is not None:
        return _value_snapshot_on_date(
            lot=lot,
            fragments=fragments,
            proceeds_by_day=basis.proceeds_by_day,
            buybacks_by_day=basis.buybacks_by_day,
            market_price=market_price,
            current_date=current_date,
            converted_original_cost=basis.original_cost,
            converted_short_proceeds=basis.short_proceeds,
            quote_base_quantity=quote_base_quantity,
        )
    open_quantity = _open_quantity_on_date(fragments, current_date)
    if open_quantity == Decimal("0"):
        open_value = Decimal("0")
        if lot.direction == "LONG":
            proceeds = _prefix_value_on_date(basis.proceeds_by_day, current_date)
            total_value, pnl = lot_value(lot.direction, open_value, proceeds, Decimal("0"), basis.original_cost)
            return open_value, proceeds, total_value, pnl
        total_value, pnl = lot_value(lot.direction, open_value, basis.short_proceeds, _prefix_value_on_date(basis.buybacks_by_day, current_date), basis.original_cost)
        return open_value, basis.short_proceeds, total_value, pnl
    if at_cost and lot.direction == "LONG" and lot.original_quantity != Decimal("0"):
        open_value = residual_cost(basis.original_cost, open_quantity, lot.original_quantity)
        proceeds = _prefix_value_on_date(basis.proceeds_by_day, current_date)
        total_value, pnl = lot_value(lot.direction, open_value, proceeds, Decimal("0"), basis.original_cost)
        return open_value, proceeds, total_value, pnl
    return None


def _closure_prefix(
    lot: FifoLot,
    closures: Sequence[LotClosure],
    fx_resolver: FxRateResolver,
    leg: Callable[[ConvertedClosure], Decimal | None],
) -> tuple[dict[date_type, Decimal], date_type | None]:
    """The running sum of one converted leg of the closures by close date, and the first close date it has no rate.

    From that date the lot's value is unknown: the prefix stops there instead of adding unconverted money.
    """
    running = Decimal("0")
    out: dict[date_type, Decimal] = {}
    for closure in sorted(closures, key=lambda item: (item.close_date, item.transaction_id, item.lot_id)):
        converted = leg(convert_closure(closure, lot, fx_resolver))
        if converted is None:
            return out, closure.close_date
        running += converted
        out[closure.close_date] = running
    return out, None


def _prefix_value_on_date(values_by_date: dict[date_type, Decimal], query_date: date_type) -> Decimal:
    if not values_by_date:
        return Decimal("0")
    eligible_dates = [current_date for current_date in values_by_date if current_date <= query_date]
    if not eligible_dates:
        return Decimal("0")
    return values_by_date[max(eligible_dates)]


def _open_value_on_date(fragments: Sequence[FragmentInterval], market_price: Decimal, query_date: date_type, quote_base_quantity: int) -> Decimal:
    return compute_holding_value(_open_quantity_on_date(fragments, query_date), market_price, quote_base_quantity)


def _open_quantity_on_date(fragments: Sequence[FragmentInterval], query_date: date_type) -> Decimal:
    return sum((fragment.quantity for fragment in fragments if fragment_active_on_date(fragment, query_date)), Decimal("0"))


def _economics_on_date(
    lot_id: int,
    current_date: date_type,
    income_prefix: dict[date_type, Decimal],
    fees_prefix: dict[date_type, Decimal],
    taxes_prefix: dict[date_type, Decimal],
    withheld: WithheldEconomics,
) -> tuple[Decimal | None, Decimal | None, Decimal | None]:
    """Cumulative income, fees and taxes of a lot on a date; each None from the date its pool became unknown."""
    return (
        _known_prefix_on_date(income_prefix, withheld.income_from.get(lot_id), current_date),
        _known_prefix_on_date(fees_prefix, withheld.fees_from.get(lot_id), current_date),
        _known_prefix_on_date(taxes_prefix, withheld.taxes_from.get(lot_id), current_date),
    )


def _lot_returns(
    original_cost: Decimal,
    total_value: Decimal,
    income: Decimal | None,
    allocated_fees: Decimal | None,
    allocated_taxes: Decimal | None,
) -> tuple[Decimal | None, Decimal | None]:
    """Total return (income included) and net total return on the lot's cost; None when a part is unknown.

    The lot summary's rule (``lot_summary_figures``): the P&L over the cost, and no return on a cost at or below zero.
    """
    if income is None:
        return None, None
    total_pnl = total_value + income - original_cost
    net_total_pnl = total_pnl - allocated_fees - allocated_taxes if allocated_fees is not None and allocated_taxes is not None else None
    return gain_loss_ratio(total_pnl, original_cost, positive_base=True), gain_loss_ratio(net_total_pnl, original_cost, positive_base=True)


def _known_prefix_on_date(values_by_date: dict[date_type, Decimal], unknown_from: date_type | None, query_date: date_type) -> Decimal | None:
    """A cumulative income, fee or tax on a date; None from the date its pool became unknown."""
    if unknown_from is not None and query_date >= unknown_from:
        return None
    return _prefix_value_on_date(values_by_date, query_date)


def fragment_active_on_date(fragment: FragmentInterval, query_date: date_type) -> bool:
    return fragment.start_date <= query_date and (fragment.end_date is None or query_date < fragment.end_date)
