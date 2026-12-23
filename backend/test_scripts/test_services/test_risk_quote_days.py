"""``quote_days``: the days several assets are quoted on, in one reading.

THE JUDGE is what it replaced: the series preparation, asked for one asset at a time. An asset sold since takes no part in the
scope of a risk request, nor does one the preparation leaves out; only its quote days are needed, and they must mean there what
they mean for the assets with a series. TWO DIFFERENCES ARE WANTED: an asset the preparation leaves out keeps the days that
convert, and a close of zero, for which the preparation leaves the asset out, is a quote like any other.

Invented numbers. Isolation: PURE — a private SQLite file per test, no lane database, no server.
Runs in ``./dev.py test services risk-quote-days``.
"""

from __future__ import annotations

import random
from collections.abc import AsyncIterator, Iterator, Mapping, Sequence
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import event, update
from sqlalchemy.engine import Engine
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from backend.app.db.base import SQLModel  # imports every model
from backend.app.db.models import Asset, AssetType, FxRate, PriceHistory
from backend.app.schemas.common import DateRangeModel
from backend.app.schemas.portfolio.data_quality import DataQualityExclusionReason
from backend.app.schemas.risk.vocabulary import RiskResultStatus
from backend.app.services.risk import eligibility
from backend.app.services.risk.eligibility import load_price_window_facts
from backend.app.services.risk.scope import load_held_history, prepare_asset_series
from backend.test_scripts.test_services import test_portfolio_twrr_new_money as books
from backend.test_scripts.test_services import test_portfolio_twrr_zero_start_and_free_costs as held_books
from backend.test_scripts.test_services.test_portfolio_twrr_new_money import T, _Book, _buy, _day, _deposit, _Row, _stored

_empty_caches, _no_holiday_build = books._empty_caches, books._no_holiday_build

D = Decimal
#: Monday 3 February to Sunday 30 March 2025; the rows go from ten days before it to a week after it.
START, END = date(2025, 2, 3), date(2025, 3, 30)
PERIOD = DateRangeModel(start=START, end=END)
HOLIDAYS = frozenset({date(2025, 2, 3), date(2025, 2, 12), date(2025, 3, 4), date(2025, 3, 19)})
#: The day, the close and the currency of a stored row.
Row = tuple[date, str, str]


@asynccontextmanager
async def stored(tmp_path: Path, assets: Sequence[Sequence[Row]], rates: Mapping[str, Mapping[date, str]] | None = None) -> AsyncIterator[tuple[AsyncSession, list[int]]]:
    """Assets with these rows, each in the currency of its first one, and the rates of each currency against the euro."""
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'quotes.sqlite'}", poolclass=NullPool)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)
        async with AsyncSession(engine, expire_on_commit=False) as db:
            own = [Asset(display_name=f"asset {index}", currency=rows[0][2] if rows else "EUR", asset_type=AssetType.STOCK) for index, rows in enumerate(assets)]
            db.add_all(own)
            await db.flush()
            db.add_all(PriceHistory(asset_id=item.id, date=day, close=D(close), currency=currency, source_plugin_key="test") for item, rows in zip(own, assets, strict=True) for day, close, currency in rows)
            for currency, series in (rates or {}).items():
                base, quote = sorted((currency, "EUR"))
                db.add_all(FxRate(date=day, base=base, quote=quote, rate=D(rate), source="TEST") for day, rate in series.items())
            await db.commit()
            yield db, [item.id for item in own]
    finally:
        await engine.dispose()


async def read(db: AsyncSession, asset_ids: Sequence[int], holidays: frozenset[date] = HOLIDAYS) -> dict[int, frozenset[date]]:
    return await eligibility.quote_days(db, asset_ids=asset_ids, date_range=PERIOD, target_currency="EUR", market_holidays=holidays)


