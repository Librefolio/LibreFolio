"""
Returns: Simple ROI, TWRR, MWRR (XIRR) and annualization — pure math, no I/O.

Also: rebasing to a period's start, net holding return, G/L ratio (of one holding or a group), a change as a fraction
of its base, the timing effect (MWRR − TWRR), realized gain, price return (also as a float for a return series), the
observed annualization factor of a return series, the fixed-period changes of a price or rate (1D … 5Y, both
orientations), and the gain that recovers a drawdown (``required_recovery_return``).

Provides TWRR, MWRR (XIRR), and Simple ROI calculations.

Cash flow sign convention (standard finance):
  - Deposits   → negative amount (money flows INTO portfolio, investor pays out)
  - Withdrawals → positive amount (money flows OUT of portfolio, investor receives)
"""

from __future__ import annotations

import bisect
import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from itertools import pairwise
from typing import NamedTuple


class CashFlowInput(NamedTuple):
    """External cash flow with date.

    Sign convention: negative = deposit (inflow), positive = withdrawal (outflow).
    Dividends and interest are NOT cash flows (they are internal returns).
    """

    date: date
    amount: Decimal


def is_observation(value: Decimal, is_known: bool) -> bool:
    """Whether a day's value says what the portfolio is worth: it is known, or the part of it that is known is above zero.

    A value not known at all is not a zero: the returns skip the day, from the last observation to the next one.
    """
    return is_known or value > 0


class NAVSnapshot(NamedTuple):
    """Portfolio NAV snapshot at a specific date."""

    date: date
    nav: Decimal
    # What the date's new money did by its end: its purchases' gain from the price paid, and the date's costs linked to
    # them or to nothing (portfolio.purchase_gain)
    purchase_gain: Decimal = Decimal("0")
    # False when something held that day has no value: ``nav`` is the part that is known
    is_known: bool = True

    @property
    def is_observation(self) -> bool:
        return is_observation(self.nav, self.is_known)


@dataclass(frozen=True)
class SimpleROIPoint:
    """Single Simple ROI value at a date."""

    date: date
    roi: Decimal


@dataclass(frozen=True)
class TWRRPoint:
    """Single TWRR value at a date."""

    date: date
    twrr: Decimal


@dataclass(frozen=True)
class TWRRPeriodPoint:
    """Unrounded TWRR sub-period values for downstream analytics."""

    date: date
    period_return: Decimal
    wealth_index: Decimal
    cumulative_twrr: Decimal


@dataclass(frozen=True)
class MWRRPoint:
    """Single MWRR value at a date (None if calculation did not converge)."""

    date: date
    mwrr: Decimal | None


@dataclass(frozen=True)
class PeriodRebase:
    """The inputs of a period's return metrics: where the period starts, and what it sees from there.

    ``nav_snapshots`` start at the period's opening snapshot; ``cash_flows`` open with a synthetic
    deposit of the opening NAV (``-start_nav``) and follow with the flows after the opening date.
    """

    start_date: date | None
    start_nav: Decimal
    nav_snapshots: tuple[NAVSnapshot, ...]
    cash_flows: tuple[CashFlowInput, ...]


_PREC_PCT = Decimal("0.000001")  # 6 decimals for percentages
_PREC_AMT = Decimal("0.01")  # 2 decimals for monetary values

# Minimum holding window (days) below which a cumulative return is NOT annualized.
# Annualizing a sub-month return via (1+r)^(365/days) explodes for tiny windows
# (e.g. +13% over 7 days -> ~63000%), which is mathematically correct but useless
# for comparison. Below this floor we return None so the UI shows "—" instead.
_MIN_ANNUALIZATION_DAYS = 30


def annualized_to_cumulative(rate: Decimal | None, days: int) -> Decimal | None:
    """Convert annualized MWRR/XIRR to cumulative return for a given period.

    Formula: r_cum = (1 + r_ann)^(days / 365) - 1

    Returns None if rate is None, <= -1, or computation is invalid.
    """
    if rate is None:
        return None
    if rate <= Decimal("-1"):
        return None
    if days <= 0:
        return Decimal("0")
    try:
        base = float(Decimal("1") + rate)
        exponent = days / 365.0
        cumulative = base**exponent - 1.0
        if not math.isfinite(cumulative):
            return None
        return Decimal(str(cumulative)).quantize(_PREC_PCT, rounding=ROUND_HALF_UP)
    except (OverflowError, InvalidOperation, ValueError):
        return None


def annualizes(days: int, min_days: int = _MIN_ANNUALIZATION_DAYS) -> bool:
    """Whether a window of ``days`` is long enough to annualize a return over (:func:`cumulative_to_annualized`'s floor)."""
    return days >= min_days and days > 0


def cumulative_to_annualized(total_return: Decimal | None, days: int, min_days: int = _MIN_ANNUALIZATION_DAYS) -> Decimal | None:
    """Convert a cumulative return over a holding window to an annualized (CAGR) rate.

    Inverse of :func:`annualized_to_cumulative`.
    Formula: r_ann = (1 + r_cum)^(365 / days) - 1

    Geometric annualization (compounding), so a +2% over 6 months annualizes to
    ~+4.04%, making returns comparable across differing holding durations.

    Returns None when the input is unusable rather than raising:
    - ``total_return`` is None or <= -1 (total loss / impossible),
    - ``days`` < ``min_days`` (window too short to annualize meaningfully; the
      default floor avoids the exponential blow-up of sub-month windows),
    - the computation overflows (e.g. a large return over a very short hold).
    """
    if total_return is None:
        return None
    if total_return <= Decimal("-1"):
        return None
    if not annualizes(days, min_days):
        return None
    try:
        base = float(Decimal("1") + total_return)
        exponent = 365.0 / days
        annualized = base**exponent - 1.0
        if not math.isfinite(annualized):
            return None
        return Decimal(str(annualized)).quantize(_PREC_PCT, rounding=ROUND_HALF_UP)
    except (OverflowError, InvalidOperation, ValueError):
        return None


def rebase_to_period(nav_snapshots: Sequence[NAVSnapshot], cash_flows: Sequence[CashFlowInput], date_from: date | None) -> PeriodRebase:
    """Rebase a whole-history NAV series and its flows on the period that starts at ``date_from``.

    The period opens at the last snapshot dated on or before ``date_from``: its NAV enters as a
    synthetic deposit on its date, the snapshots start there, and only the flows strictly after
    that date follow, since a flow of the opening date is already inside the opening NAV. When
    ``date_from`` precedes every snapshot the period opens empty (NAV 0) on the first snapshot's
    date, and the flows of that date are left out for the same reason: the first snapshot is taken
    after them, and counting them again would double the deposit and drag the XIRR to a pole.

    Without ``date_from``, or without snapshots, the inputs pass through with an opening NAV of 0
    and the first snapshot's date (None without snapshots); a caller that needs a calendar date
    there supplies its own.
    """
    snapshots = tuple(nav_snapshots)
    flows = tuple(cash_flows)
    if date_from is None or not snapshots:
        return PeriodRebase(start_date=snapshots[0].date if snapshots else None, start_nav=Decimal("0"), nav_snapshots=snapshots, cash_flows=flows)
    start_index: int | None = None
    for index, snapshot in enumerate(snapshots):
        if snapshot.date <= date_from:
            start_index = index
    if start_index is None:
        start_date, start_nav, period_snapshots = snapshots[0].date, Decimal("0"), snapshots
    else:
        start_date, start_nav, period_snapshots = snapshots[start_index].date, snapshots[start_index].nav, snapshots[start_index:]
    period_flows = (CashFlowInput(date=start_date, amount=-start_nav), *(flow for flow in flows if flow.date > start_date))
    return PeriodRebase(start_date=start_date, start_nav=start_nav, nav_snapshots=period_snapshots, cash_flows=period_flows)


def net_holding_return(market_pnl: Decimal | None, income: Decimal, costs: Decimal, cost_basis: Decimal) -> Decimal | None:
    """Net return of a holding on the size of its cost: (market P&L + income − costs) / |cost basis|.

    What a short sale brought in is a basis below zero: a loss on it is a return below zero.

    A missing market P&L (no price) counts as 0, so a holding valued at cost still shows the return
    of its coupons and dividends net of fees and taxes. None when the cost basis is 0.
    """
    if cost_basis == 0:
        return None
    market = market_pnl if market_pnl is not None else Decimal("0")
    return (market + income - costs) / abs(cost_basis)


