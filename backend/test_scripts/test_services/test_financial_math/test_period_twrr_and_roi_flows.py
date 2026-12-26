"""MF-K3 (workstream MF, wave 6) — the Dashboard's TWRR and simple ROI: one rule for the card and the line.

Module under test: ``backend/app/services/financial_math/returns.py``. New in the working tree (HEAD ``33b66ba1c`` has
none of them):

* ``PeriodTWRRPoint`` and ``period_twrr_series(navs, flows)``: at every snapshot after the first the cumulative TWRR
  (``calculate_twrr_series``). A portfolio emptied to exactly 0 keeps the return it had reached, that of its last day
  included, until money comes back (developer, 23/12/2026; the MWRR has none there, D-MF5). None where the NAV is below
  zero, where all was lost, and at a zero that follows no value. The sub-periods after it keep compounding (a sub-period
  starting from 0 returns 0). Empty without two snapshots or without flows;
* ``period_twrr(navs, flows)``: the last point of that series — the card is the line's last point;
* ``period_roi_cash_flows(navs, flows, date_from)``: the flows the period's simple ROI counts its capital from: the
  rebased ones (``rebase_to_period``), except when ``date_from`` precedes every snapshot — then every flow, the first
  day's deposit included (the rebase leaves it out, being inside the first NAV);
* ``calculate_simple_roi_series(navs, flows)`` of a portfolio emptied (developer, 23/12/2026): from that day on the gain is
  divided by all the money that came in, not by what is left of it after the withdrawals;
* ``annualizes(days)``: the floor of ``cumulative_to_annualized`` as a predicate.

Isolation: PURE — no database, no server, no network, no clock. Runs in ``./dev.py test services financial-math``;
alone: ``./dev.py test services financial-math test_period_twrr_and_roi_flows``.

Reference: backend/app/services/financial_math/returns.py (period_twrr_series, period_twrr, period_roi_cash_flows,
rebase_to_period, calculate_twrr_series, calculate_simple_roi_series).
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from backend.app.services.financial_math.returns import (
    CashFlowInput,
    NAVSnapshot,
    PeriodTWRRPoint,
    annualizes,
    calculate_simple_roi_series,
    calculate_twrr_series,
    period_roi_cash_flows,
    period_twrr,
    period_twrr_series,
    rebase_to_period,
)

D = Decimal

D1, D2, D3, D4, D5 = (date(2025, 3, day) for day in (3, 4, 5, 6, 7))

#: Deposit 1 000 on D1, +10 % to D2, everything withdrawn on D3 (NAV 0), 500 deposited again on D4, +10 % to D5.
REFILLED_NAVS = [NAVSnapshot(D1, D("1000")), NAVSnapshot(D2, D("1100")), NAVSnapshot(D3, D("0")), NAVSnapshot(D4, D("500")), NAVSnapshot(D5, D("550"))]
REFILLED_FLOWS = [CashFlowInput(D1, D("-1000")), CashFlowInput(D3, D("1100")), CashFlowInput(D4, D("-500"))]


def _by_date(points: list[PeriodTWRRPoint]) -> dict[date, Decimal | None]:
    return {point.date: point.twrr for point in points}


class TestPeriodTwrrSeries:
    def test_an_emptied_day_keeps_its_return_and_a_refill_compounds_on_it(self):
        """D2 +10 %; D3 the NAV is 0, at the last close: still 10 %; D4 refilled: 10 %; D5 another +10 %: 21 %."""
        series = _by_date(period_twrr_series(REFILLED_NAVS, REFILLED_FLOWS))
        assert series == {D2: D("0.1"), D3: D("0.1"), D4: D("0.1"), D5: D("0.21")}, series

    @pytest.mark.parametrize(
        ("navs", "flows", "expected"),
        [
            # 1 000, then 990 withdrawn: that day made -1 %, and the days after it nothing
            pytest.param(("1000", "0", "0", "0"), {2: "-990"}, ("-0.01", "-0.01", "-0.01"), id="stands-until-the-end"),
            pytest.param(("1000", "0", "0", "500"), {2: "-990", 4: "500"}, ("-0.01", "-0.01", "-0.01"), id="stands-until-money-returns"),
            pytest.param(("1000", "500", "0", "0"), {3: "-600"}, ("-0.5", "-0.4", "-0.4"), id="after-a-loss"),
            pytest.param(("1000", "0", "0", "0"), {}, (None, None, None), id="all-lost"),
            pytest.param(("1000", "0", "0", "500"), {4: "500"}, (None, None, "-1"), id="all-lost-then-money-in"),
            pytest.param(("1000", "0", "500", "0"), {3: "500", 4: "-600"}, (None, "-1", None), id="all-lost-then-filled-and-emptied"),
            pytest.param(("1000", "-5", "0", "0"), {3: "5"}, (None, None, None), id="a-debt-paid-back"),
            pytest.param(("1000", "0", "-5", "0"), {2: "-990", 4: "5"}, ("-0.01", None, None), id="a-debt-after-it"),
            pytest.param(("0", "0", "500", "0"), {3: "500", 4: "-510"}, (None, "0", "0.02"), id="opens-on-nothing"),
            # Within a millionth of everything: a return, not a total loss
            pytest.param(("1000", "0", "0", "0"), {2: "-0.0001"}, ("-1.000000", "-1.000000", "-1.000000"), id="almost-all-lost"),
        ],
    )
    def test_what_a_value_of_zero_shows(self, navs, flows, expected):
        """``flows``: the money put in on a day, from 1 000 or nothing on the first. A zero follows a value, or nothing."""
        days = (D1, D2, D3, D4)
        snapshots = [NAVSnapshot(day, D(nav)) for day, nav in zip(days, navs, strict=True)]
        money = [CashFlowInput(D1, D("-1000")), *(CashFlowInput(days[number - 1], -D(amount)) for number, amount in flows.items())]
        shown = period_twrr_series(snapshots, money)
        assert [point.twrr for point in shown] == [None if value is None else D(value) for value in expected]
        assert period_twrr(snapshots, money) == shown[-1].twrr

    def test_a_day_in_and_out_from_nothing_has_no_return(self):
        """The period opens from zero and closes its first day at zero: no value ever measured what that day made."""
        snapshots = [NAVSnapshot(D1, D("0"), D("-10")), NAVSnapshot(D2, D("0"))]
        assert _by_date(period_twrr_series(snapshots, [CashFlowInput(D1, D("-10"))], opens_from_zero=True)) == {D1: None, D2: None}

    def test_a_negative_value_has_no_twrr(self):
        navs = [NAVSnapshot(D1, D("1000")), NAVSnapshot(D2, D("-5"))]
        flows = [CashFlowInput(D1, D("-1000"))]
        assert _by_date(period_twrr_series(navs, flows)) == {D2: None}

    def test_the_points_are_house_points(self):
        points = period_twrr_series(REFILLED_NAVS, REFILLED_FLOWS)
        assert all(isinstance(point, PeriodTWRRPoint) for point in points)
        assert [point.date for point in points] == [D2, D3, D4, D5], "one point per snapshot after the first"

    def test_where_the_value_is_positive_the_series_is_calculate_twrr_series(self):
        expected = {point.date: point.twrr for point in calculate_twrr_series(REFILLED_NAVS, REFILLED_FLOWS)}
        for day, twrr in _by_date(period_twrr_series(REFILLED_NAVS, REFILLED_FLOWS)).items():
            if twrr is not None:
                assert twrr == expected[day] and str(twrr) == str(expected[day]), day

    def test_empty_without_two_snapshots(self):
        assert period_twrr_series(REFILLED_NAVS[:1], REFILLED_FLOWS) == []
        assert period_twrr_series([], REFILLED_FLOWS) == []

    def test_empty_without_flows(self):
        assert period_twrr_series(REFILLED_NAVS, []) == []


class TestPeriodTwrrIsTheLastPoint:
    def test_card_on_a_refilled_book(self):
        assert period_twrr(REFILLED_NAVS, REFILLED_FLOWS) == period_twrr_series(REFILLED_NAVS, REFILLED_FLOWS)[-1].twrr == D("0.21")

    def test_card_on_an_emptied_book(self):
        """Ending on the emptied day: the card is the return up to that day, as its last point."""
        navs, flows = REFILLED_NAVS[:3], REFILLED_FLOWS[:2]
        assert period_twrr(navs, flows) == period_twrr_series(navs, flows)[-1].twrr == D("0.1")

    def test_no_card_without_a_line(self):
        assert period_twrr(REFILLED_NAVS[:1], REFILLED_FLOWS) is None
        assert period_twrr(REFILLED_NAVS, []) is None


class TestPeriodRoiCashFlows:
    #: Deposit 1 000 on D1, another 200 on D3; snapshots D1 … D5.
    NAVS = [NAVSnapshot(D1, D("1000")), NAVSnapshot(D2, D("1050")), NAVSnapshot(D3, D("1260")), NAVSnapshot(D4, D("1300")), NAVSnapshot(D5, D("1320"))]
    FLOWS = [CashFlowInput(D1, D("-1000")), CashFlowInput(D3, D("-200"))]

    def test_no_date_from_every_flow(self):
        assert period_roi_cash_flows(self.NAVS, self.FLOWS, None) == tuple(self.FLOWS)

    def test_date_from_inside_the_rebased_flows(self):
        """From D2: the opening NAV 1 050 as a synthetic deposit on D2, and the D3 deposit — the rebase's own flows."""
        flows = period_roi_cash_flows(self.NAVS, self.FLOWS, D2)
        assert flows == rebase_to_period(self.NAVS, self.FLOWS, D2).cash_flows
        assert flows == (CashFlowInput(D2, D("-1050")), CashFlowInput(D3, D("-200")))

    def test_date_from_on_the_first_snapshot_is_the_rebase(self):
        """On the first snapshot (not before it): the rebase, the D1 NAV as the opening deposit."""
        assert period_roi_cash_flows(self.NAVS, self.FLOWS, D1) == rebase_to_period(self.NAVS, self.FLOWS, D1).cash_flows

    def test_date_from_before_every_snapshot_every_flow(self):
        """From 03-01, before the portfolio: every flow, the first day's deposit included. The rebase would open empty
        and leave the D1 deposit out — an ROI with no capital at all."""
        before = date(2025, 3, 1)
        rebased = rebase_to_period(self.NAVS, self.FLOWS, before).cash_flows
        assert CashFlowInput(D1, D("-1000")) not in rebased, f"precondition: the rebase leaves the first day's deposit out, {rebased}"
        assert period_roi_cash_flows(self.NAVS, self.FLOWS, before) == tuple(self.FLOWS)

    def test_without_snapshots_the_rebase(self):
        assert period_roi_cash_flows([], self.FLOWS, date(2025, 3, 1)) == tuple(self.FLOWS)


