"""Price and rate series for the temporal engine: returns, volatility, gap reasons, gaps and price buckets."""

from __future__ import annotations

from bisect import bisect_left
from collections.abc import Sequence
from collections.abc import Set as AbstractSet
from datetime import date, timedelta
from decimal import Decimal

from backend.app.schemas.prices import FAPriceQueryResult
from backend.app.services.ai_export.components.resources import (
    FxRateSeriesResource,
)
from backend.app.services.ai_export.components.technical_payloads import (
    PriceBucket,
    PriceSeriesGapReason,
    SeriesGap,
)
from backend.app.services.ai_export.temporal.aggregators import (
    DatedValue,
    aggregate_scalar_statistics,
)
from backend.app.services.ai_export.temporal.plan import BucketPlan
from backend.app.services.ai_export.temporal.points import (
    ContinuousMultiOutputPoint,
    ObservedPoint,
)
from backend.app.services.ai_export.temporal.warmup import slice_to_requested_period
from backend.app.services.assets.market_calendar import ensure_market_holidays
from backend.app.services.financial_math.returns import price_return
from backend.app.services.risk.metrics import sample_standard_deviation

# =============================================================================
# Temporal engine bridging (price/rate OHLC, indicator series, events)
# =============================================================================


def observed_returns(observed: Sequence[tuple[date, Decimal]]) -> tuple[tuple[date, Decimal], ...]:
    """The simple return of each observed value from the one before it (`price_return`), dated with the later one.

    A zero value gives no return to the next one and is skipped. Observations are quote days: the standard count.
    """
    return tuple((day, change) for (_, previous), (day, current) in zip(observed, observed[1:], strict=False) if (change := price_return(previous, current)) is not None)


def return_volatility(returns: Sequence[Decimal]) -> float | None:
    """The sample volatility (ddof = 1) of a series of returns: `risk.metrics.sample_standard_deviation`, the Risk engine's own.

    None under two returns. The one definition behind every volatility of returns AI Export prints (78 L6 S1, S2b).
    """
    return sample_standard_deviation([float(value) for value in returns]) if len(returns) >= 2 else None


def daily_return_volatility(observed: Sequence[tuple[date, Decimal]]) -> float | None:
    """The volatility of the returns between consecutive observed values of a period (`daily_return_volatility_ratio`)."""
    return return_volatility([change for _, change in observed_returns(observed)])


def observations_to_rate_points(
    rate_series: FxRateSeriesResource,
    *,
    start: date,
    end: date,
    observed_only: bool = True,
) -> tuple[ContinuousMultiOutputPoint, ...]:
    points = tuple(
        ContinuousMultiOutputPoint(
            date=observation.requested_date,
            values={"rate": observation.rate},
        )
        for observation in rate_series.observations
        if not observed_only or (not observation.backward_filled and observation.actual_date == observation.requested_date)
    )
    return slice_to_requested_period(points, start, end)


def coherent_price_currency(result: FAPriceQueryResult | None) -> str | None:
    """Return the single series currency, or ``None`` for empty/mixed series."""
    if result is None:
        return None
    currencies = {point.currency for point in result.prices if point.currency}
    if len(currencies) != 1:
        return None
    return next(iter(currencies))


#: The reasons an eligible asset gets no technical price series (E-AI503, E-23).
NO_STORED_PRICE: PriceSeriesGapReason = "no_stored_price"
MIXED_PRICE_CURRENCIES: PriceSeriesGapReason = "mixed_price_currencies"
NO_PRICE_IN_PERIOD: PriceSeriesGapReason = "no_price_in_period"


def _is_observed(point) -> bool:
    """A price point stored on its own day, not carried from an earlier one."""
    return point.backward_fill_info is None or point.backward_fill_info.days_back == 0


def price_series_gap(result: FAPriceQueryResult | None) -> PriceSeriesGapReason | None:
    """Why ``result`` gives no native price series, or None when it gives one (E-AI503, E-23).

    Decided only on the price points the price history returned, never on the asset's type. ``result.prices`` is
    already sliced to the period with its carried points, so it is empty exactly when no price is stored up to the
    period end: ``no_stored_price``. Points that do not share one currency (``coherent_price_currency`` is None) are
    ``mixed_price_currencies``. Points that are all carried, none stored inside the period, are ``no_price_in_period``.
    """
    if result is None or not result.prices:
        return NO_STORED_PRICE
    if coherent_price_currency(result) is None:
        return MIXED_PRICE_CURRENCIES
    if not any(_is_observed(point) for point in result.prices):
        return NO_PRICE_IN_PERIOD
    return None


def price_series_seed(result: FAPriceQueryResult | None) -> tuple[date, float] | None:
    """The last price stored before the period (E-23): the carried point that opens ``result.prices``, if it is one."""
    if result is None or not result.prices:
        return None
    first = min(result.prices, key=lambda point: point.date)
    info = first.backward_fill_info
    if info is None or not info.days_back or first.close is None or info.actual_rate_date >= first.date:
        return None
    return info.actual_rate_date, float(first.close)


def rate_series_seed(rate_series: FxRateSeriesResource, start: date) -> tuple[date, float] | None:
    """The last FX rate stored before ``start`` (E-23): the first observation from ``start`` on, when it is carried."""
    first = next((observation for observation in rate_series.observations if observation.requested_date >= start), None)
    if first is None or not (first.backward_filled or first.actual_date != first.requested_date) or first.actual_date >= start:
        return None
    return first.actual_date, float(first.rate)