def gain_loss_ratio(gain: Decimal | None, base: Decimal | None, *, positive_base: bool) -> Decimal | None:
    """A gain or loss as a fraction of its base: ``gain / base``, unrounded.

    None when either is missing or the base is 0, and with ``positive_base`` also when the base is
    negative: a capital at or below zero has no meaningful return. Each caller states its guard and
    keeps its own fallback for None.
    """
    if gain is None or base is None or base == 0:
        return None
    if positive_base and base < 0:
        return None
    return gain / base


def change_ratio(change: Decimal | None, base: Decimal | None) -> Decimal | None:
    """A change as a fraction of the size of its base: ``change / |base|``, unrounded.

    The sign is the change's, whatever the base's sign: a P&L that rises from −100 to −50 changed by +50 %. None when
    either is missing or the base is 0.
    """
    if change is None or base is None or base == 0:
        return None
    return change / abs(base)


def holding_day_change_percent(change: Decimal | None, previous_value: Decimal | None) -> Decimal | None:
    """A holding's change over one day as a percentage of its value the day before, to the cent (the «1D %» of a row).

    :func:`change_ratio` × 100: the sign is the change's, whatever the previous value's. None when either is missing or
    the previous value is within a cent of zero, where a percentage would be a division by almost nothing. A group of
    holdings takes the same rule on its sums.
    """
    if change is None or previous_value is None or abs(previous_value) <= _PREC_AMT:
        return None
    ratio = change_ratio(change, previous_value)
    return (ratio * 100).quantize(_PREC_AMT) if ratio is not None else None


def group_gain_loss(holdings: Iterable[tuple[Decimal | None, Decimal | None]]) -> tuple[Decimal | None, Decimal | None]:
    """The gain or loss of a group of holdings and its fraction of their cost: ``(Σ gain, Σ gain / Σ cost)``.

    ``holdings`` are ``(value, gain)`` pairs; a holding's cost is its value less its gain. Only the holdings whose value
    and gain are both known count, on both sides — a holding without a gain never lends its value to the base. The
    ratio follows :func:`gain_loss_ratio` (signed base, None on a zero cost); ``(None, None)`` when no holding counts.
    """
    gain_sum: Decimal | None = None
    cost_sum = Decimal("0")
    for value, gain in holdings:
        if value is None or gain is None:
            continue
        gain_sum = (gain_sum or Decimal("0")) + gain
        cost_sum += value - gain
    if gain_sum is None:
        return None, None
    return gain_sum, gain_loss_ratio(gain_sum, cost_sum, positive_base=False)


def timing_effect(mwrr_cumulative: Decimal | None, twrr: Decimal | None) -> Decimal | None:
    """What the timing of deposits and withdrawals added to the period's return: cumulative MWRR − TWRR.

    Both are fractions of the same period; None when either is missing.
    """
    if mwrr_cumulative is None or twrr is None:
        return None
    return mwrr_cumulative - twrr


def realized_gain[N](proceeds: N | None, cost: N | None) -> N | None:
    """The gain or loss a disposal realizes: ``proceeds - cost``, both already in one currency, in the caller's number type
    (``Decimal`` in the reports, the planner's ``ExactRatio``).

    Decision 26: each leg is converted at its own date — the proceeds at the sale's rate, the cost at the
    purchase's — so a foreign holding's FX move between the two belongs to the realized result. None when
    either leg is unknown (no rate): the result is then unknown too, never computed from native amounts. The
    Dashboard's sales and the lots' closures both go through it; each keeps its own rule for summing them.
    """
    if proceeds is None or cost is None:
        return None
    return proceeds - cost


def unrealized_gain[N](value: N | None, cost: N | None) -> N | None:
    """The gain or loss of selling today at the value, before fees and taxes: ``value - cost``, both already in one currency,
    in the caller's number type (the planner's ``ExactRatio``).

    The value is the quantity held at today's price and rate, the cost the same quantity at its average cost, so a foreign
    holding's FX move since the purchase belongs to the gain. None when either is unknown: never the known one read alone.
    """
    if value is None or cost is None:
        return None
    return value - cost


def price_return(start: Decimal | None, end: Decimal | None) -> Decimal | None:
    """The simple return from one price to a later one: ``end / start - 1``, unrounded.

    None when a price is missing or the starting price is 0: never a division by zero. Callers that
    show a percentage multiply by 100 themselves.
    """
    if start is None or end is None or start == 0:
        return None
    return end / start - 1


def returns_from_first_value(values: Sequence[Decimal | None]) -> list[Decimal | None]:
    """Each value's :func:`price_return` from the series' first known, non-zero value (its base), unrounded, in order.

    The percentage view of a chart line (a price, an average cost): every point read against where the line starts.
    A point before the base is read against it too; a missing point has none, and a series without a base has none at
    all — never a division by zero.
    """
    base = next((value for value in values if value is not None and value != 0), None)
    return [price_return(base, value) for value in values] if base is not None else [None] * len(values)


def index_base_100(base: Decimal | None, value: Decimal | None) -> Decimal | None:
    """``value`` on an index where ``base`` is 100: ``value / base * 100``, unrounded.

    None when either is missing or ``base`` is 0, as :func:`price_return`.
    """
    if base is None or value is None or base == 0:
        return None
    return value / base * 100


def base_100_of_return(fraction: Decimal | None) -> Decimal | None:
    """A return (a fraction, 0.12 = 12 %) on an index where the start is 100: ``100 × (1 + fraction)``, unrounded.

    The chart's «base 100» view of a TWRR or of a position's ``pnl_percent`` — the same figure, said as an index. None
    when the return is None: no return, no point, never 100.
    """
    return None if fraction is None else 100 * (1 + fraction)


def float_price_return(start: Decimal | float, end: Decimal | float) -> float:
    """``price_return`` as a float, for the return series that the risk and signal statistics read.

    A series never carries an unavailable return: a price that is missing or 0 is the caller's error, ValueError. Two
    floats give the float ``end / start - 1`` bit for bit (``risk.metrics``: drawdowns, rallies, a replayed wealth); two
    Decimals the Decimal return, then converted.
    """
    change = price_return(start, end)
    if change is None:
        raise ValueError("a price return needs two prices and a non-zero start")
    return float(change)


#: The calendar days of a year the observed annualization counts: one constant for the factor of a series and for both
#: conversions between calendar days and observations (J-1).
DAYS_PER_YEAR = 365


def observations_per_year(n_observations: int, calendar_days: int) -> float:
    """The observed annualization factor of a return series: ``n_observations × DAYS_PER_YEAR / calendar_days``.

    The one home of the formula (MF-D3): ``observed_annualization`` computes it, and the risk schemas' validators check a
    contract's factor against it (``schemas/risk/``, which may import this pure module). ValueError for a span that is
    not positive.
    """
    if calendar_days <= 0:
        raise ValueError("calendar_days must be positive")
    return n_observations * DAYS_PER_YEAR / calendar_days


def positive_annualization_factor(annualization_factor: float) -> float:
    """An annualization factor as a float, refused unless finite and positive (ValueError): zero, negative, ``inf`` and
    ``nan`` come from an empty or malformed observation calendar and would yield finite-looking figures."""
    normalized = float(annualization_factor)
    if normalized <= 0 or not math.isfinite(normalized):
        raise ValueError("annualization_factor must be finite and positive")
    return normalized


def calendar_days_to_observations(calendar_days: int, per_year: float) -> int:
    """Return how many observations a span of calendar days holds at an observed frequency.

    The inverse of observed annualization: a series observed ``per_year`` times a year holds ``calendar_days × per_year /
    DAYS_PER_YEAR`` observations over the span, and never fewer than one. So a month is 30 calendar days on every series —
    21 observations of one quoted on trading days, 30 of one quoted every day.
    """
    if isinstance(calendar_days, bool) or calendar_days <= 0:
        raise ValueError("calendar_days must be a positive integer")
    return max(1, round(calendar_days * positive_annualization_factor(per_year) / DAYS_PER_YEAR))


def observations_to_calendar_days(observations: int, per_year: float) -> int:
    """The calendar days a run of ``observations`` spans at an observed frequency: ``observations × DAYS_PER_YEAR /
    per_year``, rounded, never fewer than one — the inverse of :func:`calendar_days_to_observations` (J-1), with which
    the simulation discloses its block length in days."""
    if isinstance(observations, bool) or observations <= 0:
        raise ValueError("observations must be a positive integer")
    return max(1, round(observations * DAYS_PER_YEAR / positive_annualization_factor(per_year)))


