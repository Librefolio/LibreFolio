"""A price series read by observation, converted only where something changes (X-Q1, X-Q2).

The public series of ``POST /assets/prices/query`` is one point for every calendar day: the last stored row on or before the
day (``_fill_point``), and, with a target currency, converted at the rate of that day. Built a day at a time that is a
point and a conversion for every day of the load range, though the row changes on the days a price is stored and the rate
on the days a rate is stored (``fx.conversion.unit_rate_steps``). This module resolves each day to its stored row and to
the rate row it is converted under — two lookups, no conversion — and converts each **pair of rows once**, as the stored
prices times the day's unit rate (MF-A13: the engine's one formula, read from the steps, no division): the conversions are one
for each stretch of days on which both rows are the same.

What a day's point is, said once (``_point``):
- no target, or a row already in the target: the row filled to the day (``_fill_point``);
- a rate row exists: the row's values converted (OHLC scaled by the factor of the close), ``original_*`` the row's own,
  ``backward_fill_info`` the price staleness and ``fx_rate_date`` / ``fx_days_back``;
- no usable rate on or before the day: the row native, its ``backward_fill_info`` carrying the price staleness and no FX;
- a close of 0: left native, as the day-by-day pass left it.

``ObservedPrices`` is the object the risk reads (J, R1): ``first_point_date``, ``observation_dates`` and ``point_on(day)``,
the point the dense series has on that day. It is dense per day and converted per stretch: it holds one ``_Resolved`` (day,
row, conversion) for every calendar day of its range, not one for every observation, and a conversion is shared by the days
of its stretch. Observations are the days a row is stored on (``observation_dates``); nothing here is sparse.

Pure but for the one read it asks (``unit_rate_steps``): no signal, no request model. The read and the resolution are
apart (EX-P7b): ``resolve_picked`` is a plain function, and ``observe_native``, the series with no conversion, asks no read.
"""

from __future__ import annotations

import asyncio
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date as date_type
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import PriceHistory
from backend.app.schemas import FAPricePoint
from backend.app.schemas.prices import AssetBackwardFillInfo
from backend.app.services.assets.price_rows import PriceRows
from backend.app.services.financial_math.fx_rates import at_unit_rate, fx_days_back
from backend.app.services.fx import conversion as fx_conversion
from backend.app.services.fx.stretch_conversion import rate_not_found_error
from backend.app.utils.datetime_utils import days_through

#: How many distinct conversion errors a series keeps (the day-by-day pass capped its list at the same number).
MAX_CONVERSION_ERRORS = 10


@dataclass(frozen=True, slots=True)
class _Conversion:
    """A stored row converted under one rate row: the converted OHLC and the date of the rate row."""

    rate_date: date_type
    open: Decimal | None
    high: Decimal | None
    low: Decimal | None
    close: Decimal
    #: The unit rate of the day's step, from the row's currency to the target: the factor of all four prices (MF-A13)
    fx_rate: Decimal


#: What a day's row becomes: None (native: nothing to convert), ``_Conversion``, or ``_FAILED`` (no usable rate).
_FAILED = object()
#: The rate day of a stretch that has no usable rate on or before it (``date.min`` is no date a rate row is stored on).
_NO_RATE_DAY = date_type.min


def point_of(day: date_type, row: PriceHistory, conversion: object, target: str | None) -> FAPricePoint:
    """The point of ``day`` whose last stored row is ``row`` and whose conversion is ``conversion`` (see the module)."""
    if conversion is None:
        return fill_point(row, day)
    days_back = (day - row.date).days
    if conversion is _FAILED:
        return FAPricePoint(
            date=day,
            open=row.open,
            high=row.high,
            low=row.low,
            close=row.close,
            volume=row.volume,
            currency=row.currency,
            source_plugin_key=row.source_plugin_key,
            backward_fill_info=AssetBackwardFillInfo(actual_rate_date=row.date, days_back=days_back, fx_rate_date=None, fx_days_back=None),
        )
    assert isinstance(conversion, _Conversion)
    fx_back = fx_days_back(day, conversion.rate_date)
    if days_back:
        backward_fill = AssetBackwardFillInfo(actual_rate_date=row.date, days_back=days_back, fx_rate_date=conversion.rate_date, fx_days_back=fx_back)
    elif fx_back > 0:
        backward_fill = AssetBackwardFillInfo(actual_rate_date=day, days_back=0, fx_rate_date=conversion.rate_date, fx_days_back=fx_back)
    else:
        backward_fill = None
    return FAPricePoint(
        date=day,
        open=conversion.open,
        high=conversion.high,
        low=conversion.low,
        close=conversion.close,
        fx_rate=conversion.fx_rate,
        volume=row.volume,
        currency=target,
        original_currency=row.currency,
        original_close=row.close,
        original_open=row.open,
        original_high=row.high,
        original_low=row.low,
        source_plugin_key=row.source_plugin_key,
        backward_fill_info=backward_fill,
    )


