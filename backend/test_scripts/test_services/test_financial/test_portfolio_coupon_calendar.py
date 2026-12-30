"""
The bonds' coupon calendar, a section of the portfolio report (PF-C5, lot PF-C5 of release 1.5).

What it guards. ``get_report(include_coupon_calendar=True)`` answers ``coupon_calendar``: every bond of the chosen
brokers held on at least one day from «da» to today, its payment days (a day is the unit, PF-D55: coupon and loyalty
bonus together) with the state, the expected amount «per te» and the collected one, the redemption apart (no state, never
matched, in no total), the stretches held, and the totals by month, «Incassato nel periodo» and the next twelve months.
The service is ``services/portfolio/coupon_calendar.py``; the calculations are ``financial_math/coupon_calendar.py``'s.

Two kinds of test, one private SQLite file under ``tmp_path`` for each (the app schema, NullPool, disposed after):

- **the service called directly** (``build_coupon_calendar``) with FIXED ``today``, ``date_from`` and ``date_to``: no
  clock. The world: a 4 % semiannual bond (2 per 100 a coupon, 400 on a nominal of 20 000) paying on the 15th of March
  and September, its interest start 15/03/2024, bought on 10/01/2025.
- **the report** (``get_report``), which reads the day itself: the cache tests (the key follows the data, the profile's
  coupon voices, the links to asset events), the engine counted once, the owner's share, and «the day after» with the
  report's ``date_type`` replaced by a frozen day (``get_report`` reads the clock only at its first line).

Plan tests: 1, 3-9, 13-22 (service), 2, 10-12 (report). Test 2 is a STOP condition and must already pass: if the engine
did not value 10 000 of nominal at 98.50 as 9 850, a bond's quantity would not be its nominal and the lot returns to the
designer.

The months say «not recorded» apart (GR-7a, ``TestTheMonthsNotRecorded``): a day not collected is ``not_recorded`` when it is
before the true today, ``expected`` from today on, and «a» decides nothing. Each month's ``total`` (GR-7b, GR-D19) is its
three amounts in one figure, 0 on an empty month.

The loyalty bonus «per te» (PF-C8, ``TestTheLoyaltyBonus``): only on the nominal kept from the interest start, which its
part carries (``nominal``); a late purchase has no right, and that is a zero, so the last coupon stays in the month's bar
and in the next twelve months; without the interest start the day is its coupon and ``amounts_missing`` names
``loyalty_interest_start``; the brokers chosen and the owner's share decide the moves read.

Isolation: PURE with respect to the lane — no lane database, no server, no network; the L2, WAC and engine blob caches
(process-global) are emptied before and after each test. No sleep, no wall-clock assertion.

Runs in ``./dev.py test services roi-fifo-utils`` (the runner collects the whole ``test_financial/`` directory); alone:
``./dev.py test services portfolio-coupon-calendar``.
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from typing import NamedTuple
from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

import backend.app.services.financial_math.portfolio.engine as portfolio_engine_module
from backend.app.db.base import SQLModel  # every model, for create_all
from backend.app.db.models import Asset, AssetEvent, AssetEventType, AssetProfileUpdate, AssetType, Broker, BrokerUserAccess, FxRate, PriceHistory, Transaction, TransactionType, User, UserRole
from backend.app.schemas.common import OpenDateRangeModel
from backend.app.schemas.portfolio.coupon_calendar import PortfolioCouponBond, PortfolioCouponCalendar, PortfolioCouponMonth, PortfolioCouponPart, PortfolioCouponPaymentDay
from backend.app.schemas.portfolio.report import PortfolioReportQuery, PortfolioReportResponse
from backend.app.services.assets.coupons import coupon_calendars
from backend.app.services.assets.profile.catalogue import normalize_value
from backend.app.services.financial_math.coupon_calendar import CouponStatus, PaymentKind
from backend.app.services.portfolio import report as report_module
from backend.app.services.portfolio import wac as wac_module
from backend.app.services.portfolio.coupon_calendar import build_coupon_calendar, linked_event_days
from backend.app.services.portfolio.portfolio_service import PortfolioService

EUR = "EUR"
ZERO = Decimal("0")
ONE = Decimal("1")
NOMINAL = Decimal("20000")
COUPON = Decimal("400")  # 4 % a year, two coupons: 2 per 100, on 20 000

# the direct world, all fixed
TODAY = date(2026, 6, 20)
MATURITY = date(2028, 3, 15)
INTEREST_START = date(2024, 3, 15)
BUY_DAY = date(2025, 1, 10)
FROM = date(2025, 6, 20)  # «da»
A_PAST = date(2025, 12, 20)  # an «a» six months before today

C_2025_09 = date(2025, 9, 15)
C_2026_03 = date(2026, 3, 15)
C_2026_09 = date(2026, 9, 15)


def _clear_portfolio_caches() -> None:
    for cache in (report_module._portfolio_l2_cache, wac_module._wac_cache, portfolio_engine_module._portfolio_blob_cache):
        cache.clear()


@pytest.fixture(autouse=True)
def no_cached_portfolio():
    _clear_portfolio_caches()
    yield
    _clear_portfolio_caches()


# =============================================================================
# THE WORLD: a private SQLite file, a user, two brokers, bonds and rows
# =============================================================================


@dataclass(frozen=True)
class _World:
    engine: AsyncEngine
    user_id: int
    broker_a: int
    broker_b: int


class Row(NamedTuple):
    """One transaction to write: ``key`` names it (parents and event days refer to it)."""

    key: str
    asset_id: int | None
    type: TransactionType
    day: date
    quantity: Decimal
    amount: Decimal
    currency: str = EUR
    parent: str | None = None
    event_id: int | None = None


def buy(key: str, asset_id: int, day: date = BUY_DAY, nominal: Decimal = NOMINAL, currency: str = EUR) -> Row:
    return Row(key, asset_id, TransactionType.BUY, day, nominal, -nominal, currency)


def sell(key: str, asset_id: int, day: date, nominal: Decimal = NOMINAL, currency: str = EUR) -> Row:
    return Row(key, asset_id, TransactionType.SELL, day, -nominal, nominal, currency)


def interest(key: str, asset_id: int, day: date, amount: str, currency: str = EUR, event_id: int | None = None) -> Row:
    return Row(key, asset_id, TransactionType.INTEREST, day, ZERO, Decimal(amount), currency, None, event_id)


def tax(key: str, asset_id: int, day: date, amount: str, parent: str, currency: str = EUR) -> Row:
    return Row(key, asset_id, TransactionType.TAX, day, ZERO, Decimal(amount), currency, parent)


@asynccontextmanager
async def _world(directory: Path, *, share: str = "1") -> AsyncIterator[_World]:
    """A user owning broker A (at ``share``) and broker B (whole), each with a DEPOSIT (a row that is no bond's)."""
    engine = create_async_engine(f"sqlite+aiosqlite:///{directory / 'coupon_calendar.sqlite'}", poolclass=NullPool)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)
        tag = uuid4().hex[:12]
        async with AsyncSession(engine, expire_on_commit=False) as session:
            user = User(username=f"pfc5_{tag}", email=f"pfc5_{tag}@test.com", hashed_password="fakehash", is_active=True)
            broker_a = Broker(name=f"PFC5 A {tag}", allow_cash_overdraft=True)
            broker_b = Broker(name=f"PFC5 B {tag}", allow_cash_overdraft=True)
            session.add_all([user, broker_a, broker_b])
            await session.flush()
            session.add_all(
                [
                    BrokerUserAccess(broker_id=broker_a.id, user_id=user.id, role=UserRole.OWNER, share_percentage=Decimal(share)),
                    BrokerUserAccess(broker_id=broker_b.id, user_id=user.id, role=UserRole.OWNER, share_percentage=ONE),
                    Transaction(broker_id=broker_a.id, asset_id=None, type=TransactionType.DEPOSIT, date=date(2024, 12, 1), quantity=ZERO, amount=Decimal("100000"), currency=EUR),
                    Transaction(broker_id=broker_b.id, asset_id=None, type=TransactionType.DEPOSIT, date=date(2024, 12, 1), quantity=ZERO, amount=Decimal("100000"), currency=EUR),
                ]
            )
            await session.commit()
            world = _World(engine=engine, user_id=user.id, broker_a=broker_a.id, broker_b=broker_b.id)
        yield world
    finally:
        await engine.dispose()


def _profile_row(asset_id: int, key: str, value: str, read_on: date = date(2024, 1, 1)) -> AssetProfileUpdate:
    return AssetProfileUpdate(asset_id=asset_id, key=key, value=json.dumps(normalize_value(key, value)), source="test", read_on=read_on)


async def _bond(
    world: _World,
    *,
    currency: str = EUR,
    quote_base: int = 100,
    maturity: date = MATURITY,
    interest_start: date | None = INTEREST_START,
    rate: str | None = "0.04",
    loyalty: str | None = None,
) -> int:
    """A bond (quote base 100 unless told) with a semiannual fixed coupon profile; the asset's id."""
    async with AsyncSession(world.engine, expire_on_commit=False) as session:
        asset = Asset(display_name=f"PFC5 bond {uuid4().hex[:10]}", currency=currency, asset_type=AssetType.BOND, quote_base_quantity=quote_base)
        session.add(asset)
        await session.flush()
        voices = [("maturity_date", maturity.isoformat()), ("coupon_frequency", "semiannual"), ("coupon_type", "fixed")]
        if rate is not None:
            voices.append(("coupon_rate", rate))
        if interest_start is not None:
            voices.append(("interest_start_date", interest_start.isoformat()))
        if loyalty is not None:
            voices.append(("loyalty_bonus", loyalty))
        session.add_all([_profile_row(asset.id, key, value) for key, value in voices])
        await session.commit()
        return asset.id


