"""MF-K3 (workstream MF, wave 6) — the Dashboard's TWRR and simple ROI: the card and the line follow one rule.

What changed (``backend/app/services/portfolio/portfolio_service.py``, HEAD ``33b66ba1c`` → the working tree):

* the summary card's ``twrr_percent`` is ``returns.period_twrr(period_navs, period_cfs)``, the last point of
  ``period_twrr_series``: a portfolio emptied to exactly 0 keeps the return up to that day (developer, 23/12/2026),
  one in debt or that lost everything has none;
* the history's ``twrr`` points (``get_history_steps``) come from ``period_twrr_series`` too;
* the card's ``simple_roi_percent`` and the history's ``roi`` points count their capital from
  ``returns.period_roi_cash_flows``: the rebased flows, except when ``date_from`` precedes every snapshot — then every
  flow, so the first day's deposit counts as capital. HEAD's rebase left it out: ROI 0.

Tests:

- ``test_an_emptied_portfolio_keeps_its_twrr_on_card_and_line``: DEPOSIT 1 000 and BUY 10 × 100 on 03-03, close 110 on
  03-04, SELL all for 1 100 and WITHDRAWAL 1 100 on 03-05: NAV 0 on 03-05. The card and the history's point dated 03-05
  are 0.1, and so is the period's MWRR;
- ``test_a_range_before_the_portfolio_counts_the_first_deposit`` (red on HEAD): DEPOSIT 1 000 and BUY 10 × 100 on
  03-03, closes 100 / 105 / 112 on 03-03 / 03-04 / 03-05, read with ``date_from`` 03-01 (before the portfolio): the
  card's ``simple_roi_percent`` is the one without ``date_from``, 0.12; the history's ``roi`` points are the ones of
  the history without ``date_from``. HEAD: 0 and 0;
- ``TestGuards`` (green on HEAD and on the tree, concrete numbers from the book): without ``date_from`` ROI 0.12 and
  TWRR 0.12 (1 000 → 1 120 with no other flow); with ``date_from`` 03-04 (inside the history) the period opens on 1 050:
  ROI and TWRR (1 120 − 1 050) / 1 050 = 0.066667. And the card's TWRR is the last point of the line.

- ``TestThePortfolioThatWasEmptied`` (developer, 23/12/2026): the period's ROI and the one since the start, of a portfolio or a
  broker whose money was all taken out, are its gain on all the money that came in. ``TestTheMwrrOfThePortfolioThatWasEmptied``:
  its MWRR is the rate of that money up to the day it was emptied.

Red on HEAD ``33b66ba1c`` (the backend of that commit extracted with ``git archive``, this file copied into it), the
exact messages:

- ``test_a_range_before_the_portfolio_counts_the_first_deposit``: «simple_roi_percent 0 with date_from 2025-03-01
  before the portfolio: without date_from it is 0.120000».

It was red on the working tree's first wiring of MF-K3 too (2026-10-28): the service handed ``period_roi_cash_flows``
the flows of ``DerivedViewsBuilder.build_performance_inputs(date_from)``, which start from the opening state's baseline,
so a ``date_from`` before the first state had no flow for the first day's deposit and the ROI stayed 0. MF then added
``DerivedViewsBuilder.build_roi_cash_flows``, which reads the whole history's inputs in that case: green since.

The book, on a private SQLite file under ``tmp_path`` (the app schema, ``SQLModel.metadata.create_all``, an engine of
its own, ``sqlite+aiosqlite``, NullPool, disposed at teardown): one user owning one broker at 100 %, one EUR stock.
Every point of a history is found by its date (``date <= day <= through``), never by position.

Isolation: PURE with respect to the lane — no session on the lane's database, no server, no network. The report (L2),
WAC and engine blob caches (process-global) are emptied around each test. No sleep.

Runs in ``./dev.py test services roi-fifo-utils``; alone:
``./dev.py test services roi-fifo-utils test_portfolio_twrr_roi_card_and_line``.

Reference: backend/app/services/portfolio/portfolio_service.py (get_summary «5. Performance», get_history_steps),
backend/app/services/financial_math/returns.py (period_twrr, period_twrr_series, period_roi_cash_flows),
backend/app/services/financial_math/portfolio/derived_views.py (build_performance_inputs, build_roi_cash_flows).
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

import backend.app.services.financial_math.portfolio.engine as portfolio_engine_module
from backend.app.db.base import SQLModel  # every model, for create_all
from backend.app.db.models import Asset, AssetType, Broker, BrokerUserAccess, PriceHistory, Transaction, TransactionType, User, UserRole
from backend.app.schemas.common import OpenDateRangeModel
from backend.app.schemas.portfolio.data_quality import IssueCode
from backend.app.schemas.portfolio.history import PortfolioHistoryPoint
from backend.app.schemas.portfolio.report import PortfolioReportQuery
from backend.app.schemas.portfolio.summary import PortfolioSummary
from backend.app.services.portfolio import report as report_module
from backend.app.services.portfolio import wac as wac_module
from backend.app.services.portfolio.portfolio_service import PortfolioService
from backend.test_scripts.test_services.test_portfolio_twrr_new_money import _Book as _Ledger
from backend.test_scripts.test_services.test_portfolio_twrr_new_money import _buy, _day, _deposit, _Row, _step_on, _stored

D = Decimal
EUR = "EUR"

BEFORE = date(2025, 3, 1)
MAR_03 = date(2025, 3, 3)
MAR_04 = date(2025, 3, 4)
MAR_05 = date(2025, 3, 5)


# =============================================================================
# THE BOOK — a private SQLite file
# =============================================================================


@dataclass(frozen=True)
class _Scenario:
    """One EUR stock at one broker: the movements ``(type, day, quantity, amount)`` and the closes."""

    label: str
    movements: tuple[tuple[TransactionType, date, str, str], ...]
    closes: tuple[tuple[date, str], ...]


#: Bought on 03-03, worth 1 100 on 03-04, all sold and all withdrawn on 03-05: NAV 0.
EMPTIED = _Scenario(
    label="emptied",
    movements=(
        (TransactionType.DEPOSIT, MAR_03, "0", "1000"),
        (TransactionType.BUY, MAR_03, "10", "-1000"),
        (TransactionType.SELL, MAR_05, "-10", "1100"),
        (TransactionType.WITHDRAWAL, MAR_05, "0", "-1100"),
    ),
    closes=((MAR_03, "100"), (MAR_04, "110"), (MAR_05, "110")),
)
#: Bought on 03-03, and on 03-05 the units go for nothing: NAV 0, with no money out.
ALL_LOST = _Scenario(
    label="all-lost",
    movements=((TransactionType.DEPOSIT, MAR_03, "0", "1000"), (TransactionType.BUY, MAR_03, "10", "-1000"), (TransactionType.ADJUSTMENT, MAR_05, "-10", "0")),
    closes=((MAR_03, "100"), (MAR_04, "110"), (MAR_05, "110")),
)
#: One deposit and one buy on 03-03, the price rising to 112 on 03-05: 1 000 → 1 120.
YOUNG = _Scenario(
    label="young",
    movements=((TransactionType.DEPOSIT, MAR_03, "0", "1000"), (TransactionType.BUY, MAR_03, "10", "-1000")),
    closes=((MAR_03, "100"), (MAR_04, "105"), (MAR_05, "112")),
)


@dataclass(frozen=True)
class _Book:
    engine: AsyncEngine
    user_id: int
    broker_id: int


async def _seed(engine: AsyncEngine, scenario: _Scenario) -> _Book:
    """The scenario's ledger, owned by a new user, committed to the private file."""
    tag = uuid4().hex[:12]
    async with AsyncSession(engine, expire_on_commit=False) as session:
        user = User(username=f"mfk3_{scenario.label}_{tag}", email=f"mfk3_{tag}@test.com", hashed_password="fakehash", is_active=True)
        broker = Broker(name=f"MF-K3 {scenario.label} {tag}")
        asset = Asset(display_name=f"MF-K3 {scenario.label} {tag}", currency=EUR, asset_type=AssetType.STOCK)
        session.add_all([user, broker, asset])
        await session.flush()
        session.add_all(
            [
                BrokerUserAccess(broker_id=broker.id, user_id=user.id, role=UserRole.OWNER, share_percentage=D("1")),
                *(
                    Transaction(
                        broker_id=broker.id,
                        asset_id=None if kind in (TransactionType.DEPOSIT, TransactionType.WITHDRAWAL) else asset.id,
                        type=kind,
                        date=day,
                        quantity=D(quantity),
                        amount=D(amount),
                        currency=EUR,
                    )
                    for kind, day, quantity, amount in scenario.movements
                ),
                *(PriceHistory(asset_id=asset.id, date=day, open=D(close), high=D(close), low=D(close), close=D(close), volume=D("1"), currency=EUR, source_plugin_key="mfk3_test") for day, close in scenario.closes),
            ]
        )
        await session.commit()
        return _Book(engine=engine, user_id=user.id, broker_id=broker.id)


