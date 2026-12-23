"""The returns by calendar year over the portfolio's whole life, with benchmarks beside it (TJ-B7), through ``RiskService.execute``.

THE JUDGE. What a book is worth on a day is counted here from its rows and its closes: the cash, plus each quantity at its last
close (``worth``). A bar is a ratio of two such values, on the days the asset held has a quote; whether it is whole is the
sentence of the rule: it starts by 7 January, ends after 24 December, and the year is over. A day with new money starts from the
money put in. The code under test never enters an expected value.

A BENCHMARK is measured where the portfolio is: in a year whose bar of the portfolio is not whole at its start, or at its end, it
has the same start, or the same end. A hole in the middle of a year cuts nothing, nor does a year without a bar of the portfolio.
The cases write those cuts by hand.

THE BOOKS. Years of invented quotes, one every Friday: the last Friday of each year from 2021 to 2025 falls after 24 December. The
requests end on Monday 30 June 2025 unless they say otherwise. A is what the portfolio holds; the benchmarks are assets of the
same book that nobody holds.

Isolation: PURE. A private SQLite file per book under ``tmp_path``, no lane database, no server, no network; the market holiday
table is an empty one. Runs in ``./dev.py test services risk-trajectory``.
"""

from __future__ import annotations

import math
from collections.abc import AsyncIterator, Callable, Iterable, Mapping, Sequence
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from itertools import pairwise
from pathlib import Path

import pytest

from backend.app.db.models import AssetProviderAssignment, FxRate
from backend.app.schemas.risk.outputs import RiskYearlyReturn
from backend.app.schemas.risk.results import RiskAnalyticResult
from backend.app.schemas.risk.vocabulary import RiskErrorCode
from backend.app.services.financial_math.portfolio.engine import PortfolioCalculationEngine
from backend.app.services.financial_math.portfolio.perimeter_returns import perimeter_returns
from backend.app.services.risk import yearly as yearly_module
from backend.test_scripts.test_services import test_risk_trajectory_service as service_books
from backend.test_scripts.test_services.test_portfolio_twrr_new_money import START, T, _Book, _buy, _deposit, _Row, _Stored, _stored
from backend.test_scripts.test_services.test_risk_trajectory_service import NOT_THE_CLOCK, UNAVAILABLE, answered, empty_the_caches

no_market_holidays, own_books = service_books.no_market_holidays, service_books.own_books
price_reads, portfolio_reads = service_books.price_reads, service_books.portfolio_reads

YEARLY, KPI = "yearly_returns", "historical_kpi"
ONE_DAY = timedelta(days=1)
END = date(2025, 6, 30)
type Quotes = dict[date, float]


def day(text: str) -> date:
    return date.fromisoformat(text)


def on(when: str | date) -> int:
    """The day as the rows and the closes of a ``_Book`` count it."""
    return ((day(when) if isinstance(when, str) else when) - START).days


# =============================================================================
# Quotes, books and the judge
# =============================================================================


