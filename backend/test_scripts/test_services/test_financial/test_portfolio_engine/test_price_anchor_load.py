"""L10 (lane K8 of 1.5) — the portfolio engine loads each asset's prices from its anchor, not from its first stored price.

The anchor of an asset is its last close on or before the day before its first movement (in the scope, or on the outside
leg of a transfer): no day of the replay reads an older price. Before L10 the engine loaded every stored price of every
held asset up to the end of the range (``select(PriceHistory)``, whole ORM rows), whatever the period asked.

The oracle is the old load, copied below verbatim (``_load_price_rows_today``) and patched in through the seam
``PortfolioCalculationEngine._load_price_rows``. Each test runs the same request twice on a private SQLite book — with
the product's load, then with the old one — and compares the results field by field, every Decimal by ``as_tuple()``.

The book (report EUR, user U, brokers A and B in the scope, broker C of another user outside it):

- X (USD) priced every day from 2023-01-02, two years before its first buy (2024-03-05): the long history the anchor drops;
- Y (EUR) with no price before its first buy (2024-03-12): its quotes start on 2024-03-20, a trade marks it until then;
- W (EUR) priced weekly, a row without a close on the day before its first buy (2024-03-10): the anchor is the older
  close (2024-03-04), the one the replay carries past the empty row;
- S (EUR) bought on 2024-03-06 and split 2:1 on 2024-04-10 (an ADJUSTMENT linked to a SPLIT event);
- T (EUR) sent by broker C on 2024-03-02 and received at broker B on 2024-03-15: its first movement is the outside leg;
- F (EUR) first bought on 2024-06-10, after the range;
- Z quoted in GBP in 2023 and in EUR from 2024: a currency used only before its first movement (2024-03-05), with one
  stale GBP rate. The old load put GBP among the valuation currencies; the new one does not. Z sits in its own book,
  where that one difference of the load is checked to reach nothing the report shows.

What is tested:

1. ``TestTheLoadIsTheAnchor`` — the rows each asset loads: from its anchor on, fewer than the old load (non-vacuity),
   nothing before; W's anchor is the close behind the empty row; F loads its last close of the range.
2. ``TestTheReplayIsTheOldOne`` — ``PortfolioCalculationEngine.calculate`` (candles, positions, acquisition funding):
   every daily state over the whole range, the end state, the other fields of the result, and the marks of each asset on
   every day of the range from the day before its first movement (before it the asset is held nowhere and its price,
   read by nobody, may be missing: the one difference measured, on the marks of X, W, S and F before that day); with a period (2024-03-04 … 2024-04-30), with the full history, and with a period that ends on W's first day.
3. ``TestTheReportIsTheOldOne`` — ``PortfolioService.get_report`` with every section, on the same three periods.
4. ``TestACurrencyUsedOnlyBeforeTheFirstMovement`` — Z's book: GBP leaves the load (precondition), and the report is
   the old one, bit for bit: a currency the replay never values with reaches no figure and no data-quality line.
5. ``TestThePriceApiKeepsTheWholeHistory`` — the anchor is the engine's alone: after a report, the price API (charts,
   exports, «MAX») still answers an asset's whole stored history, from its first price.
6. ``TestAnAssetNotYetHeldChangesNothing`` — the one change of the figures, chosen (coordinator, 14/12/2026, option A,
   then 1): H is quoted on working days, C also on weekends and bought later, on a Wednesday or on a Monday. Every day
   before C's first buy, the day before it included (C's anchor, a Sunday for the Monday buy), is the day of the same
   book without C, P&L candle included: C's quotes make no day dirty before C is held (``DailyStateBuilder``'s
   ``first_movements``), so a Saturday is quiet and carries Friday's candle, the rule of the quiet days. Before, C's
   quote made that Saturday dirty and drew it flat: the P&L depended on an asset not yet held (measured on the lane
   database: five weekend candles per user).
7. ``TestTheAgeOfAPrice`` — a price turns stale on the same day as with the old load: P (last quote long before its
   arrival) and R (whose price turns stale before it is held) are stale on arrival, Q from the day its price turns
   stale after its arrival; the day R's price turns stale, before R is held, stays quiet.
"""

from __future__ import annotations

import dataclasses
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Optional
from uuid import uuid4

import pytest
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

