"""A day whose value is not known, on stored books: the Dashboard's lines and cards, the perimeter's series and the risk page.

An asset held without a price nor a cost has no value. Beside a known part of 0 or below, that day is not an observation: TWRR
and MWRR are None and the perimeter's step is UNKNOWN; the returns go from the last value to the next one. With a known part
above 0 the day reads as it always did. The rule on plain numbers: ``test_unknown_value_days.py``.

In every book A is swapped by hand (two ADJUSTMENTs, so no money moves) for B, which has no price until later. Two days after
its first price B has made 2 % more on the whole. Each test asserts first which days have no value, and what is known of them.
``broker``: the same book as the only one, or beside a broker with cash, read alone.

Invented numbers, worked out in the comments. The books and their private SQLite files are those of
``test_portfolio_twrr_new_money.py``. Isolation: PURE with respect to the lane (no server, no network, its own database,
process caches emptied around each test). Runs in ``./dev.py test services financial-math`` (the runner collects the whole
directory).
"""

from __future__ import annotations

import math
from collections.abc import AsyncIterator, Mapping, Sequence
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from backend.app.schemas.portfolio.report import PortfolioReportResponse
from backend.app.schemas.risk.results import RiskAnalyticResult
from backend.app.schemas.risk.vocabulary import RiskErrorCode, RiskResultStatus, RiskTrajectoryAbsenceReason
from backend.app.services.financial_math.portfolio.perimeter_returns import PerimeterState
from backend.test_scripts.test_services import test_portfolio_twrr_new_money as books
from backend.test_scripts.test_services.test_financial_math.test_perimeter_returns import REPORT_ROUNDING, _on, _report, _run, _series, _transfer
from backend.test_scripts.test_services.test_portfolio_twrr_new_money import START, _Book, _buy, _day, _deposit, _Row, _step_on, _Stored, _stored
from backend.test_scripts.test_services.test_portfolio_twrr_zero_start_and_free_costs import _risk

# The fixtures of the books: the first two run around every test here too
_empty_caches, _no_holiday_build, contexts = books._empty_caches, books._no_holiday_build, books.contexts

D = Decimal
T = books.T
MEASURED, EMPTY, UNKNOWN = PerimeterState.MEASURED, PerimeterState.EMPTY, PerimeterState.UNKNOWN
#: Six decimals are shown; a money-weighted rate is solved by the year and shown over a few days.
ROUNDING = D("0.000002")
#: Another broker with cash, so that «main» is read alone.
BESIDE = _deposit(0, "5000", broker="other")
ALONE_AND_BESIDE = pytest.mark.parametrize("broker", [None, "main"], ids=["whole", "one-broker"])


def _swap(day: int, units: str) -> tuple[_Row, _Row]:
    return _Row(T.ADJUSTMENT, day, f"-{units}", asset="A", name="A out"), _Row(T.ADJUSTMENT, day, units, asset="B", name="B in")


def _withdrawal(day: int, amount: str) -> _Row:
    return _Row(T.WITHDRAWAL, day, amount=f"-{amount}", name="withdrawal")


@dataclass(frozen=True)
class _Case:
    book: _Book
    unknown: Mapping[int, str]  # the days without a value: what is known of them
    values: Mapping[int, str]  # the days around them
    money: Sequence[tuple[int, str]]  # what came in, less than 0 what left
    stretch: str  # the return from the last value to the next one
    roi: Mapping[int, str]

    @property
    def known_again(self) -> int:
        return max(self.unknown) + 1

    @property
    def last(self) -> int:
        """Two days later, 2 % more."""
        return self.known_again + 2


A_AT_100 = {0: 100, 1: 100}
#: 10 A for 1 000.
ALL_IN = (_deposit(0, "1000"), _buy(0, "A", "10", "1000"))

