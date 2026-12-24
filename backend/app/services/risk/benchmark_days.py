"""What a benchmark is worth beside a portfolio's real history, on the days it has no price of its own.

The portfolio's returns are read on the days something it held was quoted, whatever became of it. Its benchmark has values on
the days it is quoted, or an asset held at the end of the period is. On a day only one of the two has, the comparison cannot
stop: at the ends of the period it would lose what moved, and inside it would merge two returns. So a benchmark stands at its
last price, at the exchange rate of the day, on three kinds of days:

- the one the portfolio's returns start from;
- every observation day (``results.observation_days``): above all, one something held on it was quoted, an asset sold since
  included (:func:`closes_on_observed_days`);
- the first and the last day the value moved, when they are no observation days and they fall outside the days above
  (:func:`closes_on_edge_moves`). The last one only at a price that is not stale: it can be long after everything stopped.

One home for the measures of a period (``analytic_helpers.benchmark_return_points``) and for every window of the trajectory
(``PortfolioTrack.against``).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from collections.abc import Set as AbstractSet
from datetime import date
from decimal import Decimal
from typing import NamedTuple


class LastPrice(NamedTuple):
    """The last price of an asset up to a day, at the exchange rate of that day, and whether it is stale by then."""

    close: Decimal
    stale: bool


def closes_on_observed_days(days: Iterable[date], *, observed: AbstractSet[date], closes: Mapping[date, Decimal], last_prices: Mapping[date, LastPrice]) -> dict[date, Decimal]:
    """The benchmark's own ``closes``, and its last price on the ``days`` that are ``observed``, however old: as beside an
    asset still held, a sale does not change what was compared before it."""
    return dict(sorted({**{day: last_prices[day].close for day in days if day in observed and day in last_prices}, **closes}.items()))


def closes_on_edge_moves(moved: tuple[date, date] | None, shared: tuple[date, date] | None, last_prices: Mapping[date, LastPrice]) -> dict[date, Decimal]:
    """The benchmark's last price on the first and on the last day the value ``moved``, where outside the ``shared`` days.

    Both are pairs of a first and a last day; ``shared`` those both sides have a value on. Between them a move waits for the next
    shared day. Only these two: with nothing quoted in hand every calendar day counts, and a value on each would add days on
    which neither side moved.
    """
    if moved is None or shared is None:
        return {}
    closes: dict[date, Decimal] = {}
    first, last = moved
    if first < shared[0] and first in last_prices:
        closes[first] = last_prices[first].close
    if last > shared[1] and last in last_prices and not last_prices[last].stale:
        closes[last] = last_prices[last].close
    return closes


__all__ = [
    "LastPrice",
    "closes_on_edge_moves",
    "closes_on_observed_days",
]