import backend.app.services.financial_math.portfolio.engine as portfolio_engine_module
from backend.app.db.base import SQLModel  # every model, for create_all
from backend.app.db.models import Asset, AssetEvent, AssetEventType, AssetType, Broker, BrokerUserAccess, FxRate, PriceHistory, Transaction, TransactionType, User, UserRole
from backend.app.schemas.common import MinStartDateRangeModel, OpenDateRangeModel
from backend.app.schemas.portfolio.report import PortfolioReportQuery
from backend.app.schemas.prices import FAPriceQueryItem
from backend.app.services.assets.price_query import PriceQueryOperations
from backend.app.services.financial_math.portfolio.engine import PortfolioCalculationEngine
from backend.app.services.platform.data_quality_thresholds import first_stale_day
from backend.app.services.portfolio import report as report_module
from backend.app.services.portfolio import wac as wac_module
from backend.app.services.portfolio.portfolio_service import PortfolioService
from backend.test_scripts.test_utils import print_section, print_success

EUR, USD, GBP = "EUR", "USD", "GBP"
HISTORY_START = date(2023, 1, 2)
START, END = date(2024, 3, 4), date(2024, 4, 30)
W_FIRST = date(2024, 3, 10)
#: The periods every comparison runs on: a period, the full history (None), a period that ends on W's first day.
PERIODS: tuple[tuple[Optional[date], Optional[date]], ...] = ((START, END), (None, END), (START, W_FIRST))

REAL_LOAD = PortfolioCalculationEngine._load_price_rows


# =============================================================================
# THE OLD LOAD — step 6 of ``_compute_uncached`` before L10, verbatim but for the signature
# =============================================================================


async def _load_price_rows_today(self, first_movements, actual_to, *, include_candles):
    held_asset_ids = set(first_movements)
    price_map: dict[int, list[tuple[date, Decimal, str]]] = {}
    ohlc_map: dict[int, dict[date, tuple[Optional[Decimal], Optional[Decimal], Optional[Decimal]]]] = {}
    if held_asset_ids:
        price_stmt = select(PriceHistory).where(PriceHistory.asset_id.in_(held_asset_ids)).where(PriceHistory.date <= actual_to).order_by(PriceHistory.asset_id, PriceHistory.date)
        price_result = await self.db.execute(price_stmt)
        for ph in price_result.scalars().all():
            price_map.setdefault(ph.asset_id, []).append((ph.date, ph.close, ph.currency))
            if include_candles:
                ohlc_map.setdefault(ph.asset_id, {})[ph.date] = (ph.open, ph.high, ph.low)
    return price_map, ohlc_map


# =============================================================================
# HELPERS
# =============================================================================


def _deep_bits(value: object) -> object:
    """Any nested value with every Decimal as ``as_tuple()`` (``==`` alone takes 1.0 for 1.000)."""
    if isinstance(value, BaseModel):
        return _deep_bits(value.model_dump())
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {field.name: _deep_bits(getattr(value, field.name)) for field in dataclasses.fields(value)}
    if isinstance(value, Decimal):
        return ("Decimal", value.as_tuple())
    if isinstance(value, dict):
        return {repr(key) if not isinstance(key, str) else key: _deep_bits(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_deep_bits(item) for item in value]
    if isinstance(value, (set, frozenset)):
        return sorted((_deep_bits(item) for item in value), key=repr)
    return value


def _differences(left: object, right: object, path: str = "result") -> list[str]:
    """The paths where two ``_deep_bits`` trees differ."""
    if type(left) is not type(right):
        return [f"{path}: {left!r} vs {right!r}"]
    if isinstance(left, dict):
        found = [f"{path}.{key}: only on one side" for key in sorted(set(left) ^ set(right), key=repr)]
        for key in sorted(set(left) & set(right), key=repr):
            found += _differences(left[key], right[key], f"{path}.{key}")
        return found
    if isinstance(left, list):
        if len(left) != len(right):
            return [f"{path}: {len(left)} items vs {len(right)}"]
        found = []
        for index, (item_left, item_right) in enumerate(zip(left, right, strict=True)):
            found += _differences(item_left, item_right, f"{path}[{index}]")
        return found
    return [] if left == right else [f"{path}: {left!r} vs {right!r}"]


def _show(differences: list[str], shown: int = 12) -> str:
    more = f"\n  … and {len(differences) - shown} more" if len(differences) > shown else ""
    return "\n  " + "\n  ".join(differences[:shown]) + more


def _clear_portfolio_caches() -> None:
    report_module._portfolio_l2_cache.clear()
    wac_module._wac_cache.clear()
    portfolio_engine_module._portfolio_blob_cache.clear()


@pytest.fixture(autouse=True)
def no_cached_portfolio(request):
    """No report, WAC or engine blob crosses into or out of a test, nor from one load to the other: a cached result
    would answer the second run, and the comparison would be green by construction."""
    _clear_portfolio_caches()
    request.addfinalizer(_clear_portfolio_caches)


@asynccontextmanager
async def _private_engine(directory: Path, name: str) -> AsyncIterator[AsyncEngine]:
    """The app schema on a private SQLite file under ``directory``; the engine disposed after."""
    engine = create_async_engine(f"sqlite+aiosqlite:///{directory / f'l10_{name}.sqlite'}", poolclass=NullPool)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)
        yield engine
    finally:
        await engine.dispose()


