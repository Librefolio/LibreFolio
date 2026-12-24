"""The day that closes a period: what moved a portfolio's value after the last day something it held was quoted.

A return is read between two observation days, the days something held is quoted. After the last one of a period the value can
still move: a sale away from the last close, interest or a fee on the cash, an exchange rate. The day it LAST moved, up to the
period's end, is then an observation too. One day at most, at the end only, and none when nothing moved.

THE JUDGE is the Dashboard: the TWRR ``PortfolioService.get_report`` gives for the same days. The return of a period, the bar of
its year and the portfolio's side of a comparison must be that number. Where the Dashboard has no word (the pair of a benchmark,
a total loss) the figure is counted here, from the rows and the closes of the book.

THE BOOKS are those of ``test_risk_yearly_returns.py``: invented quotes, one every Friday unless said otherwise.

Isolation: PURE. A private SQLite file per book under ``tmp_path``, no lane database, no server, no network; the market holiday
table is an empty one. Runs in ``./dev.py test services risk-trajectory``.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

import pytest

from backend.app.db.models import FxRate, PriceHistory
from backend.app.schemas.common import OpenDateRangeModel
from backend.app.schemas.portfolio.report import PortfolioReportQuery
from backend.app.schemas.risk.outputs import RiskComparisonOutput
from backend.app.services.portfolio.portfolio_service import PortfolioService
from backend.app.services.risk.base import RiskExecutionContext
from backend.app.services.risk.level_chain import closing_move
from backend.test_scripts.test_services import test_portfolio_twrr_new_money as books
from backend.test_scripts.test_services import test_risk_trajectory_service as service_books
from backend.test_scripts.test_services.test_portfolio_twrr_new_money import T, _buy, _deposit, _Row, _Stored
from backend.test_scripts.test_services.test_risk_trajectory_service import HISTORICAL_KPI, PORTFOLIO, RATES, answered, ask_book, assert_is_today, compared_with
from backend.test_scripts.test_services.test_risk_yearly_returns import BORN, ONE_DAY, Case, Quotes, case, day, last_close, on, stored, weekly, years

no_market_holidays, own_books = service_books.no_market_holidays, service_books.own_books
contexts = books.contexts

#: Two published figures of six decimals.
SAME = 1e-6
NEW_YEAR, YEAR_END = "2021-12-31", "2022-12-31"


# =============================================================================
# The rule alone
# =============================================================================

LEVELS = {1: "1", 5: "1.1", 9: "1.2", 12: "1.3"}


def closes(levels: Mapping[int, str], *, after: int, told: str, through: int) -> int | None:
    """``closing_move`` on days of March 2022, by number."""
    found = closing_move([date(2022, 3, number) for number in levels], [Decimal(level) for level in levels.values()], after=date(2022, 3, after), told=Decimal(told), through=date(2022, 3, through))
    return None if found is None else found.day


@pytest.mark.parametrize(
    ("levels", "asked", "expected"),
    [
        pytest.param(LEVELS, {"after": 12, "told": "1.3", "through": 31}, None, id="nothing-moved-after"),
        pytest.param(LEVELS, {"after": 7, "told": "1.1", "through": 31}, 12, id="moved-twice-then-stood-still"),
        pytest.param(LEVELS, {"after": 7, "told": "1.1", "through": 12}, 12, id="moved-on-the-last-day"),
        # The level comes back to what the returns already say: they compound to the period's return without another day.
        pytest.param({1: "1", 5: "1.1", 9: "1.2", 12: "1.1"}, {"after": 7, "told": "1.1", "through": 31}, None, id="moved-out-and-back"),
        pytest.param({1: "1", 5: "1.1", 9: "1.1000000000000000000000000001"}, {"after": 7, "told": "1.1", "through": 31}, None, id="rounding-noise-alone"),
        pytest.param({5: "1.1", 9: "1.2", 12: "1.2000000000000000000000000001"}, {"after": 7, "told": "1.1", "through": 31}, 9, id="rounding-noise-after-the-move"),
        # No observation: the baseline, day 5, moved on its own day, and its returns have told nothing yet.
        pytest.param({5: "1.1"}, {"after": 5, "told": "1", "through": 31}, 6, id="the-baseline-s-own-day-moved"),
        pytest.param(LEVELS, {"after": 9, "told": "1.1", "through": 9}, None, id="no-day-left"),
        pytest.param(LEVELS, {"after": 7, "told": "1.1", "through": 11}, 9, id="a-move-past-the-end"),
        pytest.param(LEVELS, {"after": 9, "told": "1.2", "through": 11}, None, id="only-a-move-past-the-end"),
        pytest.param({}, {"after": 7, "told": "1", "through": 31}, None, id="no-level"),
        pytest.param({12: "1.3"}, {"after": 7, "told": "1", "through": 11}, None, id="no-level-yet"),
    ],
)
def test_the_day_that_closes_a_chain_of_returns(levels, asked, expected):
    assert closes(levels, **asked) == expected


# =============================================================================
# Books, and what a period of them measures
# =============================================================================


def weekdays(first: str, last: str, *, base: float = 30.0) -> Quotes:
    """A close every weekday, never the one before it."""
    days = [day(first) + timedelta(days=offset) for offset in range((day(last) - day(first)).days + 1)]
    return {when: round(base * (1 + 0.1 * math.sin(when.toordinal() / 9)) + when.toordinal() % 7 / 10, 2) for when in days if when.weekday() < 5}


#: Dollars for one euro, every weekday, never the rate of the day before.
RATE = {when: round(1.05 + 0.03 * math.sin(when.toordinal() / 9), 4) for when in weekdays("2021-01-01", "2023-06-30")}

BOND = weekly("2020-01-03", "2022-11-04", base=95)  # quoted no more after Friday 4 November 2022
SHARE = weekly("2020-01-03", base=95)  # the same closes, and all the later ones
OTHER = weekly("2020-01-03", base=80, pace=0.35)
YARD = weekly("2020-01-03", base=30)
SALE_DAY = "2022-11-09"  # a Wednesday
AT_THE_LAST_CLOSE = f"{40 * BOND[day('2022-11-04')]:.2f}"

HELD = (_deposit(on(BORN), "5000"), _buy(on(BORN), "BOND", "40", "4100"))
SHARE_HELD = (_deposit(on(BORN), "5000"), _buy(on(BORN), "SHARE", "40", "4100"))
OTHER_HELD = (_deposit(on(BORN), "3000"), _buy(on(BORN), "OTHER", "20", "2000", name="other"))
DOLLARS_HELD = (_deposit(on(BORN), "5000", currency="USD"), _buy(on(BORN), "BOND", "40", "4100", currency="USD"))
SOLD = _Row(T.SELL, on(SALE_DAY), "-40", "4321", "BOND")
SOLD_AT_THE_LAST_CLOSE = _Row(T.SELL, on(SALE_DAY), "-40", AT_THE_LAST_CLOSE, "BOND")


@dataclass(frozen=True)
class Tail:
    """A book, the end of the period from 31 December 2021, and the day that closes it: None when there is none to add."""

    rows: tuple[_Row, ...]
    closes_on: str | None
    last: str = YEAR_END
    bond: Quotes | None = None
    dollars: bool = False

    @property
    def book_case(self) -> Case:
        quotes = {"BOND": BOND if self.bond is None else self.bond, "SHARE": SHARE, "OTHER": OTHER, "YARD": YARD, "LOAN": {}}
        return case(*self.rows, quotes=quotes, currencies={"BOND": "USD"} if self.dollars else None)


#: In dollars, quoted every weekday but the last one of the period, Friday 2 December 2022: the rate of that day moved.
DOLLARS_TO_THURSDAY = weekdays("2021-01-01", "2022-12-01", base=95)

MOVED = {
    "sold-away-from-the-last-close": Tail((*HELD, SOLD), SALE_DAY),
    "interest-on-the-cash": Tail((*HELD, SOLD_AT_THE_LAST_CLOSE, _Row(T.INTEREST, on("2022-12-05"), amount="60")), "2022-12-05"),
    "a-fee-on-the-cash": Tail((*HELD, SOLD_AT_THE_LAST_CLOSE, _Row(T.FEE, on("2022-12-05"), amount="-60")), "2022-12-05"),
    # Two moves share the last day
    "a-sale-and-then-interest": Tail((*HELD, SOLD, _Row(T.INTEREST, on("2022-12-05"), amount="60")), "2022-12-05"),
    # Nobody quotes the loan: it is worth the last price paid for it, and 5 more are bought dearer on the last day.
    "a-dearer-purchase-on-the-last-day": Tail((*SHARE_HELD, *OTHER_HELD, _deposit(on(BORN), "4000"), _buy(on(BORN), "LOAN", "40", "4000", name="loan"), _buy(on(YEAR_END), "LOAN", "5", "600", name="more")), YEAR_END),
    "interest-on-a-saturday": Tail((*SHARE_HELD, _Row(T.INTEREST, on("2022-12-03"), amount="60")), "2022-12-03", last="2022-12-04"),
    # The last weekday of the year has the last rate.
    "dollars-kept-after-the-sale": Tail((*DOLLARS_HELD, _Row(T.SELL, on(SALE_DAY), "-40", "4321", "BOND", currency="USD")), "2022-12-30", dollars=True),
    "a-rate-that-moved-on-a-day-without-its-price": Tail(DOLLARS_HELD, "2022-12-02", last="2022-12-02", bond=DOLLARS_TO_THURSDAY, dollars=True),
}
STOOD_STILL = {
    "held-over-the-weekend": Tail(SHARE_HELD, None, last="2022-12-04"),
    "sold-at-the-last-close": Tail((*HELD, SOLD_AT_THE_LAST_CLOSE), None),
    "a-deposit-on-the-saturday": Tail((*SHARE_HELD, _deposit(on("2022-12-03"), "700")), None, last="2022-12-04"),
    "a-deposit-of-dollars-on-the-saturday": Tail((*SHARE_HELD, _deposit(on("2022-12-03"), "700", currency="USD")), None, last="2022-12-04"),
    "dollars-over-the-weekend": Tail(DOLLARS_HELD, None, last="2022-12-04", bond=weekdays("2021-01-01", "2023-06-30", base=95), dollars=True),
}


async def add_rates(book: _Stored) -> None:
    book.db.add_all(FxRate(date=when, base="EUR", quote="USD", rate=Decimal(str(rate)), source="TEST") for when, rate in RATE.items())
    await book.db.commit()


async def dashboard(book: _Stored, first: str | date, last: str | date) -> float | None:
    """The TWRR of the Dashboard's card over the same days."""
    start, end = (date.fromisoformat(edge) if isinstance(edge, str) else edge for edge in (first, last))
    query = PortfolioReportQuery(date_range=OpenDateRangeModel(start=start, end=end), target_currency="EUR", include_summary=True, include_history=True)
    twrr = (await PortfolioService(book.db).get_report(book.user_id, query)).summary.twrr_percent
    return None if twrr is None else float(twrr)


