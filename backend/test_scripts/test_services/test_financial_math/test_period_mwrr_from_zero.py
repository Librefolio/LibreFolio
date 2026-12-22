"""TJ-P0b, C8: the MWRR of a period that opens from zero starts from what its money was put to work at.

``period_mwrr`` and ``period_mwrr_series`` of ``financial_math/returns.py`` with ``opening_value``, the close of the opening
day less that day's purchase gain: it takes the place of the first snapshot's value, on the same date. At zero or below there
is nothing to measure a rate on, so there is none, neither on the card nor on the line. Without it, today's rule
(``test_period_mwrr.py``). Who computes it and when: ``test_portfolio_twrr_zero_start_and_free_costs.py``.

Invented numbers over 365 days, where the rate of one sum is its plain return. Isolation: PURE, no database.
Runs in ``./dev.py test services financial-math`` (the whole directory is collected).
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest

from backend.app.services.financial_math.returns import CashFlowInput, NAVSnapshot, period_mwrr, period_mwrr_series

D = Decimal
START = date(2025, 1, 1)
END = START + timedelta(days=365)
#: 5 000 come in on the first day and close at 4 900; 1 000 more on day 100, and everything stands still.
ONE_DEPOSIT = [CashFlowInput(START, D("-5000"))]
TWO_DEPOSITS = [*ONE_DEPOSIT, CashFlowInput(START + timedelta(days=100), D("-1000"))]


def _navs(*values: tuple[int, str]) -> list[NAVSnapshot]:
    return [NAVSnapshot(START + timedelta(days=day), D(value)) for day, value in values]


FLAT = _navs((0, "4900"), (100, "4900"), (365, "4900"))
FLAT_THEN_MORE = _navs((0, "4900"), (100, "5900"), (200, "5900"), (365, "5900"))


def test_the_price_paid_is_the_capital():
    assert period_mwrr(FLAT, ONE_DEPOSIT, END, D("4900"), opening_value=D("5000")).mwrr == D("-0.02")
    assert period_mwrr(FLAT, ONE_DEPOSIT, END, D("4900")).mwrr == 0, "without it, the opening close"


def test_it_belongs_to_the_first_snapshot_by_date():
    assert period_mwrr(FLAT[::-1], ONE_DEPOSIT, END, D("4900"), opening_value=D("5000")).mwrr == D("-0.02")
    assert period_mwrr_series(FLAT[::-1], ONE_DEPOSIT, opening_value=D("5000"))[-1].mwrr == D("-0.02")


@pytest.mark.parametrize("opening_value", [None, D("5000"), D("4900"), D("0"), D("-9")])
@pytest.mark.parametrize(("navs", "flows"), [(FLAT, ONE_DEPOSIT), (FLAT_THEN_MORE, TWO_DEPOSITS)], ids=["one-deposit", "two-deposits"])
def test_every_point_of_the_line_is_the_card_of_the_period_ending_there(navs, flows, opening_value):
    line = period_mwrr_series(navs, flows, opening_value=opening_value)
    cards = [period_mwrr(navs[: index + 1], flows, navs[index].date, navs[index].nav, opening_value=opening_value) for index in range(1, len(navs))]
    assert line == cards


@pytest.mark.parametrize("opening_value", [D("0"), D("-9"), D("-90")])
@pytest.mark.parametrize(("navs", "flows"), [(FLAT, ONE_DEPOSIT), (FLAT_THEN_MORE, TWO_DEPOSITS)], ids=["one-deposit", "two-deposits"])
def test_no_rate_from_a_price_of_zero_or_less(navs, flows, opening_value):
    assert period_mwrr(navs, flows, END, navs[-1].nav, opening_value=opening_value).mwrr is None
    assert {point.mwrr for point in period_mwrr_series(navs, flows, opening_value=opening_value)} == {None}
