"""
The coupon calendar of a bond and the holder's figures (PF-C1): ``financial_math/coupon_calendar.py``.

Pinned, calendar:

a. quarterly fixed from an interest start: the dates back from the maturity, the amount per 100, the state follows
   ``today`` (``is_past`` is ``pay_date < today``), the redemption after the last coupon of its day, the days counted
   from ``today``;
b. ``reference`` moves the next payment, the remaining count and the days, never the state;
c. end of month and leap February anchored to the maturity;
d. a short first coupon prorated on ACT/ACT ICMA (named or default) or on the profile's day count;
e. step-up: the rate of the step that holds the payment day (a step's last day belongs to it); a gap leaves the amount
   empty, never the annual rate;
f. zero coupon and at maturity: the redemption only, and the past is known without an interest start (PF-C7);
g. the loyalty bonus at maturity and ``income_per_100_by_day``;
h. floating, inflation-linked, structured: known only from a history value written inside the period;
i. no interest start: from ``today`` on, the past is not known;
j. a matured bond: everything past;
k. missing data: ``CalendarUnavailable``, no rate = date only, no type = fixed.

Pinned, holder: l. ``holder_amount``; m. ``match_incomes`` (window 3 before / 15 after, linked incomes, ties, ignored
amounts); n. ``coupon_status``; o. ``monthly_totals`` (GR-7a: a day not collected is split on its
``status``, past = not recorded, today or later = expected; GR-7b: ``total``, the three amounts in one
figure); p. ``collected_between`` and ``expected_next_12_months``.

All dates and amounts are invented. Red before PF-C1: every function raises ``NotImplementedError``; the module is
imported in a fixture so each test fails on its own.

PURE: no database, no server, no network.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

D = Decimal
TOLERANCE = D("1e-12")


@pytest.fixture
def cc():
    """The module under test, imported in the test's own setup (never at collection)."""
    from backend.app.services.financial_math import coupon_calendar as module  # noqa: PLC0415 — red per test, not at collection

    return module


def _build(cc, rule, today, reference=None, known_since=None):
    calendar = cc.coupon_calendar(rule, today=today, reference=reference, known_since=known_since)
    assert isinstance(calendar, cc.CouponCalendar), f"a calendar: {calendar!r}"
    return calendar


def _coupons(cc, calendar):
    return [o for o in calendar.occurrences if o.kind == cc.PaymentKind.COUPON]


def _of(calendar, day, kind=None):
    found = [o for o in calendar.occurrences if o.pay_date == day and (kind is None or o.kind == kind)]
    assert len(found) == 1, f"one occurrence on {day} ({kind}): {found}"
    return found[0]


def _quarterly(cc, **extra):
    return cc.CouponRule(
        maturity=date(2028, 9, 20),
        frequency="quarterly",
        coupon_type="fixed",
        period_rate=D("0.007"),
        interest_start=date(2026, 9, 20),
        **extra,
    )


# =============================================================================
# a. quarterly fixed
# =============================================================================


def test_quarterly_fixed_calendar(cc):
    calendar = _build(cc, _quarterly(cc), date(2027, 1, 10))
    coupons = _coupons(cc, calendar)
    assert [c.pay_date for c in coupons] == [
        date(2026, 12, 20),
        date(2027, 3, 20),
        date(2027, 6, 20),
        date(2027, 9, 20),
        date(2027, 12, 20),
        date(2028, 3, 20),
        date(2028, 6, 20),
        date(2028, 9, 20),
    ]
    for coupon in coupons:
        assert coupon.amount_per_100 == D("0.70")
        assert coupon.certainty == cc.CouponCertainty.CERTAIN
        assert coupon.annual_rate == D("0.028")
    assert (coupons[0].period_start, coupons[0].period_end) == (date(2026, 9, 20), date(2026, 12, 20))


def test_quarterly_fixed_state_and_counts(cc):
    calendar = _build(cc, _quarterly(cc), date(2027, 1, 10))
    assert _of(calendar, date(2026, 12, 20), cc.PaymentKind.COUPON).is_past is True
    assert _of(calendar, date(2027, 3, 20), cc.PaymentKind.COUPON).is_past is False
    assert calendar.next_payment == date(2027, 3, 20)
    assert calendar.remaining == 7
    assert calendar.past_known is True
    assert _of(calendar, date(2027, 3, 20)).days_from_reference == 69


def test_quarterly_fixed_redemption_after_last_coupon(cc):
    calendar = _build(cc, _quarterly(cc), date(2027, 1, 10))
    last_day = [o for o in calendar.occurrences if o.pay_date == date(2028, 9, 20)]
    assert [o.kind for o in last_day] == [cc.PaymentKind.COUPON, cc.PaymentKind.REDEMPTION]
    redemption = last_day[1]
    assert redemption.amount_per_100 == D(100)
    assert redemption.certainty == cc.CouponCertainty.CERTAIN


