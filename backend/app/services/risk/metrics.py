"""Pure mathematical primitives shared by risk analytics."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from itertools import groupby, pairwise

import numpy as np

from backend.app.services.financial_math.returns import float_price_return, positive_annualization_factor, required_recovery_return
from backend.app.services.risk.acquired import best_realization, best_realization_index

ZERO_TOLERANCE = 1e-15
"""Absolute tolerance below which a dispersion statistic counts as exactly zero.

Public because the vectorised rolling helpers in :mod:`backend.app.services.risk.rolling`
must test the *same* threshold on the *same* statistic. A metric is undefined when its
denominator vanishes, and the scalar and vectorised paths have to agree on where that
boundary lies — otherwise one of them emits a number where the other emits ``None``,
and the ``undefined_windows`` warning silently changes meaning.
"""

_MAX_HISTOGRAM_BINS = 200

DRAWDOWN_RECOVERY_NO_DRAWDOWN = "no_drawdown"
DRAWDOWN_RECOVERY_RECOVERED = "recovered"
DRAWDOWN_RECOVERY_OPEN = "open"


@dataclass(frozen=True, slots=True)
class DrawdownSummary:
    max_drawdown: float
    max_duration: int
    wealth_index: tuple[float, ...]
    drawdowns: tuple[float, ...]


@dataclass(frozen=True, slots=True)
class DrawdownEpisodeReport:
    """Deterministic dated current/maximum drawdown episode primitive.

    All magnitudes are decimal ratios (``-0.1`` means a 10% peak-relative
    decline); the presentation layer owns any percentage formatting.

    ``drawdowns`` is the full underwater curve on the wealth grid, so it spans
    ``(baseline_date, *dates)`` and has ``len(returns) + 1`` entries. Its first
    entry is the baseline and is always ``0.0`` by construction, which is why a
    caller rendering a dated series normally drops it.

    ``remaining_to_peak_ratio`` (from the current drawdown) and
    ``maximum_drawdown_trough_to_peak_ratio`` (from the maximum, open or recovered) are the gain that
    takes a value back to its peak, from ``financial_math.returns.required_recovery_return``: ``0.0``
    with nothing to recover, None for a total loss.
    """

    current_drawdown: float
    current_peak_date: date
    current_drawdown_duration_days: int
    maximum_drawdown: float
    maximum_drawdown_peak_date: date | None
    maximum_drawdown_trough_date: date | None
    maximum_drawdown_recovery_status: str
    maximum_drawdown_recovery_date: date | None
    maximum_drawdown_duration_days: int
    maximum_drawdown_recovered_ratio: float | None
    maximum_drawdown_trough_to_peak_ratio: float | None
    remaining_to_peak_ratio: float | None
    available_start: date
    available_end: date
    n_observations: int
    drawdowns: tuple[float, ...]


@dataclass(frozen=True, slots=True)
class ContributionSummary:
    portfolio_volatility: float
    marginal: tuple[float, ...]
    component: tuple[float, ...]
    percentage: tuple[float, ...]


@dataclass(frozen=True, slots=True)
class ComparisonSummary:
    active_return: float
    tracking_error: float
    information_ratio: float | None
    correlation: float | None
    beta: float | None
    primary_cumulative: tuple[float, ...]
    comparison_cumulative: tuple[float, ...]
    primary_drawdowns: tuple[float, ...]
    comparison_drawdowns: tuple[float, ...]


@dataclass(frozen=True, slots=True)
class HistoricalTailRisk:
    value_at_risk: float
    conditional_value_at_risk: float
    horizon_returns: tuple[float, ...]


@dataclass(frozen=True, slots=True)
class HorizonWindow:
    """The worst (or the best) compounded stretch a series actually went through, over one horizon.

    ``start_index`` and ``end_index`` are positions in the **return** series, both inclusive:
    the first and the last return the window compounds (``end_index - start_index + 1`` is the
    horizon in observations). A caller holding the dates of the returns reads the dates there.
    """

    compounded_return: float
    start_index: int
    end_index: int


@dataclass(frozen=True, slots=True)
class ReturnHistogram:
    """Uniform-width histogram of a signed return series with one edge pinned.

    ``edges`` has one more entry than ``counts`` and is strictly ascending, so bin
    ``i`` spans ``[edges[i], edges[i + 1])`` — the last bin also includes its upper
    edge. ``pinned_edge`` is guaranteed to appear in ``edges`` exactly, which is what
    lets a renderer shade the tail as a whole number of bars.
    """

    edges: tuple[float, ...]
    counts: tuple[int, ...]
    pinned_edge: float
    # RN-14: the edge the green tail starts on — the gain threshold itself when the grid pins it too, otherwise the
    # first edge at or past it; None when no threshold was asked.
    gain_edge: float | None = None


def _finite_values(
    values: Sequence[float],
    *,
    name: str = "values",
) -> tuple[float, ...]:
    normalized = tuple(float(value) for value in values)
    if any(not math.isfinite(value) for value in normalized):
        raise ValueError(f"{name} must be finite")
    return normalized


def compounded_return(returns: Sequence[float]) -> float:
    """Compound simple returns into one holding-period return."""
    wealth = 1.0
    for value in _finite_values(returns, name="simple returns"):
        if value < -1.0:
            raise ValueError("simple returns must be finite and greater than or equal to -1")
        wealth *= 1.0 + value
    return wealth - 1.0


YEAR_EDGE_DAYS = 7
"""The calendar days at each end of a year within which its first and last points still make it whole."""


@dataclass(frozen=True, slots=True)
class ReturnSpan:
    """Simple returns that follow one another without a break: one per date, each running from the date before it, the first
    from ``baseline``."""

    baseline: date
    dates: tuple[date, ...]
    returns: tuple[float, ...]


@dataclass(frozen=True, slots=True)
class CalendarYearReturn:
    """One calendar year of a return series.

    ``start`` is the date the year's first return runs from (the last observation before it,
    or the baseline of its span), ``end`` the year's last observation. ``complete`` says the year is
    measured from its first day to its last (CF-6c2), allowing for the market's closed days:
    ``start`` falls in the last week of December before it or in the first of January, and
    ``end`` falls in the last week of December of a year that is over, followed by a later
    observation or closed by a window that reaches 31 December. A break inside the year does
    not count: only its two ends do.
    """

    year: int
    start: date
    end: date
    period_return: float
    complete: bool


def calendar_year_returns(spans: Sequence[ReturnSpan], *, window_end: date) -> list[CalendarYearReturn]:
    """Compound a series' simple returns year by year (CF-6c, the yearly bars of risk level 3).

    A series that stops and starts again has one span per stretch, in order: a year after a break
    runs from the baseline of its own span, not from the last date before the break. A return is
    counted in the year of its date, so one spanning New Year (29 December → 3 January) belongs to
    the year it ends in. Compounded, the yearly returns give back the return over all the spans. A
    return of −1 makes its year −1, and the next year is measured from its own first return.
    """
    pieces: dict[int, list[tuple[date, date, tuple[float, ...]]]] = {}
    previous_end: date | None = None
    for span in spans:
        if len(span.returns) != len(span.dates):
            raise ValueError("every series needs one return per date")
        if any(later <= earlier for earlier, later in pairwise([span.baseline, *span.dates])):
            raise ValueError("dates must be strictly increasing and after the baseline")
        if previous_end is not None and span.baseline < previous_end:
            raise ValueError("spans must follow one another")
        previous_end = span.dates[-1] if span.dates else span.baseline
        starts = [span.baseline, *span.dates]
        first = 0
        for year, days in groupby(span.dates, key=lambda day: day.year):
            last = first + len(list(days))
            pieces.setdefault(year, []).append((starts[first], span.dates[last - 1], span.returns[first:last]))
            first = last
    years: list[CalendarYearReturn] = []
    last_year = max(pieces, default=0)
    for year, parts in pieces.items():
        start, end = parts[0][0], parts[-1][1]
        # The first trading day after New Year, and the last before it, may be days away from 1 January
        # and 31 December: a week of slack at each end. A year still in course stays partial.
        # A series silent for longer has a bar that also holds what it did before the year: not whole either.
        whole_start = date(year - 1, 12, 31 - YEAR_EDGE_DAYS) < start <= date(year, 1, YEAR_EDGE_DAYS)
        over = year < last_year or window_end >= date(year, 12, 31)
        whole_end = end > date(year, 12, 31 - YEAR_EDGE_DAYS) and over
        years.append(CalendarYearReturn(year=year, start=start, end=end, period_return=compounded_return([value for _start, _end, returns in parts for value in returns]), complete=whole_start and whole_end))
    return years


def sample_variance(values: Sequence[float]) -> float:
    """Return unbiased sample variance (ddof=1)."""
    values = _finite_values(values)
    if len(values) < 2:
        raise ValueError("sample variance requires at least two observations")
    mean = math.fsum(values) / len(values)
    return math.fsum((value - mean) ** 2 for value in values) / (len(values) - 1)


def sample_standard_deviation(values: Sequence[float]) -> float:
    """Return unbiased sample standard deviation (ddof=1)."""
    return math.sqrt(sample_variance(values))


def sample_covariance(left: Sequence[float], right: Sequence[float]) -> float:
    """Return unbiased sample covariance (ddof=1)."""
    left = _finite_values(left, name="left values")
    right = _finite_values(right, name="right values")
    if len(left) != len(right):
        raise ValueError("covariance inputs must have the same length")
    if len(left) < 2:
        raise ValueError("sample covariance requires at least two observations")
    left_mean = math.fsum(left) / len(left)
    right_mean = math.fsum(right) / len(right)
    return math.fsum((left_value - left_mean) * (right_value - right_mean) for left_value, right_value in zip(left, right, strict=True)) / (len(left) - 1)


def annualized_volatility(
    returns: Sequence[float],
    annualization_factor: float,
) -> float:
    """Annualize sample volatility with the observed factor."""
    return sample_standard_deviation(returns) * math.sqrt(positive_annualization_factor(annualization_factor))


def annualized_expected_return(
    returns: Sequence[float],
    annualization_factor: float,
) -> float:
    """Annualize the **mean** period return, not the compounded one.

    ⚠️ ARITHMETIC ON PURPOSE, AND IT IS NOT INTERCHANGEABLE WITH THE GEOMETRIC ONE.
    This is the expected-return convention the rest of the risk stack already speaks:
    ``riskfolio_worker`` scales the optimizer's expected return the same way
    (``expected_period_return * annualization_factor``), and
    :func:`annualized_sharpe` divides an arithmetic ``excess_mean`` by volatility.

    The reason it matters beyond consistency is an identity, and an identity does not
    depend on any dataset. Pair this with :func:`annualized_volatility` on the same
    series and, at a zero risk-free rate::

        (mean * f) / (stdev * sqrt(f)) == (mean / stdev) * sqrt(f) == Sharpe

    So a line drawn from the risk-free intercept through ``(volatility, expected
    return)`` has **exactly** the Sharpe ratio as its slope — which is what makes
    "above the line" mean "better paid for the risk taken". Substituting a geometric
    annualization keeps the point and tilts the line: the chart stays plausible and
    stops being true, which is the failure mode nobody sees.

    The two also differ in level, by the volatility drag, and the gap widens with
    volatility — on a very volatile holding it is large enough to change the sign of a
    reader's conclusion. Neither is wrong; they answer different questions. But it does
    mean this value must never be labelled "what it returned".
    """
    values = _finite_values(returns, name="returns")
    if not values:
        raise ValueError("expected return requires at least one observation")
    return math.fsum(values) / len(values) * positive_annualization_factor(annualization_factor)


def _observation_count(n_observations: int) -> int:
    if n_observations < 1:
        raise ValueError("a standard error requires at least one observation")
    return n_observations


def volatility_standard_error(annual_volatility: float, n_observations: int) -> float:
    """How uncertain a volatility measured on ``n`` observations is: ``volatility / sqrt(2n)``, one standard error.

    Exact for independent, normal returns; a market's fat tails make it a little optimistic.
    """
    return annual_volatility / math.sqrt(2 * _observation_count(n_observations))


def expected_return_standard_error(annual_volatility: float, n_observations: int, annualization_factor: float) -> float:
    """How uncertain :func:`annualized_expected_return` is: ``volatility / sqrt(years)``, with ``n / factor`` years observed.

    It depends on how long the window is, never on how often it was observed: a short window says little about a mean.
    """
    return annual_volatility / math.sqrt(_observation_count(n_observations) / positive_annualization_factor(annualization_factor))


def daily_risk_free_rate(annual_rate: float, periods_per_year: float) -> float:
    """Convert an effective annual risk-free rate into an effective per-observation rate.

    ``periods_per_year`` must be the same annualization factor the caller uses to scale
    volatility. The numerator and the denominator of a Sharpe or Sortino ratio have to
    speak of the same period: charging a calendar-day rate against a series annualized
    over trading days understates the charge by about 28%, which flatters every ratio
    computed with a non-zero rate and leaves the rate-free case untouched.

    The parameter is deliberately required. A default would let a caller silently
    reintroduce the mismatch this signature exists to make unrepresentable.
    """
    if not math.isfinite(annual_rate) or annual_rate <= -1.0:
        raise ValueError("annual risk-free rate must be finite and greater than -1")
    return math.expm1(math.log1p(annual_rate) / positive_annualization_factor(periods_per_year))


def capital_market_line_slope(expected_annual_return: float | None, volatility: float | None, annual_risk_free_rate: float) -> float | None:
    """The slope of the line from ``(0, rf)`` through a risk/return point: ``(expected return − rf) / volatility``.

    The Capital Market Line of the risk/return plot, anchored on one point (the benchmark, else the portfolio). Its
    intercept is the annual rate itself, so this is not :func:`annualized_sharpe`, which charges the rate per
    observation and crosses the return axis at ``f × expm1(log1p(rf) / f)``. None without both coordinates, and at a
    volatility ≤ 0: a point without risk has no line through it.
    """
    if expected_annual_return is None or volatility is None or not volatility > 0:
        return None
    return (expected_annual_return - annual_risk_free_rate) / volatility


def annualized_sharpe(
    returns: Sequence[float],
    annualization_factor: float,
    *,
    annual_risk_free_rate: float = 0.0,
) -> float | None:
    """Return annualized Sharpe, or None when sample volatility is zero."""
    annualization_factor = positive_annualization_factor(annualization_factor)
    volatility = sample_standard_deviation(returns)
    if math.isclose(volatility, 0.0, rel_tol=0.0, abs_tol=ZERO_TOLERANCE):
        return None
    period_risk_free_rate = daily_risk_free_rate(annual_risk_free_rate, annualization_factor)
    excess_mean = math.fsum(value - period_risk_free_rate for value in returns) / len(returns)
    return excess_mean / volatility * math.sqrt(annualization_factor)


def _period_downside_deviation(values: Sequence[float], target_daily: float) -> float:
    """RMS shortfall below the per-observation target, over ``T`` (a population figure, not ``T - 1``)."""
    downside_variance = math.fsum(min(value - target_daily, 0.0) ** 2 for value in values) / len(values)
    return math.sqrt(downside_variance)


def _no_downside(period_downside_deviation: float) -> bool:
    """No observation below the target: the one condition that leaves the Sortino and the Omega undefined."""
    return math.isclose(period_downside_deviation, 0.0, rel_tol=0.0, abs_tol=ZERO_TOLERANCE)


def _sortino_inputs(returns: Sequence[float], annualization_factor: float, annual_target_return: float, *, measure: str) -> tuple[tuple[float, ...], float, float]:
    values = _finite_values(returns, name="returns")
    if len(values) < 2:
        raise ValueError(f"{measure} requires at least two observations")
    annualization_factor = positive_annualization_factor(annualization_factor)
    return values, annualization_factor, daily_risk_free_rate(annual_target_return, annualization_factor)


def annualized_downside_deviation(
    returns: Sequence[float],
    annualization_factor: float,
    *,
    annual_target_return: float = 0.0,
) -> float:
    """The semi-deviation: the volatility of the days below the Sortino's target, annualized (RN-14, Q23).

    It is the Sortino's own denominator, exposed — «it swings 13.9 %, but only 9.8 % downwards» — in the unit of the
    volatility. ⚠️ Over ``T``, not ``T - 1``, and around the target, not around the sample mean: riskfolio's
    ``SemiDeviation`` answers another question, and its ``LPM(p=2)`` divides by ``T - 1`` (the oracle rescales it).
    """
    values, annualization_factor, target_daily = _sortino_inputs(returns, annualization_factor, annual_target_return, measure="downside deviation")
    return _period_downside_deviation(values, target_daily) * math.sqrt(annualization_factor)


def annualized_sortino(
    returns: Sequence[float],
    annualization_factor: float,
    *,
    annual_target_return: float = 0.0,
) -> float | None:
    """Return annualized Sortino using downside deviation versus an explicit MAR."""
    values, annualization_factor, target_daily = _sortino_inputs(returns, annualization_factor, annual_target_return, measure="Sortino")
    downside_deviation = _period_downside_deviation(values, target_daily)
    if _no_downside(downside_deviation):
        return None
    excess_mean = math.fsum(value - target_daily for value in values) / len(values)
    return excess_mean / downside_deviation * math.sqrt(annualization_factor)


def omega_ratio(
    returns: Sequence[float],
    annualization_factor: float,
    *,
    annual_target_return: float = 0.0,
) -> float | None:
    """Gains against losses: ``Σ max(r − MAR, 0) ÷ Σ max(MAR − r, 0)``, the MAR being the Sortino's target (RN-14).

    «For every euro lost on the bad days, 1.25 gained on the good ones.» Undefined — None — with no observation below
    the target, which is exactly when the Sortino is undefined: one test for both (``_no_downside``), so the product
    never prints a missing Sortino beside a huge Omega. riskfolio's ``LPM(p=1)`` is the oracle.
    """
    values, _, target_daily = _sortino_inputs(returns, annualization_factor, annual_target_return, measure="Omega")
    if _no_downside(_period_downside_deviation(values, target_daily)):
        return None
    gains = math.fsum(max(value - target_daily, 0.0) for value in values)
    losses = math.fsum(max(target_daily - value, 0.0) for value in values)
    return gains / losses


def positive_observation_share(returns: Sequence[float]) -> float:
    """The share of observations with a gain: «up 54 days in 100». A day at exactly zero is not a positive day."""
    values = _finite_values(returns, name="returns")
    if not values:
        raise ValueError("positive share requires at least one observation")
    return sum(1 for value in values if value > 0) / len(values)


def mean_positive_return(returns: Sequence[float]) -> float | None:
    """The average up day: the mean of the returns above zero; None without one."""
    gains = [value for value in _finite_values(returns, name="returns") if value > 0]
    return math.fsum(gains) / len(gains) if gains else None


def mean_negative_return(returns: Sequence[float]) -> float | None:
    """The average down day: the mean of the returns below zero; None without one."""
    losses = [value for value in _finite_values(returns, name="returns") if value < 0]
    return math.fsum(losses) / len(losses) if losses else None


@dataclass(frozen=True, slots=True)
class ObservationRun:
    """A run of consecutive observations: positions in the return series, both inclusive."""

    length: int
    start_index: int
    end_index: int


def longest_positive_run(returns: Sequence[float]) -> ObservationRun | None:
    """The longest streak of consecutive observations with a gain (a flat day breaks it); the earliest of equal runs.

    None without a positive observation.
    """
    best: ObservationRun | None = None
    start: int | None = None
    values = _finite_values(returns, name="returns")
    for index, value in enumerate((*values, 0.0)):
        if value > 0:
            if start is None:
                start = index
            continue
        if start is not None:
            length = index - start
            if best is None or length > best.length:
                best = ObservationRun(length=length, start_index=start, end_index=index - 1)
            start = None
    return best


NORMAL_PEARSON_KURTOSIS = 3.0


def extreme_day_ratio(returns: Sequence[float]) -> float | None:
    """«Extreme days»: the sample's Pearson kurtosis over the bell curve's 3 — «2.4 times as frequent» (RN-14).

    Population moments, ``m4 / m2²`` (SciPy ``kurtosis(fisher=False)``, its default biased form) — not riskfolio's
    ``Kurtosis``, which is a fourth root moment with the units of a squared return. None when the series does not
    move, by the same test that leaves the Sharpe undefined.
    """
    values = _finite_values(returns, name="returns")
    if len(values) < 2 or math.isclose(sample_standard_deviation(values), 0.0, rel_tol=0.0, abs_tol=ZERO_TOLERANCE):
        return None
    mean = math.fsum(values) / len(values)
    second = math.fsum((value - mean) ** 2 for value in values) / len(values)
    fourth = math.fsum((value - mean) ** 4 for value in values) / len(values)
    return fourth / (second * second) / NORMAL_PEARSON_KURTOSIS


@dataclass(frozen=True, slots=True)
class ReturnShape:
    """The shape of the days of one series: the positive twins and the measures of «How does it move?» (RN-14).

    One bundle so that every analytic that publishes them — a single series or a set of assets — reads the same
    functions. ``best_realization`` is None without a gaining observation (and its index with it), as the worst day
    is without a losing one.
    """

    best_realization: float | None
    best_realization_index: int | None
    positive_observation_share: float
    mean_positive_return: float | None
    mean_negative_return: float | None
    longest_positive_run: ObservationRun | None
    omega_ratio: float | None
    downside_deviation: float
    extreme_day_ratio: float | None


def return_shape(
    returns: Sequence[float],
    annualization_factor: float,
    *,
    annual_target_return: float = 0.0,
) -> ReturnShape:
    """Every measure of :class:`ReturnShape` for one return series, the Sortino's target shared by all of them."""
    best = best_realization(returns)
    gained = best > 0
    return ReturnShape(
        best_realization=best if gained else None,
        best_realization_index=best_realization_index(returns) if gained else None,
        positive_observation_share=positive_observation_share(returns),
        mean_positive_return=mean_positive_return(returns),
        mean_negative_return=mean_negative_return(returns),
        longest_positive_run=longest_positive_run(returns),
        omega_ratio=omega_ratio(returns, annualization_factor, annual_target_return=annual_target_return),
        downside_deviation=annualized_downside_deviation(returns, annualization_factor, annual_target_return=annual_target_return),
        extreme_day_ratio=extreme_day_ratio(returns),
    )