def _days(first: date, last: date, step: int = 1) -> list[date]:
    return [first + timedelta(days=offset) for offset in range(0, (last - first).days + 1, step)]


@dataclass(frozen=True)
class _Book:
    engine: AsyncEngine
    user_id: int
    assets: dict[str, int]


def _price(asset: Asset, day: date, close: Optional[Decimal], currency: str) -> PriceHistory:
    high_low = (close + 1, close - 1) if close is not None else (None, None)
    return PriceHistory(asset_id=asset.id, date=day, open=close, high=high_low[0], low=high_low[1], close=close, volume=Decimal("1"), currency=currency, source_plugin_key="l10_anchor")


def _row(broker: Broker, tx_type: TransactionType, day: date, amount: str, currency: Optional[str], asset: Asset | None = None, quantity: str = "0", **extra) -> Transaction:
    return Transaction(broker_id=broker.id, asset_id=asset.id if asset else None, type=tx_type, date=day, quantity=Decimal(quantity), amount=Decimal(amount), currency=currency, **extra)


async def _seed_main_book(engine: AsyncEngine) -> _Book:
    """X, Y, W, S, T and F as the module docstring says; EUR/USD weekly from 2022-12-05."""
    tag = uuid4().hex[:12]
    async with AsyncSession(engine, expire_on_commit=False) as session:
        user, other = (User(username=f"l10_{name}_{tag}", email=f"l10_{name}_{tag}@test.com", hashed_password="fakehash", is_active=True) for name in ("u", "v"))
        broker_a, broker_b, broker_c = (Broker(name=f"L10 {name} {tag}") for name in "ABC")
        assets = {name: Asset(display_name=f"L10 {name} {tag}", currency=USD if name == "X" else EUR, asset_type=AssetType.STOCK) for name in "XYWSTF"}
        session.add_all([user, other, broker_a, broker_b, broker_c, *assets.values()])
        await session.flush()
        session.add_all([BrokerUserAccess(broker_id=broker.id, user_id=user.id, role=UserRole.OWNER, share_percentage=Decimal("1")) for broker in (broker_a, broker_b)])
        session.add(BrokerUserAccess(broker_id=broker_c.id, user_id=other.id, role=UserRole.OWNER, share_percentage=Decimal("1")))
        x, y, w, s, t, f = (assets[name] for name in "XYWSTF")
        for index, day in enumerate(_days(HISTORY_START, date(2024, 6, 30))):
            session.add(_price(x, day, Decimal("100") + Decimal(index) / 4, USD))
            if day >= date(2024, 3, 20):
                session.add(_price(y, day, Decimal("40") + Decimal(index) / 10, EUR))
            if index % 3 == 0:
                session.add(_price(s, day, Decimal("80") - Decimal(index) / 20, EUR))
                session.add(_price(t, day, Decimal("30") + Decimal(index) / 50, EUR))
                session.add(_price(f, day, Decimal("10") + Decimal(index) / 100, EUR))
        for day in _days(HISTORY_START, date(2024, 6, 30), 7):  # every Monday, so 2024-03-04 is one
            session.add(_price(w, day, Decimal("60") + Decimal(day.toordinal() % 97) / 10, EUR))
        session.add(_price(w, W_FIRST - timedelta(days=1), None, EUR))  # the empty row on the would-be anchor
        session.add_all([FxRate(date=day, base=EUR, quote=USD, rate=Decimal("1.08") + Decimal(day.toordinal() % 13) / 1000, source="L10") for day in _days(date(2022, 12, 5), date(2024, 7, 1), 7)])

        session.add_all(
            [
                _row(broker_a, TransactionType.DEPOSIT, date(2024, 3, 1), "20000", USD),
                _row(broker_a, TransactionType.DEPOSIT, date(2024, 3, 1), "20000", EUR),
                _row(broker_b, TransactionType.DEPOSIT, date(2024, 3, 1), "5000", EUR),
                _row(broker_a, TransactionType.BUY, date(2024, 3, 5), "-2000", USD, x, "20"),
                _row(broker_a, TransactionType.BUY, date(2024, 3, 6), "-800", EUR, s, "10"),
                _row(broker_a, TransactionType.BUY, W_FIRST, "-610", EUR, w, "10"),
                _row(broker_a, TransactionType.BUY, date(2024, 3, 12), "-450", EUR, y, "10"),
                _row(broker_a, TransactionType.DIVIDEND, date(2024, 4, 2), "15", USD, x),
                _row(broker_a, TransactionType.SELL, date(2024, 4, 22), "1100", USD, x, "-8"),
                _row(broker_a, TransactionType.BUY, date(2024, 6, 10), "-120", EUR, f, "10"),
            ]
        )
        split = AssetEvent(asset_id=s.id, date=date(2024, 4, 10), type=AssetEventType.SPLIT, value=Decimal("2"), currency=EUR)
        session.add(split)
        await session.flush()
        session.add(_row(broker_a, TransactionType.ADJUSTMENT, split.date, "0", None, s, "10", asset_event_id=split.id))
        sent = _row(broker_c, TransactionType.TRANSFER, date(2024, 3, 2), "0", None, t, "-5")
        received = _row(broker_b, TransactionType.TRANSFER, date(2024, 3, 15), "0", None, t, "5", cost_basis_override=Decimal("29"), cost_basis_currency=EUR)
        session.add_all([sent, received])
        await session.flush()
        sent.related_transaction_id, received.related_transaction_id = received.id, sent.id
        await session.commit()
        return _Book(engine=engine, user_id=user.id, assets={name: asset.id for name, asset in assets.items()})


