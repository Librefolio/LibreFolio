"""The coupon calendar of a list of assets (PF-C2): the profile's rule read once for the whole list, the calendar counted.

The common service of the asset profile's card (PF-C4) and of the portfolio's calendar (PF-C5). The rule is what the
profile says **today** (PF-D39): its voices «now» (``current_rows_of``). A floating, inflation-linked or structured
coupon — or one whose type is not said — also reads the history of the period coupon (``coupon_period_rate``), whose
steps say from which day («vero dal», the row's ``read_on``) each value held. Both reads cover the whole list: the
number of queries does not grow with the assets. Nothing is stored; the count is ``financial_math/coupon_calendar.py``.

A stored value that cannot be read as its shape (a hand-edited row) is treated as absent, and logged: the calendar then
names the voice as missing, never a number made up.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import Asset
from backend.app.logging_config import get_logger
from backend.app.schemas.common import DateRangeModel
from backend.app.services.assets.first_prices import first_price_days
from backend.app.services.assets.profile.catalogue import CATALOGUE
from backend.app.services.assets.profile.store import ProfileRow, ProfileStep, current_rows_of, read_steps
from backend.app.services.financial_math.coupon_calendar import CalendarUnavailable, CouponCalendar, CouponRule, RatePoint, RateStep, coupon_calendar

logger = get_logger(__name__)

#: The voices of the profile a calendar is counted from.
COUPON_KEYS: tuple[str, ...] = (
    "maturity_date",
    "coupon_frequency",
    "coupon_type",
    "coupon_rate",
    "coupon_period_rate",
    "interest_start_date",
    "day_count",
    "coupon_schedule",
    "loyalty_bonus",
)
#: The voice whose history gives a floating coupon (PF-D46).
HISTORY_KEY = "coupon_period_rate"
#: The ``error`` of an asset that does not exist, as the other asset reads write it.
ASSET_NOT_FOUND = "Asset not found"


@dataclass(frozen=True)
class AssetCoupons:
    """One asset's answer: its calendar and the rule it was counted from, or the voices it lacks, or ``error``.
    ``listed_from_first_price`` is the day the coupons are listed from when the first stored price decided it."""

    asset_id: int
    calendar: CouponCalendar | None = None
    rule: CouponRule | None = None
    missing: tuple[str, ...] = ()
    error: str | None = None
    listed_from_first_price: date | None = None


async def coupon_calendars(
    session: AsyncSession,
    asset_ids: Sequence[int],
    *,
    today: date,
    reference: date | None = None,
    known_since: Mapping[int, date] | None = None,
    from_first_price: bool = False,
) -> list[AssetCoupons]:
    """The calendar of every asset of ``asset_ids``, in that order (a repeated id answers twice).

    ``today`` decides what is past, ``reference`` («a», ``today`` when None) the next payment and the days.
    ``known_since`` gives, per asset, a day the bond is known to exist on (the first day it was held, PF-D44): read only
    without an interest start date. ``from_first_price`` lets the first stored price of an asset be that day (PF-D60), when
    the caller gives none: only a price older than ``reference`` and ``today`` counts, so it can lengthen the list, never
    shorten it; the prices are read once for the list. An asset that does not exist answers ``error``; one whose profile
    lacks the maturity (or the frequency of a coupon-paying bond) answers ``missing``.
    """
    asked = list(dict.fromkeys(asset_ids))
    if not asked:
        return []
    existing = set((await session.execute(select(Asset.id).where(Asset.id.in_(asked)))).scalars().all())
    found = [asset_id for asset_id in asked if asset_id in existing]
    voices = await current_rows_of(session, found, COUPON_KEYS)
    # The whole history of the period coupon up to today, one read for the list, never carried back before its first row
    histories = await read_steps(session, found, DateRangeModel(start=date.min, end=today), [HISTORY_KEY]) if found else {}
    rules = {asset_id: rule_of(asset_id, voices.get(asset_id, {}), histories.get(asset_id, {}).get(HISTORY_KEY, ())) for asset_id in found}
    given = known_since if known_since is not None else {}
    unanchored = [asset_id for asset_id, rule in rules.items() if rule.interest_start is None and asset_id not in given] if from_first_price else []
    default_start = today if reference is None else min(reference, today)
    older_prices = {asset_id: first for asset_id, first in (await first_price_days(session, unanchored)).items() if first < default_start}
    answers: dict[int, AssetCoupons] = {}
    for asset_id, rule in rules.items():
        since = given.get(asset_id, older_prices.get(asset_id))
        calendar = coupon_calendar(rule, today=today, reference=reference, known_since=since)
        if isinstance(calendar, CalendarUnavailable):
            answers[asset_id] = AssetCoupons(asset_id=asset_id, rule=rule, missing=calendar.missing)
        else:
            listed_from = None if calendar.past_known else older_prices.get(asset_id)
            answers[asset_id] = AssetCoupons(asset_id=asset_id, calendar=calendar, rule=rule, listed_from_first_price=listed_from)
    return [answers.get(asset_id, AssetCoupons(asset_id=asset_id, error=ASSET_NOT_FOUND)) for asset_id in asset_ids]


def rule_of(asset_id: int, voices: Mapping[str, ProfileRow], history: Sequence[ProfileStep] = ()) -> CouponRule:
    """The ``CouponRule`` of one asset: its voices «now» and the steps of its period-coupon history."""

    def value(key: str) -> Any:
        row = voices.get(key)
        return row.value if row is not None else None

    return CouponRule(
        maturity=_date(asset_id, "maturity_date", value("maturity_date")),
        frequency=_choice(asset_id, "coupon_frequency", value("coupon_frequency")),
        coupon_type=_choice(asset_id, "coupon_type", value("coupon_type")),
        annual_rate=_decimal(asset_id, "coupon_rate", value("coupon_rate")),
        period_rate=_decimal(asset_id, "coupon_period_rate", value("coupon_period_rate")),
        interest_start=_date(asset_id, "interest_start_date", value("interest_start_date")),
        day_count=_choice(asset_id, "day_count", value("day_count")),
        schedule=_schedule(asset_id, value("coupon_schedule")),
        loyalty_bonus=_decimal(asset_id, "loyalty_bonus", value("loyalty_bonus")),
        period_rate_history=_history(asset_id, history),
    )


def _unreadable(asset_id: int, key: str, value: Any) -> None:
    """A stored value that is not its shape: absent for the calendar, and said in the log (never the value itself)."""
    logger.warning("Coupon calendar: unreadable profile value treated as absent", asset_id=asset_id, voice=key, value_type=type(value).__name__)


def _decimal(asset_id: int, key: str, value: Any) -> Decimal | None:
    if value is None:
        return None
    try:
        number = Decimal(str(value)) if isinstance(value, (str, int)) and not isinstance(value, bool) else None
    except InvalidOperation:
        number = None
    if number is None or not number.is_finite():
        _unreadable(asset_id, key, value)
        return None
    return number


def _date(asset_id: int, key: str, value: Any) -> date | None:
    if value is None:
        return None
    try:
        return date.fromisoformat(value) if isinstance(value, str) else None
    except ValueError:
        pass
    _unreadable(asset_id, key, value)
    return None


def _choice(asset_id: int, key: str, value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, str) and value in CATALOGUE[key].choices:
        return value
    _unreadable(asset_id, key, value)
    return None


def _schedule(asset_id: int, value: Any) -> tuple[RateStep, ...]:
    """The rows of ``coupon_schedule``; an unreadable table is no schedule (the calendar then names it as missing)."""
    if value is None:
        return ()
    steps: list[RateStep] = []
    for row in value if isinstance(value, list) else [None]:
        start = _date(asset_id, "coupon_schedule", row.get("from")) if isinstance(row, dict) else None
        end = _date(asset_id, "coupon_schedule", row.get("to")) if isinstance(row, dict) else None
        rate = _decimal(asset_id, "coupon_schedule", row.get("rate")) if isinstance(row, dict) else None
        if start is None or end is None or rate is None:
            _unreadable(asset_id, "coupon_schedule", value)
            return ()
        steps.append(RateStep(start=start, end=end, rate=rate))
    return tuple(steps)


def _history(asset_id: int, steps: Sequence[ProfileStep]) -> tuple[RatePoint, ...]:
    """The steps of the period coupon as points; a step left empty on purpose (or unreadable) gives no point."""
    points: list[RatePoint] = []
    for step in steps:
        rate = _decimal(asset_id, HISTORY_KEY, step.value)
        if rate is not None:
            points.append(RatePoint(date=step.date, through=step.through, value=rate))
    return tuple(points)