async def _write(world: _World, rows: Sequence[Row], *, broker: int | None = None) -> dict[str, int]:
    """Write ``rows`` in order (a parent before the charge that points at it); their ids by key."""
    ids: dict[str, int] = {}
    async with AsyncSession(world.engine, expire_on_commit=False) as session:
        for row in rows:
            tx = Transaction(
                broker_id=broker or world.broker_a,
                asset_id=row.asset_id,
                type=row.type,
                date=row.day,
                quantity=row.quantity,
                amount=row.amount,
                currency=row.currency,
                parent_transaction_id=ids[row.parent] if row.parent else None,
                asset_event_id=row.event_id,
            )
            session.add(tx)
            await session.flush()
            ids[row.key] = tx.id
        await session.commit()
    return ids


async def _rates(world: _World, rows: Sequence[tuple[date, str]], *, base: str = "EUR", quote: str = "USD") -> None:
    """Daily rates of one pair (1 base = rate × quote, base < quote alphabetically)."""
    async with AsyncSession(world.engine, expire_on_commit=False) as session:
        session.add_all([FxRate(date=day, base=base, quote=quote, rate=Decimal(rate), source="TEST") for day, rate in rows])
        await session.commit()


async def _calendar(
    world: _World,
    *,
    date_from: date | None = FROM,
    date_to: date = TODAY,
    today: date = TODAY,
    brokers: Sequence[int] | None = None,
    shares: dict[int, Decimal] | None = None,
    event_days: dict[int, date] | None = None,
    report_currency: str = EUR,
) -> PortfolioCouponCalendar:
    """The section for the transactions of ``brokers`` (broker A by default), every date, at ``shares`` (whole)."""
    chosen = list(brokers) if brokers is not None else [world.broker_a]
    async with AsyncSession(world.engine, expire_on_commit=False) as session:
        scope = list((await session.execute(select(Transaction).where(Transaction.broker_id.in_(chosen)).order_by(Transaction.date, Transaction.id))).scalars().all())
        return await build_coupon_calendar(
            session,
            scope_transactions=scope,
            shares=shares if shares is not None else dict.fromkeys(chosen, ONE),
            event_days=event_days or {},
            date_from=date_from,
            date_to=date_to,
            today=today,
            report_currency=report_currency,
        )


def _bond_of(calendar: PortfolioCouponCalendar, asset_id: int) -> PortfolioCouponBond:
    found = [bond for bond in calendar.bonds if bond.asset_id == asset_id]
    assert found, f"bond {asset_id} not in the section: {[bond.asset_id for bond in calendar.bonds]}"
    return found[0]


def _day(bond: PortfolioCouponBond, pay_date: date) -> PortfolioCouponPaymentDay:
    found = [day for day in bond.payment_days if day.pay_date == pay_date]
    assert found, f"no payment day {pay_date} among {[day.pay_date.isoformat() for day in bond.payment_days]}"
    assert len(found) == 1, f"payment day {pay_date} listed {len(found)} times: the day is the unit (PF-D55)"
    return found[0]


# =============================================================================
# THE SERVICE, CALLED DIRECTLY
# =============================================================================