def closing_day(context: RiskExecutionContext) -> date | None:
    """The day the value last moved after the last observation, None when an observation closes the period."""
    last = context.primary_return_dates[-1]
    return None if last in context.primary_observed_days else last


def grown(context: RiskExecutionContext) -> float:
    return math.prod(1 + value for value in context.primary_returns) - 1


async def period(book: _Stored, contexts: list[RiskExecutionContext], first: str, last: str) -> RiskExecutionContext:
    """The series every historical measure of the period reads."""
    contexts.clear()
    await ask_book(book, {HISTORICAL_KPI: (HISTORICAL_KPI, {})}, on(first), on(last))
    (context,) = contexts
    return context


async def compared(book: _Stored, first: str, last: str, benchmark: str = "YARD") -> RiskComparisonOutput:
    asked = {"comparison": ("comparison", {"comparison_asset_id": book.assets[benchmark]})}
    return answered((await ask_book(book, asked, on(first), on(last)))["comparison"]).output


# =============================================================================
# A period tells all that moved its value
# =============================================================================


@pytest.mark.asyncio
@pytest.mark.parametrize("name", MOVED)
async def test_the_risk_of_a_period_compounds_to_the_twrr_of_the_dashboard(tmp_path, own_books, contexts, name):
    """The series of the period, the comparison beside it and the bar of the year: one number, the Dashboard's."""
    asked = MOVED[name]
    async with stored(tmp_path, asked.book_case) as book:
        await add_rates(book)
        twrr = await dashboard(book, NEW_YEAR, asked.last)
        context = await period(book, contexts, NEW_YEAR, asked.last)
        against = await compared(book, NEW_YEAR, asked.last)
        (bar,) = [bar for bar in (await years(book, last=day(asked.last))).output.portfolio_years if bar.year == 2022]

    *before, _last = context.primary_returns
    assert abs(math.prod(1 + value for value in before) - 1 - twrr) > 1e-3, "premise: what moved after the last quote is worth telling"
    assert (closing_day(context), context.primary_return_dates[-1]) == (day(asked.closes_on), day(asked.closes_on))
    assert context.coverage == 1.0
    assert grown(context) == pytest.approx(twrr, abs=SAME)
    assert (against.primary_cumulative_return, against.period_end) == (pytest.approx(twrr, abs=SAME), day(asked.closes_on))
    assert bar.period_return == pytest.approx(twrr, abs=SAME)
    assert bar.period_return == pytest.approx(grown(context), abs=1e-9)