@asynccontextmanager
async def _private_book(directory: Path, scenario: _Scenario) -> AsyncIterator[_Book]:
    """The app schema and the scenario's ledger on a private SQLite file under ``directory``; the engine disposed after."""
    engine = create_async_engine(f"sqlite+aiosqlite:///{directory / f'mfk3_{scenario.label}.sqlite'}", poolclass=NullPool)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)
        yield await _seed(engine, scenario)
    finally:
        await engine.dispose()


def _clear_portfolio_caches() -> None:
    """Empty the report (layer 2), WAC and engine blob caches."""
    report_module._portfolio_l2_cache.clear()
    wac_module._wac_cache.clear()
    portfolio_engine_module._portfolio_blob_cache.clear()


@pytest.fixture(autouse=True)
def no_cached_portfolio(request):
    """No report, WAC or engine blob crosses into or out of a test: each private file numbers its rows from 1."""
    _clear_portfolio_caches()
    request.addfinalizer(_clear_portfolio_caches)


async def _summary(book: _Book, date_from: date | None) -> PortfolioSummary:
    _clear_portfolio_caches()
    async with AsyncSession(book.engine, expire_on_commit=False) as session:
        return await PortfolioService(session).get_summary(user_id=book.user_id, broker_ids=[book.broker_id], target_currency_override=EUR, date_from=date_from, date_to=MAR_05)