def beta(
    primary_returns: Sequence[float],
    comparison_returns: Sequence[float],
) -> float | None:
    """Return sample beta, or None when comparison variance is zero."""
    comparison_variance = sample_variance(comparison_returns)
    if math.isclose(comparison_variance, 0.0, rel_tol=0.0, abs_tol=ZERO_TOLERANCE):
        return None
    return sample_covariance(primary_returns, comparison_returns) / comparison_variance


def underwater_drawdown(values: Sequence[float]) -> list[float]:
    """Return the running peak-relative drawdown series."""
    if not values:
        return []
    if any(not math.isfinite(value) or value <= 0 for value in values):
        raise ValueError("drawdown values must be finite and positive")

    peak = values[0]
    result: list[float] = []
    for value in values:
        peak = max(peak, value)
        result.append(float_price_return(peak, value))
    return result


def wealth_index(returns: Sequence[float]) -> list[float]:
    """Return a unit wealth index including the pre-return baseline."""
    array = np.asarray(_finite_values(returns, name="returns"), dtype=float)
    if np.any(array < -1.0):
        raise ValueError("simple returns must be greater than or equal to -1")
    return [1.0, *np.cumprod(1.0 + array).tolist()]


@dataclass(frozen=True, slots=True)
class LargestRally:
    """The largest rise from a low to a later high: the twin of the maximum drawdown (RN-14).

    ``trough_index`` and ``peak_index`` are positions in the **wealth index**, baseline included (index 0 is the value
    before the first return). No rise is no rally: a gain of ``0.0`` with no positions, as ``no_drawdown``.
    """

    gain: float
    trough_index: int | None
    peak_index: int | None


