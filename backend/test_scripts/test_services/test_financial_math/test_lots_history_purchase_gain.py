"""TJ-P0b: ``build_performance_history`` (``financial_math/lots/histories.py``) reads new money as the portfolio does.

In a slice every purchase is new money. The lots opened by a BUY give the day's purchase gain G: their units at the close,
or at the sale price when sold the same day, less what was paid. The TWRR of that day is then the rule of
``calculate_twrr_period_series`` (``test_twrr_purchase_gain.py``), on the exposure when the scope holds a short.

The books are replayed by the real lot engine (pure); marks in EUR. The expected numbers are worked out in each test from
its own prices and quantities. The TWRR of day 1 is that day's return: day 0 is the first snapshot.

Isolation: PURE. Runs in ``./dev.py test services financial-math`` (the whole directory is collected).
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest

from backend.app.db.models import Transaction, TransactionType
from backend.app.services.financial_math.fifo.engine import run_fifo_lot_engine
from backend.app.services.financial_math.lots.conversions import FxRateResolver
from backend.app.services.financial_math.lots.histories import PerformanceHistoryPoint, PerformanceSourceContext, build_performance_history, group_closures, group_fragments

D = Decimal
T = TransactionType
D0 = date(2025, 3, 3)
LONG_BROKER, SHORT_BROKER = 1, 2


def _tx(tx_id: int, kind: TransactionType, day: int, quantity: str, amount: str, broker_id: int = LONG_BROKER, **extra) -> Transaction:
    return Transaction(id=tx_id, broker_id=broker_id, asset_id=7, type=kind, date=D0 + timedelta(days=day), quantity=D(quantity), amount=D(amount), currency="EUR", **extra)


def _history(rows: list[Transaction], marks: list[str | None], *, at_cost_until: date | None = None) -> list[PerformanceHistoryPoint]:
    """One point a day from day 0, over both brokers; only the second may go short."""
    result = run_fifo_lot_engine(rows, {LONG_BROKER: False, SHORT_BROKER: True}, target_currency="EUR")
    assert result.analysis_status != "FAILED", f"precondition: the engine replays the book, got {result.issues}"
    days = [D0 + timedelta(days=index) for index in range(len(marks))]
    return build_performance_history(
        scope_broker_ids=[LONG_BROKER, SHORT_BROKER],
        history_dates=days,
        market_prices={day: None if mark is None else D(mark) for day, mark in zip(days, marks, strict=True)},
        asset_currency="EUR",
        fx_resolver=FxRateResolver("EUR"),
        context=PerformanceSourceContext(
            transactions=rows,
            engine_result=result,
            lots_by_id={lot.lot_id: lot for lot in result.lots},
            fragments_by_lot=group_fragments(result.fragment_intervals),
            closures_by_lot=group_closures(result.closures),
            tx_by_id={row.id: row for row in rows},
        ),
        quote_base_quantity=1,
        at_cost_until=at_cost_until,
    )


def _split_day(v0: str, v1: str, inflow: str, gain: str) -> Decimal:
    return ((D(v1) - D(inflow) - D(gain)) / D(v0) * D(v1) / (D(v1) - D(gain)) - 1).quantize(D("0.000001"))


HELD = _tx(1, T.BUY, 0, "10", "-1000")


def test_a_large_purchase_next_to_a_small_holding():
    """10 at 100, then 100 more at 100; the close is 98. V1 = 110 * 98, G = 100 * 98 - 10 000. Today: -22 %."""
    points = _history([HELD, _tx(2, T.BUY, 1, "100", "-10000")], ["100", "98"])
    assert points[1].twrr == _split_day("1000", "10780", "10000", "-200") == D("-0.037851")


def test_the_simple_roi_does_not_move():
    """Only the TWRR reads the purchase gain: ROI = (10 780 - 11 000) / 11 000."""
    assert _history([HELD, _tx(2, T.BUY, 1, "100", "-10000")], ["100", "98"])[1].roi == D("-0.02")


def test_a_linked_fee_is_not_in_this_series():
    """The value and the flows of a slice hold no fee, so its purchase gain holds none either."""
    purchase = _tx(2, T.BUY, 1, "100", "-10000")
    fee = _tx(3, T.FEE, 1, "0", "-50", parent_transaction_id=2)
    assert _history([HELD, purchase, fee], ["100", "98"])[1].twrr == D("-0.037851")


def test_units_bought_and_sold_the_same_day_count_at_the_sale_price():
    """100 bought at 100, then 60 sold at 97: the 10 held before go first, 50 of the new ones follow, 50 stay at 98.
    V1 = 50 * 98, F = 10 000 - 5 820, G = 50 * 97 + 50 * 98 - 10 000 = -250."""
    points = _history([HELD, _tx(2, T.BUY, 1, "100", "-10000"), _tx(3, T.SELL, 1, "-60", "5820")], ["100", "98"])
    assert points[1].twrr == _split_day("1000", "4900", "4180", "-250") == D("-0.077087")


def test_a_long_bought_next_to_a_short_is_read_on_the_exposure():
    """10 sold short at 100 at one broker; 50 bought at 100 at the other the day after; the close is 98.
    The short made 20 on 1 000; the purchase lost 100 on 5 980. Today: -8 %."""
    rows = [_tx(1, T.SELL, 0, "-10", "1000", SHORT_BROKER), _tx(2, T.BUY, 1, "50", "-5000")]
    expected = (D("1.02") * (1 - D("100") / D("5980")) - 1).quantize(D("0.000001"))
    assert _history(rows, ["100", "98"])[1].twrr == expected == D("0.002943")


def test_the_units_that_cover_a_short_are_not_a_purchase():
    """15 bought at 100 where 10 are short: 10 cover, 5 open a long. The cover made nothing (sold and bought at 100) and
    the 5 lost 10 on 500: V1 = E1 = 490, F = 1 500, G = 5 * 98 - 500 = -10. All 15 as a purchase would give -3.88 %."""
    rows = [_tx(1, T.SELL, 0, "-10", "1000", SHORT_BROKER), _tx(2, T.BUY, 1, "15", "-1500", SHORT_BROKER)]
    assert _history(rows, ["100", "98"])[1].twrr == D("-0.02")


@pytest.mark.parametrize(
    ("rows", "marks", "at_cost_until", "twrr"),
    [
        pytest.param([HELD], ["100", "98"], None, "-0.02", id="no-movement"),
        pytest.param([HELD, _tx(2, T.SELL, 1, "-4", "400")], ["100", "98"], None, "-0.012", id="a-sale"),
        # Not a purchase: units brought in kind at a cost keep today's rule, (10 780 - 10 000 - 1 000) / 1 000
        pytest.param([HELD, _tx(2, T.ADJUSTMENT, 1, "100", "0", cost_basis_override=D("100"), cost_basis_currency="EUR")], ["100", "98"], None, "-0.22", id="in-kind"),
        # A net outflow: 1 bought at 100, 5 sold at 100; V1 = 6 * 98, F = -400
        pytest.param([HELD, _tx(2, T.BUY, 1, "1", "-100"), _tx(3, T.SELL, 1, "-5", "500")], ["100", "98"], None, "-0.012", id="net-outflow"),
        # Valued at cost: the 100 bought at 120 are worth what they cost, never the average cost of the 110 units
        pytest.param([HELD, _tx(2, T.BUY, 1, "100", "-12000")], [None, None], D0 + timedelta(days=1), "0", id="at-cost"),
    ],
)
def test_the_days_that_keep_todays_rule(rows, marks, at_cost_until, twrr):
    assert _history(rows, marks, at_cost_until=at_cost_until)[1].twrr == D(twrr)
