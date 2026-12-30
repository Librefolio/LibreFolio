"""
The holder's coupon calendar (PF-C5): ``financial_math/coupon_calendar.py``, section «THE HOLDER'S CALENDAR».

Pinned:

a. ``holder_calendar`` days: one ``HolderPaymentDay`` per payment date (PF-D55), at maturity the coupon and the loyalty
   bonus its two parts with the expected amount their sum; the redemption is ``holder.redemption``, never a day;
b. the redemption: amount per 100 × the nominal at the start of the maturity day; None when its amount is not known
   (PF-D52), when the nominal is not known or when the bond is not held then;
c. a day with a part of date only: ``date_only`` and no expected amount;
d. the status: collected wins; held and past with no income is not recorded; held and today or later is expected; not
   held at the start of the day is ``not_held`` with no amount; the start of the day decides (PF-D50), a future day
   reads today's quantity (PF-D38);
e. ``nominal_known=False`` (PF-D54): the states and the incomes as usual, no nominal, no expected amount anywhere;
f. incomes: matched to the coupon and bonus days only, ids on the day, a negative one ignored, one far from every day
   unmatched, one linked to an event on the day nearest it;
g. ``is_next`` and ``days_from_reference``;
h. ``rate_periods``: equal neighbouring rates merge, a step changes the rate, an unknown rate ends a stretch;
i. ``payment_lines``: one line per held day with its state, sums of the day's incomes, gross and net, the days left out;
j. the loyalty bonus «for the holder» (PF-C8): counted on ``HolderPart.nominal``, the lowest nominal held at the end of a
   day from the interest start to today (to the day before the maturity when it has come); no right is a zero, not an
   unknown, and the day is its coupon alone; without an interest start the bonus has no expected amount, the day's sum
   leaves it out and ``loyalty_start_missing`` says so; a coupon has no nominal of its own; the states, the matching of
   the incomes and the certainty do not change. ``interest_start`` is a required keyword of ``holder_calendar``.

Red before PF-C5: every new function raises ``NotImplementedError``; the module is imported in a fixture so each test
fails on its own. Red before PF-C8: every test that builds a holder's calendar, ``interest_start`` being an unknown
keyword (``TypeError``). All dates and amounts are invented: a bond maturing 2030-07-15, semiannual, 3.5 % fixed (1.75 per
100 a coupon), interest from 2028-01-15, so its coupons are 2028-07-15, 2029-01-15, 2029-07-15, 2030-01-15 and the
maturity day 2030-07-15; a nominal of 10 000 receives 175 a coupon.

PURE: no database, no server, no network.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest

from backend.app.services.financial_math.coupon_calendar import IncomeRecord
from backend.app.services.financial_math.holding_window import QuantityMove

D = Decimal

MATURITY = date(2030, 7, 15)
COUPON_DAYS = [date(2028, 7, 15), date(2029, 1, 15), date(2029, 7, 15), date(2030, 1, 15), MATURITY]
FIRST, SECOND, THIRD, FOURTH, LAST = COUPON_DAYS
INTEREST_START = date(2028, 1, 15)
BOUGHT = date(2028, 1, 2)
TODAY = date(2029, 3, 1)  # the first two days are past, the other three still to come


@pytest.fixture
def cc():
    """The module under test, imported in the test's own setup (never at collection)."""
    from backend.app.services.financial_math import coupon_calendar as module  # noqa: PLC0415 — red per test, not at collection

    return module


def _rule(cc, **extra):
    fields = {"maturity": MATURITY, "frequency": "semiannual", "coupon_type": "fixed", "annual_rate": D("0.035"), "interest_start": INTEREST_START}
    fields.update(extra)
    return cc.CouponRule(**fields)


def _calendar(cc, rule=None, today=TODAY, reference=None):
    calendar = cc.coupon_calendar(rule or _rule(cc), today=today, reference=reference)
    assert isinstance(calendar, cc.CouponCalendar), f"a calendar: {calendar!r}"
    return calendar


def _move(day, quantity, order=1):
    return QuantityMove(date=day, order=order, quantity=D(quantity))


def _hold(cc, moves, incomes=(), *, rule=None, today=TODAY, reference=None, nominal_known=True):
    rule = rule or _rule(cc)
    calendar = _calendar(cc, rule, today, reference)
    return cc.holder_calendar(calendar, moves, list(incomes), today=today, interest_start=rule.interest_start, nominal_known=nominal_known)


def _day(holder, day):
    found = [d for d in holder.days if d.pay_date == day]
    assert len(found) == 1, f"one payment day on {day}: {found}"
    return found[0]


def _income(income_id, day, amount="175", event_day=None):
    return IncomeRecord(id=income_id, day=day, amount=D(amount), event_day=event_day)


WHOLE = [_move(BOUGHT, "10000")]


# =============================================================================
# a. the days
# =============================================================================