async def judged(db: AsyncSession, asset_ids: Sequence[int], holidays: frozenset[date] = HOLIDAYS) -> dict[int, frozenset[date]]:
    """The preparation of each asset alone; one it cannot use has no day."""
    days: dict[int, frozenset[date]] = {}
    for asset_id in asset_ids:
        prepared = await prepare_asset_series(db, asset_ids=(asset_id,), date_range=PERIOD, target_currency="EUR", market_holidays=holidays)
        days[asset_id] = frozenset(day for series in prepared.series for day in series.quote_dates)
    return days


def on(month: int, *days: int) -> set[date]:
    return {date(2025, month, day) for day in days}


# =============================================================================
# 1. THE SAME DAYS AS THE PREPARATION
# =============================================================================


@dataclass(frozen=True)
class Case:
    rows: Sequence[Row]
    days: set[date]
    rates: Mapping[str, Mapping[date, str]] | None = None


def euros(*rows: tuple[int, int, str]) -> list[Row]:
    return [(date(2025, month, day), close, "EUR") for month, day, close in rows]


FRIDAY, SATURDAY, SUNDAY, MONDAY = date(2025, 2, 7), date(2025, 2, 8), date(2025, 2, 9), date(2025, 2, 10)
WEEK = [(day, "10", "USD") for day in (FRIDAY, MONDAY, date(2025, 2, 11))]

CASES = {
    "a-weekend-repeat-is-not-a-quote": Case(euros((2, 7, "10"), (2, 8, "10"), (2, 9, "11"), (2, 10, "11")), on(2, 7, 9, 10)),
    # Wednesday 12 is a holiday, Tuesday 11 is not
    "a-holiday-repeat-is-not-a-quote": Case(euros((2, 10, "10"), (2, 11, "10"), (2, 12, "10")), on(2, 10, 11)),
    "a-move-on-a-holiday-is-one": Case(euros((2, 11, "10"), (2, 12, "10.5")), on(2, 11, 12)),
    # Monday 3, the first day of the range and a holiday, repeats Friday 31 January: that row is out of the range, and read
    "the-first-day-repeats-a-row-before-the-range": Case(euros((1, 31, "10"), (2, 3, "10"), (2, 4, "10")), on(2, 4)),
    "nothing-before-the-first-row-to-repeat": Case(euros((2, 8, "10"), (2, 10, "10")), on(2, 8, 10)),
    "the-same-close-in-another-currency-is-a-quote": Case([(FRIDAY, "10", "EUR"), (SATURDAY, "10", "USD"), (SUNDAY, "10", "USD")], {FRIDAY, SATURDAY}, {"USD": {START: "1.1"}}),
    # Quoted only before and after the range
    "no-row-in-the-range": Case(euros((1, 30, "10"), (4, 1, "11")), set()),
    "no-row-at-all": Case([], set()),
    # EUR/USD and CHF/EUR: the pair is stored in the order of the letters, so one rate multiplies and the other divides
    "quoted-from-the-first-rate-in-dollars": Case(WEEK, {MONDAY, date(2025, 2, 11)}, {"USD": {MONDAY: "1.1"}}),
    "quoted-from-the-first-rate-in-francs": Case([(day, close, "CHF") for day, close, _currency in WEEK], {MONDAY, date(2025, 2, 11)}, {"CHF": {MONDAY: "0.95"}}),
    "a-rate-from-before-the-range-holds": Case(WEEK, {day for day, *_rest in WEEK}, {"USD": {date(2025, 1, 24): "1.1"}}),
    "a-rate-of-zero-is-no-rate": Case(WEEK, {MONDAY, date(2025, 2, 11)}, {"USD": {FRIDAY: "0", MONDAY: "1.1"}}),
    "a-rate-too-large-to-be-one-is-no-rate": Case(WEEK, {MONDAY, date(2025, 2, 11)}, {"USD": {FRIDAY: "1e19", MONDAY: "1.1"}}),
    "a-first-rate-after-the-range": Case(WEEK, set(), {"USD": {END + timedelta(days=1): "1.1"}}),
    "no-rate-at-all": Case(WEEK, set()),
}