def largest_rally(wealth: Sequence[float]) -> LargestRally:
    """The largest ``value / lowest value before it − 1`` on a wealth index; the earliest of equal rallies.

    A value of zero (a total loss) cannot be a trough: nothing climbs from it, and the division is undefined.
    """
    values = _finite_values(wealth, name="wealth")
    if any(value < 0 for value in values):
        raise ValueError("wealth values must be non-negative")
    best = LargestRally(gain=0.0, trough_index=None, peak_index=None)
    low_index: int | None = None
    for index, value in enumerate(values):
        if value <= 0:
            continue
        if low_index is None or value < values[low_index]:
            low_index = index
            continue
        gain = float_price_return(values[low_index], value)
        if gain > best.gain:
            best = LargestRally(gain=gain, trough_index=low_index, peak_index=index)
    return best


def summarize_drawdown(
    returns: Sequence[float],
    *,
    elapsed_units: Sequence[int] | None = None,
) -> DrawdownSummary:
    """Return negative max drawdown and longest time below a prior peak."""
    wealth = wealth_index(returns)
    if elapsed_units is None:
        elapsed = tuple(range(len(wealth)))
    else:
        elapsed = tuple(elapsed_units)
        if len(elapsed) != len(wealth):
            raise ValueError("elapsed_units must include the wealth baseline")
        if elapsed != tuple(sorted(elapsed)) or len(elapsed) != len(set(elapsed)):
            raise ValueError("elapsed_units must be unique and ascending")

    drawdowns = tuple(underwater_drawdown(wealth))
    max_drawdown = min(drawdowns, default=0.0)
    peak_wealth = wealth[0]
    peak_index = 0
    underwater_peak_index: int | None = None
    longest_duration = 0
    for index, value in enumerate(wealth[1:], start=1):
        if value >= peak_wealth:
            if underwater_peak_index is not None:
                longest_duration = max(longest_duration, elapsed[index] - elapsed[underwater_peak_index])
                underwater_peak_index = None
            peak_wealth = value
            peak_index = index
            continue
        if underwater_peak_index is None:
            underwater_peak_index = peak_index
        longest_duration = max(longest_duration, elapsed[index] - elapsed[underwater_peak_index])
    return DrawdownSummary(
        max_drawdown=max_drawdown,
        max_duration=longest_duration,
        wealth_index=tuple(wealth),
        drawdowns=drawdowns,
    )