class TestRoiOfAnEmptiedPortfolio:
    """A portfolio emptied is a closed investment: gain ÷ all the money that came in, from that day to the period's end."""

    @staticmethod
    def _line(navs, money) -> list[str]:
        """The ROI on each day; ``money``: what came in (+) or went out (−) on a day, one flow each."""
        days = (D1, D2, D3, D4, D5)
        flows = [CashFlowInput(days[number - 1], -D(amount)) for number, amount in money]
        points = calculate_simple_roi_series([NAVSnapshot(day, D(nav)) for day, nav in zip(days, navs, strict=False)], flows)
        return [str(point.roi.normalize() + 0) for point in points]

    def test_the_new_money_does_not_make_the_roi_jump(self):
        """5 000 in, 4 487 out, 1 000 in again: −513 on 5 000, then on 6 000. On the net of the deposits it would be −1, −1 and −0.339."""
        assert self._line(("5000", "0", "0", "1000", "1000"), [(1, "5000"), (2, "-4487"), (4, "1000")]) == ["0", "-0.1026", "-0.1026", "-0.0855", "-0.0855"]

    @pytest.mark.parametrize(
        ("navs", "money", "expected"),
        [
            pytest.param(("1000", "0"), [(1, "1000"), (2, "-1100")], ["0", "0.1"], id="at-a-gain"),
            # 2 spent after everything was withdrawn: −515 on 5 000, not on the 513 left of the deposits
            pytest.param(("5000", "0", "-2"), [(1, "5000"), (2, "-4487")], ["0", "-0.1026", "-0.103"], id="then-in-debt-by-a-fee"),
            pytest.param(("1000", "0", "500", "0", "0"), [(1, "1000"), (2, "-900"), (3, "500"), (4, "-650")], ["0", "-0.1", "-0.066667", "0.033333", "0.033333"], id="emptied-twice"),
            pytest.param(("1000", "0", "500", "250"), [(1, "1000"), (2, "-900"), (3, "500"), (4, "-250")], ["0", "-0.1", "-0.066667", "-0.066667"], id="refilled-then-withdrawn-in-part"),
            # 300 out and 500 in on one day are 200 in, in whatever order they are read
            pytest.param(("1000", "1200", "0"), [(1, "1000"), (2, "500"), (2, "-300"), (3, "-1080")], ["0", "0", "-0.1"], id="in-and-out-on-one-day"),
            pytest.param(("1000", "1200", "0"), [(1, "1000"), (2, "-300"), (2, "500"), (3, "-1080")], ["0", "0", "-0.1"], id="out-and-in-on-one-day"),
            pytest.param(("1000", "0", "0"), [(1, "1000")], ["0", "-1", "-1"], id="all-lost"),
            pytest.param(("1000", "0", "500"), [(1, "1000"), (3, "500")], ["0", "-1", "-0.666667"], id="all-lost-then-money-in"),
            # 400 of the 1 000 came back: not everything was lost
            pytest.param(("1000", "600", "0"), [(1, "1000"), (2, "-400")], ["0", "0", "-0.6"], id="withdrawn-in-part-then-all-lost"),
            # The day the 500 go out loses nothing
            pytest.param(("1000", "0", "500", "0"), [(1, "1000"), (3, "500"), (4, "-500")], ["0", "-1", "-0.666667", "-0.666667"], id="all-lost-then-filled-and-emptied"),
            pytest.param(("1000", "0", "500", "300"), [(1, "1000"), (3, "500"), (4, "-200")], ["0", "-1", "-0.666667", "-0.666667"], id="all-lost-then-filled-and-withdrawn-in-part"),
            pytest.param(("0", "0", "500", "550"), [(3, "500")], ["0", "0", "0", "0.1"], id="opens-on-nothing"),
            pytest.param(("1000", "0.01", "500.01"), [(1, "1000"), (2, "-899.99"), (3, "500")], ["0", "-0.9999", "-0.166664"], id="a-cent-is-left"),
            pytest.param(("1000", "-5", "0"), [(1, "1000"), (3, "5")], ["0", "-1.005", "-1"], id="a-debt-paid-back"),
        ],
    )
    def test_what_the_gain_is_divided_by(self, navs, money, expected):
        assert self._line(navs, money) == expected

    @pytest.mark.parametrize(
        ("days", "expected"),
        [
            pytest.param((("1000", True), ("600", True), ("0", False), ("700", True)), ["0", "0", "-1", "0.166667"], id="known-again-the-day-after"),
            pytest.param((("1000", True), ("600", True), ("0", False), ("0", True)), ["0", "0", "-1", "-0.6"], id="it-was-0-after-all"),
        ],
    )
    def test_a_value_that_is_not_known_is_not_0(self, days, expected):
        """1 000 in, 400 out on D2, and on D3 what is held has no value: nothing is closed until a day known to be at 0."""
        navs = [NAVSnapshot(day, D(nav), is_known=is_known) for day, (nav, is_known) in zip((D1, D2, D3, D4), days, strict=True)]
        points = calculate_simple_roi_series(navs, [CashFlowInput(D1, D("-1000")), CashFlowInput(D2, D("400"))])
        assert [str(point.roi.normalize() + 0) for point in points] == expected

    @pytest.mark.parametrize("opens_from_zero", [False, True])
    def test_it_starts_on_the_day_the_twrr_stands_still(self, opens_from_zero):
        """One judgement of «emptied» for the two lines, in a period that counts its first day too: from D3 both stand still."""
        navs = [NAVSnapshot(D1, D("1000"), D("-50")), NAVSnapshot(D2, D("1100")), NAVSnapshot(D3, D("0")), NAVSnapshot(D4, D("0"))]
        flows = [CashFlowInput(D1, D("-1050")), CashFlowInput(D3, D("1155"))]
        twrr = _by_date(period_twrr_series(navs, flows, opens_from_zero=opens_from_zero))
        roi = {point.date: point.roi for point in calculate_simple_roi_series(navs, flows)}
        assert twrr[D3] == twrr[D4] is not None
        assert roi[D3] == roi[D4] == D("0.1")


class TestAnnualizes:
    def test_the_floor(self):
        assert [annualizes(days) for days in (-1, 0, 29, 30, 365)] == [False, False, False, True, True]
        assert annualizes(5, min_days=5) is True
        assert annualizes(0, min_days=0) is False