@pytest.mark.asyncio
@pytest.mark.parametrize("name", CASES)
async def test_a_quote_day_is_what_the_preparation_says(tmp_path, name):
    case = CASES[name]
    async with stored(tmp_path, [case.rows], case.rates) as (db, ids):
        assert await judged(db, ids) == {ids[0]: case.days}, "premise: the preparation reads these days"

        assert await read(db, ids) == {ids[0]: case.days}


#: A stranger's row now and then, and the days a rate starts: before the range, inside it, after it.
CURRENCIES = ("EUR", "USD", "CHF", "GBP")
RATES_FROM = (date(2025, 1, 10), START, date(2025, 2, 21), date(2025, 3, 1), END + timedelta(days=2), None)


def random_rows(generator: random.Random) -> list[Row]:
    """An asset quoted on some days, whose closed days mostly repeat the close before them."""
    currency, density, close = generator.choice(CURRENCIES), generator.choice((0.15, 0.6, 1.0)), 100
    rows: list[Row] = []
    day = START - timedelta(days=generator.choice((-20, 0, 1, 10)))
    last = END + timedelta(days=generator.choice((-15, 0, 7)))
    while day <= last:
        if generator.random() < density:
            closed = day.weekday() >= 5 or day in HOLIDAYS
            if generator.random() > (0.75 if closed else 0.1):
                close = generator.choice((0, 100, 101, 102))
            if generator.random() < 0.05:
                currency = generator.choice(CURRENCIES)
            rows.append((day, str(close), currency))
        day += timedelta(days=1)
    return with_a_value_at_the_end(rows)


def with_a_value_at_the_end(rows: list[Row]) -> list[Row]:
    """The same rows, the last of the range one whose currency converts if any does. Without a value on its last day the
    preparation leaves the whole asset out, the days it was quoted before included: nothing to compare with (pinned below)."""
    last = max((index for index, row in enumerate(rows) if row[0] <= END), default=None)
    if last is not None:
        day, close, currency = rows[last]
        rows[last] = (day, close, currency if len({row[2] for row in rows}) == 1 else "EUR")
    return rows


def random_rates(generator: random.Random) -> dict[str, dict[date, str]]:
    rates: dict[str, dict[date, str]] = {}
    for currency in CURRENCIES[1:]:
        first = generator.choice(RATES_FROM)
        series = {} if first is None else {first + timedelta(days=step): "1.25" for step in range(0, 40, generator.choice((1, 9)))}
        if generator.random() < 0.5:
            series[(first or END) - timedelta(days=5)] = generator.choice(("0", "1e19"))
        rates[currency] = series
    return rates


@pytest.mark.asyncio
@pytest.mark.parametrize("seed", range(10))
async def test_random_assets_have_the_days_of_the_preparation(tmp_path, seed):
    """The preparation is asked for the same rows with a cent in the place of each zero, which it would leave out: a zero is a
    quote where any other close is, and a repeat of it on a closed day is none."""
    generator = random.Random(seed)
    assets = [random_rows(generator) for _asset in range(12)]
    worth_a_cent = [[(day, "0.01" if close == "0" else close, currency) for day, close, currency in rows] for rows in assets]
    async with stored(tmp_path, [*assets, *worth_a_cent], random_rates(generator)) as (db, ids):
        ids, twins = ids[:12], ids[12:]
        wanted = await judged(db, twins)
        assert sum(map(bool, wanted.values())) >= 4, "premise: some of them are quoted in the range"

        assert await read(db, ids) == dict(zip(ids, wanted.values(), strict=True))


@pytest.mark.asyncio
@pytest.mark.parametrize("currency", ["EUR", "USD"])
async def test_a_close_of_zero_is_a_quote_of_an_asset_the_preparation_leaves_out(tmp_path, currency):
    """DIFFERENT FROM THE PREPARATION ON PURPOSE: no return can be computed from a price of zero, so the asset has no series. It
    was quoted, and held, on that day as on the others."""
    rows = [(FRIDAY, "10", currency), (MONDAY, "0", currency), (date(2025, 2, 11), "9", currency)]
    async with stored(tmp_path, [rows], {"USD": {START: "1.1"}}) as (db, ids):
        assert await judged(db, ids) == {ids[0]: frozenset()}, "premise: the preparation leaves it out"

        assert await read(db, ids) == {ids[0]: on(2, 7, 10, 11)}