def weekly(first: str, last: str | date = END, *, base: float = 100.0, pace: float = 0.21, **fixed: float) -> Quotes:
    """A close every Friday, never the one before it; ``fixed``: the close of some days, by name (``d20210617=80.0``)."""
    start, end = day(first), day(last) if isinstance(last, str) else last
    start += timedelta(days=(4 - start.weekday()) % 7)
    fridays = [start + timedelta(weeks=week) for week in range((end - start).days // 7 + 1)]
    quotes = {friday: round(base * (1 + 0.15 * math.sin(friday.toordinal() / 7 * pace) + (friday.toordinal() % 7000) / 40_000), 2) for friday in fridays}
    return dict(sorted((quotes | {date.fromisoformat(name[1:]): close for name, close in fixed.items()}).items()))


def last_close(quotes: Quotes, when: date) -> float:
    return quotes[max(quoted for quoted in quotes if quoted <= when)]


BORN, EVE = day("2021-06-18"), day("2021-06-17")  # a Friday, a quote day of A
A = weekly("2020-01-03")
#: Quoted on some Wednesdays and Mondays too, when a book is born, emptied or opened again: far from its Fridays' closes.
YARD = weekly("2020-01-03", base=80, pace=0.33, d20210617=71.5, d20221214=66.5, d20240304=101.0)
LATE = weekly("2023-03-03", base=40, pace=0.27)
STOPPED = weekly("2020-01-03", "2024-03-15", base=60, pace=0.4)
BENCHMARKS = {"YARD": YARD, "LATE": LATE, "STOPPED": STOPPED}


@dataclass(frozen=True)
class Case:
    """The rows of a book, and the quotes of its assets by day."""

    rows: tuple[_Row, ...]
    quotes: Mapping[str, Quotes]
    currencies: Mapping[str, str]

    @property
    def book(self) -> _Book:
        return _Book(self.rows, {name: {on(quoted): close for quoted, close in quotes.items()} for name, quotes in self.quotes.items()}, currencies=self.currencies)

    def worth(self, when: date, broker: str | None = None) -> float:
        """The cash, and each quantity at its last close: every row moves both by what it says."""
        rows = [row for row in self.rows if row.day <= on(when) and broker in (None, row.broker)]
        held: dict[str, float] = {}
        for row in rows:
            if row.asset:
                held[row.asset] = held.get(row.asset, 0.0) + float(row.quantity)
        return sum(float(row.amount) for row in rows) + sum(quantity * last_close(self.quotes[name], when) for name, quantity in held.items() if quantity)


def case(*rows: _Row, quotes: Mapping[str, Quotes] | None = None, currencies: Mapping[str, str] | None = None) -> Case:
    return Case(rows, {"A": A, **BENCHMARKS, **(quotes or {})}, currencies or {})


def sell(when: str, quantity: str, amount: str, **extra) -> _Row:
    return _Row(T.SELL, on(when), f"-{quantity}", amount, "A", **extra)


@dataclass(frozen=True)
class Bar:
    year: int
    start: date
    end: date
    period_return: float
    complete: bool


@dataclass(frozen=True)
class Stretch:
    """Days with a value: from the close of ``baseline`` to ``through``. ``put_in``: the money it started from, when that close is
    not its own; ``taken_out``: what was left on ``through``, the day it was emptied."""

    baseline: date
    through: date = END
    put_in: float | None = None
    taken_out: float | None = None


def bars(value: Callable[[date], float], days: Iterable[date], *stretches: Stretch, end: date = END) -> list[Bar]:
    """The bars of a series worth ``value(day)``, read on ``days`` along its stretches."""
    observed = sorted(days)
    years: dict[int, tuple[date, date, float]] = {}
    for stretch in stretches:
        points = [(stretch.baseline, value(stretch.baseline) if stretch.put_in is None else stretch.put_in)]
        points += [(when, value(when)) for when in observed if stretch.baseline < when <= stretch.through and not (stretch.taken_out is not None and when == stretch.through)]
        if stretch.taken_out is not None:
            points.append((stretch.through, stretch.taken_out))
        for (before, level), (when, after) in pairwise(points):
            start, _end, grown = years.get(when.year, (before, when, 1.0))
            years[when.year] = (start, when, grown * after / level)
    return [Bar(year, start, stop, grown - 1, start <= date(year, 1, 7) and stop > date(year, 12, 24) and date(year, 12, 31) <= end) for year, (start, stop, grown) in years.items()]


def benchmark_bars(quotes: Quotes, *windows: tuple[str | date, str | date], end: date = END) -> list[Bar]:
    """A benchmark alone, measured from the close of the first day of each window to its last: from its first quote when it is younger.

    A window opened on 31 December says that day, at the last close it finds there."""
    stretches = []
    for since, until in windows:
        since, until = (day(edge) if isinstance(edge, str) else edge for edge in (since, until))
        since, until = max(since, min(quotes)), min(until, max(quotes))
        if since < until:
            stretches.append(Stretch(since, until))
    return bars(lambda when: last_close(quotes, when), quotes, *stretches, end=end)


def assert_bars(years: Sequence[RiskYearlyReturn], expected: Sequence[Bar]) -> None:
    assert [(year.year, year.start_date, year.end_date, year.complete) for year in years] == [(bar.year, bar.start, bar.end, bar.complete) for bar in expected]
    assert [year.period_return for year in years] == pytest.approx([bar.period_return for bar in expected], abs=1e-9)


@asynccontextmanager
async def stored(tmp_path: Path, book: Case) -> AsyncIterator[_Stored]:
    """The book on a file of its own, the process caches emptied: their keys are row ids, which every file starts from 1."""
    empty_the_caches()
    async with _stored(tmp_path, book.book) as opened:
        yield opened


async def ask(book: _Stored, benchmarks: Sequence[str] = (), *, first: str | date = BORN, last: date = END, beside: Sequence[str] = (), include_portfolio: bool | None = None, **scope) -> dict[str, RiskAnalyticResult]:
    """The yearly returns of a book against some of its assets, with other analytics ``beside`` them."""
    parameters: dict[str, object] = {"benchmark_asset_ids": [book.assets[name] for name in benchmarks]} if benchmarks else {}
    if include_portfolio is not None:
        parameters["include_portfolio"] = include_portfolio
    return await service_books.ask_book(book, {YEARLY: (YEARLY, parameters), **{code: (code, {}) for code in beside}}, on(first), on(last), **scope)


async def years(book: _Stored, benchmarks: Sequence[str] = (), **asked) -> RiskAnalyticResult:
    return answered((await ask(book, benchmarks, **asked))[YEARLY])


def of_benchmarks(book: _Stored, result: RiskAnalyticResult) -> dict[str, tuple[list[RiskYearlyReturn], str | None]]:
    """Each benchmark's years and reason, by name: one or the other."""
    names = {asset_id: name for name, asset_id in book.assets.items()}
    found = {names[item.asset_id]: (item.years, item.unavailable_reason) for item in result.output.benchmarks}
    assert len(found) == len(result.output.benchmarks)
    assert all((reason is None) == bool(told) for told, reason in found.values())
    return found


# =============================================================================
# The years of the portfolio, and of a benchmark beside it
# =============================================================================

HELD = (_deposit(on(BORN), "5000"), _buy(on(BORN), "A", "40", "4100"))
#: Born on Friday 18 June 2021: 4 100 paid for 40 of A, 900 left in cash. In 2022 a quarter is sold, away from the close.
PLAIN = case(*HELD, sell("2022-08-10", "10", "1234"))
PLAIN_BARS = bars(PLAIN.worth, A, Stretch(EVE, put_in=5000))
#: The same money, first spent two weeks later.
CASH_FIRST = case(_deposit(on(BORN), "5000"), _buy(on("2021-07-02"), "A", "40", "4100"))


def quoted_from(first: str) -> list[date]:
    return [quoted for quoted in A if quoted >= day(first)]


@pytest.mark.asyncio
async def test_every_year_since_it_was_born(tmp_path, own_books):
    assert [(bar.year, bar.complete) for bar in PLAIN_BARS] == [(2021, False), (2022, True), (2023, True), (2024, True), (2025, False)], "premise"

    async with stored(tmp_path, PLAIN) as book:
        result = await years(book)

    assert_bars(result.output.portfolio_years, PLAIN_BARS)
    assert (result.output.portfolio_years[0].start_date, result.output.portfolio_years[-1].end_date) == (EVE, day("2025-06-27"))
    assert result.output.benchmarks == []


@pytest.mark.asyncio
async def test_a_benchmark_born_later_starts_with_its_own_first_price(tmp_path, own_books):
    async with stored(tmp_path, PLAIN) as book:
        result = await years(book, ["LATE"])
        late, reason = of_benchmarks(book, result)["LATE"]

    assert_bars(result.output.portfolio_years, PLAIN_BARS)
    assert (late[0].year, late[0].start_date, late[0].complete, reason) == (2023, day("2023-03-03"), False, None)
    assert_bars(late, benchmark_bars(LATE, (EVE, END)))


@pytest.mark.asyncio
@pytest.mark.parametrize(("last", "whole"), [("2024-03-15", False), ("2023-12-29", True)])
async def test_a_benchmark_that_stopped_ends_at_its_last_price(tmp_path, own_books, last, whole):
    """In March 2024: that year is partial and there is no 2025. At the end of 2023: that year is whole, and 2024 is no bar at 0 %."""
    stopped = weekly("2020-01-03", last, base=60, pace=0.4)
    async with stored(tmp_path, case(*PLAIN.rows, quotes={"STOPPED": stopped})) as book:
        told, _reason = of_benchmarks(book, await years(book, ["STOPPED"]))["STOPPED"]

    assert (told[-1].year, told[-1].end_date, told[-1].complete) == (day(last).year, day(last), whole)
    assert_bars(told, benchmark_bars(stopped, (EVE, END)))


BORN_IN_JANUARY = case(_deposit(on("2022-01-04"), "5000"), _buy(on("2022-01-14"), "A", "40", "4100"))


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("book_case", "opens_on", "observed"),
    [(PLAIN, "2021-06-17", "2021-06-18"), (CASH_FIRST, "2021-06-18", "2021-07-02"), (BORN_IN_JANUARY, "2022-01-04", "2022-01-14")],
    ids=["a-quoted-purchase", "cash-only", "cash-only-in-the-first-week-of-january"],
)
async def test_a_benchmark_starts_from_the_close_the_portfolio_starts_from(tmp_path, own_books, book_case, opens_on, observed):
    """A first day with a purchase counts itself, from the eve; one in cash only is where the returns start. A year entered in its
    first week is whole, and all the same the benchmark does not start before the portfolio."""
    assert last_close(YARD, BORN) / last_close(YARD, EVE) > 1.05, "premise: the two closes are far apart"
    # A quote on 4 January, away from the one of 31 December
    yard_quotes = YARD | {day("2022-01-04"): 99.0}

    async with stored(tmp_path, case(*book_case.rows, quotes={"YARD": yard_quotes})) as book:
        result = await years(book, ["YARD"])
        yard, _reason = of_benchmarks(book, result)["YARD"]

    assert (result.output.portfolio_years[0].start_date, yard[0].start_date) == (day(opens_on), day(opens_on))
    assert_bars(result.output.portfolio_years, bars(book_case.worth, quoted_from(observed), Stretch(day(opens_on), put_in=5000)))
    assert_bars(yard, benchmark_bars(yard_quotes, (opens_on, END)))


# =============================================================================
# A day at −100 %
# =============================================================================

#: On Wednesday 11 May 2022 a fee takes more than the portfolio is worth; 12 000 arrive the day after.
LOST = case(*HELD, _Row(T.FEE, on("2022-05-11"), amount="-9000"), _deposit(on("2022-05-12"), "12000"))
#: The same loss in November, and the money in February: worth nothing over New Year.
LOST_OVER_NEW_YEAR = case(*HELD, _Row(T.FEE, on("2022-11-16"), amount="-9000"), _deposit(on("2023-02-15"), "12000"))


@pytest.mark.asyncio
@pytest.mark.parametrize("beside", [(), (KPI,)], ids=["alone", "beside-the-kpis"])
async def test_a_day_that_lost_everything_costs_its_own_year_alone(tmp_path, own_books, beside):
    assert LOST.worth(day("2022-05-11")) < 0 < LOST.worth(day("2022-05-12")), "premise"

    async with stored(tmp_path, LOST) as book:
        results = await ask(book, ["YARD"], beside=beside)
        result = answered(results[YEARLY])
        yard, _reason = of_benchmarks(book, result)["YARD"]

    if beside:
        assert (results[KPI].status, results[KPI].error.code) == (UNAVAILABLE, RiskErrorCode.UNDEFINED_METRIC), "premise: the period is lost"
    first, _lost, *after = bars(LOST.worth, A, Stretch(EVE, put_in=5000))
    assert result.output.portfolio_years[1].period_return == -1.0
    assert_bars(result.output.portfolio_years, [first, Bar(2022, day("2021-12-31"), day("2022-12-30"), -1.0, True), *after])
    assert_bars(yard, benchmark_bars(YARD, (EVE, END)))


@pytest.mark.asyncio
async def test_after_a_loss_the_next_bar_starts_from_the_day_there_is_money_again(tmp_path, own_books):
    async with stored(tmp_path, LOST_OVER_NEW_YEAR) as book:
        result = await years(book, ["YARD"])
        yard, _reason = of_benchmarks(book, result)["YARD"]

    first, lost, *after = result.output.portfolio_years
    assert (first.year, lost.year, lost.period_return, lost.end_date, lost.complete) == (2021, 2022, -1.0, day("2022-11-16"), False)
    assert (after[0].start_date, after[0].complete) == (day("2023-02-15"), False)
    assert_bars(after, bars(LOST_OVER_NEW_YEAR.worth, A, Stretch(day("2023-02-15"))))
    assert_bars(yard, benchmark_bars(YARD, (EVE, "2022-11-16"), ("2023-02-15", END)))


# =============================================================================
# A broker, and a slice
# =============================================================================

C = weekly("2021-01-01", base=50, pace=0.5)
TWO_BROKERS = case(*PLAIN.rows, _deposit(on("2022-03-04"), "3000", broker="other"), _buy(on("2022-03-11"), "C", "50", "2600", name="C", broker="other"), quotes={"C": C})


@pytest.mark.asyncio
@pytest.mark.parametrize(("broker", "opens_on", "observed"), [("main", "2021-06-17", "2021-06-18"), ("other", "2022-03-04", "2022-03-11")])
async def test_a_broker_has_the_years_of_its_own_life(tmp_path, own_books, broker, opens_on, observed):
    async with stored(tmp_path, TWO_BROKERS) as book:
        result = await years(book, ["YARD"], broker_ids=[book.brokers[broker]])
        yard, _reason = of_benchmarks(book, result)["YARD"]

    assert_bars(result.output.portfolio_years, bars(lambda when: TWO_BROKERS.worth(when, broker), quoted_from(observed), Stretch(day(opens_on), put_in={"main": 5000, "other": 3000}[broker])))
    assert_bars(yard, benchmark_bars(YARD, (opens_on, END)))


def short_sale(sold: str, back: str) -> tuple[_Row, ...]:
    """5 of A sold by a broker that has none, and bought back: until then nobody knows what that debt is worth."""
    return (_deposit(on(BORN), "900", broker="other"), sell(sold, "5", "500", broker="other"), _buy(on(back), "A", "5", "510", name="back", broker="other"))


#: The rows of 40 A and something else, and the years with a day on which the slice of A has no known value.
UNKNOWN = {
    "in-one-year": ((*HELD, *short_sale("2022-03-02", "2022-03-16")), {2022}),
    "over-new-year": ((*HELD, *short_sale("2022-12-14", "2023-01-11")), {2022, 2023}),
    # From the cost on, the money of the slice has no value until a reading starts after it.
    "a-cost-without-a-rate": ((*HELD, _Row(T.FEE, on("2022-03-02"), amount="-5", asset="A", currency="CHF")), {2022}),
}


@pytest.mark.asyncio
@pytest.mark.parametrize("name", UNKNOWN)
async def test_a_year_with_a_day_of_unknown_value_has_no_bar(tmp_path, own_books, name):
    """And the benchmark keeps that year whole."""
    rows, unknown = UNKNOWN[name]
    async with stored(tmp_path, case(*rows)) as book:
        result = await years(book, ["YARD"], asset_ids=[book.assets["A"]])
        yard, _reason = of_benchmarks(book, result)["YARD"]

    # 40 of A, from the price paid: a slice has no cash
    expected = bars(lambda when: 40 * last_close(A, when), A, Stretch(EVE, put_in=4100))
    assert_bars(result.output.portfolio_years, [bar for bar in expected if bar.year not in unknown])
    assert_bars(yard, benchmark_bars(YARD, (EVE, END)))


# =============================================================================
# Years in which the portfolio was empty
# =============================================================================


def emptied(when: str, proceeds: str) -> tuple[_Row, ...]:
    """The 40 of A sold for ``proceeds``, and all the money, 900 more, taken out the same day."""
    return (sell(when, "40", proceeds), _Row(T.WITHDRAWAL, on(when), amount=f"-{float(proceeds) + 900:.2f}"))


def back_in(when: str, bought: str) -> tuple[_Row, ...]:
    """7 000 paid in on a day A has no quote, and spent on a Friday after it."""
    return (_deposit(on(when), "7000"), _buy(on(bought), "A", "50", "6000", name="again"))


AT_THE_CLOSE = f"{40 * last_close(A, day('2022-12-14')):.2f}"


@dataclass(frozen=True)
class Break:
    """A book emptied on ``sold``, a Wednesday, for ``proceeds``, and opened again in cash. ``cuts``: where the benchmark is measured."""

    sold: str
    proceeds: str
    reopened: str
    bought: str
    cuts: tuple[tuple[str | date, str | date], ...]

    @property
    def book_case(self) -> Case:
        return case(*HELD, *emptied(self.sold, self.proceeds), *back_in(self.reopened, self.bought))

    @property
    def expected(self) -> list[Bar]:
        """A sale at the last close leaves nothing to say on its own day: the bar ends on the eve, the last day with a value."""
        observed = [quoted for quoted in A if quoted < day(self.sold)] + [day(self.sold) - ONE_DAY] + quoted_from(self.bought)
        taken_out = None if self.proceeds == AT_THE_CLOSE else float(self.proceeds) + 900
        return bars(self.book_case.worth, observed, Stretch(EVE, day(self.sold) - (ONE_DAY if taken_out is None else timedelta(0)), put_in=5000, taken_out=taken_out), Stretch(day(self.reopened)))


#: Sold on 14 December 2022, back on Monday 4 March 2024: 2022 is cut at its end and 2024 at its start, for the benchmark too.
BACK_IN_MARCH = Break("2022-12-14", "3500", "2024-03-04", "2024-03-15", ((EVE, "2022-12-14"), ("2022-12-31", "2023-12-31"), ("2024-03-04", END)))
BREAKS = {
    "back-in-march": BACK_IN_MARCH,
    "back-in-march-sold-at-the-close": Break("2022-12-14", AT_THE_CLOSE, "2024-03-04", "2024-03-15", ((EVE, "2022-12-13"), ("2022-12-31", "2023-12-31"), ("2024-03-04", END))),
    "back-in-the-first-week": Break("2022-12-14", "3500", "2024-01-03", "2024-01-12", ((EVE, "2022-12-14"), ("2022-12-31", END))),
    "sold-in-may": Break("2022-05-11", "3800", "2024-03-04", "2024-03-15", ((EVE, "2022-05-11"), ("2022-12-31", "2023-12-31"), ("2024-03-04", END))),
    # Out on 28 December and back on 4 January: both years are whole, and nothing is cut.
    "a-week-around-new-year": Break("2022-12-28", "3800", "2023-01-04", "2023-01-13", ((EVE, END),)),
    "a-hole": Break("2023-03-15", "3900", "2023-10-11", "2023-10-20", ((EVE, END),)),
    "a-hole-in-the-first-year": Break("2021-08-11", "3900", "2021-10-13", "2021-10-22", ((EVE, END),)),
}
#: The bars that say it: year, whether it is whole.
TOLD = {
    "back-in-march": {2021: False, 2022: False, 2024: False, 2025: False},
    "back-in-march-sold-at-the-close": {2021: False, 2022: False, 2024: False, 2025: False},
    "back-in-the-first-week": {2021: False, 2022: False, 2024: True, 2025: False},
    "sold-in-may": {2021: False, 2022: False, 2024: False, 2025: False},
    "a-week-around-new-year": {2021: False, 2022: True, 2023: True, 2024: True, 2025: False},
    "a-hole": {2021: False, 2022: True, 2023: True, 2024: True, 2025: False},
    "a-hole-in-the-first-year": {2021: False, 2022: True, 2023: True, 2024: True, 2025: False},
}


@pytest.mark.asyncio
@pytest.mark.parametrize("name", BREAKS)
async def test_a_portfolio_emptied_and_opened_again(tmp_path, own_books, name):
    """The day it was emptied ends its bar with what it lost, and the next bar starts from the day it opened again: the benchmark is
    cut there with it, unless that end of the year is whole. A year with nothing is absent for the portfolio and whole for the
    benchmark; a hole inside a year leaves one bar."""
    asked = BREAKS[name]
    async with stored(tmp_path, asked.book_case) as book:
        result = await years(book, ["YARD"])
        yard, _reason = of_benchmarks(book, result)["YARD"]

    assert {bar.year: bar.complete for bar in result.output.portfolio_years} == TOLD[name]
    assert_bars(result.output.portfolio_years, asked.expected)
    assert {bar.year: bar.complete for bar in yard} == {2023: True} | TOLD[name]
    assert_bars(yard, benchmark_bars(YARD, *asked.cuts))


@pytest.mark.asyncio
async def test_the_cut_years_by_hand(tmp_path, own_books):
    """Sold for 3 500 on 14 December 2022, with 900 in cash, and back with 7 000 on 4 March 2024."""
    async with stored(tmp_path, BACK_IN_MARCH.book_case) as book:
        result = await years(book, ["YARD"])
        yard, _reason = of_benchmarks(book, result)["YARD"]

    portfolio, beside = ({bar.year: bar for bar in series} for series in (result.output.portfolio_years, yard))
    dates = {year: (day(start), day(end)) for year, start, end in ((2022, "2021-12-31", "2022-12-14"), (2024, "2024-03-04", "2024-12-27"))}
    for year, span in dates.items():
        assert [(bar.start_date, bar.end_date, bar.complete) for bar in (portfolio[year], beside[year])] == [(*span, False)] * 2, year
    assert portfolio[2022].period_return == pytest.approx(4400 / (40 * A[day("2021-12-31")] + 900) - 1, abs=1e-9)
    assert portfolio[2024].period_return == pytest.approx((50 * A[day("2024-12-27")] + 1000) / 7000 - 1, abs=1e-9)
    assert beside[2022].period_return == pytest.approx(66.5 / YARD[day("2021-12-31")] - 1, abs=1e-9)
    assert beside[2024].period_return == pytest.approx(YARD[day("2024-12-27")] / 101.0 - 1, abs=1e-9)
    assert (beside[2023].period_return, beside[2023].complete) == (pytest.approx(YARD[day("2023-12-29")] / YARD[day("2022-12-30")] - 1, abs=1e-9), True)


@pytest.mark.asyncio
async def test_a_portfolio_back_with_a_quoted_purchase_counts_it_from_the_price_paid(tmp_path, own_books):
    """The first bar after the break holds what the purchase of its first day made, as the first bar of a life does, and the
    benchmark starts where it starts."""
    reopened = day("2024-04-12")
    book_case = case(*HELD, *emptied("2022-12-14", "3500"), _deposit(on(reopened), "7000"), _buy(on(reopened), "A", "50", "6000", name="again"))
    async with stored(tmp_path, book_case) as book:
        result = await years(book, ["YARD"])
        yard, _reason = of_benchmarks(book, result)["YARD"]

    told, beside = ({bar.year: bar for bar in series} for series in (result.output.portfolio_years, yard))
    assert list(told) == [2021, 2022, 2024, 2025]
    assert told[2024].start_date in (reopened, reopened - ONE_DAY)
    assert beside[2024].start_date == told[2024].start_date
    assert told[2024].period_return == pytest.approx(book_case.worth(day("2024-12-31")) / 7000 - 1, abs=1e-9)
    assert beside[2024].period_return == pytest.approx(YARD[day("2024-12-27")] / last_close(YARD, told[2024].start_date) - 1, abs=1e-9)


@pytest.mark.asyncio
async def test_a_price_of_zero_while_a_benchmark_is_not_measured_costs_it_nothing(tmp_path, own_books):
    """On 16 December 2022, two days after the portfolio was emptied: no window of the benchmark holds that day."""
    quotes = YARD | {day("2022-12-16"): 0.0}
    async with stored(tmp_path, case(*BACK_IN_MARCH.book_case.rows, quotes={"YARD": quotes})) as book:
        told, reason = of_benchmarks(book, await years(book, ["YARD"]))["YARD"]

    assert reason is None
    assert_bars(told, benchmark_bars(YARD, *BACK_IN_MARCH.cuts))


ELSEWHERE = case(*HELD, *emptied("2022-05-11", "3800"), _deposit(on(BORN), "3000", broker="other"), _buy(on(BORN), "C", "50", "2600", name="C", broker="other"), quotes={"C": C, "YOUNG": weekly("2023-03-03", base=30)})


@pytest.mark.asyncio
async def test_a_broker_emptied_for_good_ends_with_its_last_year(tmp_path, own_books):
    """DECLARED LIMIT: what the last day of all made is not known, and the bar ends before it. The benchmark ends there too, and one
    born in 2023 has no price inside that life."""
    async with stored(tmp_path, ELSEWHERE) as book:
        result = await years(book, ["YARD", "YOUNG"], broker_ids=[book.brokers["main"]])
        beside = of_benchmarks(book, result)

    assert_bars(result.output.portfolio_years, bars(lambda when: ELSEWHERE.worth(when, "main"), {*A, day("2022-05-10")}, Stretch(EVE, day("2022-05-10"), put_in=5000)))
    assert_bars(beside["YARD"][0], benchmark_bars(YARD, (EVE, "2022-05-10")))
    # The same span: the benchmark's last price in it is the Friday before
    assert [(series[-1].year, series[-1].end_date, series[-1].complete) for series in (result.output.portfolio_years, beside["YARD"][0])] == [(2022, day("2022-05-10"), False), (2022, day("2022-05-06"), False)]
    assert beside["YOUNG"] == ([], "missing_price")


# =============================================================================
# Where a benchmark is measured: the windows
# =============================================================================


def windows_by_year(windows: Sequence[tuple[date, date]]) -> dict[int, tuple[str, str]]:
    """The windows cut at each 31 December, however they are joined: the days a benchmark is measured on in each year."""
    found = {}
    for start, end in windows:
        for year in range(start.year, end.year + 1):
            since, until = max(start, date(year - 1, 12, 31)), min(end, date(year, 12, 31))
            if since < until:
                assert year not in found
                found[year] = (since.isoformat(), until.isoformat())
    return found


WHOLE = {year: (f"{year - 1}-12-31", f"{year}-12-31") for year in range(2021, 2025)}
FROM_BIRTH = {2021: ("2021-06-17", "2021-12-31")}
UNTIL_THE_END = {2025: ("2024-12-31", "2025-06-30")}
LIFE = WHOLE | FROM_BIRTH | UNTIL_THE_END
#: The stretches with a value (from the close its returns run from, to its last day), the years of unknown value, and the windows.
WINDOWS = {
    "a-plain-life": ([("2021-06-17", "2025-06-30")], set(), LIFE),
    "back-in-march": ([("2021-06-17", "2022-05-11"), ("2024-03-04", "2025-06-30")], set(), LIFE | {2022: ("2021-12-31", "2022-05-11"), 2024: ("2024-03-04", "2024-12-31")}),
    "a-gap-across-new-year": ([("2021-06-17", "2022-11-16"), ("2023-02-15", "2025-06-30")], set(), LIFE | {2022: ("2021-12-31", "2022-11-16"), 2023: ("2023-02-15", "2023-12-31")}),
    "a-week-around-new-year": ([("2021-06-17", "2022-12-28"), ("2023-01-04", "2025-06-30")], set(), LIFE),
    # The last days that leave an end of the year whole, and the first that do not.
    "out-on-the-25th-and-back-on-the-7th": ([("2021-06-17", "2022-12-25"), ("2023-01-07", "2025-06-30")], set(), LIFE),
    "out-on-the-24th-and-back-on-the-8th": ([("2021-06-17", "2022-12-24"), ("2023-01-08", "2025-06-30")], set(), LIFE | {2022: ("2021-12-31", "2022-12-24"), 2023: ("2023-01-08", "2023-12-31")}),
    "a-hole-in-the-middle": ([("2021-06-17", "2023-03-15"), ("2023-10-11", "2025-06-30")], set(), LIFE),
    "a-hole-and-then-out-in-september": ([("2021-06-17", "2023-02-15"), ("2023-04-12", "2023-09-13"), ("2024-01-03", "2025-06-30")], set(), LIFE | {2023: ("2022-12-31", "2023-09-13")}),
    "emptied-for-good-in-may": ([("2021-06-17", "2022-05-10")], set(), FROM_BIRTH | {2022: ("2021-12-31", "2022-05-10")}),
    "back-in-march-of-a-year-of-unknown-value": ([("2021-06-17", "2022-05-11"), ("2024-03-04", "2025-06-30")], {2024}, LIFE | {2022: ("2021-12-31", "2022-05-11")}),
    "a-year-of-unknown-value": ([("2021-06-17", "2025-06-30")], {2023}, LIFE),
    # Bought on 31 December, measured from the eve; or in cash that day, whose close is the first of 2022.
    "bought-on-31-december": ([("2021-12-30", "2025-06-30")], set(), LIFE | {2021: ("2021-12-30", "2021-12-31")}),
    "in-cash-on-31-december": ([("2021-12-31", "2025-06-30")], set(), {year: window for year, window in LIFE.items() if year > 2021}),
    "born-on-4-january": ([("2022-01-04", "2025-06-30")], set(), {year: window for year, window in LIFE.items() if year > 2022} | {2022: ("2022-01-04", "2022-12-31")}),
    "bought-today": ([("2025-06-29", "2025-06-30")], set(), {2025: ("2025-06-29", "2025-06-30")}),
    "in-cash-today": ([("2025-06-30", "2025-06-30")], set(), {}),
}


@pytest.mark.parametrize("name", WINDOWS)
def test_where_a_benchmark_is_measured(name):
    stretches, unknown_years, expected = WINDOWS[name]

    windows = yearly_module.benchmark_windows([(day(start), day(end)) for start, end in stretches], unknown_years=frozenset(unknown_years), end=END)

    assert windows_by_year(windows) == expected


# =============================================================================
# Years in cash
# =============================================================================


@pytest.mark.asyncio
async def test_a_year_of_cash_has_a_bar_at_zero(tmp_path, own_books):
    """A sold in November 2022 and still quoted, the money kept, spent again in February 2024."""
    book_case = case(*HELD, sell("2022-11-09", "40", "4321"), _buy(on("2024-02-02"), "A", "40", "4500", name="again"))
    async with stored(tmp_path, book_case) as book:
        told = {bar.year: bar for bar in (await years(book)).output.portfolio_years}

    assert list(told) == [2021, 2022, 2023, 2024, 2025]
    cash = told[2023]
    assert (cash.period_return, cash.complete) == (0.0, True)
    assert told[2022].end_date <= cash.start_date <= day("2023-01-07") and cash.end_date > day("2023-12-24")
    assert told[2022].period_return == pytest.approx(5221 / book_case.worth(day("2021-12-31")) - 1, abs=1e-9)
    assert told[2024].period_return == pytest.approx(book_case.worth(day("2024-12-31")) / 5221 - 1, abs=1e-9)


@pytest.mark.asyncio
async def test_a_year_of_cash_is_at_zero_when_what_was_sold_is_quoted_no_more(tmp_path, own_books):
    """A bond paid back on Wednesday 9 November 2022, away from its last close of the Friday before: what it made that day is of
    2022, and 2023 stood still."""
    bond = weekly("2020-01-03", "2022-11-04", base=95)
    book_case = case(_deposit(on(BORN), "5000"), _buy(on(BORN), "BOND", "40", "4100"), _Row(T.SELL, on("2022-11-09"), "-40", "4321", "BOND"), quotes={"BOND": bond})
    assert abs(book_case.worth(day("2022-11-04")) / 5221 - 1) > 0.01, "premise: the last day moved the value"

    async with stored(tmp_path, book_case) as book:
        told = {bar.year: bar for bar in (await years(book)).output.portfolio_years}

    assert list(told) == [2021, 2022, 2023, 2024, 2025]
    wanted = {2022: 5221 / book_case.worth(day("2021-12-31")) - 1, 2023: 0.0, 2024: 0.0, 2025: 0.0}
    assert {year: told[year].period_return for year in wanted} == pytest.approx(wanted, abs=1e-9)


@pytest.mark.asyncio
async def test_a_year_lived_to_its_end_in_cash_is_whole(tmp_path, own_books):
    """The bond paid back at its last close, in November: nothing moved after it, and 2022 still runs to 31 December."""
    bond = weekly("2020-01-03", "2022-11-04", base=95)
    paid = f"{40 * last_close(bond, day('2022-11-09')):.2f}"
    async with stored(tmp_path, case(_deposit(on(BORN), "5000"), _buy(on(BORN), "BOND", "40", "4100"), _Row(T.SELL, on("2022-11-09"), "-40", paid, "BOND"), quotes={"BOND": bond})) as book:
        told = {bar.year: bar for bar in (await years(book)).output.portfolio_years}

    assert (told[2022].end_date, told[2022].complete) == (day("2022-12-31"), True)
    assert (told[2023].start_date, told[2023].period_return, told[2023].complete) == (day("2022-12-31"), 0.0, True)


#: Money for three days, a year before the rest: in cash, or spent on something with no quote in between.
THREE_DAYS = {
    "in-cash": (_deposit(on("2020-06-15"), "1000"), _Row(T.WITHDRAWAL, on("2020-06-18"), amount="-1000")),
    "invested": (_deposit(on("2020-06-15"), "1000"), _buy(on("2020-06-15"), "A", "5", "500", name="brief"), _Row(T.SELL, on("2020-06-17"), "-5", "520", "A"), _Row(T.WITHDRAWAL, on("2020-06-18"), amount="-1020")),
}


@pytest.mark.asyncio
@pytest.mark.parametrize("name", THREE_DAYS)
@pytest.mark.parametrize("reopened", [False, True])
async def test_a_portfolio_held_for_three_days_between_two_quotes(tmp_path, own_books, name, reopened):
    """Nothing is quoted while it lasts: an answer all the same, and the years of the money that comes later."""
    assert not any(day("2020-06-15") <= quoted <= day("2020-06-18") for quoted in A), "premise: no quote inside"
    rows = (*THREE_DAYS[name], *(HELD if reopened else ()))
    async with stored(tmp_path, case(*rows)) as book:
        result = (await ask(book, ["YARD"], first="2020-06-15"))[YEARLY]

    if not reopened and result.output is None:
        assert result.error.code == RiskErrorCode.INSUFFICIENT_HISTORY
        return
    told = {bar.year: bar for bar in answered(result).output.portfolio_years}
    assert set(told) - {2020} == ({2021, 2022, 2023, 2024, 2025} if reopened else set())
    assert 2020 not in told or day("2020-06-14") <= told[2020].start_date < told[2020].end_date <= day("2020-06-18")


@pytest.mark.asyncio
async def test_a_portfolio_never_invested_has_its_years_at_zero(tmp_path, own_books):
    async with stored(tmp_path, case(_deposit(on(BORN), "5000"))) as book:
        told = (await years(book)).output.portfolio_years

    assert [(bar.year, bar.period_return, bar.complete) for bar in told] == [(2021, 0.0, False), (2022, 0.0, True), (2023, 0.0, True), (2024, 0.0, True), (2025, 0.0, False)]
    assert told[0].start_date == BORN
    assert all(before.end_date == after.start_date for before, after in pairwise(told))


# =============================================================================
# The period of the request
# =============================================================================


@dataclass(frozen=True)
class Asked:
    book_case: Case
    broker: str | None = None
    assets: tuple[str, ...] = ()

    def scope(self, book: _Stored) -> dict[str, list[int]]:
        return ({"broker_ids": [book.brokers[self.broker]]} if self.broker else {}) | ({"asset_ids": [book.assets[name] for name in self.assets]} if self.assets else {})


LIVES = {
    "plain": Asked(PLAIN),
    "cash-first": Asked(CASH_FIRST),
    "a-day-that-lost-everything": Asked(LOST),
    "worth-nothing-over-new-year": Asked(LOST_OVER_NEW_YEAR),
    **{name: Asked(BREAKS[name].book_case) for name in ("back-in-march", "back-in-march-sold-at-the-close", "a-week-around-new-year", "a-hole")},
    "a-broker-emptied-for-good": Asked(ELSEWHERE, broker="main"),
    "a-slice-with-an-unknown-year": Asked(case(*UNKNOWN["in-one-year"][0]), assets=("A",)),
    "a-slice-with-a-cost-without-a-rate": Asked(case(*UNKNOWN["a-cost-without-a-rate"][0]), assets=("A",)),
}


@pytest.mark.asyncio
@pytest.mark.parametrize("name", LIVES)
async def test_the_start_of_the_period_changes_nothing(tmp_path, own_books, name):
    """Two days at the end, before it was born, years after it, and beside another analytic: the whole item but the clock."""
    asked = LIVES[name]
    periods = {"from-its-first-day": (BORN, ()), "two-days": (END - ONE_DAY, ()), "before-it-was-born": ("2019-03-05", ()), "years-after": ("2024-05-07", ()), "beside-the-kpis": ("2024-05-07", (KPI,)), "beside-the-kpis-of-a-life": (BORN, (KPI,))}
    items = {}
    async with stored(tmp_path, asked.book_case) as book:
        for period, (first, beside) in periods.items():
            empty_the_caches()
            items[period] = (await years(book, list(BENCHMARKS), first=first, beside=beside, **asked.scope(book))).model_dump(mode="json", exclude=NOT_THE_CLOCK)

    assert items["from-its-first-day"]["output"]["portfolio_years"]
    for period, item in items.items():
        assert item == items["from-its-first-day"], period


# =============================================================================
# The bars together, and one bar alone
# =============================================================================


@pytest.mark.asyncio
@pytest.mark.parametrize("name", ["plain", "cash-first", "back-in-march", "a-week-around-new-year", "a-hole", "a-broker-emptied-for-good"])
async def test_the_bars_compound_to_the_return_of_the_whole_life(tmp_path, own_books, name):
    """Against the portfolio's own daily series, read in one go."""
    asked = LIVES[name]
    async with stored(tmp_path, asked.book_case) as book:
        told = (await years(book, **asked.scope(book))).output.portfolio_years
        run = await PortfolioCalculationEngine(book.db).calculate(user_id=book.user_id, broker_ids=asked.scope(book).get("broker_ids"), date_to=END, target_currency="EUR", include_positions=True)

    whole_life = [step.cumulative for step in perimeter_returns(run, date_to=END) if step.cumulative is not None][-1]
    assert abs(whole_life) > 0.001, "premise"
    assert math.prod(1 + bar.period_return for bar in told) - 1 == pytest.approx(float(whole_life), abs=1e-9)


@pytest.mark.asyncio
@pytest.mark.parametrize("year", [2022, 2023, 2024])
async def test_a_bar_is_the_return_of_the_period_from_the_31_december_before(tmp_path, own_books, year):
    """The comparison asked for that year alone: both sides."""
    async with stored(tmp_path, PLAIN) as book:
        result = await years(book, ["YARD"])
        yard, _reason = of_benchmarks(book, result)["YARD"]
        against = {"comparison_asset_id": book.assets["YARD"]}
        period = answered((await service_books.ask_book(book, {"comparison": ("comparison", against)}, on(date(year - 1, 12, 31)), on(date(year, 12, 31))))["comparison"]).output

    (portfolio,), (benchmark,) = ([bar for bar in series if bar.year == year] for series in (result.output.portfolio_years, yard))
    assert (portfolio.period_return, benchmark.period_return) == pytest.approx((period.primary_cumulative_return, period.comparison_cumulative_return), abs=1e-9)


# =============================================================================
# Born today, or yesterday
# =============================================================================


@pytest.mark.asyncio
@pytest.mark.parametrize("today", [day("2025-06-27"), date.today()], ids=["a-friday", "really-today"])
@pytest.mark.parametrize("days_ago", [0, 1])
async def test_a_portfolio_bought_today_or_yesterday_has_its_first_return(tmp_path, own_books, today, days_ago):
    """One bar, but for a life across New Year, which has one in each year: the judge says which."""
    bought = today - days_ago * ONE_DAY
    quotes = {"A": {today - ONE_DAY: 101.0, today: 103.5}, "YARD": {today - 2 * ONE_DAY: 50.0, today - ONE_DAY: 51.0, today: 53.0}}
    book_case = case(_deposit(on(bought), "5000"), _buy(on(bought), "A", "40", "4100"), quotes=quotes)
    async with stored(tmp_path, book_case) as book:
        result = await years(book, ["YARD"], first=today, last=today)
        yard, _reason = of_benchmarks(book, result)["YARD"]

    eve = bought - ONE_DAY
    assert_bars(result.output.portfolio_years, bars(book_case.worth, quotes["A"], Stretch(eve, today, put_in=5000), end=today))
    assert_bars(yard, benchmark_bars(quotes["YARD"], (eve, today), end=today))


@pytest.mark.asyncio
@pytest.mark.parametrize("today", [END, date.today()], ids=["in-the-past", "really-today"])
async def test_money_that_arrived_today_has_no_return_yet(tmp_path, own_books, today):
    async with stored(tmp_path, case(_deposit(on(today), "5000"))) as book:
        results = [(await ask(book, benchmarks, first=today, last=today))[YEARLY] for benchmarks in ((), ("YARD",))]

    assert [(result.status, result.error.code) for result in results] == [(UNAVAILABLE, RiskErrorCode.INSUFFICIENT_HISTORY)] * 2


# =============================================================================
# Several benchmarks, and the ones that have no year
# =============================================================================

WITHOUT_YEARS = {
    "stopped-before-the-life": (weekly("2020-01-03", "2021-03-05"), "missing_price"),
    "priced-after-the-life": ({day("2025-07-04"): 50.0, day("2025-07-11"): 51.0}, "missing_price"),
    "never-priced": ({}, "no_price_source"),
    "one-price": ({day("2023-05-05"): 50.0}, "insufficient_history"),
}


@pytest.mark.asyncio
@pytest.mark.parametrize("name", WITHOUT_YEARS)
async def test_a_benchmark_without_years_says_why(tmp_path, own_books, name):
    quotes, reason = WITHOUT_YEARS[name]
    async with stored(tmp_path, case(*PLAIN.rows, quotes={"ODD": quotes})) as book:
        result = await years(book, ["ODD", "YARD"])
        beside = of_benchmarks(book, result)

    assert beside["ODD"] == ([], reason)
    assert_bars(result.output.portfolio_years, PLAIN_BARS)
    assert_bars(beside["YARD"][0], benchmark_bars(YARD, (EVE, END)))


@pytest.mark.asyncio
async def test_one_price_of_zero_leaves_a_benchmark_without_any_year(tmp_path, own_books):
    """PINNED ON ITS OWN, it may change: one bad price in May 2023, good ones on every other Friday, and no year at all."""
    async with stored(tmp_path, case(*PLAIN.rows, quotes={"ODD": weekly("2020-01-03") | {day("2023-05-05"): 0.0}})) as book:
        result = await years(book, ["ODD", "YARD"])
        beside = of_benchmarks(book, result)

    assert beside["ODD"] == ([], "zero_price")
    assert_bars(result.output.portfolio_years, PLAIN_BARS)
    assert_bars(beside["YARD"][0], benchmark_bars(YARD, (EVE, END)))


def in_dollars(*rows: _Row) -> Case:
    return case(*rows, quotes={"DOLLARS": weekly("2020-01-03", base=30)}, currencies={"DOLLARS": "USD"})


async def add_rates(book: _Stored, first: str) -> None:
    """A rate that never moves, every Friday from ``first``."""
    book.db.add_all(FxRate(date=friday, base="EUR", quote="USD", rate=Decimal("1.1"), source="TEST") for friday in weekly(first))
    await book.db.commit()


@pytest.mark.asyncio
async def test_a_benchmark_whose_rates_start_late_has_the_years_from_there(tmp_path, own_books):
    """PINNED ON ITS OWN, it may change: in dollars, priced all along, with a rate from 2023 on. As with a first price that comes
    late: the years before are absent, and the bars start where the rates do."""
    book_case = in_dollars(*PLAIN.rows)
    async with stored(tmp_path, book_case) as book:
        await add_rates(book, "2023-03-03")
        result = await years(book, ["DOLLARS", "YARD"])
        beside = of_benchmarks(book, result)

    assert_bars(beside["DOLLARS"][0], benchmark_bars(book_case.quotes["DOLLARS"], ("2023-03-03", END)))
    assert [(bar.year, bar.complete) for bar in beside["DOLLARS"][0]] == [(2023, False), (2024, True), (2025, False)]
    assert_bars(result.output.portfolio_years, PLAIN_BARS)
    assert_bars(beside["YARD"][0], benchmark_bars(YARD, (EVE, END)))


@pytest.mark.asyncio
async def test_rates_that_start_after_a_cut_leave_the_years_before_it_absent(tmp_path, own_books):
    """The same, when the first span the benchmark is measured on has no rate at all."""
    book_case = in_dollars(*BACK_IN_MARCH.book_case.rows)
    async with stored(tmp_path, book_case) as book:
        await add_rates(book, "2024-01-05")
        beside = of_benchmarks(book, await years(book, ["DOLLARS"]))

    assert_bars(beside["DOLLARS"][0], benchmark_bars(book_case.quotes["DOLLARS"], ("2024-03-04", END)))


@pytest.mark.asyncio
async def test_a_bar_that_also_holds_the_year_before_is_not_whole(tmp_path, own_books):
    """No price for the whole of 2023: that year is absent, and the next bar runs from the last price of 2022, and says so."""
    silent = {when: close for when, close in weekly("2020-01-03", base=30).items() if when.year != 2023}
    async with stored(tmp_path, case(*PLAIN.rows, quotes={"SILENT": silent})) as book:
        bars_of, _reason = of_benchmarks(book, await years(book, ["SILENT"]))["SILENT"]

    told = {bar.year: bar for bar in bars_of}
    assert {year: bar.complete for year, bar in told.items()} == {2021: False, 2022: True, 2024: False, 2025: False}
    assert told[2024].start_date == max(when for when in silent if when.year == 2022)


@pytest.mark.asyncio
async def test_a_benchmark_never_priced_that_has_a_provider_is_only_waiting_for_a_price(tmp_path, own_books):
    async with stored(tmp_path, case(*PLAIN.rows, quotes={"ODD": {}})) as book:
        book.db.add(AssetProviderAssignment(asset_id=book.assets["ODD"], provider_code="mockprov", identifier="ODD", identifier_type="OTHER"))
        await book.db.commit()
        beside = of_benchmarks(book, await years(book, ["ODD"]))

    assert beside["ODD"] == ([], "missing_price")


@pytest.mark.asyncio
async def test_three_benchmarks_and_one_without_a_rate(tmp_path, own_books):
    """Each is read alone: the other two are what they are when asked by themselves."""
    async with stored(tmp_path, case(*PLAIN.rows, quotes={"DOLLARS": weekly("2020-01-03", base=30)}, currencies={"DOLLARS": "USD"})) as book:
        together = await years(book, ["LATE", "DOLLARS", "YARD"])
        beside = of_benchmarks(book, together)
        alone = {name: of_benchmarks(book, await years(book, [name]))[name] for name in ("LATE", "YARD")}

    assert beside == {**alone, "DOLLARS": ([], "missing_fx")}
    assert_bars(together.output.portfolio_years, PLAIN_BARS)
    assert_bars(beside["LATE"][0], benchmark_bars(LATE, (EVE, END)))
    assert_bars(beside["YARD"][0], benchmark_bars(YARD, (EVE, END)))


# =============================================================================
# The benchmarks alone, what a request reads, and what is refused
# =============================================================================


@pytest.mark.asyncio
@pytest.mark.parametrize("name", LIVES)
async def test_the_benchmarks_are_the_same_without_the_portfolio(tmp_path, own_books, name):
    asked = LIVES[name]
    async with stored(tmp_path, asked.book_case) as book:
        with_it = await years(book, list(BENCHMARKS), include_portfolio=True, **asked.scope(book))
        empty_the_caches()
        without = await years(book, list(BENCHMARKS), include_portfolio=False, **asked.scope(book))

    assert with_it.output.portfolio_years and without.output.portfolio_years == []
    assert without.output.benchmarks == with_it.output.benchmarks
    assert any(item.years for item in without.output.benchmarks)


@pytest.mark.asyncio
@pytest.mark.parametrize("benchmarks", [(), tuple(BENCHMARKS)], ids=["no-benchmark", "three"])
async def test_a_request_for_the_years_alone_reads_only_the_benchmarks_and_replays_once(tmp_path, own_books, price_reads, portfolio_reads, benchmarks):
    async with stored(tmp_path, PLAIN) as book:
        await years(book, benchmarks, first=END - ONE_DAY)
        names = {asset_id: name for name, asset_id in book.assets.items()}

    read = {name: sum(count for (asset_id, _start), count in price_reads.items() if names[asset_id] == name) for name in names.values()}
    assert {name: count for name, count in read.items() if count} == dict.fromkeys(benchmarks, 1)
    assert portfolio_reads["replays"] == 1


@pytest.mark.asyncio
async def test_what_a_request_may_not_ask(tmp_path, own_books):
    """An asset nobody knows, the same one twice, too many, a word it does not know: each costs its own item alone."""
    async with stored(tmp_path, PLAIN) as book:
        yard, unknown = book.assets["YARD"], max(book.assets.values()) + 1000
        refused = {
            "unknown": {"benchmark_asset_ids": [yard, unknown]},
            "unknown-without-the-portfolio": {"benchmark_asset_ids": [unknown], "include_portfolio": False},
            "twice": {"benchmark_asset_ids": [yard, yard]},
            "too-many": {"benchmark_asset_ids": list(range(1, 22))},
            "surprise": {"benchmark_asset_ids": [yard], "surprise": 1},
        }
        results = await service_books.ask_book(book, {"asked-well": (YEARLY, {"benchmark_asset_ids": [yard]}), **{name: (YEARLY, parameters) for name, parameters in refused.items()}}, on(BORN), on(END))

    assert_bars(answered(results["asked-well"]).output.portfolio_years, PLAIN_BARS)
    assert {name: (results[name].status, results[name].error.code) for name in refused} == dict.fromkeys(refused, (UNAVAILABLE, RiskErrorCode.INVALID_PARAMETERS))