@pytest.mark.asyncio
@pytest.mark.parametrize("name", STOOD_STILL)
async def test_a_value_that_stands_still_after_the_last_quote_adds_no_day(tmp_path, own_books, contexts, name):
    """A period that ends on a Sunday, or in cash: it stops at the last quote. New money is no return, in euros or in dollars."""
    asked = STOOD_STILL[name]
    quoted = asked.book_case.quotes["BOND" if any(row.asset == "BOND" for row in asked.rows) else "SHARE"]
    async with stored(tmp_path, asked.book_case) as book:
        await add_rates(book)
        twrr = await dashboard(book, NEW_YEAR, asked.last)
        context = await period(book, contexts, NEW_YEAR, asked.last)

    assert closing_day(context) is None
    assert context.primary_return_dates == tuple(when for when in quoted if day(NEW_YEAR) < when <= day(asked.last))
    assert grown(context) == pytest.approx(twrr, abs=SAME)


@pytest.mark.asyncio
async def test_the_day_is_an_ordinary_observation_once_its_price_arrives(tmp_path, own_books, contexts):
    """In dollars, on Friday 2 December 2022. Without its price the day tells the rate alone; with it, the price too."""
    asked = MOVED["a-rate-that-moved-on-a-day-without-its-price"]
    thursday, friday = day("2022-12-01"), day("2022-12-02")
    async with stored(tmp_path, asked.book_case) as book:
        await add_rates(book)
        without = await period(book, contexts, NEW_YEAR, asked.last)
        book.db.add(PriceHistory(asset_id=book.assets["BOND"], date=friday, close=Decimal("120"), currency="USD", source_plugin_key="test"))
        await book.db.commit()
        service_books.empty_the_caches()
        twrr = await dashboard(book, NEW_YEAR, asked.last)
        context = await period(book, contexts, NEW_YEAR, asked.last)

    by_rate = RATE[thursday] / RATE[friday]
    by_price = (40 * 120 + 900) / (40 * DOLLARS_TO_THURSDAY[thursday] + 900)
    assert without.primary_returns[-1] == pytest.approx(by_rate - 1, abs=1e-9)
    assert (closing_day(context), context.primary_return_dates) == (None, without.primary_return_dates)
    assert context.primary_returns[-1] == pytest.approx(by_rate * by_price - 1, abs=1e-9)
    assert grown(context) == pytest.approx(twrr, abs=SAME)