async def _history(book: _Book, date_from: date | None) -> list[PortfolioHistoryPoint]:
    _clear_portfolio_caches()
    async with AsyncSession(book.engine, expire_on_commit=False) as session:
        return await PortfolioService(session).get_history(user_id=book.user_id, broker_ids=[book.broker_id], target_currency_override=EUR, date_from=date_from, date_to=MAR_05)


def _point_on(history: list[PortfolioHistoryPoint], day: date) -> PortfolioHistoryPoint:
    """The step of the history that holds ``day`` (``date <= day <= through``), found by its dates."""
    found = [point for point in history if point.date <= day <= (point.through or point.date)]
    assert len(found) == 1, f"one step holds {day}: {[(point.date, point.through) for point in history]}"
    return found[0]


# =============================================================================
# THE TESTS
# =============================================================================


class TestTheCardAndTheLineAgree:
    @pytest.mark.asyncio
    async def test_an_emptied_portfolio_keeps_its_twrr_on_card_and_line(self, tmp_path):
        """NAV 0 on 03-05: the card and the line's 03-05 point say the return up to that day, the MWRR too."""
        async with _private_book(tmp_path, EMPTIED) as book:
            summary = await _summary(book, None)
            history = await _history(book, None)

        last = _point_on(history, MAR_05)
        assert last.nav_value.amount == 0, f"precondition: the portfolio emptied on 03-05, NAV {last.nav_value.amount}"
        assert _point_on(history, MAR_04).twrr == D("0.1"), f"precondition: +10 % on 03-04, got {_point_on(history, MAR_04).twrr}"
        assert summary.twrr_percent == last.twrr == D("0.1"), "the card is the line's last point"
        assert (summary.mwrr_cumulative_percent, summary.timing_effect_percent) == (D("0.1"), D("0")), "one deposit: nothing to time"

    @pytest.mark.asyncio
    async def test_a_range_before_the_portfolio_counts_the_first_deposit(self, tmp_path):
        """``date_from`` 03-01, before the first day: the ROI's capital is the 03-03 deposit, as without ``date_from``
        — the card's ROI and the line's ROI points are the whole history's."""
        async with _private_book(tmp_path, YOUNG) as book:
            whole = await _summary(book, None)
            before = await _summary(book, BEFORE)
            whole_history = await _history(book, None)
            before_history = await _history(book, BEFORE)

        assert whole.simple_roi_percent == D("0.12"), f"precondition: 1 000 → 1 120 without date_from, got {whole.simple_roi_percent}"
        assert before.simple_roi_percent != 0, f"simple_roi_percent {before.simple_roi_percent} with date_from {BEFORE} before the portfolio: without date_from it is {whole.simple_roi_percent}"
        assert before.simple_roi_percent == whole.simple_roi_percent, f"simple_roi_percent {before.simple_roi_percent} with date_from {BEFORE}, {whole.simple_roi_percent} without"
        for day in (MAR_03, MAR_04, MAR_05):
            assert _point_on(before_history, day).roi == _point_on(whole_history, day).roi, f"roi on {day}: {_point_on(before_history, day).roi} with date_from {BEFORE}, {_point_on(whole_history, day).roi} without"
        assert _point_on(before_history, MAR_05).roi == D("0.12")