def fill_point(row: PriceHistory, day: date_type) -> FAPricePoint:
    """The fill's point on ``day``, from ``row``, the last stored row on or before it: the row itself when it is stored on
    that day, else its values filled backward, with how far. One rule for the daily fill and the sample (Z-29)."""
    return FAPricePoint(
        date=day,
        open=row.open,
        high=row.high,
        low=row.low,
        close=row.close,
        volume=row.volume,
        currency=row.currency,
        source_plugin_key=row.source_plugin_key,
        backward_fill_info=None if row.date == day else AssetBackwardFillInfo(actual_rate_date=row.date, days_back=(day - row.date).days),
    )


def _converted(row: PriceHistory, rate_date: date_type, fx_rate: Decimal) -> _Conversion:
    """``row`` converted under the unit rate ``fx_rate`` of the day's step: the four prices are the stored ones times it, the
    one formula of the engine (MF-A13, ``fx_rates.at_unit_rate``). The factor is not derived from a converted close: a
    division would differ from the step at the last digit on an inverse pair."""
    return _Conversion(
        rate_date=rate_date,
        open=at_unit_rate(row.open, fx_rate),
        high=at_unit_rate(row.high, fx_rate),
        low=at_unit_rate(row.low, fx_rate),
        close=at_unit_rate(row.close, fx_rate),
        fx_rate=fx_rate,
    )


@dataclass(frozen=True, slots=True)
class _Resolved:
    """A day, its last stored row and what the row became under the day's rate row."""

    day: date_type
    row: PriceHistory
    conversion: object


def pick_rows(rows: Sequence[PriceHistory], days: Sequence[date_type]) -> list[tuple[date_type, PriceHistory]]:
    """Each of ``days`` (ascending) with its last row on or before it (``rows``, ascending); a day before the first row has
    none and is left out."""
    row_dates = [row.date for row in rows]
    picked: list[tuple[date_type, PriceHistory]] = []
    cursor = -1
    for day in days:
        while cursor + 1 < len(rows) and row_dates[cursor + 1] <= day:
            cursor += 1
        if cursor >= 0:
            picked.append((day, rows[cursor]))
    return picked


async def resolve_days(session: AsyncSession, rows: Sequence[PriceHistory], days: Sequence[date_type], target: str | None) -> tuple[list[_Resolved], list[str]]:
    """``resolve_picked`` of the days of ``rows``, with the rate steps it needs read from the database: none without a
    target, or when every row is already in it."""
    picked = pick_rows(rows, days)
    sources = sorted({row.currency for _day, row in picked if row.currency != target}) if target else []
    steps = await fx_conversion.unit_rate_steps(session, {(source, target): [(picked[0][0], picked[-1][0])] for source in sources}) if sources else {}
    return resolve_picked(picked, target, steps)