async def _seed_gbp_book(engine: AsyncEngine) -> _Book:
    """Z quoted in GBP in 2023 and in EUR from 2024-01-01, bought on 2024-03-05; one GBP rate, of 2023-06-01: stale on
    every day of the range."""
    tag = uuid4().hex[:12]
    async with AsyncSession(engine, expire_on_commit=False) as session:
        user = User(username=f"l10_z_{tag}", email=f"l10_z_{tag}@test.com", hashed_password="fakehash", is_active=True)
        broker = Broker(name=f"L10 Z {tag}")
        z = Asset(display_name=f"L10 Z {tag}", currency=EUR, asset_type=AssetType.STOCK)
        session.add_all([user, broker, z])
        await session.flush()
        session.add(BrokerUserAccess(broker_id=broker.id, user_id=user.id, role=UserRole.OWNER, share_percentage=Decimal("1")))
        for index, day in enumerate(_days(HISTORY_START, END)):
            session.add(_price(z, day, Decimal("20") + Decimal(index) / 25, GBP if day.year == 2023 else EUR))
        session.add_all([_row(broker, TransactionType.DEPOSIT, date(2024, 3, 1), "5000", EUR), _row(broker, TransactionType.BUY, date(2024, 3, 5), "-300", EUR, z, "10")])
        session.add(FxRate(date=date(2023, 6, 1), base=EUR, quote=GBP, rate=Decimal("0.86"), source="L10"))
        await session.commit()
        return _Book(engine=engine, user_id=user.id, assets={"Z": z.id})


@dataclass
class _LoadRecorder:
    """The rows each load returned, per asset: ``[(date, close, currency), …]``."""

    loads: list[dict[int, list[tuple[date, Decimal, str]]]] = dataclasses.field(default_factory=list)

    def wrap(self, load):
        async def recorded(engine_self, *args, **kwargs):
            price_map, ohlc_map = await load(engine_self, *args, **kwargs)
            self.loads.append(price_map)
            return price_map, ohlc_map

        return recorded


async def _engine_run(book: _Book, date_from: Optional[date], date_to: Optional[date]):
    async with AsyncSession(book.engine, expire_on_commit=False) as session:
        return await PortfolioCalculationEngine(session).calculate(
            user_id=book.user_id,
            date_from=date_from,
            date_to=date_to,
            target_currency=EUR,
            include_candles=True,
            include_acquisition_funding=True,
            include_positions=True,
        )


async def _first_movements(book: _Book) -> dict[int, date]:
    """The first day each asset moves, at any broker (the outside leg of a transfer too): the private book is the test's own."""
    async with AsyncSession(book.engine) as session:
        rows = (await session.execute(select(Transaction.asset_id, func.min(Transaction.date)).where(Transaction.asset_id.is_not(None)).group_by(Transaction.asset_id))).all()
    return dict(rows)


