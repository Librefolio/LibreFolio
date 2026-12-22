"""TJ-P0b: the TWRR of a day on which new money comes in and is invested, as pure arithmetic.

The rule, one place only: ``calculate_twrr_period_series`` (``financial_math/returns.py``), which every reader goes
through (``period_twrr``, ``calculate_twrr_series``). V0 is the value the sub-period starts from, V1 the one it ends on, F
the net inflow, G ``NAVSnapshot.purchase_gain`` of the ending snapshot: what the day's purchases made from the price paid
to the close, their linked costs taken off.

* F > 0 and G != 0: r = (V1 - F - G) / V0 * V1 / (V1 - G) - 1;
* F <= 0, G = 0, or V1 - G at or below zero: today's (V1 - F - V0) / V0, digit for digit;
* V0 = 0: V1 / (V1 - G) - 1 with F > 0, else 0. Below zero: ``test_twrr_below_zero.py``.

``NAVSnapshot(purchase_gain=...)`` is written inside the tests, so before the field exists each test that needs it fails
by itself (TypeError, unexpected keyword) and the pins on today's rule stay green.

Isolation: PURE. Runs in ``./dev.py test services financial-math`` (the whole directory is collected).
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest

from backend.app.services.financial_math.returns import (
    CashFlowInput,
    NAVSnapshot,
    calculate_twrr_period_series,
    calculate_twrr_series,
    period_twrr,
    rebase_to_period,
)

D = Decimal
D0 = date(2025, 3, 3)
D1, D2 = D0 + timedelta(days=1), D0 + timedelta(days=2)
#: The order of the operations is the implementation's: a new-rule Decimal is equal but for its last digits.
TOL = D("1e-24")


def _day(v0: str, v1: str, inflow: str, gain: str | None = None) -> Decimal:
    """The unrounded return of one sub-period. ``inflow``: money in above zero (a CashFlowInput has the opposite sign).
    Without ``gain`` the snapshots are built with two fields, as every caller did before the lot."""
    ending = NAVSnapshot(D1, D(v1)) if gain is None else NAVSnapshot(date=D1, nav=D(v1), purchase_gain=D(gain))
    flows = [CashFlowInput(D1, -D(inflow))] if D(inflow) else []
    (point,) = calculate_twrr_period_series([NAVSnapshot(D0, D(v0)), ending], flows)
    return point.period_return


def _same_digits(left: Decimal, right: Decimal) -> bool:
    return left.as_tuple() == right.as_tuple()


class TestTodaysRule:
    """Green before and after the lot: no snapshot here carries a purchase gain."""

    @pytest.mark.parametrize(("v0", "v1", "inflow"), [("7", "11", "3"), ("7", "5", "-1"), ("3", "10", "0"), ("7", "4950", "5000")])
    def test_without_the_field(self, v0, v1, inflow):
        assert _same_digits(_day(v0, v1, inflow), (D(v1) - D(inflow) - D(v0)) / D(v0))

    def test_from_a_value_of_zero(self):
        assert _day("0", "4900", "5000") == 0


class TestTheFieldIsOptional:
    def test_a_snapshot_without_a_purchase_has_a_gain_of_zero(self):
        assert NAVSnapshot(D0, D("1")).purchase_gain == D("0")


class TestTheRule:
    @pytest.mark.parametrize(
        ("v0", "v1", "inflow", "gain", "percent"),
        [
            pytest.param("50", "4950", "5000", "-100", "-1.9802", id="small-then-large"),
            pytest.param("1000", "1530", "500", "10", "2.6711", id="bought-at-yesterdays-price"),
            pytest.param("50", "4947", "5000", "-103", "-2.0396", id="with-a-linked-fee"),
            pytest.param("1000", "11020", "10000", "20", "0.1818", id="old-cash-invested"),
            pytest.param("1000", "10780", "10000", "-200", "-3.7851", id="a-slice"),
        ],
    )
    def test_the_day_is_split_at_the_purchase(self, v0, v1, inflow, gain, percent):
        """Up to the purchase what was there earns on V0; after it the purchases earn on the whole value."""
        value0, value1, money, made = D(v0), D(v1), D(inflow), D(gain)
        got = _day(v0, v1, inflow, gain)
        assert abs(got - ((value1 - money - made) / value0 * value1 / (value1 - made) - 1)) < TOL
        assert (got * 100).quantize(D("0.0001")) == D(percent)

    def test_the_card_and_the_line_read_it(self):
        """50, then 5 000 more invested at 100 and closing at 98: -1.98 %, not -200 %."""
        navs = [NAVSnapshot(date=D0, nav=D("50")), NAVSnapshot(date=D1, nav=D("4950"), purchase_gain=D("-100"))]
        flows = [CashFlowInput(D0, D("-50")), CashFlowInput(D1, D("-5000"))]
        assert period_twrr(navs, flows) == D("-0.019802")
        assert [point.twrr for point in calculate_twrr_series(navs, flows)] == [D("-0.019802")]

    def test_the_days_after_compound_on_it(self):
        """The gain belongs to its own sub-period: D2 is +10 % on 4 950, with no flow and no gain."""
        navs = [NAVSnapshot(date=D0, nav=D("50")), NAVSnapshot(date=D1, nav=D("4950"), purchase_gain=D("-100")), NAVSnapshot(date=D2, nav=D("5445"))]
        first, second = calculate_twrr_period_series(navs, [CashFlowInput(D1, D("-5000"))])
        assert second.period_return == D("0.1")
        assert abs(second.wealth_index - (1 + first.period_return) * D("1.1")) < TOL
        assert abs(second.cumulative_twrr - (D("4950") / D("5050") * D("1.1") - 1)) < TOL


class TestWhereTodaysRuleStays:
    """The gain is given, and changes nothing."""

    @pytest.mark.parametrize(
        ("v0", "v1", "inflow", "gain"),
        [
            pytest.param("7", "11", "3", "0", id="no-gain-on-an-inflow"),
            pytest.param("7", "5", "-1", "-2", id="outflow"),
            pytest.param("7", "10", "0", "2", id="no-flow"),
            pytest.param("7", "500", "5000", "600", id="value-less-gain-below-zero"),
            pytest.param("7", "500", "5000", "500", id="value-less-gain-zero"),
        ],
    )
    def test_the_same_digits_as_without_the_field(self, v0, v1, inflow, gain):
        assert _same_digits(_day(v0, v1, inflow, gain), _day(v0, v1, inflow))

    def test_a_deposit_and_a_larger_withdrawal_are_an_outflow(self):
        """The net flow of the sub-period decides, not each flow: +500 and -600."""
        flows = [CashFlowInput(D1, D("-500")), CashFlowInput(D1, D("600"))]
        (point,) = calculate_twrr_period_series([NAVSnapshot(date=D0, nav=D("700")), NAVSnapshot(date=D1, nav=D("590"), purchase_gain=D("-10"))], flows)
        assert _same_digits(point.period_return, D("-10") / D("700"))

    def test_from_a_value_of_zero_without_new_money(self):
        """Nothing before and nothing in: there is no money to measure a gain on."""
        assert _day("0", "25", "0", "5") == 0


class TestFromZero:
    """New money that finds nothing before it earns from the price paid: V1 / (V1 - G) - 1."""

    def test_on_the_value(self):
        assert _day("0", "4900", "5000", "-100") == D("-0.02")


class TestRebase:
    def test_the_period_keeps_the_gain_of_its_days(self):
        """From D1 on: the opening day's own purchase is inside the opening value; D2's gain still counts."""
        navs = [NAVSnapshot(date=D0, nav=D("50")), NAVSnapshot(date=D1, nav=D("1000"), purchase_gain=D("7")), NAVSnapshot(date=D2, nav=D("1530"), purchase_gain=D("10"))]
        flows = [CashFlowInput(D1, D("-943")), CashFlowInput(D2, D("-500"))]
        period = rebase_to_period(navs, flows, D1)
        assert [(snapshot.date, snapshot.purchase_gain) for snapshot in period.nav_snapshots] == [(D1, D("7")), (D2, D("10"))]
        assert period_twrr(period.nav_snapshots, period.cash_flows) == D("0.026711")