class TestPaymentDays:
    def test_one_day_per_payment_date_in_date_order(self, cc):
        holder = _hold(cc, WHOLE, rule=_rule(cc, loyalty_bonus=D("0.01")))

        assert [d.pay_date for d in holder.days] == COUPON_DAYS

    def test_at_maturity_the_coupon_and_the_bonus_are_one_day_with_two_parts(self, cc):
        holder = _hold(cc, WHOLE, rule=_rule(cc, loyalty_bonus=D("0.01")))

        last = _day(holder, MATURITY)
        assert {part.occurrence.kind for part in last.parts} == {cc.PaymentKind.COUPON, cc.PaymentKind.LOYALTY_BONUS}
        assert len(last.parts) == 2
        by_kind = {part.occurrence.kind: part.expected for part in last.parts}
        assert by_kind[cc.PaymentKind.COUPON] == D("175")
        assert by_kind[cc.PaymentKind.LOYALTY_BONUS] == D("100")
        assert last.expected == D("275"), "the sum of its parts"
        assert last.certainty == cc.CouponCertainty.CERTAIN

    def test_a_plain_coupon_day_has_one_part(self, cc):
        holder = _hold(cc, WHOLE)

        day = _day(holder, SECOND)
        assert len(day.parts) == 1
        assert day.parts[0].occurrence.kind == cc.PaymentKind.COUPON
        assert day.parts[0].expected == day.expected == D("175")
        assert day.nominal == D("10000")
        assert day.certainty == cc.CouponCertainty.CERTAIN

    def test_the_redemption_is_never_a_day_nor_a_part(self, cc):
        holder = _hold(cc, WHOLE, rule=_rule(cc, loyalty_bonus=D("0.01")))

        assert len(holder.days) == 5
        assert all(part.occurrence.kind != cc.PaymentKind.REDEMPTION for day in holder.days for part in day.parts)

    def test_a_zero_coupon_bond_has_no_days_and_a_redemption(self, cc):
        rule = cc.CouponRule(maturity=MATURITY, coupon_type="zero_coupon")

        holder = _hold(cc, WHOLE, rule=rule)

        assert holder.days == ()
        assert holder.redemption is not None
        assert holder.redemption.pay_date == MATURITY
        assert holder.redemption.expected == D("10000")

    def test_a_day_with_a_date_only_part_is_date_only_with_no_expected_amount(self, cc):
        """A floating coupon with no history is a date only; the bonus beside it is known, the day still is not."""
        rule = _rule(cc, coupon_type="floating", annual_rate=None, loyalty_bonus=D("0.01"))

        holder = _hold(cc, WHOLE, rule=rule)

        plain = _day(holder, SECOND)
        assert plain.certainty == cc.CouponCertainty.DATE_ONLY
        assert plain.expected is None
        last = _day(holder, MATURITY)
        assert last.certainty == cc.CouponCertainty.DATE_ONLY
        assert last.expected is None
        by_kind = {part.occurrence.kind: part.expected for part in last.parts}
        assert by_kind[cc.PaymentKind.COUPON] is None
        assert by_kind[cc.PaymentKind.LOYALTY_BONUS] == D("100")


# =============================================================================
# b. the redemption
# =============================================================================


class TestRedemption:
    def test_amount_per_100_times_the_nominal_of_a_future_maturity(self, cc):
        holder = _hold(cc, WHOLE)

        redemption = holder.redemption
        assert redemption.pay_date == MATURITY
        assert redemption.amount_per_100 == D("100")
        assert redemption.expected == D("10000")
        assert redemption.is_past is False

    def test_a_future_maturity_reads_todays_quantity(self, cc):
        moves = [_move(BOUGHT, "10000"), _move(date(2029, 2, 1), "-4000", order=2), _move(date(2029, 6, 1), "-6000", order=3)]

        holder = _hold(cc, moves)

        assert holder.redemption.expected == D("6000"), "the sale of 2029-06-01 is not yet made"

    def test_a_past_maturity_is_past_and_reads_the_start_of_its_day(self, cc):
        moves = [_move(BOUGHT, "10000"), _move(MATURITY, "-10000", order=2)]

        holder = _hold(cc, moves, today=date(2030, 8, 1))

        assert holder.redemption.is_past is True
        assert holder.redemption.expected == D("10000"), "sold on the maturity day: still held at its start"

    def test_sold_before_the_maturity_is_not_held_then(self, cc):
        moves = [_move(BOUGHT, "10000"), _move(date(2030, 7, 10), "-10000", order=2)]

        holder = _hold(cc, moves, today=date(2030, 8, 1))

        assert holder.redemption.expected is None
        assert holder.redemption.amount_per_100 == D("100")

    def test_bought_on_the_maturity_day_is_not_held_then(self, cc):
        holder = _hold(cc, [_move(MATURITY, "10000")], today=date(2030, 8, 1))

        assert holder.redemption.expected is None

    def test_never_held_has_no_expected_amount(self, cc):
        assert _hold(cc, []).redemption.expected is None

    def test_an_unknown_amount_per_100_has_no_expected_amount(self, cc):
        """An inflation-linked bond returns its revalued capital: a date only (PF-D52)."""
        holder = _hold(cc, WHOLE, rule=_rule(cc, coupon_type="inflation_linked"))

        assert holder.redemption.amount_per_100 is None
        assert holder.redemption.expected is None

    def test_a_nominal_not_known_has_no_expected_amount(self, cc):
        holder = _hold(cc, WHOLE, nominal_known=False)

        assert holder.redemption.amount_per_100 == D("100")
        assert holder.redemption.expected is None

    def test_the_redemption_takes_no_income(self, cc):
        """An income near the maturity goes to the maturity coupon's day; the redemption has no ids."""
        holder = _hold(cc, WHOLE, [_income(1, date(2030, 7, 16))])

        assert _day(holder, MATURITY).income_ids == (1,)
        assert not hasattr(holder.redemption, "income_ids")