def drawdown_episodes(  # noqa: C901 — TODO(P2-refactor): episode state machine with recovery branching
    returns: Sequence[float],
    *,
    dates: Sequence[date],
    baseline_date: date,
) -> DrawdownEpisodeReport:
    """Return dated current and maximum peak-relative drawdown episodes.

    ``dates`` are the observation dates aligned with ``returns``; ``baseline_date``
    is the pre-return valuation date. The wealth grid therefore spans
    ``(baseline_date, *dates)`` and is reused via :func:`wealth_index` /
    :func:`underwater_drawdown` so no raw NAV is recomputed here.
    """
    normalized = _finite_values(returns, name="returns")
    if not normalized:
        raise ValueError("drawdown episodes require at least one return")
    observation_dates = tuple(dates)
    if len(observation_dates) != len(normalized):
        raise ValueError("dates must align with returns")
    grid_dates = (baseline_date, *observation_dates)
    if any(later <= earlier for earlier, later in zip(grid_dates[:-1], grid_dates[1:], strict=True)):
        raise ValueError("observation dates must be strictly increasing after the baseline")

    wealth = wealth_index(normalized)
    underwater = underwater_drawdown(wealth)
    last = len(wealth) - 1

    running_peak = wealth[0]
    peak_index = 0
    open_peak_index: int | None = None
    open_trough_index = 0
    open_trough_wealth = wealth[0]
    episodes: list[tuple[int, int, int | None]] = []
    for index in range(1, len(wealth)):
        value = wealth[index]
        if value >= running_peak:
            if open_peak_index is not None:
                episodes.append((open_peak_index, open_trough_index, index))
                open_peak_index = None
            running_peak = value
            peak_index = index
            continue
        if open_peak_index is None:
            open_peak_index = peak_index
            open_trough_index = index
            open_trough_wealth = value
        elif value < open_trough_wealth:
            open_trough_index = index
            open_trough_wealth = value
    if open_peak_index is not None:
        episodes.append((open_peak_index, open_trough_index, None))

    current_drawdown = min(0.0, underwater[last])
    current_underwater = current_drawdown < -ZERO_TOLERANCE
    current_peak_date = grid_dates[peak_index]
    current_drawdown_duration_days = (grid_dates[last] - grid_dates[peak_index]).days if current_underwater else 0
    remaining_to_peak_ratio = required_recovery_return(current_drawdown) if current_underwater else 0.0

    best: tuple[int, int, int | None] | None = None
    best_depth = 0.0
    for episode in episodes:
        depth = underwater[episode[1]]
        if depth < -ZERO_TOLERANCE and depth < best_depth:
            best = episode
            best_depth = depth

    if best is None:
        return DrawdownEpisodeReport(
            current_drawdown=current_drawdown,
            current_peak_date=current_peak_date,
            current_drawdown_duration_days=current_drawdown_duration_days,
            maximum_drawdown=0.0,
            maximum_drawdown_peak_date=None,
            maximum_drawdown_trough_date=None,
            maximum_drawdown_recovery_status=DRAWDOWN_RECOVERY_NO_DRAWDOWN,
            maximum_drawdown_recovery_date=None,
            maximum_drawdown_duration_days=0,
            maximum_drawdown_recovered_ratio=None,
            maximum_drawdown_trough_to_peak_ratio=0.0,
            remaining_to_peak_ratio=remaining_to_peak_ratio,
            available_start=observation_dates[0],
            available_end=observation_dates[-1],
            n_observations=len(normalized),
            drawdowns=tuple(underwater),
        )

    max_peak_index, max_trough_index, max_recovery_index = best
    maximum_drawdown = min(0.0, underwater[max_trough_index])
    peak_wealth = wealth[max_peak_index]
    trough_wealth = wealth[max_trough_index]
    recovered = max_recovery_index is not None
    reference_index = max_recovery_index if recovered else last
    denominator = peak_wealth - trough_wealth
    if denominator > ZERO_TOLERANCE:
        recovered_ratio = (wealth[reference_index] - trough_wealth) / denominator
        recovered_ratio = max(0.0, min(1.0, recovered_ratio))
    else:
        recovered_ratio = 1.0
    if recovered:
        recovery_status = DRAWDOWN_RECOVERY_RECOVERED
        recovery_date = grid_dates[max_recovery_index]
        maximum_duration_days = (grid_dates[max_recovery_index] - grid_dates[max_peak_index]).days
    else:
        recovery_status = DRAWDOWN_RECOVERY_OPEN
        recovery_date = None
        maximum_duration_days = (grid_dates[last] - grid_dates[max_peak_index]).days

    return DrawdownEpisodeReport(
        current_drawdown=current_drawdown,
        current_peak_date=current_peak_date,
        current_drawdown_duration_days=current_drawdown_duration_days,
        maximum_drawdown=maximum_drawdown,
        maximum_drawdown_peak_date=grid_dates[max_peak_index],
        maximum_drawdown_trough_date=grid_dates[max_trough_index],
        maximum_drawdown_recovery_status=recovery_status,
        maximum_drawdown_recovery_date=recovery_date,
        maximum_drawdown_duration_days=maximum_duration_days,
        maximum_drawdown_recovered_ratio=recovered_ratio,
        maximum_drawdown_trough_to_peak_ratio=required_recovery_return(maximum_drawdown),
        remaining_to_peak_ratio=remaining_to_peak_ratio,
        available_start=observation_dates[0],
        available_end=observation_dates[-1],
        n_observations=len(normalized),
        drawdowns=tuple(underwater),
    )


