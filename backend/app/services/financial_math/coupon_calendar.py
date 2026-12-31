"""The coupon calendar of a bond (PF-C1): from the rule of its profile to its payments, and the holder's figures.

A pure calculation: plain dates and Decimals in, plain records out, no database. The rule is what the asset profile
says (maturity, coupon frequency and type, rates, interest start date, day count, step-up schedule, loyalty bonus, the
history of the period coupon); the caller reads it and passes it as a ``CouponRule``.

**The dates** are counted backwards from the maturity, one regular period at a time, each anchored to the maturity
(``interest.anchored_coupon_date``: the end-of-month rule included, PF-D51). They stop at the interest start date; without it,
at a day the caller vouches the bond existed on (``known_since``, PF-D44: the first day it was held in the dashboard),
by default the earlier of ``reference`` and ``today`` (PF-D21): the future coupons need no start date, the past ones
do. A start date after the regular date before it gives a short first coupon, prorated on the day count (ACT/ACT ICMA
when the profile names it or names none).

A known approximation (PF-D51): a maturity on the last day of its month gives every coupon on a month's last day
(30 April → 31 October), as the market's end-of-month rule does. A few bonds pay on the same day number instead
(30 October); the profile cannot say so. The date is then off by up to 3 days, the amount is unchanged, and the income
still falls inside the matching window (PF-D34).

**The amounts** are per 100 of nominal. A fixed coupon is the period coupon (or the annual rate ÷ the coupons a year);
a step-up coupon the rate of the step that holds its last accrual day (the day before payment, PF-D47), ÷ the coupons
a year. A floating, inflation-linked or structured coupon — and one whose type the profile does not say (PF-D45) — is
known only when the history of the period coupon has a value written inside its period (``[period start, payment
day)``, PF-D46), else it is a date only. Nothing is guessed: a missing rate or type, or a gap in the step-up schedule,
leaves the amount empty (``None``) and the coupon ``date_only``; the calendar names the voices the amounts lack.

**Two days** come in, never the system clock: ``today`` decides what is past (the state, PF-D40); ``reference``
(«a», the last day of the page's period, ``today`` by default) decides the next payment, how many remain and the days
counted on every row.

The holder's figures, for the portfolio calendar (PF-C5): the amount for a nominal, how an income finds its payment
(PF-D34), the state of a payment (PF-D33), the totals by month and the two totals of the summary. Their amounts come
in one currency, the one they are summed in: converting is the caller's.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal
from enum import StrEnum
from typing import Any

from backend.app.db.models import TransactionType
from backend.app.schemas.assets.scheduled_investment import DayCountConvention
from backend.app.services.financial_math.holding_window import QuantityMove, lowest_quantity_between, quantity_at_start_of
from backend.app.services.financial_math.interest import COUPONS_PER_YEAR, act_act_icma_fraction, anchored_coupon_date, calculate_day_count_fraction
from backend.app.services.financial_math.native_cash import cash_movement_from_transaction
from backend.app.services.financial_math.weights import sum_or_none
from backend.app.services.platform.data_quality_thresholds import QUANTITY_DUST_THRESHOLD

#: An income counts for a payment from this many days before it …
MATCH_DAYS_BEFORE = 3
#: … to this many days after it (PF-D34): a broker credits a coupon a few days late, never weeks.
MATCH_DAYS_AFTER = 15


class CouponCertainty(StrEnum):
    """How much of a payment is known: its amount and date (``certain``), or its date only (``date_only``)."""

    CERTAIN = "certain"
    DATE_ONLY = "date_only"


class PaymentKind(StrEnum):
    """What a payment is: a coupon, the redemption at maturity, or the loyalty bonus at maturity."""

    COUPON = "coupon"
    REDEMPTION = "redemption"
    LOYALTY_BONUS = "loyalty_bonus"


class CouponStatus(StrEnum):
    """The state of a payment for its holder (PF-D33): collected, past with no income found, still to come."""

    COLLECTED = "collected"
    NOT_RECORDED = "not_recorded"
    EXPECTED = "expected"
    #: the holder did not own the bond at the start of that day (PF-C5): no amount for him
    NOT_HELD = "not_held"


@dataclass(frozen=True)
class RateStep:
    """A row of the step-up schedule (``coupon_schedule``): the annual rate, as a fraction, from ``start`` to ``end``
    (both included). A coupon takes the step that holds its last accrual day, the day before its payment."""

    start: date
    end: date
    rate: Decimal


@dataclass(frozen=True)
class RatePoint:
    """A value of the period coupon (``coupon_period_rate``, a fraction) in the profile's history: true from ``date``
    to ``through``."""

    date: date
    through: date
    value: Decimal


@dataclass(frozen=True)
class CouponRule:
    """The rule of a bond's coupons, as its profile says it. Rates are fractions (0.035 is 3.5 %); the frequency, type
    and day count are the codes of the profile catalogue."""

    maturity: date | None = None
    frequency: str | None = None
    coupon_type: str | None = None
    annual_rate: Decimal | None = None
    period_rate: Decimal | None = None
    interest_start: date | None = None
    day_count: str | None = None
    schedule: tuple[RateStep, ...] = ()
    loyalty_bonus: Decimal | None = None
    period_rate_history: tuple[RatePoint, ...] = ()


@dataclass(frozen=True)
class CouponOccurrence:
    """One payment of the calendar.

    ``period_start``/``period_end`` bound a coupon's accrual (None for the redemption and the loyalty bonus).
    ``amount_per_100`` is the payment per 100 of nominal, None when not known; ``annual_rate`` the annual rate it was
    computed from, None when not known or not a coupon. ``is_past`` is ``pay_date < today``; ``days_from_reference`` is
    ``pay_date − reference`` in days (negative before it).
    """

    pay_date: date
    period_start: date | None
    period_end: date | None
    amount_per_100: Decimal | None
    annual_rate: Decimal | None
    certainty: CouponCertainty
    kind: PaymentKind
    is_past: bool
    days_from_reference: int


@dataclass(frozen=True)
class CouponCalendar:
    """A bond's calendar: its payments in date order (on one day: coupon, loyalty bonus, redemption), the first payment
    day on or after ``reference`` (None after the maturity), how many payment days fall on or after it (a day, not a
    row: at maturity the last coupon, the bonus and the redemption are one day), whether no past coupon can be missing
    (an interest start date was given, or the bond pays no periodic coupon), and the profile voices whose absence leaves
    the amounts unknown (``coupon_type`` when the type is not said, PF-D45; ``coupon_rate`` for a fixed coupon with no
    rate; ``coupon_schedule`` for a step-up coupon with no step)."""

    occurrences: tuple[CouponOccurrence, ...]
    next_payment: date | None
    remaining: int
    past_known: bool
    amounts_missing: tuple[str, ...] = ()


@dataclass(frozen=True)
class CalendarUnavailable:
    """No calendar: the profile voices it needs and lacks (``maturity_date``, ``coupon_frequency``)."""

    missing: tuple[str, ...]


#: The coupon types whose amount depends on the market of each period: known only from the period coupon's history.
_MARKET_TYPES = frozenset({"floating", "inflation_linked", "structured"})
#: The coupon types whose redemption is not 100 for certain: an inflation-linked bond returns its revalued capital, a
#: structured one what its formula gives. A bond whose type is not said is not known either (PF-D52).
_INDEXED_CAPITAL_TYPES = frozenset({"inflation_linked", "structured"})
#: The profile's day count codes other than ACT/ACT ICMA, as the conventions of ``interest``.
_DAY_COUNTS = {
    "act_act_isda": DayCountConvention.ACT_ACT,
    "act_360": DayCountConvention.ACT_360,
    "act_365": DayCountConvention.ACT_365,
    "30_360": DayCountConvention.THIRTY_360,
}
#: On one day: the coupon, then the loyalty bonus, then the redemption.
_KIND_ORDER = {PaymentKind.COUPON: 0, PaymentKind.LOYALTY_BONUS: 1, PaymentKind.REDEMPTION: 2}
_HUNDRED = Decimal(100)
_ZERO = Decimal(0)
_ONE = Decimal(1)


def coupon_calendar(rule: CouponRule, *, today: date, reference: date | None = None, known_since: date | None = None) -> CouponCalendar | CalendarUnavailable:
    """The calendar of ``rule``, seen on ``today`` from ``reference`` (``today`` when None).

    Without an interest start date the coupons begin with the first paid on or after ``known_since`` — a day the caller
    knows the bond existed on (PF-D44) — or, when None, on or after the earlier of ``reference`` and ``today``. With an
    interest start date ``known_since`` is not read.

    Missing maturity, or missing frequency for a bond that pays coupons, gives ``CalendarUnavailable`` with the voices.
    A zero-coupon bond, or one paying at maturity, gives its redemption only (and its loyalty bonus, if any).
    The redemption is 100 per 100, except for an inflation-linked or structured bond, or one whose type is not said
    (PF-D52): there it is a date only.
    """
    zero_coupon = rule.coupon_type == "zero_coupon"
    missing = tuple(voice for voice, absent in (("maturity_date", rule.maturity is None), ("coupon_frequency", rule.frequency is None and not zero_coupon)) if absent)
    maturity = rule.maturity
    if missing or maturity is None:
        return CalendarUnavailable(missing=missing)
    reference = today if reference is None else reference

    payments: list[tuple[date, date | None, date | None, Decimal | None, Decimal | None, PaymentKind]] = []
    per_year = None if zero_coupon else COUPONS_PER_YEAR.get(rule.frequency or "")
    amounts_missing: tuple[str, ...] = ()
    if per_year is not None:
        first_day = known_since if known_since is not None else min(reference, today)
        payments.extend(_coupons(rule, maturity, per_year, first_day))
        amounts_missing = _amounts_missing(rule)
    if rule.loyalty_bonus is not None:
        payments.append((maturity, None, None, rule.loyalty_bonus * _HUNDRED, None, PaymentKind.LOYALTY_BONUS))
    redemption = None if rule.coupon_type is None or rule.coupon_type in _INDEXED_CAPITAL_TYPES else _HUNDRED
    payments.append((maturity, None, None, redemption, None, PaymentKind.REDEMPTION))
    payments.sort(key=lambda payment: (payment[0], _KIND_ORDER[payment[5]]))

    occurrences = tuple(
        CouponOccurrence(
            pay_date=pay_date,
            period_start=period_start,
            period_end=period_end,
            amount_per_100=amount,
            annual_rate=annual_rate,
            certainty=CouponCertainty.CERTAIN if amount is not None else CouponCertainty.DATE_ONLY,
            kind=kind,
            is_past=pay_date < today,
            days_from_reference=(pay_date - reference).days,
        )
        for pay_date, period_start, period_end, amount, annual_rate, kind in payments
    )
    ahead = [occurrence for occurrence in occurrences if occurrence.pay_date >= reference]
    return CouponCalendar(
        occurrences=occurrences,
        next_payment=ahead[0].pay_date if ahead else None,
        remaining=len({occurrence.pay_date for occurrence in ahead}),
        past_known=rule.interest_start is not None or per_year is None,
        amounts_missing=amounts_missing,
    )


def _amounts_missing(rule: CouponRule) -> tuple[str, ...]:
    """The voice whose absence leaves a coupon-paying bond's amounts unknown: its type (PF-D45), a fixed coupon's
    rate, a step-up coupon's schedule. Nothing for a floating type: its amounts wait for the history, not a voice."""
    if rule.coupon_type is None:
        return ("coupon_type",)
    if rule.coupon_type == "step_up":
        return () if rule.schedule else ("coupon_schedule",)
    if rule.coupon_type in _MARKET_TYPES:
        return ()
    return () if rule.period_rate is not None or rule.annual_rate is not None else ("coupon_rate",)