# =============================================================================
# d. the status
# =============================================================================


class TestStatus:
    def test_past_with_no_income_is_not_recorded_and_future_is_expected(self, cc):
        holder = _hold(cc, WHOLE)

        assert [_day(holder, day).status for day in COUPON_DAYS] == [
            cc.CouponStatus.NOT_RECORDED,
            cc.CouponStatus.NOT_RECORDED,
            cc.CouponStatus.EXPECTED,
            cc.CouponStatus.EXPECTED,
            cc.CouponStatus.EXPECTED,
        ]
        assert [_day(holder, day).is_past for day in COUPON_DAYS] == [True, True, False, False, False]

    def test_an_income_makes_a_day_collected_and_wins(self, cc):
        holder = _hold(cc, WHOLE, [_income(1, date(2028, 7, 16))])

        day = _day(holder, FIRST)
        assert day.status == cc.CouponStatus.COLLECTED
        assert day.income_ids == (1,)
        assert _day(holder, SECOND).status == cc.CouponStatus.NOT_RECORDED

    def test_a_payment_day_that_is_today_is_expected(self, cc):
        holder = _hold(cc, WHOLE, today=SECOND)

        day = _day(holder, SECOND)
        assert day.status == cc.CouponStatus.EXPECTED
        assert day.is_past is False

    def test_bought_on_a_coupon_day_is_not_held_on_it(self, cc):
        holder = _hold(cc, [_move(FIRST, "10000")])

        first = _day(holder, FIRST)
        assert first.status == cc.CouponStatus.NOT_HELD
        assert first.expected is None
        assert _day(holder, SECOND).status == cc.CouponStatus.NOT_RECORDED
        assert _day(holder, SECOND).expected == D("175")

    def test_sold_on_a_coupon_day_is_still_held_on_its_whole_nominal(self, cc):
        holder = _hold(cc, [_move(BOUGHT, "10000"), _move(SECOND, "-10000", order=2)])

        second = _day(holder, SECOND)
        assert second.status == cc.CouponStatus.NOT_RECORDED
        assert second.nominal == D("10000")
        assert second.expected == D("175")

    def test_a_future_day_reads_todays_quantity(self, cc):
        """Sold in full before today: every day to come is not held, whatever the moves ahead."""
        holder = _hold(cc, [_move(BOUGHT, "10000"), _move(date(2029, 2, 1), "-10000", order=2)])

        for day in (THIRD, FOURTH, LAST):
            assert _day(holder, day).status == cc.CouponStatus.NOT_HELD
            assert _day(holder, day).expected is None
        assert _day(holder, SECOND).status == cc.CouponStatus.NOT_RECORDED

    def test_a_future_day_ignores_a_move_still_to_come(self, cc):
        moves = [_move(BOUGHT, "10000"), _move(date(2029, 6, 1), "-10000", order=2)]

        holder = _hold(cc, moves)

        for day in (THIRD, FOURTH, LAST):
            assert _day(holder, day).status == cc.CouponStatus.EXPECTED
            assert _day(holder, day).nominal == D("10000")

    def test_the_nominal_of_a_past_day_is_the_one_at_the_start_of_that_day(self, cc):
        moves = [_move(BOUGHT, "6000"), _move(FIRST, "4000", order=2)]

        holder = _hold(cc, moves)

        assert _day(holder, FIRST).nominal == D("6000")
        assert _day(holder, FIRST).expected == D("105")
        assert _day(holder, SECOND).nominal == D("10000")
        assert _day(holder, SECOND).expected == D("175")

    def test_the_future_nominal_is_todays_after_the_changes_made(self, cc):
        holder = _hold(cc, [_move(BOUGHT, "10000"), _move(date(2029, 2, 1), "-4000", order=2)])

        assert _day(holder, THIRD).nominal == D("6000")
        assert _day(holder, THIRD).expected == D("105")

    def test_a_collected_day_stays_collected_when_not_held_at_its_start(self, cc):
        holder = _hold(cc, [_move(FIRST, "10000")], [_income(5, date(2028, 7, 16))])

        assert _day(holder, FIRST).status == cc.CouponStatus.COLLECTED

    def test_a_residual_at_dust_is_not_held(self, cc):
        holder = _hold(cc, [_move(BOUGHT, "0.00001")])

        assert _day(holder, FIRST).status == cc.CouponStatus.NOT_HELD


# =============================================================================
# e. a nominal not known
# =============================================================================


class TestNominalNotKnown:
    def test_states_and_incomes_as_usual_and_no_amount_anywhere(self, cc):
        holder = _hold(cc, WHOLE, [_income(1, date(2028, 7, 16))], rule=_rule(cc, loyalty_bonus=D("0.01")), nominal_known=False)

        assert [d.status for d in holder.days] == [
            cc.CouponStatus.COLLECTED,
            cc.CouponStatus.NOT_RECORDED,
            cc.CouponStatus.EXPECTED,
            cc.CouponStatus.EXPECTED,
            cc.CouponStatus.EXPECTED,
        ]
        assert _day(holder, FIRST).income_ids == (1,)
        for day in holder.days:
            assert day.nominal is None
            assert day.expected is None
            assert all(part.expected is None for part in day.parts)
        assert holder.redemption.expected is None

    def test_not_held_is_still_not_held(self, cc):
        holder = _hold(cc, [_move(FIRST, "10000")], nominal_known=False)

        assert _day(holder, FIRST).status == cc.CouponStatus.NOT_HELD
        assert _day(holder, SECOND).status == cc.CouponStatus.NOT_RECORDED

    def test_the_certainty_is_the_calendars_not_the_nominals(self, cc):
        holder = _hold(cc, WHOLE, nominal_known=False)

        assert _day(holder, SECOND).certainty == cc.CouponCertainty.CERTAIN