# =============================================================================
# b. reference
# =============================================================================


def test_reference_moves_next_payment_not_state(cc):
    calendar = _build(cc, _quarterly(cc), date(2027, 1, 10), reference=date(2026, 11, 1))
    assert calendar.next_payment == date(2026, 12, 20)
    assert calendar.remaining == 8
    first = _of(calendar, date(2026, 12, 20), cc.PaymentKind.COUPON)
    assert first.is_past is True
    assert first.days_from_reference == 49


# =============================================================================
# c. end of month, leap February
# =============================================================================


def test_end_of_month_quarterly(cc):
    rule = cc.CouponRule(
        maturity=date(2028, 8, 31),
        frequency="quarterly",
        coupon_type="fixed",
        period_rate=D("0.01"),
        interest_start=date(2027, 8, 31),
    )
    coupons = _coupons(cc, _build(cc, rule, date(2027, 9, 1)))
    assert [c.pay_date for c in coupons] == [date(2027, 11, 30), date(2028, 2, 29), date(2028, 5, 31), date(2028, 8, 31)]


def test_end_of_month_semiannual_leap(cc):
    rule = cc.CouponRule(
        maturity=date(2029, 8, 31),
        frequency="semiannual",
        coupon_type="fixed",
        period_rate=D("0.02"),
        interest_start=date(2028, 2, 29),
    )
    coupons = _coupons(cc, _build(cc, rule, date(2028, 3, 1)))
    assert [c.pay_date for c in coupons] == [date(2028, 8, 31), date(2029, 2, 28), date(2029, 8, 31)]


# =============================================================================
# d. short first coupon
# =============================================================================


def _short_first(cc, day_count):
    return cc.CouponRule(
        maturity=date(2029, 6, 15),
        frequency="semiannual",
        coupon_type="fixed",
        annual_rate=D("0.04"),
        interest_start=date(2027, 3, 1),
        day_count=day_count,
    )


@pytest.mark.parametrize("day_count", ["act_act_icma", None])
def test_short_first_coupon_icma(cc, day_count):
    coupons = _coupons(cc, _build(cc, _short_first(cc, day_count), date(2027, 3, 2)))
    first = coupons[0]
    assert first.pay_date == date(2027, 6, 15)
    assert first.period_start == date(2027, 3, 1)
    assert abs(first.amount_per_100 - D("0.04") * D(106) / D(364) * 100) < TOLERANCE
    for later in coupons[1:]:
        assert later.amount_per_100 == D("2.00")


def test_short_first_coupon_act_360(cc):
    first = _coupons(cc, _build(cc, _short_first(cc, "act_360"), date(2027, 3, 2)))[0]
    assert abs(first.amount_per_100 - D("0.04") * D(106) / D(360) * 100) < TOLERANCE


# =============================================================================
# e. step-up
# =============================================================================


def _step_up(cc, steps, **extra):
    return cc.CouponRule(
        maturity=date(2030, 3, 10),
        frequency="semiannual",
        coupon_type="step_up",
        interest_start=date(2027, 3, 10),
        schedule=steps,
        **extra,
    )


def test_step_up_rate_of_the_step_holding_the_payment_day(cc):
    """Boundary, first writing: the first step ends ON the coupon day (2028-03-10), the next starts the day after. The
    coupon paid on 2028-03-10 accrued up to the day before, which the first step holds."""
    steps = (
        cc.RateStep(date(2027, 3, 10), date(2028, 3, 10), D("0.03")),
        cc.RateStep(date(2028, 3, 11), date(2030, 3, 10), D("0.04")),
    )
    calendar = _build(cc, _step_up(cc, steps), date(2027, 3, 11))
    first = _of(calendar, date(2027, 9, 10), cc.PaymentKind.COUPON)
    on_step_end = _of(calendar, date(2028, 3, 10), cc.PaymentKind.COUPON)
    later = _of(calendar, date(2028, 9, 10), cc.PaymentKind.COUPON)
    assert first.amount_per_100 == D("1.50")
    assert on_step_end.amount_per_100 == D("1.50")
    assert on_step_end.annual_rate == D("0.03")
    assert later.amount_per_100 == D("2.00")
    assert later.annual_rate == D("0.04")
    assert all(c.certainty == cc.CouponCertainty.CERTAIN for c in _coupons(cc, calendar))


def test_step_up_gap_is_date_only_even_with_annual_rate(cc):
    steps = (cc.RateStep(date(2027, 3, 10), date(2028, 3, 10), D("0.03")),)
    calendar = _build(cc, _step_up(cc, steps, annual_rate=D("0.05")), date(2027, 3, 11))
    after = [c for c in _coupons(cc, calendar) if c.pay_date > date(2028, 3, 10)]
    assert after
    for coupon in after:
        assert coupon.amount_per_100 is None
        assert coupon.certainty == cc.CouponCertainty.DATE_ONLY