def _coupons(rule: CouponRule, maturity: date, per_year: int, first_day: date) -> Iterator[tuple[date, date | None, date | None, Decimal | None, Decimal | None, PaymentKind]]:
    """The coupons of ``rule``, latest first: ``(pay date, period start, period end, amount per 100, annual rate,
    COUPON)``, back to the interest start date or, without it, to the first paid on or after ``first_day``."""
    months = 12 // per_year
    step = 0
    while True:
        pay_date = anchored_coupon_date(maturity, -step * months)
        if (pay_date <= rule.interest_start) if rule.interest_start is not None else (pay_date < first_day):
            return
        regular_start = anchored_coupon_date(maturity, -(step + 1) * months)
        period_start = max(regular_start, rule.interest_start) if rule.interest_start is not None else regular_start
        period_rate, annual_rate = _rates(rule, per_year, period_start, pay_date)
        if annual_rate is not None and period_start != regular_start:
            amount = annual_rate * _fraction(rule.day_count, period_start, pay_date, maturity, months) * _HUNDRED
        else:
            amount = period_rate * _HUNDRED if period_rate is not None else None
        yield pay_date, period_start, pay_date, amount, annual_rate, PaymentKind.COUPON
        step += 1


def _rates(rule: CouponRule, per_year: int, period_start: date, pay_date: date) -> tuple[Decimal | None, Decimal | None]:
    """The coupon rate of one regular period and the annual rate of the coupon paid on ``pay_date``; None when not
    known."""
    coupon_type = rule.coupon_type
    if coupon_type == "step_up":
        # The step holding the last accrual day: a coupon paid on a step's first day («1 January») accrued on the
        # step before, and one paid on a step's last day on that step, however the rows are written.
        last_accrual_day = pay_date - timedelta(days=1)
        step = next((row for row in rule.schedule if row.start <= last_accrual_day <= row.end), None)
        return (step.rate / per_year, step.rate) if step is not None else (None, None)
    if coupon_type is None or coupon_type in _MARKET_TYPES:  # an unsaid type: the dates, and a known period (PF-D45)
        inside = [point for point in rule.period_rate_history if period_start <= point.date < pay_date]
        if not inside:
            return None, None
        value = max(inside, key=lambda point: point.date).value
        return value, value * per_year
    if rule.period_rate is not None:
        return rule.period_rate, rule.annual_rate if rule.annual_rate is not None else rule.period_rate * per_year
    if rule.annual_rate is not None:
        return rule.annual_rate / per_year, rule.annual_rate
    return None, None


