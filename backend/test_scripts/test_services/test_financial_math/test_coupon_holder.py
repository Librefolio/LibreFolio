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
i. ``payment_lines``: one line per held day, sums of the day's incomes, gross and net, the days left out.

Red before PF-C5: every new function raises ``NotImplementedError``; the module is imported in a fixture so each test
fails on its own. All dates and amounts are invented: a bond maturing 2030-07-15, semiannual, 3.5 % fixed (1.75 per
100 a coupon), interest from 2028-01-15, so its coupons are 2028-07-15, 2029-01-15, 2029-07-15, 2030-01-15 and the
maturity day 2030-07-15; a nominal of 10 000 receives 175 a coupon.

PURE: no database, no server, no network.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from backend.app.services.financial_math.coupon_calendar import IncomeRecord
from backend.app.services.financial_math.holding_window import QuantityMove

D = Decimal

MATURITY = date(2030, 7, 15)
COUPON_DAYS = [date(2028, 7, 15), date(2029, 1, 15), date(2029, 7, 15), date(2030, 1, 15), MATURITY]
FIRST, SECOND, THIRD, FOURTH, LAST = COUPON_DAYS
BOUGHT = date(2028, 1, 2)
TODAY = date(2029, 3, 1)  # the first two days are past, the other three still to come


@pytest.fixture
def cc():
    """The module under test, imported in the test's own setup (never at collection)."""
    from backend.app.services.financial_math import coupon_calendar as module  # noqa: PLC0415 — red per test, not at collection

    return module


def _rule(cc, **extra):
    fields = {"maturity": MATURITY, "frequency": "semiannual", "coupon_type": "fixed", "annual_rate": D("0.035"), "interest_start": date(2028, 1, 15)}
    fields.update(extra)
    return cc.CouponRule(**fields)


def _calendar(cc, rule=None, today=TODAY, reference=None):
    calendar = cc.coupon_calendar(rule or _rule(cc), today=today, reference=reference)
    assert isinstance(calendar, cc.CouponCalendar), f"a calendar: {calendar!r}"
    return calendar


def _move(day, quantity, order=1):
    return QuantityMove(date=day, order=order, quantity=D(quantity))


def _hold(cc, moves, incomes=(), *, rule=None, today=TODAY, reference=None, nominal_known=True):
    calendar = _calendar(cc, rule, today, reference)
    return cc.holder_calendar(calendar, moves, list(incomes), today=today, nominal_known=nominal_known)


def _day(holder, day):
    found = [d for d in holder.days if d.pay_date == day]
    assert len(found) == 1, f"one payment day on {day}: {found}"
    return found[0]


def _income(income_id, day, amount="175", event_day=None, tax="0"):
    return IncomeRecord(id=income_id, day=day, amount=D(amount), event_day=event_day, tax=D(tax))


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

        holder = cc.holder_calendar(calendar, WHOLE, [], today=TODAY)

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

    def test_the_redemption_is_never_a_line(self, cc):
        holder = _hold(cc, WHOLE)

        lines, _left_out = cc.payment_lines(holder, expected=FULL, unconverted=(), incomes={})

        assert len(lines) == len(holder.days) == 5
        assert [line.pay_date for line in lines].count(MATURITY) == 1

    def test_the_collected_gross_and_net_are_the_sums_of_the_days_incomes(self, cc):
        holder = _hold(cc, WHOLE, [_income(1, date(2028, 7, 16), "100", tax="15"), _income(2, date(2028, 7, 18), "75", tax="10")])
        amounts = {1: cc.LineAmounts(gross=D("100"), net=D("85")), 2: cc.LineAmounts(gross=D("75"), net=D("65"))}

        lines, left_out = cc.payment_lines(holder, expected=FULL, unconverted=(), incomes=amounts)

        first = next(line for line in lines if line.pay_date == FIRST)
        assert first.collected == D("175")
        assert first.collected_net == D("150")
        assert first.expected == D("175")
        assert left_out == ()
        assert all(line.collected is None for line in lines if line.pay_date != FIRST)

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