class TestGuards:
    """Green on HEAD and on the tree: an ordinary book, ``date_from`` None or inside the history."""

    @pytest.mark.asyncio
    async def test_without_date_from(self, tmp_path):
        """1 000 → 1 050 → 1 120, one deposit on the first day: ROI 0.12, TWRR 0.12; the card is the last point."""
        async with _private_book(tmp_path, YOUNG) as book:
            summary = await _summary(book, None)
            history = await _history(book, None)

        assert summary.simple_roi_percent == D("0.12"), f"simple_roi_percent {summary.simple_roi_percent}"
        assert summary.twrr_percent == D("0.12"), f"twrr_percent {summary.twrr_percent}"
        assert _point_on(history, MAR_05).twrr == summary.twrr_percent, "the card is the line's last point"

    @pytest.mark.asyncio
    async def test_date_from_inside_the_history(self, tmp_path):
        """From 03-04 the period opens on 1 050 and ends on 1 120: ROI and TWRR 70 / 1 050 = 0.066667."""
        async with _private_book(tmp_path, YOUNG) as book:
            summary = await _summary(book, MAR_04)
            history = await _history(book, MAR_04)

        assert summary.simple_roi_percent == D("0.066667"), f"simple_roi_percent {summary.simple_roi_percent}"
        assert summary.twrr_percent == D("0.066667"), f"twrr_percent {summary.twrr_percent}"
        assert _point_on(history, MAR_05).twrr == summary.twrr_percent, "the card is the line's last point"
        assert _point_on(history, MAR_05).roi == summary.simple_roi_percent, "the line's last ROI is the card's"