@pytest.mark.asyncio
@pytest.mark.parametrize(("moved", "ends"), [("2022-12-05", YEAR_END), ("2022-12-23", YEAR_END), ("2022-12-24", YEAR_END), ("2022-12-25", "2022-12-25"), ("2022-12-28", "2022-12-28")])
async def test_where_the_bar_of_a_year_ends_after_its_last_move(tmp_path, own_books, contexts, moved, ends):
    """In cash, and interest in December: the bar ends on the day of the move, or with the year when a week and more stood still
    after it. It is whole either way, since it ends after 24 December, and it is the return of the period."""
    rows = (*HELD, SOLD_AT_THE_LAST_CLOSE, _Row(T.INTEREST, on(moved), amount="60"))
    async with stored(tmp_path, Tail(rows, None).book_case) as book:
        twrr = await dashboard(book, NEW_YEAR, YEAR_END)
        context = await period(book, contexts, NEW_YEAR, YEAR_END)
        (bar,) = [bar for bar in (await years(book, last=day(YEAR_END))).output.portfolio_years if bar.year == 2022]

    assert closing_day(context) == day(moved)
    assert (bar.start_date, bar.end_date, bar.complete) == (day(NEW_YEAR), day(ends), True)
    assert bar.period_return == pytest.approx(grown(context), abs=1e-9)
    assert bar.period_return == pytest.approx(twrr, abs=SAME)


def born_on(friday: str, cost: str, *more: _Row) -> Case:
    """40 units bought on their first quote, a Friday, and quoted again a week later."""
    return case(_deposit(on(friday), "5000"), _buy(on(friday), "NEW", "40", cost), *more, quotes={"NEW": weekly(friday, base=95)})


def loan_on(when: str) -> Case:
    """Two purchases on the first day, the second dearer: all of it is worth the last price paid."""
    return case(_deposit(on(when), "5000"), _buy(on(when), "LOAN", "40", "4000", name="loan"), _buy(on(when), "LOAN", "5", "600", name="more"), quotes={"LOAN": {}})


IN_CASH = (*HELD, SOLD_AT_THE_LAST_CLOSE)
#: The book, the end of its period, and the last bar: its year, where it runs from and to.
EDGES = {
    # The first day is an observation, so its return runs from the eve
    "born-on-a-friday-until-sunday": (born_on("2022-06-10", "3800"), "2022-06-12", (2022, "2022-06-09", "2022-06-10")),
    "born-on-a-friday-away-from-the-close": (born_on("2022-06-10", "4000"), "2022-06-12", (2022, "2022-06-09", "2022-06-10")),
    "born-on-a-friday-interest-on-saturday": (born_on("2022-06-10", "3800", _Row(T.INTEREST, on("2022-06-11"), amount="60")), "2022-06-12", (2022, "2022-06-09", "2022-06-11")),
    "born-on-the-last-day-of-a-year": (born_on(NEW_YEAR, "4000"), "2022-01-02", (2021, "2021-12-30", NEW_YEAR)),
    # Nobody quotes the loan: its first day made something, and is no observation. The bar runs from it, to the day after
    "born-with-a-loan-worth-more-at-once": (loan_on("2022-06-10"), "2022-06-12", (2022, "2022-06-10", "2022-06-11")),
    "born-with-a-loan-on-the-last-day-of-a-year": (loan_on(NEW_YEAR), "2022-01-02", (2022, NEW_YEAR, "2022-01-01")),
    # A new year of a few days without a move has no bar yet; it has one with a move, or after a week that stood still
    "still-since-the-last-quote-of-the-year": (Tail(SHARE_HELD, None).book_case, "2022-01-03", (2021, "2021-06-17", NEW_YEAR)),
    "still-in-cash-since-the-31st": (Tail((*IN_CASH, _Row(T.INTEREST, on(YEAR_END), amount="60")), None).book_case, "2023-01-02", (2022, NEW_YEAR, YEAR_END)),
    "still-in-cash-for-a-week": (Tail((*IN_CASH, _Row(T.INTEREST, on(YEAR_END), amount="60")), None).book_case, "2023-01-08", (2023, YEAR_END, "2023-01-08")),
    "interest-on-new-year-s-day": (Tail((*IN_CASH, _Row(T.INTEREST, on("2023-01-01"), amount="60")), None).book_case, "2023-01-02", (2023, YEAR_END, "2023-01-01")),
}


@pytest.mark.asyncio
@pytest.mark.parametrize("name", EDGES)
async def test_the_last_bar_when_the_period_ends_soon_after_a_birth_or_a_new_year(tmp_path, own_books, name):
    """The day that closes a bar is never the day it runs from, nor one of another year, and no return is lost with a bar that is
    not there: compounded, the bars are the return of the Dashboard."""
    book_case, last, (year, start, end) = EDGES[name]
    async with stored(tmp_path, book_case) as book:
        twrr = await dashboard(book, "2020-12-31", last)
        bars = (await years(book, last=day(last))).output.portfolio_years

    assert (bars[-1].year, bars[-1].start_date, bars[-1].end_date) == (year, day(start), day(end))
    assert bars[-1].complete is (name == "still-in-cash-since-the-31st")
    assert math.prod(1 + bar.period_return for bar in bars) - 1 == pytest.approx(twrr, abs=SAME)


BESIDE_THE_SALE = Tail((*HELD, *OTHER_HELD, SOLD), SALE_DAY)


