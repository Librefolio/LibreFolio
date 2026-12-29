"""EX-P7d of release 1.5 — the reads one request shares (``financial_math/portfolio/scope_reads.py``, ``PortfolioReads``).

The report, the engine it runs and each section read again what the one before had just read: the user's rights, the
movements of the scope, and the prints (of prices, rates and profiles) the two caches are keyed on. One ``PortfolioReads``
holds them for one public call of the service, or for the whole request when the caller passes its own.

- One report reads each of them once.
- They end with the call: a service kept across a write, or across a right taken away, sees the change.
- Shared by several questions, they never mix two users, two currencies, two sets of brokers or two last days, and a
  report still names its own period's data-quality issues: reads are shared, results are not.

Rows are written into the test's session and rolled back.
"""

from collections import Counter
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

import pytest
import pytest_asyncio

from backend.test_scripts.test_db_config import setup_test_database

setup_test_database()

from sqlalchemy import delete, event
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import Asset, AssetProfileUpdate, Broker, BrokerUserAccess, PriceHistory, Transaction, TransactionType, User
from backend.app.db.session import get_async_engine
from backend.app.schemas.portfolio.report import PortfolioReportQuery
from backend.app.services.assets.profile.store import rows_fingerprint
from backend.app.services.financial_math.portfolio import engine as engine_module
from backend.app.services.financial_math.portfolio.allocation_parts import GEOGRAPHY_VOICE, SECTOR_VOICE
from backend.app.services.financial_math.portfolio.engine import CLASSIFICATION_VOICES
from backend.app.services.financial_math.portfolio.scope_reads import PortfolioReads
from backend.app.services.portfolio import report as report_module
from backend.app.services.portfolio.portfolio_service import PortfolioService
from backend.test_scripts.test_services._scope_boundary_books import add_prices, asset_row, link, new_asset, new_broker, new_user

BUY, SELL, TRANSFER, DIVIDEND = TransactionType.BUY, TransactionType.SELL, TransactionType.TRANSFER, TransactionType.DIVIDEND
_END = date(2025, 1, 20)
_SECTIONS = ("summary", "history", "allocation_history", "breakdown", "positions_contribution", "broker_pnl_history", "income_history", "cost_history", "deposit_history", "acquisition_funding", "coupon_calendar")


@pytest_asyncio.fixture
async def session():
    _forget()
    async with AsyncSession(get_async_engine(), expire_on_commit=False) as s:
        yield s
        await s.rollback()
    _forget()


def _forget() -> None:
    """Both caches empty: a full one would hide a read that is not made, or a wrong one."""
    engine_module._portfolio_blob_cache.clear()
    report_module._portfolio_l2_cache.clear()


@dataclass(frozen=True)
class Book:
    owner: User
    other: User
    broker_a: Broker
    broker_b: Broker
    asset: Asset


async def _seed(session: AsyncSession) -> Book:
    """The owner has brokers A and B, with a transfer between them; the other user has C, with the same asset."""
    owner, other = await new_user(session, "owner"), await new_user(session, "other")
    broker_a, broker_b, broker_c = await new_broker(session, "A", owner), await new_broker(session, "B", owner), await new_broker(session, "C", other)
    asset, no_rate = await new_asset(session, "quoted"), await new_asset(session, "no_rate")
    add_prices(session, asset, {date(2025, 1, 2): "90", date(2025, 1, 6): "95", date(2025, 1, 14): "120"})
    # Quoted in a currency with no rate: from the 14th on the portfolio's value is not complete
    session.add(PriceHistory(asset_id=no_rate.id, date=date(2025, 1, 14), close=Decimal("20"), currency="KPW", source_plugin_key="TEST"))

    leaves, arrives = asset_row(broker_a, asset, TRANSFER, date(2025, 1, 9), "-4"), asset_row(broker_b, asset, TRANSFER, date(2025, 1, 10), "4", cost="100")
    session.add_all(
        [
            asset_row(broker_a, asset, BUY, date(2025, 1, 5), "10", amount="-1000"),
            asset_row(broker_a, asset, DIVIDEND, date(2025, 1, 8), "0", amount="12"),
            leaves,
            arrives,
            asset_row(broker_b, asset, SELL, date(2025, 1, 16), "-1", amount="130"),
            # Written after the sale and dated before it: the order of the days is not the order of the ids
            asset_row(broker_b, no_rate, BUY, date(2025, 1, 13), "3", amount="-60"),
            asset_row(broker_c, asset, BUY, date(2025, 1, 7), "50", amount="-4800"),
        ]
    )
    await session.flush()
    await link(session, leaves, arrives)
    return Book(owner=owner, other=other, broker_a=broker_a, broker_b=broker_b, asset=asset)