def test_step_up_rows_written_as_calendar_years(cc):
    """Boundary, second writing: the first step ends the day BEFORE the coupon day (rows written «1 January → 31
    December», the catalogue's own example). A coupon paid on 1 January accrued on the year before, so it takes that
    year's rate — the step holding its last accrual day, the day before payment."""
    rule = cc.CouponRule(
        maturity=date(2029, 1, 1),
        frequency="semiannual",
        coupon_type="step_up",
        interest_start=date(2026, 1, 1),
        schedule=(
            cc.RateStep(date(2026, 1, 1), date(2026, 12, 31), D("0.03")),
            cc.RateStep(date(2027, 1, 1), date(2029, 1, 1), D("0.04")),
        ),
    )
    calendar = _build(cc, rule, date(2026, 1, 2))
    assert _of(calendar, date(2026, 7, 1), cc.PaymentKind.COUPON).amount_per_100 == D("1.50")
    assert _of(calendar, date(2027, 1, 1), cc.PaymentKind.COUPON).amount_per_100 == D("1.50")
    assert _of(calendar, date(2027, 7, 1), cc.PaymentKind.COUPON).amount_per_100 == D("2.00")


# =============================================================================
# f. zero coupon, at maturity
# =============================================================================


def test_zero_coupon_is_one_redemption(cc):
    rule = cc.CouponRule(maturity=date(2029, 1, 15), coupon_type="zero_coupon")
    calendar = _build(cc, rule, date(2027, 1, 10))
    assert len(calendar.occurrences) == 1
    only = calendar.occurrences[0]
    assert only.kind == cc.PaymentKind.REDEMPTION
    assert only.amount_per_100 == D(100)
    assert only.certainty == cc.CouponCertainty.CERTAIN


def test_at_maturity_frequency_has_only_the_redemption(cc):
    rule = cc.CouponRule(
        maturity=date(2029, 1, 15),
        frequency="at_maturity",
        coupon_type="fixed",
        annual_rate=D("0.03"),
    )
    calendar = _build(cc, rule, date(2027, 1, 10))
    assert [o.kind for o in calendar.occurrences] == [cc.PaymentKind.REDEMPTION]


@pytest.mark.parametrize(
    ("coupon_type", "frequency", "past_known"),
    [
        pytest.param("zero_coupon", None, True, id="zero-coupon"),
        pytest.param("zero_coupon", "semiannual", True, id="zero-coupon-with-a-frequency"),
        pytest.param("fixed", "at_maturity", True, id="at-maturity"),
        pytest.param("fixed", "semiannual", False, id="semiannual"),
    ],
)
def test_without_an_interest_start_the_past_is_known_only_when_no_coupon_is_periodic(cc, coupon_type, frequency, past_known):
    """A bond that pays no periodic coupon has no past coupon to miss (PF-C7)."""
    rule = cc.CouponRule(maturity=date(2030, 3, 1), frequency=frequency, coupon_type=coupon_type, annual_rate=D("0.03"))
    assert _build(cc, rule, date(2026, 12, 15)).past_known is past_known


# =============================================================================
# g. loyalty bonus
# =============================================================================


@pytest.mark.parametrize("coupon_type", ["inflation_linked", "structured", None])
def test_redemption_of_an_indexed_or_structured_bond_is_a_date_only(cc, coupon_type):
    """The capital such a bond returns is not 100 for certain (revalued, or by formula), nor is it for a bond whose type
    the profile does not say (PF-D52): no amount is guessed."""
    rule = cc.CouponRule(maturity=date(2029, 4, 15), frequency="semiannual", coupon_type=coupon_type, interest_start=date(2026, 4, 15))
    redemption = _of(_build(cc, rule, date(2027, 6, 1)), date(2029, 4, 15), cc.PaymentKind.REDEMPTION)
    assert redemption.amount_per_100 is None
    assert redemption.certainty == cc.CouponCertainty.DATE_ONLY


def test_redemption_of_a_floating_bond_is_100(cc):
    rule = cc.CouponRule(maturity=date(2029, 4, 15), frequency="semiannual", coupon_type="floating", interest_start=date(2026, 4, 15))
    redemption = _of(_build(cc, rule, date(2027, 6, 1)), date(2029, 4, 15), cc.PaymentKind.REDEMPTION)
    assert redemption.amount_per_100 == D(100)
    assert redemption.certainty == cc.CouponCertainty.CERTAIN


def _loyalty(cc, **extra):
    return cc.CouponRule(
        maturity=date(2028, 5, 20),
        frequency="semiannual",
        coupon_type="fixed",
        interest_start=date(2026, 5, 20),
        loyalty_bonus=D("0.008"),
        **extra,
    )