SWAPPED = _Case(
    _Book([*ALL_IN, *_swap(2, "10")], {"A": A_AT_100, "B": {3: 105, 5: 107.1}}),
    unknown={2: "0"},
    values={1: "1000", 3: "1050", 5: "1071"},
    money=[(0, "1000")],
    stretch="0.05",
    roi={2: "-1", 3: "0.05"},
)
#: 5 A and 500 in cash, withdrawn on the day of the swap: 525 + 500 for 1 000.
CASH_OUT = _Case(
    _Book([_deposit(0, "1000"), _buy(0, "A", "5", "500"), *_swap(2, "5"), _withdrawal(2, "500")], {"A": A_AT_100, "B": {3: 105, 5: 107.1}}),
    unknown={2: "0"},
    values={1: "1000", 3: "525", 5: "535.5"},
    money=[(0, "1000"), (2, "-500")],
    stretch="0.025",
    roi={2: "-1", 3: "0.05"},
)
THREE_DAYS = _Case(
    _Book([*ALL_IN, *_swap(2, "10")], {"A": A_AT_100, "B": {5: 105, 7: 107.1}}),
    unknown={2: "0", 3: "0", 4: "0"},
    values={1: "1000", 5: "1050", 7: "1071"},
    money=[(0, "1000")],
    stretch="0.05",
    roi={2: "-1", 4: "-1", 5: "0.05"},
)
#: 500 withdrawn on the second of three days, into the red: 1 025 of B less 500.
MONEY_OUT_OF_THREE_DAYS = _Case(
    _Book([*ALL_IN, *_swap(2, "10"), _withdrawal(3, "500")], {"A": A_AT_100, "B": {5: 102.5, 7: 103.55}}),
    unknown={2: "0", 3: "-500", 4: "-500"},
    values={1: "1000", 5: "525", 7: "535.5"},
    money=[(0, "1000"), (3, "-500")],
    stretch="0.025",
    roi={2: "-1", 3: "-2", 5: "0.05"},
)
#: 1 600 of A on 1 000, a debt of 600. 500 come in on the second day: what is known stays below 0. Then 75 on 1 500.
MONEY_IN = _Case(
    _Book([_deposit(0, "1000"), _buy(0, "A", "10", "1600"), *_swap(2, "10"), _deposit(3, "500")], {"A": {0: 160, 1: 160}, "B": {4: 167.5, 6: 170.65}}),
    unknown={2: "-600", 3: "-100"},
    values={1: "1000", 4: "1575", 6: "1606.5"},
    money=[(0, "1000"), (3, "500")],
    stretch="0.05",
    roi={2: "-1.6", 3: "-1.066667", 4: "0.05"},
)
#: 1 000 of A on 900, a debt of 100: 50 on 900.
BESIDE_A_DEBT = _Case(
    _Book([_deposit(0, "900"), _buy(0, "A", "10", "1000"), *_swap(2, "10")], {"A": A_AT_100, "B": {3: 105, 5: 106.9}}),
    unknown={2: "-100"},
    values={1: "900", 3: "950", 5: "969"},
    money=[(0, "900")],
    stretch="0.055556",
    roi={2: "-1.111111", 3: "0.055556"},
)
CASES = {
    "one-day": SWAPPED,
    "cash-withdrawn-that-day": CASH_OUT,
    "three-days": THREE_DAYS,
    "money-out-of-three-days": MONEY_OUT_OF_THREE_DAYS,
    "money-in": MONEY_IN,
    "known-part-below-zero": BESIDE_A_DEBT,
}
EVERY_CASE = pytest.mark.parametrize("case", [pytest.param(case, id=name) for name, case in CASES.items()])


@asynccontextmanager
async def _opened(tmp_path: Path, book: _Book, broker: str | None) -> AsyncIterator[_Stored]:
    async with _stored(tmp_path, _Book([*book.rows, BESIDE], book.closes) if broker else book) as stored:
        yield stored


async def _assert_values(stored: _Stored, broker: str | None, unknown: Mapping[int, str], known: Mapping[int, str], last: int) -> None:
    """Precondition: the days without a value are ``unknown`` and no other, and the values are those of the book."""
    states = (await _run(stored, last, broker)).daily_states
    first = (states.first_date - START).days
    assert {day: states.state_on(_day(day)).nav_value for day in range(first, last + 1) if not states.state_on(_day(day)).nav_complete} == {day: D(value) for day, value in unknown.items()}
    assert {day: states.state_on(_day(day)).nav_value for day in known} == {day: D(value) for day, value in known.items()}


def _growth(money: Sequence[tuple[int, str]], days: int, value: Decimal) -> Decimal:
    """The money-weighted return over ``days``: the daily growth that turns the money into ``value``, by bisection."""
    low, high = 0.5, 2.0
    for _ in range(200):
        growth = (low + high) / 2
        worth = sum(float(amount) * growth ** (days - day) for day, amount in money if day <= days)
        low, high = (low, growth) if worth > float(value) else (growth, high)
    return D(str(low**days)) - 1


