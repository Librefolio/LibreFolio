"""Whether an asset's quotes can take part in a risk analysis over a window.

One set of facts per asset and window — its own quotes, not the joint calendar — read in two ways:

- **analysis eligibility** (a period chosen by the user): an asset with no quote, no FX route or
  fewer quotes than the analytics accept cannot be selected; one that starts late or stops quoting
  before the end can, with a warning (developer's decision of 24/09/2026);
- **replay coverage** (the window of a historical crisis): a buy-and-hold replay compares the value
  at the start with the value at the end, so an asset must be priced at both ends. One that is not
  is excluded automatically instead of blocking the whole replay — and instead of silently moving
  the joint baseline, which would shorten the replay of every other asset.

Both readings measure lateness with the project's staleness threshold, so "late" means the same
thing as "stale" in the portfolio's data-quality banner.

When the chosen window is what excludes an asset, a *common period* can bring it back: for an
analysis, the span where every chosen asset is quoted; for a replay, the part of the crisis window
where the assets its edges exclude are priced. Both are proposals, verified on a second reading of
the facts before they are offered, and never applied on their own.

The rules are pure; `load_price_window_facts` and `quote_days` read the prices.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from itertools import batched
from typing import AbstractSet, Iterable, Mapping, Optional, Sequence

from sqlalchemy import Subquery, and_, case, func, not_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import Asset, FxRate, PriceHistory
from backend.app.db.precision import usable_fx_rate_bounds
from backend.app.schemas.common import Currency, DateRangeModel
from backend.app.schemas.risk.vocabulary import RiskEligibilityLevel, RiskEligibilityReason, RiskHistoricalReplayExclusionReason
from backend.app.services.fx.conversion import convert_bulk
from backend.app.services.platform.data_quality_thresholds import RISK_MIN_OBSERVATIONS, STALE_PRICE_THRESHOLD_DAYS


@dataclass(frozen=True, slots=True)
class PriceWindowFacts:
    """What one asset's own quotes say about one window.

    A quote is a stored price row, except a stored carry: a row dated on a weekend or a market holiday
    that repeats the close of the row before it (developer's decision of 30/09/2026, see
    `market_calendar`). Such rows are left out of every fact below.
    """

    first_quote: Optional[date]
    """Earliest quote in the asset's history, up to the window end."""
    last_quote: Optional[date]
    """Latest quote on or before the window end."""
    last_quote_before_start: Optional[date]
    """Latest quote strictly before the window start — the price a replay would start from."""
    quotes_in_window: int
    """Quotes dated inside the window, both ends included."""
    zero_price_date: Optional[date] = None
    """The first quote that is not above zero, among those inside the window and the one it starts from: no return can be computed from it."""
    fx_available: bool = True
    """Whether the asset's currency converts into the target currency at both ends of the window."""
    first_quote_in_window: Optional[date] = None
    """Earliest quote inside the window, both ends included."""
    first_quote_ever: Optional[date] = None
    """Earliest quote of the asset's whole history, even after the window."""
    last_quote_ever: Optional[date] = None
    """Latest quote of the asset's whole history, even after the window."""
    currency: Optional[str] = None
    """The asset's currency: the start of the conversion `fx_available` speaks of; None when the asset has none."""
    fx_first_rate_date: Optional[date] = None
    """When `fx_available` is False: the date of the earliest rate stored for the pair, either way round; None when no rate is stored at all."""


def _days(later: date, earlier: date) -> int:
    return (later - earlier).days