class TestTheHolderFigures:
    @pytest.mark.asyncio
    async def test_the_owners_share_halves_the_nominal_and_the_expected(self, tmp_path):
        """Plan test 1: a broker owned at 50 % with 20 000 of nominal expects on 10 000; the broker's own page (whole) on 20 000."""
        async with _world(tmp_path, share="0.5") as world:
            asset = await _bond(world)
            await _write(world, [buy("buy", asset)])
            half = await _calendar(world, shares={world.broker_a: Decimal("0.5")})
            whole = await _calendar(world, shares={world.broker_a: ONE})
        coming = _day(_bond_of(half, asset), C_2026_09)
        assert (coming.nominal, coming.expected) == (Decimal("10000"), Decimal("200")), f"50 %: {coming.nominal} / {coming.expected}"
        coming_whole = _day(_bond_of(whole, asset), C_2026_09)
        assert (coming_whole.nominal, coming_whole.expected) == (NOMINAL, COUPON), f"whole: {coming_whole.nominal} / {coming_whole.expected}"

    @pytest.mark.asyncio
    async def test_coupons_after_a_and_before_today_are_collected_with_positive_days(self, tmp_path):
        """Plan test 3: period a year ago to six months ago; the coupons after «a», incomed, are `collected` at the true amount."""
        async with _world(tmp_path) as world:
            asset = await _bond(world)
            await _write(world, [buy("buy", asset), interest("i1", asset, date(2025, 9, 17), "400"), interest("i2", asset, date(2026, 3, 17), "400")])
            calendar = await _calendar(world, date_from=FROM, date_to=A_PAST)
        bond = _bond_of(calendar, asset)
        after_a = _day(bond, C_2026_03)
        assert after_a.status == CouponStatus.COLLECTED
        assert after_a.collected == COUPON
        assert after_a.is_past
        assert after_a.days_from_reference == (C_2026_03 - A_PAST).days > 0, "«a» is the reference of the days: after it they are positive"
        assert _day(bond, C_2025_09).days_from_reference < 0
        assert min(day.pay_date for day in bond.payment_days) >= FROM, "the coupons before «da» are not in the answer"

    @pytest.mark.asyncio
    async def test_a_past_coupon_without_income_is_not_recorded_with_its_expected(self, tmp_path):
        """Plan test 4."""
        async with _world(tmp_path) as world:
            asset = await _bond(world)
            await _write(world, [buy("buy", asset)])
            calendar = await _calendar(world)
        late = _day(_bond_of(calendar, asset), C_2026_03)
        assert late.status == CouponStatus.NOT_RECORDED
        assert late.expected == COUPON
        assert late.collected is None
        assert _day(_bond_of(calendar, asset), C_2026_09).status == CouponStatus.EXPECTED

    @pytest.mark.asyncio
    async def test_a_bond_bought_after_a_is_there_from_its_purchase(self, tmp_path):
        """Plan test 5: bought three months ago, «a» six months ago: the bond is there, held from the purchase; the coupons before are not_held."""
        bought = date(2026, 3, 20)
        async with _world(tmp_path) as world:
            asset = await _bond(world)
            await _write(world, [buy("buy", asset, bought)])
            calendar = await _calendar(world, date_from=FROM, date_to=A_PAST)
        bond = _bond_of(calendar, asset)
        assert [(span.start, span.through, span.nominal) for span in bond.held] == [(bought, None, NOMINAL)]
        for pay_date in (C_2025_09, C_2026_03):
            before = _day(bond, pay_date)
            assert before.status == CouponStatus.NOT_HELD
            assert (before.expected, before.expected_report, before.collected) == (None, None, None)
        assert _day(bond, C_2026_09).expected == COUPON

    @pytest.mark.asyncio
    async def test_the_coupons_after_a_sale_are_not_held(self, tmp_path):
        """Plan test 6: a bond sold midway; the coupons after the sale are not_held, the one before is still the holder's."""
        async with _world(tmp_path) as world:
            asset = await _bond(world)
            await _write(world, [buy("buy", asset), sell("sell", asset, date(2025, 11, 10))])
            calendar = await _calendar(world)
        bond = _bond_of(calendar, asset)
        assert _day(bond, C_2025_09).status == CouponStatus.NOT_RECORDED
        for pay_date in (C_2026_03, C_2026_09):
            assert _day(bond, pay_date).status == CouponStatus.NOT_HELD
            assert _day(bond, pay_date).expected is None

    @pytest.mark.asyncio
    async def test_half_sold_leaves_the_rest_expecting_on_the_half(self, tmp_path):
        """Plan test 6 (the other reading): half sold, the coupons after are the holder's on the nominal left."""
        async with _world(tmp_path) as world:
            asset = await _bond(world)
            await _write(world, [buy("buy", asset), sell("half", asset, date(2025, 11, 10), Decimal("10000"))])
            calendar = await _calendar(world)
        bond = _bond_of(calendar, asset)
        assert _day(bond, C_2026_03).expected == Decimal("200"), "past: the nominal at the start of its day"
        coming = _day(bond, C_2026_09)
        assert (coming.status, coming.nominal, coming.expected) == (CouponStatus.EXPECTED, Decimal("10000"), Decimal("200"))

    @pytest.mark.asyncio
    async def test_before_da_nothing_counts_even_in_the_month_of_da(self, tmp_path):
        """Occurrences before «da» are dropped (known from the first day held, then cut): a coupon of the 15th with «da»
        on the 20th of the same month is not in that month, nor in the period; an unmatched income before «da» is not
        counted."""
        da = date(2025, 9, 20)
        async with _world(tmp_path) as world:
            asset = await _bond(world)
            await _write(world, [buy("buy", asset), interest("far", asset, date(2025, 6, 1), "50"), interest("sep", asset, date(2025, 9, 17), "400")])
            calendar = await _calendar(world, date_from=da)
        bond = _bond_of(calendar, asset)
        assert C_2025_09 not in {day.pay_date for day in bond.payment_days}
        september = next(month for month in calendar.months if (month.year, month.month) == (2025, 9))
        assert (september.collected, september.expected, september.unknown) == (ZERO, ZERO, 0)
        assert calendar.period_collected.gross == ZERO
        assert calendar.unmatched_income == 0, "the far income is before «da»"

    @pytest.mark.asyncio
    async def test_a_bond_sold_before_da_is_not_there(self, tmp_path):
        """PF-D30: a bond held only before «da» is not in the section."""
        async with _world(tmp_path) as world:
            asset = await _bond(world)
            await _write(world, [buy("buy", asset), sell("sell", asset, date(2025, 5, 1))])
            calendar = await _calendar(world)
        assert asset not in {bond.asset_id for bond in calendar.bonds}
        assert asset not in {item.asset_id for item in calendar.without_calendar}

    @pytest.mark.asyncio
    async def test_a_redemption_before_da_is_not_shown(self, tmp_path):
        """The redemption is cut by «da» like the payment days: a bond still on the books after its maturity (no
        redemption recorded) shows no redemption when «da» is after the maturity."""
        async with _world(tmp_path) as world:
            asset = await _bond(world, maturity=date(2025, 3, 15))
            await _write(world, [buy("buy", asset, day=date(2024, 6, 1))])
            calendar = await _calendar(world)
        bond = _bond_of(calendar, asset)
        assert bond.redemption is None and bond.payment_days == []

    @pytest.mark.asyncio
    async def test_a_bond_of_a_broker_outside_the_filter_is_not_there(self, tmp_path):
        """Plan test 7: a bond on a broker taken off the filter is never seen, not in the period and not after."""
        async with _world(tmp_path) as world:
            seen = await _bond(world)
            hidden = await _bond(world)
            await _write(world, [buy("seen", seen)])
            await _write(world, [buy("hidden", hidden), buy("hidden_later", hidden, date(2026, 4, 1))], broker=world.broker_b)
            calendar = await _calendar(world, date_from=FROM, date_to=A_PAST, brokers=[world.broker_a])
        ids = {bond.asset_id for bond in calendar.bonds}
        assert seen in ids and hidden not in ids, f"the filter is broker A: {ids}"

    @pytest.mark.asyncio
    async def test_a_dollar_bond_in_dollars_and_in_euros_at_the_rates_of_the_days(self, tmp_path):
        """Plan test 8: amounts in dollars; in the report's euros the income at the rate of its day, the expected at the rate of «a».

        1 EUR = 2.00 USD on 16/09/2025, 1.25 on «a» (20/12/2025), 1.60 on 17/03/2026.
        """
        async with _world(tmp_path) as world:
            asset = await _bond(world, currency="USD")
            await _write(
                world,
                [buy("buy", asset, currency="USD"), interest("i1", asset, date(2025, 9, 16), "400", "USD"), interest("i2", asset, date(2026, 3, 17), "400", "USD")],
            )
            await _rates(world, [(date(2025, 9, 16), "2.00"), (A_PAST, "1.25"), (date(2026, 3, 17), "1.60")])
            calendar = await _calendar(world, date_from=FROM, date_to=A_PAST)
        bond = _bond_of(calendar, asset)
        assert bond.currency == "USD" and calendar.currency == EUR
        september, march, coming = _day(bond, C_2025_09), _day(bond, C_2026_03), _day(bond, C_2026_09)
        assert (september.collected, september.collected_report) == (COUPON, Decimal("200")), "income at the rate of its day"
        assert (march.collected, march.collected_report) == (COUPON, Decimal("250"))
        assert (march.expected, march.expected_report) == (COUPON, Decimal("320")), "expected at the rate of «a»: 400 / 1.25"
        assert (coming.expected, coming.expected_report) == (COUPON, Decimal("320"))
        months = {(month.year, month.month): month for month in calendar.months}
        assert months[(2025, 9)].collected == Decimal("200") and months[(2025, 9)].other_currencies_collected == Decimal("200")
        assert months[(2026, 3)].collected == Decimal("250")
        assert (calendar.period_collected.gross, calendar.period_collected.net) == (Decimal("200"), Decimal("200")), "the periods' payment days: 15/09/2025 only"
        assert calendar.missing_fx_pairs == []

    @pytest.mark.asyncio
    async def test_a_missing_rate_leaves_the_day_out_of_the_totals_and_names_the_pair(self, tmp_path):
        """Plan test 8, no rate: the day is left out of the totals — never summed as unknown or as uncollected — and its pair is named."""
        async with _world(tmp_path) as world:
            asset = await _bond(world, currency="JPY")
            await _write(world, [buy("buy", asset, currency="JPY")])
            calendar = await _calendar(world)
        coming = _day(_bond_of(calendar, asset), C_2026_09)
        assert coming.expected == COUPON, "in the bond's own currency the amount is known"
        assert coming.expected_report is None
        assert any("JPY" in pair and "EUR" in pair for pair in calendar.missing_fx_pairs), f"the pair must be named: {calendar.missing_fx_pairs}"
        assert all(month.unknown == 0 for month in calendar.months), "a missing rate is not an amount to be fixed"
        assert all((month.not_recorded, month.not_recorded_unknown) == (ZERO, 0) for month in calendar.months), "nor is a past one not recorded in the totals"
        assert (calendar.next_12_months.expected, calendar.next_12_months.unknown) == (ZERO, 0)

    @pytest.mark.asyncio
    async def test_a_linked_tax_gives_the_gross_and_the_net(self, tmp_path):
        """Plan test 9: an income with a linked tax: gross 400, net 296; one without a tax has no net."""
        async with _world(tmp_path) as world:
            asset = await _bond(world)
            await _write(
                world,
                [
                    buy("buy", asset),
                    interest("i1", asset, date(2025, 9, 17), "400"),
                    interest("i2", asset, date(2026, 3, 17), "400"),
                    tax("t2", asset, date(2026, 3, 17), "-104", "i2"),
                ],
            )
            calendar = await _calendar(world)
        bond = _bond_of(calendar, asset)
        taxed, plain = _day(bond, C_2026_03), _day(bond, C_2025_09)
        assert (taxed.collected, taxed.collected_net, taxed.collected_net_report) == (COUPON, Decimal("296"), Decimal("296"))
        assert (plain.collected, plain.collected_net) == (COUPON, None)
        assert (calendar.period_collected.gross, calendar.period_collected.net) == (Decimal("800"), Decimal("696"))

    @pytest.mark.asyncio
    async def test_a_tax_in_another_currency_is_converted_before_the_net(self, tmp_path):
        """PF-H2: 100 USD with a linked tax of 12.50 EUR at 1.10 leaves 86.25 USD (13.75 USD of tax), never 87.50; in the
        report's euros, 100 / 1.10 less the 12.50 paid. The rate is the receipt's day's, also for a tax written later."""
        async with _world(tmp_path) as world:
            asset = await _bond(world, currency="USD")
            await _write(world, [buy("buy", asset, currency="USD"), interest("i1", asset, date(2025, 9, 16), "100", "USD"), tax("t1", asset, date(2025, 9, 30), "-12.50", "i1")])
            await _rates(world, [(date(2025, 9, 16), "1.10"), (date(2025, 9, 30), "1.25"), (A_PAST, "1.25")])
            calendar = await _calendar(world, date_from=FROM, date_to=A_PAST)
        day = _day(_bond_of(calendar, asset), C_2025_09)
        assert (day.collected, day.collected_net) == (Decimal("100"), Decimal("86.25"))
        assert day.collected_net_report == day.collected_report - Decimal("12.50")
        assert abs(day.collected_net_report - Decimal("78.409")) < Decimal("0.001")
        assert (calendar.period_collected.gross, calendar.period_collected.net) == (day.collected_report, day.collected_net_report)
        assert calendar.missing_fx_pairs == []

    @pytest.mark.asyncio
    async def test_a_tax_in_yen_and_one_in_the_coupons_currency_are_both_taken_off(self, tmp_path):
        """PF-H2: a coupon of 400 EUR, 26 EUR and 1600 JPY of tax at 160 JPY a euro: 400 - 26 - 10 = 364, never -1226."""
        async with _world(tmp_path) as world:
            asset = await _bond(world)
            await _write(world, [buy("buy", asset), interest("i1", asset, date(2025, 9, 16), "400"), tax("t1", asset, date(2025, 9, 16), "-26", "i1"), tax("t2", asset, date(2025, 9, 16), "-1600", "i1", "JPY")])
            await _rates(world, [(date(2025, 9, 16), "160")], quote="JPY")
            calendar = await _calendar(world, date_from=FROM, date_to=A_PAST)
        day = _day(_bond_of(calendar, asset), C_2025_09)
        assert (day.collected, day.collected_net, day.collected_net_report) == (COUPON, Decimal("364"), Decimal("364"))
        assert (calendar.period_collected.gross, calendar.period_collected.net) == (COUPON, Decimal("364"))

    @pytest.mark.asyncio
    async def test_a_tax_without_a_rate_leaves_the_net_unknown_and_keeps_the_gross(self, tmp_path):
        """PF-H2: no rate for the yen: the day has its gross and no net, the period's net is unknown (never the gross, never a
        part of it), the pair is named, and every gross total stays."""
        async with _world(tmp_path) as world:
            asset = await _bond(world)
            await _write(
                world,
                [
                    buy("buy", asset),
                    interest("i1", asset, date(2025, 9, 16), "400"),
                    tax("t1", asset, date(2025, 9, 16), "-1600", "i1", "JPY"),
                    interest("i2", asset, date(2026, 3, 17), "400"),
                    tax("t2", asset, date(2026, 3, 17), "-104", "i2"),
                ],
            )
            calendar = await _calendar(world)
        bond = _bond_of(calendar, asset)
        unknown, taxed = _day(bond, C_2025_09), _day(bond, C_2026_03)
        assert (unknown.collected, unknown.collected_net, unknown.collected_report, unknown.collected_net_report) == (COUPON, None, COUPON, None)
        assert (taxed.collected_net, taxed.collected_net_report) == (Decimal("296"), Decimal("296")), "the other coupon is not touched"
        assert (calendar.period_collected.gross, calendar.period_collected.net) == (Decimal("800"), None)
        assert _month(calendar, C_2025_09).collected == COUPON
        assert calendar.missing_fx_pairs == ["JPY/EUR"]

    @pytest.mark.asyncio
    async def test_the_maturity_income_all_goes_to_the_maturity_day(self, tmp_path):
        """Plan test 13: the last coupon plus the redemption's surplus booked as interest is one income, on the maturity day."""
        maturity = date(2026, 9, 15)
        async with _world(tmp_path) as world:
            asset = await _bond(world, maturity=maturity, interest_start=date(2024, 9, 15))
            await _write(world, [buy("buy", asset), interest("last", asset, date(2026, 9, 16), "520")])
            calendar = await _calendar(world, date_from=date(2026, 1, 1), date_to=date(2026, 12, 1), today=date(2026, 12, 1))
        bond = _bond_of(calendar, asset)
        assert _day(bond, maturity).collected == Decimal("520")
        before = _day(bond, date(2026, 3, 15))
        assert (before.status, before.collected) == (CouponStatus.NOT_RECORDED, None), "the coupon before is not inflated"

    @pytest.mark.asyncio
    async def test_a_negative_or_far_interest_is_not_matched_and_is_counted(self, tmp_path):
        """Plan test 14: an accrued interest (negative) and one far from every coupon match nothing; the section counts the positive one left out."""
        async with _world(tmp_path) as world:
            asset = await _bond(world)
            await _write(world, [buy("buy", asset), interest("accrued", asset, date(2026, 2, 10), "-5"), interest("far", asset, date(2026, 5, 20), "30")])
            calendar = await _calendar(world)
        assert _day(_bond_of(calendar, asset), C_2026_03).collected is None
        assert calendar.unmatched_income == 1, "the negative one is neither matched nor unmatched (PF-D34)"

    @pytest.mark.asyncio
    async def test_an_income_linked_to_an_event_uses_the_day_of_the_event(self, tmp_path):
        """Plan test 15: linked to an asset event, the income goes by the event's day, window or not."""
        async with _world(tmp_path) as world:
            asset = await _bond(world)
            ids = await _write(world, [buy("buy", asset), interest("linked", asset, date(2026, 5, 20), "400")])
            calendar = await _calendar(world, event_days={ids["linked"]: C_2026_03})
        assert _day(_bond_of(calendar, asset), C_2026_03).collected == COUPON
        assert calendar.unmatched_income == 0

    @pytest.mark.asyncio
    async def test_linked_event_days_reads_the_day_of_each_link_in_one_call(self, tmp_path):
        """The reader of the links (plan test 15, «in una lettura sola»): the day of the event of each linked transaction, nothing for the others."""
        async with _world(tmp_path) as world:
            asset = await _bond(world)
            async with AsyncSession(world.engine, expire_on_commit=False) as session:
                event = AssetEvent(asset_id=asset, date=C_2026_03, type=AssetEventType.INTEREST, value=Decimal("2"), currency=EUR)
                session.add(event)
                await session.commit()
                event_id = event.id
            ids = await _write(world, [buy("buy", asset), interest("linked", asset, date(2026, 3, 17), "400", event_id=event_id), interest("free", asset, date(2025, 9, 17), "400")])
            async with AsyncSession(world.engine, expire_on_commit=False) as session:
                txs = list((await session.execute(select(Transaction).where(Transaction.broker_id == world.broker_a))).scalars().all())
                days = await linked_event_days(session, txs)
        assert days.get(ids["linked"]) == C_2026_03
        assert ids["free"] not in days and ids["buy"] not in days

    @pytest.mark.asyncio
    async def test_with_a_in_the_past_next_is_the_first_after_it_even_collected(self, tmp_path):
        """Plan test 16 (PF-D40): «a» in the past; next is the first payment after «a», already collected too; the days count from «a»."""
        async with _world(tmp_path) as world:
            asset = await _bond(world)
            await _write(world, [buy("buy", asset), interest("i", asset, date(2026, 3, 17), "400")])
            calendar = await _calendar(world, date_from=FROM, date_to=A_PAST)
        bond = _bond_of(calendar, asset)
        nxt = _day(bond, C_2026_03)
        assert nxt.status == CouponStatus.COLLECTED and nxt.is_next and nxt.days_from_reference == 85
        assert not _day(bond, C_2025_09).is_next and _day(bond, C_2025_09).days_from_reference == -96
        assert not _day(bond, C_2026_09).is_next

    @pytest.mark.asyncio
    async def test_a_bond_without_start_date_begins_with_the_holders_first_day(self, tmp_path):
        """Plan test 17 (PF-D44): no interest start date, held a year, an income six months ago: that coupon is there and collected; none before the purchase."""
        bought = date(2025, 6, 20)
        async with _world(tmp_path) as world:
            asset = await _bond(world, maturity=date(2028, 12, 15), interest_start=None)
            await _write(world, [buy("buy", asset, bought), interest("i", asset, date(2025, 12, 17), "400")])
            calendar = await _calendar(world, date_from=None)
        bond = _bond_of(calendar, asset)
        assert not bond.past_known
        assert _day(bond, date(2025, 12, 15)).status == CouponStatus.COLLECTED
        assert all(day.pay_date >= bought for day in bond.payment_days), "no coupon before the purchase"

    @pytest.mark.asyncio
    async def test_prices_older_than_the_purchase_do_not_move_the_first_coupon(self, tmp_path):
        """A guard (PF-C7), green before and after: the profile's card lists the coupons from the first stored price, the
        dashboard still from the first day held. No interest start date, prices since 2022, bought in 2024."""
        bought = date(2024, 1, 10)
        async with _world(tmp_path) as world:
            asset = await _bond(world, maturity=date(2030, 3, 1), interest_start=None)
            async with AsyncSession(world.engine, expire_on_commit=False) as session:
                session.add_all([PriceHistory(asset_id=asset, date=day, close=Decimal("98.5"), currency=EUR, source_plugin_key="TEST") for day in (date(2022, 6, 10), date(2024, 1, 10), date(2026, 6, 19))])
                await session.commit()
            await _write(world, [buy("buy", asset, bought)])
            calendar = await _calendar(world, date_from=None)
        bond = _bond_of(calendar, asset)
        assert not bond.past_known
        assert min(day.pay_date for day in bond.payment_days) == date(2024, 3, 1), "the first coupon after the purchase, not after the first price"

    @pytest.mark.asyncio
    async def test_the_period_total_goes_by_the_payment_day_and_the_next_twelve_months_include_the_collected(self, tmp_path):
        """Plan test 18 (PF-D48): a coupon of 29/06 credited on 02/07 is in the period ending 30/06; the twelve months hold a coupon already collected."""
        async with _world(tmp_path) as world:
            asset = await _bond(world, maturity=date(2028, 6, 29), interest_start=date(2024, 6, 29))
            await _write(world, [buy("buy", asset), interest("late", asset, date(2025, 7, 2), "400"), interest("dec", asset, date(2025, 12, 30), "400")])
            calendar = await _calendar(world, date_from=date(2025, 1, 1), date_to=date(2025, 6, 30))
        assert (calendar.period_collected.gross, calendar.period_collected.net) == (COUPON, COUPON)
        assert (calendar.next_12_months.expected, calendar.next_12_months.collected, calendar.next_12_months.unknown) == (Decimal("800"), COUPON, 0)

    @pytest.mark.asyncio
    async def test_redemption_not_held_and_unmatched_stay_out_of_every_total(self, tmp_path):
        """Plan test 18: the redemption, a not_held day and an unmatched income are in no total."""
        maturity = date(2025, 6, 29)
        async with _world(tmp_path) as world:
            asset = await _bond(world, maturity=maturity, interest_start=date(2024, 6, 29))
            late = await _bond(world, maturity=maturity, interest_start=date(2024, 6, 29))
            await _write(world, [buy("buy", asset, date(2024, 1, 10)), interest("far", asset, date(2025, 4, 20), "30"), buy("late", late, date(2025, 7, 10))])
            calendar = await _calendar(world, date_from=date(2025, 1, 1), date_to=date(2025, 6, 30))
        bond = _bond_of(calendar, asset)
        assert bond.redemption is not None and bond.redemption.expected == NOMINAL
        assert _day(_bond_of(calendar, late), maturity).status == CouponStatus.NOT_HELD
        june = next(month for month in calendar.months if (month.year, month.month) == (2025, 6))
        assert (june.not_recorded, june.expected) == (COUPON, ZERO), "the last coupon only, past: no redemption, no not_held day"
        assert calendar.period_collected.gross == ZERO
        assert calendar.unmatched_income == 1

    @pytest.mark.asyncio
    async def test_a_purchase_on_the_coupon_day_does_not_take_it(self, tmp_path):
        """Plan test 19 (PF-D50): bought the day of a coupon, that coupon is not_held; the next is the holder's."""
        async with _world(tmp_path) as world:
            asset = await _bond(world)
            await _write(world, [buy("buy", asset, C_2025_09)])
            calendar = await _calendar(world)
        bond = _bond_of(calendar, asset)
        assert _day(bond, C_2025_09).status == CouponStatus.NOT_HELD
        assert (_day(bond, C_2026_03).nominal, _day(bond, C_2026_03).expected) == (NOMINAL, COUPON)

    @pytest.mark.asyncio
    async def test_a_sale_on_the_coupon_day_keeps_it_on_the_whole_nominal(self, tmp_path):
        """Plan test 19: sold the day of a coupon, the holder still has it, on the whole nominal; the next is not_held."""
        async with _world(tmp_path) as world:
            asset = await _bond(world)
            await _write(world, [buy("buy", asset), sell("sell", asset, C_2026_03)])
            calendar = await _calendar(world)
        bond = _bond_of(calendar, asset)
        day = _day(bond, C_2026_03)
        assert (day.status, day.nominal, day.expected) == (CouponStatus.NOT_RECORDED, NOMINAL, COUPON)
        assert _day(bond, C_2026_09).status == CouponStatus.NOT_HELD

    @pytest.mark.asyncio
    async def test_a_redemption_on_the_maturity_day_keeps_the_last_coupon(self, tmp_path):
        """Plan test 19: the maturity day brings the quantity to zero; the last coupon is still the holder's, the redemption on the whole nominal."""
        maturity = date(2026, 9, 15)
        async with _world(tmp_path) as world:
            asset = await _bond(world, maturity=maturity, interest_start=date(2024, 9, 15))
            await _write(world, [buy("buy", asset), sell("redeemed", asset, maturity)])
            calendar = await _calendar(world, date_from=date(2026, 1, 1), date_to=date(2026, 12, 1), today=date(2026, 12, 1))
        bond = _bond_of(calendar, asset)
        last = _day(bond, maturity)
        assert (last.status, last.nominal, last.expected) == (CouponStatus.NOT_RECORDED, NOMINAL, COUPON)
        assert bond.redemption is not None and bond.redemption.expected == NOMINAL

    @pytest.mark.asyncio
    async def test_a_quote_base_other_than_100_keeps_the_calendar_without_the_expected(self, tmp_path):
        """Plan test 20 (PF-D54): quote base 1: the coupons are there with their state and real incomes; no expected «per te»; the reason is `nominal`."""
        async with _world(tmp_path) as world:
            asset = await _bond(world, quote_base=1)
            await _write(world, [buy("buy", asset), interest("i", asset, date(2026, 3, 17), "400")])
            calendar = await _calendar(world)
        bond = _bond_of(calendar, asset)
        assert "nominal" in bond.amounts_missing
        assert asset not in {item.asset_id for item in calendar.without_calendar}, "it is not a bond without a calendar"
        collected, late, coming = _day(bond, C_2026_03), _day(bond, C_2025_09), _day(bond, C_2026_09)
        assert (collected.status, collected.collected) == (CouponStatus.COLLECTED, COUPON)
        assert late.status == CouponStatus.NOT_RECORDED
        assert coming.status == CouponStatus.EXPECTED
        for day in (collected, late, coming):
            assert (day.expected, day.expected_report, day.nominal) == (None, None, None)

    @pytest.mark.asyncio
    async def test_the_maturity_with_loyalty_bonus_is_one_day_with_two_parts(self, tmp_path):
        """Plan test 21 (PF-D55): one payment day, two parts, expected = coupon + bonus, one income that covers both, one state; the redemption apart, in no total."""
        maturity = date(2026, 9, 15)
        async with _world(tmp_path) as world:
            asset = await _bond(world, maturity=maturity, interest_start=date(2024, 9, 15), loyalty="0.01")
            # Held from the interest start: the bonus is on the whole nominal (PF-C8)
            await _write(world, [buy("buy", asset, date(2024, 9, 15)), interest("last", asset, date(2026, 9, 16), "600")])
            calendar = await _calendar(world, date_from=date(2026, 1, 1), date_to=date(2026, 12, 1), today=date(2026, 12, 1))
        bond = _bond_of(calendar, asset)
        day = _day(bond, maturity)
        assert {part.kind for part in day.parts} == {PaymentKind.COUPON, PaymentKind.LOYALTY_BONUS}
        assert (day.expected, day.collected, day.status) == (Decimal("600"), Decimal("600"), CouponStatus.COLLECTED)
        assert bond.redemption is not None and bond.redemption.pay_date == maturity and bond.redemption.expected == NOMINAL
        september = next(month for month in calendar.months if (month.year, month.month) == (2026, 9))
        assert september.collected == Decimal("600"), "the redemption is in no total"
        assert calendar.period_collected.gross == Decimal("600")

    @pytest.mark.asyncio
    async def test_the_held_stretches_have_no_day_in_common(self, tmp_path):
        """Plan test 22 (PF-D56): bought 10/01, half sold 10/06, the rest 10/09: two stretches, 10/01-10/06 and 11/06-10/09."""
        async with _world(tmp_path) as world:
            asset = await _bond(world)
            await _write(world, [buy("buy", asset), sell("half", asset, date(2025, 6, 10), Decimal("10000")), sell("rest", asset, date(2025, 9, 10), Decimal("10000"))])
            calendar = await _calendar(world, date_from=None)
        spans = [(span.start, span.through, span.nominal) for span in _bond_of(calendar, asset).held]
        assert spans == [(BUY_DAY, date(2025, 6, 10), NOMINAL), (date(2025, 6, 11), date(2025, 9, 10), Decimal("10000"))]


