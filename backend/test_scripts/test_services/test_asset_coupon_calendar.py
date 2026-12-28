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
j. ``from_first_price`` (PF-C7): without an interest start date the coupons start from the asset's first stored price,
   when it is older than the earlier of ``reference`` and ``today``, and ``listed_from_first_price`` is that day. No
   price, a price on that day or later, an interest start date, a ``known_since`` of the asset, or a bond with no
   periodic coupon: the answer is the one without the switch, the field None. The prices are read once for the list, and
   only when needed. The route turns the switch on.

Every database is a private SQLite file under ``tmp_path`` built with ``SQLModel.metadata.create_all`` (aiosqlite,
NullPool), seeded through the ``AssetProfileUpdate`` model; every day is passed in, no clock, no server. Amounts are
per 100 of nominal; the figures are invented round numbers (maturity 2030-07-15, today 2026-12-15, so the coupons fall
on 15 January and 15 July; the bonds of j mature on 2030-03-01, so theirs fall on 1 March and 1 September). One
exception: the route of j reads the server's clock, so its past is judged on the answer's ``today``.
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator, Iterator
from contextlib import contextmanager
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
import pytest_asyncio
from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from backend.app.api.v1.assets.coupons import query_coupons
from backend.app.db.base import SQLModel  # imports every model
from backend.app.db.models import Asset, AssetProfileUpdate, AssetType, PriceHistory, User
from backend.app.schemas.assets.coupons import FACouponQueryRequest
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


# =============================================================================
# j. from_first_price (PF-C7): without an interest start date, the past starts from the first stored price
# =============================================================================

#: The maturity of the bonds below: coupons on 1 March and 1 September.
MATURITY_MARCH = D("2030-03-01")
FIRST_PRICE = D("2022-06-10")


async def _march_bond(engine: AsyncEngine, name: str = "Invented bond March 2030", **voices: Any) -> int:
    return await _bond(engine, name, **{"maturity_date": MATURITY_MARCH.isoformat(), **voices})


async def _prices(engine: AsyncEngine, asset_id: int, *rows: tuple[str, str]) -> None:
    """One stored price for each ``(day, source)``, inserted in the order given."""
    async with AsyncSession(engine, expire_on_commit=False) as session:
        for day, source in rows:
            session.add(PriceHistory(asset_id=asset_id, date=D(day), close=Decimal("98.5"), currency="EUR", source_plugin_key=source))
            await session.flush()
        await session.commit()


def _march_days(first: str) -> list[date]:
    """The payment days of a ``_march_bond`` from ``first`` (a 1 March or a 1 September) to its maturity."""
    days = [date(year, month, 1) for year in range(D(first).year, MATURITY_MARCH.year + 1) for month in (3, 9)]
    return [day for day in days if D(first) <= day <= MATURITY_MARCH]


def _pay_days(answer: AssetCoupons) -> list[date]:
    return [coupon.pay_date for coupon in _coupons(answer)]


@contextmanager
def _statements(engine: AsyncEngine) -> Iterator[list[str]]:
    """Every statement ``engine`` runs inside the block."""
    seen: list[str] = []

    def _record(connection, cursor, statement, parameters, context, executemany):  # noqa: ARG001 - the listener's signature
        seen.append(statement)

    event.listen(engine.sync_engine, "before_cursor_execute", _record)
    try:
        yield seen
    finally:
        event.remove(engine.sync_engine, "before_cursor_execute", _record)


def _price_reads(statements: list[str]) -> list[str]:
    assert statements, "barrier: the listener saw the reads"
    return [statement for statement in statements if "price_history" in statement.lower()]