def _is(value: Decimal | None, expected: Decimal | str) -> bool:
    return value is not None and abs(value - D(expected)) <= ROUNDING


def _twrr(report: PortfolioReportResponse, *days: int) -> list[Decimal | None]:
    return [_step_on(report, day).twrr for day in days]


def _mwrr(report: PortfolioReportResponse) -> dict[date, Decimal | None]:
    """The line's own days: the first and the last of each step."""
    return {point.date: point.cumulative for point in report.mwrr_line}


def _cards(report: PortfolioReportResponse) -> tuple[Decimal | None, Decimal | None, Decimal | None]:
    summary = report.summary
    return summary.twrr_percent, summary.mwrr_annualized_percent, summary.mwrr_cumulative_percent


NO_CARDS = (None, None, None)


# =============================================================================
# 1. THE DASHBOARD
# =============================================================================


@pytest.mark.asyncio
@EVERY_CASE
@ALONE_AND_BESIDE
class TestTheDashboard:
    async def test_the_twrr_goes_from_the_last_value_to_the_next(self, tmp_path, case, broker):
        async with _opened(tmp_path, case.book, broker) as stored:
            await _assert_values(stored, broker, case.unknown, case.values, case.last)
            report = await _report(stored, 0, case.last, broker)
        assert _twrr(report, *case.unknown) == [None] * len(case.unknown)
        assert _twrr(report, 1, case.known_again, case.known_again + 1) == [0, D(case.stretch), D(case.stretch)]
        assert _is(_twrr(report, case.last)[0], (1 + D(case.stretch)) * D("1.02") - 1)
        assert report.summary.twrr_percent == _twrr(report, case.last)[0], "the card is the last point of the line"

    async def test_the_mwrr_has_no_point_there_and_the_same_ones_after(self, tmp_path, case, broker):
        async with _opened(tmp_path, case.book, broker) as stored:
            await _assert_values(stored, broker, case.unknown, case.values, case.last)
            report = await _report(stored, 0, case.last, broker)
        line = _mwrr(report)
        inside = [value for day, value in line.items() if (day - START).days in case.unknown]
        assert inside and set(inside) == {None}
        for day in (case.known_again, case.last):
            assert _is(line[_day(day)], _growth(case.money, day, D(case.values[day]))), day
        assert report.summary.mwrr_cumulative_percent == line[_day(case.last)], "the card is the last point of the line"

    async def test_the_card_of_every_period_is_the_point_of_the_line(self, tmp_path, case, broker):
        """Periods that end before, on and after the days without a value."""
        async with _opened(tmp_path, case.book, broker) as stored:
            whole = await _report(stored, 0, case.last, broker)
            for end in range(1, case.last + 1):
                report = await _report(stored, 0, end, broker)
                point = report.mwrr_line[-1]
                assert point.date == _day(end)
                assert _cards(report) == (_twrr(report, end)[0], point.annualized, point.cumulative), end
                assert _twrr(report, end) == _twrr(whole, end), end
                assert (_cards(report) == NO_CARDS) == (end in case.unknown), end

    async def test_value_gain_and_roi_do_not_move(self, tmp_path, case, broker):
        """They read the part that is known, as on any incomplete day."""
        async with _opened(tmp_path, case.book, broker) as stored:
            report = await _report(stored, 0, case.last, broker)
        for day, known in {**case.values, **case.unknown}.items():
            put_in = sum(D(amount) for paid_on, amount in case.money if paid_on <= day)
            step = _step_on(report, day)
            assert (step.nav_value.amount, step.total_pnl.amount) == (D(known), D(known) - put_in), day
        assert {day: _step_on(report, day).roi for day in case.roi} == {day: D(value) for day, value in case.roi.items()}

    async def test_a_period_that_starts_there_starts_from_the_next_value(self, tmp_path, case, broker):
        async with _opened(tmp_path, case.book, broker) as stored:
            await _assert_values(stored, broker, case.unknown, case.values, case.last)
            for start in case.unknown:
                report = await _report(stored, start, case.last, broker)
                without = range(start, case.known_again)
                assert _twrr(report, *without) == [None] * len(without), start
                assert _twrr(report, case.known_again, case.known_again + 1, case.last) == [0, 0, D("0.02")], start
                line = _mwrr(report)
                assert {value for day, value in line.items() if day < _day(case.known_again)} == {None}, start
                assert line[_day(case.known_again)] == 0 and _is(line[_day(case.last)], "0.02"), start
                assert report.summary.twrr_percent == D("0.02") and _is(report.summary.mwrr_cumulative_percent, "0.02"), start

                until_then = await _report(stored, start, case.known_again, broker)
                assert _twrr(until_then, case.known_again) == [0] and _mwrr(until_then)[_day(case.known_again)] == 0, start
                assert _cards(until_then) == NO_CARDS, "as for a period of one day"
                assert _cards(await _report(stored, start, max(case.unknown), broker)) == NO_CARDS, start

    async def test_the_perimeter_reads_the_same_every_day(self, tmp_path, case, broker):
        """UNKNOWN where the report has no return, and its unrounded return everywhere else."""
        async with _opened(tmp_path, case.book, broker) as stored:
            run = await _run(stored, case.last, broker)
            for start in (None, 0, min(case.unknown), max(case.unknown), case.known_again):
                report = await _report(stored, start, case.last, broker)
                steps = _series(stored, run, start=start)
                assert not any(step.emptied for step in steps), start
                for day in range(start or 0, case.last + 1):
                    state, period, cumulative = _on(steps, day)
                    (shown,) = _twrr(report, day)
                    if day in case.unknown:
                        assert (state, period, cumulative, shown) == (UNKNOWN, None, None, None), (start, day)
                    else:
                        assert state is MEASURED and abs(cumulative - shown) <= REPORT_ROUNDING, (start, day, cumulative, shown)