class TestTheMonthsNotRecorded:
    """GR-7a: the days not collected of a month, split on the true today."""

    @pytest.mark.asyncio
    async def test_the_month_of_today_holds_both_sides(self, tmp_path):
        """Today is 20/06/2026: June has a coupon collected, one past and one to come with their amounts, one past and two
        to come without. The two sums are the figures before the split, and the headline totals do not move."""
        async with _world(tmp_path) as world:
            collected = await _bond(world, maturity=date(2028, 6, 1))
            past = await _bond(world, maturity=date(2028, 6, 10))
            coming = await _bond(world, maturity=date(2028, 6, 25))
            past_unknown = await _bond(world, maturity=date(2028, 6, 5), rate=None)
            coming_unknown = [await _bond(world, maturity=date(2028, 6, day), rate=None) for day in (27, 28)]
            await _write(
                world,
                [
                    buy("collected", collected, nominal=Decimal("30000")),
                    interest("income", collected, date(2026, 6, 2), "590"),
                    buy("past", past),
                    buy("coming", coming, nominal=Decimal("10000")),
                    buy("past_unknown", past_unknown),
                    *[buy(f"coming_unknown_{asset}", asset) for asset in coming_unknown],
                ],
            )
            calendar = await _calendar(world, date_from=date(2026, 6, 1))
        late, late_unknown = _day(_bond_of(calendar, past), date(2026, 6, 10)), _day(_bond_of(calendar, past_unknown), date(2026, 6, 5))
        assert (late.status, late.expected_report) == (CouponStatus.NOT_RECORDED, COUPON)
        assert (late_unknown.status, late_unknown.expected_report) == (CouponStatus.NOT_RECORDED, None)
        # The headline totals are green before the split and stay as they are
        assert (calendar.period_collected.gross, calendar.period_collected.net) == (Decimal("590"), Decimal("590"))
        assert (calendar.next_12_months.expected, calendar.next_12_months.collected, calendar.next_12_months.unknown) == (Decimal("2400"), ZERO, 6)
        june = _month(calendar, TODAY)
        assert june.collected == Decimal("590")
        assert (june.not_recorded, june.not_recorded_unknown) == (COUPON, 1)
        assert (june.expected, june.unknown) == (Decimal("200"), 2)
        assert (june.other_currencies_not_recorded, june.other_currencies_expected) == (ZERO, ZERO)

    @pytest.mark.asyncio
    async def test_after_a_but_before_today_is_not_recorded_and_the_foreign_part_is_told(self, tmp_path):
        """«a» is 20/12/2025, today 20/06/2026: the coupon of 15/03/2026 comes after «a» and is still not recorded. A dollar
        bond (320 at the rate of «a», 1.25) and a euro one (200): the dollars' part apart, on both sides of today."""
        async with _world(tmp_path) as world:
            dollars = await _bond(world, currency="USD")
            euros = await _bond(world)
            await _write(world, [buy("usd", dollars, currency="USD"), buy("eur", euros, nominal=Decimal("10000"))])
            await _rates(world, [(A_PAST, "1.25")])
            calendar = await _calendar(world, date_to=A_PAST)
        march_day = _day(_bond_of(calendar, dollars), C_2026_03)
        assert (march_day.status, march_day.expected_report) == (CouponStatus.NOT_RECORDED, Decimal("320"))
        assert march_day.days_from_reference > 0, "after «a»"
        assert (calendar.next_12_months.expected, calendar.next_12_months.unknown) == (Decimal("1040"), 0), "from «a»: March and September 2026"
        assert calendar.period_collected.gross == ZERO
        for past in (C_2025_09, C_2026_03):
            month = _month(calendar, past)
            assert (month.not_recorded, month.other_currencies_not_recorded) == (Decimal("520"), Decimal("320")), f"{past}"
            assert (month.expected, month.other_currencies_expected) == (ZERO, ZERO), f"{past}"
        september = _month(calendar, C_2026_09)
        assert (september.expected, september.other_currencies_expected) == (Decimal("520"), Decimal("320"))
        assert (september.not_recorded, september.other_currencies_not_recorded, september.not_recorded_unknown) == (ZERO, ZERO, 0)

    @pytest.mark.asyncio
    async def test_the_total_of_a_month_holds_its_three_amounts_and_an_empty_month_is_zero(self, tmp_path):
        """GR-7b (GR-D19): June 2026, today the 20th, has 590 collected, 400 past not recorded, 200 to come and one past coupon
        with no known amount: 1190. July has no coupon and still writes its total, 0."""
        async with _world(tmp_path) as world:
            collected = await _bond(world, maturity=date(2028, 6, 1))
            past = await _bond(world, maturity=date(2028, 6, 10))
            coming = await _bond(world, maturity=date(2028, 6, 25))
            past_unknown = await _bond(world, maturity=date(2028, 6, 5), rate=None)
            await _write(
                world,
                [
                    buy("collected", collected, nominal=Decimal("30000")),
                    interest("income", collected, date(2026, 6, 2), "590"),
                    buy("past", past),
                    buy("coming", coming, nominal=Decimal("10000")),
                    buy("past_unknown", past_unknown),
                ],
            )
            calendar = await _calendar(world, date_from=date(2026, 6, 1))
        june, july = _month(calendar, TODAY), _month(calendar, date(2026, 7, 1))
        assert (june.collected, june.not_recorded, june.expected, june.not_recorded_unknown) == (Decimal("590"), Decimal("400"), Decimal("200"), 1)
        assert june.total == Decimal("1190")
        assert july.total == ZERO