@pytest.mark.asyncio
async def test_a_last_value_that_does_not_convert_keeps_the_days_before_it(tmp_path):
    """DIFFERENT FROM THE PREPARATION ON PURPOSE: it leaves the whole asset out, since it has no value on the last day. The asset
    was held and quoted on the days before, and what was held then is read on them."""
    async with stored(tmp_path, [[(date(2025, 2, 6), "11", "USD"), (FRIDAY, "10", "USD"), (MONDAY, "9", "GBP")]], {"USD": {START: "1.1"}}) as (db, ids):
        assert await judged(db, ids) == {ids[0]: frozenset()}, "premise: the preparation leaves it out"

        assert await read(db, ids) == {ids[0]: on(2, 6, 7)}


@pytest.mark.asyncio
async def test_every_asset_asked_is_answered_and_no_other(tmp_path):
    rows = euros((2, 7, "10"))
    async with stored(tmp_path, [rows, rows, []]) as (db, (first, other, empty)):
        nobody = other + 1000
        assert await read(db, [empty, first, nobody, first]) == {first: on(2, 7), empty: frozenset(), nobody: frozenset()}
        assert await read(db, []) == {}


# =============================================================================
# 2. THE FACTS OF A WINDOW, READ FROM THE SAME ROWS
# =============================================================================


def quotes_by_hand(rows: Sequence[Row]) -> list[date]:
    """The rows that are not a repeat on a closed day; a holiday after the window is not one of its holidays."""
    quotes = []
    for index, (day, close, _currency) in enumerate(rows):
        closed = day.weekday() >= 5 or (day in HOLIDAYS and day <= END)
        if not (closed and index and D(rows[index - 1][1]) == D(close)):
            quotes.append(day)
    return quotes


@pytest.mark.asyncio
@pytest.mark.parametrize("seed", range(4))
async def test_the_facts_of_a_window_count_the_quotes_they_counted(tmp_path, seed):
    """Counted by hand on the closes alone: a row in another currency changes nothing here."""
    generator = random.Random(100 + seed)
    assets = [random_rows(generator) for _asset in range(12)]
    async with stored(tmp_path, assets) as (db, ids):
        facts = await load_price_window_facts(db, asset_ids=ids, window_start=START, window_end=END, target_currency="EUR", market_holidays=HOLIDAYS)
    for asset_id, rows in zip(ids, assets, strict=True):
        quotes, found = quotes_by_hand(rows), facts[asset_id]
        inside = [day for day in quotes if START <= day <= END]
        up_to_end = [day for day in quotes if day <= END]
        assert (found.first_quote, found.last_quote, found.quotes_in_window, found.first_quote_in_window) == (min(up_to_end, default=None), max(up_to_end, default=None), len(inside), min(inside, default=None))
        assert (found.last_quote_before_start, found.first_quote_ever, found.last_quote_ever) == (max((day for day in quotes if day < START), default=None), min(quotes, default=None), max(quotes, default=None))


def with_a_run_of_zeros(generator: random.Random) -> list[Row]:
    """Random rows without a zero, then none or one run of closes at zero or below, wherever it falls."""
    rows = [(day, "100" if close == "0" else close, currency) for day, close, currency in random_rows(generator)]
    if rows and generator.random() < 0.8:
        first = generator.randrange(len(rows))
        for index in range(first, min(first + generator.choice((1, 1, 3, 10)), len(rows))):
            rows[index] = (rows[index][0], generator.choice(("0", "0", "-1")), rows[index][2])
    return rows


def first_zero_read(rows: list[Row], window: DateRangeModel) -> date | None:
    """The day of the first quote not above zero, from the last one before the window on. A repeat on a closed day is no quote."""
    rows = sorted(rows)
    quotes = [row for index, row in enumerate(rows) if not index or row[1:] != rows[index - 1][1:] or not (row[0].weekday() >= 5 or row[0] in HOLIDAYS)]
    read = [row for row in quotes if row[0] < window.start][-1:] + [row for row in quotes if window.start <= row[0] <= window.end]
    return next((day for day, close, _currency in read if Decimal(close) <= 0), None)