def period_returns_from_cumulative(cumulative_returns: Sequence[float]) -> list[float]:
    """Recover period returns from an exact cumulative return series."""
    cumulative = _finite_values(cumulative_returns, name="cumulative returns")
    if len(cumulative) < 2:
        return []
    if any(value <= -1.0 for value in cumulative):
        raise ValueError("cumulative returns must be greater than -1")
    return [float_price_return(1.0 + previous, 1.0 + current) for previous, current in zip(cumulative[:-1], cumulative[1:], strict=True)]


def pearson_correlation(
    left: Sequence[float],
    right: Sequence[float],
) -> float | None:
    """Return Pearson correlation, or None when either sample is flat."""
    left_std = sample_standard_deviation(left)
    right_std = sample_standard_deviation(right)
    if math.isclose(left_std, 0.0, rel_tol=0.0, abs_tol=ZERO_TOLERANCE) or math.isclose(right_std, 0.0, rel_tol=0.0, abs_tol=ZERO_TOLERANCE):
        return None
    value = sample_covariance(left, right) / (left_std * right_std)
    return max(-1.0, min(1.0, value))


def pairwise_correlation(
    left: Sequence[float | None],
    right: Sequence[float | None],
    *,
    expected_observations: int | None = None,
) -> tuple[float | None, int, float]:
    """Return correlation, common observations, and common-sample coverage."""
    if len(left) != len(right):
        raise ValueError("correlation inputs must have the same length")
    pairs = [(float(a), float(b)) for a, b in zip(left, right, strict=True) if a is not None and b is not None]
    if any(not math.isfinite(a) or not math.isfinite(b) for a, b in pairs):
        raise ValueError("correlation inputs must be finite")
    denominator = expected_observations if expected_observations is not None else len(left)
    if denominator < 0:
        raise ValueError("expected_observations cannot be negative")
    observations = len(pairs)
    coverage = observations / denominator if denominator else 0.0
    if observations < 2:
        return None, observations, coverage
    return pearson_correlation([a for a, _ in pairs], [b for _, b in pairs]), observations, coverage


def covariance_matrix(series: Sequence[Sequence[float]]) -> list[list[float]]:
    """Return one sample covariance matrix over a common observation calendar."""
    rows = [tuple(_finite_values(values, name="return series")) for values in series]
    if not rows:
        return []
    observations = len(rows[0])
    if observations < 2:
        raise ValueError("covariance matrix requires at least two observations")
    if any(len(row) != observations for row in rows):
        raise ValueError("all return series must share one common calendar")
    matrix = np.cov(np.asarray(rows, dtype="float64"), ddof=1)
    return np.atleast_2d(matrix).tolist()


def correlation_matrix(series: Sequence[Sequence[float]]) -> list[list[float | None]]:
    """Return one Pearson matrix over the same common observation calendar."""
    rows = [tuple(_finite_values(values, name="return series")) for values in series]
    if not rows:
        return []
    observations = len(rows[0])
    if observations < 2:
        raise ValueError("correlation matrix requires at least two observations")
    if any(len(row) != observations for row in rows):
        raise ValueError("all return series must share one common calendar")
    return _vectorised_pearson_matrix(np.asarray(rows, dtype="float64"))


def _vectorised_pearson_matrix(sample: np.ndarray) -> list[list[float | None]]:
    """Pearson matrix from one dense ``(assets, observations)`` block.

    The undefined test is made on the DENOMINATOR — the per-asset sample standard
    deviations against :data:`ZERO_TOLERANCE` — and never by reading ``nan`` back out of
    ``np.corrcoef``. The distinction is not academic. On an exactly flat series the two
    readings happen to agree, because ``0/0`` is ``nan``; on a series whose dispersion is
    merely NEGLIGIBLE, around ``1e-17``, ``np.corrcoef`` divides two denormal quantities
    and returns a finite, entirely plausible, entirely meaningless number — measured at
    ``-0.0201`` on one probe — where the scalar path returns ``None``. A ``nan`` reading
    would publish that number as a correlation.

    A flat asset does not contaminate its neighbours: ``corrcoef`` normalises each pair by
    its own two variances, so the ``nan`` stays confined to that asset's row and column.
    Verified: introducing a flat asset moved every other cell by exactly ``0.0``.
    """
    stds = sample.std(axis=1, ddof=1)
    flat = np.abs(stds) <= ZERO_TOLERANCE
    with np.errstate(invalid="ignore", divide="ignore"):
        correlations = np.clip(np.atleast_2d(np.corrcoef(sample)), -1.0, 1.0)
    return [[None if flat[row] or flat[column] else float(correlations[row, column]) for column in range(sample.shape[0])] for row in range(sample.shape[0])]


def pairwise_correlation_matrix(
    series: Sequence[Sequence[float]],
    *,
    expected_observations: int,
) -> tuple[list[list[float | None]], int, float]:
    """Return the full Pearson matrix plus the observation count and coverage it shares.

    The vectorised counterpart of an ``N x N`` loop over :func:`pairwise_correlation`, for
    the case where every series is already dense on one common calendar. That case is not
    an optimistic assumption: ``PreparedAssetSeriesSet`` enforces it, rejecting any set
    whose members disagree with "every asset series must use the same joint calendar and
    target currency".

    Because the block is dense and rectangular, every pair sees the same observations and
    therefore the same coverage, so both are returned ONCE rather than per cell — the
    uniformity is arithmetic here, not a guess. Ragged or sparse input is refused rather
    than quietly averaged over a different calendar per pair; use
    :func:`pairwise_correlation` for that.
    """
    if expected_observations < 0:
        raise ValueError("expected_observations cannot be negative")
    rows = [tuple(_finite_values(values, name="return series")) for values in series]
    if not rows:
        return [], 0, 0.0
    observations = len(rows[0])
    if any(len(row) != observations for row in rows):
        raise ValueError("all return series must share one common calendar")
    coverage = observations / expected_observations if expected_observations else 0.0
    if observations < 2:
        return [[None] * len(rows) for _ in rows], observations, coverage
    return _vectorised_pearson_matrix(np.asarray(rows, dtype="float64")), observations, coverage