# the world of the loyalty bonus: 1 % on a bond whose last coupon, on the maturity day, is within twelve months of today
BONUS_START = date(2024, 9, 15)
BONUS_MATURITY = date(2026, 9, 15)
AFTER_MATURITY = date(2026, 12, 1)
BONUS = Decimal("200")  # 1 per 100, on 20 000


async def _bonus_bond(world: _World, *, interest_start: date | None = BONUS_START, currency: str = EUR) -> int:
    return await _bond(world, maturity=BONUS_MATURITY, interest_start=interest_start, loyalty="0.01", currency=currency)


def _parts(bond: PortfolioCouponBond) -> tuple[PortfolioCouponPart, PortfolioCouponPart]:
    """The coupon and the bonus of the maturity day."""
    by_kind = {part.kind: part for part in _day(bond, BONUS_MATURITY).parts}
    assert set(by_kind) == {PaymentKind.COUPON, PaymentKind.LOYALTY_BONUS}, f"two parts: {by_kind}"
    return by_kind[PaymentKind.COUPON], by_kind[PaymentKind.LOYALTY_BONUS]


def _month(calendar: PortfolioCouponCalendar, day: date) -> PortfolioCouponMonth:
    return next(month for month in calendar.months if (month.year, month.month) == (day.year, day.month))