def test_loyalty_bonus_order_and_income(cc):
    calendar = _build(cc, _loyalty(cc, period_rate=D("0.0175")), date(2027, 1, 10))
    last_day = [o for o in calendar.occurrences if o.pay_date == date(2028, 5, 20)]
    assert [o.kind for o in last_day] == [cc.PaymentKind.COUPON, cc.PaymentKind.LOYALTY_BONUS, cc.PaymentKind.REDEMPTION]
    assert last_day[1].amount_per_100 == D("0.8")
    income = cc.income_per_100_by_day(calendar)
    assert income[date(2028, 5, 20)] == D("2.55")
    assert set(income) == {c.pay_date for c in _coupons(cc, calendar)}


def test_income_is_none_when_a_coupon_is_unknown(cc):
    calendar = _build(cc, _loyalty(cc), date(2027, 1, 10))
    assert cc.income_per_100_by_day(calendar)[date(2028, 5, 20)] is None


# =============================================================================
# h. floating family
# =============================================================================


def _floating(cc, history, coupon_type="floating", today=date(2027, 6, 1)):
    rule = cc.CouponRule(
        maturity=date(2029, 4, 15),
        frequency="semiannual",
        coupon_type=coupon_type,
        interest_start=date(2026, 4, 15),
        period_rate_history=tuple(history),
    )
    return _build(cc, rule, today)


def _amounts(cc, calendar):
    return {c.pay_date: c for c in _coupons(cc, calendar)}


def test_zero_coupon_remaining_counts_its_one_payment_day(cc):
    rule = cc.CouponRule(maturity=date(2029, 1, 15), coupon_type="zero_coupon")
    calendar = _build(cc, rule, date(2027, 1, 10))
    assert calendar.next_payment == date(2029, 1, 15)
    assert calendar.remaining == 1


def test_loyalty_remaining_counts_payment_days_not_rows(cc):
    """At maturity the coupon, the bonus and the redemption are three rows on one day: that day counts once."""
    calendar = _build(cc, _loyalty(cc, period_rate=D("0.0175")), date(2027, 1, 10))
    days = {o.pay_date for o in calendar.occurrences if o.pay_date >= date(2027, 1, 10)}
    assert len([o for o in calendar.occurrences if o.pay_date == date(2028, 5, 20)]) == 3
    assert calendar.remaining == len(days) == 3


def test_floating_only_next_note(cc):
    calendar = _floating(cc, [cc.RatePoint(date(2027, 4, 18), date(2027, 6, 1), D("0.014"))])
    by_day = _amounts(cc, calendar)
    known = by_day[date(2027, 10, 15)]
    assert known.amount_per_100 == D("1.4")
    assert known.certainty == cc.CouponCertainty.CERTAIN
    for day, coupon in by_day.items():
        if day != date(2027, 10, 15):
            assert coupon.amount_per_100 is None
            assert coupon.certainty == cc.CouponCertainty.DATE_ONLY


def test_floating_full_history(cc):
    history = [
        cc.RatePoint(date(2026, 4, 20), date(2026, 10, 19), D("0.012")),
        cc.RatePoint(date(2026, 10, 20), date(2027, 4, 17), D("0.013")),
        cc.RatePoint(date(2027, 4, 18), date(2027, 6, 1), D("0.014")),
    ]
    by_day = _amounts(cc, _floating(cc, history))
    assert by_day[date(2026, 10, 15)].amount_per_100 == D("1.2")
    assert by_day[date(2027, 4, 15)].amount_per_100 == D("1.3")
    assert by_day[date(2027, 10, 15)].amount_per_100 == D("1.4")
    assert by_day[date(2028, 4, 15)].amount_per_100 is None


def test_floating_value_before_period_start_never_applies(cc):
    history = [cc.RatePoint(date(2027, 4, 10), date(2027, 6, 1), D("0.014"))]
    by_day = _amounts(cc, _floating(cc, history))
    assert by_day[date(2027, 10, 15)].amount_per_100 is None


def test_floating_two_values_in_one_period_later_wins(cc):
    history = [
        cc.RatePoint(date(2027, 4, 18), date(2027, 6, 30), D("0.014")),
        cc.RatePoint(date(2027, 7, 1), date(2027, 8, 1), D("0.015")),
    ]
    by_day = _amounts(cc, _floating(cc, history, today=date(2027, 8, 1)))
    assert by_day[date(2027, 10, 15)].amount_per_100 == D("1.5")


@pytest.mark.parametrize("coupon_type", ["inflation_linked", "structured"])
def test_inflation_and_structured_are_date_only_without_history(cc, coupon_type):
    for coupon in _coupons(cc, _floating(cc, [], coupon_type=coupon_type)):
        assert coupon.amount_per_100 is None
        assert coupon.certainty == cc.CouponCertainty.DATE_ONLY


# =============================================================================
# i. no interest start
# =============================================================================


def _no_start(cc):
    return cc.CouponRule(maturity=date(2029, 6, 15), frequency="semiannual", coupon_type="fixed", period_rate=D("0.02"))