def _fraction(day_count: str | None, start: date, end: date, maturity: date, months: int) -> Decimal:
    """The year fraction of an irregular coupon period on the bond's day count (ACT/ACT ICMA when none is named)."""
    convention = _DAY_COUNTS.get(day_count or "")
    if convention is None:
        return act_act_icma_fraction(start, end, anchor=maturity, months=months)
    return calculate_day_count_fraction(start, end, convention)


def income_per_100_by_day(calendar: CouponCalendar) -> dict[date, Decimal | None]:
    """The income each payment day brings per 100 of nominal: its coupon plus its loyalty bonus, never the redemption.

    One day of payment at maturity (PF-D34): the last coupon and the bonus are summed. None when any income of that day
    has no known amount. Days with only a redemption are left out.
    """
    totals: dict[date, Decimal | None] = {}
    for occurrence in calendar.occurrences:
        if occurrence.kind is PaymentKind.REDEMPTION:
            continue
        day = occurrence.pay_date
        if day in totals and totals[day] is None:
            continue
        totals[day] = None if occurrence.amount_per_100 is None else totals.get(day, Decimal(0)) + occurrence.amount_per_100
    return totals


def linked_taxes(transactions: Iterable[Any], shares: Mapping[int, Decimal]) -> dict[int, dict[str, Decimal]]:
    """The taxes linked to each income (project 66), by the income's id and the tax's own currency (it may not be the
    income's), at their broker's share, as positive amounts for ``net_of_taxes``. A TAX linked to nothing is no income's
    tax."""
    taxes: dict[int, dict[str, Decimal]] = {}
    for tx in transactions:
        if tx.type != TransactionType.TAX or tx.parent_transaction_id is None:
            continue
        movement = cash_movement_from_transaction(tx, share=shares.get(tx.broker_id, _ONE))
        if movement is not None:
            of_income = taxes.setdefault(tx.parent_transaction_id, {})
            of_income[movement.currency] = of_income.get(movement.currency, _ZERO) - movement.native
    return taxes


