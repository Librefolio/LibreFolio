"""The orientation of a stored FX rate: one pair, two ways of reading it.

``fx_rates`` keeps each pair once, its two codes in alphabetical order, with the rate of the first in the second
(``fx/storage.normalize_rate_for_storage``). A conversion from ``source`` to ``destination`` reads that rate as it is
when ``source`` sorts first, and its inverse otherwise. The same rule turns a directed rate into the stored one: the
inversion is its own inverse. ``inverse_rate`` gives the opposite direction of a rate as a value to show or send (DF-8h-7):
one over it, at 15 significant digits. ``implied_rate`` reads the rate a conversion's two amounts imply (DF-8h-8).

And the rates a calculation reads by day, kept as steps (P3, «formule veloci»): ``AskedDayRates`` answers on the days
asked, as a map filled a day at a time did, from the days a stored rate changes.
"""

from __future__ import annotations

import bisect
from collections.abc import Iterable, Iterator, Mapping
from datetime import date, timedelta
from decimal import Decimal
from typing import Protocol

from backend.app.schemas.common import DateSpan
from backend.app.schemas.wac import WACMissingPairInfo
from backend.app.services.financial_math.significant_digits import round_to_significant
from backend.app.utils.day_spans import merged_spans


def fx_days_back(requested_date: date, rate_date: date) -> int:
    """How many days before ``requested_date`` the stored rate row used for it is: ``0`` when the row is of that very day.

    The one reader of the provenance ``convert_bulk`` returns as ``(converted, rate_date, backward_fill_applied)``: a row is never
    newer than the day asked, and ``backward_fill_applied`` is exactly ``fx_days_back(...) > 0``, so the days are all a caller needs.
    """
    return max((requested_date - rate_date).days, 0)


def missing_pair_infos(dates_by_pair: Mapping[str, Iterable[date]], spans_by_pair: Mapping[str, Iterable[tuple[date, date]]]) -> list[WACMissingPairInfo]:
    """The conversions asked and not made, one entry per ``FROM/TO`` pair, as the data-quality report lists them.

    ``dates_by_pair`` are the days a movement asked for a rate and none was found; ``spans_by_pair`` the stretches of valuation days with no
    rate, merged here (D-P4). Pairs sorted, dates sorted and unique.
    """
    return [
        WACMissingPairInfo(
            pair=pair,
            dates=sorted(set(dates_by_pair.get(pair, ()))),
            ranges=[DateSpan(start=first, end=last) for first, last in merged_spans(spans_by_pair.get(pair, ()))],
        )
        for pair in sorted({*dates_by_pair, *spans_by_pair})
    ]


def oriented_rate[R](rate: R, source: str, destination: str) -> R:
    """The rate from ``source`` to ``destination`` of a pair whose rate is kept in alphabetical order (J-1).

    ``rate`` when ``source`` sorts before ``destination``, its inverse otherwise — in the rate's own number type
    (``Decimal``, the PAC's ``ExactRatio``): ``type(rate)(1) / rate``. Applied to a directed rate it gives the stored one,
    since the inversion is its own inverse. A zero rate has no inverse: the type's division error, never a value.
    """
    if source < destination:
        return rate
    return type(rate)(1) / rate


def inverse_rate(rate: Decimal) -> Decimal:
    """One over ``rate``, ``ROUND_HALF_EVEN`` to 15 significant digits, as every computed value (DF-8h-7).

    The direction opposite to a rate, for a reader that shows it (the FX card, table and chart read a pair either way):
    the frontend picks this field and never divides. ``1 / 0.9`` → ``1.11111111111111``. A zero rate has no inverse: the
    division's error, never a value. ``oriented_rate`` stays exact for a conversion that goes on computing.
    """
    return round_to_significant(Decimal(1) / rate)[0]


