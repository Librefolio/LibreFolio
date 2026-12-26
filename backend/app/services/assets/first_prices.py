"""The day of an asset's first stored price: the one definition of «from the first price» (PF-D61).

Every row of ``price_history`` counts, whatever its source: the day a chart asked from its start begins on, and the day
an asset is known to exist on when nothing else says it (a bond without an interest start date, ``coupons.py``).
"""

from collections.abc import Collection
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import PriceHistory


async def first_price_days(session: AsyncSession, asset_ids: Collection[int]) -> dict[int, date]:
    """The day of the first stored price of each asset of ``asset_ids``, in one grouped read (none for an empty list).
    An asset without a price is not in the answer."""
    if not asset_ids:
        return {}
    first_days = select(PriceHistory.asset_id, func.min(PriceHistory.date)).where(PriceHistory.asset_id.in_(asset_ids)).group_by(PriceHistory.asset_id)
    return dict((await session.execute(first_days)).all())