def risk_contributions_from_covariance(
    covariance: Sequence[Sequence[float]],
    weights: Sequence[float],
    *,
    annualization_factor: float = 1.0,
) -> ContributionSummary:
    """Return MCTR, CCTR, and PCTR from one common covariance matrix."""
    annualization_factor = positive_annualization_factor(annualization_factor)
    normalized_weights = _finite_values(weights, name="weights")
    size = len(normalized_weights)
    matrix = [tuple(_finite_values(row, name="covariance row")) for row in covariance]
    if len(matrix) != size or any(len(row) != size for row in matrix):
        raise ValueError("covariance matrix dimensions must match weights")
    if any(weight < 0 for weight in normalized_weights):
        raise ValueError("negative weights are outside the first-wave contract")
    if any(not math.isclose(matrix[i][j], matrix[j][i], rel_tol=1e-12, abs_tol=1e-15) for i in range(size) for j in range(size)):
        raise ValueError("covariance matrix must be symmetric")

    annual_matrix = [[value * annualization_factor for value in row] for row in matrix]
    sigma_weights = [math.fsum(annual_matrix[i][j] * normalized_weights[j] for j in range(size)) for i in range(size)]
    variance = math.fsum(normalized_weights[i] * sigma_weights[i] for i in range(size))
    if variance < -ZERO_TOLERANCE:
        raise ValueError("covariance matrix produced negative portfolio variance")
    portfolio_volatility = math.sqrt(max(variance, 0.0))
    if math.isclose(portfolio_volatility, 0.0, rel_tol=0.0, abs_tol=ZERO_TOLERANCE):
        zeros = tuple(0.0 for _ in range(size))
        return ContributionSummary(
            portfolio_volatility=0.0,
            marginal=zeros,
            component=zeros,
            percentage=zeros,
        )
    marginal = tuple(value / portfolio_volatility for value in sigma_weights)
    component = tuple(weight * value for weight, value in zip(normalized_weights, marginal, strict=True))
    percentage = tuple(value / portfolio_volatility for value in component)
    return ContributionSummary(
        portfolio_volatility=portfolio_volatility,
        marginal=marginal,
        component=component,
        percentage=percentage,
    )


def current_buy_and_hold_returns(  # noqa: C901 — sequential validation raises + wealth accumulation loop
    returns_by_asset: Mapping[int, Sequence[float]],
    weights: Mapping[int, float],
    *,
    cash_weight: float | None = None,
) -> list[float]:
    """Replay current weights without rebalancing; cash remains at zero return."""
    if set(returns_by_asset) != set(weights):
        raise ValueError("returns and weights must reference the same assets")
    if not returns_by_asset:
        return []
    normalized_weights = {asset_id: float(weight) for asset_id, weight in weights.items()}
    if any(not math.isfinite(weight) or weight < 0 for weight in normalized_weights.values()):
        raise ValueError("weights must be finite and non-negative")
    rows = {asset_id: _finite_values(values, name=f"asset {asset_id} returns") for asset_id, values in returns_by_asset.items()}
    observations = len(next(iter(rows.values())))
    if any(len(row) != observations for row in rows.values()):
        raise ValueError("all return series must share one common calendar")

    asset_weight = math.fsum(normalized_weights.values())
    if cash_weight is None:
        cash_weight = 1.0 - asset_weight
    cash_weight = float(cash_weight)
    if not math.isfinite(cash_weight) or cash_weight < -1e-12:
        raise ValueError("cash_weight must be finite and non-negative")
    if not math.isclose(asset_weight + cash_weight, 1.0, rel_tol=0.0, abs_tol=1e-9):
        raise ValueError("asset and cash weights must sum to 1")

    asset_wealth = dict.fromkeys(rows, 1.0)
    previous_portfolio_wealth = 1.0
    portfolio_returns: list[float] = []
    for index in range(observations):
        for asset_id, values in rows.items():
            value = values[index]
            if value < -1.0:
                raise ValueError("simple returns must be greater than or equal to -1")
            asset_wealth[asset_id] *= 1.0 + value
        portfolio_wealth = cash_weight + math.fsum(normalized_weights[asset_id] * asset_wealth[asset_id] for asset_id in rows)
        portfolio_returns.append(float_price_return(previous_portfolio_wealth, portfolio_wealth))
        previous_portfolio_wealth = portfolio_wealth
    return portfolio_returns


def hypothetical_stress_return(
    shocks: Mapping[int, float],
    weights: Mapping[int, float],
) -> tuple[float, dict[int, float]]:
    """Apply explicit asset shocks to current weights without hidden assumptions."""
    if set(shocks) != set(weights):
        raise ValueError("shocks and weights must reference the same assets")
    contributions: dict[int, float] = {}
    for asset_id, weight in weights.items():
        shock = float(shocks[asset_id])
        weight = float(weight)
        if not math.isfinite(shock) or shock < -1.0:
            raise ValueError("shocks must be finite and greater than or equal to -1")
        if not math.isfinite(weight) or weight < 0:
            raise ValueError("weights must be finite and non-negative")
        contributions[asset_id] = weight * shock
    return math.fsum(contributions.values()), contributions


def comparison_summary(
    primary_returns: Sequence[float],
    comparison_returns: Sequence[float],
    annualization_factor: float,
) -> ComparisonSummary:
    """Return relative-performance metrics and exact cumulative paths."""
    primary = _finite_values(primary_returns, name="primary returns")
    comparison = _finite_values(comparison_returns, name="comparison returns")
    if len(primary) != len(comparison):
        raise ValueError("comparison inputs must have the same length")
    if len(primary) < 2:
        raise ValueError("comparison requires at least two observations")
    annualization_factor = positive_annualization_factor(annualization_factor)
    active = [left - right for left, right in zip(primary, comparison, strict=True)]
    active_std = sample_standard_deviation(active)
    tracking_error = active_std * math.sqrt(annualization_factor)
    information_ratio = None
    if not math.isclose(active_std, 0.0, rel_tol=0.0, abs_tol=ZERO_TOLERANCE):
        information_ratio = (math.fsum(active) / len(active)) / active_std * math.sqrt(annualization_factor)

    primary_wealth = wealth_index(primary)
    comparison_wealth = wealth_index(comparison)
    primary_cumulative = tuple(value - 1.0 for value in primary_wealth[1:])
    comparison_cumulative = tuple(value - 1.0 for value in comparison_wealth[1:])
    return ComparisonSummary(
        active_return=compounded_return(primary) - compounded_return(comparison),
        tracking_error=tracking_error,
        information_ratio=information_ratio,
        correlation=pearson_correlation(primary, comparison),
        beta=beta(primary, comparison),
        primary_cumulative=primary_cumulative,
        comparison_cumulative=comparison_cumulative,
        primary_drawdowns=tuple(underwater_drawdown(primary_wealth)[1:]),
        comparison_drawdowns=tuple(underwater_drawdown(comparison_wealth)[1:]),
    )


def horizon_compounded_returns(
    returns: Sequence[float],
    horizon_observations: int,
) -> list[float]:
    """Return overlapping compounded returns over a horizon counted in observations."""
    values = _finite_values(returns, name="returns")
    if isinstance(horizon_observations, bool) or horizon_observations <= 0:
        raise ValueError("horizon_observations must be a positive integer")
    if horizon_observations > len(values):
        return []
    return [compounded_return(values[start : start + horizon_observations]) for start in range(len(values) - horizon_observations + 1)]


def worst_horizon_window(horizon_returns: Sequence[float], horizon_observations: int) -> HorizonWindow | None:
    """Locate the lowest of the overlapping compounded returns of :func:`horizon_compounded_returns`.

    The monthly VaR is the mean of the worst 5 % of the windows, a figure no single month ever
    printed; this is the one window the series really lived through, which the reader can look up.
    ``horizon_returns[i]`` compounds the returns ``i … i + horizon_observations - 1``. A tie keeps the
    earliest window; an empty input has no worst window.
    """
    if isinstance(horizon_observations, bool) or horizon_observations <= 0:
        raise ValueError("horizon_observations must be a positive integer")
    if not horizon_returns:
        return None
    start = min(range(len(horizon_returns)), key=lambda index: (horizon_returns[index], index))
    return HorizonWindow(compounded_return=float(horizon_returns[start]), start_index=start, end_index=start + horizon_observations - 1)


def best_horizon_window(horizon_returns: Sequence[float], horizon_observations: int) -> HorizonWindow | None:
    """The highest of the overlapping compounded returns: the twin of :func:`worst_horizon_window` (RN-14).

    «The best 30 days»: the one window the series really lived through at the top. A tie keeps the earliest window;
    an empty input has none. Not floored: a period in which every window lost has a best window that lost too.
    """
    if isinstance(horizon_observations, bool) or horizon_observations <= 0:
        raise ValueError("horizon_observations must be a positive integer")
    if not horizon_returns:
        return None
    start = max(range(len(horizon_returns)), key=lambda index: (horizon_returns[index], -index))
    return HorizonWindow(compounded_return=float(horizon_returns[start]), start_index=start, end_index=start + horizon_observations - 1)