class TestTheLineFieldsOfTheChart:
    """K7a L7 (DEC-8.1): the Dashboard's positions chart draws the portfolio line from two fields the history carries, instead of
    computing them in the browser. ``twrr_base100`` is the TWRR on an index of 100 (``100 × (1 + twrr)``, the point's own TWRR: None
    where it is None); ``pnl_from_start`` is the point's ``total_pnl`` less the ``total_pnl`` of the history's first point, so the
    window asked for is the origin, never a zoom of the browser. Neither is rounded."""

    @pytest.mark.asyncio
    async def test_the_whole_history(self, tmp_path):
        """1 000 → 1 050 → 1 120 (P&L 0 → 50 → 120, TWRR 0 → 0.05 → 0.12)."""
        async with _private_book(tmp_path, YOUNG) as book:
            history = await _history(book, None)

        assert [_point_on(history, day).twrr_base100 for day in (MAR_03, MAR_04, MAR_05)] == [D("100"), D("105"), D("112")]
        assert [_point_on(history, day).pnl_from_start.amount for day in (MAR_03, MAR_04, MAR_05)] == [D("0"), D("50"), D("120")]
        assert _point_on(history, MAR_05).pnl_from_start.code == EUR

    @pytest.mark.asyncio
    async def test_a_window_inside_the_history_starts_both_from_its_first_point(self, tmp_path):
        """From 03-04: the line starts at 100 and 0 there; on 03-05 the TWRR is 0.066667 and the P&L 120 − 50 = 70."""
        async with _private_book(tmp_path, YOUNG) as book:
            history = await _history(book, MAR_04)

        assert history[0].date == MAR_04
        assert history[0].twrr_base100 == D("100")
        assert history[0].pnl_from_start.amount == D("0")
        assert _point_on(history, MAR_05).twrr_base100 == D("106.6667"), "100 × (1 + 0.066667), unrounded"
        assert _point_on(history, MAR_05).pnl_from_start.amount == D("70")

    @pytest.mark.asyncio
    async def test_no_base_100_where_there_is_no_twrr_but_the_pnl_is_still_there(self, tmp_path):
        """All lost on 03-05 (the units taken out for nothing): no TWRR, no index point; the P&L from the start is −1 000."""
        async with _private_book(tmp_path, ALL_LOST) as book:
            history = await _history(book, None)

        point = _point_on(history, MAR_05)
        assert point.nav_value.amount == 0, "precondition: nothing left on 03-05"
        assert point.twrr is None
        assert point.twrr_base100 is None, "no TWRR, no index: never 100 × (1 + 0)"
        assert point.pnl_from_start.amount == point.total_pnl.amount - _point_on(history, MAR_03).total_pnl.amount == D("-1000")

    @pytest.mark.asyncio
    async def test_the_base_100_of_an_emptied_portfolio_stands_still(self, tmp_path):
        async with _private_book(tmp_path, EMPTIED) as book:
            history = await _history(book, None)

        assert _point_on(history, MAR_04).twrr_base100 == _point_on(history, MAR_05).twrr_base100 == D("110")


T = TransactionType
#: 1 000 in on day 0, all of it in A: worth 1 100 on day 1 and 1 210 from day 2 on.
BOUGHT = (_deposit(0, "1000"), _buy(0, "A", "10", "1000"))
CLOSES = {"A": {0: 100, 1: 110, 2: 121}}


def _out(day: int, amount: str, broker: str = "main") -> _Row:
    return _Row(T.WITHDRAWAL, day, amount=f"-{amount}", broker=broker)


def _sold_and_out(proceeds: str, day: int = 2, units: str = "10") -> tuple[_Row, ...]:
    return _Row(T.SELL, day, f"-{units}", proceeds, "A"), _out(day, proceeds)


def _taken_away(day: int) -> _Row:
    return _Row(T.ADJUSTMENT, day, "-10", asset="A")


