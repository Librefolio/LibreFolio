"""The coupon calendar of a list of assets (PF-C2): ``backend/app/services/assets/coupons.py``.

The contract is the module's docstring. Pinned here:

a. One call answers a list in the order asked: a full fixed rule gives its calendar, a profile without maturity answers
   ``missing == ("maturity_date",)`` (no calendar), an asset that does not exist answers ``error`` «Asset not found».
b. The profile is read once for the whole list: a list of 3 bonds issues as many statements as a list of 1.
c. The rule is what the profile says now: a rule changed by hand changes the next calendar, and a read stores nothing.
d. A floating coupon takes its amount from the history of ``coupon_period_rate`` (the row's ``read_on`` inside the
   coupon's period, value × 100); a coupon with no point inside its period is a date only.
e. A fixed rate read after a past coupon still applies to it (the rule is today's, not the one of the day).
f. ``reference`` decides the next payment and the days, ``today`` what is past: a coupon between the two is both.
g. ``known_since`` (per asset) starts the coupons without an interest start date.
h. A step-up schedule gives each coupon the amount of its step (rate ÷ coupons a year × 100).
i. A stored value that cannot be read as its shape is treated as absent: the calendar names the voice, no exception.

Every database is a private SQLite file under ``tmp_path`` built with ``SQLModel.metadata.create_all`` (aiosqlite,
NullPool), seeded through the ``AssetProfileUpdate`` model; every day is passed in, no clock, no server. Amounts are
per 100 of nominal; the figures are invented round numbers (maturity 2030-07-15, today 2026-12-15, so the coupons fall
on 15 January and 15 July).

Red until PF-C2: ``coupon_calendars`` raises ``NotImplementedError``; each test fails on it, never at collection.
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
import pytest_asyncio
from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from backend.app.db.base import SQLModel  # imports every model
from backend.app.db.models import Asset, AssetProfileUpdate, AssetType
from backend.app.services.assets.coupons import AssetCoupons, coupon_calendars
from backend.app.services.financial_math.coupon_calendar import CouponCertainty, PaymentKind

pytestmark = pytest.mark.asyncio

D = date.fromisoformat

TODAY = D("2026-12-15")
MATURITY = D("2030-07-15")
#: An id no private database of a few rows reaches.
NEVER_AN_ASSET = 987_654_321
SOURCE = "justetf"


# =============================================================================
# FIXTURES AND HELPERS
# =============================================================================


@pytest_asyncio.fixture
async def engine(tmp_path: Path) -> AsyncIterator[AsyncEngine]:
    """A private SQLite file under tmp_path with the whole ORM schema, disposed at teardown."""
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'asset_coupon_calendar.db'}", poolclass=NullPool)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)
        yield engine
    finally:
        await engine.dispose()


async def _asset(engine: AsyncEngine, name: str = "Invented bond 2030") -> int:
    async with AsyncSession(engine, expire_on_commit=False) as session:
        asset = Asset(display_name=name, currency="EUR", asset_type=AssetType.BOND)
        session.add(asset)
        await session.commit()
    return int(asset.id)


async def _seed(engine: AsyncEngine, asset_id: int, key: str, value: Any, read_on: date = D("2026-01-02"), *, raw_text: str | None = None) -> int:
    """One profile row as the model writes it: ``value`` as JSON text (``raw_text``: that text, verbatim)."""
    stored = raw_text if raw_text is not None else json.dumps(value)
    async with AsyncSession(engine, expire_on_commit=False) as session:
        row = AssetProfileUpdate(asset_id=asset_id, key=key, value=stored, source=SOURCE, user_id=None, read_on=read_on, source_date=None)
        session.add(row)
        await session.commit()
    return int(row.id)


async def _bond(engine: AsyncEngine, name: str = "Invented bond 2030", *, rate: str | None = "0.035", **voices: Any) -> int:
    """A semiannual fixed bond maturing on ``MATURITY``; ``voices`` add or replace voices, ``rate`` None leaves the rate out."""
    asset_id = await _asset(engine, name)
    values: dict[str, Any] = {"maturity_date": MATURITY.isoformat(), "coupon_frequency": "semiannual", "coupon_type": "fixed"}
    if rate is not None:
        values["coupon_rate"] = rate
    values.update(voices)
    for key, value in values.items():
        if value is not None:
            await _seed(engine, asset_id, key, value)
    return asset_id


async def _calendars(engine: AsyncEngine, asset_ids: list[int], **arguments: Any) -> list[AssetCoupons]:
    arguments.setdefault("today", TODAY)
    async with AsyncSession(engine) as session:
        return await coupon_calendars(session, asset_ids, **arguments)


async def _one(engine: AsyncEngine, asset_id: int, **arguments: Any) -> AssetCoupons:
    (answer,) = await _calendars(engine, [asset_id], **arguments)
    assert answer.asset_id == asset_id
    return answer


def _coupons(answer: AssetCoupons) -> list:
    assert answer.error is None and answer.calendar is not None, f"a calendar was expected: {answer}"
    return [occurrence for occurrence in answer.calendar.occurrences if occurrence.kind is PaymentKind.COUPON]


async def _row_count(engine: AsyncEngine) -> int:
    async with AsyncSession(engine) as session:
        return int((await session.execute(text("SELECT COUNT(*) FROM asset_profile_updates"))).scalar_one())


# =============================================================================
# a. one call, three outcomes, in order
# =============================================================================


async def test_three_assets_answer_a_calendar_a_missing_voice_and_an_error_in_request_order(engine):
    full = await _bond(engine, "Full rule")
    no_maturity = await _asset(engine, "No maturity")
    await _seed(engine, no_maturity, "coupon_frequency", "semiannual")

    answers = await _calendars(engine, [NEVER_AN_ASSET, full, no_maturity])

    assert [answer.asset_id for answer in answers] == [NEVER_AN_ASSET, full, no_maturity], "one answer per asset, in the order asked"
    absent, complete, incomplete = answers
    assert absent.error == "Asset not found" and absent.calendar is None
    assert complete.error is None and complete.missing == ()
    assert complete.calendar is not None and complete.rule is not None
    assert complete.rule.maturity == MATURITY and complete.rule.frequency == "semiannual" and complete.rule.annual_rate == Decimal("0.035")
    coupons = _coupons(complete)
    assert coupons and {coupon.amount_per_100 for coupon in coupons} == {Decimal("1.75")}, "3.5 % a year paid twice: 1.75 per 100"
    assert all(coupon.certainty is CouponCertainty.CERTAIN for coupon in coupons)
    assert complete.calendar.next_payment == D("2027-01-15")
    assert incomplete.error is None and incomplete.calendar is None
    assert incomplete.missing == ("maturity_date",)


# =============================================================================
# b. one read of the profile for the whole list
# =============================================================================


async def test_the_profile_is_read_once_for_the_whole_list(engine):
    bonds = [await _bond(engine, f"Bond {number}") for number in range(3)]
    statements: list[str] = []

    def _count(connection, cursor, statement, parameters, context, executemany):  # noqa: ARG001 - the listener's signature
        statements.append(statement)

    event.listen(engine.sync_engine, "before_cursor_execute", _count)
    try:
        answer = await _calendars(engine, bonds[:1])
        for_one = len(statements)
        statements.clear()
        answers = await _calendars(engine, bonds)
        for_three = len(statements)
    finally:
        event.remove(engine.sync_engine, "before_cursor_execute", _count)

    assert [item.asset_id for item in answer] == bonds[:1] and [item.asset_id for item in answers] == bonds
    assert for_one > 0, "barrier: the listener saw the reads"
    assert for_three == for_one, f"statements for 1 bond: {for_one}, for 3 bonds: {for_three}"


# =============================================================================
# c. the rule changed by hand, and the read stores nothing
# =============================================================================


async def test_a_rule_changed_by_hand_changes_the_next_calendar_and_a_read_stores_nothing(engine):
    asset_id = await _bond(engine)
    rows_before = await _row_count(engine)

    first = await _one(engine, asset_id)
    assert {coupon.amount_per_100 for coupon in _coupons(first)} == {Decimal("1.75")}
    assert await _row_count(engine) == rows_before, "a read stores nothing"

    await _seed(engine, asset_id, "coupon_rate", "0.05", read_on=D("2026-12-01"))
    rows_after_edit = await _row_count(engine)
    second = await _one(engine, asset_id)

    assert {coupon.amount_per_100 for coupon in _coupons(second)} == {Decimal("2.5")}, "the newest row of the voice is the rule"
    assert second.rule is not None and second.rule.annual_rate == Decimal("0.05")
    assert await _row_count(engine) == rows_after_edit, "a read stores nothing"


# =============================================================================
# d. a floating coupon reads the history of the period rate
# =============================================================================


async def test_a_floating_coupon_takes_its_amount_from_the_period_rate_history(engine):
    asset_id = await _bond(engine, rate=None, coupon_type="floating", interest_start_date="2026-01-15")
    await _seed(engine, asset_id, "coupon_period_rate", "0.021", read_on=D("2026-03-10"))

    answer = await _one(engine, asset_id)

    by_day = {coupon.pay_date: coupon for coupon in _coupons(answer)}
    past = by_day[D("2026-07-15")]
    assert (past.period_start, past.period_end) == (D("2026-01-15"), D("2026-07-15"))
    assert past.is_past and past.certainty is CouponCertainty.CERTAIN
    assert past.amount_per_100 == Decimal("2.1"), "the value of the point inside the period, × 100"
    later = by_day[D("2027-01-15")]
    assert later.certainty is CouponCertainty.DATE_ONLY and later.amount_per_100 is None, "no point inside its period: a date only"
    assert answer.calendar is not None and answer.calendar.past_known
    assert answer.calendar.amounts_missing == (), "a floating type waits for the history, not for a voice"


async def test_a_floating_coupon_equal_to_the_one_before_stays_a_date_only(engine):
    """PF-D53 (designer, 15/12): wanted, not a gap. A value of the period before still in force cannot say «the coupon is
    the same» from «nobody read it again»; «da fissare» is never wrong. The store keeps one row while a value does not
    change and merges equal neighbouring rows, so a second equal reading adds no point inside the next period."""
    asset_id = await _bond(engine, rate=None, coupon_type="floating", interest_start_date="2025-07-15")
    await _seed(engine, asset_id, "coupon_period_rate", "0.021", read_on=D("2025-09-01"))
    await _seed(engine, asset_id, "coupon_period_rate", "0.021", read_on=D("2026-03-10"))  # the same value read again

    answer = await _one(engine, asset_id)

    by_day = {coupon.pay_date: coupon for coupon in _coupons(answer)}
    first = by_day[D("2026-01-15")]
    assert first.certainty is CouponCertainty.CERTAIN and first.amount_per_100 == Decimal("2.1")
    second = by_day[D("2026-07-15")]
    assert second.is_past
    assert second.certainty is CouponCertainty.DATE_ONLY and second.amount_per_100 is None, "one point for two periods: the second is a date only (PF-D53)"


# =============================================================================
# e. a fixed rate read after a past coupon still applies to it
# =============================================================================


async def test_a_fixed_rate_read_after_a_past_coupon_still_applies_to_it(engine):
    asset_id = await _bond(engine, rate=None, interest_start_date="2026-01-15")
    await _seed(engine, asset_id, "coupon_rate", "0.035", read_on=D("2026-12-01"))

    answer = await _one(engine, asset_id)

    past = next(coupon for coupon in _coupons(answer) if coupon.pay_date == D("2026-07-15"))
    assert past.is_past and past.certainty is CouponCertainty.CERTAIN
    assert past.amount_per_100 == Decimal("1.75"), "the rule is what the profile says today, whatever the day of the row"


# =============================================================================
# f. reference and today
# =============================================================================


async def test_the_reference_decides_the_next_payment_and_the_days_today_decides_what_is_past(engine):
    asset_id = await _bond(engine)
    reference = D("2026-06-15")

    answer = await _one(engine, asset_id, reference=reference)

    calendar = answer.calendar
    assert calendar is not None
    assert calendar.next_payment == D("2026-07-15"), "the first payment on or after the reference"
    first = calendar.occurrences[0]
    assert first.pay_date == D("2026-07-15") and first.is_past, "between the reference and today: the next payment and past"
    assert first.days_from_reference == 30
    assert all(occurrence.days_from_reference == (occurrence.pay_date - reference).days for occurrence in calendar.occurrences)
    assert all(occurrence.is_past == (occurrence.pay_date < TODAY) for occurrence in calendar.occurrences)
    assert calendar.remaining == len({occurrence.pay_date for occurrence in calendar.occurrences if occurrence.pay_date >= reference})


# =============================================================================
# g. known_since, per asset
# =============================================================================


async def test_known_since_starts_the_coupons_of_its_asset_when_there_is_no_interest_start_date(engine):
    held = await _bond(engine, "Held since January")
    other = await _bond(engine, "Not held")

    answers = await _calendars(engine, [held, other], known_since={held: D("2026-01-01")})

    first_held, first_other = (_coupons(answer)[0] for answer in answers)
    assert first_held.pay_date == D("2026-01-15"), "the first paid on or after known_since"
    assert first_other.pay_date == D("2027-01-15"), "without known_since: from today"
    assert answers[0].calendar is not None and not answers[0].calendar.past_known


# =============================================================================
# h. a step-up schedule
# =============================================================================


async def test_a_step_up_schedule_gives_each_coupon_the_amount_of_its_step(engine):
    schedule = [
        {"from": "2026-01-15", "to": "2027-12-31", "rate": "0.02"},
        {"from": "2028-01-01", "to": "2030-12-31", "rate": "0.04"},
    ]
    asset_id = await _bond(engine, rate=None, coupon_type="step_up", interest_start_date="2026-01-15", coupon_schedule=schedule)

    answer = await _one(engine, asset_id)

    coupons = _coupons(answer)
    assert coupons and answer.calendar is not None and answer.calendar.amounts_missing == ()
    for coupon in coupons:
        expected = Decimal("1") if coupon.pay_date < D("2028-01-01") else Decimal("2")
        assert coupon.amount_per_100 == expected, f"{coupon.pay_date}: rate ÷ 2 × 100 of its step"


# =============================================================================
# i. a corrupt stored value is absent
# =============================================================================


async def test_a_corrupt_stored_value_is_treated_as_absent(engine):
    asset_id = await _bond(engine, rate=None)
    await _seed(engine, asset_id, "coupon_rate", None, raw_text='"abc"')

    answer = await _one(engine, asset_id)

    assert answer.error is None and answer.calendar is not None
    assert answer.calendar.amounts_missing == ("coupon_rate",), "the voice cannot be read: named as missing, no number made up"
    assert all(coupon.certainty is CouponCertainty.DATE_ONLY and coupon.amount_per_100 is None for coupon in _coupons(answer))
    assert answer.rule is not None and answer.rule.annual_rate is None
