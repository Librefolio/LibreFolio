"""R17: a sub-period of the TWRR that starts below zero returns 0.

A portfolio in debt (V0 < 0) has no return: divided by a negative value, a gain of 50 on -100 reads -50 %, and a purchase
that lost 100 reads +100 %. ``calculate_twrr_period_series`` gives 0, whatever came in or went out, and the days after it
compound on nothing wrong. A sub-period that starts from exactly 0 has its own rule (new money counts from the price paid).

``exposure_by_date`` is a size, never below zero: with shorts in the scope a negative value says nothing about the money at
stake, and the return stays.

Isolation: PURE. Runs in ``./dev.py test services financial-math`` (the whole directory is collected).
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest

from backend.app.services.financial_math.returns import CashFlowInput, NAVSnapshot, TWRRPeriodPoint, calculate_twrr_period_series

D = Decimal
D0 = date(2025, 3, 3)


def _series(*days: tuple[str, str, str], exposure: tuple[str, ...] | None = None) -> list[TWRRPeriodPoint]:
    """``days``: value, money that came in (above zero) and purchase gain, one a day from D0."""
    dates = [D0 + timedelta(days=index) for index in range(len(days))]
    navs = [NAVSnapshot(date=day, nav=D(nav), purchase_gain=D(gain)) for day, (nav, _inflow, gain) in zip(dates, days, strict=True)]
    flows = [CashFlowInput(day, -D(inflow)) for day, (_nav, inflow, _gain) in zip(dates, days, strict=True) if D(inflow)]
    return calculate_twrr_period_series(navs, flows, exposure_by_date=None if exposure is None else dict(zip(dates, map(D, exposure), strict=True)))


class TestFromBelowZero:
    @pytest.mark.parametrize(
        ("v1", "inflow", "gain"),
        [
            pytest.param("-50", "0", "0", id="no-flow"),
            pytest.param("40", "0", "0", id="no-flow-back-above-zero"),
            pytest.param("4800", "5000", "-100", id="deposit-invested-at-a-loss"),
            pytest.param("4950", "5000", "0", id="deposit-beside-a-gain-of-what-was-there"),
            pytest.param("5000", "5000", "100", id="deposit-that-ends-on-its-own-size"),
            pytest.param("-250", "-200", "0", id="withdrawal"),
        ],
    )
    def test_the_sub_period_returns_zero(self, v1, inflow, gain):
        (point,) = _series(("-100", "0", "0"), (v1, inflow, gain))
        assert (point.period_return, point.wealth_index, point.cumulative_twrr) == (0, 1, 0)

    @pytest.mark.parametrize(
        ("back_above", "after"),
        [
            # -100, then 5 000 come in and 100 are lost; the day after 4 800 become 5 280
            pytest.param(("4800", "5000", "-100"), "5280", id="deposit-invested-at-a-loss"),
            # -100 becomes 50 with no flow, then 55
            pytest.param(("50", "0", "0"), "55", id="no-flow"),
        ],
    )
    def test_the_days_after_compound_on_their_own_return(self, back_above, after):
        returns = [point.period_return for point in _series(("-100", "0", "0"), back_above, (after, "0", "0"))]
        assert returns == [0, D("0.1")]
        assert _series(("-100", "0", "0"), back_above, (after, "0", "0"))[-1].cumulative_twrr == D("0.1")

    def test_the_fall_below_zero_itself_keeps_its_return(self):
        """100 becomes -50, a loss of 150 on 100; then -50 becomes -20, and 0 joins the chain, not -60 %."""
        fall, after = _series(("100", "0", "0"), ("-50", "0", "0"), ("-20", "0", "0"))
        assert (fall.period_return, after.period_return, after.cumulative_twrr) == (D("-1.5"), 0, D("-1.5"))


class TestTheRulesBesideIt:
    def test_one_cent_above_zero_is_divided_as_always(self):
        assert _series(("0.01", "0", "0"), ("0.02", "0", "0"))[0].period_return == 1

    def test_from_exactly_zero_new_money_counts_from_the_price_paid(self):
        """The two rules meet at 0 and do not mix: 5 000 invested and now 4 900, from 0 and from one cent below it."""
        assert _series(("0", "0", "0"), ("4900", "5000", "-100"))[0].period_return == D("-0.02")
        assert _series(("-0.01", "0", "0"), ("4899.99", "5000", "-100"))[0].period_return == 0

    def test_on_the_exposure_a_negative_value_keeps_its_return(self):
        """10 sold short at 100, now at 98: the value goes from -1 000 to -980, and the short made 20 on 1 000."""
        (point,) = _series(("-1000", "0", "0"), ("-980", "0", "0"), exposure=("1000", "980"))
        assert point.period_return == D("0.02")