def test_no_interest_start_begins_at_today(cc):
    calendar = _build(cc, _no_start(cc), date(2027, 8, 1))
    first = _coupons(cc, calendar)[0]
    assert first.pay_date == date(2027, 12, 15)
    assert first.period_start == date(2027, 6, 15)
    assert calendar.past_known is False
    assert all(o.pay_date >= date(2027, 8, 1) for o in calendar.occurrences)


def test_known_since_starts_the_coupons(cc):
    calendar = _build(cc, _no_start(cc), date(2027, 8, 1), known_since=date(2026, 7, 1))
    first = _coupons(cc, calendar)[0]
    assert first.pay_date == date(2026, 12, 15)
    assert first.period_start == date(2026, 6, 15)
    assert first.is_past is True
    assert calendar.past_known is False


def test_known_since_on_a_payment_day_includes_it(cc):
    calendar = _build(cc, _no_start(cc), date(2027, 8, 1), known_since=date(2026, 12, 15))
    assert _coupons(cc, calendar)[0].pay_date == date(2026, 12, 15)


def test_default_known_since_is_the_earlier_of_reference_and_today(cc):
    calendar = _build(cc, _no_start(cc), date(2027, 8, 1), reference=date(2027, 1, 10))
    assert _coupons(cc, calendar)[0].pay_date == date(2027, 6, 15)


def test_known_since_is_ignored_with_an_interest_start(cc):
    rule = cc.CouponRule(
        maturity=date(2029, 6, 15),
        frequency="semiannual",
        coupon_type="fixed",
        period_rate=D("0.02"),
        interest_start=date(2026, 6, 15),
    )
    calendar = _build(cc, rule, date(2027, 8, 1), known_since=date(2027, 7, 1))
    assert _coupons(cc, calendar)[0].pay_date == date(2026, 12, 15)


def test_coupon_paid_today_is_included(cc):
    calendar = _build(cc, _no_start(cc), date(2027, 12, 15))
    first = _coupons(cc, calendar)[0]
    assert first.pay_date == date(2027, 12, 15)
    assert first.is_past is False


# =============================================================================
# j. maturity passed
# =============================================================================


def test_matured_bond_is_all_past(cc):
    rule = cc.CouponRule(
        maturity=date(2026, 3, 1),
        frequency="semiannual",
        coupon_type="fixed",
        period_rate=D("0.02"),
        interest_start=date(2024, 3, 1),
    )
    calendar = _build(cc, rule, date(2027, 1, 10))
    assert len(_coupons(cc, calendar)) == 4
    assert all(o.is_past for o in calendar.occurrences)
    assert any(o.kind == cc.PaymentKind.REDEMPTION for o in calendar.occurrences)
    assert calendar.next_payment is None
    assert calendar.remaining == 0


# =============================================================================
# k. missing data
# =============================================================================


def test_nothing_known_is_unavailable(cc):
    result = cc.coupon_calendar(cc.CouponRule(), today=date(2027, 1, 10))
    assert result == cc.CalendarUnavailable(missing=("maturity_date", "coupon_frequency"))


def test_maturity_only_misses_the_frequency(cc):
    result = cc.coupon_calendar(cc.CouponRule(maturity=date(2029, 6, 15), coupon_type="fixed"), today=date(2027, 1, 10))
    assert result == cc.CalendarUnavailable(missing=("coupon_frequency",))


def test_fixed_without_a_rate_is_date_only(cc):
    rule = cc.CouponRule(
        maturity=date(2028, 6, 15),
        frequency="semiannual",
        coupon_type="fixed",
        interest_start=date(2027, 6, 15),
    )
    coupons = _coupons(cc, _build(cc, rule, date(2027, 7, 1)))
    assert coupons
    for coupon in coupons:
        assert coupon.amount_per_100 is None
        assert coupon.certainty == cc.CouponCertainty.DATE_ONLY


def _no_type(cc, **extra):
    return cc.CouponRule(
        maturity=date(2029, 6, 15),
        frequency="semiannual",
        period_rate=D("0.02"),
        interest_start=date(2026, 6, 15),
        **extra,
    )


def test_no_type_with_a_period_rate_is_date_only(cc):
    """No type is not «fixed» (PF-D45): the amounts are empty and the calendar names the missing voice."""
    calendar = _build(cc, _no_type(cc), date(2027, 8, 1))
    coupons = _coupons(cc, calendar)
    assert coupons
    for coupon in coupons:
        assert coupon.amount_per_100 is None
        assert coupon.certainty == cc.CouponCertainty.DATE_ONLY
    assert calendar.amounts_missing == ("coupon_type",)