def transfer(key: str, asset_id: int, day: date, quantity: Decimal) -> Row:
    return Row(key, asset_id, TransactionType.TRANSFER, day, quantity, ZERO)


class TestTheLoyaltyBonus:
    """The bonus «per te» is on the nominal kept without a break from the interest start (PF-C8)."""

    @pytest.mark.asyncio
    async def test_held_from_the_interest_start_the_bonus_is_on_the_whole_nominal(self, tmp_path):
        async with _world(tmp_path) as world:
            asset = await _bonus_bond(world)
            await _write(world, [buy("buy", asset, BONUS_START)])
            calendar = await _calendar(world)
        bond = _bond_of(calendar, asset)
        coupon, bonus = _parts(bond)
        assert (bonus.nominal, bonus.expected, bonus.expected_report) == (NOMINAL, BONUS, BONUS)
        assert (coupon.nominal, coupon.expected) == (None, COUPON), "a coupon has no nominal of its own: it is the day's"
        assert _day(bond, BONUS_MATURITY).expected == COUPON + BONUS
        assert bond.amounts_missing == []

    @pytest.mark.asyncio
    async def test_a_part_bought_later_leaves_the_bonus_on_the_first(self, tmp_path):
        async with _world(tmp_path) as world:
            asset = await _bonus_bond(world)
            await _write(world, [buy("first", asset, BONUS_START, Decimal("8000")), buy("later", asset, BUY_DAY, Decimal("12000"))])
            calendar = await _calendar(world)
        day = _day(_bond_of(calendar, asset), BONUS_MATURITY)
        _coupon, bonus = _parts(_bond_of(calendar, asset))
        assert (day.nominal, bonus.nominal) == (NOMINAL, Decimal("8000"))
        assert (day.expected, bonus.expected) == (Decimal("480"), Decimal("80"))

    @pytest.mark.asyncio
    async def test_a_late_purchase_expects_the_last_coupon_alone_and_stays_in_the_totals(self, tmp_path):
        """No right is a zero, not an unknown: the last coupon keeps its place in the month's bar and in the next twelve months."""
        async with _world(tmp_path) as world:
            asset = await _bonus_bond(world)
            await _write(world, [buy("late", asset, BUY_DAY)])
            calendar = await _calendar(world)
        bond = _bond_of(calendar, asset)
        _coupon, bonus = _parts(bond)
        assert bonus.expected is not None and bonus.expected_report is not None, "a zero, not an unknown"
        assert (bonus.nominal, bonus.expected, bonus.expected_report) == (ZERO, ZERO, ZERO)
        day = _day(bond, BONUS_MATURITY)
        assert (day.status, day.expected, day.expected_report, day.nominal) == (CouponStatus.EXPECTED, COUPON, COUPON, NOMINAL)
        september = _month(calendar, BONUS_MATURITY)
        assert (september.expected, september.unknown) == (COUPON, 0)
        assert (calendar.next_12_months.expected, calendar.next_12_months.unknown) == (COUPON, 0)
        assert bond.amounts_missing == [], "nothing is missing: the right is known, and there is none"

    @pytest.mark.asyncio
    async def test_a_late_purchase_keeps_the_income_of_the_maturity_day(self, tmp_path):
        """The matching does not read the right: 600 collected, whatever was expected (400)."""
        async with _world(tmp_path) as world:
            asset = await _bonus_bond(world)
            await _write(world, [buy("late", asset, BUY_DAY), interest("last", asset, date(2026, 9, 16), "600")])
            calendar = await _calendar(world, date_from=date(2026, 1, 1), date_to=AFTER_MATURITY, today=AFTER_MATURITY)
        day = _day(_bond_of(calendar, asset), BONUS_MATURITY)
        assert (day.status, day.collected, day.expected) == (CouponStatus.COLLECTED, Decimal("600"), COUPON)
        assert calendar.unmatched_income == 0

    @pytest.mark.asyncio
    async def test_a_redemption_on_the_maturity_day_keeps_the_right(self, tmp_path):
        async with _world(tmp_path) as world:
            asset = await _bonus_bond(world)
            await _write(world, [buy("buy", asset, BONUS_START), sell("redeemed", asset, BONUS_MATURITY)])
            calendar = await _calendar(world, date_from=date(2026, 1, 1), date_to=AFTER_MATURITY, today=AFTER_MATURITY)
        _coupon, bonus = _parts(_bond_of(calendar, asset))
        assert (bonus.nominal, bonus.expected) == (NOMINAL, BONUS)
        assert _day(_bond_of(calendar, asset), BONUS_MATURITY).expected == COUPON + BONUS

    @pytest.mark.asyncio
    async def test_without_the_interest_start_the_day_is_its_coupon_and_the_bond_says_what_is_missing(self, tmp_path):
        async with _world(tmp_path) as world:
            asset = await _bonus_bond(world, interest_start=None)
            plain = await _bond(world, maturity=BONUS_MATURITY, interest_start=None)
            await _write(world, [buy("buy", asset), buy("plain", plain)])
            calendar = await _calendar(world)
            async with AsyncSession(world.engine, expire_on_commit=False) as session:
                (own,) = await coupon_calendars(session, [asset], today=TODAY)
        bond = _bond_of(calendar, asset)
        _coupon, bonus = _parts(bond)
        assert (bonus.nominal, bonus.expected, bonus.expected_report) == (None, None, None)
        assert bonus.amount_per_100 == ONE, "per 100 it is known, as in the profile"
        assert (_day(bond, BONUS_MATURITY).expected, _day(bond, BONUS_MATURITY).expected_report) == (COUPON, COUPON)
        assert bond.amounts_missing == ["loyalty_interest_start"]
        assert _bond_of(calendar, plain).amounts_missing == [], "no bonus: the interest start is not needed"
        september = _month(calendar, BONUS_MATURITY)
        assert (september.expected, september.unknown) == (COUPON + COUPON, 0)
        assert (calendar.next_12_months.expected, calendar.next_12_months.unknown) == (COUPON + COUPON, 0)
        assert own.calendar is not None and own.calendar.amounts_missing == (), "the asset's own calendar, per 100, lacks nothing"

    @pytest.mark.asyncio
    async def test_sold_before_the_maturity_nothing_is_missing(self, tmp_path):
        """Not the holder's on the maturity day: no amount to count, so no date to ask for."""
        async with _world(tmp_path) as world:
            asset = await _bonus_bond(world, interest_start=None)
            await _write(world, [buy("buy", asset), sell("sold", asset, date(2026, 5, 11))])
            calendar = await _calendar(world)
        bond = _bond_of(calendar, asset)
        _coupon, bonus = _parts(bond)
        assert _day(bond, BONUS_MATURITY).status == CouponStatus.NOT_HELD
        assert (bonus.nominal, bonus.expected) == (None, None)
        assert bond.amounts_missing == []

    @pytest.mark.asyncio
    async def test_a_bond_moved_to_another_broker_keeps_the_right_only_with_both_brokers(self, tmp_path):
        """The two moves on one day: with both brokers chosen the balance never falls; with the arrival broker alone the
        bond begins there after the interest start, and has no right (a known limit of the rule)."""
        moved = date(2025, 5, 12)
        async with _world(tmp_path) as world:
            asset = await _bonus_bond(world)
            await _write(world, [buy("buy", asset, BONUS_START), transfer("out", asset, moved, -NOMINAL)])
            await _write(world, [transfer("in", asset, moved, NOMINAL)], broker=world.broker_b)
            both = await _calendar(world, brokers=[world.broker_a, world.broker_b])
            arrival = await _calendar(world, brokers=[world.broker_b])
        _coupon, whole = _parts(_bond_of(both, asset))
        assert (whole.nominal, whole.expected) == (NOMINAL, BONUS)
        coupon, bonus = _parts(_bond_of(arrival, asset))
        assert (bonus.nominal, bonus.expected) == (ZERO, ZERO)
        assert coupon.expected == _day(_bond_of(arrival, asset), BONUS_MATURITY).expected == COUPON

    @pytest.mark.asyncio
    async def test_the_owners_share_halves_the_nominal_with_the_right(self, tmp_path):
        async with _world(tmp_path, share="0.5") as world:
            asset = await _bonus_bond(world)
            await _write(world, [buy("first", asset, BONUS_START, Decimal("8000")), buy("later", asset, BUY_DAY, Decimal("12000"))])
            half = await _calendar(world, shares={world.broker_a: Decimal("0.5")})
        day = _day(_bond_of(half, asset), BONUS_MATURITY)
        _coupon, bonus = _parts(_bond_of(half, asset))
        assert (day.nominal, bonus.nominal) == (Decimal("10000"), Decimal("4000"))
        assert (day.expected, bonus.expected) == (Decimal("240"), Decimal("40"))

    @pytest.mark.asyncio
    async def test_a_dollar_bond_with_no_right_has_a_zero_in_the_reports_currency_too(self, tmp_path):
        """1 EUR = 1.25 USD on «a»: the zero is converted like any amount, and the day stays in the totals."""
        async with _world(tmp_path) as world:
            asset = await _bonus_bond(world, currency="USD")
            await _write(world, [buy("late", asset, BUY_DAY, currency="USD")])
            await _rates(world, [(TODAY, "1.25")])
            calendar = await _calendar(world)
        bond = _bond_of(calendar, asset)
        _coupon, bonus = _parts(bond)
        assert bonus.expected_report is not None, "a zero, not a missing rate"
        assert (bonus.expected, bonus.expected_report) == (ZERO, ZERO)
        assert (_day(bond, BONUS_MATURITY).expected, _day(bond, BONUS_MATURITY).expected_report) == (COUPON, Decimal("320"))
        september = _month(calendar, BONUS_MATURITY)
        assert (september.expected, september.other_currencies_expected, september.unknown) == (Decimal("320"), Decimal("320"), 0)
        assert (calendar.next_12_months.expected, calendar.next_12_months.unknown) == (Decimal("320"), 0)
        assert calendar.missing_fx_pairs == []