def implied_rate(amount_from: Decimal, amount_to: Decimal) -> Decimal | None:
    """The rate a conversion's two amounts imply: ``|amount_to| / |amount_from|``, ``ROUND_HALF_EVEN`` to 15 significant
    digits (DF-8h-8).

    One unit of the paid currency in the received one, whatever the signs of the two legs: 100 paid, 108.5 received →
    ``1.085``. ``None`` when either amount is zero: no rate, never a division error. Whether the two legs are of two
    currencies is the caller's to check: it knows the codes. Read by the import's parse (``brim/pair_rates.py``) and the
    AI Export's FX exposure (``fx_core.py``, for two measures of one sign only); the transaction form and the bulk
    editor compute the same quotient in the browser while the user types (DEC-4).
    """
    if amount_from == 0 or amount_to == 0:
        return None
    return round_to_significant(abs(amount_to) / abs(amount_from))[0]


class UnitRateReader(Protocol):
    """A unit rate by day as steps (``fx.conversion.UnitRateSteps``): the last step on or before the day, None before
    the first."""

    days: tuple[date, ...]
    values: tuple[Decimal, ...]

    def at(self, day: date) -> Decimal | None: ...


class AskedDayRates(Mapping[tuple, Decimal]):
    """Unit rates on the days asked only (P3, «formule veloci»): a map built day by day, read from steps.

    ``steps[(source, destination)]`` gives the rate of any day (the last step on or before it); here a key reads it only
    on a day inside a window asked for its pair, and only when there is a rate, as the map a day-by-day request held —
    any other day is absent, so ``get`` gives None there. Keys are ``(source, destination, day)``, or ``(source, day)``
    with ``fixed_destination``, which then reads only the pairs into that destination. Iterating walks every asked day:
    for tests and diagnostics, never on a hot path. Read-only once built: the engine's worker threads read it.
    ``step_series()`` gives each source's steps, for a reader that carries the last rate forward
    (``native_cash.NativeCash._rate_at``) and needs no day without a step.
    """

    def __init__(self, steps: Mapping[tuple[str, str], UnitRateReader], windows: Mapping[tuple[str, str], Iterable[tuple[date, date]]], *, fixed_destination: str | None = None) -> None:
        self._steps = {pair: reader for pair, reader in steps.items() if fixed_destination is None or pair[1] == fixed_destination}
        self._windows = {pair: tuple(merged_spans(asked, skip_reversed=True)) for pair, asked in windows.items() if fixed_destination is None or pair[1] == fixed_destination}
        self._starts = {pair: tuple(first for first, _last in asked) for pair, asked in self._windows.items()}
        self._fixed_destination = fixed_destination

    def _pair_and_day(self, key: tuple) -> tuple[tuple[str, str], date]:
        if self._fixed_destination is not None:
            source, day = key
            return (source, self._fixed_destination), day
        source, destination, day = key
        return (source, destination), day

    def _asked(self, pair: tuple[str, str], day: date) -> bool:
        index = bisect.bisect_right(self._starts.get(pair, ()), day) - 1
        return index >= 0 and day <= self._windows[pair][index][1]

    def __getitem__(self, key: tuple) -> Decimal:
        try:
            pair, day = self._pair_and_day(key)
        except (TypeError, ValueError):
            raise KeyError(key) from None
        steps = self._steps.get(pair)
        try:
            value = steps.at(day) if steps is not None and self._asked(pair, day) else None
        except TypeError:
            # A day of another type than the windows' (a datetime): absent, as in a dict keyed by dates
            raise KeyError(key) from None
        if value is None:
            raise KeyError(key)
        return value

    def __iter__(self) -> Iterator[tuple]:
        for pair, asked in self._windows.items():
            steps = self._steps.get(pair)
            if steps is None:
                continue
            for first, last in asked:
                day = first
                while day <= last:
                    if steps.at(day) is not None:
                        yield (pair[0], day) if self._fixed_destination is not None else (pair[0], pair[1], day)
                    day += timedelta(days=1)

    def __len__(self) -> int:
        return sum(1 for _key in self)

    def rate_day_at(self, source: str, destination: str, day: date) -> date | None:
        """The date of the stored row the reading of ``(source, destination)`` on ``day`` comes from; None where the view
        reads nothing (outside the windows asked, before the first rate) or the steps carry no row dates."""
        pair = (source, destination)
        steps = self._steps.get(pair)
        if steps is None or not self._asked(pair, day):
            return None
        rate_day_at = getattr(steps, "rate_day_at", None)
        return rate_day_at(day) if rate_day_at is not None else None

    def stale_turn_days(self, source: str, destination: str, threshold_days: int) -> tuple[date, ...]:
        """The days on which the reading of ``(source, destination)`` turns stale: its stored row becomes more than
        ``threshold_days`` days old before a newer step replaces it, on a day the view reads (D-P4: a novelty)."""
        pair = (source, destination)
        steps = self._steps.get(pair)
        rate_days = getattr(steps, "rate_days", None) if steps is not None else None
        if not rate_days:
            return ()
        turns: list[date] = []
        for index, (step_day, rate_day) in enumerate(zip(steps.days, rate_days, strict=True)):
            if rate_day + timedelta(days=threshold_days) >= date.max:
                continue
            turn = rate_day + timedelta(days=threshold_days + 1)
            next_day = steps.days[index + 1] if index + 1 < len(steps.days) else None
            if step_day <= turn and (next_day is None or turn < next_day) and self._asked(pair, turn):
                turns.append(turn)
        return tuple(turns)

    def reading_change_days(self, source: str, destination: str | None = None) -> tuple[date, ...]:
        """The days on which this view's reading of a pair may differ from its reading the day before, ascending.

        Inside an asked window the reading is the last step on or before the day, so it moves only on a step; it appears
        on a window's first day and disappears the day after its last. Every day the reading changes is here; a day here
        need not be a change (a step equal to the one before). ``destination`` defaults to ``fixed_destination``; a pair
        without steps or windows gives none. The calendar a day-by-day reader would walk, reduced to these days.
        """
        destination = destination if destination is not None else self._fixed_destination
        pair = (source, destination)
        steps = self._steps.get(pair)
        asked = self._windows.get(pair, ())
        if steps is None or not asked or not steps.days:
            return ()
        days: set[date] = set()
        for first, last in asked:
            days.add(first)
            if last < date.max:
                days.add(last + timedelta(days=1))
            low, high = bisect.bisect_right(steps.days, first), bisect.bisect_right(steps.days, last)
            days.update(steps.days[low:high])
        return tuple(sorted(days))

    def step_series(self) -> dict[str, tuple[tuple[date, ...], tuple[Decimal, ...]]]:
        """By source, the days and values of its steps (each the rate from that day on), ascending; a source without a
        step is left out. Only with ``fixed_destination`` (one destination, so one series a source).

        The steps must be the ones ``fx.conversion.unit_rate_steps`` built on these very windows: a step on each window's
        first day (its anchor) and on each stored row inside a window, none between two windows. Then carrying the last
        step forward gives, on every day, the last rate of the asked days on or before it — what a map built day by day
        gave its reader.
        """
        if self._fixed_destination is None:
            raise ValueError("AskedDayRates.step_series needs a fixed destination: one series a source")
        return {pair[0]: (tuple(steps.days), tuple(steps.values)) for pair, steps in self._steps.items() if steps.days}


def at_unit_rate(value: Decimal | None, rate: Decimal | None) -> Decimal | None:
    """``value × rate``, a value in the target currency under the day's unit rate; None when either is missing.

    The one formula of the engine (MF-A13) for every figure of a day: the four prices of a quote (``observed_prices``),
    and an amount, a holding's value and its open, high and low (``portfolio/daily_state_valuation``). The rate multiplies the stored figure,
    never a factor derived from a converted one: a division would differ from the step at the last digit on an inverse
    pair.
    """
    if value is None or rate is None:
        return None
    return value * rate
