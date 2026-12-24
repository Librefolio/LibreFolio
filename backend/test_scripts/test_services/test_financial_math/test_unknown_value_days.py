"""A day whose value is not known is not a zero: the TWRR and the MWRR on plain numbers (``financial_math/returns.py``).

A snapshot counts when its value is known, or when the part of it that is known is above 0. One that does not count:

1. has no TWRR and no MWRR, on the line and on the card of a period that ends there, and never stands still at the return of
   a portfolio emptied;
2. is skipped: the chain goes from the last value to the next one. Money that left in between counts at the end; money that
   came in, net, counts as at stake for the whole stretch. When everything left in between, the first day known to be at 0 is the
   one the portfolio was emptied on;
3. gives a period that starts on it nothing to start from: that period starts at the first value after it.

What a stored book reads: ``test_unknown_value_days_books.py``. Invented numbers, worked out in the comments; stretches of
365 days, over which a yearly rate is the plain return. Isolation: PURE, no database.
Runs in ``./dev.py test services financial-math`` (the whole directory is collected).
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date, timedelta
from decimal import Decimal

import pytest

from backend.app.services.financial_math.returns import CashFlowInput, NAVSnapshot, PeriodMWRRPoint, period_mwrr, period_mwrr_series, period_twrr, period_twrr_series

D = Decimal
START = date(2025, 1, 1)
KNOWN, UNKNOWN = True, False
#: Rates are rounded to six decimals.
ROUNDING = D("0.000002")


def _day(offset: int) -> date:
    return START + timedelta(days=offset)


def _navs(*values: tuple[int, str, bool]) -> list[NAVSnapshot]:
    return [NAVSnapshot(_day(day), D(value), is_known=is_known) for day, value, is_known in values]


def _flows(*money: tuple[int, str]) -> list[CashFlowInput]:
    """Money positive when it comes in: the opposite of the flows' own sign."""
    return [CashFlowInput(_day(day), -D(amount)) for day, amount in money]


def _twrr_line(navs: Sequence[NAVSnapshot], flows: Sequence[CashFlowInput]) -> dict[date, Decimal | None]:
    return {point.date: point.twrr for point in period_twrr_series(navs, flows)}


def _mwrr_line(navs: Sequence[NAVSnapshot], flows: Sequence[CashFlowInput]) -> dict[date, PeriodMWRRPoint]:
    return {point.date: point for point in period_mwrr_series(navs, flows)}


def _mwrr_card(navs: Sequence[NAVSnapshot], flows: Sequence[CashFlowInput]) -> PeriodMWRRPoint:
    """The card of the period that ends on the last of ``navs``."""
    return period_mwrr(navs, flows, navs[-1].date, navs[-1].nav)


def _yearly_rate(money: Sequence[tuple[int, str]], end: int, value: str) -> Decimal:
    """The yearly growth that turns the money, each sum from its own day, into ``value`` on day ``end``: by bisection."""
    low, high = 0.0, 10.0
    for _ in range(200):
        growth = (low + high) / 2
        worth = sum(float(amount) * growth ** ((end - day) / 365) for day, amount in money)
        low, high = (low, growth) if worth > float(value) else (growth, high)
    return D(str(low)) - 1


def _is(value: Decimal | None, expected: Decimal | str) -> bool:
    return value is not None and abs(value - D(expected)) <= ROUNDING


#: 1 000 at first (900 beside a debt of 100), then what is held has no value until day 365.
SWAPPED = _navs((0, "1000", KNOWN), (100, "0", UNKNOWN), (365, "1050", KNOWN))
BESIDE_A_DEBT = _navs((0, "900", KNOWN), (100, "-100", UNKNOWN), (365, "950", KNOWN))
THREE_IN_A_ROW = _navs((0, "1000", KNOWN), (100, "0", UNKNOWN), (101, "-5", UNKNOWN), (200, "0", UNKNOWN), (365, "1050", KNOWN))


def _after_two_days(value: str) -> list[NAVSnapshot]:
    return _navs((0, "1000", KNOWN), (100, "0", UNKNOWN), (200, "0", UNKNOWN), (365, value, KNOWN))