@pytest.mark.asyncio
async def test_a_move_between_two_periods_is_told_by_the_first_alone(tmp_path, own_books, contexts):
    """Sold on Wednesday the 9th, the periods cut on Thursday, the other asset quoted again on Friday."""
    cut, end = "2022-11-10", "2022-12-30"
    book_case = BESIDE_THE_SALE.book_case
    async with stored(tmp_path, book_case) as book:
        spans = {"before": (NEW_YEAR, cut), "after": (cut, end), "whole": (NEW_YEAR, end)}
        found = {name: (await period(book, contexts, *span), await dashboard(book, *span)) for name, span in spans.items()}

    for name, (context, twrr) in found.items():
        assert grown(context) == pytest.approx(twrr, abs=SAME), name
    before, after, whole = (found[name][0] for name in spans)
    assert (closing_day(before), closing_day(after), closing_day(whole)) == (day(SALE_DAY), None, None)
    assert (after.primary_baseline_date, after.primary_return_dates[0]) == (day(cut), day("2022-11-11"))
    # Counted from the rows: the sale is in the first, and the second starts from the money it left
    assert grown(before) == pytest.approx(book_case.worth(day(cut)) / book_case.worth(day(NEW_YEAR)) - 1, abs=1e-9)
    assert grown(after) == pytest.approx(book_case.worth(day(end)) / book_case.worth(day(cut)) - 1, abs=1e-9)
    assert (1 + grown(before)) * (1 + grown(after)) == pytest.approx(1 + grown(whole), abs=1e-9)


STARTS = {
    "the-day-after-the-sale": (BESIDE_THE_SALE.rows, "2022-11-10"),
    "on-the-day-of-the-sale": (BESIDE_THE_SALE.rows, SALE_DAY),
    "in-cash-until-a-purchase-in-december": ((*HELD, SOLD, _buy(on("2022-12-01"), "OTHER", "20", "2000", name="other")), "2022-11-15"),
}


@pytest.mark.asyncio
@pytest.mark.parametrize("name", STARTS)
async def test_a_period_that_starts_between_a_move_and_the_next_quote(tmp_path, own_books, contexts, name):
    rows, first = STARTS[name]
    async with stored(tmp_path, Tail(rows, None).book_case) as book:
        twrr = await dashboard(book, first, "2022-12-30")
        context = await period(book, contexts, first, "2022-12-30")

    assert abs(twrr) > 1e-3, "premise"
    assert grown(context) == pytest.approx(twrr, abs=SAME)


@pytest.mark.asyncio
async def test_one_cent_of_interest_moves_the_day_that_closes_the_period(tmp_path, own_books, contexts):
    """KNOWN LIMIT, pinned. Sold on 1 March 2022, and the cash earns one cent on 15 December: the last move is the cent, so the
    same returns are spread over nine more months, and the volatility falls. The return stays the Dashboard's."""
    first, sold, cent = "2021-07-02", "2022-03-01", "2022-12-15"
    quotes = {when: close for when, close in BOND.items() if when <= day("2022-02-25")}
    rows = (*HELD, _Row(T.SELL, on(sold), "-40", "4321", "BOND"))
    found = {}
    for name, extra in (("without", ()), ("with", (_Row(T.INTEREST, on(cent), amount="0.01"),))):
        folder = tmp_path / name
        folder.mkdir()
        async with stored(folder, Tail((*rows, *extra), None, bond=quotes).book_case) as book:
            context = await period(book, contexts, first, YEAR_END)
            kpi = answered((await ask_book(book, {HISTORICAL_KPI: (HISTORICAL_KPI, {})}, on(first), on(YEAR_END)))[HISTORICAL_KPI]).output
            found[name] = (context, kpi.volatility)
            assert grown(context) == pytest.approx(await dashboard(book, first, YEAR_END), abs=SAME), name

    (march, volatility), (december, lower) = found["without"], found["with"]
    assert (closing_day(march), closing_day(december)) == (day(sold), day(cent))
    assert december.primary_return_dates[:-1] == march.primary_return_dates[:-1]
    # As many returns, over more days
    spread = (day(sold) - day(first)).days / (day(cent) - day(first)).days
    assert lower / volatility == pytest.approx(math.sqrt(spread), rel=1e-3)


# =============================================================================
# The benchmark on that day
# =============================================================================

SALE = MOVED["sold-away-from-the-last-close"]


def against_the_yard(yard: Quotes, *, dollars: bool = False) -> Case:
    """The sale of 9 November beside a benchmark with quotes of its own."""
    book_case = SALE.book_case
    return Case(book_case.rows, {**book_case.quotes, "YARD": yard}, {"YARD": "USD"} if dollars else {})


def until(quotes: Quotes, last: str) -> Quotes:
    return {when: close for when, close in quotes.items() if when <= day(last)}


def last_pair(output: RiskComparisonOutput) -> float:
    """What the benchmark made between the last two days the two sides share."""
    before, end = output.series[-2:]
    return (1 + end.comparison_cumulative_return) / (1 + before.comparison_cumulative_return) - 1


EVERY_WEEKDAY = weekdays("2020-01-03", "2023-06-30")