class TestThePortfolioThatWasEmptied:
    """The ROI is the gain on all the money that came in: the period's (its opening value, then its deposits), card and line,
    and the one beside the Total P&L, whose period is the whole history. Each pair is counted by hand from the rows."""

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("rows", "start", "last", "value", "period", "life"),
        [
            pytest.param([*BOUGHT, *_sold_and_out("979")], 1, 4, "0", -121 / D(1100), -21 / D(1000), id="sold-at-a-loss"),
            pytest.param([*BOUGHT, *_sold_and_out("1221")], 1, 4, "0", 121 / D(1100), 221 / D(1000), id="sold-at-a-gain"),
            pytest.param([*BOUGHT, _deposit(2, "1000"), _buy(2, "A", "8", "1000"), *_sold_and_out("1890", day=3, units="18")], 1, 4, "0", -210 / D(2100), -110 / D(2000), id="two-deposits"),
            pytest.param([*BOUGHT, _deposit(1, "500"), _out(1, "300"), *_sold_and_out("1100"), _out(2, "200")], 0, 4, "0", 100 / D(1200), 100 / D(1200), id="in-and-out-on-one-day"),
            pytest.param([_Row(T.ADJUSTMENT, 0, "10", asset="A", unit_cost="80"), *_sold_and_out("1000")], 1, 4, "0", -100 / D(1100), 200 / D(800), id="in-kind-capital"),
            pytest.param([*BOUGHT, *_sold_and_out("979"), _deposit(3, "500")], 1, 4, "500", -121 / D(1600), -21 / D(1500), id="refilled"),
            pytest.param([*BOUGHT, *_sold_and_out("979"), _Row(T.FEE, 3, amount="-2")], 1, 4, "-2", -123 / D(1100), -23 / D(1000), id="then-in-debt-by-a-fee"),
            pytest.param([*BOUGHT, *_sold_and_out("979")], -5, 4, "0", -21 / D(1000), -21 / D(1000), id="from-before-the-first-day"),
            # Lost, not withdrawn: a closed investment all the same
            pytest.param([*BOUGHT, _deposit(0, "500"), _out(1, "500"), _taken_away(2)], 0, 4, "0", -1000 / D(1500), -1000 / D(1500), id="withdrawn-in-part-then-all-lost"),
            pytest.param([*BOUGHT, _taken_away(2), _deposit(3, "500"), _out(4, "500")], 1, 4, "0", -1100 / D(1600), -1000 / D(1500), id="all-lost-then-filled-and-emptied"),
            pytest.param([*BOUGHT, _taken_away(2), _deposit(3, "500"), _out(4, "200")], 1, 4, "300", -1100 / D(1600), -1000 / D(1500), id="all-lost-then-filled-and-withdrawn-in-part"),
            # The period does not hold the day it was emptied: its own ROI is as it was, the one since the start is not
            pytest.param([*BOUGHT, *_sold_and_out("979"), _deposit(4, "500"), _Row(T.INTEREST, 5, amount="50")], 3, 5, "550", 50 / D(500), 29 / D(1500), id="from-inside-the-empty-stretch"),
            pytest.param([*BOUGHT, *_sold_and_out("979")], 3, 4, "0", D(0), -21 / D(1000), id="wholly-inside-the-empty-stretch"),
        ],
    )
    async def test_the_gain_on_all_the_money_that_came_in(self, tmp_path, rows, start, last, value, period, life):
        await self._check(tmp_path, rows, start, last, value, period, life)

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("rows", "start", "last", "value", "period", "life"),
        [
            pytest.param([*BOUGHT], 1, 2, "1210", 110 / D(1100), 210 / D(1000), id="never-emptied"),
            pytest.param([*BOUGHT, _Row(T.SELL, 2, "-9", "1089", "A"), _out(2, "1089")], 1, 2, "121", 110 / D(11), D(0), id="withdrawn-almost-all"),
            pytest.param([*BOUGHT, _taken_away(2)], 1, 4, "0", D(-1), D(-1), id="all-lost"),
            pytest.param([*BOUGHT, _taken_away(2), _deposit(3, "500")], 1, 4, "500", -1100 / D(1600), -1000 / D(1500), id="all-lost-then-money-in"),
        ],
    )
    async def test_what_the_net_of_the_deposits_says_too(self, tmp_path, rows, start, last, value, period, life):
        await self._check(tmp_path, rows, start, last, value, period, life)

    @pytest.mark.asyncio
    async def test_a_broker_emptied_by_a_transfer(self, tmp_path):
        """The units leave «main» on day 2, worth 1 210: that is what came out of it. The whole portfolio was never emptied."""
        moved = (_Row(T.TRANSFER, 2, "-10", asset="A", name="leaves"), _Row(T.TRANSFER, 2, "10", asset="A", broker="other", pair="leaves"))
        async with _stored(tmp_path, _Ledger([*BOUGHT, *moved], CLOSES)) as stored:
            assert await self._read(stored, 1, 4, "0", "main") == (D("0.1"), D("0.21"))
            assert await self._read(stored, 1, 4, "1210") == (D("0.1"), D("0.21"))

    @pytest.mark.asyncio
    async def test_a_day_without_a_value_closes_nothing(self, tmp_path):
        """1 500 in and 500 out; on day 2 the A become B, which has no price before day 3: 1 210 on 1 000, not on 1 500."""
        became = _Row(T.ADJUSTMENT, 2, "10", asset="B")
        async with _stored(tmp_path, _Ledger([*BOUGHT, _deposit(0, "500"), _out(1, "500"), _taken_away(2), became], {**CLOSES, "B": {3: 121}})) as stored:
            assert await self._read(stored, 0, 4, "1210") == (D("0.21"), D("0.21"))

    @pytest.mark.asyncio
    async def test_a_broker_that_lost_everything(self, tmp_path):
        """«main» gave 500 back of its 1 500, then lost the rest. The whole portfolio keeps the 1 000 of «other»: never at 0."""
        rows = [*BOUGHT, _deposit(0, "500"), _deposit(0, "1000", broker="other"), _out(1, "500"), _taken_away(2)]
        async with _stored(tmp_path, _Ledger(rows, CLOSES)) as stored:
            assert [round(roi, 6) for roi in await self._read(stored, 0, 4, "0", "main")] == [D("-0.666667")] * 2
            assert await self._read(stored, 0, 4, "1000") == (D("-0.5"), D("-0.5"))

    async def _check(self, tmp_path, rows, start, last, value, period, life) -> None:
        async with _stored(tmp_path, _Ledger(rows, CLOSES)) as stored:
            card, since_the_start = await self._read(stored, start, last, value)
        assert (card, round(since_the_start, 6)) == (round(period, 6), round(life, 6))

    @staticmethod
    async def _read(stored, start: int, last: int, value: str, broker: str | None = None) -> tuple[Decimal, Decimal]:
        """The two ROI. Precondition: the value on the last day. The card is the line's last point."""
        _clear_portfolio_caches()
        query = PortfolioReportQuery(broker_ids=[stored.brokers[broker]] if broker else None, date_range=OpenDateRangeModel(start=_day(start), end=_day(last)), target_currency=EUR, include_summary=True, include_history=True)
        report = await PortfolioService(stored.db).get_report(stored.user_id, query)
        assert report.summary.net_worth.amount == D(value), "precondition"
        assert report.summary.simple_roi_percent == _step_on(report, last).roi, "the card is the line's last point"
        return report.summary.simple_roi_percent, report.summary.total_gain_loss_percent