def net_of_taxes(gross: Decimal, taxes: Iterable[Decimal | None]) -> Decimal | None:
    """An income's gross less its ``taxes`` (positive), all in one currency; None as soon as a tax is not known there (no
    rate): a net without one of its taxes would read as the net."""
    total = sum_or_none(taxes)
    return None if total is None else gross - total


def holder_amount(amount_per_100: Decimal, nominal: Decimal) -> Decimal:
    """What ``nominal`` of the bond receives of a payment of ``amount_per_100`` per 100: ``amount × nominal ÷ 100``."""
    return amount_per_100 * nominal / _HUNDRED


@dataclass(frozen=True)
class IncomeRecord:
    """An interest income of the bond (an ``INTEREST`` transaction): its id, day, gross amount and the day of the asset
    event it is linked to (None when not linked)."""

    id: int
    day: date
    amount: Decimal
    event_day: date | None = None


@dataclass(frozen=True)
class IncomeMatch:
    """Which incomes each payment day received (ids in the order given), and the positive incomes that found none."""

    by_payment: Mapping[date, tuple[int, ...]]
    unmatched: tuple[int, ...]


def match_incomes(payment_days: Sequence[date], incomes: Iterable[IncomeRecord]) -> IncomeMatch:
    """How each income finds its payment day (PF-D34).

    Only positive incomes count; a zero or negative one is ignored (neither matched nor unmatched). An income linked
    to an asset event goes to the payment day nearest the event's day, with no window. One not linked goes to the
    payment day nearest its own day among the days ``P`` with ``P − MATCH_DAYS_BEFORE ≤ income day ≤ P +
    MATCH_DAYS_AFTER`` (the income may come 3 days early or 15 late); with none, it is unmatched. At equal distance the
    earlier payment day wins. Several incomes on one payment day add up.
    """
    days = sorted(set(payment_days))
    matched: dict[date, list[int]] = {}
    unmatched: list[int] = []
    for income in incomes:
        if income.amount <= 0:
            continue
        if income.event_day is not None:
            target = _nearest(days, income.event_day)
        else:
            window = [day for day in days if day - timedelta(days=MATCH_DAYS_BEFORE) <= income.day <= day + timedelta(days=MATCH_DAYS_AFTER)]
            target = _nearest(window, income.day)
        if target is None:
            unmatched.append(income.id)
        else:
            matched.setdefault(target, []).append(income.id)
    return IncomeMatch(by_payment={day: tuple(ids) for day, ids in sorted(matched.items())}, unmatched=tuple(unmatched))