# =============================================================================
# f. the incomes
# =============================================================================


class TestIncomes:
    def test_incomes_go_to_their_coupon_days_by_the_window(self, cc):
        incomes = [_income(1, date(2028, 7, 13)), _income(2, date(2029, 1, 20))]

        holder = _hold(cc, WHOLE, incomes)

        assert _day(holder, FIRST).income_ids == (1,), "3 days early"
        assert _day(holder, SECOND).income_ids == (2,), "5 days late"
        assert _day(holder, THIRD).income_ids == ()
        assert holder.unmatched == ()

    def test_several_incomes_on_one_day_are_all_listed_in_the_order_given(self, cc):
        holder = _hold(cc, WHOLE, [_income(7, date(2028, 7, 15), "100"), _income(3, date(2028, 7, 17), "75")])

        assert _day(holder, FIRST).income_ids == (7, 3)

    def test_an_income_near_the_maturity_goes_to_that_one_day(self, cc):
        holder = _hold(cc, WHOLE, [_income(1, date(2030, 7, 18), "275")], rule=_rule(cc, loyalty_bonus=D("0.01")), today=date(2030, 8, 1))

        assert _day(holder, MATURITY).income_ids == (1,)
        assert holder.unmatched == ()

    def test_a_negative_income_is_ignored_neither_matched_nor_unmatched(self, cc):
        holder = _hold(cc, WHOLE, [_income(1, date(2028, 7, 16), "-5")])

        assert all(day.income_ids == () for day in holder.days)
        assert holder.unmatched == ()
        assert _day(holder, FIRST).status == cc.CouponStatus.NOT_RECORDED

    def test_an_income_far_from_every_day_is_unmatched(self, cc):
        holder = _hold(cc, WHOLE, [_income(9, date(2029, 4, 10))])

        assert holder.unmatched == (9,)
        assert all(day.income_ids == () for day in holder.days)

    def test_an_income_linked_to_an_event_goes_to_the_day_nearest_it_with_no_window(self, cc):
        holder = _hold(cc, WHOLE, [_income(4, date(2029, 4, 10), event_day=date(2029, 7, 10))])

        assert _day(holder, THIRD).income_ids == (4,)
        assert holder.unmatched == ()

    def test_matching_reads_the_coupon_days_whether_or_not_the_day_is_held(self, cc):
        holder = _hold(cc, [_move(SECOND, "10000")], [_income(2, date(2028, 7, 16))])

        assert _day(holder, FIRST).income_ids == (2,)
        assert holder.unmatched == ()


# =============================================================================
# g. the next day
# =============================================================================


class TestNextDay:
    def test_the_first_day_on_or_after_the_reference_is_next(self, cc):
        holder = _hold(cc, WHOLE)

        assert [d.is_next for d in holder.days] == [False, False, True, False, False]

    def test_a_day_that_is_the_reference_is_next(self, cc):
        holder = _hold(cc, WHOLE, reference=THIRD)

        assert _day(holder, THIRD).is_next is True
        assert sum(d.is_next for d in holder.days) == 1

    def test_next_even_when_already_collected_and_past(self, cc):
        holder = _hold(cc, WHOLE, [_income(1, date(2029, 1, 16))], reference=SECOND)

        second = _day(holder, SECOND)
        assert second.status == cc.CouponStatus.COLLECTED
        assert second.is_past is True
        assert second.is_next is True
        assert sum(d.is_next for d in holder.days) == 1

    def test_next_even_when_not_held(self, cc):
        holder = _hold(cc, [_move(FIRST, "10000")], reference=FIRST)

        assert _day(holder, FIRST).status == cc.CouponStatus.NOT_HELD
        assert _day(holder, FIRST).is_next is True

    def test_no_day_is_next_after_the_maturity(self, cc):
        holder = _hold(cc, WHOLE, today=date(2030, 8, 1))

        assert not any(d.is_next for d in holder.days)

    def test_days_from_reference_is_the_occurrences(self, cc):
        reference = date(2029, 2, 1)
        calendar = _calendar(cc, reference=reference)

        holder = cc.holder_calendar(calendar, WHOLE, [], today=TODAY, interest_start=INTEREST_START)

        for day in holder.days:
            assert day.days_from_reference == (day.pay_date - reference).days
        assert _day(holder, FIRST).days_from_reference < 0
        assert _day(holder, THIRD).days_from_reference == (THIRD - reference).days


# =============================================================================
# h. the rate periods
# =============================================================================