@pytest.mark.asyncio
@pytest.mark.parametrize("dollars", [False, True], ids=["in-euros", "in-dollars"])
@pytest.mark.parametrize(("stopped", "reached"), [("2022-11-02", SALE_DAY), ("2022-11-01", "2022-11-04")], ids=["seven-days-before", "eight-days-before"])
async def test_a_benchmark_is_worth_its_last_price_for_seven_days(tmp_path, own_books, stopped, reached, dollars):
    """On the day of the sale nothing held is quoted. Eight days after the benchmark's last price it is not stretched to it: the
    comparison ends on the last day the bond was quoted, Friday 4 November. A rate of the day makes no old price a fresh one."""
    yard = until(EVERY_WEEKDAY, stopped)
    assert (day(SALE_DAY) - max(yard)).days in (7, 8), "premise"
    book_case = against_the_yard(yard, dollars=dollars)
    async with stored(tmp_path, book_case) as book:
        await add_rates(book)
        twrr = await dashboard(book, NEW_YEAR, YEAR_END)
        output = await compared(book, NEW_YEAR, YEAR_END)

    def yard_worth(when: str) -> float:
        return last_close(yard, day(when)) / (RATE[day(when)] if dollars else 1)

    assert output.period_end == day(reached)
    assert output.primary_cumulative_return == pytest.approx(book_case.worth(day(reached)) / book_case.worth(day(NEW_YEAR)) - 1, abs=1e-9)
    assert output.comparison_cumulative_return == pytest.approx(yard_worth(reached) / yard_worth(NEW_YEAR) - 1, abs=1e-9)
    assert (output.primary_cumulative_return == pytest.approx(twrr, abs=SAME)) == (reached == SALE_DAY)


@pytest.mark.asyncio
async def test_a_benchmark_in_dollars_is_worth_its_last_price_at_the_rate_of_the_day(tmp_path, own_books):
    """Quoted on Friday the 4th, unquoted on Wednesday the 9th: the same price, another rate."""
    friday, wednesday = day("2022-11-04"), day(SALE_DAY)
    by_rate = RATE[friday] / RATE[wednesday] - 1
    assert abs(by_rate) > 1e-3 and wednesday not in YARD, "premise"
    async with stored(tmp_path, against_the_yard(YARD, dollars=True)) as book:
        await add_rates(book)
        twrr = await dashboard(book, NEW_YEAR, YEAR_END)
        output = await compared(book, NEW_YEAR, YEAR_END)

    assert [point.date for point in output.series[-2:]] == [friday, wednesday]
    assert last_pair(output) == pytest.approx(by_rate, abs=1e-9)
    assert output.primary_cumulative_return == pytest.approx(twrr, abs=SAME)


@pytest.mark.asyncio
@pytest.mark.parametrize("rows", [(*HELD, SOLD), BESIDE_THE_SALE.rows], ids=["everything-sold", "another-asset-held"])
async def test_a_portfolio_quoted_after_the_benchmark_s_last_price_and_moved_later(tmp_path, own_books, rows):
    """The benchmark, in dollars, is last quoted on Thursday 3 November 2022; what the portfolio holds on Friday the 4th; the sale is
    on Wednesday the 9th. The period ends the day after, before anything else is quoted. The benchmark makes what its last price at
    the rate of the 9th says against its first, and the trajectory's point on the last day gives the figures of the comparison."""
    first, last = "2022-04-15", "2022-11-10"  # a Friday, and a Thursday
    yard = until(EVERY_WEEKDAY, "2022-11-03")
    assert day("2022-11-04") in BOND and day("2022-11-04") in OTHER, "premise"
    assert len({RATE[day(when)] for when in ("2022-11-03", "2022-11-04", SALE_DAY)}) == 3, "premise: the rate moves every day"
    async with stored(tmp_path, Case(rows, {"BOND": BOND, "OTHER": OTHER, "YARD": yard}, {"YARD": "USD"})) as book:
        await add_rates(book)
        twrr = await dashboard(book, first, last)
        against = {"comparison_asset_id": book.assets["YARD"]}
        results = await ask_book(book, {"kpi": (HISTORICAL_KPI, RATES), "comparison": ("comparison", against)}, on(first), on(last))
        window = {"window_days": (day(last) - day(first)).days + 1}
        track = (await ask_book(book, {"track": (PORTFOLIO, against | RATES | window)}, on("2022-11-07"), on(last)))["track"]

    output = answered(results["comparison"]).output
    assert (output.period_start, output.period_end) == (day(first), day(SALE_DAY))
    assert output.primary_cumulative_return == pytest.approx(twrr, abs=SAME)
    made = (yard[day("2022-11-03")] / RATE[day(SALE_DAY)]) / (yard[day(first)] / RATE[day(first)]) - 1
    assert output.comparison_cumulative_return == pytest.approx(made, abs=1e-9)
    assert_is_today(track, results["kpi"], results["comparison"], on(last))


@pytest.mark.asyncio
@pytest.mark.parametrize(("quoted", "made"), [({}, 0.0), ({day(SALE_DAY): 41.0}, 41.0 / YARD[day("2022-11-04")] - 1)], ids=["unquoted-that-day", "quoted-that-day"])
async def test_a_benchmark_quoted_on_the_day_has_its_own_price(tmp_path, own_books, quoted, made):
    async with stored(tmp_path, against_the_yard(dict(sorted((YARD | quoted).items())))) as book:
        twrr = await dashboard(book, NEW_YEAR, YEAR_END)
        output = await compared(book, NEW_YEAR, YEAR_END)

    assert output.period_end == day(SALE_DAY)
    assert last_pair(output) == pytest.approx(made, abs=1e-9)
    assert output.primary_cumulative_return == pytest.approx(twrr, abs=SAME)