def _all_out(swapped: int, out: int, sold: int, closes: Mapping[int, object]) -> _Book:
    """B sold for 1 050, and as much withdrawn on day ``out``: before the sale, into the red. Then nothing is left, and that is known."""
    return _Book([*ALL_IN, *_swap(swapped, "10"), _withdrawal(out, "1050"), _Row(T.SELL, sold, "-10", "1050", "B", name="sale")], {"A": closes})


@pytest.mark.asyncio
@pytest.mark.parametrize(("out", "unknown"), [(2, "-1050"), (3, "0")], ids=["withdrawn-the-day-before", "withdrawn-that-day"])
@ALONE_AND_BESIDE
async def test_everything_out_before_the_value_is_known_again(tmp_path, broker, out, unknown):
    """Day 3 closes the stretch at +5 % on a value of 0: the portfolio stands emptied from there, not from day 2."""
    async with _opened(tmp_path, _all_out(2, out, 3, A_AT_100), broker) as stored:
        await _assert_values(stored, broker, {2: unknown}, {1: "1000", 3: "0", 5: "0"}, 5)
        report = await _report(stored, 0, 5, broker)
        steps = _series(stored, await _run(stored, 5, broker))
        until_then = await _report(stored, 0, 2, broker)
    assert _twrr(report, 1, 2, 3, 4, 5) == [0, None, D("0.05"), D("0.05"), D("0.05")]
    assert [_step_on(report, day).roi for day in (3, 5)] == [D("0.05")] * 2
    assert report.summary.twrr_percent == report.summary.simple_roi_percent == D("0.05")
    line = _mwrr(report)
    assert line[_day(2)] is None
    assert report.summary.mwrr_cumulative_percent == line[_day(5)] == line[_day(3)]
    assert _is(line[_day(3)], "0.05") and report.summary.mwrr_period_days == out, "the clock stops when the money leaves"
    assert _cards(until_then) == NO_CARDS
    assert [_on(steps, day)[0] for day in range(6)] == [MEASURED, MEASURED, UNKNOWN, MEASURED, EMPTY, EMPTY]
    (emptied,) = [step for step in steps if step.emptied]
    assert (emptied.date, emptied.through) == (_day(3), _day(3))
    assert abs(emptied.period_return - D("0.05")) <= REPORT_ROUNDING and abs(emptied.cumulative - D("0.05")) <= REPORT_ROUNDING