@pytest.mark.asyncio
@pytest.mark.parametrize("seed", range(6))
async def test_the_facts_of_a_window_and_the_preparation_see_the_same_prices_of_zero(tmp_path, seed):
    """The eligibility reads the facts and the analysis reads the preparation: an asset one of them leaves out for a price of zero,
    inside the window or carried into it, is left out by the other. The facts say which row to correct first."""
    generator = random.Random(200 + seed)
    seen = set()
    assets = [with_a_run_of_zeros(generator) for _asset in range(16)]
    async with stored(tmp_path, assets, random_rates(generator)) as (db, ids):
        rows = dict(zip(ids, assets, strict=True))
        for start, length in [(START, 55), *((START + timedelta(days=generator.randrange(40)), generator.choice((1, 5, 15))) for _window in range(3))]:
            window = DateRangeModel(start=start, end=start + timedelta(days=length))
            facts = await load_price_window_facts(db, asset_ids=ids, window_start=window.start, window_end=window.end, target_currency="EUR", market_holidays=HOLIDAYS)
            for asset_id in ids:
                prepared = await prepare_asset_series(db, asset_ids=(asset_id,), date_range=window, target_currency="EUR", market_holidays=HOLIDAYS)
                left_out = DataQualityExclusionReason.ZERO_PRICE in {item.reason for item in prepared.data_quality.unusable_assets}
                assert facts[asset_id].zero_price_date == first_zero_read(rows[asset_id], window), (asset_id, window)
                assert (facts[asset_id].zero_price_date is not None) is left_out, (asset_id, window)
                seen.add(left_out)
    assert seen == {True, False}, "premise"


@pytest.mark.asyncio
async def test_the_same_close_in_another_currency_is_a_quote_day_and_a_repeat_for_the_facts(tmp_path):
    """10 dollars on Saturday after 10 euros on Friday. ``quote_days`` compares the currency too, as the preparation does. The
    facts of a window compare the close alone, and so does the eligibility that reads them: that rule is as it was."""
    async with stored(tmp_path, [[(FRIDAY, "10", "EUR"), (SATURDAY, "10", "USD"), (SUNDAY, "10", "USD")]], {"USD": {START: "1.1"}}) as (db, ids):
        found = (await load_price_window_facts(db, asset_ids=ids, window_start=START, window_end=END, target_currency="EUR", market_holidays=HOLIDAYS))[ids[0]]
        assert (found.quotes_in_window, found.last_quote) == (1, FRIDAY)

        assert await read(db, ids) == await judged(db, ids) == {ids[0]: {FRIDAY, SATURDAY}}


# =============================================================================
# 3. ONE READING HOWEVER MANY WERE SOLD
# =============================================================================


@pytest.fixture
def statements() -> Iterator[list[str]]:
    """The SELECTs sent to any database, in order."""
    sent: list[str] = []

    def record(_connection, _cursor, statement, *_rest) -> None:
        if statement.lstrip().upper().startswith(("SELECT", "WITH")):
            sent.append(statement)

    event.listen(Engine, "before_cursor_execute", record)
    yield sent
    event.remove(Engine, "before_cursor_execute", record)


async def _statements_of_a_history(tmp_path: Path, sold: int, statements: list[str]) -> int:
    """What ``load_held_history`` asks for a portfolio that sold ``sold`` assets, once the engine has run."""
    names = [f"S{index}" for index in range(sold)]
    rows = [_deposit(0, "50000"), _buy(0, "A", "10", "1000", name="A"), *(_buy(0, name, "10", "1000", name=name) for name in names), *(_Row(T.SELL, 5, "-10", "1010", name) for name in names)]
    tmp_path.mkdir()
    async with _stored(tmp_path, _Book(rows, {name: {day: 100 + day % 3 for day in range(12)} for name in ("A", *names)})) as book:
        await held_books._held_history(book, 0, 11, held_at_end=("A",))
        statements.clear()
        history = await held_books._held_history(book, 0, 11, held_at_end=("A",))
        assert set(history.sold_quote_dates) == {book.assets[name] for name in names}
        # Day 0 is a Monday: 5 and 6 are the weekend, and every close moves
        assert {frozenset(days) for days in history.sold_quote_dates.values()} == {frozenset(_day(day) for day in range(12))}
    return len(statements)