def observed_annualization(n_observations: int, baseline_date: date | None, final_date: date | None) -> tuple[int, float | None]:
    """The calendar span of a return series and its observed annualization factor: observations × 365 / days.

    ``(0, None)`` for an empty series. A non-empty series needs both dates and a final date after the baseline;
    otherwise ValueError — callers that can meet a zero-day span decide their own fallback before calling.
    """
    if n_observations < 0:
        raise ValueError("n_observations cannot be negative")
    if n_observations == 0:
        return 0, None
    if baseline_date is None or final_date is None:
        raise ValueError("non-empty observations require baseline and final dates")
    calendar_days = (final_date - baseline_date).days
    if calendar_days <= 0:
        raise ValueError("final_date must follow baseline_date")
    return calendar_days, observations_per_year(n_observations, calendar_days)


# The fixed periods of the Assets and FX tables (D-MF6 b): key and calendar days, in display order.
FIXED_PERIODS: tuple[tuple[str, int], ...] = (
    ("1D", 1),
    ("1W", 7),
    ("1M", 30),
    ("3M", 91),
    ("6M", 182),
    ("1Y", 365),
    ("2Y", 730),
    ("3Y", 1095),
    ("5Y", 1825),
)


@dataclass(frozen=True)
class FixedPeriodChange:
    """The change of a price or rate over one fixed period, from ``as_of − days`` to ``as_of``.

    ``change_ratio`` is ``anchor / reference − 1``; ``inverse_change_ratio`` is the change of the inverted quote,
    ``reference / anchor − 1`` (an FX pair read the other way round). Both are fractions, None when either value is
    missing, the reference ≤ 0 or the anchor < 0. An anchor of exactly 0 over a positive reference is a price written
    down to nothing (a defaulted loan, a delisted share): ``change_ratio`` −1 (−100 %), and ``inverse_change_ratio``
    None, since the inverted quote has no value (X's review of X-R59: the period columns showed «—» for it, the
    whole-range Δ −100 %; both now show −100 %).
    """

    key: str
    days: int
    change_ratio: Decimal | None
    inverse_change_ratio: Decimal | None


def days_before(day: date, days: int) -> date | None:
    """``day`` minus ``days`` calendar days; None when that day falls before 0001-01-01, the first day ``date`` has.

    The reference day of a fixed period that would sit before the calendar's start does not exist, so the change over it is
    "no data" (null, shown «—»), not an ``OverflowError``: a table anchored in the year 3 still has its 1D.
    """
    ordinal = day.toordinal() - days
    return date.fromordinal(ordinal) if ordinal >= 1 else None


def fixed_period_dates(as_of: date, periods: Sequence[tuple[str, int]] = FIXED_PERIODS) -> tuple[date, ...]:
    """The days a fixed-period table values: ``as_of``, then ``as_of − days`` for each period (calendar days).

    A period whose reference day would fall before 0001-01-01 has none (see :func:`days_before`): the days returned are the
    ones that exist, so no caller ever asks for a day the calendar has not.
    """
    return (as_of, *(day for _key, days in periods if (day := days_before(as_of, days)) is not None))


def fixed_period_changes(values: Mapping[date, Decimal | None], as_of: date, periods: Sequence[tuple[str, int]] = FIXED_PERIODS) -> tuple[FixedPeriodChange, ...]:
    """Each fixed period's change of a series valued on ``fixed_period_dates(as_of)``.

    ``values`` maps a day to the series' value on it — the caller's valuation of that day (the last stored price on or
    before it, a rate converted at it), None or absent when the day has none. The anchor is the value on ``as_of``, each
    reference the value on ``as_of − days``; a period whose reference day is before 0001-01-01 has no reference, so its change
    is None. The rule of :func:`range_change`: never a number from a missing value, a reference ≤ 0 or a negative anchor; an
    anchor of 0 is −100 %, without an inverse.
    """
    anchor = values.get(as_of)
    changes = []
    for key, days in periods:
        reference_day = days_before(as_of, days)
        change = range_change(values.get(reference_day) if reference_day is not None else None, anchor)
        changes.append(FixedPeriodChange(key=key, days=days, change_ratio=change.change_ratio, inverse_change_ratio=change.inverse_change_ratio))
    return tuple(changes)


@dataclass(frozen=True)
class RangeChange:
    """The change of a price or rate over a whole range, from its reference to its anchor (X-R59).

    The caller values the two ends: the anchor is the value on the range's last day, the reference the value on its
    first day (backward-filled), or the first value inside the range when there is none on or before it — the first and
    last points of the series the page draws. ``change_abs`` is ``anchor − reference`` and ``change_ratio``
    ``anchor / reference − 1``; the inverse fields are the same for the inverted quote (an FX pair read the other way
    round): ``1/anchor − 1/reference`` and ``reference / anchor − 1``. All None when either value is missing, the
    reference ≤ 0 or the anchor < 0. An anchor of exactly 0 over a positive reference is a price written down to nothing
    (a defaulted loan, a delisted share): ``change_abs`` −reference and ``change_ratio`` −1 (−100 %), as the Assets
    cards showed it; the inverse fields None, since the inverted quote has no value.
    """

    change_abs: Decimal | None
    change_ratio: Decimal | None
    inverse_change_abs: Decimal | None
    inverse_change_ratio: Decimal | None


def range_change(reference: Decimal | None, anchor: Decimal | None) -> RangeChange:
    """The whole-range change from ``reference`` to ``anchor`` (see :class:`RangeChange`); unrounded Decimals."""
    if reference is None or anchor is None or reference <= 0 or anchor < 0:
        return RangeChange(change_abs=None, change_ratio=None, inverse_change_abs=None, inverse_change_ratio=None)
    if anchor == 0:
        return RangeChange(change_abs=-reference, change_ratio=Decimal(-1), inverse_change_abs=None, inverse_change_ratio=None)
    return RangeChange(
        change_abs=anchor - reference,
        change_ratio=price_return(reference, anchor),
        inverse_change_abs=1 / anchor - 1 / reference,
        inverse_change_ratio=price_return(anchor, reference),
    )


def required_recovery_return(drawdown: float) -> float | None:
    """The gain that brings a value back to its peak after a peak-relative drawdown: ``-d / (1 + d)``.

    ``drawdown`` is a ratio at or below zero (``-0.2`` = 20 % below the peak), so a fall of 20 % needs a
    gain of 25 %. The form ``-d / (1 + d)`` keeps small values precise, where ``1 / (1 + d) - 1`` loses
    digits. 0 when nothing is lost (never a negative zero); None for a total loss (``d <= -1``), which no
    finite gain recovers. A positive or non-finite drawdown is a caller's error: ValueError.
    """
    value = float(drawdown)
    if not math.isfinite(value) or value > 0:
        raise ValueError("drawdown must be a finite ratio at or below zero")
    if value <= -1.0:
        return None
    if value == 0:
        return 0.0
    return -value / (1.0 + value)


def net_invested_capital(cumulative_flow: Decimal) -> Decimal:
    """The capital a simple ROI divides by: the net of the deposits, ``max(0, −Σ flows)`` (deposits are < 0, withdrawals > 0).

    Withdrawn more than deposited leaves no invested capital: 0, never a negative divisor. A portfolio that came down to 0
    divides by :func:`closed_investment_capital` instead.
    """
    return -cumulative_flow if cumulative_flow < 0 else Decimal("0")


def closed_investment_capital(nav_snapshots: Sequence[NAVSnapshot], cash_flows: Sequence[CashFlowInput]) -> list[Decimal | None]:
    """The capital the simple ROI of a closed investment divides by, at every snapshot: all the money that came in.

    A portfolio whose value comes to exactly 0 from above it is a closed investment (developer decision of 23/12/2026),
    whether the money was taken out or lost: its gain is measured on everything put in, since the net of the deposits says
    nothing any more. The TWRR and the MWRR do tell the two apart (:func:`emptied_with_a_return`): they need a return for that
    day. None up to the day before it, where the ROI divides by :func:`net_invested_capital`. ``cash_flows`` are the
    ROI's own (:func:`period_roi_cash_flows`): the opening value of the period counts as money in, and a day's deposits and
    withdrawals as their difference. A day whose value is not known closes nothing, even when what is known of it is 0.
    """
    snapshots = sorted(nav_snapshots, key=lambda snapshot: snapshot.date)
    last_known, closes = Decimal("0"), []
    for snapshot in snapshots:
        closes.append(snapshot.is_known and snapshot.nav == 0 and last_known > 0)
        last_known = snapshot.nav if snapshot.is_known else last_known
    return _money_in_once_closed(snapshots, cash_flows, closes)