# =============================================================================
# THE REPORT: the section through get_report
# =============================================================================


def _months_back(day: date, months: int) -> date:
    total = day.year * 12 + (day.month - 1) - months
    return date(total // 12, total % 12 + 1, day.day)


@dataclass(frozen=True)
class _Dates:
    """The days of a report book: the 15th of two months, a purchase before the period."""

    buy: date
    maturity: date
    interest_start: date

    def coupon_days(self) -> list[date]:
        days, step = [], 0
        while (day := _months_back(self.maturity, 6 * step)) > self.interest_start:
            days.append(day)
            step += 1
        return sorted(days)


def _relative_dates() -> _Dates:
    today = date.today()
    return _Dates(buy=today - timedelta(days=650), maturity=date(today.year + 3, today.month, 15), interest_start=date(today.year - 2, today.month, 15))


_FIXED = _Dates(buy=date(2025, 1, 10), maturity=date(2028, 3, 15), interest_start=date(2024, 3, 15))


@dataclass(frozen=True)
class _Book:
    engine: AsyncEngine
    user_id: int
    broker_id: int
    asset_id: int
    dates: _Dates


@asynccontextmanager
async def _book(directory: Path, dates: _Dates, *, nominal: Decimal = NOMINAL, share: str = "1") -> AsyncIterator[_Book]:
    """A user owning a broker (at ``share``) with a DEPOSIT and a BUY of one 4 % semiannual bond, its close 98.50."""
    engine = create_async_engine(f"sqlite+aiosqlite:///{directory / 'coupon_report.sqlite'}", poolclass=NullPool)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)
        tag = uuid4().hex[:12]
        async with AsyncSession(engine, expire_on_commit=False) as session:
            user = User(username=f"pfc5r_{tag}", email=f"pfc5r_{tag}@test.com", hashed_password="fakehash", is_active=True)
            broker = Broker(name=f"PFC5 report {tag}", allow_cash_overdraft=True)
            asset = Asset(display_name=f"PFC5 report bond {tag}", currency=EUR, asset_type=AssetType.BOND, quote_base_quantity=100)
            session.add_all([user, broker, asset])
            await session.flush()
            close = Decimal("98.50")
            voices = [("maturity_date", dates.maturity.isoformat()), ("coupon_frequency", "semiannual"), ("coupon_type", "fixed"), ("coupon_rate", "0.04"), ("interest_start_date", dates.interest_start.isoformat())]
            session.add_all(
                [
                    BrokerUserAccess(broker_id=broker.id, user_id=user.id, role=UserRole.OWNER, share_percentage=Decimal(share)),
                    Transaction(broker_id=broker.id, asset_id=None, type=TransactionType.DEPOSIT, date=dates.buy - timedelta(days=1), quantity=ZERO, amount=Decimal("100000"), currency=EUR),
                    Transaction(broker_id=broker.id, asset_id=asset.id, type=TransactionType.BUY, date=dates.buy, quantity=nominal, amount=-nominal, currency=EUR),
                    PriceHistory(asset_id=asset.id, date=dates.buy, open=close, high=close, low=close, close=close, volume=ONE, currency=EUR, source_plugin_key="pfc5_report_test"),
                    *[_profile_row(asset.id, key, value, dates.buy - timedelta(days=1)) for key, value in voices],
                ]
            )
            await session.commit()
            book = _Book(engine=engine, user_id=user.id, broker_id=broker.id, asset_id=asset.id, dates=dates)
        yield book
    finally:
        await engine.dispose()


async def _report(book: _Book, start: date, end: date, *, calendar: bool = True, apply_share: bool = True) -> PortfolioReportResponse:
    """One request on its own session: the summary and, when asked, the coupon calendar."""
    query = PortfolioReportQuery(
        date_range=OpenDateRangeModel(start=start, end=end),
        target_currency=EUR,
        include_summary=True,
        include_history=False,
        include_allocation_history=False,
        include_coupon_calendar=calendar,
        apply_ownership_share=apply_share,
    )
    async with AsyncSession(book.engine, expire_on_commit=False) as session:
        return await PortfolioService(session).get_report(book.user_id, query)


def _section(report: PortfolioReportResponse, asset_id: int) -> PortfolioCouponBond:
    assert report.coupon_calendar is not None, "precondition: the section was asked for"
    return _bond_of(report.coupon_calendar, asset_id)


def _window(dates: _Dates) -> tuple[date, date, date, date]:
    """«da», «a», the first coupon day after «a» and the coupon day before it (all before today)."""
    today = date.today()
    start, end = today - timedelta(days=600), today - timedelta(days=200)
    days = dates.coupon_days()
    first_after = next(day for day in days if end < day < today)
    last_before = max(day for day in days if day <= end)
    return start, end, first_after, last_before