@pytest.mark.asyncio
async def test_the_history_of_a_portfolio_costs_the_same_however_many_assets_it_sold(tmp_path, monkeypatch, statements):
    async def no_holidays() -> frozenset[date]:
        return frozenset()

    monkeypatch.setitem(load_held_history.__globals__, "ensure_market_holidays", no_holidays)
    one = await _statements_of_a_history(tmp_path / "one", 1, statements)
    six = await _statements_of_a_history(tmp_path / "six", 6, statements)

    assert 0 < one == six


@pytest.mark.asyncio
async def test_the_assets_read_in_blocks_have_the_days_of_the_preparation(tmp_path, monkeypatch):
    """Nine assets, two at a time: dollars are met in the first block, the second and the last, which has one asset; pounds first in
    the second, and again in the third; crowns have no rate, and one asset has no row. Each rate is read once."""
    monkeypatch.setattr(eligibility, "_QUOTE_DAYS_BLOCK", 2)
    asked: list[str] = []
    first_rates = eligibility.first_fx_rate_dates

    async def noted(session, *, currencies, target_currency):
        asked.extend(set(currencies) - {target_currency})  # the target has no rate to read
        return await first_rates(session, currencies=currencies, target_currency=target_currency)

    monkeypatch.setattr(eligibility, "first_fx_rate_dates", noted)
    days = (FRIDAY, MONDAY, date(2025, 2, 11), date(2025, 2, 13))
    currencies = ("EUR", "USD", "USD", "GBP", "GBP", "SEK", None, "EUR", "USD")
    assets = [[(day, str(10 + index + step), currency) for step, day in enumerate(days)] if currency else [] for index, currency in enumerate(currencies)]
    rates = {"USD": {MONDAY: "1.1"}, "GBP": {date(2025, 2, 11): "0.8"}}
    async with stored(tmp_path, assets, rates) as (db, ids):
        found = await read(db, ids)
        assert found == await judged(db, ids)

    since = {"EUR": 0, "USD": 1, "GBP": 2, "SEK": len(days), None: len(days)}
    assert found == {asset_id: frozenset(days[since[currency] :]) for asset_id, currency in zip(ids, currencies, strict=True)}
    assert sorted(asked) == ["GBP", "SEK", "USD"]


@pytest.mark.asyncio
async def test_the_history_of_a_sold_asset_skips_the_repeats_of_a_market_holiday(tmp_path, monkeypatch):
    """SOLD repeats Tuesday's close on Wednesday 2, a holiday, and on Thursday 3, which is not one."""

    async def holidays() -> frozenset[date]:
        return frozenset({_day(2)})

    monkeypatch.setitem(load_held_history.__globals__, "ensure_market_holidays", holidays)
    rows = [_deposit(0, "5000"), *(_buy(0, name, "10", "1000", name=name) for name in ("A", "SOLD")), _Row(T.SELL, 4, "-10", "1030", "SOLD")]
    async with _stored(tmp_path, _Book(rows, {"A": {0: 100, 7: 101}, "SOLD": {0: 100, 1: 102, 2: 102, 3: 102, 4: 103}})) as book:
        history = await held_books._held_history(book, 0, 7, held_at_end=("A",))

    assert history.sold_quote_dates == {book.assets["SOLD"]: frozenset(_day(day) for day in (0, 1, 3, 4))}


# =============================================================================
# 4. WHAT AN ASSET SOLD SINCE DOES TO THE FIGURES OF THE PORTFOLIO
# =============================================================================
#
# ETF, held to the end, is quoted on Mondays; STOCK on weekdays, and is sold on day 84. The period is days 0–175, both Mondays:
# STOCK makes the days of the portfolio while it is held, 1–84, and ETF alone makes the others.