@pytest.mark.parametrize(
    ("navs", "money", "twrr"),
    [
        pytest.param(SWAPPED, [(0, "1000")], "0.05", id="one-day"),
        pytest.param(THREE_IN_A_ROW, [(0, "1000")], "0.05", id="three-days-in-a-row"),
        pytest.param(BESIDE_A_DEBT, [(0, "900")], "0.055556", id="known-part-below-zero"),  # 50 on 900
        pytest.param(_after_two_days("525"), [(0, "1000"), (100, "-500")], "0.025", id="money-out"),  # 525 + 500 for 1 000
        pytest.param(_after_two_days("525"), [(0, "1000"), (200, "-500")], "0.025", id="money-out-on-the-second-day"),
        pytest.param(_after_two_days("1575"), [(0, "1000"), (100, "500")], "0.05", id="money-in"),  # 75 on 1 500
        pytest.param(_after_two_days("1575"), [(0, "1000"), (200, "500")], "0.05", id="money-in-on-the-second-day"),
        pytest.param(_after_two_days("1365"), [(0, "1000"), (100, "500"), (200, "-200")], "0.05", id="more-in-than-out"),  # 65 on 1 300
        pytest.param(_after_two_days("525"), [(0, "1000"), (100, "200"), (200, "-700")], "0.025", id="more-out-than-in"),
        # Nothing moved in between: the money of the known day itself enters at its end, as on any other day
        pytest.param(_after_two_days("1550"), [(0, "1000"), (365, "500")], "0.05", id="money-in-on-the-known-day"),
    ],
)
def test_the_chain_skips_the_days_without_a_value(navs, money, twrr):
    flows = _flows(*money)
    twrr_line, mwrr_line = _twrr_line(navs, flows), _mwrr_line(navs, flows)
    skipped = [index for index, snapshot in enumerate(navs) if not snapshot.is_known]
    for index in skipped:
        day = navs[index].date
        assert twrr_line.get(day) is None, day
        assert period_twrr(navs[: index + 1], flows) is None, day
        assert mwrr_line[day].mwrr is None and mwrr_line[day].cumulative is None, day
        assert _mwrr_card(navs[: index + 1], flows).cumulative is None, day
    assert _is(twrr_line[_day(365)], twrr) and period_twrr(navs, flows) == twrr_line[_day(365)]
    rate = _yearly_rate(money, 365, str(navs[-1].nav))
    assert _is(mwrr_line[_day(365)].mwrr, rate) and _is(mwrr_line[_day(365)].cumulative, rate)
    assert _mwrr_card(navs, flows) == mwrr_line[_day(365)]


class TestEmptied:
    #: 1 050 of the 1 000 leave on day 40, without a value. Nothing is left, and from day 41 on that is known.
    LEFT_UNSEEN = _navs((0, "1000", KNOWN), (30, "0", UNKNOWN), (40, "0", UNKNOWN), (41, "0", KNOWN), (400, "0", KNOWN))
    MONEY = ((0, "1000"), (40, "-1050"))

    def test_the_twrr_stands_still_from_the_first_known_day(self):
        line = _twrr_line(self.LEFT_UNSEEN, _flows(*self.MONEY))
        assert [line.get(_day(day)) for day in (30, 40, 41, 400)] == [None, None, D("0.05"), D("0.05")]
        assert [period_twrr(self.LEFT_UNSEEN[:count], _flows(*self.MONEY)) for count in (2, 3, 4, 5)] == [None, None, D("0.05"), D("0.05")]

    def test_the_mwrr_stands_still_from_the_first_known_day(self):
        """5 % in the 40 days the money was there, over the period and by the year: not in 41, when the value is known again."""
        flows = _flows(*self.MONEY)
        line = _mwrr_line(self.LEFT_UNSEEN, flows)
        assert [line[_day(day)].mwrr for day in (30, 40)] == [None, None]
        assert _is(line[_day(41)].mwrr, "0.560818") and _is(line[_day(41)].cumulative, "0.05")
        assert (line[_day(400)].mwrr, line[_day(400)].cumulative) == (line[_day(41)].mwrr, line[_day(41)].cumulative)
        for count in range(2, 6):
            navs = self.LEFT_UNSEEN[:count]
            assert _mwrr_card(navs, flows) == line[navs[-1].date]

    @pytest.mark.parametrize(("out", "known_again"), [(40, 41), (2, 3), (40, 70), (10, 40)])
    def test_the_clock_stops_when_the_money_leaves(self, out, known_again):
        """1 050 for 1 000: the same 5 % for the two returns, however late the value of 0 is known. Then at rest."""
        navs = _navs((0, "1000", KNOWN), (out, "0", UNKNOWN), (known_again, "0", KNOWN), (known_again + 30, "0", KNOWN))
        flows = _flows((0, "1000"), (out, "-1050"))
        twrr, mwrr = _twrr_line(navs, flows), _mwrr_line(navs, flows)
        assert twrr.get(_day(out)) is None and mwrr[_day(out)].cumulative is None
        for count, day in ((3, known_again), (4, known_again + 30)):
            assert twrr[_day(day)] == period_twrr(navs[:count], flows) == D("0.05"), day
            assert _is(mwrr[_day(day)].cumulative, "0.05") and mwrr[_day(day)].days == out, day
            assert _mwrr_card(navs[:count], flows) == mwrr[_day(day)], day

    def test_the_clock_starts_again_with_the_money(self):
        """5 % in the first 40 days, out before the value is known on day 41; 1 000 back on day 100 make 5 % in 40 days more."""
        navs = _navs((0, "1000", KNOWN), (40, "0", UNKNOWN), (41, "0", KNOWN), (100, "1000", KNOWN), (140, "1050", KNOWN))
        flows = _flows((0, "1000"), (40, "-1050"), (100, "1000"))
        line = _mwrr_line(navs, flows)
        assert [line[_day(day)].days for day in (41, 100, 140)] == [40, 40, 80]
        assert _is(line[_day(140)].cumulative, "0.1025") and _is(line[_day(140)].mwrr, "0.560818")
        assert _twrr_line(navs, flows)[_day(140)] == D("0.1025")
        assert _mwrr_card(navs, flows) == line[_day(140)]

    def test_the_clock_of_a_day_known_all_along(self):
        """Nothing unknown: the money leaves on the very day the value goes to 0."""
        navs = _navs((0, "1000", KNOWN), (39, "1040", KNOWN), (40, "0", KNOWN), (70, "0", KNOWN))
        flows = _flows((0, "1000"), (40, "-1050"))
        line = _mwrr_line(navs, flows)
        assert [line[_day(day)].days for day in (39, 40, 70)] == [39, 40, 40]
        assert _is(line[_day(40)].cumulative, "0.05") and line[_day(70)].cumulative == line[_day(40)].cumulative
        assert _mwrr_card(navs, flows) == line[_day(70)]

    def test_a_day_without_a_value_does_not_stand_still_either(self):
        """Emptied on day 365 at +5 %. On day 400 something without a value comes in; on day 500 it is worth 200, and no money
        was put in for it: from nothing, no return."""
        navs = _navs((0, "1000", KNOWN), (365, "0", KNOWN), (380, "0", KNOWN), (400, "0", UNKNOWN), (500, "200", KNOWN))
        flows = _flows((0, "1000"), (365, "-1050"))
        twrr, mwrr = _twrr_line(navs, flows), _mwrr_line(navs, flows)
        assert [twrr.get(_day(day)) for day in (365, 380, 400, 500)] == [D("0.05"), D("0.05"), None, D("0.05")]
        assert [mwrr[_day(day)].cumulative for day in (365, 380, 400)] == [D("0.05"), D("0.05"), None]
        assert period_twrr(navs[:4], flows) is None and _mwrr_card(navs[:4], flows).cumulative is None

    def test_money_that_finds_nothing_counts_from_what_was_paid(self):
        """Emptied on day 365 at +5 %. 1 000 come in on day 400, without a value until day 500: 1 100. 1.05 * 1.1 - 1."""
        navs = _navs((0, "1000", KNOWN), (365, "0", KNOWN), (400, "0", UNKNOWN), (500, "1100", KNOWN))
        flows = _flows((0, "1000"), (365, "-1050"), (400, "1000"))
        line = _twrr_line(navs, flows)
        assert [line.get(_day(day)) for day in (365, 400, 500)] == [D("0.05"), None, D("0.155")]
        assert period_twrr(navs, flows) == D("0.155")


