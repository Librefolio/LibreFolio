"""
A lot's unrealized result carries no rest of the Decimal divisions (EX-T, K3b, 16/12/2026).

``lot_summary_figures`` computes a lot's unrealized result as its P&L less its realized result. The P&L reads the lot's
whole cost; the realized result sums its closures, each closing ``cost × closed quantity / original quantity``. When the
cost does not divide, the closures' costs miss the whole cost by about 1e-26, and that rest reached the AI Export's
prompt as an unrealized ±0.00000000000000000000000008. Below ``native_cash.CONVERSION_DUST`` it is 0.

Under test: a lot of 3 units bought for 100.00, closed in three sales of 1, 0.5 and 1.5 units, through the real FIFO
engine.
PURE: no database, no server, no network. Invented figures.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from backend.app.services.financial_math.fifo.engine import run_fifo_lot_engine
from backend.app.services.financial_math.fifo.models import FifoInputTransaction
from backend.app.services.financial_math.lots.summary import lot_summary_figures, lot_value
from backend.app.services.financial_math.native_cash import CONVERSION_DUST

ASSET, BROKER = 4242, 1


def _tx(tx_id: int, tx_type: str, quantity: str, amount: str, day: int) -> FifoInputTransaction:
    return FifoInputTransaction(
        id=tx_id,
        broker_id=BROKER,
        asset_id=ASSET,
        date=date(2026, 1, day),
        type=tx_type,
        quantity=Decimal(quantity),
        amount=Decimal(amount),
        currency="EUR",
        cost_basis_override=None,
        cost_basis_currency=None,
    )


def _closed_lot():
    sales = ("1", "0.5", "1.5")
    rows = [_tx(1, "BUY", "3", "-100.00", 5)] + [_tx(10 + n, "SELL", f"-{quantity}", "40.00", 10 + n) for n, quantity in enumerate(sales)]
    result = run_fifo_lot_engine(rows, {BROKER: False}, target_currency="EUR")
    (lot,) = result.lots
    return lot


def _figures(lot, *, price: str = "40"):
    return lot_summary_figures(
        lot=lot,
        original_cost=lot.original_cost,
        opening_unit_price=lot.opening_unit_price,
        known_proceeds=lot.cumulative_proceeds,
        known_buybacks=Decimal("0"),
        realized_pnl=lot.realized_pnl,
        latest_market_price=Decimal(price),
        reference_unit_price=None,
        income=Decimal("0"),
        fees=Decimal("0"),
        taxes=Decimal("0"),
        estimated_mode=False,
        quote_base_quantity=1,
        closing_date=date(2026, 1, 12),
        analysis_end=date(2026, 2, 1),
    )


def test_the_three_closures_leave_a_rest_of_the_divisions():
    # The positive control: without the threshold, P&L less realized result is a rest of the divisions, not 0.
    lot = _closed_lot()
    assert lot.open_quantity == 0
    _total_value, pnl = lot_value(lot.direction, Decimal("0"), lot.cumulative_proceeds, Decimal("0"), lot.original_cost)
    rest = pnl - lot.realized_pnl
    assert rest != 0
    assert abs(rest) < CONVERSION_DUST


def test_a_closed_lot_has_no_unrealized_result():
    lot = _closed_lot()
    figures = _figures(lot)
    assert figures.market_pnl == 0
    assert figures.total_pnl == lot.realized_pnl


def test_an_unrealized_result_above_the_threshold_stays():
    # The other edge: 3 units bought for 100.00, 1 sold, 2 still open at a price a hair above their cost.
    rows = [_tx(1, "BUY", "3", "-100.00", 5), _tx(10, "SELL", "-1", "40.00", 10)]
    (lot,) = run_fifo_lot_engine(rows, {BROKER: False}, target_currency="EUR").lots
    figures = _figures(lot, price="33.3333334")
    assert figures.market_pnl is not None
    assert figures.market_pnl > CONVERSION_DUST