ETF_CLOSES = {day: f"{50 + day / 60 + (day // 7) % 3:.3f}" for day in range(-7, 176, 7)}
STOCK_CLOSES = {day: f"{100 + day / 30 + 3 * (day % 4):.3f}" for day in range(-7, 176) if day % 7 < 5}
ETF_AND_STOCK = [_deposit(-9, "20000"), _buy(-7, "ETF", "100", "5000", name="etf"), _buy(-7, "STOCK", "100", "10000", name="stock"), _Row(T.SELL, 84, "-100", "10300", "STOCK")]
OBSERVATIONS = 60 + 13  # the weekdays of twelve weeks, then thirteen Mondays


async def _kpis_beside(tmp_path: Path, stock: Mapping[int, str], *, dollars_after: int | None = None) -> tuple[dict, frozenset[date]]:
    """All that ``historical_kpi`` answers with these closes of STOCK, in dollars after a day, and the quote days of STOCK."""
    tmp_path.mkdir()
    _empty_the_process_caches()
    async with _stored(tmp_path, _Book(ETF_AND_STOCK, {"ETF": ETF_CLOSES, "STOCK": stock})) as book:
        if dollars_after is not None:
            changed = await book.db.execute(update(PriceHistory).where(PriceHistory.asset_id == book.assets["STOCK"], PriceHistory.date > _day(dollars_after)).values(currency="USD"))
            assert changed.rowcount > 0, "premise"
            await book.db.commit()
        result = (await book.risk(175, "historical_kpi"))["historical_kpi"]
        period = DateRangeModel(start=_day(0), end=_day(175))
        days = await eligibility.quote_days(book.db, asset_ids=[book.assets["STOCK"]], date_range=period, target_currency="EUR")
    assert (result.status, result.error) == (RiskResultStatus.OK, None)
    return result.model_dump(exclude={"metadata": {"computed_at"}}), days[book.assets["STOCK"]]


def _empty_the_process_caches() -> None:
    """Their keys are the row ids, which every private file starts from 1."""
    for cache in (books.engine_module._portfolio_blob_cache, books.report_module._portfolio_l2_cache, books.wac_module._wac_cache):
        cache.clear()


@pytest.fixture
def no_holidays(monkeypatch) -> None:
    async def none() -> frozenset[date]:
        return frozenset()

    monkeypatch.setitem(load_held_history.__globals__, "ensure_market_holidays", none)


@pytest.mark.asyncio
async def test_a_sold_asset_later_quoted_in_a_currency_without_a_rate_leaves_the_figures_alone(tmp_path, no_holidays):
    """From day 101 the closes of STOCK are in dollars, and no rate is stored: the days on which it was held are the same."""
    plain, _ = await _kpis_beside(tmp_path / "plain", STOCK_CLOSES)
    changed, days = await _kpis_beside(tmp_path / "changed", STOCK_CLOSES, dollars_after=100)

    assert plain["metadata"]["n_observations"] == OBSERVATIONS
    assert changed == plain
    assert max(days) == _day(100), "STOCK keeps the days before the change, and has none after it"


@pytest.mark.asyncio
@pytest.mark.parametrize("last", [175, 172], ids=["on-a-day-of-the-etf", "on-a-friday"])
async def test_a_last_close_of_zero_of_a_sold_asset_leaves_the_figures_alone(tmp_path, no_holidays, last):
    """A delisted asset's last row is a zero in its own currency. It is a quote day of STOCK, and no observation of the portfolio,
    which does not hold it any more: the answer is the one without the row, whether or not the ETF is quoted that day."""
    closes = {day: close for day, close in STOCK_CLOSES.items() if day < last}
    without_it, days_without = await _kpis_beside(tmp_path / "without", closes)
    with_it, days_with = await _kpis_beside(tmp_path / "with", closes | {last: "0"})

    assert without_it["metadata"]["n_observations"] == OBSERVATIONS
    assert with_it == without_it
    assert days_with - days_without == {_day(last)}