@pytest.mark.asyncio
async def test_a_portfolio_quoted_every_day_is_compared_to_the_sunday_its_period_ends_on(tmp_path, own_books, contexts):
    """Something held is quoted on the Sunday, an ordinary observation, and the benchmark on weekdays alone."""
    days = [day("2021-01-01") + timedelta(days=offset) for offset in range(1000)]
    coin = {when: round(100 + 9 * math.sin(when.toordinal() / 5) + when.toordinal() % 3, 2) for when in days}
    sunday = "2022-12-04"
    asked = Case(SHARE_HELD, {"SHARE": coin, "YARD": EVERY_WEEKDAY}, {})
    assert abs(coin[day(sunday)] / coin[day("2022-12-02")] - 1) > 1e-3, "premise: the weekend moved the value"
    async with stored(tmp_path, asked) as book:
        twrr = await dashboard(book, NEW_YEAR, sunday)
        output = await compared(book, NEW_YEAR, sunday)
        context = await period(book, contexts, NEW_YEAR, sunday)

    assert closing_day(context) is None
    assert output.period_end == day(sunday)
    assert output.primary_cumulative_return == pytest.approx(twrr, abs=SAME)
    assert output.comparison_cumulative_return == pytest.approx(last_close(EVERY_WEEKDAY, day(sunday)) / EVERY_WEEKDAY[day(NEW_YEAR)] - 1, abs=1e-9)


# =============================================================================
# A broker emptied after its last quote
# =============================================================================

#: 40 bought for 4 100 of 5 000 on 3 January 2020; on 9 November 2022 all sold, and all the money taken out.
EMPTIED = (_deposit(on("2020-01-03"), "5000"), _buy(on("2020-01-03"), "BOND", "40", "4100"), SOLD, _Row(T.WITHDRAWAL, on(SALE_DAY), amount="-5221"))
REFUNDED = (*EMPTIED, _deposit(on("2023-02-01"), "1000"))
EMPTIED_ROWS = {
    "never-refunded": (EMPTIED, YEAR_END),
    "refunded-after-the-period": (REFUNDED, YEAR_END),
    "refunded-inside-the-period": (REFUNDED, "2023-06-30"),
    "a-period-that-ends-on-that-day": (EMPTIED, SALE_DAY),
}


@pytest.mark.asyncio
@pytest.mark.parametrize("name", EMPTIED_ROWS)
async def test_what_a_broker_emptied_after_its_last_quote_made_on_its_last_day(tmp_path, own_books, contexts, name):
    """One answer for one sale, whatever comes after it: the period, the comparison, the bar of 2022 and the Dashboard count what it made."""
    rows, last = EMPTIED_ROWS[name]
    book_case = Tail(rows, None).book_case
    start = 40 * BOND[day(NEW_YEAR)] + 900
    without_the_sale, with_the_sale = (40 * BOND[day("2022-11-04")] + 900) / start - 1, 5221 / start - 1
    assert abs(with_the_sale - without_the_sale) > 1e-2, "premise"
    async with stored(tmp_path, book_case) as book:
        twrr = await dashboard(book, NEW_YEAR, last)
        context = await period(book, contexts, NEW_YEAR, last)
        beside = await compared(book, NEW_YEAR, last)
        (bar,) = [bar for bar in (await years(book, first="2020-01-03", last=day("2023-06-30"))).output.portfolio_years if bar.year == 2022]

    assert closing_day(context) == day(SALE_DAY)
    assert grown(context) == pytest.approx(with_the_sale, abs=1e-9)
    assert (beside.period_end, beside.primary_cumulative_return) == (day(SALE_DAY), pytest.approx(with_the_sale, abs=1e-9))
    assert bar.period_return == pytest.approx(with_the_sale, abs=1e-9)
    assert twrr == pytest.approx(with_the_sale, abs=SAME)


@pytest.mark.asyncio
async def test_the_point_of_the_day_it_was_emptied_is_the_period_that_ends_there(tmp_path, own_books):
    """The bar stopped on the day of the sale says what the period says, return included; past it there is no value, and no point."""
    window = (day(SALE_DAY) - day(NEW_YEAR)).days + 1
    async with stored(tmp_path, Tail(EMPTIED, None).book_case) as book:
        against = {"comparison_asset_id": book.assets["YARD"]}
        results = await ask_book(book, {"kpi": (HISTORICAL_KPI, RATES), "comparison": ("comparison", against)}, on(NEW_YEAR), on(SALE_DAY))
        asked = {"track": (PORTFOLIO, against | RATES | {"window_days": window})}
        track = answered((await ask_book(book, asked, on("2022-10-28"), on(SALE_DAY)))["track"])
        after = answered((await ask_book(book, asked, on("2022-10-28"), on("2022-11-18")))["track"]).output.portfolio

    assert_is_today(track, results["kpi"], results["comparison"], on(SALE_DAY))
    assert track.output.portfolio.points[day(SALE_DAY)].window_return == pytest.approx(5221 / (40 * BOND[day(NEW_YEAR)] + 900) - 1, abs=service_books.PUBLISHED)
    assert max(after.points) == day("2022-11-04") and {gone.reason.value for gone in after.absent} == {"no_value"}


# =============================================================================
# The trajectory
# =============================================================================

WINDOW = 210
#: A Thursday
BAR_ENDS = "2023-01-12"
#: The sale of 9 November, cash until Friday 23 December, then a new asset first quoted that day; interest on Tuesday 10 January.
SOLD_THEN_BOUGHT = (*HELD, SOLD, _buy(on("2022-12-23"), "NEW", "30", "3000"), _Row(T.INTEREST, on("2023-01-10"), amount="50"))
FROM_CHRISTMAS = weekly("2022-12-23", base=100)
#: The instants a bar stops on, by the day that closes their window: None for one that ends with a quote.
CLOSED_BY = {
    **dict.fromkeys(("2022-10-28", "2022-11-04"), None),
    **dict.fromkeys(("2022-11-11", "2022-11-18", "2022-11-25", "2022-12-02", "2022-12-09", "2022-12-16"), SALE_DAY),
    **dict.fromkeys(("2022-12-23", "2022-12-30", "2023-01-06"), None),
    BAR_ENDS: "2023-01-10",
}