def historical_var_cvar(
    returns: Sequence[float],
    *,
    confidence_level: float,
    horizon_observations: int = 1,
) -> HistoricalTailRisk:
    """Return empirical VaR and the *coherent* CVaR (Acerbi-Tasche / Rockafellar-Uryasev).

    With losses sorted **descending** (worst first), ``T`` observations and a nominal
    tail of ``m = (1 - confidence_level) * T`` observations:

    ``VaR = L_(ceil(m))``  and  ``CVaR = (1/m) * [ sum(L_(1..k)) + (m - k) * L_(k+1) ]``
    with ``k = floor(m)``.

    The boundary observation is counted for the **fraction** of it that falls inside
    the tail, instead of being counted whole. Counting it whole is what the previous
    plug-in estimator did, and since that observation is the *smallest* of the tail
    losses it dragged the average down: measured bias **-0.27 %, on 2000 samples out
    of 2000**. Understating is the worst direction for a risk measure.

    The same change removes an off-by-one that appeared only when ``m`` was an exact
    integer, where the old index picked the ``m+1``-th worst loss instead of the
    ``m``-th and so **doubled** the error in the cases that look easiest.

    ⚠️ The zero floor on losses is **kept, deliberately**. It is not part of the
    defect above: it is load-bearing for the published contract, because
    ``RiskVarCvarOutput`` declares both fields ``ge=0``. Removing it would let a
    series of pure gains report a negative VaR that Pydantic would then reject at the
    API boundary. For the usual confidence levels the floor never binds on the tail
    anyway — it only rewrites observations that are gains, which enter the average
    solely when the tail is wider than the number of real losses.
    """
    confidence_level = _confidence(confidence_level)
    horizon_returns = horizon_compounded_returns(returns, horizon_observations)
    if not horizon_returns:
        raise ValueError("insufficient returns for the requested horizon")
    value_at_risk, conditional_value_at_risk = _tail_of_losses(horizon_returns, confidence_level)
    return HistoricalTailRisk(
        value_at_risk=value_at_risk,
        conditional_value_at_risk=conditional_value_at_risk,
        horizon_returns=tuple(horizon_returns),
    )


def gain_threshold(
    returns: Sequence[float],
    *,
    confidence_level: float,
    horizon_observations: int = 1,
) -> float:
    """Where the green tail starts: the mirror of the VaR (RN-14; consultant, 16/11/2026).

    The same estimator, read on the gains: the ``ceil((1 - confidence_level) · T)``-th best compounded window, as the
    VaR is that-th worst — «the best 5 % of the days, from +1.5 %». No second formula, so the two tails of the
    distribution are cut by one rule. The VaR's zero floor applies too: a window without a gain has a threshold of zero.
    """
    confidence_level = _confidence(confidence_level)
    horizon_returns = horizon_compounded_returns(returns, horizon_observations)
    if not horizon_returns:
        raise ValueError("insufficient returns for the requested horizon")
    return _tail_of_losses([-value for value in horizon_returns], confidence_level)[0]


def _confidence(confidence_level: float) -> float:
    confidence_level = float(confidence_level)
    if not 0 < confidence_level < 1 or not math.isfinite(confidence_level):
        raise ValueError("confidence_level must be finite and between 0 and 1")
    return confidence_level


def _tail_of_losses(horizon_returns: Sequence[float], confidence_level: float) -> tuple[float, float]:
    """The empirical VaR and the coherent CVaR of :func:`historical_var_cvar`, on returns already compounded."""
    losses = np.sort(np.maximum(-np.asarray(horizon_returns, dtype=float), 0.0))[::-1]
    observations = int(losses.size)
    nominal_tail = (1.0 - confidence_level) * observations
    # ``1.0 - 0.95`` is 0.050000000000000044, so at T = 740 the nominal tail comes out
    # as 37.00000000000003 and ``ceil`` climbs to 38 -- reinstating, through floating
    # point alone, exactly the off-by-one this function exists to remove. VaR is a step
    # function of that index, so the artefact costs a whole order statistic; snap the
    # count back onto the integer it is trying to be.
    snapped = round(nominal_tail)
    if math.isclose(nominal_tail, snapped, rel_tol=1e-12, abs_tol=1e-9):
        nominal_tail = float(snapped)

    value_at_risk = float(losses[min(max(math.ceil(nominal_tail) - 1, 0), observations - 1)])

    whole = min(math.floor(nominal_tail), observations - 1)
    if nominal_tail <= 0.0:
        conditional_value_at_risk = value_at_risk
    else:
        # fsum keeps the head exactly rounded; the slice is only the tail, so this is
        # not the hot path and M6 must NOT swap it for ``ndarray.sum``, which would
        # move published numbers under the guise of a vectorization.
        head = math.fsum(losses[:whole].tolist())
        conditional_value_at_risk = (head + (nominal_tail - whole) * float(losses[whole])) / nominal_tail

    # CVaR >= VaR holds by construction (every averaged loss is at least the quantile),
    # but a tail of equal losses can round a ulp below it, and RiskVarCvarOutput
    # rejects that. Clamp to the mathematical truth rather than publish the artefact.
    conditional_value_at_risk = max(conditional_value_at_risk, value_at_risk)
    return value_at_risk, conditional_value_at_risk


def _freedman_diaconis_width(sample: np.ndarray, interquartile_range: float, data_span: float) -> float:
    """The Freedman-Diaconis width, without letting NumPy build a grid the clamp would discard (D381).

    ``np.histogram_bin_edges(bins="fd")`` materialises every edge before the count can be seen. A
    tiny but positive interquartile range — nearly constant returns, accruing prices — makes that
    ~95 million edges (723 MiB) at 1e-9 over a 0.03 range, and runs out of memory at 1e-12; a count
    that overflows raises, and a step that underflows to zero brings back a single bar. So the count
    is computed first, with NumPy's own arithmetic. Within the ceiling NumPy is asked exactly as
    before, and an ordinary grid stays bit-identical. Past it only the clamp decides the width, and
    every count above the ceiling yields the same clamped grid, so one bin above it stands for all.
    """
    step = 2.0 * interquartile_range * sample.size ** (-1.0 / 3.0)
    count = data_span / step if step > 0.0 else math.inf
    if count <= _MAX_HISTOGRAM_BINS:
        return float(np.diff(np.histogram_bin_edges(sample, bins="fd")).max(initial=0.0))
    return data_span / (_MAX_HISTOGRAM_BINS + 1)


def _histogram_width(sample: np.ndarray, lowest: float, highest: float) -> tuple[float, bool]:
    """The bar width of :func:`return_distribution_histogram` before the pins, and whether Freedman-Diaconis sized it.

    A zero width means «none found»: the caller falls back to a small fixed width.
    """
    if highest > lowest:
        # D380: an interquartile range of zero — over half the window on one value, as cash or a
        # flat-priced loan leaves it — gives Freedman-Diaconis a width of zero, and NumPy answers
        # with ONE bar across the whole range, which the pin then cuts in two. Sturges reads the
        # range instead. It is named rather than reached through `auto`, which here falls back to
        # range / (2·√n) — 32 mostly empty bars for a year, 142 at 5000 observations — and changed
        # meaning between NumPy 1 and 2. The quartiles are the ones NumPy's own rule computes, as
        # Python floats so that an overflowing bin count is a silent `inf`.
        upper_quartile, lower_quartile = (float(quartile) for quartile in np.percentile(sample, [75, 25]))
        if upper_quartile > lower_quartile:
            return _freedman_diaconis_width(sample, upper_quartile - lower_quartile, highest - lowest), True
        return float(np.diff(np.histogram_bin_edges(sample, bins="sturges")).max(initial=0.0)), False
    # A zero-range sample has no interquartile range for Freedman-Diaconis to work
    # from, and NumPy pads such a sample by ±0.5 before binning it. Asking NumPy
    # anyway would therefore hand back a width of 1.0 — a single bar a hundred
    # percentage points wide for a series of decimal returns.
    return 0.0, False


