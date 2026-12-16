"""A lot's figures: what its open quantity is worth, its P&L and its returns — the lot summary of the lots analysis.

The lot summary (``LotSummarySchema``) and the lot histories value a lot with the same two rules, here: the original cost
of the quantity still open (:func:`residual_cost`, also the AI Export's residual cost basis) and a lot's total value and
P&L by direction (:func:`lot_value`). :func:`lot_summary_figures` composes the summary from them; the service only
gathers its inputs (conversions, closures, income and costs) and maps the result.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date as date_type
from decimal import Decimal

from backend.app.services.financial_math.fifo.models import FifoLot, LotState
from backend.app.services.financial_math.lots.cost_basis import LotCostBasis
from backend.app.services.financial_math.native_cash import CONVERSION_DUST
from backend.app.services.financial_math.returns import cumulative_to_annualized, gain_loss_ratio, price_return
from backend.app.services.financial_math.valuation import compute_holding_value
from backend.app.services.financial_math.weights import sum_or_none

_ZERO = Decimal("0")


def residual_cost(original_cost: Decimal | None, open_quantity: Decimal, original_quantity: Decimal) -> Decimal | None:
    """The original cost of the quantity still open: ``cost × |open| / |original|``, unrounded.

    0 for a closed lot whatever its cost, and for a lot of no original quantity; None for an open lot whose cost is
    unknown (a missing rate).
    """
    if open_quantity == 0:
        return _ZERO
    if original_cost is None:
        return None
    if original_quantity == 0:
        return _ZERO
    return original_cost * abs(open_quantity) / abs(original_quantity)


def group_cost_basis(bases: Sequence[LotCostBasis]) -> LotCostBasis:
    """What a group of lots' cost is (EX-L1): unknown with one such lot, a free reward when every lot is, else known."""
    if LotCostBasis.UNKNOWN in bases:
        return LotCostBasis.UNKNOWN
    if bases and all(basis is LotCostBasis.FREE_REWARD for basis in bases):
        return LotCostBasis.FREE_REWARD
    return LotCostBasis.KNOWN


@dataclass(frozen=True, slots=True)
class SelectionReturn:
    """The return of a group of lots and the gain of its free rewards, given apart (:func:`selection_return`)."""

    ratio: Decimal | None
    free_reward_gain: Decimal | None


def selection_return(lots: Sequence[tuple[Decimal | None, Decimal | None, LotCostBasis]]) -> SelectionReturn:
    """The return of a group of lots, each a ``(gain, cost, cost basis)``: Σ gains ÷ Σ costs of the lots with a real cost
    (EX-L1, DEC-2 of release 1.5).

    A free reward cost nothing: its gain is real, a return on it means nothing, so it stays out of the ratio and its gain
    comes apart. A lot whose cost is not known has no gain either: the group has no ratio. A known zero cost is a cost,
    and a cost at or below zero gives no ratio, as a lot's own. The Lots table's footer and the comparison chart split the
    lots the same way in the browser for the lots the user selects (``selectionReturn``, a declared frontend exception),
    where only a zero cost gives no ratio."""
    paid = [(gain, cost) for gain, cost, basis in lots if basis is LotCostBasis.KNOWN]
    free = [gain for gain, _cost, basis in lots if basis is LotCostBasis.FREE_REWARD]
    unknown = any(basis is LotCostBasis.UNKNOWN for _gain, _cost, basis in lots)
    ratio = None if unknown or not paid else gain_loss_ratio(sum_or_none(gain for gain, _cost in paid), sum_or_none(cost for _gain, cost in paid), positive_base=True)
    return SelectionReturn(ratio=ratio, free_reward_gain=sum_or_none(free) if free else None)


def lot_state_unit_cost(state: LotState | None) -> Decimal | None:
    """The unit cost of a lot's open units, per single unit, in the lot's currency: their cost ÷ their quantity,
    unrounded. None with no units (a closed lot) or no state (before the lot opened)."""
    if state is None or state.quantity == 0:
        return None
    return state.cost / state.quantity


def lot_value(direction: str, open_value: Decimal, proceeds: Decimal, buybacks: Decimal, original_cost: Decimal) -> tuple[Decimal, Decimal]:
    """A lot's total value and P&L: ``(total_value, pnl)``.

    LONG: the open quantity's value plus what its closures brought in, less its cost. SHORT: what it sold, less what it
    bought back, less what buying back the rest would cost — its P&L is that value.
    """
    if direction == "LONG":
        total_value = open_value + proceeds
        return total_value, total_value - original_cost
    total_value = proceeds - buybacks - open_value
    return total_value, total_value


@dataclass(frozen=True, slots=True)
class LotSummaryFigures:
    """The computed figures of a lot summary, in the analysis currency; None where a part is unknown."""

    open_value: Decimal | None
    total_value: Decimal | None
    pnl: Decimal | None
    relative_return: Decimal | None
    market_pnl: Decimal | None
    total_pnl: Decimal | None
    cash_yield: Decimal | None
    total_return: Decimal | None
    net_total_pnl: Decimal | None
    net_total_return: Decimal | None
    annualized_return: Decimal | None
    value_source: str | None
    total_unit_value: Decimal | None