class TestRatePeriods:
    def test_one_rate_all_along_is_one_period(self, cc):
        periods = cc.rate_periods(_calendar(cc))

        assert periods == (cc.RatePeriod(start=date(2028, 1, 15), end=MATURITY, annual_rate=D("0.035")),)

    def test_a_step_up_starts_a_new_period_at_the_coupon_it_changes(self, cc):
        schedule = (
            cc.RateStep(start=date(2028, 1, 15), end=date(2029, 1, 14), rate=D("0.03")),
            cc.RateStep(start=date(2029, 1, 15), end=MATURITY, rate=D("0.04")),
        )

        periods = cc.rate_periods(_calendar(cc, _rule(cc, coupon_type="step_up", annual_rate=None, schedule=schedule)))

        assert periods == (
            cc.RatePeriod(start=date(2028, 1, 15), end=date(2029, 1, 15), annual_rate=D("0.03")),
            cc.RatePeriod(start=date(2029, 1, 15), end=MATURITY, annual_rate=D("0.04")),
        )

    def test_a_coupon_with_an_unknown_rate_ends_a_stretch_and_starts_none(self, cc):
        """A gap in the schedule leaves the coupon of 2029-01-15 with no rate; the rate on both sides is the same."""
        schedule = (
            cc.RateStep(start=date(2028, 1, 15), end=date(2028, 12, 31), rate=D("0.03")),
            cc.RateStep(start=date(2029, 1, 15), end=MATURITY, rate=D("0.03")),
        )

        periods = cc.rate_periods(_calendar(cc, _rule(cc, coupon_type="step_up", annual_rate=None, schedule=schedule)))

        assert periods == (
            cc.RatePeriod(start=date(2028, 1, 15), end=FIRST, annual_rate=D("0.03")),
            cc.RatePeriod(start=SECOND, end=MATURITY, annual_rate=D("0.03")),
        )

    def test_no_known_rate_no_period(self, cc):
        rule = _rule(cc, coupon_type="floating", annual_rate=None)

        assert cc.rate_periods(_calendar(cc, rule)) == ()

    def test_a_zero_coupon_bond_has_no_period(self, cc):
        rule = cc.CouponRule(maturity=MATURITY, coupon_type="zero_coupon")

        assert cc.rate_periods(_calendar(cc, rule)) == ()


# =============================================================================
# i. the payment lines
# =============================================================================


def _expected(*values):
    return [None if value is None else D(value) for value in values]


FULL = _expected("175", "175", "175", "175", "175")


class TestPaymentLines:
    def test_one_line_per_held_day_with_the_expected_amount_passed_in(self, cc):
        holder = _hold(cc, WHOLE)

        lines, left_out = cc.payment_lines(holder, expected=_expected("10", "20", None, "40", "50"), unconverted=(), incomes={})

        assert [(line.pay_date, line.expected) for line in lines] == [(day, expected) for day, expected in zip(COUPON_DAYS, _expected("10", "20", None, "40", "50"), strict=True)]
        assert all(line.collected is None and line.collected_net is None for line in lines)
        assert left_out == ()

    def test_a_not_held_day_is_no_line(self, cc):
        holder = _hold(cc, [_move(FIRST, "10000")])

        lines, left_out = cc.payment_lines(holder, expected=FULL, unconverted=(), incomes={})

        assert [line.pay_date for line in lines] == COUPON_DAYS[1:]
        assert left_out == ()

    def test_each_line_carries_the_state_of_its_day(self, cc):
        """GR-7a: collected, not recorded, expected as on the holder's day; a reference before today does not move them."""
        incomes = {1: cc.LineAmounts(gross=D("175"), net=D("175"))}
        for reference in (None, date(2028, 8, 1)):
            holder = _hold(cc, WHOLE, [_income(1, date(2028, 7, 16))], reference=reference)

            lines, _left_out = cc.payment_lines(holder, expected=FULL, unconverted=(), incomes=incomes)

            coming = cc.CouponStatus.EXPECTED
            assert [line.status for line in lines] == [cc.CouponStatus.COLLECTED, cc.CouponStatus.NOT_RECORDED, coming, coming, coming], f"reference {reference}"

    def test_the_redemption_is_never_a_line(self, cc):
        holder = _hold(cc, WHOLE)

        lines, _left_out = cc.payment_lines(holder, expected=FULL, unconverted=(), incomes={})

        assert len(lines) == len(holder.days) == 5
        assert [line.pay_date for line in lines].count(MATURITY) == 1

    def test_the_collected_gross_and_net_are_the_sums_of_the_days_incomes(self, cc):
        holder = _hold(cc, WHOLE, [_income(1, date(2028, 7, 16), "100"), _income(2, date(2028, 7, 18), "75")])
        amounts = {1: cc.LineAmounts(gross=D("100"), net=D("85")), 2: cc.LineAmounts(gross=D("75"), net=D("65"))}

        lines, left_out = cc.payment_lines(holder, expected=FULL, unconverted=(), incomes=amounts)

        first = next(line for line in lines if line.pay_date == FIRST)
        assert first.collected == D("175")
        assert first.collected_net == D("150")
        assert first.expected == D("175")
        assert left_out == ()
        assert all(line.collected is None for line in lines if line.pay_date != FIRST)

    def test_an_income_with_its_net_unknown_leaves_the_days_net_unknown_and_its_gross(self, cc):
        """PF-H2: a tax in another currency without a rate; never the net of the other income alone."""
        holder = _hold(cc, WHOLE, [_income(1, date(2028, 7, 16), "100"), _income(2, date(2028, 7, 18), "75")])
        amounts = {1: cc.LineAmounts(gross=D("100"), net=D("85")), 2: cc.LineAmounts(gross=D("75"), net=None)}

        lines, left_out = cc.payment_lines(holder, expected=FULL, unconverted=(), incomes=amounts)

        first = next(line for line in lines if line.pay_date == FIRST)
        assert (first.collected, first.collected_net, first.net_known, left_out) == (D("175"), None, False, ())
        assert all(line.net_known for line in lines if line.pay_date != FIRST)

    def test_no_tax_linked_the_net_is_none(self, cc):
        holder = _hold(cc, WHOLE, [_income(1, date(2028, 7, 16))])

        lines, _left_out = cc.payment_lines(holder, expected=FULL, unconverted=(), incomes={1: cc.LineAmounts(gross=D("175"), net=D("175"))})

        first = next(line for line in lines if line.pay_date == FIRST)
        assert first.collected == D("175")
        assert first.collected_net is None

    def test_a_collected_day_with_an_unknown_expected_amount_keeps_its_income(self, cc):
        holder = _hold(cc, WHOLE, [_income(1, date(2028, 7, 16))])

        lines, _left_out = cc.payment_lines(holder, expected=_expected(None, "175", "175", "175", "175"), unconverted=(), incomes={1: cc.LineAmounts(gross=D("170"), net=D("170"))})

        first = next(line for line in lines if line.pay_date == FIRST)
        assert first.expected is None
        assert first.collected == D("170")

    def test_an_unconverted_day_is_left_out_and_named(self, cc):
        holder = _hold(cc, WHOLE)

        lines, left_out = cc.payment_lines(holder, expected=FULL, unconverted={2}, incomes={})

        assert [line.pay_date for line in lines] == [day for day in COUPON_DAYS if day != THIRD]
        assert left_out == (THIRD,)

    def test_a_day_with_a_failed_income_conversion_is_left_out(self, cc):
        holder = _hold(cc, WHOLE, [_income(1, date(2028, 7, 16)), _income(2, date(2029, 1, 16))])
        amounts = {1: None, 2: cc.LineAmounts(gross=D("175"), net=D("175"))}

        lines, left_out = cc.payment_lines(holder, expected=FULL, unconverted=(), incomes=amounts)

        assert [line.pay_date for line in lines] == COUPON_DAYS[1:]
        assert left_out == (FIRST,)
        second = next(line for line in lines if line.pay_date == SECOND)
        assert second.collected == D("175")

    def test_the_days_left_out_come_in_date_order(self, cc):
        holder = _hold(cc, WHOLE, [_income(1, date(2028, 7, 16))])

        lines, left_out = cc.payment_lines(holder, expected=FULL, unconverted=(3, 1), incomes={1: None})

        assert left_out == (FIRST, SECOND, FOURTH)
        assert [line.pay_date for line in lines] == [THIRD, LAST]


