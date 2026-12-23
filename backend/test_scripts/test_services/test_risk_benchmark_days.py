"""A benchmark beside a portfolio's real history: what it is worth on the days it has no price of its own.

A portfolio is read on the days something it held was quoted, sold since or not, and a benchmark is quoted on days of its own. It
stands at its last price, at the exchange rate of the day, on three kinds of days: the one the period starts from; every day an
asset held that day was quoted, however old that price is; and the first and the last day the value moved with nothing quoted in
hand, when they fall outside the days the two already share, the last one only at a price of seven days at most.

THE JUDGES. The portfolio's side of a comparison is the TWRR of the Dashboard for the same days. The benchmark's side is counted
here, from its quotes and the rates. A point of the trajectory is the comparison of the days its window covers.

THE BOOKS are those of ``test_risk_closing_move.py``: invented quotes, and a benchmark, YARD, quoted on weekdays unless said
otherwise.

Isolation: PURE. A private SQLite file per book under ``tmp_path``, no lane database, no server, no network; the market holiday
table is an empty one. Runs in ``./dev.py test services risk-trajectory``.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from datetime import date
from decimal import Decimal

import pytest

from backend.app.schemas.risk.outputs import RiskComparisonOutput
from backend.app.schemas.risk.results import RiskAnalyticResult
from backend.app.services.risk.benchmark_days import LastPrice, closes_on_edge_moves, closes_on_observed_days
from backend.test_scripts.test_services import test_risk_trajectory_service as service_books
from backend.test_scripts.test_services.test_portfolio_twrr_new_money import T, _buy, _deposit, _Row, _Stored
from backend.test_scripts.test_services.test_risk_closing_move import EVERY_WEEKDAY, RATE, SAME, SHARE, SHARE_HELD, YARD, add_rates, compared, dashboard, until, weekdays
from backend.test_scripts.test_services.test_risk_trajectory_service import HISTORICAL_KPI, PORTFOLIO, RATES, answered, ask_book, assert_is_today, compared_with
from backend.test_scripts.test_services.test_risk_yearly_returns import BORN, ONE_DAY, Case, Quotes, case, day, last_close, on, stored

no_market_holidays, own_books = service_books.no_market_holidays, service_books.own_books


# =============================================================================
# The rule alone
# =============================================================================


def march(number: int) -> date:
    return date(2022, 3, number)


def prices(fresh: Mapping[int, str], stale: Mapping[int, str] | None = None) -> dict[date, LastPrice]:
    """The last price of a benchmark on days of March 2022, by number."""
    return {march(number): LastPrice(Decimal(close), stale=old) for told, old in ((fresh, False), (stale or {}, True)) for number, close in told.items()}


def test_a_benchmark_has_a_value_on_every_day_something_held_was_quoted():
    """An old price too, and none before its first one, the 3rd. On a day it is quoted its own price wins; the days its own market
    alone was open stay, in order."""
    found = closes_on_observed_days(
        [march(number) for number in (2, 3, 4, 5, 6, 30)],
        observed={march(number) for number in (2, 3, 4, 5, 30)},
        closes={march(8): Decimal("12"), march(3): Decimal("10")},
        last_prices=prices({3: "99", 4: "10.1", 5: "10.2", 6: "10.3", 9: "12"}, stale={30: "12.5"}),
    )

    assert list(found.items()) == [(march(number), Decimal(close)) for number, close in ((3, "10"), (4, "10.1"), (5, "10.2"), (8, "12"), (30, "12.5"))]


@pytest.mark.parametrize(
    ("moved", "shared", "expected"),
    [
        pytest.param((5, 14), (7, 18), {5: "1"}, id="the-first-outside"),
        pytest.param((8, 20), (7, 18), {20: "3"}, id="the-last-outside"),
        pytest.param((5, 20), (7, 18), {5: "1", 20: "3"}, id="both-outside"),
        pytest.param((8, 14), (7, 18), {}, id="both-inside"),
        pytest.param((7, 18), (7, 18), {}, id="both-on-the-edges"),
        # One move alone is the first and the last
        pytest.param((20, 20), (7, 18), {20: "3"}, id="one-move-after"),
        pytest.param((5, 5), (7, 18), {5: "1"}, id="one-move-before"),
        pytest.param((8, 30), (7, 18), {}, id="a-stale-price-on-the-last"),
        pytest.param((6, 14), (7, 18), {6: "2"}, id="a-stale-price-on-the-first"),
        pytest.param((2, 14), (7, 18), {}, id="before-its-first-price"),
        pytest.param(None, (7, 18), {}, id="nothing-moved"),
        pytest.param((5, 20), None, {}, id="no-day-shared"),
    ],
)
def test_the_first_and_the_last_move_outside_the_shared_days(moved, shared, expected):
    last_prices = prices({5: "1", 20: "3"}, stale={6: "2", 30: "4"})
    edges = [None if pair is None else (march(pair[0]), march(pair[1])) for pair in (moved, shared)]

    assert closes_on_edge_moves(*edges, last_prices) == {march(number): Decimal(close) for number, close in expected.items()}


# =============================================================================
# The judge of the benchmark, and the books
# =============================================================================


def made(quotes: Quotes, first: str, last: str, *, dollars: bool = False) -> float:
    """What a benchmark made between two days, by hand: its last price on each, at the rate of the day."""
    before, after = (last_close(quotes, day(edge)) / (last_close(RATE, day(edge)) if dollars else 1) for edge in (first, last))
    return after / before - 1


def days_between(first: str, last: str) -> int:
    """The days after ``first``, up to ``last``."""
    return (day(last) - day(first)).days


def quoted_in(quotes: Quotes, first: str, last: str) -> list[date]:
    """The quote days after ``first``, up to ``last``."""
    return [when for when in quotes if day(first) < when <= day(last)]


#: Quoted every day, weekends included.
COIN = {when: round(100 + 9 * math.sin(when.toordinal() / 5) + when.toordinal() % 3, 2) for when in (day("2021-01-01") + offset * ONE_DAY for offset in range(1000))}
COIN_HELD = (_deposit(on(BORN), "5000"), _buy(on(BORN), "COIN", "40", "4100"))


def sold(asset: str, when: str, quotes: Quotes) -> _Row:
    """All 40 sold at the closing price of the day: the sale itself makes nothing."""
    return _Row(T.SELL, on(when), "-40", f"{40 * quotes[day(when)]:.2f}", asset)


def beside(yard: Quotes, *rows: _Row, dollars: bool = False, **quotes: Quotes) -> Case:
    return case(*rows, quotes={"COIN": COIN, "SHARE": SHARE, "YARD": yard, **quotes}, currencies={"YARD": "USD"} if dollars else None)


async def period_of(book: _Stored, first: str | date, last: str | date, *, window: bool = False) -> dict[str, RiskAnalyticResult]:
    """The KPIs and the comparison of a period; ``window``: with the trajectory whose last window covers it."""
    against = {"comparison_asset_id": book.assets["YARD"]}
    results = await ask_book(book, {"kpi": (HISTORICAL_KPI, RATES), "comparison": ("comparison", against)}, on(first), on(last))
    if window:
        length = {"window_days": on(last) - on(first) + 1}
        results |= await ask_book(book, {"track": (PORTFOLIO, against | RATES | length)}, on(last) - 7, on(last))
    return results


# =============================================================================
# An asset sold inside the period
# =============================================================================


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("sale", "first", "last"),
    [("2022-12-03", "2022-01-03", "2022-12-04"), ("2022-11-09", "2021-12-31", "2022-12-05"), ("2022-11-09", "2022-01-01", "2022-12-05")],
    ids=["sold-on-a-saturday-until-sunday", "from-a-friday", "from-a-saturday"],
)
async def test_the_weekends_of_an_asset_sold_since_are_compared(tmp_path, own_books, sale, first, last):
    """It was quoted on the days the benchmark was not: at both ends of the period, what it made there counts."""
    assert abs(COIN[day("2022-12-03")] / COIN[day("2022-12-02")] - 1) > 1e-3 < abs(COIN[day("2022-01-02")] / COIN[day("2021-12-31")] - 1), "premise: the weekends moved the value"
    async with stored(tmp_path, beside(EVERY_WEEKDAY, *COIN_HELD, sold("COIN", sale, COIN))) as book:
        twrr = await dashboard(book, first, last)
        output = await compared(book, first, last)

    assert (output.period_start, output.period_end, output.observations) == (day(first), day(last), days_between(first, last))
    assert output.primary_cumulative_return == pytest.approx(twrr, abs=SAME)
    assert output.comparison_cumulative_return == pytest.approx(made(EVERY_WEEKDAY, first, last), abs=1e-9)


@pytest.mark.asyncio
@pytest.mark.parametrize("first", ["2022-06-17", "2022-06-16"], ids=["on-a-quoted-friday", "on-the-thursday-before"])
async def test_a_benchmark_in_dollars_starts_at_the_rate_of_the_first_day(tmp_path, own_books, first):
    """Quoted on Fridays alone: a period that starts on a Thursday starts from the price of six days before, at Thursday's rate.
    What the rate did before the period is not in it."""
    last = "2023-01-06"
    assert abs(RATE[day("2022-06-16")] / RATE[day("2022-06-10")] - 1) > 1e-3 and day("2022-06-10") in YARD, "premise"
    async with stored(tmp_path, beside(YARD, *SHARE_HELD, dollars=True)) as book:
        await add_rates(book)
        twrr = await dashboard(book, first, last)
        results = await period_of(book, first, last, window=True)

    output = answered(results["comparison"]).output
    assert (output.period_start, output.period_end) == (day(first), day(last))
    assert output.comparison_cumulative_return == pytest.approx(made(YARD, first, last, dollars=True), abs=1e-9)
    assert output.primary_cumulative_return == pytest.approx(twrr, abs=SAME)
    assert_is_today(results["track"], results["kpi"], results["comparison"], on(last))


#: What a comparison says of the portfolio, whatever it holds at the end.
FIGURES = ("beta", "correlation", "tracking_error", "information_ratio", "active_return", "primary_cumulative_return", "comparison_cumulative_return")


def figures(output: RiskComparisonOutput) -> dict[str, float]:
    """Those figures, all of them numbers: two answers without any are the same and say nothing."""
    told = {name: getattr(output, name) for name in FIGURES}
    assert None not in told.values(), told
    return told


@pytest.mark.asyncio
@pytest.mark.parametrize("dollars", [False, True], ids=["in-euros", "in-dollars"])
@pytest.mark.parametrize("stopped", ["2023-06-30", "2022-08-31"], ids=["quoted-to-the-end", "quoted-no-more-since-august"])
async def test_a_sale_on_the_last_day_changes_nothing_before_it(tmp_path, own_books, stopped, dollars):
    """Sold at the closing price of the day, or kept: the same comparison. Beside a benchmark whose last price is three months old
    too: it goes on to the end of the period in both."""
    first, last = "2022-01-03", "2022-12-02"
    yard = until(EVERY_WEEKDAY, stopped)
    assert len(quoted_in(yard, first, last)) < days_between(first, last) - 90, "premise: the benchmark has fewer days than the portfolio"
    found = {}
    for name, rows in {"kept": COIN_HELD, "sold": (*COIN_HELD, sold("COIN", last, COIN))}.items():
        folder = tmp_path / name
        folder.mkdir()
        async with stored(folder, beside(yard, *rows, dollars=dollars)) as book:
            await add_rates(book)
            twrr = await dashboard(book, first, last)
            found[name] = await compared(book, first, last)
        assert found[name].primary_cumulative_return == pytest.approx(twrr, abs=SAME), name

    for name, output in found.items():
        assert (output.period_start, output.period_end, output.observations) == (day(first), day(last), days_between(first, last)), name
        assert output.comparison_cumulative_return == pytest.approx(made(yard, first, last, dollars=dollars), abs=1e-9), name
    assert figures(found["sold"]) == pytest.approx(figures(found["kept"]), abs=1e-9)


@pytest.mark.asyncio
async def test_a_benchmark_without_a_quote_inside_the_period_stands_still_in_it(tmp_path, own_books):
    """Last quoted a month before the period: beside an asset kept, or sold on the last day, the same days are compared, the
    benchmark made nothing on them, and beta and correlation are empty with their reason."""
    first, last = "2022-01-03", "2022-12-02"
    yard = until(EVERY_WEEKDAY, "2021-12-01")
    assert yard and not [when for when in yard if when >= day(first)], "premise: a price before the period, none inside"
    found = {}
    for name, rows in {"kept": COIN_HELD, "sold": (*COIN_HELD, sold("COIN", last, COIN))}.items():
        folder = tmp_path / name
        folder.mkdir()
        async with stored(folder, beside(yard, *rows)) as book:
            twrr = await dashboard(book, first, last)
            found[name] = answered((await period_of(book, first, last))["comparison"])

        output = found[name].output
        assert [point.date for point in output.series] == [day(first) + offset * ONE_DAY for offset in range(1, days_between(first, last) + 1)], name
        assert (output.period_start, output.period_end, output.observations) == (day(first), day(last), days_between(first, last)), name
        assert output.primary_cumulative_return == pytest.approx(twrr, abs=SAME), name
        assert {point.comparison_cumulative_return for point in output.series} | {output.comparison_cumulative_return} == {0.0}, name
        assert (output.beta, output.correlation) == (None, None), name
        assert {"comparison_beta_undefined", "comparison_correlation_undefined"} <= {warning.code for warning in found[name].warnings}, name

    kept, since = found["kept"].output, found["sold"].output
    told = ("tracking_error", "information_ratio", "active_return", "primary_cumulative_return")
    assert None not in [getattr(kept, name) for name in told]
    assert [getattr(since, name) for name in told] == pytest.approx([getattr(kept, name) for name in told], abs=1e-9)


@pytest.mark.asyncio
async def test_a_benchmark_first_quoted_inside_enters_at_its_first_price(tmp_path, own_books):
    """On Friday 4 March 2022, beside an asset quoted every day and sold in November: nothing before that Friday, and the weekend
    after it is there."""
    first, entered, last = "2022-01-03", "2022-03-04", "2022-12-04"
    yard = weekdays(entered, "2023-06-30")
    async with stored(tmp_path, beside(yard, *COIN_HELD, sold("COIN", "2022-11-09", COIN))) as book:
        twrr = await dashboard(book, entered, last)
        output, from_there = await compared(book, first, last), await compared(book, entered, last)

    assert (output.period_start, output.period_end, output.observations) == (day(entered), day(last), days_between(entered, last))
    assert output.primary_cumulative_return == pytest.approx(twrr, abs=SAME)
    assert output.comparison_cumulative_return == pytest.approx(made(yard, entered, last), abs=1e-9)
    assert figures(output) == pytest.approx(figures(from_there), abs=1e-9)


@pytest.mark.asyncio
async def test_a_point_does_not_depend_on_what_was_sold_after_it(tmp_path, own_books):
    """The share is quoted on Friday 4 November 2022 and the benchmark is not: its market was closed. The points up to the sale of
    the 25th are the same with the share sold or kept, and each is the period its window covers."""
    window, sale = 210, "2022-11-25"
    instants = ["2022-10-28", "2022-11-04", "2022-11-11", "2022-11-18", sale]
    yard = {when: close for when, close in YARD.items() if when != day("2022-11-04")}
    found = {}
    for name, rows in {"kept": SHARE_HELD, "sold": (*SHARE_HELD, sold("SHARE", sale, SHARE))}.items():
        folder = tmp_path / name
        folder.mkdir()
        async with stored(folder, beside(yard, *rows)) as book:
            asked = {"comparison_asset_id": book.assets["YARD"], "window_days": window}
            points = answered((await ask_book(book, {"track": (PORTFOLIO, asked | RATES)}, on(instants[0]), on("2022-12-30")))["track"]).output.portfolio.points
            found[name] = [points[day(instant)] for instant in instants]
            for instant, point in zip(instants, found[name], strict=True):
                results = await period_of(book, day(instant) - (window - 1) * ONE_DAY, instant)
                compared_with(point, results["kpi"], results["comparison"])
                assert figures(results["comparison"].output), instant

    for kept, since in zip(found["kept"], found["sold"], strict=True):
        assert since.model_dump() == pytest.approx(kept.model_dump(), abs=1e-9)


# =============================================================================
# Cash
# =============================================================================

#: A Friday and a Sunday: the first Saturday and the last Sunday of the period are days without any quote.
FRIDAY, SUNDAY = "2022-01-07", "2022-06-12"
IN_CASH = (_deposit(on(BORN), "5000"),)
FEE = _Row(T.FEE, on("2022-03-16"), amount="-20")  # a Wednesday


def interest(*days: str) -> tuple[_Row, ...]:
    return tuple(_Row(T.INTEREST, on(when), amount="50") for when in days)


#: The rows beside the money, and the days they add to the benchmark's own.
CASH = {
    "interest-on-the-first-saturday": (interest("2022-01-08"), ["2022-01-08"]),
    "interest-on-the-last-sunday": (interest(SUNDAY), [SUNDAY]),
    "interest-on-both": (interest("2022-01-08", SUNDAY), ["2022-01-08", SUNDAY]),
    "a-fee-on-the-last-saturday": ((_Row(T.FEE, on("2022-06-11"), amount="-30"),), ["2022-06-11"]),
    # Between two days of the benchmark a move waits for the next one
    "interest-on-a-weekend-in-the-middle": (interest("2022-03-19"), []),
    "a-fee-in-the-middle-alone": ((), []),
}


@pytest.mark.asyncio
@pytest.mark.parametrize("name", CASH)
async def test_what_cash_alone_made_at_the_ends_of_a_period_is_compared(tmp_path, own_books, name):
    """The days of the comparison are the benchmark's, and the first and the last move when they fall outside them. A first weekend
    on which nothing moved is left out: the comparison starts on its Sunday. The last point of the trajectory is the same."""
    rows, added = CASH[name]
    starts = FRIDAY if "2022-01-08" in added else "2022-01-09"
    async with stored(tmp_path, beside(EVERY_WEEKDAY, *IN_CASH, FEE, *rows)) as book:
        twrr = await dashboard(book, FRIDAY, SUNDAY)
        results = await period_of(book, FRIDAY, SUNDAY, window=True)

    output = answered(results["comparison"]).output
    days = sorted([*quoted_in(EVERY_WEEKDAY, FRIDAY, SUNDAY), *map(day, added)])
    assert [point.date for point in output.series] == days
    assert (output.period_start, output.period_end, output.observations) == (day(starts), days[-1], len(days))
    assert output.primary_cumulative_return == pytest.approx(twrr, abs=SAME)
    assert output.comparison_cumulative_return == pytest.approx(made(EVERY_WEEKDAY, FRIDAY, SUNDAY), abs=1e-9)
    assert_is_today(results["track"], results["kpi"], results["comparison"], on(SUNDAY))


@pytest.mark.asyncio
async def test_cash_that_stands_still_adds_no_day(tmp_path, own_books):
    async with stored(tmp_path, beside(EVERY_WEEKDAY, *IN_CASH)) as book:
        output = await compared(book, FRIDAY, SUNDAY)

    assert [point.date for point in output.series] == quoted_in(EVERY_WEEKDAY, FRIDAY, SUNDAY)
    assert (output.primary_cumulative_return, output.period_end) == (0.0, day("2022-06-10"))
    assert output.comparison_cumulative_return == pytest.approx(made(EVERY_WEEKDAY, FRIDAY, SUNDAY), abs=1e-9)


#: Interest every Saturday, and a fee every other Sunday: a weekend is at an end of some windows, and inside the others.
EVERY_WEEKEND = (
    *(_Row(T.INTEREST, on("2021-10-02") + 7 * week, amount=str(10 + week)) for week in range(40)),
    *(_Row(T.FEE, on("2021-10-10") + 14 * pair, amount=f"-{6 + 2 * pair}") for pair in range(20)),
)


@pytest.mark.asyncio
@pytest.mark.parametrize("window", [155, 156, 157], ids=["fridays-open-on-a-friday", "fridays-open-on-a-thursday", "sundays-open-on-a-friday"])
async def test_every_point_in_cash_is_the_period_its_window_covers(tmp_path, own_books, window):
    """The day of a move is the end of one window and inside another."""
    instants = ["2022-05-15", "2022-05-20", "2022-05-27", "2022-06-03", "2022-06-10", SUNDAY]
    async with stored(tmp_path, beside(EVERY_WEEKDAY, *IN_CASH, *EVERY_WEEKEND)) as book:
        asked = {"comparison_asset_id": book.assets["YARD"], "window_days": window}
        points = answered((await ask_book(book, {"track": (PORTFOLIO, asked | RATES)}, on(instants[0]), on(SUNDAY)))["track"]).output.portfolio.points
        assert list(points) == [day(instant) for instant in instants]
        for instant, point in zip(instants, points.values(), strict=True):
            opening = day(instant) - (window - 1) * ONE_DAY
            results = await period_of(book, opening, instant)
            compared_with(point, results["kpi"], results["comparison"])
            assert figures(results["comparison"].output), instant
            twrr = await dashboard(book, opening, instant)
            assert (point.window_return, results["comparison"].output.primary_cumulative_return) == (pytest.approx(twrr, abs=2 * SAME), pytest.approx(twrr, abs=SAME)), instant


# =============================================================================
# Cash at the ends, an asset in between
# =============================================================================

BOUGHT = "2022-03-15"  # a Tuesday
#: The day it is sold, None when it is kept.
HELD_FOR = {"for-one-day": "2022-03-16", "for-two-months": "2022-05-17", "to-the-end": None}
QUOTED = {"on-weekdays": weekdays("2021-01-01", "2023-06-30", base=100), "every-day": COIN}


@pytest.mark.asyncio
@pytest.mark.parametrize("quoted", QUOTED)
@pytest.mark.parametrize("held", HELD_FOR)
async def test_cash_at_both_ends_and_an_asset_in_between(tmp_path, own_books, held, quoted):
    """Interest on the first Saturday and on the last Sunday, before the purchase and after the sale, and a fee in the middle."""
    quotes, sale = QUOTED[quoted], HELD_FOR[held]
    rows = (*interest("2022-01-08"), _buy(on(BOUGHT), "ASSET", "40", f"{40 * quotes[day(BOUGHT)]:.2f}"), FEE, *((sold("ASSET", sale, quotes),) if sale else ()), *interest(SUNDAY))
    async with stored(tmp_path, beside(EVERY_WEEKDAY, *IN_CASH, *rows, ASSET=quotes)) as book:
        twrr = await dashboard(book, FRIDAY, SUNDAY)
        results = await period_of(book, FRIDAY, SUNDAY, window=True)

    output = answered(results["comparison"]).output
    assert (output.period_start, output.period_end) == (day(FRIDAY), day(SUNDAY))
    assert output.primary_cumulative_return == pytest.approx(twrr, abs=SAME)
    assert output.comparison_cumulative_return == pytest.approx(made(EVERY_WEEKDAY, FRIDAY, SUNDAY), abs=1e-9)
    assert_is_today(results["track"], results["kpi"], results["comparison"], on(SUNDAY))