def return_distribution_histogram(
    returns: Sequence[float],
    *,
    pinned_edge: float,
    gain_edge: float | None = None,
) -> ReturnHistogram:
    """Return a Freedman-Diaconis histogram whose grid is shifted onto ``pinned_edge``.

    ``returns`` are **signed** returns, so losses sit on the left. The bin width comes
    from :func:`numpy.histogram_bin_edges` with ``bins='fd'`` — the interquartile rule
    is robust to outliers, which matters because the tail is the thing being drawn and
    a width chosen *from* the tail would beg the question. When the interquartile range
    is zero, which Freedman-Diaconis cannot size from, the width comes from Sturges.

    The grid is then translated so that one edge falls exactly on ``pinned_edge``
    (normally the negated VaR). Bin widths stay uniform, so the histogram remains an
    honest density picture, while the tail becomes a whole number of bars instead of a
    bar cut somewhere through its middle.

    ⚠️ When the VaR zero floor bites — a series whose tail quantile is still a gain —
    the caller's ``pinned_edge`` is ``0.0``, so the pinned edge lands on zero rather
    than on a quantile of the data. That is a true picture of what is being reported,
    not a defect of this function.

    ``gain_edge`` (RN-14, consultant's option A of 16/11/2026) is the green tail's threshold, :func:`gain_threshold`.
    When it sits above ``pinned_edge`` and the width is a Freedman-Diaconis one, the width becomes the distance between
    the two cuts over the whole number of bars nearest to it (at least one), so **both** tails are whole bars. Otherwise
    — no Freedman-Diaconis width, a threshold not above the VaR cut, or a fit past the bar ceiling — the grid is the
    one pinned on the VaR alone, and ``gain_edge`` names the first edge at or past the threshold.
    A window without a gain puts the threshold at zero, above every return: the grid reaches it and the green bars
    are empty — the same picture the VaR's floor draws on a series of pure gains.
    """
    pinned = float(pinned_edge)
    if not math.isfinite(pinned):
        raise ValueError("pinned_edge must be finite")
    green = None if gain_edge is None else float(gain_edge)
    if green is not None and not math.isfinite(green):
        raise ValueError("gain_edge must be finite")

    values = _finite_values(returns, name="returns")
    if not values:
        return ReturnHistogram(edges=(), counts=(), pinned_edge=pinned, gain_edge=green)

    sample = np.asarray(values, dtype=float)
    lowest = float(sample.min())
    highest = float(sample.max())

    width, sized_by_freedman_diaconis = _histogram_width(sample, lowest, highest)
    if not math.isfinite(width) or width <= 0.0:
        width = max(abs(highest), abs(pinned), 1.0) * 1e-3

    # The grid must reach the pinned edge even when it sits outside the observed
    # range — which is exactly what the VaR zero floor does to a series that only
    # ever gained. Widening here also keeps that case from exploding into empty bins.
    span_low = min(lowest, pinned)
    span_high = max(highest, pinned) if green is None else max(highest, pinned, green)
    span = span_high - span_low
    # The grid is aligned to the pin rather than to the span, so both ends can be
    # rounded outward — costing up to two bins beyond ``span / width``. Clamping
    # against ``_MAX_HISTOGRAM_BINS - 2`` is what makes the constant a true ceiling.
    clamp_divisor = _MAX_HISTOGRAM_BINS - 2
    if span > 0 and span / width > clamp_divisor:
        width = span / clamp_divisor
    bars_to_green = _bars_between_the_cuts(pinned, green, width, span, clamp_divisor) if sized_by_freedman_diaconis else None
    if bars_to_green is not None:
        width = (green - pinned) / bars_to_green

    edges, first_index = _lattice_edges(pinned, width, span_low, span_high)
    if bars_to_green is not None:
        # ``pinned + k · (distance / k)`` can miss the threshold by an ulp: the edge IS the threshold.
        edges[bars_to_green - first_index] = green
        green_edge: float | None = green
    else:
        green_edge = None if green is None else min((edge for edge in edges if edge >= green), default=edges[-1])

    counts, _ = np.histogram(sample, bins=np.asarray(edges, dtype=float))
    return ReturnHistogram(
        edges=tuple(float(edge) for edge in edges),
        counts=tuple(int(count) for count in counts),
        pinned_edge=pinned,
        gain_edge=green_edge,
    )


def _lattice_edges(pinned: float, width: float, span_low: float, span_high: float) -> tuple[list[float], int]:
    """The edges ``pinned + k · width`` that cover the span, and the ``k`` of the first one."""
    # Every edge is ``pinned + k * width``, which is what puts one of them on the VaR.
    first_index = math.floor((span_low - pinned) / width)
    last_index = math.ceil((span_high - pinned) / width)
    # Extend along the lattice rather than nudging an endpoint: moving an edge would
    # break the uniform width, and could move the pinned edge itself.
    while pinned + first_index * width > span_low:
        first_index -= 1
    while pinned + last_index * width < span_high:
        last_index += 1
    if last_index <= first_index:
        last_index = first_index + 1
    return [pinned + index * width for index in range(first_index, last_index + 1)], first_index


def _bars_between_the_cuts(pinned: float, green: float | None, width: float, span: float, clamp_divisor: int) -> int | None:
    """How many bars fit between the VaR cut and the green threshold (option A), or None to keep the VaR pin alone.

    The whole number nearest to ``distance / width`` and never below one; lowered while the grid would pass the bar
    ceiling, and given up (None) when even one bar between the cuts would.
    """
    if green is None or green <= pinned or span <= 0:
        return None
    distance = green - pinned
    bars = max(1, round(distance / width))
    if span / (distance / bars) > clamp_divisor:
        bars = math.floor(distance * clamp_divisor / span)
    return bars if bars >= 1 else None


__all__ = [
    "NORMAL_PEARSON_KURTOSIS",
    "ZERO_TOLERANCE",
    "CalendarYearReturn",
    "ComparisonSummary",
    "ContributionSummary",
    "DrawdownSummary",
    "HistoricalTailRisk",
    "HorizonWindow",
    "LargestRally",
    "ObservationRun",
    "ReturnHistogram",
    "ReturnShape",
    "ReturnSpan",
    "annualized_downside_deviation",
    "annualized_expected_return",
    "annualized_sharpe",
    "annualized_sortino",
    "annualized_volatility",
    "best_horizon_window",
    "beta",
    "calendar_year_returns",
    "capital_market_line_slope",
    "comparison_summary",
    "compounded_return",
    "correlation_matrix",
    "covariance_matrix",
    "current_buy_and_hold_returns",
    "daily_risk_free_rate",
    "expected_return_standard_error",
    "extreme_day_ratio",
    "gain_threshold",
    "historical_var_cvar",
    "horizon_compounded_returns",
    "hypothetical_stress_return",
    "largest_rally",
    "longest_positive_run",
    "mean_negative_return",
    "mean_positive_return",
    "omega_ratio",
    "pairwise_correlation",
    "pairwise_correlation_matrix",
    "pearson_correlation",
    "period_returns_from_cumulative",
    "positive_observation_share",
    "return_distribution_histogram",
    "return_shape",
    "risk_contributions_from_covariance",
    "sample_covariance",
    "sample_standard_deviation",
    "sample_variance",
    "summarize_drawdown",
    "underwater_drawdown",
    "volatility_standard_error",
    "wealth_index",
    "worst_horizon_window",
]