def _engine_bits(result, first_movements: dict[int, date]) -> dict:
    """The result as compared: every daily state, every other field, and the marks of each asset on every day of the
    range from the day before its first movement. Before that day the asset is held nowhere, no reader asks its price
    (``AssetMarks`` serves the positions of the summary), and the engine no longer loads the rows that would answer."""
    marks = result.marks
    fields = {field.name: getattr(result, field.name) for field in dataclasses.fields(result) if field.name not in {"daily_states", "marks"}}
    bits = {"daily_states": [_deep_bits(state) for state in result.daily_states], **{name: _deep_bits(value) for name, value in fields.items()}}
    if marks is not None:
        days = _days(marks.first_day, marks.last_day)
        bits["marks"] = {asset_id: [(day.isoformat(), _deep_bits(marks.price_at(asset_id, day)), _deep_bits(marks.last_market_price_at(asset_id, day))) for day in days if day >= first_movements[asset_id] - timedelta(days=1)] for asset_id in sorted(marks.mark_series)}
    return bits


def _report_query(date_from: Optional[date], date_to: Optional[date]) -> PortfolioReportQuery:
    return PortfolioReportQuery(
        date_range=OpenDateRangeModel(start=date_from, end=date_to) if date_from else None,
        target_currency=EUR,
        include_summary=True,
        include_history=True,
        include_allocation_history=True,
        include_breakdown=True,
        include_positions_contribution=True,
        include_broker_pnl_history=True,
        include_pnl_candles=True,
        include_income_history=True,
        include_cost_history=True,
        include_deposit_history=True,
        include_acquisition_funding=True,
    )


async def _report(book: _Book, date_from: Optional[date], date_to: Optional[date]):
    async with AsyncSession(book.engine, expire_on_commit=False) as session:
        return await PortfolioService(session).get_report(book.user_id, _report_query(date_from, date_to))


async def _both(monkeypatch: pytest.MonkeyPatch, run) -> tuple[object, object]:
    """``run()`` with the product's load, then with the old one; caches cleared before each."""
    _clear_portfolio_caches()
    product = await run()
    _clear_portfolio_caches()
    with monkeypatch.context() as patch:
        patch.setattr(PortfolioCalculationEngine, "_load_price_rows", _load_price_rows_today)
        today = await run()
    _clear_portfolio_caches()
    return product, today


def _recording(monkeypatch: pytest.MonkeyPatch, new: _LoadRecorder, old: _LoadRecorder, run):
    """``run`` with the load recorded into ``new``, or into ``old`` while ``_both`` has the old load patched in."""

    async def recorded():
        current = PortfolioCalculationEngine._load_price_rows
        recorder = old if current is _load_price_rows_today else new
        with monkeypatch.context() as patch:
            patch.setattr(PortfolioCalculationEngine, "_load_price_rows", recorder.wrap(current))
            return await run()

    return recorded


# =============================================================================
# 1 — THE LOAD IS THE ANCHOR
# =============================================================================


class TestTheLoadIsTheAnchor:
    @pytest.mark.asyncio
    async def test_each_asset_loads_from_its_anchor(self, tmp_path, monkeypatch):
        print_section("L10: each asset's rows start at its anchor")
        async with _private_engine(tmp_path, "rows") as engine:
            book = await _seed_main_book(engine)
            new, old = _LoadRecorder(), _LoadRecorder()
            monkeypatch.setattr(PortfolioCalculationEngine, "_load_price_rows", new.wrap(REAL_LOAD))
            await _engine_run(book, START, END)
            _clear_portfolio_caches()
            monkeypatch.setattr(PortfolioCalculationEngine, "_load_price_rows", old.wrap(_load_price_rows_today))
            await _engine_run(book, START, END)
        assert len(new.loads) == 1 and len(old.loads) == 1, f"one load per run, got {len(new.loads)} and {len(old.loads)}"
        loaded, everything = new.loads[0], old.loads[0]
        ids = book.assets
        firsts = {"X": date(2024, 3, 5), "W": W_FIRST, "S": date(2024, 3, 6), "T": date(2024, 3, 2)}
        anchors = {name: max(day for day, close, _currency in everything[ids[name]] if close is not None and day < first) for name, first in firsts.items()}
        assert anchors["X"] == date(2024, 3, 4) and anchors["W"] == date(2024, 3, 4), f"the fixture itself is wrong: {anchors}"
        for name, anchor in anchors.items():
            rows = loaded[ids[name]]
            assert rows[0][0] == anchor, f"{name}: the load starts on {rows[0][0]}, its anchor is {anchor}"
            assert rows == [row for row in everything[ids[name]] if row[0] >= anchor], f"{name}: from the anchor on, the rows are not the old load's"
        assert loaded[ids["W"]][1] == (W_FIRST - timedelta(days=1), None, EUR), "W: the empty row after the anchor is still loaded"
        assert loaded[ids["Y"]] == everything[ids["Y"]], "Y has no price before its first buy: it loads every row"
        assert [row[0] for row in loaded[ids["F"]]] == [max(row[0] for row in everything[ids["F"]] if row[1] is not None)], "F first moves after the range: it loads its last close of the range only"
        new_rows, old_rows = sum(map(len, loaded.values())), sum(map(len, everything.values()))
        assert new_rows * 3 < old_rows, f"precondition: the anchor must drop most of the history, {new_rows} rows vs {old_rows}"
        print_success(f"✓ {new_rows} rows instead of {old_rows}, each asset from its anchor")