async def test_the_coupons_start_from_the_first_stored_price(engine):
    asset_id = await _march_bond(engine)
    # The oldest row is neither the first nor the last inserted, and it is the only one of its source
    await _prices(engine, asset_id, ("2024-05-02", "yfinance"), ("2026-12-14", "yfinance"), (FIRST_PRICE.isoformat(), "MANUAL"), ("2022-09-20", "TEST"), ("2025-01-03", "yfinance"))

    answer = await _one(engine, asset_id, reference=TODAY, from_first_price=True)

    assert _pay_days(answer) == _march_days("2022-09-01"), "from the first coupon paid on or after the oldest price, whatever its source"
    assert answer.listed_from_first_price == FIRST_PRICE
    assert answer.calendar is not None and not answer.calendar.past_known, "a price is no interest start date"
    assert answer.calendar.next_payment == D("2027-03-01")
    assert all(coupon.is_past == (coupon.pay_date < TODAY) for coupon in _coupons(answer))


async def test_without_a_price_the_answer_is_the_one_without_the_switch(engine):
    asset_id = await _march_bond(engine)
    other = await _march_bond(engine, "The one with prices")
    await _prices(engine, other, (FIRST_PRICE.isoformat(), "TEST"))

    without = await _one(engine, asset_id)
    answer = await _one(engine, asset_id, from_first_price=True)

    assert _pay_days(answer) == _march_days("2027-03-01"), "from today: another asset's price is not its own"
    assert answer.calendar == without.calendar
    assert answer.listed_from_first_price is None


@pytest.mark.parametrize("first_price", [pytest.param("2026-12-14", id="yesterday"), pytest.param("2026-06-15", id="on-the-reference")])
async def test_a_first_price_not_older_than_the_reference_does_not_shorten_the_list(engine, first_price):
    """«a» is six months ago: the coupon of 1 September, between it and today, stays."""
    reference = D("2026-06-15")
    asset_id = await _march_bond(engine)
    await _prices(engine, asset_id, (first_price, "TEST"))

    without = await _one(engine, asset_id, reference=reference)
    answer = await _one(engine, asset_id, reference=reference, from_first_price=True)

    assert _pay_days(answer) == _march_days("2026-09-01")
    assert answer.calendar == without.calendar
    assert answer.listed_from_first_price is None


async def test_an_interest_start_date_wins_over_an_older_price(engine):
    asset_id = await _march_bond(engine, interest_start_date="2024-03-01")
    await _prices(engine, asset_id, (FIRST_PRICE.isoformat(), "TEST"))

    without = await _one(engine, asset_id)
    answer = await _one(engine, asset_id, from_first_price=True)

    assert _pay_days(answer) == _march_days("2024-09-01"), "the first coupon after the interest start"
    assert answer.calendar == without.calendar
    assert answer.calendar is not None and answer.calendar.past_known
    assert answer.listed_from_first_price is None


async def test_the_prices_are_read_once_for_the_whole_list(engine):
    bonds = [await _march_bond(engine, f"Bond {number}") for number in range(3)]
    for bond in bonds:
        await _prices(engine, bond, (FIRST_PRICE.isoformat(), "TEST"), ("2024-05-02", "TEST"))

    with _statements(engine) as statements:
        answers = await _calendars(engine, bonds, from_first_price=True)

    assert [answer.listed_from_first_price for answer in answers] == [FIRST_PRICE] * 3
    assert len(_price_reads(statements)) == 1, f"one grouped read for the list: {_price_reads(statements)}"


async def test_the_prices_are_not_read_when_every_bond_has_an_interest_start_date(engine):
    bonds = [await _march_bond(engine, f"Bond {number}", interest_start_date="2024-03-01") for number in range(3)]
    for bond in bonds:
        await _prices(engine, bond, (FIRST_PRICE.isoformat(), "TEST"))

    with _statements(engine) as statements:
        answers = await _calendars(engine, bonds, from_first_price=True)

    assert [_pay_days(answer)[0] for answer in answers] == [D("2024-09-01")] * 3
    assert _price_reads(statements) == []


async def test_without_the_switch_the_prices_are_not_read(engine):
    asset_id = await _march_bond(engine)
    await _prices(engine, asset_id, (FIRST_PRICE.isoformat(), "TEST"))

    with _statements(engine) as statements:
        answer = await _one(engine, asset_id)

    assert _pay_days(answer) == _march_days("2027-03-01"), "off by default: from today"
    assert _price_reads(statements) == []