def _money_in_once_closed(snapshots: Sequence[NAVSnapshot], cash_flows: Sequence[CashFlowInput], closes: Sequence[bool]) -> list[Decimal | None]:
    """All the money that came in up to each of the snapshots in date order, from the first one that ``closes`` on; None before it."""
    flows = sorted(_flows_by_date(cash_flows).items())
    money_in, next_flow, closed = Decimal("0"), 0, False
    capital: list[Decimal | None] = []
    for snapshot, closes_here in zip(snapshots, closes, strict=True):
        while next_flow < len(flows) and flows[next_flow][0] <= snapshot.date:
            money_in -= min(flows[next_flow][1], Decimal("0"))
            next_flow += 1
        # Closed once, closed for the rest of the period: money that comes back is added to what came in, so the ROI does not
        # jump on the day of the deposit. The one place that says so.
        closed = closed or closes_here
        capital.append(money_in if closed else None)
    return capital


def calculate_simple_roi(current_nav: Decimal, total_invested: Decimal) -> Decimal:
    """ROI = (NAV - Invested) / Invested. Returns 0 if total_invested == 0."""
    if total_invested == Decimal("0"):
        return Decimal("0")
    return ((current_nav - total_invested) / total_invested).quantize(_PREC_PCT, rounding=ROUND_HALF_UP)


def flows_by_snapshot_date(nav_snapshots: Sequence[NAVSnapshot], cash_flows: Iterable[CashFlowInput]) -> dict[date, Decimal]:
    """The flows summed on the snapshot each one counts on: the first dated on or after it (MF-E2b).

    A series computes only the days that have a NAV; a flow on a day without one — the transaction stays on its day —
    counts on the first day the series computes after it, so the units it bought or sold and the money that paid for
    them meet in the same sub-period (developer decision A, 20/10). A flow before the first snapshot counts on the first,
    a flow after the last on none (its own date, which no snapshot reads). Sums in the order the flows are given, from
    0, as before: a flow already on a snapshot's date is summed exactly as it was.
    """
    snapshot_dates = sorted(snapshot.date for snapshot in nav_snapshots)
    by_date: dict[date, Decimal] = {}
    for cash_flow in cash_flows:
        index = bisect.bisect_left(snapshot_dates, cash_flow.date)
        counted_on = snapshot_dates[index] if index < len(snapshot_dates) else cash_flow.date
        by_date[counted_on] = by_date.get(counted_on, Decimal("0")) + cash_flow.amount
    return by_date


def calculate_simple_roi_series(
    nav_snapshots: list[NAVSnapshot],
    cash_flows: list[CashFlowInput],
) -> list[SimpleROIPoint]:
    """Cumulative Simple ROI series — one point per NAV snapshot.

    For each snapshot t, computes the cumulative net invested capital up to t:
    Net_Invested_t = max(0, -sum(CF_i for i <= t))  # deposits are < 0, withdrawals > 0.
    Each flow counts on the first snapshot dated on or after it (:func:`flows_by_snapshot_date`).

    Then: ROI_t = (NAV_t - Net_Invested_t) / Net_Invested_t.

    From the day the portfolio comes down to exactly 0 on, the gain is divided by all the money that came in instead
    (:func:`closed_investment_capital`): ROI_t = (NAV_t + sum(CF_i for i <= t)) / Money_In_t.

    Returns:
        List of SimpleROIPoint, one per snapshot.
    """
    if not nav_snapshots:
        return []

    sorted_navs = sorted(nav_snapshots, key=lambda s: s.date)
    cf_by_date = flows_by_snapshot_date(sorted_navs, cash_flows)

    result: list[SimpleROIPoint] = []
    cumulative_cf = Decimal("0")

    for snap, closed_capital in zip(sorted_navs, closed_investment_capital(sorted_navs, cash_flows), strict=True):
        # Include any cash flows that happened on or before this snapshot's date
        # (Assuming we accumulate them as we walk chronologically)
        cf_today = cf_by_date.get(snap.date, Decimal("0"))
        cumulative_cf += cf_today

        # Net invested is the opposite of cumulative CF (since deposits are negative)
        # If cumulative_cf is positive, we've withdrawn more than deposited, so invested is 0.
        net_invested = net_invested_capital(cumulative_cf)

        if closed_capital is None:
            roi = calculate_simple_roi(snap.nav, net_invested)
        else:
            ratio = gain_loss_ratio(snap.nav + cumulative_cf, closed_capital, positive_base=True)
            roi = ratio.quantize(_PREC_PCT, rounding=ROUND_HALF_UP) if ratio is not None else Decimal("0")
        result.append(SimpleROIPoint(date=snap.date, roi=roi))

    return result


def period_simple_roi(nav_snapshots: Sequence[NAVSnapshot], cash_flows: Sequence[CashFlowInput]) -> Decimal:
    """The simple ROI of a period as the Dashboard's card shows it: the last point of :func:`calculate_simple_roi_series`; 0 without one."""
    series = calculate_simple_roi_series(list(nav_snapshots), list(cash_flows))
    return series[-1].roi if series else Decimal("0")


def observations(nav_snapshots: Sequence[NAVSnapshot], cash_flows: Iterable[CashFlowInput]) -> list[NAVSnapshot]:
    """The snapshots in date order without the days whose value is not known (:func:`is_observation`).

    The first one after such days closes one stretch with the last one before them, and its flow is all that moved in it
    (:func:`flows_by_snapshot_date`). When money came in on those days, net, its ``purchase_gain`` becomes the gain of the
    whole stretch, so that this money counts as at stake all along: 50, then 5 000 more on an unknown day, then 5 100 is
    +0.99 %, not +100 %. No value tells what that money gained before the rest.
    """
    snapshots = sorted(nav_snapshots, key=lambda snapshot: snapshot.date)
    if all(snapshot.is_observation for snapshot in snapshots):
        return snapshots
    flows = _flows_by_date(cash_flows)
    result: list[NAVSnapshot] = []
    skipped: list[NAVSnapshot] = []
    for snapshot in snapshots:
        if not snapshot.is_observation:
            skipped.append(snapshot)
            continue
        if skipped and result:
            snapshot = snapshot._replace(purchase_gain=_gain_after_unknown_days(result[-1], skipped, snapshot, flows))
        skipped = []
        result.append(snapshot)
    return result


def _gain_after_unknown_days(previous: NAVSnapshot, unknown: Sequence[NAVSnapshot], current: NAVSnapshot, flows: Mapping[date, Decimal]) -> Decimal:
    """The purchase gain of ``current``, the first observation after the ``unknown`` days that follow ``previous``."""
    put_in_before = -sum((amount for day, amount in flows.items() if previous.date < day < current.date), Decimal("0"))
    if previous.nav == 0 or put_in_before > 0:
        return current.nav - (put_in_before - flows.get(current.date, Decimal("0"))) - previous.nav
    return sum((snapshot.purchase_gain for snapshot in unknown), current.purchase_gain)


def calculate_twrr(
    nav_snapshots: list[NAVSnapshot],
    cash_flows: list[CashFlowInput],
) -> TWRRPoint:
    """Time-Weighted Rate of Return (TWRR).

    Algorithm:
    1. Identify external cash flow dates.
    2. nav_snapshots MUST include a NAV for every CF date AND the final date.
    3. For each sub-period [V_start, V_end]:
       - On a CF date: HPR = (V_end_pre_cf - V_start) / V_start
         where V_end_pre_cf = V_end_snapshot - CF_amount  (undo the CF)
       - Without CF: HPR = (V_end - V_start) / V_start
    4. Compose geometrically: TWRR = Π(1 + HPR_i) - 1.

    Sub-periods where V_start == 0 are skipped (no prior investment).

    Args:
        nav_snapshots: Chronologically ordered NAV snapshots. Must include
            one snapshot per CF date and one at the end of the measurement period.
        cash_flows: External deposits/withdrawals (sign convention: deposit < 0).

    Returns:
        TWRRPoint(date=last_snapshot_date, twrr=result)

    Raises:
        ValueError: if fewer than 2 nav_snapshots are provided.
    """
    if len(nav_snapshots) < 2:
        raise ValueError("TWRR requires at least 2 NAV snapshots (start and end).")

    period_series = calculate_twrr_period_series(nav_snapshots, cash_flows)
    if not period_series:
        raise ValueError("TWRR requires at least 2 NAV snapshots with a known value.")
    final = period_series[-1]
    twrr = final.cumulative_twrr.quantize(_PREC_PCT, rounding=ROUND_HALF_UP)
    return TWRRPoint(date=final.date, twrr=twrr)


def _new_money_return(end_base: Decimal, gain: Decimal) -> Decimal:
    """The return of money that found nothing before it: from the value it was put to work at to the end of the day; 0
    when either is not positive."""
    start_base = end_base - gain
    return end_base / start_base - Decimal("1") if end_base > 0 and start_base > 0 else Decimal("0")


