"""The portfolio's weights on a list of dates: each asset's share of the perimeter's value, and the share of cash.

Read from what the engine already replayed (its daily states and position frames), so a perimeter is the one the engine
was run on: every broker, or some of them, and optionally a slice of their assets.
"""

from __future__ import annotations

import bisect
from collections import defaultdict
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from datetime import date as date_type
from decimal import Decimal

from backend.app.services.financial_math.portfolio.models import PortfolioCalculationResult, PositionFrame
from backend.app.services.financial_math.weights import share_of

_ZERO = Decimal("0")


@dataclass(frozen=True, slots=True)
class WeightsOnDate:
    """The weights at the end of ``date``, exact and unrounded.

    ``weights`` has every asset the run held on some day (or the slice's). None is one of two things, and the sets say
    which: an asset not held that day (outside ``held_asset_ids``), or one held without a value (in
    ``unvalued_asset_ids``), which the NAV does not count either. When the perimeter's value is at or below zero there is
    no share at all: every weight and ``cash_share`` are None.
    """

    date: date_type
    weights: Mapping[int, Decimal | None]
    # Cash plus the value in transit between two brokers, below zero on an overdrawn account; 0 for a slice, which has no
    # cash of its own
    cash_share: Decimal | None
    held_asset_ids: frozenset[int]
    # Held with no value at one broker at least: no price nor known cost, or no exchange rate. An asset another broker does
    # value keeps that part as its weight, as the NAV and the risk scope count it.
    unvalued_asset_ids: frozenset[int]


def weights_on_dates(result: PortfolioCalculationResult, dates: Sequence[date_type], *, slice_asset_ids: Collection[int] | None = None) -> list[WeightsOnDate]:
    """The weights of the run's perimeter on each of ``dates``, in the order asked.

    A weight is the asset's value over the NAV, summed over its brokers. With ``slice_asset_ids`` it is over the value
    of those assets alone, as the risk scope weighs a slice. A date outside the run's days has no weights: nothing is
    held on it. ``result`` must come from a run with ``include_positions=True``, since only the position frames tell
    «not held» from «held without a value».
    """
    if result.position_frames is None and len(result.daily_states):
        raise ValueError("weights_on_dates needs the position frames: run the engine with include_positions=True")
    frames: dict[tuple[int, int], list[PositionFrame]] = defaultdict(list)
    for frame in result.position_frames or ():
        frames[frame.asset_id, frame.broker_id].append(frame)
    starts = {position: [frame.start for frame in held] for position, held in frames.items()}
    asset_ids = sorted({asset_id for asset_id, _broker_id in frames} if slice_asset_ids is None else set(slice_asset_ids))

    answers: list[WeightsOnDate] = []
    for day in dates:
        state = result.daily_states.state_on(day)
        if state is None:
            answers.append(WeightsOnDate(date=day, weights=dict.fromkeys(asset_ids), cash_share=None, held_asset_ids=frozenset(), unvalued_asset_ids=frozenset()))
            continue
        # The value each broker's frame of the day gives; a position not held that day has no frame
        values: dict[int, list[Decimal | None]] = defaultdict(list)
        for (asset_id, broker_id), held in frames.items():
            position = bisect.bisect_right(starts[asset_id, broker_id], day) - 1
            if position >= 0 and day <= held[position].end:
                values[asset_id].append(held[position].market_value)
        held_ids = frozenset(asset_id for asset_id in asset_ids if asset_id in values)
        amounts = {asset_id: state.by_asset[asset_id] for asset_id in held_ids if asset_id in state.by_asset}
        total = state.nav_value if slice_asset_ids is None else sum(amounts.values(), _ZERO)
        cash = state.cash_value + state.in_transit_market_value if slice_asset_ids is None else _ZERO
        answers.append(
            WeightsOnDate(
                date=day,
                weights={asset_id: share_of(amounts[asset_id], total) if asset_id in amounts else None for asset_id in asset_ids},
                cash_share=share_of(cash, total),
                held_asset_ids=held_ids,
                unvalued_asset_ids=frozenset(asset_id for asset_id in held_ids if None in values[asset_id]),
            )
        )
    return answers