#: 1 000 in on day 0, all of it in A, worth 1 050 from day 150 on.
HELD = (_deposit(0, "1000"), _buy(0, "A", "10", "1000"))
HELD_CLOSES = {"A": {0: 100, 150: 105}}
SOLD_AT_A_LOSS = (*HELD, *_sold_and_out("890", day=312))
SOLD_AT_A_GAIN = (*HELD, *_sold_and_out("1110", day=312))


def _balancing_rate(amounts: dict[int, float]) -> float:
    """The annual rate that takes the dated amounts to zero, by bisection: not the solver under test."""

    def net(rate: float) -> float:
        return sum(amount * (1 + rate) ** (-day / 365) for day, amount in amounts.items())

    low, high = -0.9, 5.0
    assert net(low) > 0 > net(high), "precondition: one change of sign in between"
    for _ in range(100):
        middle = (low + high) / 2
        low, high = (middle, high) if net(middle) > 0 else (low, middle)
    return low


class TestTheMwrrOfThePortfolioThatWasEmptied:
    """TJ-B12: the rate that balances what came in and what came out up to the day it was emptied, card and line, with the timing
    effect and without the «MWRR not calculable» notice. ``amounts``: less than zero what was put in, day by day."""

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("rows", "start", "last", "value", "amounts", "days"),
        [
            pytest.param(SOLD_AT_A_LOSS, 0, 312, "0", {0: -1000, 312: 890}, 312, id="at-a-loss-on-the-day"),
            pytest.param(SOLD_AT_A_LOSS, 0, 677, "0", {0: -1000, 312: 890}, 312, id="at-a-loss-a-year-later"),
            pytest.param(SOLD_AT_A_GAIN, 0, 340, "0", {0: -1000, 312: 1110}, 312, id="at-a-gain"),
            pytest.param([*HELD, _deposit(150, "600"), _Row(T.SELL, 312, "-10", "1080", "A"), _out(312, "1680")], 0, 340, "0", {0: -1000, 150: -600, 312: 1680}, 312, id="two-deposits"),
            pytest.param([*SOLD_AT_A_LOSS, _deposit(340, "200")], 0, 341, "200", {0: -1000, 312: 890, 340: -200, 341: 200}, 313, id="refilled-after-a-loss"),
            pytest.param([*SOLD_AT_A_GAIN, _deposit(340, "60")], 0, 341, "60", {0: -1000, 312: 1110, 340: -60, 341: 60}, 313, id="refilled-after-a-gain"),
            pytest.param([*SOLD_AT_A_GAIN, _Row(T.INTEREST, 330, amount="5")], 0, 330, "5", {0: -1000, 312: 1110}, 312, id="on-the-day-an-interest-arrives-late"),
            pytest.param([*SOLD_AT_A_GAIN, _Row(T.INTEREST, 330, amount="5")], 0, 331, "5", {0: -1000, 312: 1110, 331: 5}, 313, id="the-day-after-it"),
            pytest.param(SOLD_AT_A_LOSS, 200, 340, "0", {0: -1050, 112: 890}, 112, id="from-inside"),
        ],
    )
    async def test_card_and_line(self, tmp_path, rows, start, last, value, amounts, days):
        summary, point = await self._read(tmp_path, rows, start, last, value)

        rate = _balancing_rate(amounts)
        assert summary.mwrr_annualized_percent == pytest.approx(D(repr(rate)), abs=D("0.000001"))
        assert summary.mwrr_cumulative_percent == pytest.approx(D(repr((1 + rate) ** (days / 365) - 1)), abs=D("0.000001"))
        assert summary.mwrr_period_days == days
        assert (point.annualized, point.cumulative) == (summary.mwrr_annualized_percent, summary.mwrr_cumulative_percent), "the card is the line's last point"
        assert summary.timing_effect_percent == summary.mwrr_cumulative_percent - summary.twrr_percent
        if len([amount for amount in amounts.values() if amount < 0]) == 1 and value == "0":
            assert abs(summary.timing_effect_percent) <= D("0.000001"), "one deposit: nothing to time"
        assert not self._says_not_calculable(summary)

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("rows", "value"),
        [
            pytest.param([*HELD, _taken_away(312)], "0", id="all-lost"),
            pytest.param([*HELD, _deposit(0, "500"), _out(100, "500"), _taken_away(312)], "0", id="withdrawn-in-part-then-all-lost"),
            pytest.param([*SOLD_AT_A_LOSS, _Row(T.FEE, 320, amount="-2")], "-2", id="emptied-then-in-debt"),
            pytest.param([*HELD, _Row(T.SELL, 312, "-10", "1110", "A"), _out(312, "1109")], "1", id="a-euro-is-left"),
        ],
    )
    async def test_no_rate_and_the_notice_says_so(self, tmp_path, rows, value):
        summary, point = await self._read(tmp_path, rows, 0, 340, value)
        assert (summary.mwrr_annualized_percent, summary.mwrr_cumulative_percent, summary.timing_effect_percent) == (None, None, None)
        assert (point.annualized, point.cumulative) == (None, None)
        assert self._says_not_calculable(summary)

    @staticmethod
    def _says_not_calculable(summary) -> bool:
        return any(issue.code == IssueCode.MWRR_NOT_CALCULABLE for issue in summary.data_quality.issues)

    @staticmethod
    async def _read(tmp_path, rows, start: int, last: int, value: str):
        """The summary and the line's last point. Precondition: the value on the last day."""
        async with _stored(tmp_path, _Ledger(rows, HELD_CLOSES)) as stored:
            _clear_portfolio_caches()
            query = PortfolioReportQuery(date_range=OpenDateRangeModel(start=_day(start), end=_day(last)), target_currency=EUR, include_summary=True, include_history=True)
            report = await PortfolioService(stored.db).get_report(stored.user_id, query)
        assert report.summary.net_worth.amount == D(value), "precondition"
        assert report.mwrr_line[-1].date == _day(last)
        return report.summary, report.mwrr_line[-1]