def is_market_open(day: date, holidays: AbstractSet[date]) -> bool:
    """Whether markets were open on ``day``: Monday to Friday, and not a market holiday (``market_calendar``, E-23)."""
    return day.weekday() < 5 and day not in holidays


def _empty_runs(dates: Sequence[date], plan: BucketPlan) -> list[tuple[date, date]]:
    """The maximal runs of contiguous buckets of ``plan`` with no date of ``dates`` (sorted), as (first start, last end)."""
    runs: list[tuple[date, date]] = []
    run: tuple[date, date] | None = None
    for bucket in plan.buckets:
        index = bisect_left(dates, bucket.start_date)
        if index == len(dates) or dates[index] > bucket.end_date:
            run = (bucket.start_date if run is None else run[0], bucket.end_date)
        elif run is not None:
            runs.append(run)
            run = None
    if run is not None:
        runs.append(run)
    return runs


def series_gaps(
    points: Sequence[ContinuousMultiOutputPoint],
    plan: BucketPlan,
    *,
    key: str,
    seed: tuple[date, float] | None,
    holidays: AbstractSet[date],
) -> tuple[SeriesGap, ...]:
    """The gaps of a series (E-23, developer's decisions of 20/10/2026): each maximal run of contiguous empty buckets
    that holds a market-open day, merged, with the last value observed before it; for a run at the period's start, the
    ``seed`` (the last value stored before the period), or None when none is. ``points`` are the period's observed
    points. Weekends and market holidays alone never make a gap; nor does a run that reaches ``plan.end``, the snapshot
    day, when that day is its only market-open day: that is the day's price not yet synchronized (E-23.3)."""
    ordered = sorted(points, key=lambda point: point.date)
    dates = [point.date for point in ordered]
    gaps: list[SeriesGap] = []
    for start, end in _empty_runs(dates, plan):
        open_days = [day for day in (start + timedelta(days=offset) for offset in range((end - start).days + 1)) if is_market_open(day, holidays)]
        if not open_days or (end == plan.end and open_days == [plan.end]):
            continue
        index = bisect_left(dates, start)
        if index:
            last_value, last_date = float(ordered[index - 1].values[key]), dates[index - 1]
        elif seed is not None and seed[0] < start:
            last_date, last_value = seed
        else:
            last_value = last_date = None
        gaps.append(SeriesGap(start_date=start, end_date=end, calendar_days=(end - start).days + 1, last_value=last_value, last_value_date=last_date))
    return tuple(gaps)


async def load_series_gaps(
    points: Sequence[ContinuousMultiOutputPoint],
    plan: BucketPlan,
    *,
    key: str,
    seed: tuple[date, float] | None,
) -> tuple[SeriesGap, ...]:
    """``series_gaps`` with the market holidays, read only when some run of empty buckets has to be judged (E-23)."""
    if not _empty_runs(sorted(point.date for point in points), plan):
        return ()
    return series_gaps(points, plan, key=key, seed=seed, holidays=await ensure_market_holidays())


def price_result_to_close_points(result: FAPriceQueryResult, *, start: date, end: date) -> tuple[ContinuousMultiOutputPoint, ...]:
    if coherent_price_currency(result) is None:
        return ()
    points = tuple(ContinuousMultiOutputPoint(date=point.date, values={"close": point.close}) for point in result.prices if point.backward_fill_info is None or point.backward_fill_info.days_back == 0)
    return slice_to_requested_period(points, start, end)


def build_price_buckets(points: Sequence[ContinuousMultiOutputPoint], plan: BucketPlan, *, key: str = "close") -> tuple[PriceBucket, ...]:
    """OHLC-bucket a series and compare each close with the previous bucket close."""
    statistics = aggregate_scalar_statistics(
        tuple(ObservedPoint(date=point.date, value=point.values[key]) for point in points),
        plan,
    )
    buckets: list[PriceBucket] = []
    previous_close: DatedValue | None = None
    for statistic in statistics:
        simple_return = None
        return_start_date = None
        bucket_return = price_return(previous_close.value, statistic.last.value) if statistic.last is not None and previous_close is not None else None
        if bucket_return is not None:
            simple_return = float(bucket_return)
            return_start_date = previous_close.observed_date

        buckets.append(
            PriceBucket(
                start_date=statistic.bucket.start_date,
                end_date=statistic.bucket.end_date,
                calendar_days=statistic.bucket.day_count,
                first=({key: float(statistic.first.value)} if statistic.first is not None else None),
                minimum=({key: float(statistic.minimum.value)} if statistic.minimum is not None else None),
                maximum=({key: float(statistic.maximum.value)} if statistic.maximum is not None else None),
                last=({key: float(statistic.last.value)} if statistic.last is not None else None),
                observation_count=statistic.observation_count,
                minimum_date=(statistic.minimum.observed_date if statistic.minimum is not None else None),
                maximum_date=(statistic.maximum.observed_date if statistic.maximum is not None else None),
                return_start_date=return_start_date,
                simple_return=simple_return,
            )
        )
        if statistic.last is not None:
            previous_close = statistic.last
    return tuple(buckets)


def latest_point_value(points: Sequence[ContinuousMultiOutputPoint], *, key: str) -> tuple[float | None, date | None]:
    if not points:
        return None, None
    last = points[-1]
    value = last.values.get(key)
    return (float(value) if value is not None else None), last.date
