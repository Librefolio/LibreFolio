"""
One home for three calculations found outside it in the second duplicates hunt (D0-bis, 16/12/2026).

Under test:

* ``financial_math/weights.py``: two sums of parts that may be missing, one rule each (M2-1).
  - ``sum_or_none``: a part missing because it is not known (a price, a rate) makes the sum unknown.
  - ``sum_absent_as_zero``: a part missing because the row has none of it (realized, income, fees) counts as zero; the
    sum is None only when no part is there, as each part says.
  ``asset_groups`` and the AI Export lot summary call them and keep no sum of their own.
* ``financial_math/fifo/events.py``: a BUY or SELL event's unit price is ``trade_amount.unit_price_on_quote_axis``
  (base 1, absolute values), the one home of a trade's unit price (M2-2). A zero quantity still raises ``ValueError``.
* ``financial_math/coupon_calendar.py``: ``linked_taxes``, the taxes linked to each income at their broker's share, as
  a positive amount to subtract (M2-4); ``portfolio/coupon_calendar.py`` keeps no loop of its own.

PURE: plain values and namespaces; no lane DB, no server, no network. Invented figures.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from types import SimpleNamespace

import pytest

from backend.app.db.models import TransactionType
from backend.app.services.ai_export.components.payloads import portfolio_broker
from backend.app.services.financial_math import coupon_calendar, trade_amount, weights
from backend.app.services.financial_math.fifo import events
from backend.app.services.financial_math.portfolio import asset_groups
from backend.app.services.portfolio import coupon_calendar as portfolio_coupon_calendar

D = Decimal


# =============================================================================
# M2-1: two sums, one rule each
# =============================================================================


@pytest.mark.parametrize(
    ("parts", "expected"),
    [([], None), ([None], None), ([None, None], None), (["0"], "0"), (["0", None], "0"), (["5", None], "5"), (["5", "-5"], "0"), (["1.5", None, "2.25"], "3.75")],
    ids=["no-part", "one-absent", "all-absent", "zero", "zero-and-absent", "five-and-absent", "cancel-out", "two-and-absent"],
)
def test_sum_absent_as_zero_counts_an_absent_part_as_zero(parts, expected):
    values = [None if part is None else D(part) for part in parts]
    total = weights.sum_absent_as_zero(values)
    assert total == (None if expected is None else D(expected))


@pytest.mark.parametrize(("parts", "expected"), [([], "0"), ([None], None), (["5", None], None), (["0", None], None), (["5", "-5"], "0")], ids=["no-part", "one-unknown", "five-and-unknown", "zero-and-unknown", "cancel-out"])
def test_sum_or_none_is_unknown_as_soon_as_one_part_is(parts, expected):
    values = [None if part is None else D(part) for part in parts]
    assert weights.sum_or_none(values) == (None if expected is None else D(expected))


def test_the_group_and_the_lot_summary_keep_no_sum_of_their_own():
    assert not hasattr(asset_groups, "_sum_present"), "asset_groups: call weights.sum_absent_as_zero"
    assert not hasattr(portfolio_broker, "_sum_known_amounts"), "AI Export lot summary: call weights.sum_or_none"


# =============================================================================
# M2-2: a FIFO event's unit price from the one home
# =============================================================================


def test_a_fifo_unit_price_is_the_home_unit_price(monkeypatch):
    real = trade_amount.unit_price_on_quote_axis
    asked: list[tuple[Decimal, Decimal, int | None]] = []

    def spy(quantity: Decimal, amount: Decimal, quote_base_quantity: int | None) -> Decimal:
        asked.append((quantity, amount, quote_base_quantity))
        return real(quantity, amount, quote_base_quantity)

    monkeypatch.setattr(events, "unit_price_on_quote_axis", spy)
    assert events._unit_price(D("-1002.50"), D("-4")) == D("250.625")
    assert asked == [(D("4"), D("1002.50"), None)], f"one call, absolute values, base 1: {asked}"


def test_a_fifo_unit_price_of_a_zero_quantity_still_raises_value_error():
    with pytest.raises(ValueError):
        events._unit_price(D("10"), D("0"))


# =============================================================================
# M2-4: the taxes linked to a coupon, in the home
# =============================================================================


def _tx(tx_id: int, tx_type: TransactionType, amount: str, *, broker_id: int = 1, parent: int | None = None, currency: str = "EUR") -> SimpleNamespace:
    return SimpleNamespace(id=tx_id, type=tx_type, amount=D(amount), currency=currency, date=date(2026, 3, 1), broker_id=broker_id, asset_id=7, parent_transaction_id=parent)


def test_linked_taxes_are_summed_by_income_at_the_brokers_share():
    transactions = [
        _tx(10, TransactionType.INTEREST, "40", broker_id=1),
        _tx(11, TransactionType.TAX, "-6", broker_id=1, parent=10),
        _tx(12, TransactionType.TAX, "-4", broker_id=2, parent=10),
        _tx(13, TransactionType.TAX, "-9", broker_id=1),  # linked to nothing: not a coupon's tax
        _tx(14, TransactionType.FEE, "-2", broker_id=1, parent=10),  # a fee, not a tax
        _tx(20, TransactionType.INTEREST, "8", broker_id=2),
        _tx(21, TransactionType.TAX, "-2", broker_id=2, parent=20),
    ]
    shares = {1: D("1"), 2: D("0.5")}

    assert coupon_calendar.linked_taxes(transactions, shares) == {10: {"EUR": D("8.0")}, 20: {"EUR": D("1.0")}}


def test_linked_taxes_keep_each_currency_apart():
    transactions = [_tx(10, TransactionType.INTEREST, "100", currency="USD"), _tx(11, TransactionType.TAX, "-12.50", parent=10), _tx(12, TransactionType.TAX, "-3", parent=10, currency="USD")]

    assert coupon_calendar.linked_taxes(transactions, {1: D("1")}) == {10: {"EUR": D("12.50"), "USD": D("3")}}, "PF-H2: never 15.50 of nothing"


def test_the_net_of_an_income_is_unknown_with_a_tax_unknown():
    assert coupon_calendar.net_of_taxes(D("100"), [D("3"), D("13.75")]) == D("83.25")
    assert coupon_calendar.net_of_taxes(D("100"), []) == D("100")
    assert coupon_calendar.net_of_taxes(D("100"), [D("3"), None]) is None


def test_the_portfolio_coupon_calendar_keeps_no_tax_loop_of_its_own():
    assert not hasattr(portfolio_coupon_calendar, "_linked_taxes"), "portfolio/coupon_calendar.py: call financial_math.coupon_calendar.linked_taxes"