def _sub_period_return(previous: NAVSnapshot, current: NAVSnapshot, cash_flow: Decimal) -> Decimal:
    """The return of the sub-period between two snapshots, its flow counted at the end.

    With a net inflow and purchases that gained or lost (``current.purchase_gain``), the sub-period is cut at the purchase:
    before it the gain of the rest over the NAV it starts from, after it the purchases' gain over all the money then at stake, new and
    old. Buying 5 000 at 100 beside 50 of cash, with a close at 98, gives −1.98 %, not −200 %. From a NAV of exactly 0
    there is no «before»: a net inflow has the second half alone, anything else returns 0. From a NAV below 0 (a portfolio
    in debt) a return has no meaning, and the wrong sign: 0 as well.
    """
    if previous.nav < 0:
        return Decimal("0")
    gain = current.purchase_gain
    if previous.nav == 0:
        return _new_money_return(current.nav, gain) if cash_flow < 0 else Decimal("0")
    after_purchase = current.nav - gain
    if cash_flow >= 0 or gain == 0 or after_purchase <= 0:
        return (current.nav + cash_flow - previous.nav) / previous.nav
    before_purchase = (current.nav + cash_flow - gain - previous.nav) / previous.nav
    return (Decimal("1") + before_purchase) * (current.nav / after_purchase) - Decimal("1")


def calculate_twrr_period_series(
    nav_snapshots: list[NAVSnapshot],
    cash_flows: list[CashFlowInput],
    *,
    opens_from_zero: bool = False,
) -> list[TWRRPeriodPoint]:
    """Return exact sub-period HPR and unrounded cumulative TWRR values.

    Each flow counts on the first snapshot dated on or after it (:func:`flows_by_snapshot_date`): one on a day without a
    NAV joins the sub-period that ends on the next snapshot, with the value it bought or sold.

    Each sub-period's gain is divided by the NAV it starts from.

    On a date that brings new money and buys (rule (c) of TJ-P0b, developer decision of 22/12/2026), what the purchases
    gained after their price was paid belongs to the new money too, so it is not divided by the old money alone: see
    :func:`_sub_period_return`. A day that starts from exactly 0 and brings money in counts from the price paid to its
    close. With ``opens_from_zero`` (nothing was there the day before the first snapshot, and money came in on it) the
    first snapshot is such a day: it has a point of its own, and the series compounds on it.

    A day whose value is not known has no point (:func:`observations`). A series that starts on such days starts from the
    first value after them, whatever ``opens_from_zero`` says.
    """
    sorted_navs = observations(nav_snapshots, cash_flows)
    opens_from_zero = opens_from_zero and _starts_observed(nav_snapshots)
    if len(sorted_navs) < (1 if opens_from_zero else 2):
        return []

    cf_by_date = flows_by_snapshot_date(sorted_navs, cash_flows)

    compound = Decimal("1")
    result: list[TWRRPeriodPoint] = []
    if opens_from_zero:
        opening = sorted_navs[0]
        opening_return = _new_money_return(opening.nav, opening.purchase_gain)
        compound += opening_return
        result.append(TWRRPeriodPoint(date=opening.date, period_return=opening_return, wealth_index=compound, cumulative_twrr=opening_return))
    for previous, current in zip(
        sorted_navs,
        sorted_navs[1:],
        strict=False,
    ):
        cash_flow = cf_by_date.get(current.date, Decimal("0"))
        period_return = _sub_period_return(previous, current, cash_flow)
        compound *= Decimal("1") + period_return
        result.append(
            TWRRPeriodPoint(
                date=current.date,
                period_return=period_return,
                wealth_index=compound,
                cumulative_twrr=compound - Decimal("1"),
            )
        )
    return result


def _starts_observed(nav_snapshots: Sequence[NAVSnapshot]) -> bool:
    """Whether the value of the first day is known. If not, what the period opened from says nothing of the day it starts on."""
    return bool(nav_snapshots) and min(nav_snapshots, key=lambda snapshot: snapshot.date).is_observation


def calculate_twrr_series(
    nav_snapshots: list[NAVSnapshot],
    cash_flows: list[CashFlowInput],
    *,
    opens_from_zero: bool = False,
) -> list[TWRRPoint]:
    """Cumulative TWRR series — one point per NAV snapshot (O(N) iterative).

    At each snapshot the TWRR is the geometric product from t0 to that point. ``opens_from_zero`` is
    :func:`calculate_twrr_period_series`'s.

    Returns:
        List of TWRRPoint, one per snapshot with a known value (excluding the first, unless the series opens from zero).
    """
    return [
        TWRRPoint(
            date=point.date,
            twrr=point.cumulative_twrr.quantize(_PREC_PCT, rounding=ROUND_HALF_UP),
        )
        for point in calculate_twrr_period_series(nav_snapshots, cash_flows, opens_from_zero=opens_from_zero)
    ]


def emptied_with_a_return(previous_nav: Decimal, nav: Decimal, point: TWRRPeriodPoint) -> bool:
    """Whether ``point`` is the day a value went to exactly 0 because everything was taken out, not lost.

    What was taken out says what that day made, so its return is known although nothing is left (developer decision of
    23/12/2026, which reverses D-MF5 for the TWRR at exactly 0). Exactly 0, from a value above it: a debt is no such day,
    nor is one paid back to 0. A loss of everything, on that day or before it, leaves nothing to compound on.
    """
    return nav == 0 and previous_nav > 0 and point.period_return > -1 and point.wealth_index > 0


def _stands_emptied(snapshots: Sequence[NAVSnapshot], cash_flows: Sequence[CashFlowInput]) -> list[bool]:
    """Whether, at each of the :func:`observations`, the portfolio stands emptied: from the day of
    :func:`emptied_with_a_return` until its value moves from 0. The one reading of the TWRR and the MWRR."""
    stands = [False] * len(snapshots)
    if not any(snapshot.nav == 0 for snapshot in snapshots[1:]):
        return stands
    points = calculate_twrr_period_series(list(snapshots), list(cash_flows))
    for index, (point, (previous, current)) in enumerate(zip(points, pairwise(snapshots), strict=True), start=1):
        stands[index] = current.nav == 0 and (stands[index - 1] or emptied_with_a_return(previous.nav, current.nav, point))
    return stands


@dataclass(frozen=True)
class PeriodTWRRPoint:
    """The Dashboard's TWRR at a date; None where the card of the period ending there shows «—»."""

    date: date
    twrr: Decimal | None


def period_twrr_series(nav_snapshots: Sequence[NAVSnapshot], cash_flows: Sequence[CashFlowInput], *, opens_from_zero: bool = False) -> list[PeriodTWRRPoint]:
    """The Dashboard's TWRR line (MF-K3): at every snapshot after the first, the cumulative TWRR from the first.

    A portfolio emptied (:func:`emptied_with_a_return`) stands still at the return of that day until money comes back;
    the day it is filled again counts from the price paid. A point is None below zero, where everything was lost, and at a
    zero that follows no value: a debt paid back, or a period that opens on nothing. The sub-periods keep compounding through
    those points. It is None on a day whose value is not known too, and up to the first value of a period that starts on such
    days, that one included (:func:`observations`). A period that ``opens_from_zero`` (:func:`calculate_twrr_period_series`) has a point at its first snapshot too.
    :func:`period_twrr` is the last point, the card of the whole period. Empty without two snapshots (one, opening from
    zero) or without flows.
    """
    if not cash_flows:
        return []
    snapshots = sorted(nav_snapshots, key=lambda snapshot: snapshot.date)
    observed = observations(snapshots, cash_flows)
    shown = {snapshot.date for snapshot, stands in zip(observed, _stands_emptied(observed, cash_flows), strict=True) if snapshot.nav > 0 or stands}
    points = {point.date: point.cumulative_twrr for point in calculate_twrr_period_series(snapshots, list(cash_flows), opens_from_zero=opens_from_zero) if point.date in shown}
    # The first snapshot has a point only in a period that opens from zero
    days = snapshots if opens_from_zero and _starts_observed(snapshots) else snapshots[1:]
    return [PeriodTWRRPoint(date=day.date, twrr=points[day.date].quantize(_PREC_PCT, rounding=ROUND_HALF_UP) if day.date in points else None) for day in days]


def period_twrr(nav_snapshots: Sequence[NAVSnapshot], cash_flows: Sequence[CashFlowInput], *, opens_from_zero: bool = False) -> Decimal | None:
    """The TWRR of a period as the Dashboard's card shows it: the last point of :func:`period_twrr_series`."""
    series = period_twrr_series(nav_snapshots, cash_flows, opens_from_zero=opens_from_zero)
    return series[-1].twrr if series else None