def _query(*, start: date | None = date(2025, 1, 7), end: date = _END, currency: str = "EUR", brokers: list[int] | None = None) -> PortfolioReportQuery:
    """The report with every section the pages ask."""
    window = {"end": end} | ({"start": start} if start else {})
    return PortfolioReportQuery(broker_ids=brokers, date_range=window, target_currency=currency, **{f"include_{section}": True for section in _SECTIONS})


@contextmanager
def _reads_asked():
    """How many times each shared read was asked of the database."""
    counted: Counter[str] = Counter()

    def one(_connection, _cursor, statement, _parameters, _context, _many) -> None:
        text = " ".join(statement.split())
        if "FROM broker_user_access" in text and "share_percentage" in text:
            counted["rights"] += 1
        elif "FROM transactions" in text and "transactions.updated_at" in text and "WHERE transactions.broker_id" in text:
            counted["movements"] += 1
        elif "count(price_history.id)" in text:
            counted["print of the prices"] += 1
        elif text.startswith("SELECT transactions.currency, transactions.cost_basis_currency"):
            counted["print of the rates"] += 1
        elif "count(asset_profile_updates.id)" in text:
            counted["print of the profiles"] += 1

    engine = get_async_engine().sync_engine
    event.listen(engine, "before_cursor_execute", one)
    try:
        yield counted
    finally:
        event.remove(engine, "before_cursor_execute", one)


async def _alone(session: AsyncSession, user: User, query: PortfolioReportQuery) -> dict:
    """The report of a service of its own, with empty caches."""
    _forget()
    return (await PortfolioService(session).get_report(user_id=user.id, query=query)).model_dump(mode="json")


@pytest.mark.asyncio
async def test_one_report_reads_each_thing_once(session):
    book = await _seed(session)

    with _reads_asked() as counted:
        report = await PortfolioService(session).get_report(user_id=book.owner.id, query=_query())

    assert report.summary is not None and len(report.summary.holdings) == 3
    # Two prints of the rates: up to the report's last day, and up to today for the coupon calendar
    assert dict(counted) == {"rights": 1, "movements": 1, "print of the prices": 1, "print of the rates": 2, "print of the profiles": 1}


@pytest.mark.asyncio
async def test_a_service_kept_across_a_write_sees_it(session):
    """The reads end with the call that made them: the next one, on the same service, reads again."""
    book = await _seed(session)
    service = PortfolioService(session)
    before = await service.get_report(user_id=book.owner.id, query=_query())

    session.add(asset_row(book.broker_a, book.asset, DIVIDEND, date(2025, 1, 15), "0", amount="7"))
    await session.flush()
    after = await service.get_report(user_id=book.owner.id, query=_query())

    assert after.summary.period_income.amount - before.summary.period_income.amount == Decimal("7")


@pytest.mark.asyncio
async def test_a_right_taken_away_counts_from_the_next_call(session):
    book = await _seed(session)
    service = PortfolioService(session)
    before = await service.get_report(user_id=book.owner.id, query=_query())
    assert {holding.broker_id for holding in before.summary.holdings} == {book.broker_a.id, book.broker_b.id}

    await session.execute(delete(BrokerUserAccess).where(BrokerUserAccess.broker_id == book.broker_b.id))
    after = await service.get_report(user_id=book.owner.id, query=_query())

    assert {holding.broker_id for holding in after.summary.holdings} == {book.broker_a.id}