def resolve_picked(picked: list[tuple[date_type, PriceHistory]], target: str | None, steps: Mapping) -> tuple[list[_Resolved], list[str]]:
    """Each picked day (``pick_rows``) with its row's conversion into ``target``; with the conversion errors, as the
    day-by-day pass wrote them.

    The rate row of a day is the one ``steps`` gives (``unit_rate_steps``: the same usable rows ``convert_bulk`` reads),
    so two days with the same stored row and the same rate row are converted once, on the first of them. Without a target
    there is nothing to convert.
    """
    if not target or not picked:
        return [_Resolved(day, row, None) for day, row in picked], []

    # Which (row, rate row) pairs are asked, on the first day each was met
    asked: dict[tuple[date_type, date_type], tuple[PriceHistory, date_type, Decimal]] = {}
    plan: list[tuple[date_type, PriceHistory, tuple[date_type, date_type] | None]] = []
    for day, row in picked:
        if row.currency == target:
            plan.append((day, row, None))
            continue
        rate_day = steps[(row.currency, target)].rate_day_at(day)
        if rate_day is None:
            plan.append((day, row, (row.date, _NO_RATE_DAY)))
        elif not row.close:
            plan.append((day, row, None))
        else:
            key = (row.date, rate_day)
            asked.setdefault(key, (row, day, steps[(row.currency, target)].at(day)))
            plan.append((day, row, key))

    # One conversion for each stretch (a stored row under one rate row): the row times the day's unit rate, the engine's formula.
    # Nothing is asked of ``convert_bulk``: the rate day is the steps' own, a missing rate is written from the plan below, and the
    # steps read only usable rows, so a stretch that has a rate day always converts
    converted: dict[tuple[date_type, date_type], object] = {key: _converted(row, key[1], unit) for key, (row, _day, unit) in asked.items()}
    errors: list[str] = []

    resolved: list[_Resolved] = []
    position = 0  # index among the points that ask a conversion: the day-by-day pass numbered its errors by it
    messages: list[str] = []
    for day, row, key in plan:
        if row.currency != target:
            if key is not None and key[1] == _NO_RATE_DAY:
                messages.append(rate_not_found_error(position, row.currency, target, day))
                resolved.append(_Resolved(day, row, _FAILED))
            elif key is None:
                resolved.append(_Resolved(day, row, None))
            else:
                resolved.append(_Resolved(day, row, converted[key]))
            position += 1
        else:
            resolved.append(_Resolved(day, row, None))
    errors = _capped(messages, errors)
    return resolved, errors


def _capped(first_messages: list[str], other: list[str]) -> list[str]:
    """The errors of a series: every no-rate failure (each carries its issue, which the endpoint groups by pair, so none is dropped), then
    the other distinct ones, the first ``MAX_CONVERSION_ERRORS`` of them and a line saying how many more."""
    failures = list(first_messages)
    others: list[str] = []
    for message in other:
        if hasattr(message, "issue"):
            failures.append(message)
        elif message not in others:
            others.append(message)
    if len(others) > MAX_CONVERSION_ERRORS:
        others = others[:MAX_CONVERSION_ERRORS] + [f"… and {len(others) - MAX_CONVERSION_ERRORS} more FX conversion failures"]
    return failures + others


async def series_points(session: AsyncSession, rows: Sequence[PriceHistory], days: Sequence[date_type], target: str | None) -> tuple[list[FAPricePoint], list[str]]:
    """The points of ``days`` and the conversion errors (see ``resolve_days``)."""
    resolved, errors = await resolve_days(session, rows, days, target)
    return [point_of(item.day, item.row, item.conversion, target) for item in resolved], errors


@dataclass(frozen=True)
class ObservedPrices:
    """One asset's series over ``start`` … ``end``, as the rows it stands on and what they became (X-Q1).

    ``point_on(day)`` is, for every day from ``first_point_date`` to ``end``, the point the public series has on that day —
    the last row on or before it, converted at the rate of that day, with the same ``backward_fill_info``; None before the
    first point. ``ValueError`` after ``end``: the rows beyond it were not read.
    """

    asset_id: int
    start: date_type
    end: date_type
    target_currency: str | None
    #: The first day the series has a point: the range's start when a row precedes it, else the first row inside; None for none.
    first_point_date: date_type | None
    #: The days a stored row is on, inside the range, in order.
    observation_dates: tuple[date_type, ...]
    #: The currency of the first point before conversion (a risk signal's target when none is asked), None for none.
    native_currency: str | None
    #: The conversion errors of the series, as the price query reports them.
    errors: tuple[str, ...]
    _days: tuple[_Resolved, ...]

    def point_on(self, day: date_type) -> FAPricePoint | None:
        if day > self.end:
            raise ValueError(f"the series of asset {self.asset_id} was read to {self.end}: nothing is known of {day}")
        if self.first_point_date is None or day < self.first_point_date:
            return None
        item = self._days[(day - self.first_point_date).days]
        return point_of(item.day, item.row, item.conversion, self.target_currency)

    def points(self) -> list[FAPricePoint]:
        """The whole series, one point a day from ``first_point_date`` to ``end``."""
        return [point_of(item.day, item.row, item.conversion, self.target_currency) for item in self._days]