async def test_each_asset_starts_from_its_own_first_price(engine):
    older = await _march_bond(engine, "Prices since 2022")
    newer = await _march_bond(engine, "Prices since a coupon day of 2024")
    unpriced = await _march_bond(engine, "No price")
    started = await _march_bond(engine, "Interest start", interest_start_date="2025-03-01")
    await _prices(engine, newer, ("2024-03-01", "TEST"), ("2026-11-02", "TEST"))
    await _prices(engine, older, ("2025-07-07", "TEST"), (FIRST_PRICE.isoformat(), "TEST"))
    await _prices(engine, started, ("2021-01-04", "TEST"))

    answers = await _calendars(engine, [newer, unpriced, older, started], from_first_price=True)

    assert [_pay_days(answer)[0] for answer in answers] == [D("2024-03-01"), D("2027-03-01"), D("2022-09-01"), D("2025-09-01")], "a coupon paid on the day of the first price is listed"
    assert [answer.listed_from_first_price for answer in answers] == [D("2024-03-01"), None, FIRST_PRICE, None]


async def test_known_since_of_an_asset_wins_over_its_price(engine):
    later = await _march_bond(engine, "Known since after its first price")
    earlier = await _march_bond(engine, "Known since before its first price")
    priced = await _march_bond(engine, "Not in known_since")
    for bond in (later, earlier, priced):
        await _prices(engine, bond, (FIRST_PRICE.isoformat(), "TEST"))

    answers = await _calendars(engine, [later, earlier, priced], known_since={later: D("2025-01-10"), earlier: D("2021-01-10")}, from_first_price=True)

    assert [_pay_days(answer)[0] for answer in answers] == [D("2025-03-01"), D("2021-03-01"), D("2022-09-01")]
    assert [answer.listed_from_first_price for answer in answers] == [None, None, FIRST_PRICE]


@pytest.mark.parametrize(
    "voices",
    [
        pytest.param({"coupon_type": "zero_coupon", "coupon_frequency": None}, id="zero-coupon"),
        pytest.param({"coupon_type": "zero_coupon"}, id="zero-coupon-with-a-frequency"),
        pytest.param({"coupon_frequency": "at_maturity"}, id="at-maturity"),
    ],
)
async def test_a_bond_without_periodic_coupons_has_nothing_listed_from_its_price(engine, voices):
    asset_id = await _march_bond(engine, **voices)
    await _prices(engine, asset_id, (FIRST_PRICE.isoformat(), "TEST"))

    without = await _one(engine, asset_id)
    answer = await _one(engine, asset_id, from_first_price=True)

    assert answer.calendar is not None and [occurrence.kind for occurrence in answer.calendar.occurrences] == [PaymentKind.REDEMPTION]
    assert answer.calendar == without.calendar
    assert answer.calendar.past_known, "no past coupon is missing: it pays none"
    assert answer.listed_from_first_price is None


async def test_the_route_starts_from_the_first_price_and_answers_its_day(engine):
    """``query_coupons`` called in process on the private database (no login, no server): the switch is on."""
    priced = await _march_bond(engine, "Priced")
    unpriced = await _march_bond(engine, "Unpriced")
    await _prices(engine, priced, ("2024-05-02", "TEST"), (FIRST_PRICE.isoformat(), "MANUAL"))
    nobody = User(username="pfc7", email="pfc7@test.com", hashed_password="unused")

    async with AsyncSession(engine) as session:
        response = await query_coupons(FACouponQueryRequest(asset_ids=[priced, unpriced]), session, nobody)

    assert response.reference == response.today > D("2022-09-01"), "barrier: the coupon expected below is past"
    with_price, without_price = (item.calendar for item in response.items)
    assert with_price is not None and without_price is not None
    assert with_price.occurrences[0].pay_date == D("2022-09-01") and with_price.occurrences[0].is_past
    assert with_price.listed_from_first_price == FIRST_PRICE and not with_price.past_known
    assert not any(occurrence.is_past for occurrence in without_price.occurrences if occurrence.kind is PaymentKind.COUPON), "no price: from today"
    assert without_price.listed_from_first_price is None