def analysis_eligibility(facts: PriceWindowFacts, window_start: date, window_end: date) -> tuple[RiskEligibilityLevel, tuple[RiskEligibilityReason, ...]]:
    """Whether an asset can take part in an analysis of `window_start..window_end`.

    Blocking reasons make it ineligible; otherwise lateness at either end is a warning. An asset with
    no quote at all is told apart from one with no quote in the period, because no period helps the
    first. The quote floor counts the asset's own quotes, so it is necessary but not sufficient: the
    analytics count returns on the joint calendar of the whole selection.
    """
    blocking: list[RiskEligibilityReason] = []
    if facts.quotes_in_window == 0 and facts.first_quote is None and facts.first_quote_ever is None:
        blocking.append(RiskEligibilityReason.NO_PRICE_HISTORY)
    elif facts.quotes_in_window == 0:
        blocking.append(RiskEligibilityReason.NO_PRICES)
    elif facts.quotes_in_window < RISK_MIN_OBSERVATIONS:
        blocking.append(RiskEligibilityReason.TOO_FEW_QUOTES)
    if not facts.fx_available:
        blocking.append(RiskEligibilityReason.MISSING_FX)
    if facts.zero_price_date is not None:
        blocking.append(RiskEligibilityReason.ZERO_PRICE)
    if blocking:
        return RiskEligibilityLevel.INELIGIBLE, tuple(blocking)

    warnings: list[RiskEligibilityReason] = []
    if facts.first_quote is not None and _days(facts.first_quote, window_start) > STALE_PRICE_THRESHOLD_DAYS:
        warnings.append(RiskEligibilityReason.STARTS_LATE)
    if facts.last_quote is not None and _days(window_end, facts.last_quote) > STALE_PRICE_THRESHOLD_DAYS:
        warnings.append(RiskEligibilityReason.STALE_AT_END)
    if warnings:
        return RiskEligibilityLevel.WARNING, tuple(warnings)
    return RiskEligibilityLevel.ELIGIBLE, ()


def period_limits_coverage(facts: PriceWindowFacts, window_start: date, window_end: date) -> bool:
    """Whether the chosen period, not the asset's own history, is what leaves the asset short.

    True when the asset is quoted but not in the period, starts quoting more than the threshold after
    the period starts, or stops more than the threshold before it ends. Read from the facts rather
    than from the eligibility reasons, because a blocking reason hides the warnings: a late listing
    with too few quotes in the period reports only `too_few_quotes`, yet a period fitted to its
    history mends it. A never-quoted asset is never limited by the period.
    """
    if facts.quotes_in_window == 0 and facts.first_quote is None and facts.first_quote_ever is None:
        return False
    if facts.quotes_in_window == 0:
        return True
    starts_late = facts.first_quote is not None and _days(facts.first_quote, window_start) > STALE_PRICE_THRESHOLD_DAYS
    stale_at_end = facts.last_quote is not None and _days(window_end, facts.last_quote) > STALE_PRICE_THRESHOLD_DAYS
    return starts_late or stale_at_end


def replay_coverage(facts: PriceWindowFacts, window_start: date, window_end: date) -> Optional[RiskHistoricalReplayExclusionReason]:
    """Why an asset cannot be replayed over `window_start..window_end`, or `None` when it can.

    Covered at the start: a quote before the start no older than the threshold, or — for an asset
    listed inside the window — a first quote no later than the threshold after it. An asset quoted
    before the window but not recently (a gap, or a sparse rhythm such as a monthly NAV) is stale at
    the start, not a late starter. Covered at the end: a last quote no older than the threshold; the
    facts stop at the window end, so a gap and a delisting share one neutral reason.
    """
    if facts.zero_price_date is not None:
        return RiskHistoricalReplayExclusionReason.ZERO_PRICE
    if not facts.fx_available:
        return RiskHistoricalReplayExclusionReason.MISSING_FX
    has_quote_near_window = facts.quotes_in_window > 0 or (facts.last_quote_before_start is not None and _days(window_start, facts.last_quote_before_start) <= STALE_PRICE_THRESHOLD_DAYS)
    if not has_quote_near_window:
        return RiskHistoricalReplayExclusionReason.NO_PRICES_IN_WINDOW

    priced_at_start = facts.last_quote_before_start is not None and _days(window_start, facts.last_quote_before_start) <= STALE_PRICE_THRESHOLD_DAYS
    if not priced_at_start:
        if facts.first_quote is not None and facts.first_quote < window_start:
            return RiskHistoricalReplayExclusionReason.STALE_AT_WINDOW_START
        # A listing inside the window must begin quoting within the threshold after the start.
        if facts.first_quote is None or _days(facts.first_quote, window_start) > STALE_PRICE_THRESHOLD_DAYS:
            return RiskHistoricalReplayExclusionReason.STARTS_AFTER_WINDOW_START

    if facts.last_quote is None or _days(window_end, facts.last_quote) > STALE_PRICE_THRESHOLD_DAYS:
        return RiskHistoricalReplayExclusionReason.STALE_AT_WINDOW_END
    return None