@pytest.mark.asyncio
class TestASlice:
    """10 K brought in at a cost of 100, never quoted: held they are worth it, and on their way to the other broker, on days 2
    and 3, nothing is known of them. They arrive on day 4 and are sold there and then."""

    @staticmethod
    def _sold(**extra) -> _Book:
        moved = (_Row(T.ADJUSTMENT, 0, "10", asset="K", unit_cost="100"), *_transfer("K", "10", 2, 4))
        return _Book([_deposit(0, "1000"), _deposit(0, "10", broker="other"), *moved, _Row(T.SELL, 4, "-10", "1050", "K", broker="other", name="sale", **extra)])

    async def test_sold_whole_before_its_value_is_known_again(self, tmp_path):
        """1 050 for 1 000: emptied with its return, as the whole portfolio is."""
        async with _stored(tmp_path, self._sold()) as stored:
            steps = _series(stored, await _run(stored, 6), "K")
        assert [_on(steps, day)[0] for day in range(7)] == [MEASURED, MEASURED, UNKNOWN, UNKNOWN, MEASURED, EMPTY, EMPTY]
        (emptied,) = [step for step in steps if step.emptied]
        assert (emptied.date, emptied.through) == (_day(4), _day(4))
        assert abs(emptied.period_return - D("0.05")) <= REPORT_ROUNDING and abs(emptied.cumulative - D("0.05")) <= REPORT_ROUNDING

    async def test_sold_for_money_without_a_rate_it_stays_unknown(self, tmp_path):
        """In francs, with no rate stored: what came out of it is never known."""
        async with _stored(tmp_path, self._sold(currency="CHF")) as stored:
            run = await _run(stored, 6)
            assert "CHF/EUR" in run.missing_fx, "precondition: the sale has no value in euros"
            steps = _series(stored, run, "K")
        assert [_on(steps, day)[0] for day in range(7)] == [MEASURED, MEASURED, *[UNKNOWN] * 5]
        assert not any(step.emptied for step in steps)


@pytest.mark.asyncio
@ALONE_AND_BESIDE
async def test_a_history_that_starts_without_a_value(tmp_path, broker):
    """A bought and swapped on the first day: B is worth 1 050 on day 2, where the returns start, and 1 071 on day 4."""
    book = _Book([*ALL_IN, *_swap(0, "10")], {"A": {0: 100}, "B": {2: 105, 4: 107.1}})
    async with _opened(tmp_path, book, broker) as stored:
        await _assert_values(stored, broker, {0: "0", 1: "0"}, {2: "1050", 4: "1071"}, 4)
        run = await _run(stored, 4, broker)
        for start in (None, -30, 0):
            report = await _report(stored, start, 4, broker)
            assert _twrr(report, 0, 1, 2, 3, 4) == [None, None, 0, 0, D("0.02")], start
            line = _mwrr(report)
            assert (line[_day(0)], line[_day(2)]) == (None, 0) and _is(line[_day(4)], "0.02"), start
            assert report.summary.twrr_percent == D("0.02") and report.summary.mwrr_cumulative_percent == line[_day(4)], start
            steps = _series(stored, run, start=start)
            assert not any(step.opens_from_zero for step in steps), start
            assert [_on(steps, day)[0] for day in range(5)] == [UNKNOWN, UNKNOWN, MEASURED, MEASURED, MEASURED], start
            assert _on(steps, 2)[2] == 0 and abs(_on(steps, 4)[2] - D("0.02")) <= REPORT_ROUNDING, start


#: SWAPPED, and on day 3 500 more: 5 C bought at 100, which close at 98. 1 540 that day, 1 570.80 two days later.
MONEY_ON_THE_KNOWN_DAY = _Book([*SWAPPED.book.rows, _deposit(3, "500"), _buy(3, "C", "5", "500", name="new purchase")], {**SWAPPED.book.closes, "C": {3: 98, 5: 99.96}})


