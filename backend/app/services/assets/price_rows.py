"""The stored price rows of many assets, read as plain values (EX-P7b).

A per-day series stands on the rows of its range and on the last row before it, the seed. Both are read here, for every
asset of a call at once: one statement for the rows and one for the seeds, whatever the number of assets (split only
into blocks of ``ASSETS_PER_STATEMENT``). Only the columns a series is built from are read, and each row is a named
tuple, not a database object: cheaper to build, and it can be handed to another process.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date as date_type
from decimal import Decimal
from typing import NamedTuple

from sqlalchemy import Integer, and_, column, select, values
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import PriceHistory

#: How many assets one statement names, far within the number of values SQLite takes in one: each takes one in the read
#: of the rows and two in the read of the seeds.
ASSETS_PER_STATEMENT = 400

_COLUMNS = (PriceHistory.date, PriceHistory.open, PriceHistory.high, PriceHistory.low, PriceHistory.close, PriceHistory.volume, PriceHistory.currency, PriceHistory.source_plugin_key)


class PriceRow(NamedTuple):
    """A stored price row, as much of it as a series reads."""

    date: date_type
    open: Decimal | None
    high: Decimal | None
    low: Decimal | None
    close: Decimal | None
    volume: Decimal | None
    currency: str
    source_plugin_key: str


@dataclass(frozen=True, slots=True)
class PriceRows:
    """One asset's rows from its first to its last day, oldest first, and ``seed``, the last row before the first day."""

    rows: tuple[PriceRow, ...]
    seed: PriceRow | None


def _chunks(asset_ids: list[int]) -> list[list[int]]:
    return [asset_ids[start : start + ASSETS_PER_STATEMENT] for start in range(0, len(asset_ids), ASSETS_PER_STATEMENT)]


def _seed_statement(first_days: list[tuple[int, date_type]]):
    """The last row of each asset before its first day. One index probe for each asset: grouping the earlier rows instead
    would walk every one of them."""
    wanted = values(column("asset_id", Integer), column("first_day", PriceHistory.date.type)).data(first_days).cte("wanted")
    seed_id = select(PriceHistory.id).where(PriceHistory.asset_id == wanted.c.asset_id, PriceHistory.date < wanted.c.first_day).order_by(PriceHistory.date.desc()).limit(1).correlate(wanted).scalar_subquery()
    return select(PriceHistory.asset_id, *_COLUMNS).select_from(wanted).join(PriceHistory, PriceHistory.id == seed_id)


async def read_price_rows(session: AsyncSession, ranges: Mapping[int, tuple[date_type, date_type]]) -> dict[int, PriceRows]:
    """The rows of each asset of ``ranges`` (its first and last day, both kept) and its seed.

    The rows are read on one window, from the earliest first day to the latest last one, and each asset keeps its own
    part; an asset with a row of that window before its first day has its seed there, the others have theirs read in the
    second statement.
    """
    if not ranges:
        return {}
    earliest = min(first for first, _last in ranges.values())
    latest = max(last for _first, last in ranges.values())
    inside: dict[int, list[PriceRow]] = {asset_id: [] for asset_id in ranges}
    seeds: dict[int, PriceRow] = {}
    for asset_ids in _chunks(list(ranges)):
        statement = select(PriceHistory.asset_id, *_COLUMNS).where(and_(PriceHistory.asset_id.in_(asset_ids), PriceHistory.date >= earliest, PriceHistory.date <= latest)).order_by(PriceHistory.asset_id, PriceHistory.date)
        for asset_id, *fields in (await session.execute(statement)).all():
            row = PriceRow(*fields)
            first, last = ranges[asset_id]
            if row.date < first:
                seeds[asset_id] = row
            elif row.date <= last:
                inside[asset_id].append(row)
    for asset_ids in _chunks([asset_id for asset_id in ranges if asset_id not in seeds]):
        statement = _seed_statement([(asset_id, ranges[asset_id][0]) for asset_id in asset_ids])
        for asset_id, *fields in (await session.execute(statement)).all():
            seeds[asset_id] = PriceRow(*fields)
    return {asset_id: PriceRows(rows=tuple(rows), seed=seeds.get(asset_id)) for asset_id, rows in inside.items()}