@pytest.mark.asyncio
async def test_shared_reads_never_mix_two_questions(session):
    """Two users, two currencies, two sets of brokers, two last days, one ``PortfolioReads``: each answers as it does alone."""
    book = await _seed(session)
    questions = [
        (book.owner, _query()),
        (book.other, _query()),
        (book.owner, _query(currency="USD")),
        (book.owner, _query(brokers=[book.broker_a.id])),
        (book.owner, _query(brokers=[book.broker_b.id, book.broker_a.id])),
        (book.owner, _query(end=date(2025, 1, 12))),
        (book.owner, _query()),
    ]
    alone = [await _alone(session, user, query) for user, query in questions]
    assert len({str(answer) for answer in alone}) == 6  # every question but the repeated first has an answer of its own

    service = PortfolioService(session, PortfolioReads(session))
    for (user, query), expected in zip(questions, alone, strict=True):
        _forget()
        assert (await service.get_report(user_id=user.id, query=query)).model_dump(mode="json") == expected


@pytest.mark.asyncio
async def test_every_period_keeps_its_own_data_quality(session):
    """The rights and the movements of three periods are read once, and each period names its own issues."""
    book = await _seed(session)
    periods = [_query(start=None), _query(start=date(2025, 1, 7), end=date(2025, 1, 10)), _query(start=date(2025, 1, 15))]
    alone = [await _alone(session, book.owner, query) for query in periods]
    issues = [answer["data_quality"] for answer in alone]
    assert len({str(quality) for quality in issues}) == 3  # the days without a complete value are those of each period

    _forget()
    reads = PortfolioReads(session)
    with _reads_asked() as counted:
        shared = [(await PortfolioService(session, reads).get_report(user_id=book.owner.id, query=query)).model_dump(mode="json") for query in periods]

    assert [answer["data_quality"] for answer in shared] == issues
    assert shared == alone
    assert (counted["rights"], counted["movements"]) == (1, 1)
    assert counted["print of the prices"] == 2  # one per last day


@pytest.mark.asyncio
async def test_each_print_is_that_of_its_own_question(session):
    """A print answered for another currency, day, set of brokers, assets or voices would keep an old report in the caches."""
    book = await _seed(session)
    reads = PortfolioReads(session)
    both, one = {book.broker_a.id, book.broker_b.id}, {book.broker_a.id}
    assets = {row.asset_id for row in await reads.movements(both)}
    (other,) = assets - {book.asset.id}
    early = date(2025, 1, 5)
    session.add_all([AssetProfileUpdate(asset_id=asset_id, key=voice, value="{}", source="justetf", read_on=early) for asset_id, voice in ((other, GEOGRAPHY_VOICE), (book.asset.id, SECTOR_VOICE))])
    await session.flush()

    rates = [(both, "EUR", _END), (both, "USD", _END), (one, "USD", _END), (both, "EUR", early)]
    prices = [(assets, _END), (assets, early), ({book.asset.id}, _END)]
    voices = [(assets, CLASSIFICATION_VOICES), ({book.asset.id}, CLASSIFICATION_VOICES), (assets, (GEOGRAPHY_VOICE,))]
    for _ in range(2):  # read, then read again from what is kept
        assert [await reads.fx_print(*question) for question in rates] == [await engine_module.compute_portfolio_fx_cache_identity(session, *question) for question in rates]
        assert [await reads.price_print(*question) for question in prices] == [await engine_module.compute_price_fingerprint(session, *question) for question in prices]
        assert [await reads.profile_print(*question) for question in voices] == [await rows_fingerprint(session, *question) for question in voices]
    assert len({await reads.fx_print(*question) for question in rates}) == 4
    assert len({await reads.price_print(*question) for question in prices}) == 3
    assert len({await reads.profile_print(*question) for question in voices}) == 3


@pytest.mark.asyncio
async def test_a_caller_cannot_change_the_shared_rows(session):
    """The lists are the caller's: sorting or cutting one leaves the next caller's whole."""
    book = await _seed(session)
    reads = PortfolioReads(session)
    scope = {book.broker_a.id, book.broker_b.id}

    (await reads.movements(scope)).clear()
    (await reads.rights(book.owner.id)).clear()

    rows = await reads.movements(scope)
    assert [(row.date, row.id) for row in rows] == sorted((row.date, row.id) for row in rows)
    assert [row.id for row in rows] != sorted(row.id for row in rows)
    assert len(rows) == 6 and all(isinstance(row, Transaction) for row in rows)
    assert {right.broker_id for right in await reads.rights(book.owner.id)} == scope