def _nearest(days: Sequence[date], day: date) -> date | None:
    """The day of ``days`` nearest ``day``, the earlier at equal distance; None for no days."""
    return min(days, key=lambda candidate: (abs((candidate - day).days), candidate), default=None)


def coupon_status(pay_date: date, *, today: date, owned: bool, collected: bool) -> CouponStatus | None:
    """The state of a payment for its holder (PF-D33), on the true day ``today``.

    Collected whenever an income was matched to it. Otherwise: a past payment (``pay_date < today``) is not recorded
    when the holder owned the bond on that day, nothing (None) when not; a payment today or later is expected when the
    holder owns the bond, nothing when not.
    """
    if collected:
        return CouponStatus.COLLECTED
    if not owned:
        return None
    return CouponStatus.NOT_RECORDED if pay_date < today else CouponStatus.EXPECTED


@dataclass(frozen=True)
class PaymentLine:
    """A payment day for its holder, in the currency of the sums: what was expected (None when not known), what was
    collected, gross (None when nothing was), and net of its linked taxes (None: no tax linked, the net is the gross; or,
    with ``net_known`` False, a linked tax has no rate and the net is not known).
    ``status`` is the day's (``coupon_status``, on the true today): it tells a past day not recorded from one to come.

    The caller gives the payment days of the bonds held (never a ``not_held`` day) and no redemption: what is not a
    line is in no total."""

    pay_date: date
    expected: Decimal | None
    collected: Decimal | None
    collected_net: Decimal | None = None
    status: CouponStatus = field(kw_only=True)
    net_known: bool = field(default=True, kw_only=True)


@dataclass(frozen=True)
class CollectedTotal:
    """«Incassato nel periodo»: the gross collected and the net (the gross less the linked taxes; None
    when a day's is not known)."""

    gross: Decimal
    net: Decimal | None


@dataclass(frozen=True)
class NextTwelveMonths:
    """«Attesi nei prossimi 12 mesi»: the expected sum, how much of it is already collected (the true gross), and how
    many payment days have no known amount and no income (to be fixed)."""

    expected: Decimal
    collected: Decimal
    unknown: int


@dataclass(frozen=True)
class MonthTotal:
    """One month of the calendar's bars: the collected sum, and the days not collected in two halves (PF-D64). To come
    (today or later): their expected sum, and how many have no known amount (to be fixed). Past with no income found:
    ``not_recorded``, their expected sum, and ``not_recorded_unknown``, how many have no known amount. ``total`` is the
    three sums together, a part of the whole when an amount is unknown."""

    year: int
    month: int
    collected: Decimal
    expected: Decimal
    unknown: int
    not_recorded: Decimal
    not_recorded_unknown: int
    total: Decimal


def monthly_totals(lines: Iterable[PaymentLine]) -> list[MonthTotal]:
    """The totals of every month with at least one line, in calendar order. A collected line adds its collected amount;
    one not collected adds its expected amount, or counts as unknown when that is None: among the not recorded when its
    status says so (a past day), else among the days to come."""
    months: dict[tuple[int, int], list] = {}
    for line in lines:
        bucket = months.setdefault((line.pay_date.year, line.pay_date.month), [Decimal(0), Decimal(0), 0, Decimal(0), 0])
        if line.collected is not None:
            bucket[0] += line.collected
            continue
        half = 3 if line.status is CouponStatus.NOT_RECORDED else 1
        if line.expected is not None:
            bucket[half] += line.expected
        else:
            bucket[half + 1] += 1
    return [MonthTotal(year=year, month=month, collected=c, expected=e, unknown=u, not_recorded=n, not_recorded_unknown=nu, total=c + e + n) for (year, month), (c, e, u, n, nu) in sorted(months.items())]