def lot_summary_figures(
    *,
    lot: FifoLot,
    original_cost: Decimal | None,
    opening_unit_price: Decimal | None,
    known_proceeds: Decimal | None,
    known_buybacks: Decimal | None,
    realized_pnl: Decimal | None,
    latest_market_price: Decimal | None,
    reference_unit_price: Decimal | None,
    income: Decimal | None,
    fees: Decimal | None,
    taxes: Decimal | None,
    estimated_mode: bool,
    quote_base_quantity: int,
    closing_date: date_type | None,
    analysis_end: date_type,
    cost_basis: LotCostBasis = LotCostBasis.KNOWN,
) -> LotSummaryFigures:
    """A lot summary's figures from its converted inputs; every figure reads converted amounts only.

    With a market price the open quantity is valued at it (``MARKET_PRICE``); without one, in estimated mode, an open
    LONG lot is valued at its residual cost and its market P&L is 0 (``ESTIMATED_AT_COST``). Total P&L = market P&L +
    realized + income, a market P&L below ``native_cash.CONVERSION_DUST`` being 0 (the rest of the closures'
    divisions); net = total − fees − taxes; the returns divide by the lot's cost, and the net return is annualized
    over the lot's life (to its closing date, else to ``analysis_end``). The value per unit with all its P&L is the
    opening unit price grown by the total return, (cost + total P&L) ÷ original quantity: the height of the lot's bubble
    on the price chart; None when either is unknown.

    EX-L1: a lot whose cost is not known (``LotCostBasis.UNKNOWN``) keeps its value and has no P&L and no ratio; a free
    reward (``FREE_REWARD``) keeps every amount and has no ratio: its cost is no base for a return. Neither has a value
    per unit with all its P&L, which grows from the total return.
    """
    open_value = total_value = pnl = relative_return = market_pnl = None
    value_source: str | None = None
    if latest_market_price is not None:
        value_source = "MARKET_PRICE"
        open_value = compute_holding_value(lot.open_quantity, latest_market_price, quote_base_quantity)
        if known_proceeds is not None and (lot.direction == "LONG" or known_buybacks is not None):
            total_value, pnl = lot_value(lot.direction, open_value, known_proceeds, known_buybacks or _ZERO, original_cost or _ZERO)
            if lot.direction == "LONG" and original_cost is None:
                pnl = None  # a LONG lot's P&L needs its cost; its value does not
        if pnl is not None and realized_pnl is not None:
            market_pnl = pnl - realized_pnl
            if abs(market_pnl) < CONVERSION_DUST:
                # The rest of the closures' Decimal divisions (each closes cost × qty / original qty), ±1e-26 on a lot
                # whose unrealized result is nil: 0, never a figure the export carries to the prompt (EX-T).
                market_pnl = _ZERO
        relative_return = price_return(reference_unit_price, latest_market_price)
    elif estimated_mode and lot.direction == "LONG" and lot.original_quantity != 0 and original_cost is not None:
        value_source = "ESTIMATED_AT_COST"
        open_value = residual_cost(original_cost, lot.open_quantity, lot.original_quantity)
        market_pnl = _ZERO
        if known_proceeds is not None and open_value is not None:
            total_value, pnl = lot_value(lot.direction, open_value, known_proceeds, _ZERO, original_cost)

    if cost_basis is LotCostBasis.UNKNOWN:
        pnl = market_pnl = None
    total_pnl = market_pnl + realized_pnl + income if market_pnl is not None and realized_pnl is not None and income is not None else None
    # A lot's ratios divide by its cost, and a cost at or below zero gives none: the rule of its return history too.
    # Only a known cost is a base (EX-L1): a free reward's or an unknown cost gives no ratio.
    ratio_base = original_cost if cost_basis is LotCostBasis.KNOWN else None
    cash_yield = gain_loss_ratio(income, ratio_base, positive_base=True)
    total_return = gain_loss_ratio(total_pnl, ratio_base, positive_base=True)
    net_total_pnl = total_pnl - fees - taxes if total_pnl is not None and fees is not None and taxes is not None else None
    net_total_return = gain_loss_ratio(net_total_pnl, ratio_base, positive_base=True)
    annualized_return = None
    if net_total_return is not None:
        lot_end = closing_date if closing_date is not None else analysis_end
        annualized_return = cumulative_to_annualized(net_total_return, (lot_end - lot.opening_date).days)
    total_unit_value = opening_unit_price * (1 + total_return) if opening_unit_price is not None and total_return is not None else None
    return LotSummaryFigures(
        open_value=open_value,
        total_value=total_value,
        pnl=pnl,
        relative_return=relative_return,
        market_pnl=market_pnl,
        total_pnl=total_pnl,
        cash_yield=cash_yield,
        total_return=total_return,
        net_total_pnl=net_total_pnl,
        net_total_return=net_total_return,
        annualized_return=annualized_return,
        value_source=value_source,
        total_unit_value=total_unit_value,
    )