@dataclass(frozen=True)
class Beside:
    """The benchmark of a trajectory: the Friday it skips, its currency, whether it has a value on 9 November."""

    skips: str = ""
    dollars: bool = False
    valued: bool = True


BESIDE = {
    "a-price-of-five-days-before": Beside(),
    "a-price-in-dollars": Beside(dollars=True),
    # The bond is quoted on that Friday, so the benchmark stands at its last price there, whatever became of the bond
    "a-price-of-twelve-days-before": Beside(skips="2022-11-04", valued=False),
}


@pytest.mark.asyncio
@pytest.mark.parametrize("name", BESIDE)
async def test_every_point_is_the_period_its_window_covers(tmp_path, own_books, contexts, name):
    """Between a move and the next quote too: the volatility, the ratios, the comparison and the return of the point are what the
    measures of a period give for the same days."""
    beside = BESIDE[name]
    yard = {when: close for when, close in YARD.items() if when.isoformat() != beside.skips}
    assert day(SALE_DAY) not in yard and day("2023-01-10") not in yard, "premise: the benchmark is quoted on neither"
    book_case = case(*SOLD_THEN_BOUGHT, quotes={"BOND": BOND, "NEW": FROM_CHRISTMAS, "YARD": yard}, currencies={"YARD": "USD"} if beside.dollars else None)
    windows = {}
    async with stored(tmp_path, book_case) as book:
        await add_rates(book)
        against = {"comparison_asset_id": book.assets["YARD"]}
        track = answered((await ask_book(book, {"track": (PORTFOLIO, against | RATES | {"window_days": WINDOW})}, on(next(iter(CLOSED_BY))), on(BAR_ENDS)))["track"])
        for instant in CLOSED_BY:
            opening = day(instant) - (WINDOW - 1) * ONE_DAY
            contexts.clear()
            results = await ask_book(book, {"kpi": (HISTORICAL_KPI, RATES), "comparison": ("comparison", against)}, on(opening), on(instant))
            (context,) = contexts
            windows[instant] = (context, results, await dashboard(book, opening, instant))

    points = track.output.portfolio.points
    assert list(points) == [day(instant) for instant in CLOSED_BY]
    for instant, closing in CLOSED_BY.items():
        context, results, twrr = windows[instant]
        assert closing_day(context) == (day(closing) if closing else None), f"premise: {instant}"
        compared_with(points[day(instant)], results["kpi"], results["comparison"])
        assert points[day(instant)].window_return == pytest.approx(grown(context), abs=service_books.PUBLISHED), instant
        assert points[day(instant)].window_return == pytest.approx(twrr, abs=2 * SAME), instant
        if closing == SALE_DAY:
            assert (results["comparison"].output.period_end == day(SALE_DAY)) == beside.valued, f"premise: {instant}"
    _context, results, _twrr = windows[BAR_ENDS]
    assert_is_today(track, results["kpi"], results["comparison"], on(BAR_ENDS))
    assert (track.metadata.analyzed_range.end, track.metadata.coverage) == (day("2023-01-10"), 1.0)


@pytest.mark.asyncio
async def test_the_day_that_closes_a_period_counts_in_its_coverage(tmp_path, own_books):
    """Emptied on Wednesday 22 June 2022 and opened again on Wednesday 20 July: four Fridays without a value. The year runs to
    Wednesday 14 December, and interest arrived the day before."""
    first, last, earned = "2022-01-01", "2022-12-14", "2022-12-13"
    paid = 40 * SHARE[day("2022-06-17")]
    rows = (
        *SHARE_HELD,
        _Row(T.SELL, on("2022-06-22"), "-40", f"{paid:.2f}", "SHARE"),
        _Row(T.WITHDRAWAL, on("2022-06-22"), amount=f"-{paid + 900:.2f}"),
        _deposit(on("2022-07-20"), "6000"),
        _buy(on("2022-07-22"), "SHARE", "40", "4200", name="again"),
        _Row(T.INTEREST, on(earned), amount="60"),
    )
    fridays = [when for when in SHARE if day(first) < when <= day(last)]
    empty = [when for when in fridays if day("2022-06-22") <= when < day("2022-07-20")]
    assert len(empty) == 4, "premise"
    async with stored(tmp_path, Tail(rows, None).book_case) as book:
        window = {"window_days": (day(last) - day(first)).days + 1}
        kpi = (await ask_book(book, {"kpi": (HISTORICAL_KPI, RATES)}, on(first), on(last)))["kpi"]
        track = (await ask_book(book, {"track": (PORTFOLIO, RATES | window)}, on("2022-12-01"), on(last)))["track"]

    assert_is_today(track, kpi, None, on(last))
    for told in (kpi.metadata, track.metadata):
        assert (told.analyzed_range.end, told.n_observations) == (day(earned), len(fridays) - 4 + 1)
        assert told.coverage == pytest.approx((len(fridays) - 4 + 1) / (len(fridays) + 1), abs=1e-12)