def collected_between(lines: Iterable[PaymentLine], start: date, end: date) -> CollectedTotal:
    """«Incassato nel periodo» (PF-D48): the incomes matched to the payment days in ``[start, end]`` — by the payment
    day, never the day of the credit (a coupon of 29 June credited on 2 July is in a period ending on 30 June) — gross,
    and net of their linked taxes, None when a day's net is not known."""
    gross = Decimal(0)
    nets: list[Decimal | None] = []
    for line in lines:
        if line.collected is not None and start <= line.pay_date <= end:
            gross += line.collected
            nets.append(line.collected_net if line.collected_net is not None or not line.net_known else line.collected)
    return CollectedTotal(gross=gross, net=sum_or_none(nets))


def expected_next_12_months(lines: Iterable[PaymentLine], reference: date) -> NextTwelveMonths:
    """«Attesi nei prossimi 12 mesi» (PF-D36, PF-D48), from ``reference``: the payment days after ``reference`` and no
    later than the same day 12 months on (``anchored_coupon_date(reference, 12)``).

    Every such day counts at its expected amount, collected or not; a day with no expected amount but an income counts
    at what was collected, and is not to be fixed. Beside it: the collected gross of those days, and how many have
    neither an expected amount nor an income."""
    end = anchored_coupon_date(reference, 12)
    expected, collected, unknown = Decimal(0), Decimal(0), 0
    for line in lines:
        if not reference < line.pay_date <= end:
            continue
        if line.collected is not None:
            collected += line.collected
        if line.expected is not None:
            expected += line.expected
        elif line.collected is not None:
            expected += line.collected
        else:
            unknown += 1
    return NextTwelveMonths(expected=expected, collected=collected, unknown=unknown)


# =============================================================================
# THE HOLDER'S CALENDAR (PF-C5)
# =============================================================================


@dataclass(frozen=True)
class RatePeriod:
    """A stretch of coupon periods paid at one annual rate: from the start of the first to the end of the last."""

    start: date
    end: date
    annual_rate: Decimal


def rate_periods(calendar: CouponCalendar) -> tuple[RatePeriod, ...]:
    """The rate stretches of the calendar's coupons, in date order: neighbouring periods at the same annual rate make
    one stretch; a coupon whose rate is not known (None) ends a stretch and starts none."""
    periods: list[RatePeriod] = []
    current: RatePeriod | None = None
    for occurrence in calendar.occurrences:
        if occurrence.kind is not PaymentKind.COUPON:
            continue
        rate, start = occurrence.annual_rate, occurrence.period_start
        if rate is None or start is None:
            if current is not None:
                periods.append(current)
            current = None
        elif current is not None and current.annual_rate == rate:
            current = RatePeriod(start=current.start, end=occurrence.pay_date, annual_rate=rate)
        else:
            if current is not None:
                periods.append(current)
            current = RatePeriod(start=start, end=occurrence.pay_date, annual_rate=rate)
    if current is not None:
        periods.append(current)
    return tuple(periods)


@dataclass(frozen=True)
class HolderPart:
    """One income of a payment day for its holder (a coupon, or the loyalty bonus): the occurrence and its expected
    amount (None when not known, the nominal is not known, or the bond is not held).

    A coupon is paid on the day's nominal. The loyalty bonus is paid only on ``nominal``, the part held without a break
    from the bond's issue (PF-C8): zero, not None, when there is none; None when it cannot be told, for want of the
    interest start date, and always None on a coupon."""

    occurrence: CouponOccurrence
    expected: Decimal | None
    nominal: Decimal | None = None


@dataclass(frozen=True)
class HolderPaymentDay:
    """A payment day for the holder (PF-D55): the unit of the dashboard's calendar, its coupon and bonus together.

    ``nominal`` is what the holder owns for it — at the start of its day when the day is today or past (PF-D50), today's
    when it is future (PF-D38) — None when the quantity is not a nominal (PF-D54). ``expected`` is the sum of its parts,
    None when any is None; a loyalty bonus that cannot be counted for want of the interest start date is left out of the
    sum, so the last coupon keeps its amount (PF-C8). ``certainty`` is ``certain`` only when every part's amount per
    100 is known. ``status`` is ``coupon_status``'s, ``not_held`` where it has none. ``income_ids`` are the incomes matched to the day. ``is_next``
    marks the first day on or after the reference, collected or not (PF-D40).
    """

    pay_date: date
    parts: tuple[HolderPart, ...]
    status: CouponStatus
    certainty: CouponCertainty
    nominal: Decimal | None
    expected: Decimal | None
    income_ids: tuple[int, ...]
    is_past: bool
    is_next: bool
    days_from_reference: int