# =============================================================================
# j. the loyalty bonus, on the nominal kept from the interest start (PF-C8)
# =============================================================================

AFTER = date(2030, 8, 1)  # the maturity has come
A_DAY = timedelta(days=1)


def _part(cc, holder, kind):
    found = [part for part in _day(holder, MATURITY).parts if part.occurrence.kind == kind]
    assert len(found) == 1, f"one {kind} on the maturity day: {found}"
    return found[0]


def _bonus(cc, holder):
    return _part(cc, holder, cc.PaymentKind.LOYALTY_BONUS)


def _coupon(cc, holder):
    return _part(cc, holder, cc.PaymentKind.COUPON)


def _with_bonus(cc, moves, incomes=(), *, rule=None, **extra):
    """The holder's calendar of the bond with a 1 % loyalty bonus: 1 per 100, 100 on a nominal of 10 000."""
    return _hold(cc, moves, incomes, rule=rule or _rule(cc, loyalty_bonus=D("0.01")), **extra)


def _assert_no_right(cc, holder, coupon="175"):
    """The bonus is a zero the holder can read, and the day is worth its coupon: an unknown would hide both."""
    bonus = _bonus(cc, holder)
    assert bonus.nominal is not None and bonus.nominal == 0, f"no nominal has the right: {bonus.nominal!r}"
    assert bonus.expected is not None and bonus.expected == 0, f"zero, not unknown: {bonus.expected!r}"
    assert _day(holder, MATURITY).expected == D(coupon), "the coupon alone"