def test_no_type_with_a_history_value_follows_the_floating_rule(cc):
    """PF-D46: a value written inside the period gives the amount; the period before it stays empty."""
    history = (cc.RatePoint(date(2027, 6, 20), date(2027, 8, 1), D("0.021")),)
    calendar = _build(cc, _no_type(cc, period_rate_history=history), date(2027, 8, 1))
    known = _of(calendar, date(2027, 12, 15), cc.PaymentKind.COUPON)
    assert known.amount_per_100 == D("2.1")
    assert known.certainty == cc.CouponCertainty.CERTAIN
    assert _of(calendar, date(2027, 6, 15), cc.PaymentKind.COUPON).amount_per_100 is None


def test_amounts_missing_fixed_with_a_rate_is_empty(cc):
    assert _build(cc, _quarterly(cc), date(2027, 1, 10)).amounts_missing == ()


def test_amounts_missing_fixed_without_a_rate_names_the_rate(cc):
    rule = cc.CouponRule(maturity=date(2028, 6, 15), frequency="semiannual", coupon_type="fixed", interest_start=date(2027, 6, 15))
    assert _build(cc, rule, date(2027, 7, 1)).amounts_missing == ("coupon_rate",)


def test_amounts_missing_step_up_without_a_schedule_names_the_schedule(cc):
    assert _build(cc, _step_up(cc, ()), date(2027, 3, 11)).amounts_missing == ("coupon_schedule",)


def test_amounts_missing_floating_with_no_history_is_empty(cc):
    """A missing history is not a missing voice: the profile says all it can."""
    assert _floating(cc, []).amounts_missing == ()


# =============================================================================
# l. holder_amount
# =============================================================================


def test_holder_amount(cc):
    assert cc.holder_amount(D("0.70"), D("10000")) == D("70.00")


# =============================================================================
# m. match_incomes
# =============================================================================

PAYMENTS = [date(2027, 3, 20), date(2027, 6, 20)]


def _match(cc, *incomes):
    return cc.match_incomes(PAYMENTS, incomes)


def _income(cc, income_id, day, amount="5", event_day=None):
    return cc.IncomeRecord(id=income_id, day=day, amount=D(amount), event_day=event_day)


@pytest.mark.parametrize(
    ("day", "matched"),
    [
        (date(2027, 3, 23), True),
        (date(2027, 3, 17), True),
        (date(2027, 3, 16), False),
        (date(2027, 4, 4), True),
        (date(2027, 4, 9), False),
    ],
)
def test_match_window(cc, day, matched):
    result = _match(cc, _income(cc, 1, day))
    if matched:
        assert result.by_payment[date(2027, 3, 20)] == (1,)
        assert result.unmatched == ()
    else:
        assert 1 not in result.by_payment.get(date(2027, 3, 20), ())
        assert result.unmatched == (1,)


def test_match_two_brokers_keep_the_given_order(cc):
    result = _match(cc, _income(cc, 7, date(2027, 3, 21)), _income(cc, 3, date(2027, 3, 22)))
    assert result.by_payment[date(2027, 3, 20)] == (7, 3)


def test_match_ignores_zero_and_negative(cc):
    result = _match(cc, _income(cc, 1, date(2027, 3, 20), "-5"), _income(cc, 2, date(2027, 3, 20), "0"))
    assert result.unmatched == ()
    assert not any(result.by_payment.values())


def test_match_linked_income_goes_to_its_event_day(cc):
    result = _match(cc, _income(cc, 1, date(2027, 4, 9), event_day=date(2027, 3, 20)))
    assert result.by_payment[date(2027, 3, 20)] == (1,)


def test_match_linked_income_has_no_window(cc):
    result = _match(cc, _income(cc, 1, date(2027, 4, 25), event_day=date(2027, 4, 25)))
    assert result.by_payment[date(2027, 3, 20)] == (1,)
    assert result.unmatched == ()


def test_match_linked_tie_goes_to_the_earlier_day(cc):
    result = _match(cc, _income(cc, 1, date(2027, 5, 5), event_day=date(2027, 5, 5)))
    assert result.by_payment[date(2027, 3, 20)] == (1,)


def test_match_surplus_on_the_maturity_day_is_still_matched(cc):
    result = _match(cc, _income(cc, 1, date(2027, 6, 21), "100000"))
    assert result.by_payment[date(2027, 6, 20)] == (1,)
    assert result.unmatched == ()


# =============================================================================
# n. coupon_status
# =============================================================================

TODAY = date(2027, 3, 20)


def test_status_collected_wins_even_if_not_owned(cc):
    status = cc.coupon_status(date(2027, 1, 1), today=TODAY, owned=False, collected=True)
    assert status == cc.CouponStatus.COLLECTED


def test_status_past_owned_not_collected(cc):
    status = cc.coupon_status(date(2027, 1, 1), today=TODAY, owned=True, collected=False)
    assert status == cc.CouponStatus.NOT_RECORDED


def test_status_past_not_owned_is_nothing(cc):
    assert cc.coupon_status(date(2027, 1, 1), today=TODAY, owned=False, collected=False) is None


def test_status_today_owned_is_expected(cc):
    assert cc.coupon_status(TODAY, today=TODAY, owned=True, collected=False) == cc.CouponStatus.EXPECTED