def period_roi_cash_flows(nav_snapshots: Sequence[NAVSnapshot], cash_flows: Sequence[CashFlowInput], date_from: date | None) -> tuple[CashFlowInput, ...]:
    """The flows the period's simple ROI counts its capital from, card and line alike (MF-K3).

    The period's flows (:func:`rebase_to_period`), except when ``date_from`` precedes every snapshot: that period holds
    the whole history, so its capital is every flow, the first day's deposit included — the rebase leaves that one out
    (it is inside the first NAV, which the TWRR and the MWRR start from), and the ROI would see no capital at all.
    """
    if date_from is not None and nav_snapshots and date_from < min(snapshot.date for snapshot in nav_snapshots):
        return tuple(cash_flows)
    return rebase_to_period(nav_snapshots, cash_flows, date_from).cash_flows


# XIRR: a rate is returned only when it is a root of the flows' NPV (|NPV| within this share of the
# flows' size). The bracketing fallback searches 1 + r on a geometric grid, 50 points a decade: from a
# near-total annualized loss (a large loss over a few days annualizes to within 1e-12 of −100%) to a
# gain of 10 000 times a year.
_XIRR_ROOT_TOLERANCE = 1e-7
_XIRR_GRID = tuple(10.0 ** (exponent / 50.0) for exponent in range(-600, 201))


def _xirr_npv(flows: Sequence[tuple[float, float]], rate: float) -> float:
    """NPV of ``(years, amount)`` flows at ``rate``; OverflowError where it cannot be evaluated (1 + r ≤ 0, overflow)."""
    base = 1.0 + float(rate)
    if base <= 0.0:
        raise OverflowError("1 + rate <= 0")
    return sum(amount * base ** (-years) for years, amount in flows)


def _xirr_npv_slope(flows: Sequence[tuple[float, float]], rate: float) -> float:
    """Derivative of :func:`_xirr_npv` with respect to the rate."""
    base = 1.0 + float(rate)
    if base <= 0.0:
        raise OverflowError("1 + rate <= 0")
    return sum(-years * amount * base ** (-years - 1.0) for years, amount in flows)


def _is_xirr_root(flows: Sequence[tuple[float, float]], rate: float, scale: float) -> bool:
    try:
        return math.isfinite(rate) and abs(_xirr_npv(flows, rate)) <= _XIRR_ROOT_TOLERANCE * scale
    except (OverflowError, ZeroDivisionError):
        return False


def _is_bracketed_xirr_root(flows: Sequence[tuple[float, float]], rate: float, scale: float) -> bool:
    """Whether a root the bracketing found solves the NPV equation: :func:`_is_xirr_root`, or the NPV changing sign
    across it (:func:`_changes_sign_at`).

    The second test is for an ill-conditioned NPV (P1b): where its terms are far larger than the flows and cancel, the
    NPV at a true root is only as small as their rounding, and the first test depended on the root's last bits. A sign
    change within ±1e-9 of the rate proves a true root that close. Newton's answer keeps the first test alone: with
    several roots, which one the solve returns stays as it was.
    """
    return _is_xirr_root(flows, rate, scale) or (math.isfinite(rate) and _changes_sign_at(flows, rate))


def _npv_noise_floor(flows: Sequence[tuple[float, float]]) -> float:
    """The size below which an NPV's sign is rounding noise: the error of its terms where they underflow to subnormal
    numbers, at most about one smallest subnormal per unit of amount and per term, four times over."""
    return 4.0 * (sum(abs(amount) for _, amount in flows) + len(flows)) * math.ulp(0.0)


def _opposite_signs(first: float, second: float, noise_floor: float) -> bool:
    """Whether two NPVs have opposite signs, both above ``noise_floor`` (:func:`_npv_noise_floor`) and read from their
    signs (P1b): their product can underflow to 0.0 when both are tiny, and a true sign change would be missed; and the
    sign of a subnormal NPV is rounding noise, which a product large enough to stay nonzero would have trusted."""
    return abs(first) > noise_floor and abs(second) > noise_floor and (first < 0.0) != (second < 0.0)


def _solve_xirr(flows: Sequence[tuple[float, float]], x0: float) -> float | None:
    """A verified root of the NPV of ``(years, amount)`` flows, or None when there is none.

    Newton's method with the analytic slope starts from ``x0``, and its answer is kept only when the NPV
    really vanishes there (:func:`_newton_xirr`). Otherwise every interval of the grid where the NPV changes sign is
    solved by bracketing (Brent), and the root nearest ``x0`` is returned (:func:`_bracketed_xirr`). A rate that does not
    solve the equation is never returned: the bare secant method used before could stop, after an overflow, on one of its
    own starting points and give it back as the rate.
    """
    if _all_flows_zero(flows):
        return None
    scale = _xirr_scale(flows)
    rate = _newton_xirr(flows, x0, scale)
    return rate if rate is not None else _bracketed_xirr(flows, x0, scale)


def _all_flows_zero(flows: Sequence[tuple[float, float]]) -> bool:
    """Whether every amount is zero (MF-P1d): the NPV is then zero at every rate, so no rate solves anything — Newton would
    answer its own starting point. A period opening at 0 whose only deposit falls on its last day is one: the deposit
    joins the final value."""
    return all(amount == 0.0 for _years, amount in flows)


def _xirr_scale(flows: Sequence[tuple[float, float]]) -> float:
    """The size of the flows a verified root's NPV is measured against (:func:`_is_xirr_root`)."""
    return sum(abs(amount) for _, amount in flows) or 1.0


def _newton_xirr(flows: Sequence[tuple[float, float]], x0: float, scale: float) -> float | None:
    """The first step of :func:`_solve_xirr`: Newton's method from ``x0``, its answer kept only when it is a root; never on
    flows that are all zero, where every rate is a «root» (MF-P1d)."""
    if _all_flows_zero(flows):
        return None
    # Imported here: the module's other functions are plain arithmetic, and a schema importing one of them (MF-D3) does
    # not load scipy for it.
    from scipy.optimize import newton as scipy_newton  # noqa: PLC0415

    try:
        rate = float(scipy_newton(lambda r: _xirr_npv(flows, r), x0, fprime=lambda r: _xirr_npv_slope(flows, r), tol=1e-12, maxiter=100))
        if _is_xirr_root(flows, rate, scale):
            return rate
    except (OverflowError, ZeroDivisionError, RuntimeError, ValueError):
        pass
    return None


def _bracketed_xirr(flows: Sequence[tuple[float, float]], x0: float, scale: float) -> float | None:
    """The second step of :func:`_solve_xirr`: the verified root nearest ``x0`` among the grid's sign changes (Brent)."""
    from scipy.optimize import brentq  # noqa: PLC0415

    roots: list[float] = []
    previous_rate: float | None = None
    previous_npv: float | None = None
    noise_floor = _npv_noise_floor(flows)
    for base in _XIRR_GRID:
        rate = base - 1.0
        try:
            npv = _xirr_npv(flows, rate)
        except (OverflowError, ZeroDivisionError):
            previous_rate = previous_npv = None
            continue
        if not math.isfinite(npv):
            previous_rate = previous_npv = None
            continue
        if npv == 0.0:
            # An exact zero is a root only where the NPV changes sign around it (P1c): far from t=0 every term of a
            # period that opens at 0 underflows to 0.0, and the NPV is exactly 0.0 at rates that solve nothing
            if _changes_sign_at(flows, rate):
                roots.append(rate)
        elif previous_rate is not None and previous_npv is not None and _opposite_signs(previous_npv, npv, noise_floor):
            try:
                roots.append(brentq(lambda r: _xirr_npv(flows, r), previous_rate, rate, xtol=1e-14, maxiter=200))
            except (OverflowError, ZeroDivisionError, RuntimeError, ValueError):
                pass
        previous_rate, previous_npv = rate, npv
    verified = [root for root in roots if _is_bracketed_xirr_root(flows, root, scale)]
    return min(verified, key=lambda root: abs(root - x0)) if verified else None