class TestAPeriodThatStartsWithoutAValue:
    #: Known from day 100: 1 000, then 1 050 a year later. 300 come in on day 50, before there is any value.
    NAVS = _navs((0, "0", UNKNOWN), (50, "-20", UNKNOWN), (100, "1000", KNOWN), (465, "1050", KNOWN))
    FLOWS = _flows((0, "10"), (50, "300"))

    def test_it_starts_from_the_first_value(self):
        twrr, mwrr = _twrr_line(self.NAVS, self.FLOWS), _mwrr_line(self.NAVS, self.FLOWS)
        assert [twrr.get(_day(day)) for day in (0, 50)] == [None, None]
        assert _day(50) not in mwrr or mwrr[_day(50)].mwrr is None
        assert twrr[_day(465)] == period_twrr(self.NAVS, self.FLOWS) == D("0.05")
        assert mwrr[_day(465)].mwrr == mwrr[_day(465)].cumulative == D("0.05")
        assert _mwrr_card(self.NAVS, self.FLOWS) == mwrr[_day(465)]

    def test_the_card_of_the_first_value_itself_is_that_of_one_day(self):
        until_then = self.NAVS[:3]
        assert period_twrr(until_then, self.FLOWS) is None
        card = _mwrr_card(until_then, self.FLOWS)
        assert (card.mwrr, card.cumulative) == (None, None)

    def test_a_period_without_any_value_has_no_return(self):
        navs = _navs((0, "0", UNKNOWN), (50, "-20", UNKNOWN), (100, "0", UNKNOWN))
        assert {point.twrr for point in period_twrr_series(navs, self.FLOWS)} <= {None}
        assert {point.mwrr for point in period_mwrr_series(navs, self.FLOWS)} <= {None}
        assert period_twrr(navs, self.FLOWS) is None and _mwrr_card(navs, self.FLOWS).mwrr is None


@pytest.mark.parametrize("money", [[(0, "1001")], [(0, "1001"), (100, "-500")], [(0, "1001"), (100, "500"), (365, "200")]], ids=["still", "money-out", "money-in"])
def test_a_known_part_above_zero_counts_as_the_value(money):
    """1 euro of cash beside what has no value: every figure is the one of a day known to be worth 1 euro."""
    values = ((0, "1001"), (100, "1"), (101, "1"), (365, "1051"), (400, "1060"))
    incomplete = _navs(*((day, value, day not in (100, 101)) for day, value in values))
    known = _navs(*((day, value, KNOWN) for day, value in values))
    flows = _flows(*money)
    assert period_twrr_series(incomplete, flows) == period_twrr_series(known, flows)
    assert period_mwrr_series(incomplete, flows) == period_mwrr_series(known, flows)
    assert _twrr_line(incomplete, flows)[_day(100)] is not None