_LATE_START_REASONS = frozenset({RiskHistoricalReplayExclusionReason.STARTS_AFTER_WINDOW_START, RiskHistoricalReplayExclusionReason.STALE_AT_WINDOW_START})
_EDGE_REASONS = _LATE_START_REASONS | {RiskHistoricalReplayExclusionReason.STALE_AT_WINDOW_END}


def common_quoted_range(facts: Iterable[PriceWindowFacts]) -> Optional[tuple[date, date]]:
    """The span in which every quoted asset has quotes: from the latest first quote to the earliest last.

    An asset without any quote is left out, since no period can include it. `None` when nothing is
    quoted or the spans do not overlap.
    """
    spans = [(item.first_quote_ever, item.last_quote_ever) for item in facts if item.first_quote_ever is not None and item.last_quote_ever is not None]
    if not spans:
        return None
    start = max(first for first, _last in spans)
    end = min(last for _first, last in spans)
    return (start, end) if start < end else None


def suggested_analysis_ranges(common: Optional[tuple[date, date]], window_start: date, window_end: date) -> tuple[tuple[date, date], ...]:
    """The periods a "fit to the common period" proposal may set, in order of preference, unverified.

    The common span starts the day *after* the latest first quote, so that quote is the analysis's
    starting price instead of a baseline inside the period. First the chosen period trimmed to it;
    then the common span itself, for a chosen period that misses it or overlaps it too little to be
    analyzed. Nothing when the chosen period already lies inside the common span: its trouble is then
    a gap in some asset's quotes, which no choice of span can mend.
    """
    if common is None:
        return ()
    span = (common[0] + timedelta(days=1), common[1])
    if span[0] >= span[1]:
        return ()
    trimmed = (max(window_start, span[0]), min(window_end, span[1]))
    if trimmed == (window_start, window_end):
        return ()
    if trimmed[0] >= trimmed[1] or trimmed == span:
        return (span,)
    return trimmed, span


def suggested_replay_range(
    facts: Mapping[int, PriceWindowFacts],
    auto_excluded: Mapping[int, RiskHistoricalReplayExclusionReason],
    window_start: date,
    window_end: date,
) -> Optional[tuple[tuple[date, date], tuple[int, ...]]]:
    """The part of a replay window that would cover the assets its edges exclude, before it is verified.

    It starts the day *after* the latest first quote inside the window of an asset without a price
    at the start, so that fresh quote becomes the asset's starting price: a replay starts from the
    last price before its first day, and on the first quote's own day that price would be missing
    (a listing) or the stale one from before the gap. It ends at the earliest last quote of an asset
    without a recent price at the end. An asset with no price in the window, or without FX, is not an
    edge exclusion: no shorter window brings it back. Returns the range and the assets it would
    recover, or `None`.
    """
    edge = sorted(asset_id for asset_id, reason in auto_excluded.items() if reason in _EDGE_REASONS)
    if not edge:
        return None
    start, end = window_start, window_end
    for asset_id in edge:
        item = facts[asset_id]
        if auto_excluded[asset_id] in _LATE_START_REASONS:
            if item.first_quote_in_window is None:
                return None
            start = max(start, item.first_quote_in_window + timedelta(days=1))
        if item.last_quote is None:
            return None
        if _days(window_end, item.last_quote) > STALE_PRICE_THRESHOLD_DAYS:
            end = min(end, item.last_quote)
    if start >= end:
        return None
    return (start, end), tuple(edge)


def first_useful_day(first_quote: Optional[date], first_rate: Optional[date]) -> Optional[date]:
    """A holding's first day a calculation can use (RN-16b, point 1): the later of its first price and its first rate
    into the page's currency, when it needs one. None for a holding never quoted."""
    if first_quote is None:
        return None
    return first_quote if first_rate is None else max(first_quote, first_rate)