@dataclass(frozen=True)
class HolderRedemption:
    """The redemption for the holder (PF-D55): never a payment day, never matched, in no total. ``expected`` is its
    amount per 100 for the nominal at the start of the maturity day (today's when it is future); None when not known
    (PF-D52), when the nominal is not known, or when the bond is not held then."""

    pay_date: date
    amount_per_100: Decimal | None
    expected: Decimal | None
    is_past: bool


@dataclass(frozen=True)
class HolderCalendar:
    """The holder's payment days in date order, the redemption, and the positive incomes no day took (PF-D34).
    ``loyalty_start_missing``: the bond is held at maturity and pays a loyalty bonus, but without its interest start date
    the holder's right to it cannot be told (PF-C8)."""

    days: tuple[HolderPaymentDay, ...]
    redemption: HolderRedemption | None
    unmatched: tuple[int, ...]
    loyalty_start_missing: bool = False


def _loyalty_part(occurrence: CouponOccurrence, moves: Sequence[QuantityMove], *, today: date, interest_start: date | None) -> HolderPart:
    """The loyalty bonus of a holder of the bond at maturity, on the nominal held without a break from its issue
    (PF-C8); without ``interest_start`` neither the nominal nor the amount can be told."""
    if interest_start is None:
        return HolderPart(occurrence=occurrence, expected=None)
    # The redemption leaves on the maturity day: once that has come, the day before is the last one that counts
    entitled = lowest_quantity_between(moves, interest_start, min(today, occurrence.pay_date - timedelta(days=1)))
    if entitled <= QUANTITY_DUST_THRESHOLD:
        entitled = _ZERO
    expected = holder_amount(occurrence.amount_per_100, entitled) if occurrence.amount_per_100 is not None else None
    return HolderPart(occurrence=occurrence, expected=expected, nominal=entitled)


def _day_expected(parts: Sequence[HolderPart], *, bonus_counted: bool) -> Decimal | None:
    """What a payment day brings: the sum of its parts, None when any is None. ``bonus_counted`` False (no interest
    start date): the bonus is left out, so that it does not hide the coupon paid with it; alone, it leaves None."""
    counted = [part.expected for part in parts if bonus_counted or part.occurrence.kind is not PaymentKind.LOYALTY_BONUS]
    return sum_or_none(counted) if counted else None