class TestTheReportSection:
    @pytest.mark.asyncio
    async def test_ten_thousand_of_nominal_at_98_50_is_valued_9850(self, tmp_path):
        """Plan test 2, a STOP condition (it passes today): the engine values a bond's quantity as its nominal, ``quantity / 100 × price``."""
        dates = _relative_dates()
        async with _book(tmp_path, dates, nominal=Decimal("10000")) as book:
            report = await _report(book, dates.buy, date.today(), calendar=False)
        assert report.summary is not None
        holding = next(item for item in report.summary.holdings if item.asset_id == book.asset_id)
        assert holding.quantity == Decimal("10000")
        assert holding.current_value == Decimal("9850"), "if this fails the quantity is not the nominal: stop, back to the designer (plan test 2)"

    @pytest.mark.asyncio
    async def test_the_owners_share_and_the_whole_broker_page(self, tmp_path):
        """Plan test 1 through the report: owned at 50 % the next coupon expects on 10 000; the broker page (whole) on 20 000."""
        dates = _relative_dates()
        today = date.today()
        async with _book(tmp_path, dates, share="0.5") as book:
            shared = await _report(book, today - timedelta(days=30), today)
            whole = await _report(book, today - timedelta(days=30), today, apply_share=False)

        def next_day(report: PortfolioReportResponse) -> PortfolioCouponPaymentDay:
            return next(day for day in _section(report, book.asset_id).payment_days if day.is_next)

        assert (next_day(shared).nominal, next_day(shared).expected) == (Decimal("10000"), Decimal("200"))
        assert (next_day(whole).nominal, next_day(whole).expected) == (NOMINAL, COUPON)

    @pytest.mark.asyncio
    async def test_without_the_flag_there_is_no_section(self, tmp_path):
        dates = _relative_dates()
        async with _book(tmp_path, dates) as book:
            report = await _report(book, dates.buy, date.today(), calendar=False)
        assert report.coupon_calendar is None
        assert "coupon_calendar" not in report.metadata.included_features

    @pytest.mark.asyncio
    async def test_nothing_changed_is_the_cached_object(self, tmp_path):
        """Plan test 12, the control: the same query twice is the SAME object."""
        dates = _relative_dates()
        start, end, first_after, _ = _window(dates)
        async with _book(tmp_path, dates) as book:
            first = await _report(book, start, end)
            second = await _report(book, start, end)
        served_from_cache = second is first
        assert served_from_cache, "with nothing changed the second report is the one L2 stored"
        assert _section(first, book.asset_id).payment_days, "precondition: the section has days"
        assert _day(_section(first, book.asset_id), first_after).status == CouponStatus.NOT_RECORDED

    @pytest.mark.asyncio
    async def test_an_income_imported_after_a_is_seen_by_the_next_report(self, tmp_path):
        """Plan test 12: a coupon income dated after «a» appears at the next read."""
        dates = _relative_dates()
        start, end, first_after, _ = _window(dates)
        async with _book(tmp_path, dates) as book:
            before = await _report(book, start, end)
            assert _day(_section(before, book.asset_id), first_after).collected is None, "precondition"
            async with AsyncSession(book.engine, expire_on_commit=False) as session:
                session.add(Transaction(broker_id=book.broker_id, asset_id=book.asset_id, type=TransactionType.INTEREST, date=first_after + timedelta(days=1), quantity=ZERO, amount=COUPON, currency=EUR))
                await session.commit()
            after = await _report(book, start, end)
        served_from_cache = after is before
        assert not served_from_cache, "an income after «a» must not be answered by the report cached before it"
        day = _day(_section(after, book.asset_id), first_after)
        assert (day.status, day.collected) == (CouponStatus.COLLECTED, COUPON)

    @pytest.mark.asyncio
    async def test_a_quote_base_changed_by_hand_is_seen_by_the_next_report(self, tmp_path):
        """Plan test 12 with PF-D54: the bond's quote base edited from 100 to 1 changes no transaction, price or profile
        row; the next read still drops the expected amounts and names «nominal»."""
        dates = _relative_dates()
        start, end, first_after, _ = _window(dates)
        async with _book(tmp_path, dates) as book:
            before = await _report(book, start, end)
            assert _day(_section(before, book.asset_id), first_after).expected == COUPON, "precondition"
            async with AsyncSession(book.engine, expire_on_commit=False) as session:
                (await session.get(Asset, book.asset_id)).quote_base_quantity = 1
                await session.commit()
            after = await _report(book, start, end)
        served_from_cache = after is before
        assert not served_from_cache, "a changed quote base must not be answered by the report cached before it"
        bond = _section(after, book.asset_id)
        assert "nominal" in bond.amounts_missing and _day(bond, first_after).expected is None

    @pytest.mark.asyncio
    async def test_a_rate_written_after_a_is_seen_by_the_next_report(self, tmp_path):
        """Plan test 12 with rule 7: an income in dollars after «a» is converted at the rate of its own day; a rate of
        that day written later (after «a», so outside the other sections' rates) changes the next read."""
        dates = _relative_dates()
        start, end, first_after, _ = _window(dates)
        paid = first_after + timedelta(days=1)
        async with _book(tmp_path, dates) as book:
            async with AsyncSession(book.engine, expire_on_commit=False) as session:
                session.add(Transaction(broker_id=book.broker_id, asset_id=book.asset_id, type=TransactionType.INTEREST, date=paid, quantity=ZERO, amount=Decimal("800"), currency="USD"))
                await session.commit()
            before = await _report(book, start, end)
            assert _day(_section(before, book.asset_id), first_after).collected is None, "precondition: no rate for the dollars yet"
            async with AsyncSession(book.engine, expire_on_commit=False) as session:
                session.add(FxRate(date=paid, base=EUR, quote="USD", rate=Decimal("2.00"), source="TEST"))
                await session.commit()
            after = await _report(book, start, end)
        served_from_cache = after is before
        assert not served_from_cache, "a rate written after «a» must not be answered by the report cached before it"
        assert _day(_section(after, book.asset_id), first_after).collected == COUPON

    @pytest.mark.asyncio
    async def test_a_hand_corrected_coupon_voice_is_seen_by_the_next_report(self, tmp_path):
        """Plan tests 10 and 12: a profile row of the coupon rate, written by hand, changes the calendar at the next read (4 % → 6 %)."""
        dates = _relative_dates()
        start, end, first_after, _ = _window(dates)
        async with _book(tmp_path, dates) as book:
            before = await _report(book, start, end)
            assert _day(_section(before, book.asset_id), first_after).expected == COUPON, "precondition"
            async with AsyncSession(book.engine, expire_on_commit=False) as session:
                session.add(_profile_row(book.asset_id, "coupon_rate", "0.06", date.today()))
                await session.commit()
            after = await _report(book, start, end)
        served_from_cache = after is before
        assert not served_from_cache, "a changed coupon voice must not be answered by the report cached before it"
        assert _day(_section(after, book.asset_id), first_after).expected == Decimal("600")

    @pytest.mark.asyncio
    async def test_a_link_to_an_event_set_moved_and_removed_changes_the_matching(self, tmp_path):
        """Plan test 12: an income too far from any coupon is unmatched; linked to an event it goes to the event's day; the event moved or the link removed, the next read follows."""
        dates = _relative_dates()
        start, end, first_after, last_before = _window(dates)
        async with _book(tmp_path, dates) as book:
            async with AsyncSession(book.engine, expire_on_commit=False) as session:
                event = AssetEvent(asset_id=book.asset_id, date=first_after, type=AssetEventType.INTEREST, value=Decimal("2"), currency=EUR)
                income = Transaction(broker_id=book.broker_id, asset_id=book.asset_id, type=TransactionType.INTEREST, date=first_after - timedelta(days=10), quantity=ZERO, amount=COUPON, currency=EUR)
                session.add_all([event, income])
                await session.commit()
                event_id, income_id = event.id, income.id

            async def set_link(linked: bool) -> None:
                async with AsyncSession(book.engine, expire_on_commit=False) as session:
                    (await session.get(Transaction, income_id)).asset_event_id = event_id if linked else None
                    await session.commit()

            async def move_event(day: date) -> None:
                async with AsyncSession(book.engine, expire_on_commit=False) as session:
                    (await session.get(AssetEvent, event_id)).date = day
                    await session.commit()

            unlinked = await _report(book, start, end)
            assert _day(_section(unlinked, book.asset_id), first_after).collected is None, "precondition: too far from the coupon"
            assert unlinked.coupon_calendar.unmatched_income == 1
            await set_link(True)
            linked = await _report(book, start, end)
            await move_event(last_before)
            moved = await _report(book, start, end)
            await set_link(False)
            removed = await _report(book, start, end)
        assert linked is not unlinked and moved is not linked and removed is not moved, "every change of a link or of an event's day is a new report"
        assert _day(_section(linked, book.asset_id), first_after).collected == COUPON
        assert _day(_section(moved, book.asset_id), last_before).collected == COUPON and _day(_section(moved, book.asset_id), first_after).collected is None
        assert _day(_section(removed, book.asset_id), last_before).collected is None and removed.coupon_calendar.unmatched_income == 1

    @pytest.mark.asyncio
    async def test_the_section_does_not_run_the_engine_a_second_time(self, tmp_path, monkeypatch):
        """Plan test 11: asking for the calendar adds no engine run to the report."""
        dates = _relative_dates()
        start, end, _, _ = _window(dates)
        runs = {"count": 0}
        original = portfolio_engine_module.PortfolioCalculationEngine.calculate

        async def counting(self, *args, **kwargs):
            runs["count"] += 1
            return await original(self, *args, **kwargs)

        monkeypatch.setattr(portfolio_engine_module.PortfolioCalculationEngine, "calculate", counting)
        async with _book(tmp_path, dates) as book:
            await _report(book, start, end, calendar=False)
            without = runs["count"]
            _clear_portfolio_caches()
            runs["count"] = 0
            report = await _report(book, start, end, calendar=True)
            with_section = runs["count"]
        assert report.coupon_calendar is not None, "precondition: the section is there"
        assert without >= 1, "precondition: the report does run the engine"
        assert with_section == without, f"engine runs: {without} without the calendar, {with_section} with it"

    @pytest.mark.asyncio
    async def test_the_day_after_the_expected_coupon_is_not_recorded(self, tmp_path, monkeypatch):
        """Plan test 12: at midnight an expected coupon becomes not recorded. The report's clock is ``report_module.date_type.today()``
        (its only reading of the day, ``get_report``'s first line): frozen on 10/09/2025, the coupon of 15/09 is expected; on 20/09, not recorded."""

        class _Frozen(date):
            frozen: date = date(2025, 9, 10)

            @classmethod
            def today(cls) -> date:
                return cls.frozen

        monkeypatch.setattr(report_module, "date_type", _Frozen)
        coupon_day = date(2025, 9, 15)
        async with _book(tmp_path, _FIXED) as book:
            first = await _report(book, date(2025, 1, 1), date(2025, 9, 10))
            _Frozen.frozen = date(2025, 9, 20)
            second = await _report(book, date(2025, 1, 1), date(2025, 9, 10))
        served_from_cache = second is first
        assert not served_from_cache, "the day after must not be answered by the report cached the day before"
        assert _day(_section(first, book.asset_id), coupon_day).status == CouponStatus.EXPECTED
        assert _day(_section(second, book.asset_id), coupon_day).status == CouponStatus.NOT_RECORDED
        assert (first.coupon_calendar.today, second.coupon_calendar.today) == (date(2025, 9, 10), date(2025, 9, 20))