def _stored_quotes(asset_ids: Sequence[int], last_day: date, market_holidays: AbstractSet[date], *, same_currency: bool = False) -> Subquery:
    """The stored rows of ``asset_ids`` that are quotes: a row on a weekend or one of the ``market_holidays`` up to
    ``last_day`` that repeats the close before it is a carry (`market_calendar.is_market_closed_repeat`). With
    ``same_currency`` only a close in the currency of the one before repeats it, as in the series preparation."""
    in_order = {"partition_by": PriceHistory.asset_id, "order_by": PriceHistory.date}
    ordered = (
        select(
            PriceHistory.asset_id.label("asset_id"),
            PriceHistory.date.label("date"),
            PriceHistory.close.label("close"),
            PriceHistory.currency.label("currency"),
            func.lag(PriceHistory.close).over(**in_order).label("previous_close"),
            func.lag(PriceHistory.currency).over(**in_order).label("previous_currency"),
        )
        .where(PriceHistory.asset_id.in_(asset_ids))
        .subquery("ordered")
    )
    closed_day = func.strftime("%w", ordered.c.date).in_(("0", "6"))
    holidays = sorted(day for day in market_holidays if day <= last_day)
    if holidays:
        closed_day = or_(closed_day, ordered.c.date.in_(holidays))
    carry = and_(closed_day, ordered.c.previous_close.is_not(None), ordered.c.close == ordered.c.previous_close)
    if same_currency:
        carry = and_(carry, ordered.c.currency == ordered.c.previous_currency)
    return select(ordered.c.asset_id, ordered.c.date, ordered.c.close, ordered.c.currency).where(not_(carry)).subquery("quotes")


# A block of ten years of daily rows is about 130 000 of them: enough assets to save the queries, few enough to hold at once.
_QUOTE_DAYS_BLOCK = 50


async def quote_days(session: AsyncSession, *, asset_ids: Sequence[int], date_range: DateRangeModel, target_currency: str, market_holidays: AbstractSet[date] = frozenset()) -> dict[int, frozenset[date]]:
    """The days of ``date_range`` on which each asset has a quote that converts into ``target_currency``, the assets read
    together, :data:`_QUOTE_DAYS_BLOCK` at a time: the ``quote_dates`` the series preparation gives each of them, for a caller that needs no value.
    Unlike it, an asset it leaves out keeps the days that convert, and a close of zero is a quote like any other."""
    last_day = date_range.end or date_range.start
    days: dict[int, frozenset[date]] = {}
    first_rate: dict[str, Optional[date]] = {}
    for ids in batched(sorted(set(asset_ids)), _QUOTE_DAYS_BLOCK, strict=False):
        quotes = _stored_quotes(ids, last_day, market_holidays, same_currency=True)
        rows = (await session.execute(select(quotes.c.asset_id, quotes.c.date, quotes.c.currency).where(quotes.c.date >= date_range.start, quotes.c.date <= last_day))).all()
        currencies = {currency for _id, _day, currency in rows} - first_rate.keys()
        first_rate |= await first_fx_rate_dates(session, currencies=currencies, target_currency=target_currency)
        own: dict[int, set[date]] = {asset_id: set() for asset_id in ids}
        for asset_id, day, currency in rows:
            if currency == target_currency or ((first := first_rate.get(currency)) is not None and first <= day):
                own[asset_id].add(day)
        days |= {asset_id: frozenset(found) for asset_id, found in own.items()}
    return days