# =============================================================================
# 2 — THE REPLAY IS THE OLD ONE
# =============================================================================


class TestTheReplayIsTheOldOne:
    @pytest.mark.asyncio
    @pytest.mark.parametrize(("date_from", "date_to"), PERIODS, ids=["period", "full-history", "ends-on-W-first-day"])
    async def test_the_engine_result_is_the_old_ones(self, tmp_path, monkeypatch, date_from, date_to):
        print_section(f"L10: the engine's result, {date_from} … {date_to}")
        async with _private_engine(tmp_path, "engine") as engine:
            book = await _seed_main_book(engine)
            product, today = await _both(monkeypatch, lambda: _engine_run(book, date_from, date_to))
            first_movements = await _first_movements(book)
        assert len(product.daily_states) > 1 and product.marks is not None, "precondition: the run has states and marks"
        differences = _differences(_engine_bits(product, first_movements), _engine_bits(today, first_movements))
        assert not differences, f"the engine's result differs from the old load's ({len(differences)} path(s)):{_show(differences)}"
        print_success(f"✓ {len(product.daily_states)} daily states, the marks and every field equal, bit for bit")


# =============================================================================
# 3 — THE REPORT IS THE OLD ONE
# =============================================================================


class TestTheReportIsTheOldOne:
    @pytest.mark.asyncio
    @pytest.mark.parametrize(("date_from", "date_to"), PERIODS, ids=["period", "full-history", "ends-on-W-first-day"])
    async def test_the_report_is_the_old_ones(self, tmp_path, monkeypatch, date_from, date_to):
        print_section(f"L10: the whole report, {date_from} … {date_to}")
        async with _private_engine(tmp_path, "report") as engine:
            book = await _seed_main_book(engine)
            product, today = await _both(monkeypatch, lambda: _report(book, date_from, date_to))
        product_bits = _deep_bits(product)
        assert product_bits["history"] and product_bits["summary"], "precondition: the report has a history and a summary"
        differences = _differences(product_bits, _deep_bits(today), "report")
        assert not differences, f"the report differs from the old load's ({len(differences)} path(s)):{_show(differences)}"
        print_success(f"✓ {len(product_bits['history'])} history points and every section equal, bit for bit")


# =============================================================================
# 4 — A CURRENCY USED ONLY BEFORE THE FIRST MOVEMENT
# =============================================================================


class TestACurrencyUsedOnlyBeforeTheFirstMovement:
    @pytest.mark.asyncio
    async def test_gbp_leaves_the_load_and_the_report_stays(self, tmp_path, monkeypatch):
        """The old load handed the replay Z's GBP quotes, the new one does not: GBP was a valuation currency (its rates
        preloaded, its stale days marked) and is no longer one. Nothing the report shows read it, so the report is the
        old one, bit for bit, data quality included."""
        print_section("L10: GBP, quoted only before Z's first buy, leaves the load; the report stays")
        async with _private_engine(tmp_path, "gbp") as engine:
            book = await _seed_gbp_book(engine)
            new, old = _LoadRecorder(), _LoadRecorder()
            product, today = await _both(monkeypatch, _recording(monkeypatch, new, old, lambda: _report(book, START, END)))
        currencies = [{currency for rows in load.values() for _day, _close, currency in rows} for load in (new.loads[0], old.loads[0])]
        assert currencies == [{EUR}, {EUR, GBP}], f"precondition: the old load reads GBP and the new one does not, got {currencies}"
        differences = _differences(_deep_bits(product), _deep_bits(today), "report")
        assert not differences, f"the report differs from the old load's ({len(differences)} path(s)):{_show(differences)}"
        print_success("✓ GBP gone from the load, the report equal bit for bit")


# =============================================================================
# 5 — THE PRICE API KEEPS THE WHOLE HISTORY
# =============================================================================