class TestLoyaltyBonusNominal:
    """How much of the nominal has the right to the bonus."""

    @pytest.mark.parametrize("bought", [BOUGHT, INTEREST_START], ids=["before_the_interest_start", "on_the_interest_start"])
    def test_held_from_the_issue_counts_whole(self, cc, bought):
        holder = _with_bonus(cc, [_move(bought, "10000")])

        assert (_bonus(cc, holder).nominal, _bonus(cc, holder).expected) == (D("10000"), D("100"))
        assert _day(holder, MATURITY).expected == D("275")

    def test_what_was_bought_later_does_not_count(self, cc):
        holder = _with_bonus(cc, [_move(BOUGHT, "4000"), _move(date(2029, 1, 20), "6000", order=2)])

        assert (_bonus(cc, holder).nominal, _bonus(cc, holder).expected) == (D("4000"), D("40"))
        assert _day(holder, MATURITY).nominal == D("10000"), "the day's own nominal is the whole"
        assert _coupon(cc, holder).expected == D("175"), "the coupon is paid on the whole"
        assert _day(holder, MATURITY).expected == D("215")

    def test_a_sale_takes_from_what_was_bought_later_first(self, cc):
        """4 000 from the issue, 6 000 later, 3 000 sold: the 4 000 still have the right."""
        holder = _with_bonus(cc, [_move(BOUGHT, "4000"), _move(date(2028, 9, 4), "6000", order=2), _move(date(2029, 1, 20), "-3000", order=3)])

        assert (_bonus(cc, holder).nominal, _day(holder, MATURITY).nominal) == (D("4000"), D("7000"))

    def test_bought_the_day_after_the_interest_start_has_no_right(self, cc):
        _assert_no_right(cc, _with_bonus(cc, [_move(INTEREST_START + A_DAY, "10000")]))

    def test_sold_in_full_and_bought_again_has_no_right(self, cc):
        _assert_no_right(cc, _with_bonus(cc, [_move(BOUGHT, "10000"), _move(date(2028, 9, 4), "-10000", order=2), _move(date(2028, 11, 6), "10000", order=3)]))

    @pytest.mark.parametrize(("left", "right"), [("0.00001", "0"), ("0.00002", "0.00002")], ids=["at_the_threshold", "above_it"])
    def test_a_residue_within_the_dust_is_no_right(self, cc, left, right):
        """What a sale in full leaves behind is nothing kept; above the threshold it is a quantity like any other."""
        holder = _with_bonus(cc, [_move(BOUGHT, "10000"), _move(date(2028, 9, 4), str(D(left) - 10000), order=2), _move(date(2028, 11, 6), "10000", order=3)])

        assert _bonus(cc, holder).nominal == D(right)
        assert _bonus(cc, holder).expected == D(right) / 100

    def test_a_move_between_brokers_on_one_day_keeps_the_right(self, cc):
        moved = date(2028, 9, 4)

        holder = _with_bonus(cc, [_move(BOUGHT, "10000"), _move(moved, "-10000", order=2), _move(moved, "10000", order=3)])

        assert (_bonus(cc, holder).nominal, _bonus(cc, holder).expected) == (D("10000"), D("100"))

    def test_a_sale_still_to_come_is_not_read(self, cc):
        holder = _with_bonus(cc, [_move(BOUGHT, "10000"), _move(date(2029, 6, 1), "-4000", order=2)])

        assert _bonus(cc, holder).nominal == D("10000")

    def test_an_interest_start_still_to_come_reads_todays_quantity(self, cc):
        """Placed before the interest starts, seen in between: what is held at the end of today, nothing after it."""
        today = date(2028, 1, 6)

        holder = _with_bonus(cc, [_move(BOUGHT, "4000"), _move(today, "6000", order=2), _move(date(2028, 1, 10), "-9000", order=3)], today=today)

        assert (_bonus(cc, holder).nominal, _bonus(cc, holder).expected) == (D("10000"), D("100"))

    def test_the_coupons_have_no_nominal_of_their_own(self, cc):
        holder = _with_bonus(cc, WHOLE)

        assert _bonus(cc, holder).nominal == D("10000"), "precondition: the bonus of the same calendar has one"
        coupons = [part for day in holder.days for part in day.parts if part.occurrence.kind == cc.PaymentKind.COUPON]
        assert len(coupons) == len(COUPON_DAYS)
        assert all(part.nominal is None for part in coupons)


class TestLoyaltyBonusAtMaturity:
    """The maturity has come: the days read stop at the one before it."""

    @pytest.mark.parametrize("today", [MATURITY, AFTER], ids=["today_is_the_maturity", "after_it"])
    def test_the_redemption_dated_on_the_maturity_day_keeps_the_right(self, cc, today):
        holder = _with_bonus(cc, [_move(BOUGHT, "10000"), _move(MATURITY, "-10000", order=2)], today=today)

        assert (_bonus(cc, holder).nominal, _bonus(cc, holder).expected) == (D("10000"), D("100"))
        assert _day(holder, MATURITY).expected == D("275")

    def test_part_sold_the_day_before_the_maturity_counts_what_was_left(self, cc):
        holder = _with_bonus(cc, [_move(BOUGHT, "10000"), _move(MATURITY - A_DAY, "-3000", order=2)], today=AFTER)

        assert (_bonus(cc, holder).nominal, _day(holder, MATURITY).nominal) == (D("7000"), D("7000"))

    def test_sold_before_the_maturity_is_nothing_at_all(self, cc):
        """Not the holder's on the day: no expected amount and no nominal, never a zero."""
        holder = _with_bonus(cc, [_move(BOUGHT, "10000"), _move(date(2030, 7, 10), "-10000", order=2)], today=AFTER)

        assert _day(holder, MATURITY).status == cc.CouponStatus.NOT_HELD
        assert (_bonus(cc, holder).nominal, _bonus(cc, holder).expected) == (None, None)
        assert _day(holder, MATURITY).expected is None
        assert holder.loyalty_start_missing is False

    def test_an_income_is_still_matched_to_the_maturity_day(self, cc):
        """The matching does not read the right: what was collected stays collected, beside an expected coupon alone."""
        holder = _with_bonus(cc, [_move(INTEREST_START + A_DAY, "10000")], [_income(1, date(2030, 7, 18), "275")], today=AFTER)

        last = _day(holder, MATURITY)
        assert (last.status, last.income_ids) == (cc.CouponStatus.COLLECTED, (1,))
        assert holder.unmatched == ()
        _assert_no_right(cc, holder)


