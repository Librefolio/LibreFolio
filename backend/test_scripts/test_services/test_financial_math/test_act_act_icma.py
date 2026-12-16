"""
Anchored coupon dates and ACT/ACT ICMA (PF-C1): ``financial_math/interest.py``.

Pinned:

1. ``anchored_coupon_date(anchor, months)``: each date is counted from the anchor itself, never from the previous
   date, so an end-of-month anchor gives the last day of every month and a 30 never drifts (31 → 28 → 28):
   2031-03-31 −1 = 02-28, −2 = 01-31; 2028-08-31 −6 = 2028-02-29 (leap); 2030-05-30 −3 = 2030-02-28 and −6 =
   2029-11-30; a positive count goes forward (2030-06-15 +12 = 2031-06-15).
2. ``act_act_icma_fraction(start, end, *, anchor, months)``: a whole regular period is exactly 1 ÷ coupons a year
   (semiannual 0.5, quarterly end-of-month 1/4, annual 1); a short first coupon is days ÷ (period length × coupons a
   year); a long first coupon is one part of the earlier period plus the whole later one; an empty or reversed span is 0.

All dates are invented. Red before PF-C1: both functions raise ``NotImplementedError``; they are read in a fixture so
each test fails on its own.

PURE: no database, no server, no network.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from types import SimpleNamespace

import pytest

TOLERANCE = Decimal("1e-20")


@pytest.fixture
def interest() -> SimpleNamespace:
    """The two names under test, imported in the test's own setup (never at collection)."""
    from backend.app.services.financial_math import interest as module  # noqa: PLC0415 — red per test, not at collection

    return SimpleNamespace(anchored=module.anchored_coupon_date, icma=module.act_act_icma_fraction)


# =============================================================================
# 1. anchored_coupon_date
# =============================================================================


def test_anchored_end_of_month_one_back(interest):
    assert interest.anchored(date(2031, 3, 31), -1) == date(2031, 2, 28)


def test_anchored_end_of_month_two_back_is_not_drifted(interest):
    assert interest.anchored(date(2031, 3, 31), -2) == date(2031, 1, 31)


def test_anchored_leap_february(interest):
    assert interest.anchored(date(2028, 8, 31), -6) == date(2028, 2, 29)


def test_anchored_day_30_is_clamped_then_recovered(interest):
    assert interest.anchored(date(2030, 5, 30), -3) == date(2030, 2, 28)
    assert interest.anchored(date(2030, 5, 30), -6) == date(2029, 11, 30)


def test_anchored_end_of_month_rule_on_short_months(interest):
    """The end-of-month rule holds for any month's last day, not only the 31st: a maturity on 30 April pays on
    31 October, one on 28 February of a common year on 31 August (pinned pending the designer, PF-C1)."""
    assert interest.anchored(date(2030, 4, 30), -6) == date(2029, 10, 31)
    assert interest.anchored(date(2031, 2, 28), -6) == date(2030, 8, 31)


def test_anchored_forward(interest):
    assert interest.anchored(date(2030, 6, 15), 12) == date(2031, 6, 15)


# =============================================================================
# 2. act_act_icma_fraction
# =============================================================================


def test_icma_regular_semiannual_period_is_half(interest):
    value = interest.icma(date(2026, 12, 15), date(2027, 6, 15), anchor=date(2030, 6, 15), months=6)
    assert value == Decimal("0.5")


def test_icma_regular_quarterly_end_of_month_period_is_quarter(interest):
    value = interest.icma(date(2027, 12, 31), date(2028, 3, 31), anchor=date(2031, 3, 31), months=3)
    assert value == Decimal(1) / Decimal(4)


def test_icma_regular_annual_period_is_one(interest):
    value = interest.icma(date(2027, 6, 15), date(2028, 6, 15), anchor=date(2030, 6, 15), months=12)
    assert value == Decimal(1)


def test_icma_short_first_coupon(interest):
    # 2027-03-01 → 2027-06-15 is 106 days of the 182-day period 2026-12-15 → 2027-06-15, two coupons a year.
    value = interest.icma(date(2027, 3, 1), date(2027, 6, 15), anchor=date(2030, 6, 15), months=6)
    assert abs(value - Decimal(106) / Decimal(182 * 2)) < TOLERANCE


def test_icma_long_first_coupon(interest):
    # 75 days of the 183-day period 2026-06-15 → 2026-12-15, then the whole period to 2027-06-15.
    value = interest.icma(date(2026, 10, 1), date(2027, 6, 15), anchor=date(2030, 6, 15), months=6)
    assert abs(value - (Decimal(75) / Decimal(183 * 2) + Decimal("0.5"))) < TOLERANCE


def test_icma_empty_span_is_zero(interest):
    day = date(2027, 3, 1)
    assert interest.icma(day, day, anchor=date(2030, 6, 15), months=6) == Decimal(0)


def test_icma_reversed_span_is_zero(interest):
    value = interest.icma(date(2027, 6, 15), date(2027, 3, 1), anchor=date(2030, 6, 15), months=6)
    assert value == Decimal(0)