def test_status_future_not_owned_is_nothing(cc):
    assert cc.coupon_status(date(2027, 6, 20), today=TODAY, owned=False, collected=False) is None


# =============================================================================
# o. monthly_totals
# =============================================================================


def _line(cc, pay_date, expected, collected, collected_net=None, *, status=None):
    """A ``PaymentLine`` with its state: the one given, else collected when it has an income and expected when not."""
    if status is None:
        status = cc.CouponStatus.COLLECTED if collected is not None else cc.CouponStatus.EXPECTED
    return cc.PaymentLine(pay_date, expected, collected, collected_net, status=status)


def test_payment_line_status_is_required_and_by_name_only(cc):
    with pytest.raises(TypeError):
        cc.PaymentLine(date(2027, 3, 5), D(70), None)
    with pytest.raises(TypeError):
        cc.PaymentLine(date(2027, 3, 5), D(70), None, None, cc.CouponStatus.EXPECTED)


def test_monthly_totals_expected_and_unknown(cc):
    lines = [
        _line(cc, date(2027, 3, 5), D(70), None),
        _line(cc, date(2027, 3, 20), None, None),
    ]
    (month,) = cc.monthly_totals(lines)
    assert (month.year, month.month) == (2027, 3)
    assert (month.expected, month.unknown, month.collected) == (D(70), 1, D(0))


def test_monthly_totals_collected_line_adds_only_collected(cc):
    (month,) = cc.monthly_totals([_line(cc, date(2027, 3, 20), D(70), D(68))])
    assert (month.collected, month.expected, month.unknown) == (D(68), D(0), 0)


def test_monthly_totals_split_the_days_not_collected_on_their_state(cc):
    """GR-7a: one month with a past and a coming side, each with and without an amount; the two sums are the old figures."""
    lines = [
        _line(cc, date(2027, 3, 1), D(500), D(490)),
        _line(cc, date(2027, 3, 5), D(70), None, status=cc.CouponStatus.NOT_RECORDED),
        _line(cc, date(2027, 3, 6), None, None, status=cc.CouponStatus.NOT_RECORDED),
        _line(cc, date(2027, 3, 25), D(8), None, status=cc.CouponStatus.EXPECTED),
        _line(cc, date(2027, 3, 26), None, None, status=cc.CouponStatus.EXPECTED),
        _line(cc, date(2027, 3, 27), None, None, status=cc.CouponStatus.EXPECTED),
    ]
    (month,) = cc.monthly_totals(lines)
    assert month.collected == D(490)
    assert (month.not_recorded, month.not_recorded_unknown) == (D(70), 1)
    assert (month.expected, month.unknown) == (D(8), 2)
    assert (month.expected + month.not_recorded, month.unknown + month.not_recorded_unknown) == (D(78), 3), "nothing lost: the figures before the split"


def test_monthly_totals_total_is_collected_not_recorded_and_expected(cc):
    """GR-7b (GR-D19): one month with all three amounts. The days with no known amount add nothing."""
    lines = [
        _line(cc, date(2027, 3, 1), D(500), D("490.25")),
        _line(cc, date(2027, 3, 5), D(70), None, status=cc.CouponStatus.NOT_RECORDED),
        _line(cc, date(2027, 3, 6), None, None, status=cc.CouponStatus.NOT_RECORDED),
        _line(cc, date(2027, 3, 25), D(8), None, status=cc.CouponStatus.EXPECTED),
        _line(cc, date(2027, 3, 26), None, None, status=cc.CouponStatus.EXPECTED),
    ]
    (month,) = cc.monthly_totals(lines)
    assert month.total == D("568.25")


def test_monthly_totals_total_of_a_month_with_only_unknown_amounts_is_zero(cc):
    lines = [
        _line(cc, date(2027, 3, 6), None, None, status=cc.CouponStatus.NOT_RECORDED),
        _line(cc, date(2027, 3, 26), None, None, status=cc.CouponStatus.EXPECTED),
    ]
    (month,) = cc.monthly_totals(lines)
    assert (month.not_recorded_unknown, month.unknown) == (1, 1), "the month is there, with its two days"
    assert isinstance(month.total, D)
    assert month.total == D(0)


def test_monthly_totals_a_payment_of_today_is_expected(cc):
    """The state decides, and ``coupon_status`` calls a payment of today expected, the one of the day before not recorded."""
    yesterday = date(2027, 3, 19)
    states = {day: cc.coupon_status(day, today=TODAY, owned=True, collected=False) for day in (yesterday, TODAY)}
    (month,) = cc.monthly_totals([_line(cc, yesterday, D(3), None, status=states[yesterday]), _line(cc, TODAY, D(40), None, status=states[TODAY])])
    assert (month.expected, month.not_recorded) == (D(40), D(3))
    assert (month.unknown, month.not_recorded_unknown) == (0, 0)