@pytest.mark.asyncio
@ALONE_AND_BESIDE
class TestMoneyOnTheFirstKnownDay:
    async def test_a_period_that_starts_there_does_not_open_from_zero(self, tmp_path, broker):
        """The day before was not worth 0: nobody knows what it was worth. The day is inside the opening value."""
        async with _opened(tmp_path, MONEY_ON_THE_KNOWN_DAY, broker) as stored:
            await _assert_values(stored, broker, {2: "0"}, {3: "1540", 5: "1570.8"}, 5)
            report = await _report(stored, 3, 5, broker)
            one_day = await _report(stored, 3, 3, broker)
            steps = _series(stored, await _run(stored, 5, broker), start=3)
        assert _twrr(report, 3, 4, 5) == [0, 0, D("0.02")]
        line = _mwrr(report)
        assert line[_day(3)] == 0 and _is(line[_day(5)], "0.02")
        assert report.summary.twrr_percent == D("0.02") and report.summary.mwrr_cumulative_percent == line[_day(5)]
        assert _cards(one_day) == NO_CARDS
        assert not steps[0].opens_from_zero and _on(steps, 3)[2] == 0
        assert abs(_on(steps, 5)[2] - D("0.02")) <= REPORT_ROUNDING

    async def test_it_enters_at_the_end_of_the_stretch(self, tmp_path, broker):
        """Nothing moved on day 2, so day 3 splits at its own purchase as any day does: 1 050 / 1 000 * 1 540 / 1 550 - 1."""
        async with _opened(tmp_path, MONEY_ON_THE_KNOWN_DAY, broker) as stored:
            report = await _report(stored, 0, 5, broker)
            steps = _series(stored, await _run(stored, 5, broker))
        assert _twrr(report, 2, 3) == [None, D("0.043226")]
        assert abs(_on(steps, 3)[2] - D("0.043226")) <= REPORT_ROUNDING


@pytest.mark.asyncio
class TestABrokerWithAShortWithoutAValue:
    """10 units out of a broker that owns none, without a price nor a cost: what is owed for them is not known."""

    @staticmethod
    def _units_out(day: int) -> _Row:
        return _Row(T.ADJUSTMENT, day, "-10", asset="S", name="units out")

    @pytest.mark.parametrize("start", [None, 0, 1])
    async def test_alone_it_never_has_a_return(self, tmp_path, start):
        async with _stored(tmp_path, _Book([self._units_out(0), BESIDE])) as stored:
            await _assert_values(stored, "main", dict.fromkeys(range(4), "0"), {}, 3)
            report = await _report(stored, start, 3, "main")
            steps = _series(stored, await _run(stored, 3, "main"), start=start)
        days = range(start or 0, 4)
        assert _twrr(report, *days) == [None] * len(days)
        assert {point.cumulative for point in report.mwrr_line} == {None}
        assert _cards(report) == NO_CARDS
        assert {step.state for step in steps} == {UNKNOWN}

    async def test_it_is_not_emptied_by_a_withdrawal_that_day(self, tmp_path):
        """The 1 000 in cash leave on the day the units go out: 0 is what is known, not what it is worth."""
        async with _stored(tmp_path, _Book([_deposit(0, "1000"), _withdrawal(2, "1000"), self._units_out(2), BESIDE])) as stored:
            await _assert_values(stored, "main", dict.fromkeys((2, 3, 4), "0"), {1: "1000"}, 4)
            report = await _report(stored, 0, 4, "main")
            steps = _series(stored, await _run(stored, 4, "main"))
        assert _twrr(report, 0, 1, 2, 3, 4) == [0, 0, None, None, None]
        assert {value for day, value in _mwrr(report).items() if day >= _day(2)} == {None}
        assert _cards(report) == NO_CARDS
        assert [_on(steps, day)[0] for day in range(5)] == [MEASURED, MEASURED, UNKNOWN, UNKNOWN, UNKNOWN]
        assert not any(step.emptied for step in steps)