class TestThePriceApiKeepsTheWholeHistory:
    @pytest.mark.asyncio
    async def test_the_price_api_answers_from_the_first_stored_price(self, tmp_path):
        print_section("L10: the price API still reads the whole history")
        async with _private_engine(tmp_path, "price_api") as engine:
            book = await _seed_main_book(engine)
            await _report(book, START, END)
            item = FAPriceQueryItem(asset_id=book.assets["X"], date_range=MinStartDateRangeModel(start="min", end=END))
            async with AsyncSession(engine, expire_on_commit=False) as session:
                (result,) = await PriceQueryOperations.get_prices_bulk([item], session)
        days = [point.date for point in result.prices]
        assert days and days[0] == HISTORY_START, f"the price API starts on {days[:1]}, X's first stored price is {HISTORY_START}"
        assert days[-1] == END and len(days) == (END - HISTORY_START).days + 1, f"X is priced every day: {len(days)} points from {days[0]} to {days[-1]}"
        print_success(f"✓ {len(days)} points from {days[0]}, two years before X's first buy")


# =============================================================================
# 6 — AN ASSET NOT YET HELD CHANGES NOTHING
# =============================================================================

SATURDAY, FRIDAY = date(2024, 3, 9), date(2024, 3, 8)
#: C's first buy: a Wednesday (the day before it is a working day), and a Monday, whose anchor is the Sunday before.
C_FIRSTS = (date(2024, 3, 20), date(2024, 3, 18))


async def _seed_weekend_book(engine: AsyncEngine, *, c_first: Optional[date]) -> _Book:
    """H quoted on working days with OHLC, bought on 2024-03-05; with ``c_first``, C quoted every day, bought that day."""
    tag = uuid4().hex[:12]
    async with AsyncSession(engine, expire_on_commit=False) as session:
        user = User(username=f"l10_w_{tag}", email=f"l10_w_{tag}@test.com", hashed_password="fakehash", is_active=True)
        broker = Broker(name=f"L10 weekend {tag}")
        h = Asset(display_name=f"L10 H {tag}", currency=EUR, asset_type=AssetType.STOCK)
        c = Asset(display_name=f"L10 C {tag}", currency=EUR, asset_type=AssetType.CRYPTO)
        session.add_all([user, broker, h, *([c] if c_first else [])])
        await session.flush()
        session.add(BrokerUserAccess(broker_id=broker.id, user_id=user.id, role=UserRole.OWNER, share_percentage=Decimal("1")))
        for index, day in enumerate(_days(date(2024, 1, 1), END)):
            if day.weekday() < 5:
                session.add(_price(h, day, Decimal("50") + Decimal(index) / 8, EUR))
            if c_first:
                session.add(_price(c, day, Decimal("200") - Decimal(index) / 5, EUR))
        rows = [_row(broker, TransactionType.DEPOSIT, date(2024, 3, 1), "5000", EUR), _row(broker, TransactionType.BUY, date(2024, 3, 5), "-600", EUR, h, "10")]
        if c_first:
            rows.append(_row(broker, TransactionType.BUY, c_first, "-400", EUR, c, "2"))
        session.add_all(rows)
        await session.commit()
        return _Book(engine=engine, user_id=user.id, assets={"H": h.id, **({"C": c.id} if c_first else {})})


class TestAnAssetNotYetHeldChangesNothing:
    @pytest.mark.asyncio
    @pytest.mark.parametrize("c_first", C_FIRSTS, ids=["bought-on-wednesday", "bought-on-monday"])
    async def test_the_states_before_c_is_bought_are_those_without_c(self, tmp_path, c_first):
        """Every day before C's first buy, the day before it (C's anchor) included, is the day of the book without C:
        C's quotes make no day dirty before C is held (``DailyStateBuilder.first_movements``)."""
        print_section(f"L10: an asset not yet held makes no day of the P&L, its candle included (C bought {c_first:%a %d})")
        async with _private_engine(tmp_path, "with_c") as with_engine, _private_engine(tmp_path, "without_c") as without_engine:
            with_c, without_c = await _seed_weekend_book(with_engine, c_first=c_first), await _seed_weekend_book(without_engine, c_first=None)
            product = await _engine_run(with_c, START, END)
            alone = await _engine_run(without_c, START, END)
            async with AsyncSession(with_engine) as session:
                c_quotes = set((await session.execute(select(PriceHistory.date).where(PriceHistory.asset_id == with_c.assets["C"]))).scalars())

        def before_c(result) -> list:
            return [_deep_bits(dataclasses.replace(state, by_asset={}, by_type={})) for state in result.daily_states if state.date < c_first]

        def candle(result, day: date):
            return result.daily_states.state_on(day).pnl_candle

        anchor_day = c_first - timedelta(days=1)
        assert {SATURDAY, anchor_day} <= c_quotes, "precondition: C is quoted on the Saturday and on the day before its first buy"
        friday = candle(alone, FRIDAY)
        assert friday is not None and friday.high != friday.low, "precondition: H's Friday candle has a range"
        assert candle(alone, SATURDAY) == friday, "precondition: without C, Saturday is quiet and carries Friday's candle"
        differences = _differences(before_c(product), before_c(alone), "states")
        assert not differences, f"before C is bought, its quotes change the states ({len(differences)} path(s)):{_show(differences)}"
        assert candle(product, SATURDAY) == friday, "Saturday carries Friday's candle, as without C"
        assert candle(product, anchor_day) == candle(alone, anchor_day), f"the day before C's first buy ({anchor_day:%a %d}) is the day without C"
        print_success(f"✓ every day before C's first buy, {anchor_day:%a %d} included, is the day of the book without C")