class TestLoyaltyBonusAndTheDay:
    """What the bonus does to its day: its sum, its certainty, its state."""

    def test_no_right_leaves_the_state_and_the_certainty_as_they_are(self, cc):
        last = _day(_with_bonus(cc, [_move(INTEREST_START + A_DAY, "10000")]), MATURITY)

        assert (last.status, last.certainty) == (cc.CouponStatus.EXPECTED, cc.CouponCertainty.CERTAIN)

    def test_no_right_beside_a_coupon_not_known_the_day_is_not_known(self, cc):
        holder = _with_bonus(cc, [_move(INTEREST_START + A_DAY, "10000")], rule=_rule(cc, coupon_type="floating", annual_rate=None, loyalty_bonus=D("0.01")))

        assert _bonus(cc, holder).expected == 0
        assert _day(holder, MATURITY).expected is None

    def test_a_zero_coupon_with_no_right_is_worth_zero(self, cc):
        rule = cc.CouponRule(maturity=MATURITY, coupon_type="zero_coupon", interest_start=INTEREST_START, loyalty_bonus=D("0.01"))

        holder = _with_bonus(cc, [_move(INTEREST_START + A_DAY, "10000")], rule=rule)

        assert len(_day(holder, MATURITY).parts) == 1
        assert _day(holder, MATURITY).expected is not None and _day(holder, MATURITY).expected == 0

    def test_a_nominal_not_known_gives_the_bonus_neither_nominal_nor_amount(self, cc):
        holder = _with_bonus(cc, WHOLE, nominal_known=False)

        assert (_bonus(cc, holder).nominal, _bonus(cc, holder).expected) == (None, None)
        assert _day(holder, MATURITY).expected is None


class TestLoyaltyBonusWithoutTheInterestStart:
    """The right cannot be counted: the bonus is left out of the day, and the calendar says what is missing."""

    def _rule(self, cc, **extra):
        return _rule(cc, interest_start=None, loyalty_bonus=D("0.01"), **extra)

    def test_the_bonus_has_no_amount_and_the_day_is_its_coupon(self, cc):
        holder = _with_bonus(cc, WHOLE, rule=self._rule(cc))

        assert (_bonus(cc, holder).nominal, _bonus(cc, holder).expected) == (None, None)
        last = _day(holder, MATURITY)
        assert _coupon(cc, holder).expected == last.expected == D("175")
        assert (last.nominal, last.certainty, last.status) == (D("10000"), cc.CouponCertainty.CERTAIN, cc.CouponStatus.EXPECTED)
        assert holder.loyalty_start_missing is True

    def test_beside_a_coupon_not_known_the_day_is_not_known(self, cc):
        holder = _with_bonus(cc, WHOLE, rule=self._rule(cc, coupon_type="floating", annual_rate=None))

        assert _day(holder, MATURITY).expected is None

    def test_a_day_that_is_only_that_bonus_has_no_amount(self, cc):
        """A zero coupon with a bonus: nothing is left to sum, and a zero would say there is no right."""
        holder = _with_bonus(cc, WHOLE, rule=cc.CouponRule(maturity=MATURITY, coupon_type="zero_coupon", loyalty_bonus=D("0.01")))

        assert len(_day(holder, MATURITY).parts) == 1
        assert _day(holder, MATURITY).expected is None
        assert holder.loyalty_start_missing is True

    def test_the_right_of_a_bond_redeemed_at_maturity_is_missing_too(self, cc):
        holder = _with_bonus(cc, [_move(BOUGHT, "10000"), _move(MATURITY, "-10000", order=2)], rule=self._rule(cc), today=MATURITY)

        assert _day(holder, MATURITY).expected == D("175")
        assert holder.loyalty_start_missing is True

    def test_nothing_is_missing_with_the_start_without_a_bonus_or_when_not_held(self, cc):
        sold = [_move(BOUGHT, "10000"), _move(date(2029, 2, 1), "-10000", order=2)]

        assert _with_bonus(cc, WHOLE).loyalty_start_missing is False, "the start is there"
        assert _hold(cc, WHOLE, rule=_rule(cc, interest_start=None)).loyalty_start_missing is False, "no bonus"
        assert _with_bonus(cc, sold, rule=self._rule(cc)).loyalty_start_missing is False, "no longer held"

    def test_the_bonds_own_calendar_does_not_change(self, cc):
        """A guard, green before and after: the profile's calendar is per 100, the same for everyone, and lacks nothing."""
        calendar = _calendar(cc, self._rule(cc))

        assert calendar.amounts_missing == ()
        bonus = next(occurrence for occurrence in calendar.occurrences if occurrence.kind == cc.PaymentKind.LOYALTY_BONUS)
        assert (bonus.amount_per_100, bonus.certainty) == (D("1"), cc.CouponCertainty.CERTAIN)

    def test_the_interest_start_must_be_said(self, cc):
        """No default: a caller that forgot it would silently leave every bonus out."""
        with pytest.raises(TypeError, match="interest_start"):
            cc.holder_calendar(_calendar(cc), WHOLE, [], today=TODAY)