def _bracketed_xirr_at(flows: Sequence[tuple[float, float]], rate: float, scale: float) -> float | None:
    """The root :func:`_bracketed_xirr` finds in the one grid interval holding ``rate``, by the scan's own steps and tests.

    The two grid points around ``rate``, both evaluable and finite: one whose NPV is exactly 0.0 is the root, as the scan
    keeps it; otherwise NPVs of opposite signs (:func:`_opposite_signs`), the same Brent call and the same verification. None wherever the
    scan would not find a verified root there: the caller then runs the whole scan.
    """
    from scipy.optimize import brentq  # noqa: PLC0415

    index = bisect.bisect_left(_XIRR_GRID, 1.0 + rate)
    if index <= 0 or index >= len(_XIRR_GRID):
        return None
    low, high = _XIRR_GRID[index - 1] - 1.0, _XIRR_GRID[index] - 1.0
    try:
        low_npv, high_npv = _xirr_npv(flows, low), _xirr_npv(flows, high)
    except (OverflowError, ZeroDivisionError):
        return None
    if not (math.isfinite(low_npv) and math.isfinite(high_npv)):
        return None
    # The scan keeps a grid point whose NPV is exactly 0.0 as a root (a rate of exactly 0, a constant value) when the
    # NPV changes sign around it (P1c: not a point where every term underflowed)
    if high_npv == 0.0 or low_npv == 0.0:
        exact = high if high_npv == 0.0 else low
        return exact if _changes_sign_at(flows, exact) and _is_xirr_root(flows, exact, scale) else None
    if not _opposite_signs(low_npv, high_npv, _npv_noise_floor(flows)):
        return None
    try:
        root = brentq(lambda r: _xirr_npv(flows, r), low, high, xtol=1e-14, maxiter=200)
    except (OverflowError, ZeroDivisionError, RuntimeError, ValueError):
        return None
    return root if _is_bracketed_xirr_root(flows, root, scale) else None


def _changes_sign_at(flows: Sequence[tuple[float, float]], rate: float) -> bool:
    """Whether the NPV changes sign across ``rate`` (a true root, not a point where a flat NPV merely comes near zero)."""
    step = 1e-9 * max(1.0, abs(rate))
    try:
        below, above = _xirr_npv(flows, rate - step), _xirr_npv(flows, rate + step)
    except (OverflowError, ZeroDivisionError):
        return False
    return math.isfinite(below) and math.isfinite(above) and _opposite_signs(below, above, _npv_noise_floor(flows))


def _rate_decimal(rate: float) -> Decimal:
    """A solved rate at 6 decimals; a zero is written without a sign.

    A rate equal to zero can come out of the solver a hair below it (about −1e-16), and would print as
    «-0.000000»: the rate is zero, so it carries no sign.
    """
    value = Decimal(str(rate)).quantize(_PREC_PCT, rounding=ROUND_HALF_UP)
    return value.copy_abs() if value.is_zero() else value


# The one starting guess of the MWRR solve, for the single rate and for every point of a series: the root nearest it
# is the one returned, so the same flows always give the same rate (a series point equals the single solve ending there).
_MWRR_GUESS = 0.1
# The rates the bracketing search of :func:`_solve_xirr` covers: a root outside them a cold solve finds only by Newton.
_XIRR_GRID_RATES = (_XIRR_GRID[0] - 1.0, _XIRR_GRID[-1] - 1.0)


def _flow_sign_changes(year_flows: Sequence[tuple[float, float]]) -> int:
    """How many times the sign of the ``(years, amount)`` flows changes in time order, zero amounts aside.

    Descartes' rule of signs, which holds for real exponents too: the NPV, a sum of ``amount × v^years`` with
    ``v = 1 / (1 + r)``, has at most that many roots with ``1 + r > 0``, and as many less an even number. One change:
    exactly one root.
    """
    signs = [amount > 0 for _years, amount in sorted(year_flows) if amount != 0]
    return sum(1 for previous, current in zip(signs, signs[1:], strict=False) if previous != current)


def _flows_by_date(cash_flows: Iterable[CashFlowInput]) -> dict[date, Decimal]:
    """The external flows summed per date, in Decimal, in first-seen order."""
    by_date: dict[date, Decimal] = {}
    for cf in cash_flows:
        by_date[cf.date] = by_date.get(cf.date, Decimal("0")) + cf.amount
    return by_date


def _mwrr_point(flows_by_date: Mapping[date, Decimal], initial_nav: Decimal, final_nav: Decimal, start_date: date, end_date: date) -> MWRRPoint:
    """The one MWRR solve, shared by :func:`calculate_mwrr` and every point of :func:`calculate_mwrr_series`.

    Flows, in years from the start:
      t=0:   -initial_nav  (the investor "buys" the portfolio at the start; a flow of the start date is inside it)
      t=...: the flows strictly between start and end, summed per date (deposit < 0, withdrawal > 0)
      t=T:   +final_nav plus the flows of the end date (the investor "sells" the portfolio at the end)
    """
    return _mwrr_solve(flows_by_date, initial_nav, final_nav, start_date, end_date, None)[0]


def _mwrr_solve(flows_by_date: Mapping[date, Decimal], initial_nav: Decimal, final_nav: Decimal, start_date: date, end_date: date, warm_start: float | None) -> tuple[MWRRPoint, float | None]:
    """:func:`_mwrr_point` and the rate it solved (None without one), from ``warm_start`` where that gives the same rate.

    P1 (N74, «formule veloci»): the cold solve (:func:`_solve_xirr` from :data:`_MWRR_GUESS`) first tries Newton, and
    when that fails it scans the whole grid — on a portfolio a century long, about 550 NPV evaluations a point. A series
    keeps the cold solve's answer exactly and skips only the scan's search: Newton from the previous point's rate says
    where the one true root is (the flows change sign exactly once, :func:`_flow_sign_changes`; the opening value is not
    0.0 as a float, so the NPV never vanishes merely by underflow on the grid; the root lies on the grid,
    :data:`_XIRR_GRID_RATES`, and the NPV changes sign across it, :func:`_changes_sign_at`), and the answer is the one the
    scan gives in that grid interval, by its own Brent call and tests (:func:`_bracketed_xirr_at`). Wherever that
    interval does not give it, the whole scan runs, as today; a solve that cannot take the shortcut at all (the card, a
    series' first point) is :func:`_solve_xirr` itself.
    """
    total_days = (end_date - start_date).days
    if total_days <= 0:
        return MWRRPoint(date=end_date, mwrr=None), None
    year_flows = [(0.0, -float(initial_nav)), (total_days / 365.0, float(final_nav + flows_by_date.get(end_date, Decimal("0"))))]
    year_flows += [((flow_date - start_date).days / 365.0, float(amount)) for flow_date, amount in flows_by_date.items() if 0 < (flow_date - start_date).days < total_days]
    if warm_start is None or year_flows[0][1] == 0.0 or _flow_sign_changes(year_flows) != 1:
        rate = _solve_xirr(year_flows, _MWRR_GUESS)
    else:
        scale = _xirr_scale(year_flows)
        rate = _newton_xirr(year_flows, _MWRR_GUESS, scale)
        if rate is None:
            candidate = _newton_xirr(year_flows, warm_start, scale)
            if candidate is not None and _XIRR_GRID_RATES[0] <= candidate <= _XIRR_GRID_RATES[1] and _changes_sign_at(year_flows, candidate):
                rate = _bracketed_xirr_at(year_flows, candidate, scale)
            if rate is None:
                rate = _bracketed_xirr(year_flows, _MWRR_GUESS, scale)
    if rate is None:
        return MWRRPoint(date=end_date, mwrr=None), None
    try:
        return MWRRPoint(date=end_date, mwrr=_rate_decimal(rate)), rate
    except InvalidOperation:
        return MWRRPoint(date=end_date, mwrr=None), None


def calculate_mwrr(
    cash_flows: list[CashFlowInput],
    initial_nav: Decimal,
    final_nav: Decimal,
    start_date: date,
    end_date: date,
) -> MWRRPoint:
    """Money-Weighted Rate of Return / XIRR between ``start_date`` and ``end_date``.

    Solves NPV = Σ(CF_i / (1+r)^(d_i/365)) = 0 for r with :func:`_solve_xirr`, which returns only a verified root
    (``mwrr`` None when there is none); the flows are built by :func:`_mwrr_point`.

    Note: scipy is CPU-bound (no I/O) — no asyncio.to_thread needed here.
    Callers doing bulk series should wrap in asyncio.to_thread().
    """
    return _mwrr_point(_flows_by_date(cash_flows), initial_nav, final_nav, start_date, end_date)