def holder_calendar(calendar: CouponCalendar, moves: Sequence[QuantityMove], incomes: Iterable[IncomeRecord], *, today: date, interest_start: date | None, nominal_known: bool = True) -> HolderCalendar:
    """The calendar seen by the holder of ``moves`` (his quantity stream of the bond, at his share, every broker of the
    scope together), with ``incomes`` matched to its payment days (``match_incomes``: the days of the coupons and of the
    bonus, never the redemption).

    Held on a day when the quantity at its start is above the dust threshold (PF-D50); a future day reads today's
    quantity (PF-D38). ``nominal_known`` False (a quote base other than 100, PF-D54): the states and the incomes as usual,
    no nominal and no expected amount.

    The loyalty bonus goes only to who holds the bond from its issue to its maturity (PF-C8): it is counted on the lowest
    nominal held at the end of a day from ``interest_start`` to today, or to the day before the maturity once that has
    come (the redemption leaves on the maturity day). Before ``interest_start`` it is today's nominal.
    """
    after_today = today + timedelta(days=1)

    def quantity_for(day: date) -> Decimal:
        # PF-D50: a day that has come reads its start; PF-D38: a future day reads today's (every move up to today)
        return quantity_at_start_of(moves, day if day <= today else after_today)

    def expected_for(amount_per_100: Decimal | None, quantity: Decimal) -> Decimal | None:
        held = quantity > QUANTITY_DUST_THRESHOLD
        return holder_amount(amount_per_100, quantity) if held and nominal_known and amount_per_100 is not None else None

    def part_for(occurrence: CouponOccurrence, quantity: Decimal) -> HolderPart:
        if occurrence.kind is PaymentKind.LOYALTY_BONUS:
            counts = nominal_known and quantity > QUANTITY_DUST_THRESHOLD
            return _loyalty_part(occurrence, moves, today=today, interest_start=interest_start if counts else None)
        return HolderPart(occurrence=occurrence, expected=expected_for(occurrence.amount_per_100, quantity))

    by_day: dict[date, list[CouponOccurrence]] = {}
    redemption_occurrence: CouponOccurrence | None = None
    for occurrence in calendar.occurrences:
        if occurrence.kind is PaymentKind.REDEMPTION:
            redemption_occurrence = occurrence
        else:
            by_day.setdefault(occurrence.pay_date, []).append(occurrence)
    match = match_incomes(list(by_day), incomes)
    next_day = next((day for day in sorted(by_day) if by_day[day][0].days_from_reference >= 0), None)

    days: list[HolderPaymentDay] = []
    for pay_date in sorted(by_day):
        occurrences = by_day[pay_date]
        quantity = quantity_for(pay_date)
        parts = tuple(part_for(occurrence, quantity) for occurrence in occurrences)
        income_ids = match.by_payment.get(pay_date, ())
        status = coupon_status(pay_date, today=today, owned=quantity > QUANTITY_DUST_THRESHOLD, collected=bool(income_ids)) or CouponStatus.NOT_HELD
        known = all(occurrence.amount_per_100 is not None for occurrence in occurrences)
        days.append(
            HolderPaymentDay(
                pay_date=pay_date,
                parts=parts,
                status=status,
                certainty=CouponCertainty.CERTAIN if known else CouponCertainty.DATE_ONLY,
                nominal=quantity if nominal_known else None,
                expected=_day_expected(parts, bonus_counted=interest_start is not None),
                income_ids=income_ids,
                is_past=pay_date < today,
                is_next=pay_date == next_day,
                days_from_reference=occurrences[0].days_from_reference,
            )
        )
    redemption = None
    if redemption_occurrence is not None:
        amount = redemption_occurrence.amount_per_100
        redemption = HolderRedemption(
            pay_date=redemption_occurrence.pay_date,
            amount_per_100=amount,
            expected=expected_for(amount, quantity_for(redemption_occurrence.pay_date)),
            is_past=redemption_occurrence.is_past,
        )
    bonus_days = [occurrence.pay_date for occurrence in calendar.occurrences if occurrence.kind is PaymentKind.LOYALTY_BONUS]
    loyalty_start_missing = interest_start is None and any(quantity_for(day) > QUANTITY_DUST_THRESHOLD for day in bonus_days)
    return HolderCalendar(days=tuple(days), redemption=redemption, unmatched=match.unmatched, loyalty_start_missing=loyalty_start_missing)


@dataclass(frozen=True)
class LineAmounts:
    """The amounts of one income, in the currency of the sums: gross, and net of its linked taxes (None: a tax has no rate)."""

    gross: Decimal
    net: Decimal | None


def payment_lines(holder: HolderCalendar, *, expected: Sequence[Decimal | None], unconverted: Collection[int], incomes: Mapping[int, LineAmounts | None]) -> tuple[list[PaymentLine], tuple[date, ...]]:
    """The holder's payment days as ``PaymentLine`` in the currency of the sums, and the days left out for a missing
    conversion.

    ``expected`` holds each day's expected amount already converted (aligned with ``holder.days``; None: not known),
    ``unconverted`` the indexes of the days whose conversion failed; ``incomes`` each income's converted amounts (None:
    its conversion failed). One line per day held (never a ``not_held`` day); the redemption is never a line (PF-D48).
    The collected gross and net are the sums of the day's incomes; the net is None when no tax is linked to them, or when
    it is not known for one of them (``net_known`` False: the gross still counts). A day whose expected amount or gross has
    no conversion is no line: it is returned among the days left out, never summed as unknown or as uncollected.
    """
    lines: list[PaymentLine] = []
    left_out: list[date] = []
    for index, day in enumerate(holder.days):
        if day.status is CouponStatus.NOT_HELD:
            continue
        amounts = [incomes.get(income_id) for income_id in day.income_ids]
        if index in unconverted or any(amount is None for amount in amounts):
            left_out.append(day.pay_date)
            continue
        known = [amount for amount in amounts if amount is not None]
        gross = sum((amount.gross for amount in known), Decimal(0)) if known else None
        net = sum_or_none(amount.net for amount in known) if known else None
        lines.append(PaymentLine(pay_date=day.pay_date, expected=expected[index], collected=gross, collected_net=net if net != gross else None, status=day.status, net_known=net is not None or not known))
    return lines, tuple(left_out)