def first_point_day(rows: Sequence[PriceHistory], seed: PriceHistory | None, start: date_type) -> date_type | None:
    """The first day a series read from ``start`` has a point (X-R55): ``start`` with a row before it, else the day of the first of
    ``rows`` (inside the range, oldest first); None for none."""
    if seed is not None:
        return start
    return rows[0].date if rows else None


def _window(rows: Sequence[PriceHistory], seed: PriceHistory | None, start: date_type, end: date_type) -> tuple[date_type | None, list[PriceHistory], list[PriceHistory]]:
    """The first day the series of ``start`` … ``end`` has a point (None for none), the rows inside the range in order, and
    the rows it stands on, the seed in front."""
    inside = sorted((row for row in rows if start <= row.date <= end), key=lambda row: row.date)
    ordered = [seed, *inside] if seed is not None else inside
    first = first_point_day(inside, seed, start)
    return (None if first is None or first > end else first), inside, ordered


def _observed(asset_id: int, start: date_type, end: date_type, target: str | None, first: date_type | None, inside: Sequence[PriceHistory], resolved: list[_Resolved], errors: list[str]) -> ObservedPrices:
    return ObservedPrices(
        asset_id=asset_id,
        start=start,
        end=end,
        target_currency=target,
        first_point_date=first,
        observation_dates=tuple(row.date for row in inside) if first is not None else (),
        native_currency=resolved[0].row.currency if resolved else None,
        errors=tuple(errors),
        _days=tuple(resolved),
    )


async def observe(session: AsyncSession, asset_id: int, rows: Sequence[PriceHistory], seed: PriceHistory | None, start: date_type, end: date_type, target: str | None) -> ObservedPrices:
    """The series of an asset over ``start`` … ``end``: ``rows`` its stored rows inside the range (any order), ``seed`` the
    last row before ``start`` (None for none). It begins on ``start`` with a seed, on the first row inside the range
    without one (X-R55: nothing is emitted before the first known price)."""
    first, inside, ordered = _window(rows, seed, start, end)
    resolved, errors = await resolve_days(session, ordered, days_through(first, end), target) if first is not None else ([], [])
    return _observed(asset_id, start, end, target, first, inside, resolved, errors)


async def observe_together(session: AsyncSession, asset_rows: Mapping[int, PriceRows], start: date_type, end: date_type, target: str | None) -> dict[int, ObservedPrices]:
    """``observe`` of many assets over one range, by asset. The rates are read once for them all (EX-P7d): each currency on one
    window, from the first day one of its assets has a point, and on a day of its own an asset meets the same rate row as alone."""
    windows = {asset_id: _window(read.rows, read.seed, start, end) for asset_id, read in asset_rows.items()}
    first_days: dict[str, date_type] = {}
    for first, _inside, ordered in windows.values():
        for source in {row.currency for row in ordered if target and row.currency != target}:
            first_days[source] = min(first, first_days.get(source, first))
    steps = await fx_conversion.unit_rate_steps(session, {(source, target): [(first, end)] for source, first in sorted(first_days.items())}) if first_days else {}

    def resolved() -> dict[int, ObservedPrices]:
        series = {}
        for asset_id, (first, inside, ordered) in windows.items():
            days, errors = resolve_picked(pick_rows(ordered, days_through(first, end)), target, steps) if first is not None else ([], [])
            series[asset_id] = _observed(asset_id, start, end, target, first, inside, days, errors)
        return series

    # Every day of every asset, plain values only: off the event loop
    return await asyncio.to_thread(resolved)


def observe_native(asset_id: int, rows: Sequence[PriceHistory], seed: PriceHistory | None, start: date_type, end: date_type) -> ObservedPrices:
    """``observe`` with no target currency, as a plain function: nothing is converted, so nothing is read."""
    first, inside, ordered = _window(rows, seed, start, end)
    resolved, errors = resolve_picked(pick_rows(ordered, days_through(first, end)), None, {}) if first is not None else ([], [])
    return _observed(asset_id, start, end, None, first, inside, resolved, errors)