def calculate_mwrr_series(nav_snapshots: list[NAVSnapshot], cash_flows: list[CashFlowInput]) -> list[MWRRPoint]:
    """Cumulative MWRR at every snapshot after the first, from the first snapshot (its date and NAV).

    Every point is the single solve ending on its snapshot: point ``i`` equals :func:`calculate_mwrr` on the same flows
    from the first snapshot to snapshot ``i``. A point starts from the previous point's rate only where that cannot change
    the answer (:func:`_mwrr_solve`, P1).

    Note: CPU-bound — callers should wrap in asyncio.to_thread() for long series.
    """
    if len(nav_snapshots) < 2:
        return []
    sorted_navs = sorted(nav_snapshots, key=lambda snapshot: snapshot.date)
    flows_by_date = _flows_by_date(cash_flows)
    start = sorted_navs[0]
    points: list[MWRRPoint] = []
    previous_rate: float | None = None
    for snapshot in sorted_navs[1:]:
        point, rate = _mwrr_solve(flows_by_date, start.nav, snapshot.nav, start.date, snapshot.date, previous_rate)
        points.append(point)
        previous_rate = rate if rate is not None else previous_rate
    return points


@dataclass(frozen=True)
class PeriodMWRRPoint:
    """The Dashboard's MWRR at a date; both rates None where the card of the period ending there shows «—»."""

    date: date
    mwrr: Decimal | None  # a year
    cumulative: Decimal | None  # over ``days``
    days: int  # from the period's start, without the days the portfolio stood emptied


@dataclass(frozen=True)
class _MWRRDay:
    """What the MWRR of the period ending on a snapshot is made of (:func:`_mwrr_days`)."""

    end: NAVSnapshot  # the snapshot's date
    solved_on: NAVSnapshot | None  # the snapshot the solve ends on; None where there is no rate
    days: int


def period_mwrr(nav_snapshots: Sequence[NAVSnapshot], cash_flows: Sequence[CashFlowInput], end_date: date, end_nav: Decimal, *, opening_value: Decimal | None = None) -> PeriodMWRRPoint:
    """The MWRR of a period as the Dashboard shows it: from the first snapshot to ``end_date``.

    A rate exists only for a period with snapshots and flows, a positive value at the end, and capital in it: the net
    invested must be positive. It is the capital the solve itself sees — the first snapshot's value (what the investor
    "buys" at the start, a deposit of that day included) plus the flows after it up to ``end_date`` — so a period that
    opens before the portfolio's first day, with its deposit inside the opening value, still has its capital.
    Otherwise the rates are None — the card shows «—», and so does :func:`period_mwrr_series` on that day.

    A portfolio emptied (:func:`emptied_with_a_return`) has a rate too, where its TWRR has one (developer decision of
    24/12/2026, which reverses D-MF5 at exactly 0): the one that balances the money that came in and the money that went
    out, up to the last day money moved: the day it was emptied, or an unknown one just before it. It stands still until the
    TWRR moves again, and the days in between are not counted in ``days``, which the cumulative rate is taken over. From that day on the capital that must be positive is all the
    money that came in, as for the simple ROI (:func:`_money_in_once_closed`).

    ``opening_value``: what the period's money was put to work at, when that is not the first snapshot's value: a period
    that opens from zero counts its first day too, from the price paid
    (``DerivedViewsBuilder.opening_value_from_zero``), as its TWRR does. At zero or less there is no rate: nothing was
    put to work at that price.

    A day whose value is not known has no rate, and a period that starts on such days starts from the first value after them
    (:func:`observations`), whatever ``opening_value`` says.
    """
    snapshots = [snapshot for snapshot in sorted(nav_snapshots, key=lambda snapshot: snapshot.date) if snapshot.date <= end_date]
    before = [snapshot for snapshot in snapshots if snapshot.date < end_date]
    if not before:
        return PeriodMWRRPoint(date=end_date, mwrr=None, cumulative=None, days=0)
    start, days = _mwrr_days([*before, NAVSnapshot(date=end_date, nav=end_nav, is_known=snapshots[-1].is_known)], cash_flows, opening_value)
    last = days[-1]
    rate = None if start is None or last.solved_on is None else calculate_mwrr(list(cash_flows), start.nav, last.solved_on.nav, start.date, last.solved_on.date).mwrr
    return _period_mwrr_point(last, rate)


def _period_mwrr_point(day: _MWRRDay, rate: Decimal | None) -> PeriodMWRRPoint:
    """``rate`` a year on the period ending on ``day``, and over its days."""
    return PeriodMWRRPoint(date=day.end.date, mwrr=rate, cumulative=annualized_to_cumulative(rate, day.days), days=day.days)


def _mwrr_days(snapshots: Sequence[NAVSnapshot], cash_flows: Sequence[CashFlowInput], opening_value: Decimal | None) -> tuple[NAVSnapshot | None, list[_MWRRDay]]:
    """The rule of :func:`period_mwrr`: the snapshot its solves start from, the period's first at ``opening_value`` when the
    caller gives one, and every snapshot after the first, in date order. No start without a known value."""
    observed = observations(snapshots, cash_flows)
    if not observed:
        return None, [_MWRRDay(end=snapshot, solved_on=None, days=0) for snapshot in snapshots[1:]]
    start = observed[0]
    if opening_value is not None and _starts_observed(snapshots):
        start = start._replace(nav=opening_value)
    else:
        opening_value = None
    measurable = bool(cash_flows) and (opening_value is None or opening_value > 0)
    flows = sorted(item for item in _flows_by_date(cash_flows).items() if item[0] > start.date)
    emptied = _stands_emptied(observed, cash_flows)
    closed_capital = _money_in_once_closed(observed, [CashFlowInput(start.date, -start.nav), *(CashFlowInput(*flow) for flow in flows)], emptied)
    readings = {snapshot.date: (snapshot, *reading) for snapshot, *reading in zip(observed[1:], emptied[1:], closed_capital[1:], strict=True)}
    net_invested, next_flow, days, counted_to, at_rest, solved_on = start.nav, 0, 0, start.date, False, start
    result: list[_MWRRDay] = []
    for end in snapshots[1:]:
        if end.date not in readings:
            result.append(_MWRRDay(end=end, solved_on=None, days=days if at_rest else days + max((end.date - counted_to).days, 0)))
            continue
        snapshot, stands_emptied, money_in = readings[end.date]
        deposited = False
        while next_flow < len(flows) and flows[next_flow][0] <= snapshot.date:
            net_invested -= flows[next_flow][1]
            deposited = deposited or flows[next_flow][1] < 0
            next_flow += 1
        if not at_rest:
            # Emptied, nothing was at stake after the last money moved: that very day, or an unknown one before it
            moved = [day for day, amount in flows[:next_flow] if amount and day > counted_to] if stands_emptied else []
            stopped = moved[-1] if moved else snapshot.date
            days += (stopped - counted_to).days
        counted_to = snapshot.date
        # A value that comes back without a deposit (a late dividend) is the return of nothing: the rates wait for the day
        # after, as the TWRR does
        if not at_rest or deposited:
            solved_on = snapshot
        # At rest from the day it is emptied until it is worth something again, a debt in between included
        at_rest = stands_emptied or (at_rest and snapshot.nav <= 0)
        has_rate = measurable and (snapshot.nav > 0 or stands_emptied) and (net_invested if money_in is None else money_in) > 0
        result.append(_MWRRDay(end=snapshot, solved_on=solved_on if has_rate else None, days=days))
    return start, result


def period_mwrr_series(nav_snapshots: Sequence[NAVSnapshot], cash_flows: Sequence[CashFlowInput], *, opening_value: Decimal | None = None) -> list[PeriodMWRRPoint]:
    """The Dashboard's MWRR line: at every snapshot after the first, :func:`period_mwrr` of the period ending there.

    A point is None where the card of that period would be (``opening_value`` too). The last point is the card of the
    whole period. A point starts from the previous point's rate only where that cannot change the answer
    (:func:`_mwrr_solve`, P1); while the portfolio stands emptied it is the previous point's.
    """
    snapshots = sorted(nav_snapshots, key=lambda snapshot: snapshot.date)
    if len(snapshots) < 2 or not cash_flows:
        return []
    flows_by_date = _flows_by_date(cash_flows)
    start, days = _mwrr_days(snapshots, cash_flows, opening_value)
    points: list[PeriodMWRRPoint] = []
    previous_rate: float | None = None
    solved: tuple[NAVSnapshot, Decimal | None] | None = None
    for day in days:
        if start is None or day.solved_on is None:
            points.append(_period_mwrr_point(day, None))
            continue
        if solved is None or solved[0] is not day.solved_on:
            point, rate = _mwrr_solve(flows_by_date, start.nav, day.solved_on.nav, start.date, day.solved_on.date, previous_rate)
            solved = day.solved_on, point.mwrr
            previous_rate = rate if rate is not None else previous_rate
        points.append(_period_mwrr_point(day, solved[1]))
    return points