@pytest.mark.asyncio
class TestAKnownPartAboveZero:
    """The day still reads what is known of it as its value."""

    async def test_one_euro_of_cash(self, tmp_path):
        """1 / 1 001 - 1, then 1 051 / 1 001 - 1 and 1 072 / 1 001 - 1."""
        rows = [_deposit(0, "1"), *SWAPPED.book.rows]
        async with _stored(tmp_path, _Book(rows, SWAPPED.book.closes)) as stored:
            await _assert_values(stored, None, {2: "1"}, {1: "1001", 3: "1051", 5: "1072"}, 5)
            report = await _report(stored, 0, 5)
            that_day = await _report(stored, 0, 2)
            from_it = await _report(stored, 2, 5)
            steps = _series(stored, await _run(stored, 5))
        expected = [D(0), D("-0.999001"), D("0.049950"), D("0.049950"), D("0.070929")]
        assert _twrr(report, 1, 2, 3, 4, 5) == expected
        assert report.summary.twrr_percent == expected[-1]
        assert report.summary.mwrr_cumulative_percent == _mwrr(report)[_day(5)] and _is(_mwrr(report)[_day(5)], expected[-1])
        assert that_day.summary.twrr_percent == expected[1]
        assert _twrr(from_it, 2, 3) == [0, 1050], "it can open a period too: 1 051 / 1 - 1"
        assert {step.state for step in steps} == {MEASURED}
        assert abs(_on(steps, 2)[2] - expected[1]) <= REPORT_ROUNDING

    async def test_a_broker_without_a_value_beside_one_with_cash(self, tmp_path):
        """The two brokers together: 6 000, then 5 000 known, then 6 050."""
        async with _opened(tmp_path, SWAPPED.book, "main") as stored:
            await _assert_values(stored, None, {2: "5000"}, {1: "6000", 3: "6050"}, 5)
            report = await _report(stored, 0, 5)
            steps = _series(stored, await _run(stored, 5))
        assert _twrr(report, 1, 2, 3) == [0, D("-0.166667"), D("0.008333")]
        assert {step.state for step in steps} == {MEASURED}


# =============================================================================
# 2. A HUNDRED DAYS
# =============================================================================

LAST, WITHOUT_A_VALUE = 100, 40
#: 100 to 105 and back to 100, every six days: 103 on day 39, 105 on day 41, 104 on day 100.
SAWTOOTH = {day: 100 + day % 6 for day in range(LAST + 1)}
LONG_CLOSES = {"A": {day: close for day, close in SAWTOOTH.items() if day < WITHOUT_A_VALUE}, "B": {day: close for day, close in SAWTOOTH.items() if day > WITHOUT_A_VALUE}}
LONG_SWAPPED = _Book([*ALL_IN, *_swap(WITHOUT_A_VALUE, "10")], LONG_CLOSES)
#: 5 A and 500 in cash, withdrawn on day 40: 1 015 on day 39, 525 on day 41, 520 at the end.
LONG_CASH_OUT = _Book([_deposit(0, "1000"), _buy(0, "A", "5", "500"), *_swap(WITHOUT_A_VALUE, "5"), _withdrawal(WITHOUT_A_VALUE, "500")], LONG_CLOSES)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("book", "before", "after", "total", "money"),
    [
        pytest.param(LONG_SWAPPED, "0.03", "0.05", "0.04", [(0, "1000")], id="swapped"),
        # 1.015, then (525 + 500) / 1 015, then 520 / 525
        pytest.param(LONG_CASH_OUT, "0.015", "0.025", "0.015238", [(0, "1000"), (40, "-500")], id="cash-withdrawn-that-day"),
    ],
)
async def test_one_day_in_a_hundred_does_not_change_the_return(tmp_path, book, before, after, total, money):
    async with _stored(tmp_path, book) as stored:
        await _assert_values(stored, None, {WITHOUT_A_VALUE: "0"}, {}, LAST)
        report = await _report(stored, 0, LAST)
    assert _twrr(report, 39, 40, 41, LAST) == [D(before), None, D(after), D(total)]
    assert report.summary.twrr_percent == D(total)
    line = _mwrr(report)
    assert line[_day(WITHOUT_A_VALUE)] is None
    assert report.summary.mwrr_cumulative_percent == line[_day(LAST)]
    assert _is(line[_day(LAST)], _growth(money, LAST, _step_on(report, LAST).nav_value.amount))


#: 1 050 out on day 40, and nothing left from day 41 on: the first is not known, the second is.
LONG_EMPTIED = _all_out(WITHOUT_A_VALUE, WITHOUT_A_VALUE, WITHOUT_A_VALUE + 1, LONG_CLOSES["A"])


@pytest.mark.asyncio
async def test_everything_out_on_one_day_in_a_hundred(tmp_path):
    """5 % in the 40 days the money was there, a yearly +56.08 %: the clock of the MWRR stops when it leaves, not a day later."""
    async with _stored(tmp_path, LONG_EMPTIED) as stored:
        await _assert_values(stored, None, {WITHOUT_A_VALUE: "-1050"}, {39: "1030", 41: "0", LAST: "0"}, LAST)
        report = await _report(stored, 0, LAST)
    assert _twrr(report, 39, 40, 41, LAST) == [D("0.03"), None, D("0.05"), D("0.05")]
    line = {point.date: (point.annualized, point.cumulative) for point in report.mwrr_line}
    assert line[_day(40)] == (None, None) and line[_day(41)] == line[_day(LAST)]
    assert _is(line[_day(41)][0], "0.560818") and _is(line[_day(41)][1], "0.05")
    assert _cards(report) == (D("0.05"), *line[_day(LAST)]) and report.summary.mwrr_period_days == 40
    assert report.summary.simple_roi_percent == _step_on(report, 41).roi == D("0.05")