# =============================================================================
# 7 — THE AGE OF A PRICE
# =============================================================================

#: P quoted every day up to 2024-02-20, received on 2024-03-15: stale on arrival. Q quoted up to 2024-03-12, received on
#: 2024-03-15: stale from the day its price turns stale, after it is held. R quoted up to 2024-03-02, received on
#: 2024-03-20: its price turns stale on 2024-03-10, before R is held, so that day stays quiet, and R is stale on arrival.
AGES = {"P": (date(2024, 2, 20), date(2024, 3, 15)), "Q": (date(2024, 3, 12), date(2024, 3, 15)), "R": (date(2024, 3, 2), date(2024, 3, 20))}


async def _seed_age_book(engine: AsyncEngine) -> _Book:
    """P, Q and R as ``AGES`` says, each received by an orphan TRANSFER of 5 units at a cost of 10 EUR."""
    tag = uuid4().hex[:12]
    async with AsyncSession(engine, expire_on_commit=False) as session:
        user = User(username=f"l10_a_{tag}", email=f"l10_a_{tag}@test.com", hashed_password="fakehash", is_active=True)
        broker = Broker(name=f"L10 ages {tag}")
        assets = {name: Asset(display_name=f"L10 {name} {tag}", currency=EUR, asset_type=AssetType.STOCK) for name in AGES}
        session.add_all([user, broker, *assets.values()])
        await session.flush()
        session.add(BrokerUserAccess(broker_id=broker.id, user_id=user.id, role=UserRole.OWNER, share_percentage=Decimal("1")))
        session.add(_row(broker, TransactionType.DEPOSIT, date(2024, 3, 1), "1000", EUR))
        for name, (last_quote, arrival) in AGES.items():
            session.add_all([_price(assets[name], day, Decimal("12"), EUR) for day in _days(date(2024, 1, 1), last_quote)])
            session.add(_row(broker, TransactionType.TRANSFER, arrival, "0", None, assets[name], "5", cost_basis_override=Decimal("10"), cost_basis_currency=EUR))
        await session.commit()
        return _Book(engine=engine, user_id=user.id, assets={name: asset.id for name, asset in assets.items()})


class TestTheAgeOfAPrice:
    @pytest.mark.asyncio
    async def test_a_price_is_stale_from_the_same_day_as_with_the_old_load(self, tmp_path, monkeypatch):
        """The age of a price does not move: P and R are stale on arrival, Q from the day its price turns stale; the
        old load gives the same states. R's price turns stale before R is held: that day makes nothing dirty."""
        print_section("L10: a price turns stale on the same day; before its asset is held it makes no day dirty")
        async with _private_engine(tmp_path, "ages") as engine:
            book = await _seed_age_book(engine)
            product, today = await _both(monkeypatch, lambda: _engine_run(book, START, END))
            first_movements = await _first_movements(book)
        ids = book.assets

        def stale_from(result, asset_id: int) -> Optional[date]:
            return next((state.date for state in result.daily_states if asset_id in state.stale_price_asset_ids), None)

        q_turn = first_stale_day(AGES["Q"][0])
        r_turn = first_stale_day(AGES["R"][0])
        assert AGES["Q"][1] < q_turn and r_turn < AGES["R"][1], "the fixture itself is wrong: Q must turn stale after its arrival, R before"
        assert stale_from(product, ids["P"]) == AGES["P"][1], "P is stale on arrival"
        assert stale_from(product, ids["Q"]) == q_turn, f"Q is stale from {q_turn}, the day its price turns stale"
        assert stale_from(product, ids["R"]) == AGES["R"][1], "R is stale on arrival"
        segment = product.daily_states.segment_at(r_turn)
        assert segment is not None and segment.start < r_turn, f"{r_turn}, the day R's price turns stale before R is held, is quiet"
        differences = _differences(_engine_bits(product, first_movements), _engine_bits(today, first_movements))
        assert not differences, f"the engine's result differs from the old load's ({len(differences)} path(s)):{_show(differences)}"
        print_success(f"✓ P stale on arrival, Q from {q_turn}, R on arrival; {r_turn} quiet; the old load's states")
