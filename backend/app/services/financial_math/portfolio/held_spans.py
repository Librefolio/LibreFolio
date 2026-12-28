"""When each asset of a perimeter was held, and the positions held on a day, from what the engine already replayed."""

from __future__ import annotations

from collections import defaultdict
from datetime import date as date_type
from datetime import timedelta

from backend.app.services.financial_math.portfolio.models import PortfolioCalculationResult, PositionFrame


def asset_held_spans(result: PortfolioCalculationResult) -> dict[int, tuple[tuple[date_type, date_type], ...]]:
    """The spans of days, both ends included, on which each asset of the run was held: by id, in order, never overlapping.

    A day counts when the asset was held at its end or at its start, so the day of the purchase and the day of the sale
    both do (the bounds of ``holding_window.holding_spans``), and so do the days in transit between two brokers of the
    perimeter. ``result`` must come from a run with ``include_positions=True`` that starts at the first movement.
    """
    if result.position_frames is None and len(result.daily_states):
        raise ValueError("asset_held_spans needs the position frames: run the engine with include_positions=True")
    pieces: dict[int, list[tuple[date_type, date_type]]] = defaultdict(list)
    for frame in result.position_frames or ():
        pieces[frame.asset_id].append((frame.start, min(frame.end + timedelta(days=1), result.date_to)))
    for transfer in result.internal_asset_transfers:
        pieces[transfer.asset_id].append((transfer.departure, min(transfer.arrival, result.date_to)))
    spans: dict[int, tuple[tuple[date_type, date_type], ...]] = {}
    for asset_id, held in sorted(pieces.items()):
        joined: list[tuple[date_type, date_type]] = []
        for start, end in sorted(held):
            if joined and start <= joined[-1][1] + timedelta(days=1):
                joined[-1] = (joined[-1][0], max(joined[-1][1], end))
            else:
                joined.append((start, end))
        spans[asset_id] = tuple(joined)
    return spans


def positions_held_on(result: PortfolioCalculationResult, day: date_type) -> dict[tuple[int, int], PositionFrame]:
    """The positions held at the end of ``day``, by ``(broker_id, asset_id)``, one sold short included: the frame of each
    carries its quantity, value, cost and unrealized gain of that day.

    Any day of the run can be asked, so one run answers for every start of a period (EX-P2). Nothing is held on a day
    outside it. ``result`` must come from a run with ``include_positions=True``.
    """
    if result.position_frames is None and len(result.daily_states):
        raise ValueError("positions_held_on needs the position frames: run the engine with include_positions=True")
    return {(frame.broker_id, frame.asset_id): frame for frame in result.position_frames or () if frame.start <= day <= frame.end}