# =============================================================================
# 3. THE RISK PAGE
# =============================================================================

PERIOD_MEASURES = ("historical_kpi", "drawdown_summary", "historical_var")


def _year_figures(result: RiskAnalyticResult) -> list[float]:
    return [] if result.output is None else [year.period_return for year in result.output.portfolio_years]


@pytest.mark.asyncio
@pytest.mark.parametrize("book", [pytest.param(LONG_SWAPPED, id="swapped"), pytest.param(LONG_CASH_OUT, id="cash-withdrawn-that-day")])
class TestTheRiskPage:
    """A return of the period is not known, so its measures say so: never the figures of a crash that did not happen."""

    @pytest.mark.parametrize("start", [0, WITHOUT_A_VALUE], ids=["the-day-inside", "starting-on-the-day"])
    async def test_a_period_with_such_a_day_has_no_measures(self, tmp_path, book, start):
        async with _stored(tmp_path, book) as stored:
            await _assert_values(stored, None, {WITHOUT_A_VALUE: "0"}, {}, LAST)
            results = await _risk(stored, start, LAST, *PERIOD_MEASURES)
        assert {code: (result.status, result.error and result.error.code, result.output) for code, result in results.items()} == dict.fromkeys(PERIOD_MEASURES, (RiskResultStatus.UNAVAILABLE, RiskErrorCode.UNDEFINED_METRIC, None))

    async def test_a_window_with_such_a_day_says_why_it_has_no_point(self, tmp_path, book):
        """The trajectory's last window is the whole period."""
        async with _stored(tmp_path, book) as stored:
            (result,) = (await _risk(stored, 0, LAST, "trajectory_portfolio")).values()
        track = result.output.portfolio
        assert _day(LAST) not in track.points
        assert [absence.reason for absence in track.absent if absence.first <= _day(LAST) <= absence.last] == [RiskTrajectoryAbsenceReason.UNKNOWN_VALUE]

    async def test_its_year_has_no_figure(self, tmp_path, book):
        async with _stored(tmp_path, book) as stored:
            await _assert_values(stored, None, {WITHOUT_A_VALUE: "0"}, {}, LAST)
            (result,) = (await _risk(stored, 0, LAST, "yearly_returns")).values()
        assert _year_figures(result) == []

    async def test_a_period_after_it_is_measured(self, tmp_path, contexts, book):
        """From 105 on day 41 to 104 on day 100, with ten falls from 105 to 100 in 59 days: more than one day in twenty."""
        async with _stored(tmp_path, book) as stored:
            results = await _risk(stored, WITHOUT_A_VALUE + 1, LAST, *PERIOD_MEASURES)
            report = await _report(stored, WITHOUT_A_VALUE + 1, LAST)
        assert {code: result.error for code, result in results.items()} == dict.fromkeys(PERIOD_MEASURES)
        fall = 100 / 105 - 1
        assert results["historical_kpi"].output.max_drawdown == pytest.approx(fall)
        assert results["drawdown_summary"].output.maximum_drawdown == pytest.approx(fall)
        assert results["historical_var"].output.value_at_risk == pytest.approx(-fall)
        context = contexts[-1]
        assert list(context.primary_return_dates) == [_day(day) for day in range(WITHOUT_A_VALUE + 2, LAST + 1)]
        assert math.prod(1 + value for value in context.primary_returns) == pytest.approx(104 / 105)
        assert report.summary.twrr_percent == D("-0.009524")


@pytest.mark.asyncio
async def test_the_year_of_a_portfolio_emptied_on_such_a_day_has_no_figure(tmp_path):
    async with _stored(tmp_path, LONG_EMPTIED) as stored:
        (result,) = (await _risk(stored, 0, LAST, "yearly_returns")).values()
    assert _year_figures(result) == []