async def load_price_window_facts(
    session: AsyncSession,
    *,
    asset_ids: Sequence[int],
    window_start: date,
    window_end: date,
    target_currency: str,
    market_holidays: AbstractSet[date] = frozenset(),
) -> dict[int, PriceWindowFacts]:
    """Read the facts of every asset for one window: one aggregate query, plus one FX probe per currency.

    The query skips stored carries — weekend or `market_holidays` rows repeating the close before them —
    with the same rule the series preparation applies (`market_calendar.is_market_closed_repeat`).
    """
    ids = sorted(set(asset_ids))
    if not ids:
        return {}

    quotes = _stored_quotes(ids, window_end, market_holidays)

    up_to_end = quotes.c.date <= window_end
    in_window = and_(quotes.c.date >= window_start, up_to_end)
    rows = (
        await session.execute(
            select(
                quotes.c.asset_id,
                func.min(case((up_to_end, quotes.c.date))),
                func.max(case((up_to_end, quotes.c.date))),
                func.max(case((quotes.c.date < window_start, quotes.c.date))),
                func.sum(case((in_window, 1), else_=0)),
                func.min(case((in_window, quotes.c.date))),
                func.min(quotes.c.date),
                func.max(quotes.c.date),
                func.max(case((and_(quotes.c.date < window_start, quotes.c.close <= 0), quotes.c.date))),
                func.min(case((and_(in_window, quotes.c.close <= 0), quotes.c.date))),
            ).group_by(quotes.c.asset_id)
        )
    ).all()
    by_asset = {asset_id: (first, last, before, int(count or 0), first_in, first_ever, last_ever, zero_before, zero_in) for asset_id, first, last, before, count, first_in, first_ever, last_ever, zero_before, zero_in in rows}

    currencies = dict((await session.execute(select(Asset.id, Asset.currency).where(Asset.id.in_(ids)))).all())
    fx_ok: dict[str, bool] = {}
    fx_first_rate: dict[str, Optional[date]] = {}
    for currency in sorted({code for code in currencies.values() if code and code != target_currency}):
        probes = [(Currency(code=currency, amount=1), target_currency, window_start), (Currency(code=currency, amount=1), target_currency, window_end)]
        results, _errors = await convert_bulk(session, probes, raise_on_error=False)
        fx_ok[currency] = all(result is not None for result in results)
        if not fx_ok[currency]:
            fx_first_rate[currency] = await _first_rate_date(session, currency, target_currency)

    facts: dict[int, PriceWindowFacts] = {}
    for asset_id in ids:
        first, last, before, count, first_in, first_ever, last_ever, zero_before, zero_in = by_asset.get(asset_id, (None, None, None, 0, None, None, None, None, None))
        currency = currencies.get(asset_id)
        facts[asset_id] = PriceWindowFacts(
            first_quote=first,
            last_quote=last,
            last_quote_before_start=before,
            quotes_in_window=count,
            zero_price_date=before if before is not None and zero_before == before else zero_in,
            fx_available=True if not currency or currency == target_currency else fx_ok.get(currency, False),
            first_quote_in_window=first_in,
            first_quote_ever=first_ever,
            last_quote_ever=last_ever,
            currency=currency,
            fx_first_rate_date=fx_first_rate.get(currency) if currency else None,
        )
    return facts


async def first_fx_rate_dates(session: AsyncSession, *, currencies: Iterable[str], target_currency: str) -> dict[str, Optional[date]]:
    """The earliest usable stored rate of each currency's pair with ``target_currency`` (RN-16b: a holding's first useful
    day for the simulation is the later of its first price and its first rate). None when none is stored.

    The same rows the series preparation converts with (RN-16c, the consultant): the direct pair, whichever way round it
    is stored, and only its usable rates (``usable_fx_rate_bounds``, as ``unit_rate_steps`` reads them). A chain route's
    sync stores its rates as that direct pair too (``fx/sync.py``, ``_storable_chain_rates``), so a currency reached
    through a third one has the same rows from the day the chain was computed: this date is the first day the
    preparation can convert."""
    smallest_rate, first_refused_rate = usable_fx_rate_bounds()
    first: dict[str, Optional[date]] = {}
    for currency in sorted(set(currencies)):
        if currency == target_currency:
            continue
        base, quote = sorted((currency, target_currency))
        first[currency] = (await session.execute(select(func.min(FxRate.date)).where(FxRate.base == base, FxRate.quote == quote, FxRate.rate >= smallest_rate, FxRate.rate < first_refused_rate))).scalar_one_or_none()
    return first


async def _first_rate_date(session: AsyncSession, currency: str, target_currency: str) -> Optional[date]:
    """The date of the earliest rate stored for the pair of ``currency`` and ``target_currency``, whichever way round it is stored; None when none is."""
    base, quote = sorted((currency, target_currency))
    return (await session.execute(select(func.min(FxRate.date)).where(FxRate.base == base, FxRate.quote == quote))).scalar_one_or_none()