def test_monthly_totals_calendar_order_across_year_end(cc):
    lines = [
        _line(cc, date(2028, 1, 15), D(1), None),
        _line(cc, date(2027, 12, 15), D(1), None),
    ]
    months = cc.monthly_totals(lines)
    assert [(m.year, m.month) for m in months] == [(2027, 12), (2028, 1)]


# =============================================================================
# p. collected_between, expected_next_12_months
# =============================================================================


def test_collected_between_is_inclusive_and_by_payment_day(cc):
    """Lines by payment day, never the credit day; both bounds are in."""
    lines = [
        _line(cc, date(2027, 6, 29), None, D(70)),
        _line(cc, date(2027, 7, 1), None, D(4)),
        _line(cc, date(2027, 6, 1), None, D(2)),
        _line(cc, date(2027, 5, 31), None, D(8)),
    ]
    result = cc.collected_between(lines, date(2027, 6, 1), date(2027, 6, 30))
    assert isinstance(result, cc.CollectedTotal)
    assert (result.gross, result.net) == (D(72), D(72))


def test_collected_between_net_is_collected_net_else_the_gross(cc):
    lines = [
        _line(cc, date(2027, 6, 10), D(70), D(70), D("61.25")),
        _line(cc, date(2027, 6, 20), D(5), D(5)),
    ]
    result = cc.collected_between(lines, date(2027, 6, 1), date(2027, 6, 30))
    assert (result.gross, result.net) == (D(75), D("66.25"))


def test_collected_between_net_is_unknown_with_a_days_net_unknown_in_the_period_only(cc):
    unknown = cc.PaymentLine(date(2027, 6, 10), D(70), D(70), None, status=cc.CouponStatus.COLLECTED, net_known=False)
    lines = [unknown, _line(cc, date(2027, 7, 20), D(5), D(5), D(4))]
    june, july = (cc.collected_between(lines, date(2027, month, 1), date(2027, month, 28)) for month in (6, 7))
    assert (june.gross, june.net) == (D(70), None), "never the gross as if it were the net"
    assert (july.gross, july.net) == (D(5), D(4))


def test_collected_between_ignores_lines_not_collected(cc):
    lines = [_line(cc, date(2027, 6, 10), D(70), None), _line(cc, date(2027, 6, 20), None, None)]
    result = cc.collected_between(lines, date(2027, 6, 1), date(2027, 6, 30))
    assert (result.gross, result.net) == (D(0), D(0))


def test_expected_next_12_months_window_excludes_reference(cc):
    """The window is (reference, reference + 12 months]: a payment on the reference day is out, one 12 months on is in."""
    lines = [
        _line(cc, date(2027, 1, 10), D(1), None),
        _line(cc, date(2028, 1, 10), D(2), None),
        _line(cc, date(2028, 1, 11), D(4), None),
    ]
    result = cc.expected_next_12_months(lines, date(2027, 1, 10))
    assert isinstance(result, cc.NextTwelveMonths)
    assert (result.expected, result.collected, result.unknown) == (D(2), D(0), 0)


def test_expected_next_12_months_a_collected_line_counts_at_its_expected(cc):
    result = cc.expected_next_12_months([_line(cc, date(2027, 3, 20), D(70), D(68))], date(2027, 1, 10))
    assert (result.expected, result.collected, result.unknown) == (D(70), D(68), 0)


def test_expected_next_12_months_income_without_an_expected_amount(cc):
    result = cc.expected_next_12_months([_line(cc, date(2027, 3, 20), None, D(3))], date(2027, 1, 10))
    assert (result.expected, result.collected, result.unknown) == (D(3), D(3), 0)


def test_expected_next_12_months_nothing_known_is_unknown(cc):
    result = cc.expected_next_12_months([_line(cc, date(2027, 6, 20), None, None)], date(2027, 1, 10))
    assert (result.expected, result.collected, result.unknown) == (D(0), D(0), 1)


def test_the_two_headline_totals_do_not_depend_on_the_state(cc):
    """GR-7a splits the months only: «Incassato nel periodo» and the next twelve months read the same days whatever their state."""

    def headline(status):
        lines = [
            _line(cc, date(2027, 2, 10), D(70), None, status=status),
            _line(cc, date(2027, 2, 20), None, None, status=status),
            _line(cc, date(2027, 3, 10), D(5), D(4), D(3)),
        ]
        return cc.expected_next_12_months(lines, date(2027, 1, 10)), cc.collected_between(lines, date(2027, 2, 1), date(2027, 3, 31))

    past, coming = headline(cc.CouponStatus.NOT_RECORDED), headline(cc.CouponStatus.EXPECTED)
    assert past == coming
    next_months, collected = past
    assert (next_months.expected, next_months.collected, next_months.unknown) == (D(75), D(4), 1)
    assert (collected.gross, collected.net) == (D(4), D(3))
