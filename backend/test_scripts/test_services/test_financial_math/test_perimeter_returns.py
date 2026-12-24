"""TJ-P1: the daily returns of a perimeter, the whole scope of a run or a slice of its assets (``perimeter_returns``).

The contract (``financial_math/portfolio/perimeter_returns.py``):

1. without a slice the series is the TWRR of the report, unrounded, for the portfolio and for one broker;
2. a slice follows the same daily formula on its own value. Money in is what a purchase, or an arrival from outside,
   brings to it; money out what a sale, an income or a departure takes. A cost belongs to the asset it names, else to its
   parent's: money in always, and part of the day's gain when nothing but the day's purchase, or the cost itself,
   explains it. A reward, a split and an ADJUSTMENT-out move no money. What names no asset stays outside every slice;
3. a day is MEASURED (the one it was emptied on included), EMPTY (worth zero or less) or UNKNOWN (a value or a rate is missing, or a short is open). The first
   known day after an UNKNOWN stretch counts all of it, on the money put in during those days too. The series starts at 0 on its first day, or on its first known
   day when it starts UNKNOWN.

The rules are read on real engine runs: the books and their private SQLite files are those of
``test_portfolio_twrr_new_money.py``, with invented numbers, and each test asserts the values it starts from first. A
step holds the return of its ``date`` and 0 on its other days, so every reading is by day (``_on``), whatever the steps.

Isolation: PURE with respect to the lane (no server, no network, its own database, process caches emptied around each
test). Runs in ``./dev.py test services financial-math`` (the runner collects the whole directory).
"""

from __future__ import annotations

import sys
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from datetime import date, timedelta
from decimal import Decimal

import pytest

from backend.app.db.models import FxRate
from backend.app.schemas.common import OpenDateRangeModel
from backend.app.schemas.portfolio.report import PortfolioReportQuery, PortfolioReportResponse
from backend.app.services.financial_math.portfolio.engine import PortfolioCalculationEngine
from backend.app.services.financial_math.portfolio.models import PortfolioCalculationResult
from backend.app.services.financial_math.portfolio.perimeter_returns import PerimeterState, PerimeterStep, perimeter_returns
from backend.app.services.portfolio.portfolio_service import PortfolioService
from backend.test_scripts.test_services import test_portfolio_twrr_new_money as books
from backend.test_scripts.test_services.test_portfolio_twrr_new_money import START, _Book, _buy, _climbing, _day, _deposit, _Row, _step_on, _Stored, _stored

# Runs around every test here too
_empty_caches = books._empty_caches

D = Decimal
T = books.T
ZERO = D("0")
#: The report rounds to six decimals; two orders of the same exact operations differ by far less than this.
REPORT_ROUNDING, SAME = D("0.0000005"), D("1e-20")
MEASURED, EMPTY, UNKNOWN = PerimeterState.MEASURED, PerimeterState.EMPTY, PerimeterState.UNKNOWN
#: What a day reads: its state, its own return, and the cumulative return at its end.
Reading = tuple[PerimeterState, Decimal | None, Decimal | None]


async def _run(stored: _Stored, last_day: int, broker: str | None = None, *, include_positions: bool = True) -> PortfolioCalculationResult:
    broker_ids = [stored.brokers[broker]] if broker else None
    return await PortfolioCalculationEngine(stored.db).calculate(user_id=stored.user_id, broker_ids=broker_ids, date_to=_day(last_day), target_currency="EUR", include_positions=include_positions)


async def _report(stored: _Stored, start: int | None, last_day: int, broker: str | None = None) -> PortfolioReportResponse:
    date_range = OpenDateRangeModel(start=None if start is None else _day(start), end=_day(last_day))
    broker_ids = [stored.brokers[broker]] if broker else None
    return await PortfolioService(stored.db).get_report(stored.user_id, PortfolioReportQuery(broker_ids=broker_ids, date_range=date_range, target_currency="EUR", include_summary=True, include_history=True))


async def _add_rates(stored: _Stored, usd_per_eur: Mapping[int, str]) -> None:
    stored.db.add_all(FxRate(date=_day(day), base="EUR", quote="USD", rate=D(rate), source="TEST") for day, rate in usd_per_eur.items())
    await stored.db.commit()


def _series(stored: _Stored, run: PortfolioCalculationResult, *assets: str, start: int | None = None, end: int | None = None) -> tuple[PerimeterStep, ...]:
    """The series of the slice of ``assets``, or of the whole run without any."""
    slice_ids = [stored.assets[name] for name in assets] if assets else None
    return perimeter_returns(run, slice_asset_ids=slice_ids, date_from=None if start is None else _day(start), date_to=None if end is None else _day(end))


def _on(steps: Sequence[PerimeterStep], day: int) -> Reading:
    (step,) = [step for step in steps if step.date <= _day(day) <= step.through]
    if step.date == _day(day):
        return step.state, step.period_return, step.cumulative
    # The other days of a step: no return of their own; without a value, not even the 0 an empty first day holds
    return (MEASURED, ZERO, step.cumulative) if step.state is MEASURED else (step.state, None, None)


def _value(stored: _Stored, run: PortfolioCalculationResult, day: int, *assets: str) -> Decimal:
    """What the engine counts the slice's units held at the brokers for, a missing value as 0."""
    by_asset = run.daily_states.state_on(_day(day)).by_asset
    return sum((by_asset.get(stored.assets[name], ZERO) for name in assets), ZERO)


def _money(stored: _Stored, run: PortfolioCalculationResult, day: int, *assets: str) -> tuple[Decimal, Decimal]:
    """The slice's money and purchase gain of the day, over its brokers."""
    ids = {stored.assets[name] for name in assets}
    rows = [row for row in run.position_days if row.date == _day(day) and row.asset_id in ids]
    return sum((row.money for row in rows), ZERO), sum((row.purchase_gain for row in rows), ZERO)


def _by_hand(v0: str, v1: str, money: str, gain: str = "0") -> Decimal:
    """The rule of the TWRR on plain numbers, ``money`` positive when it comes in."""
    start, end, flow, made = D(v0), D(v1), D(money), D(gain)
    if start == 0:
        return end / (end - made) - 1 if flow > 0 else ZERO
    if flow <= 0:
        return (end - flow - start) / start
    return (end - flow - made) / start * end / (end - made) - 1


def _is(value: Decimal | None, expected: Decimal | str) -> bool:
    return value is not None and abs(value - D(expected)) <= SAME


# =============================================================================
# 1. THE WHOLE SCOPE IS THE REPORT'S TWRR
# =============================================================================

#: 20 000 in cash, 1 000 of it in A at the close of 100.
HELD = (_deposit(0, "20000"), _buy(0, "A", "10", "1000", name="first purchase"))
FLAT, FALLS, RISES = {"A": {0: 100, 1: 100}}, {"A": {0: 100, 1: 98}}, {"A": {0: 100, 1: 102}}


def _fee(day: int, amount: str, **extra) -> _Row:
    return _Row(T.FEE, day, amount=amount, **extra)


def _transfer(asset: str, quantity: str, left: int, arrived: int, *, unit_cost: str | None = None) -> tuple[_Row, _Row]:
    """``quantity`` units from the broker «main» to «other»."""
    return (
        _Row(T.TRANSFER, left, f"-{quantity}", asset=asset, name=f"{asset} leaves", unit_cost=unit_cost),
        _Row(T.TRANSFER, arrived, quantity, asset=asset, broker="other", pair=f"{asset} leaves", unit_cost=unit_cost),
    )


def _convert(day: int, euros: str, dollars: str) -> tuple[_Row, _Row]:
    return _Row(T.FX_CONVERSION, day, amount=f"-{euros}", name="euros out"), _Row(T.FX_CONVERSION, day, amount=dollars, currency="USD", pair="euros out")


#: 5 000 paid for A, which closes at 98 and then climbs.
FROM_ZERO = _Book([_deposit(0, "5000"), _buy(0, "A", "49", "4900"), _fee(0, "-5", charge_of="purchase")], {"A": _climbing(0, 12, 98)})
EMPTIED_THEN_FILLED = _Book([_deposit(0, "1000"), _buy(0, "A", "10", "1000"), _Row(T.SELL, 2, "-10", "1030", "A"), _Row(T.WITHDRAWAL, 3, amount="-1030"), _deposit(6, "5000"), _buy(6, "A", "50", "5000", name="again")], {"A": {0: 100, 1: 101, 2: 103, **{day: 92 + day for day in range(6, 13)}}})
FREE_COSTS = _Book([_deposit(0, "50"), _deposit(2, "5000"), _buy(2, "A", "49", "4900"), _fee(2, "-5"), _fee(5, "-7"), _Row(T.TAX, 7, amount="-9"), _deposit(7, "300")], {"A": _climbing(0, 12, 99)})
#: 10 A bought at «main», 4 of them on their way to «other» on days 4, 5 and 6; «other» has 500 in cash.
IN_TRANSIT = _Book([_deposit(0, "1500"), _buy(0, "A", "10", "1000"), _deposit(1, "500", broker="other"), *_transfer("A", "4", 4, 7)], {"A": _climbing(0, 12)})
IN_DOLLARS = _Book([_deposit(0, "3000"), *_convert(1, "2000", "3900"), _buy(1, "U", "30", "3000", currency="USD")], {"U": {day: 100 + day for day in range(13)}}, currencies={"U": "USD"}, usd_per_eur="2")
#: 1 000 paid in and 2 000 of A bought: worth -200 on days 2 and 3, 200 again on day 4.
IN_DEBT = _Book([_deposit(0, "1000"), _buy(0, "A", "20", "2000")], {"A": {0: 100, 1: 90, 2: 40, 3: 41, **_climbing(4, 12, 56)}})

#: The same debt on the first day: 1 000 paid in, 2 000 of A bought at 100, closing at 40.
IN_DEBT_AT_ONCE = _Book([_deposit(0, "1000"), _buy(0, "A", "20", "2000")], {"A": {0: 40, **_climbing(1, 12, 56)}})

#: A bit of everything on two brokers. A: a linked fee, a dividend and its tax, 4 units in transit on days 4 to 6, a sale
#: with a fee, a reward, units brought in at a cost of 90, a 2:1 split, 2 units lost. B, in dollars: bought after a
#: conversion that costs 50, the rate moves on day 6, a cost of its own, sold on day 12.
STORY = _Book(
    [
        _deposit(0, "10000"),
        _buy(0, "A", "10", "1000"),
        _fee(0, "-5", charge_of="purchase"),
        _fee(1, "-3"),
        _deposit(1, "800", broker="other"),
        *_convert(2, "2000", "3900"),
        _buy(2, "B", "39", "3900", name="dollars spent", currency="USD"),
        _Row(T.DIVIDEND, 3, amount="20", asset="A", name="dividend"),
        _Row(T.TAX, 3, amount="-5", charge_of="dividend"),
        *_transfer("A", "4", 4, 7),
        _Row(T.SELL, 8, "-3", "330", "A", name="sale"),
        _fee(8, "-2", charge_of="sale"),
        _Row(T.REWARD, 9, "1", asset="A", broker="other", unit_cost="109"),
        _Row(T.ADJUSTMENT, 9, "2", asset="A", broker="other", unit_cost="90"),
        _Row(T.ADJUSTMENT, 10, "3", asset="A", split=True),
        _Row(T.ADJUSTMENT, 10, "7", asset="A", broker="other", split=True),
        _Row(T.ADJUSTMENT, 11, "-2", asset="A", broker="other"),
        _fee(11, "-4", asset="B"),
        _Row(T.SELL, 12, "-39", "2100", "B"),
        _Row(T.INTEREST, 13, amount="7"),
        _Row(T.WITHDRAWAL, 13, amount="-1000"),
    ],
    {"A": {0: 99, 1: 101, 2: 104, 3: 103, 4: 105, 5: 108, 6: 106, 7: 107, 8: 110, 9: 109, 10: 55, 11: 56, 12: 54, 13: 57}, "B": {2: 102, 5: 104, 8: 103, 11: 105}},
    currencies={"B": "USD"},
    usd_per_eur="2",
    split_ratio={"A": (10, "2")},
)
STORY_RATES = {6: "2.1", 9: "1.9"}
#: What STORY's P&L owes to no asset: a cost that names none, the loss on the conversion (3 900 dollars, paid 2 000, are
#: worth 1 950) and the interest on the cash.
STORY_OUTSIDE = {1: "-3", 2: "-50", 13: "7"}


@pytest.mark.asyncio
@pytest.mark.parametrize("start", [None, -30, 0, 5], ids=["no-start", "before-the-history", "first-day", "day-5"])
@pytest.mark.parametrize(
    ("book", "broker"),
    [
        pytest.param(FROM_ZERO, None, id="from-zero"),
        pytest.param(EMPTIED_THEN_FILLED, None, id="emptied-then-filled"),
        pytest.param(FREE_COSTS, None, id="costs-without-a-link"),
        pytest.param(IN_TRANSIT, None, id="units-in-transit"),
        pytest.param(IN_TRANSIT, "main", id="units-in-transit-the-sender"),
        pytest.param(IN_TRANSIT, "other", id="units-in-transit-the-receiver"),
        pytest.param(IN_DOLLARS, None, id="in-dollars"),
        pytest.param(IN_DEBT, None, id="in-debt"),
        pytest.param(IN_DEBT_AT_ONCE, None, id="in-debt-from-the-first-day"),
        pytest.param(STORY, None, id="story"),
        pytest.param(STORY, "main", id="story-main"),
        pytest.param(STORY, "other", id="story-other"),
    ],
)
async def test_the_whole_scope_reads_the_twrr_of_the_report_every_day(tmp_path, book, broker, start):
    last_day = 13 if book is STORY else 12
    async with _stored(tmp_path, book) as stored:
        if book.usd_per_eur:
            await _add_rates(stored, STORY_RATES)
        report = await _report(stored, start, last_day, broker)
        steps = _series(stored, await _run(stored, last_day, broker), start=start)

    first = (report.history[0].date - START).days
    assert steps[0].date == report.history[0].date and steps[-1].through == _day(last_day)
    assert not any(step.opens_from_zero for step in steps[1:]), "only the first step opens the series"
    shown = {day: _step_on(report, day).twrr for day in range(first, last_day + 1)}
    assert any(shown.values()), "precondition: the report has returns"
    for day, twrr in shown.items():
        state, _period, cumulative = _on(steps, day)
        if twrr is None:
            assert (state, cumulative) == (EMPTY, None), day
        elif state is EMPTY and day > first:  # emptied: the report stands still at the return of the last day with one
            assert _step_on(report, day).nav_value.amount == 0 and cumulative is None and twrr == shown[day - 1], day
        else:
            assert cumulative is not None and abs(cumulative - twrr) <= REPORT_ROUNDING, (day, twrr, cumulative)


#: 10 A bought for 1 000, all there is, and worth 1 010 on the eve of day 3.
ALL_IN = (_deposit(0, "1000"), _buy(0, "A", "10", "1000"))
TO_101 = {0: 100, 1: 101}
SOLD_OUT = (*ALL_IN, _Row(T.SELL, 3, "-10", "980", "A"), _Row(T.WITHDRAWAL, 3, amount="-980"))


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("rows", "broker", "shown", "measured"),
    [
        # What the report shows on days 2 to 7, and the days on which the perimeter has a return
        pytest.param(SOLD_OUT, None, ("0.01", *["-0.02"] * 5), range(4), id="sold-and-withdrawn"),
        pytest.param((*ALL_IN, _Row(T.SELL, 3, "-10", "980", "A"), _Row(T.WITHDRAWAL, 5, amount="-980")), None, ("0.01", *["-0.02"] * 5), range(6), id="sold-and-withdrawn-later"),
        pytest.param((*ALL_IN, *_transfer("A", "10", 3, 3)), "main", ("0.01", *["0.01"] * 5), range(4), id="moved-to-another-broker"),
        pytest.param((*SOLD_OUT, _deposit(6, "500")), None, ("0.01", *["-0.02"] * 5), (0, 1, 2, 3, 6, 7), id="refilled"),
        pytest.param((*SOLD_OUT, _deposit(4, "500")), None, ("0.01", *["-0.02"] * 5), range(8), id="refilled-the-day-after"),
        # 500 of the 1 000 out, and the units that cost the other 500 gone for nothing
        pytest.param((_deposit(0, "1000"), _buy(0, "A", "5", "500"), _Row(T.WITHDRAWAL, 3, amount="-500"), _Row(T.ADJUSTMENT, 3, "-5", asset="A")), None, ("0.005", *["-0.5"] * 5), range(4), id="lost-in-part"),
        pytest.param((*ALL_IN, _Row(T.ADJUSTMENT, 3, "-10", asset="A")), None, ("0.01", *[None] * 5), range(3), id="all-lost"),
        pytest.param((*ALL_IN, _Row(T.ADJUSTMENT, 3, "-10", asset="A"), _fee(4, "-20"), _deposit(6, "20")), None, ("0.01", *[None] * 5), range(3), id="all-lost-then-a-debt-paid-back"),
        pytest.param((*SOLD_OUT, _fee(5, "-20"), _deposit(6, "20")), None, ("0.01", "-0.02", "-0.02", None, None, None), range(4), id="emptied-then-a-debt-paid-back"),
        pytest.param((*ALL_IN, _Row(T.SELL, 3, "-10", "980", "A"), _Row(T.WITHDRAWAL, 3, amount="-1000"), _deposit(5, "20")), None, ("0.01", *[None] * 5), range(3), id="more-out-than-there-was"),
    ],
)
async def test_a_perimeter_emptied_to_zero_has_the_return_of_its_last_day(tmp_path, rows, broker, shown, measured):
    """The report and the perimeter say the same of the day the value went to exactly nothing. After it the report stands
    still until money returns, and the perimeter has no more days. A debt, or a total loss, is no such day."""
    async with _stored(tmp_path, _Book(list(rows), {"A": TO_101})) as stored:
        report = await _report(stored, None, 7, broker)
        steps = _series(stored, await _run(stored, 7, broker))
    twrr = [_step_on(report, day).twrr for day in range(2, 8)]
    expected = [None if value is None else D(value) for value in shown]
    assert [value is None for value in twrr] == [value is None for value in expected]
    assert all(value is None or abs(value - wanted) <= D("0.000005") for value, wanted in zip(twrr, expected, strict=True)), twrr
    assert report.summary.twrr_percent == twrr[-1], "the card is the line's last point"
    assert [day for day in range(8) if _on(steps, day)[0] is MEASURED] == list(measured)
    for day in measured:
        assert abs(_on(steps, day)[2] - (_step_on(report, day).twrr)) <= REPORT_ROUNDING, day


@pytest.mark.asyncio
async def test_units_moved_to_another_broker_leave_the_whole_as_it_was(tmp_path):
    """One broker is emptied and the other filled at the market's price: for the two together that day is a day like any other."""
    twrr = []
    for rows in (ALL_IN, (*ALL_IN, *_transfer("A", "10", 3, 3))):
        async with _stored(tmp_path, _Book(list(rows), {"A": TO_101 | {5: 103}})) as stored:
            report = await _report(stored, None, 7)
            assert not any(step.emptied for step in _series(stored, await _run(stored, 7)))
            twrr.append([_step_on(report, day).twrr for day in range(2, 8)])
    assert twrr[0] == twrr[1] and twrr[0][-1] == D("0.03")


@pytest.mark.asyncio
async def test_a_period_that_opens_on_nothing_and_is_filled_later_starts_there(tmp_path):
    """Emptied on day 3, opened on day 4, 500 put in on day 6: no return before the money, and none of the old one after it."""
    async with _stored(tmp_path, _Book([*SOLD_OUT, _deposit(6, "500")], {"A": TO_101})) as stored:
        report = await _report(stored, 4, 7)
    assert [_step_on(report, day).twrr for day in (5, 6, 7)] == [None, 0, 0]
    assert report.summary.twrr_percent == 0


@pytest.mark.asyncio
@pytest.mark.parametrize(("start", "card"), [(2, "-0.029703"), (3, None), (5, None)], ids=["the-eve", "the-day-it-was-emptied", "after-it"])
async def test_a_period_that_opens_on_nothing_has_no_return(tmp_path, start, card):
    """From the eve, 980 of 1 010. A period that opens at the close of the day itself opens on an empty portfolio."""
    async with _stored(tmp_path, _Book(list(SOLD_OUT), {"A": TO_101})) as stored:
        report = await _report(stored, start, 7)
        steps = _series(stored, await _run(stored, 7), start=start)
    assert report.summary.twrr_percent == (None if card is None else D(card))
    assert [step.state for step in steps if step.date > _day(start)] == ([MEASURED, EMPTY] if card else [EMPTY])


@pytest.mark.asyncio
async def test_the_values_are_not_rounded(tmp_path):
    """300 become 301: the report shows 0.003333, the series holds a third."""
    async with _stored(tmp_path, _Book([_deposit(0, "300"), _buy(0, "A", "1", "300")], {"A": {0: 300, 1: 301}})) as stored:
        run = await _run(stored, 1)
        assert (await _report(stored, None, 1)).summary.twrr_percent == D("0.003333")
        for assets in ((), ("A",)):
            _state, period, cumulative = _on(_series(stored, run, *assets), 1)
            assert _is(period, D(1) / 300) and _is(cumulative, D(1) / 300), assets


@pytest.mark.asyncio
async def test_a_run_without_positions_is_refused(tmp_path):
    async with _stored(tmp_path, FROM_ZERO) as stored:
        run = await _run(stored, 3, include_positions=False)
        with pytest.raises(ValueError):
            _series(stored, run, "A")


# =============================================================================
# 2. THE STEPS AND THE PERIOD ASKED FOR
# =============================================================================


@pytest.mark.asyncio
@pytest.mark.parametrize("assets", [(), ("A",), ("B",), ("A", "B")], ids=["whole", "A", "B", "A-and-B"])
async def test_the_steps_follow_each_other_inside_the_dates_asked(tmp_path, assets):
    """The run goes from day 0 to day 13: a wider period stops there."""
    async with _stored(tmp_path, STORY) as stored:
        run = await _run(stored, 13)
        for start, end, first, last in ((None, None, 0, 13), (-30, 40, 0, 13), (3, 11, 3, 11), (6, 6, 6, 6)):
            steps = _series(stored, run, *assets, start=start, end=end)
            assert (steps[0].date, steps[-1].through) == (_day(first), _day(last)), (start, end)
            assert all(step.date <= step.through for step in steps)
            assert all(later.date == step.through + timedelta(days=1) for step, later in zip(steps, steps[1:], strict=False)), (start, end)


@pytest.mark.asyncio
@pytest.mark.parametrize("assets", [(), ("A",), ("B",), ("A", "B")], ids=["whole", "A", "B", "A-and-B"])
async def test_a_series_can_start_before_the_period(tmp_path, assets):
    """The same days have the same returns whichever day the series is asked from; only what they are compounded on moves."""
    async with _stored(tmp_path, STORY) as stored:
        await _add_rates(stored, STORY_RATES)
        run = await _run(stored, 13)
        long = _series(stored, run, *assets)
        assert len({_on(long, day)[1] for day in range(1, 14)} - {None, ZERO}) > 5, "precondition: the days have returns"
        for start in (0, 3, 5, 9):
            short = _series(stored, run, *assets, start=start)
            assert short[0].cumulative == (_on(long, 0)[2] if start == 0 else 0), start
            for day in range(start + 1, 14):
                assert _on(short, day)[0] is _on(long, day)[0], (start, day)
                assert _on(short, day)[1] == _on(long, day)[1], (start, day)
            at_start, at_end = _on(long, start), _on(long, 11)
            if at_start[0] is MEASURED and start:
                assert _is(_on(short, 11)[2], (1 + at_end[2]) / (1 + at_start[2]) - 1), start


@pytest.mark.asyncio
async def test_a_slice_bought_inside_the_period_starts_empty(tmp_path):
    """10 A paid 100 on day 3, which close at 98: before it nothing, with a cumulative return of 0, then -2 % from the
    price paid. Asked from that very day, the first step is the purchase."""
    book = _Book([_deposit(0, "5000"), _buy(3, "A", "10", "1000")], {"A": {3: 98, 4: 98, 5: 99}})
    async with _stored(tmp_path, book) as stored:
        run = await _run(stored, 5)
        assert [_value(stored, run, day, "A") for day in (2, 3, 5)] == [0, 980, 990]
        for start in (None, 1):
            steps = _series(stored, run, "A", start=start)
            assert (steps[0].state, steps[0].cumulative) == (EMPTY, 0)
            assert _on(steps, 2) == (EMPTY, None, None)
        for start in (None, 1, 3):
            steps = _series(stored, run, "A", start=start)
            state, period, cumulative = _on(steps, 3)
            assert state is MEASURED and _is(period, "-0.02") and _is(cumulative, "-0.02"), start
            assert _is(_on(steps, 5)[2], "-0.01"), start
            assert [step.opens_from_zero for step in steps] == [start == 3, *[False] * (len(steps) - 1)], start


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("close", "opening"),
    [
        pytest.param(100, [(0, 3, MEASURED, 0)], id="worth-something"),
        # Worth -200 on days 0 to 3: the level 0 is that of the first day alone
        pytest.param(40, [(0, 0, EMPTY, 0), (1, 3, EMPTY, None)], id="in-debt"),
    ],
)
async def test_only_the_first_step_opens_from_zero(tmp_path, close, opening):
    """1 000 paid in and 2 000 of A bought on day 0, nothing new until day 4. A series that starts on day 2 opens on what
    was already there."""
    async with _stored(tmp_path, _Book([_deposit(0, "1000"), _buy(0, "A", "20", "2000")], {"A": {0: close, 4: 101}})) as stored:
        run = await _run(stored, 4)
        steps, later = _series(stored, run), _series(stored, run, start=2)
    assert [(step.date, step.through, step.state, step.cumulative) for step in steps[:-1]] == [(_day(first), _day(last), state, level) for first, last, state, level in opening]
    assert [step.opens_from_zero for step in steps] == [True, *[False] * len(opening)]
    assert later[0].date == _day(2) and later[0].cumulative == 0
    assert not any(step.opens_from_zero for step in later)


@pytest.mark.asyncio
@pytest.mark.parametrize(("sold_for", "that_day", "after"), [("1100", "0.1", "0.078"), ("900", "-0.1", "-0.118")], ids=["above-the-close", "below-it"])
async def test_a_slice_emptied_and_filled_again_compounds_across_the_hole(tmp_path, sold_for, that_day, after):
    """Sold whole at 110, or at 90 (+10 % or -10 %, on that very day), bought again three days later at 100 with a close at 98 (-2 %)."""
    book = _Book([_deposit(0, "5000"), _buy(0, "A", "10", "1000"), _Row(T.SELL, 2, "-10", sold_for, "A"), _buy(5, "A", "5", "500", name="again")], {"A": {0: 100, 1: 100, 2: 108, 5: 98}})
    async with _stored(tmp_path, book) as stored:
        run = await _run(stored, 6)
        assert [_value(stored, run, day, "A") for day in (1, 2, 4, 5)] == [1000, 0, 0, 490]
        steps = _series(stored, run, "A")
    state, period, cumulative = _on(steps, 2)
    assert state is MEASURED and _is(period, that_day) and _is(cumulative, that_day)
    assert [_on(steps, day) for day in (3, 4)] == [(EMPTY, None, None)] * 2
    state, period, cumulative = _on(steps, 5)
    assert state is MEASURED and _is(period, "-0.02") and _is(cumulative, after)
    assert _on(steps, 6)[1] == 0 and _is(_on(steps, 6)[2], after)


# =============================================================================
# 3. THE MONEY OF A SLICE
# =============================================================================


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("assets", "bought", "v1", "money"),
    [
        pytest.param(("A", "B"), _buy(1, "B", "10", "500"), "1520", "500", id="another-asset-of-the-slice"),
        pytest.param(("A",), _buy(1, "A", "5", "510"), "1530", "510", id="more-of-the-same"),
    ],
)
async def test_a_slice_series_ignores_a_purchase_paid_from_outside(tmp_path, assets, bought, v1, money):
    """1 000 that make +2 %, and a purchase at the close with the portfolio's cash: +2 %."""
    async with _stored(tmp_path, _Book([*HELD, bought], {**RISES, "B": {1: 50}})) as stored:
        run = await _run(stored, 1)
        assert (_value(stored, run, 0, *assets), _value(stored, run, 1, *assets)) == (D("1000"), D(v1))
        steps = _series(stored, run, *assets)
        assert _is(_on(steps, 1)[1], "0.02") and _is(_on(steps, 1)[2], "0.02")
        assert _money(stored, run, 1, *assets) == (D(money), ZERO)


@pytest.mark.asyncio
async def test_a_slice_of_everything_matches_a_portfolio_without_cash(tmp_path):
    """Every deposit is spent and every proceeds withdrawn the same day, and every cost has an asset: the slice of all the
    assets and the portfolio are one series, the days with new money, fees, income and sales included."""
    rows = [
        _deposit(0, "1005"),
        _buy(0, "A", "10", "1000", name="first"),
        _fee(0, "-5", charge_of="first"),
        _deposit(2, "504"),
        _buy(2, "B", "10", "500", name="second"),
        _fee(2, "-4", charge_of="second"),
        _Row(T.DIVIDEND, 3, amount="20", asset="A", name="dividend"),
        _Row(T.TAX, 3, amount="-5", charge_of="dividend"),
        _Row(T.WITHDRAWAL, 3, amount="-15"),
        _Row(T.SELL, 5, "-4", "420", "A", name="sale"),
        _fee(5, "-3", charge_of="sale"),
        _Row(T.WITHDRAWAL, 5, amount="-417"),
        _deposit(6, "2"),
        _fee(6, "-2", asset="B"),
    ]
    async with _stored(tmp_path, _Book(rows, {"A": {0: 98, 1: 101, 2: 103, 3: 102, 5: 104, 6: 105}, "B": {2: 49, 4: 52, 6: 51}})) as stored:
        run = await _run(stored, 7)
        assert [run.daily_states.state_on(_day(day)).cash_value for day in range(8)] == [ZERO] * 8, "precondition: no cash at the end of any day"
        whole, everything = _series(stored, run), _series(stored, run, "A", "B")
    assert len({_on(whole, day)[1] for day in range(8)}) == 8, "precondition: seven different returns, and a day without"
    for day in range(8):
        (state, period, cumulative), (all_state, all_period, all_cumulative) = _on(whole, day), _on(everything, day)
        assert state is all_state is MEASURED, day
        assert abs(period - all_period) <= SAME and abs(cumulative - all_cumulative) <= SAME, day


#: 9 900 dollars bought with 5 000 euros are worth 4 950: the 50 lost belong to no asset.
DOLLARS_FOR_MORE = _Book([_deposit(0, "20000"), *_convert(1, "5000", "9900"), _buy(0, "A", "10", "500"), _buy(1, "A", "99", "9900", name="more", currency="USD")], FLAT, currencies={"A": "USD"}, usd_per_eur="2")
#: The day A splits 2:1: 5 bought at the old price of 100, and every unit doubled.
BOUGHT_THEN_SPLIT = _Book([*HELD, _buy(1, "A", "5", "500"), _Row(T.ADJUSTMENT, 1, "15", asset="A", split=True)], {"A": {0: 100, 1: 51}}, split_ratio={"A": (1, "2")})
#: 40 bought at 100 beside 10 held, then 20 sold at the close of 98: the 10 old ones and 10 of the new.
SOLD_IN_PART = _Book([*HELD, _buy(1, "A", "40", "4000"), _Row(T.SELL, 1, "-20", "1960", "A", name="sale"), _fee(1, "-5", charge_of="sale")], FALLS)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("book", "v0", "v1", "money", "gain", "expected"),
    [
        # 5 bought at yesterday's 100, now 102
        pytest.param(_Book([*HELD, _buy(1, "A", "5", "500")], RISES), "1000", "1530", "500", "10", "0.0267105", id="bought-below-the-close"),
        # 100 bought at 100 beside 10 held, now 98: on the 11 000 of both, not on the 1 000
        pytest.param(_Book([*HELD, _buy(1, "A", "100", "10000")], FALLS), "1000", "10780", "10000", "-200", "-0.0378506", id="a-large-purchase-beside-a-small-holding"),
        # The 10 held go first, then 50 of the 100 new: those count at the 97 they were sold at, the other 50 at the close
        pytest.param(_Book([*HELD, _buy(1, "A", "100", "10000"), _Row(T.SELL, 1, "-60", "5820", "A")], FALLS), "1000", "4900", "4180", "-250", "-0.0770874", id="bought-and-sold-in-a-day-below-the-close"),
        # 1 bought and 5 sold at 100: more money out than in, so what was there explains the day
        pytest.param(_Book([*HELD, _buy(1, "A", "1", "100"), _Row(T.SELL, 1, "-5", "500", "A")], FALLS), "1000", "588", "-400", "-2", "-0.012", id="more-sold-than-bought"),
        pytest.param(_Book([*HELD, _Row(T.SELL, 1, "-5", "525", "A")], FLAT), "1000", "500", "-525", "0", "0.025", id="sold-above-the-close"),
        # Old units sold: the fee is money the slice cost, on the 1 000 that were there
        pytest.param(_Book([*HELD, _Row(T.SELL, 1, "-5", "510", "A", name="sale"), _fee(1, "-5", charge_of="sale")], RISES), "1000", "510", "-505", "0", "0.015", id="fee-of-a-sale"),
        # 10 of the 20 sold were bought that day: 2.5 of the fee joins their loss of 80
        pytest.param(SOLD_IN_PART, "1000", "2940", "2045", "-82.5", "-0.0491811", id="fee-of-a-sale-of-units-bought-that-day"),
        pytest.param(_Book([*HELD, _Row(T.DIVIDEND, 1, amount="20", asset="A")], FALLS), "1000", "980", "-20", "0", "0", id="dividend"),
        pytest.param(_Book([*HELD, _Row(T.INTEREST, 1, amount="20", asset="A")], FALLS), "1000", "980", "-20", "0", "0", id="interest-of-the-asset"),
        pytest.param(_Book([*HELD, _Row(T.DIVIDEND, 1, amount="20", asset="A", name="dividend"), _Row(T.TAX, 1, amount="-5", charge_of="dividend")], FALLS), "1000", "980", "-15", "0", "-0.005", id="tax-of-a-dividend"),
        # Linked to a purchase of the day before: not a cost of new money, so whole on the 1 000
        pytest.param(_Book([*HELD, _fee(1, "-5", charge_of="first purchase")], FLAT), "1000", "1000", "5", "0", "-0.005", id="fee-of-a-purchase-of-another-day"),
        # Linked to nothing, but A's: 1 000 / 1 005 - 1
        pytest.param(_Book([*HELD, _fee(1, "-5", asset="A")], FLAT), "1000", "1000", "5", "-5", "-0.0049751", id="fee-of-the-asset-alone"),
        pytest.param(_Book([*HELD, _Row(T.TAX, 1, amount="-5", asset="A")], FLAT), "1000", "1000", "5", "-5", "-0.0049751", id="tax-of-the-asset-alone"),
        pytest.param(_Book([*HELD, _fee(1, "5", asset="A")], FLAT), "1000", "1000", "-5", "5", "0.005", id="fee-given-back"),
        pytest.param(_Book([*HELD, _fee(1, "-5"), _Row(T.INTEREST, 1, amount="9")], FALLS), "1000", "980", "0", "0", "-0.02", id="cost-and-interest-of-no-asset"),
        pytest.param(_Book([*HELD, _Row(T.REWARD, 1, "1", asset="A", unit_cost="100")], FLAT), "1000", "1100", "0", "0", "0.1", id="reward"),
        pytest.param(_Book([*HELD, _Row(T.ADJUSTMENT, 1, "10", asset="A", split=True)], {"A": {0: 100, 1: 51}}, split_ratio={"A": (1, "2")}), "1000", "1020", "0", "0", "0.02", id="split"),
        # As bought-below-the-close: the 5 are 10 units at 51
        pytest.param(BOUGHT_THEN_SPLIT, "1000", "1530", "500", "10", "0.0267105", id="split-of-units-bought-that-day"),
        # In at what they are declared to cost, never in the purchase gain
        pytest.param(_Book([*HELD, _Row(T.ADJUSTMENT, 1, "10", asset="A", unit_cost="90")], FLAT), "1000", "2000", "900", "0", "0.1", id="adjustment-in"),
        # The same 90 euros, declared as 180 dollars at 2 a euro
        pytest.param(_Book([*HELD, _Row(T.ADJUSTMENT, 1, "10", asset="A", unit_cost="180", unit_cost_currency="USD")], FLAT, usd_per_eur="2"), "1000", "2000", "900", "0", "0.1", id="adjustment-in-at-a-cost-in-dollars"),
        # Units nobody paid for, like a reward
        pytest.param(_Book([*HELD, _Row(T.ADJUSTMENT, 1, "10", asset="A")], FLAT), "1000", "2000", "0", "0", "1", id="adjustment-in-without-a-cost"),
        pytest.param(_Book([*HELD, _Row(T.ADJUSTMENT, 1, "-2", asset="A")], FLAT), "1000", "800", "0", "0", "-0.2", id="adjustment-out"),
        pytest.param(DOLLARS_FOR_MORE, "500", "5450", "4950", "0", "0", id="slip-of-a-conversion"),
    ],
)
async def test_what_the_slice_pays_and_what_it_gains(tmp_path, book, v0, v1, money, gain, expected):
    """The slice of A on day 1. ``expected`` is cut to seven decimals: the exact value is the rule's, by hand."""
    exact = _by_hand(v0, v1, money, gain)
    assert abs(exact - D(expected)) < D("1e-7"), "precondition: the literal and the rule agree"
    async with _stored(tmp_path, book) as stored:
        run = await _run(stored, 1)
        assert (_value(stored, run, 0, "A"), _value(stored, run, 1, "A")) == (D(v0), D(v1)), "precondition: the values of the two days"
        state, period, _cumulative = _on(_series(stored, run, "A"), 1)
        assert state is MEASURED and _is(period, exact), (period, exact)
        assert _money(stored, run, 1, "A") == (D(money), D(gain))


@pytest.mark.asyncio
async def test_a_cost_stored_on_units_that_go_away_is_not_read(tmp_path):
    """2 of 10 A taken out by an ADJUSTMENT that carries a cost, in a currency without a rate: units lost, no money, and no
    rate asked for."""
    async with _stored(tmp_path, _Book([*HELD, _Row(T.ADJUSTMENT, 1, "-2", asset="A", unit_cost="90", unit_cost_currency="CHF")], FLAT)) as stored:
        run = await _run(stored, 1)
        assert not run.missing_fx
        assert _money(stored, run, 1, "A") == (ZERO, ZERO)
        state, period, _cumulative = _on(_series(stored, run, "A"), 1)
        assert state is MEASURED and _is(period, "-0.2")


@pytest.mark.asyncio
async def test_a_large_purchase_does_not_magnify_its_fee_on_a_small_slice(tmp_path):
    """50 of B, then 5 000 more at the close with a fee of 5: -5 / 5 055, not -5 / 50. On a slice that starts with that
    purchase, 5 000 / 5 005 - 1."""
    rows = [_deposit(0, "20000"), _buy(0, "B", "1", "50", name="small"), _buy(1, "B", "100", "5000"), _fee(1, "-5", charge_of="purchase"), _buy(1, "C", "100", "5000", name="new"), _fee(1, "-5", charge_of="new")]
    async with _stored(tmp_path, _Book(rows, {"B": {0: 50, 1: 50}, "C": {1: 50}})) as stored:
        run = await _run(stored, 1)
        assert [_value(stored, run, day, asset) for asset in "BC" for day in (0, 1)] == [50, 5050, 0, 5000]
        assert _is(_on(_series(stored, run, "B"), 1)[1], D(-5) / 5055)
        for start in (None, 1):
            assert _is(_on(_series(stored, run, "C", start=start), 1)[2], D(5000) / 5005 - 1), start


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("paid", "currency", "sold", "sale_currency", "money"),
    [
        # 1 000 dollars at 2 a euro
        pytest.param("1000", "USD", "660", "USD", "500", id="bought-and-sold-in-dollars"),
        pytest.param("500", "EUR", "660", "USD", "500", id="bought-in-euros-sold-in-dollars"),
        pytest.param("1000", "USD", "412.5", "EUR", "500", id="bought-in-dollars-sold-in-euros"),
    ],
)
async def test_a_trade_counts_at_the_rate_of_its_own_day(tmp_path, paid, currency, sold, sale_currency, money):
    """10 U worth 500 euros. On day 2 a euro buys 1.6 dollars and 6 U go for 660 dollars, 412.5 euros, not the 330 of the
    day they were bought; the 4 left, at 110 dollars, are worth 275: (275 + 412.5) / 500 - 1. The rate of day 3, 1.1, says
    nothing about them."""
    book = _Book([_deposit(0, "5000"), _buy(0, "U", "10", paid, currency=currency), _Row(T.SELL, 2, "-6", sold, "U", currency=sale_currency)], {"U": {0: 100, 2: 110, 3: 110}}, currencies={"U": "USD"}, usd_per_eur="2")
    async with _stored(tmp_path, book) as stored:
        await _add_rates(stored, {2: "1.6", 3: "1.1"})
        run = await _run(stored, 3)
        assert (_value(stored, run, 1, "U"), _value(stored, run, 2, "U")) == (D("500"), D("275"))
        assert (_money(stored, run, 0, "U")[0], _money(stored, run, 2, "U")[0]) == (D(money), D("-412.5"))
        assert _is(_on(_series(stored, run, "U"), 2)[1], "0.375")


@pytest.mark.asyncio
async def test_a_cost_that_names_an_asset_is_not_its_parents(tmp_path):
    """A fee linked to the purchase of B but filed under A is A's."""
    async with _stored(tmp_path, _Book([*HELD, _buy(1, "B", "10", "500"), _fee(1, "-5", asset="A", charge_of="purchase")], {**FLAT, "B": {1: 50}})) as stored:
        run = await _run(stored, 1)
        assert (_money(stored, run, 1, "A")[0], _money(stored, run, 1, "B")[0]) == (D("5"), D("500"))


@pytest.mark.asyncio
async def test_a_slice_of_two_assets_is_measured_as_one(tmp_path):
    """A 1 000 -> 980 and pays 20; 10 more B, 50 each, for 490, beside 500 of them: one value, one flow, one gain."""
    rows = [*HELD, _buy(0, "B", "10", "500", name="B"), _Row(T.DIVIDEND, 1, amount="20", asset="A"), _buy(1, "B", "10", "490", name="more B")]
    async with _stored(tmp_path, _Book(rows, {**FALLS, "B": {0: 50, 1: 50}})) as stored:
        run = await _run(stored, 1)
        assert (_value(stored, run, 0, "A", "B"), _value(stored, run, 1, "A", "B")) == (D("1500"), D("1980"))
        assert _is(_on(_series(stored, run, "A", "B"), 1)[1], _by_hand("1500", "1980", "470", "10"))


@pytest.mark.asyncio
async def test_a_share_of_the_broker_does_not_change_the_returns(tmp_path):
    """Half of everything: the same returns on half the money."""
    async with _stored(tmp_path, _Book(SOLD_IN_PART.rows, FALLS, share="0.5")) as stored:
        run = await _run(stored, 1)
        assert (_value(stored, run, 0, "A"), _value(stored, run, 1, "A")) == (D("500"), D("1470"))
        assert _is(_on(_series(stored, run, "A"), 1)[1], _by_hand("1000", "2940", "2045", "-82.5"))
        assert _money(stored, run, 1, "A") == (D("1022.5"), D("-41.25"))


# =============================================================================
# 4. FROM ONE BROKER TO ANOTHER
# =============================================================================

#: 10 A at «main» and 10 at «other»; 4 of the first move on the day A falls to 98. Their stated cost is 60.
MOVED = _Book([*HELD, _deposit(0, "1000", broker="other"), _buy(0, "A", "10", "1000", name="at other", broker="other"), *_transfer("A", "4", 1, 1, unit_cost="60")], FALLS)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("broker", "v0", "v1", "money"),
    [
        pytest.param("other", "1000", "1372", "392", id="received"),
        pytest.param("main", "1000", "588", "-392", id="sent"),
        pytest.param(None, "2000", "1960", "0", id="inside-the-scope"),
    ],
)
async def test_units_from_outside_the_scope_count_at_their_value_of_the_day(tmp_path, broker, v0, v1, money):
    """4 * 98 = 392, whatever they cost: the slice makes -2 % at each broker, and in the two together no money moves."""
    async with _stored(tmp_path, MOVED) as stored:
        run = await _run(stored, 1, broker)
        assert (_value(stored, run, 0, "A"), _value(stored, run, 1, "A")) == (D(v0), D(v1))
        assert _is(_on(_series(stored, run, "A"), 1)[1], "-0.02")
        assert _money(stored, run, 1, "A") == (D(money), ZERO)


@pytest.mark.asyncio
@pytest.mark.parametrize("moved", ["4", "10"], ids=["in-part", "whole"])
async def test_units_in_transit_stay_in_the_slice(tmp_path, moved):
    """Out of «main» on day 2, at «other» on day 5: the slice makes what A makes every day, never empty."""
    book = _Book([*HELD, _deposit(0, "10", broker="other"), *_transfer("A", moved, 2, 5)], {"A": _climbing(0, 6)})
    async with _stored(tmp_path, book) as stored:
        run = await _run(stored, 6)
        assert [_value(stored, run, day, "A") for day in (1, 3, 5)] == [1010, (10 - D(moved)) * 103, 1050], "precondition: on day 3 the units are at no broker"
        steps = _series(stored, run, "A")
    for day in range(1, 7):
        state, period, cumulative = _on(steps, day)
        assert state is MEASURED and _is(period, D(1) / (99 + day)) and _is(cumulative, D(day) / 100), day


@pytest.mark.asyncio
@pytest.mark.parametrize("broker", [None, "main", "other"], ids=["inside-the-scope", "sent", "received"])
async def test_units_never_quoted_move_at_what_they_cost(tmp_path, broker):
    """10 K at 100 at each broker, not quoted before day 4, at 110; 4 of the first move on day 2. No return until day 4,
    then +10 %, whichever side is asked for."""
    rows = [_deposit(0, "10"), _deposit(0, "10", broker="other"), _Row(T.ADJUSTMENT, 0, "10", asset="K", unit_cost="100"), _Row(T.ADJUSTMENT, 0, "10", asset="K", unit_cost="100", broker="other"), *_transfer("K", "4", 2, 2, unit_cost="100")]
    async with _stored(tmp_path, _Book(rows, {"K": {4: 110}})) as stored:
        run = await _run(stored, 5, broker)
        before, after, money = {None: (2000, 2000, 0), "main": (1000, 600, -400), "other": (1000, 1400, 400)}[broker]
        assert [_value(stored, run, day, "K") for day in (1, 2, 3)] == [before, after, after]
        assert _money(stored, run, 2, "K") == (money, ZERO)
        steps = _series(stored, run, "K")
    assert [_on(steps, day)[::2] for day in range(4)] == [(MEASURED, 0)] * 4
    assert _is(_on(steps, 4)[1], "0.1") and _is(_on(steps, 5)[2], "0.1")


# =============================================================================
# 5. THE DAYS WITHOUT A QUOTE, AND THE DAYS THAT CANNOT BE MEASURED
# =============================================================================


@pytest.mark.asyncio
async def test_the_jump_from_the_cost_to_the_first_quote_is_in_the_return(tmp_path):
    """10 K brought in at a cost of 100, first quoted on day 3 at 110 and on day 4 at 121: nothing for three days, then +10 %
    twice."""
    async with _stored(tmp_path, _Book([_deposit(0, "10"), _Row(T.ADJUSTMENT, 0, "10", asset="K", unit_cost="100")], {"K": {3: 110, 4: 121}})) as stored:
        run = await _run(stored, 4)
        assert [_value(stored, run, day, "K") for day in range(5)] == [1000, 1000, 1000, 1100, 1210]
        steps = _series(stored, run, "K")
    assert [_on(steps, day)[::2] for day in range(3)] == [(MEASURED, 0)] * 3
    assert _is(_on(steps, 3)[1], "0.1") and _is(_on(steps, 4)[1], "0.1") and _is(_on(steps, 4)[2], "0.21")


@pytest.mark.asyncio
@pytest.mark.parametrize("arrival", [_Row(T.ADJUSTMENT, 0, "10", asset="K", unit_cost="100"), _buy(0, "K", "10", "1000")], ids=["brought-in", "bought"])
async def test_an_asset_never_quoted_returns_nothing_and_is_known(tmp_path, arrival):
    """Worth what it cost every day: 0, not unknown."""
    async with _stored(tmp_path, _Book([_deposit(0, "1000"), arrival])) as stored:
        run = await _run(stored, 4)
        assert [_value(stored, run, day, "K") for day in range(5)] == [1000] * 5
        assert [_on(_series(stored, run, "K"), day)[::2] for day in range(5)] == [(MEASURED, 0)] * 5


@pytest.mark.asyncio
async def test_a_sale_during_an_unknown_stretch_counts_on_the_first_known_day(tmp_path):
    """20 A at 100. On day 1 U is bought for 500, without a rate until day 3; on day 2, 10 A go at 100. On day 3 the 10 A left
    are worth 1 030 and U its 500: more money went out than in, 500, so (1 530 + 500 - 2 000) / 2 000, not -23.5 %."""
    book = _Book([_deposit(0, "20000"), _buy(0, "A", "20", "2000", name="a"), _buy(1, "U", "10", "500"), _Row(T.SELL, 2, "-10", "1000", "A")], {"A": {0: 100, 3: 103}, "U": {1: 100}}, currencies={"U": "USD"})
    async with _stored(tmp_path, book) as stored:
        await _add_rates(stored, {3: "2"})
        run = await _run(stored, 3)
        assert (_value(stored, run, 0, "A", "U"), _value(stored, run, 3, "A", "U")) == (2000, 1530)
        steps = _series(stored, run, "A", "U")
    assert [_on(steps, day) for day in (1, 2)] == [(UNKNOWN, None, None)] * 2
    assert _is(_on(steps, 3)[1], "0.015")


@pytest.mark.asyncio
async def test_the_first_known_day_counts_the_whole_unknown_stretch(tmp_path):
    """A makes 1 000 -> 1 010 -> 1 020 -> 1 030. On day 1 U is bought for 500 euros, quoted in dollars with no rate until
    day 3, when its 1 000 dollars are worth 500. The 30 made in between are on all the money of the stretch, 1 500: which
    part made them, and when, is not known. A alone is known every day."""
    book = _Book([*HELD, _buy(1, "U", "10", "500")], {"A": _climbing(0, 5), "U": dict.fromkeys(range(6), 100)}, currencies={"U": "USD"})
    async with _stored(tmp_path, book) as stored:
        await _add_rates(stored, {3: "2"})
        run = await _run(stored, 5)
        assert [_value(stored, run, day, "U") for day in (1, 2, 3)] == [0, 0, 500], "precondition: no value before the rate"
        steps, alone, unknown = _series(stored, run, "A", "U"), _series(stored, run, "A"), _series(stored, run, "U")
    assert [_on(steps, day) for day in (1, 2)] == [(UNKNOWN, None, None)] * 2
    assert [_on(unknown, day)[0] for day in range(1, 6)] == [UNKNOWN, UNKNOWN, MEASURED, MEASURED, MEASURED]
    state, period, cumulative = _on(steps, 3)
    assert state is MEASURED and _is(period, "0.02") and _is(cumulative, "0.02")
    assert _is(_on(steps, 4)[1], D(10) / 1530)
    assert [_on(alone, day)[0] for day in range(6)] == [MEASURED] * 6


@pytest.mark.asyncio
async def test_money_put_in_during_an_unknown_stretch_does_not_magnify_it(tmp_path):
    """50 of A, and 5 000 paid for U on a day without a rate, worth 5 050 when it comes: 5 100 / 5 050 - 1, not 50 / 50."""
    book = _Book([_deposit(0, "20000"), _buy(0, "A", "1", "50"), _buy(1, "U", "101", "5000", name="u")], {"A": {0: 50}, "U": {1: 100}}, currencies={"U": "USD"})
    async with _stored(tmp_path, book) as stored:
        await _add_rates(stored, {3: "2"})
        run = await _run(stored, 3)
        assert (_value(stored, run, 0, "A", "U"), _value(stored, run, 3, "A", "U")) == (50, 5100)
        assert _is(_on(_series(stored, run, "A", "U"), 3)[1], D(5100) / 5050 - 1)


@pytest.mark.asyncio
async def test_a_slice_unknown_from_its_purchase_counts_what_its_money_did(tmp_path):
    """U is bought for 500 euros on day 1, before any dollar rate; on day 3 its 1 100 dollars are worth 550: +10 % for that
    money, since the slice was empty before it. A period that opens while it is unknown has nothing to measure from: it
    starts at 0 on day 3, and day 4 makes 560 / 550 - 1."""
    book = _Book([_deposit(0, "1000"), _buy(1, "U", "10", "500")], {"U": {1: 100, 2: 105, 3: 110, 4: 112}}, currencies={"U": "USD"})
    async with _stored(tmp_path, book) as stored:
        await _add_rates(stored, {3: "2"})
        run = await _run(stored, 4)
        assert [_value(stored, run, day, "U") for day in (2, 3, 4)] == [0, 550, 560], "precondition: no value before the rate"
        from_empty = {start: _series(stored, run, "U", start=start) for start in (None, 0)}
        from_unknown = {start: _series(stored, run, "U", start=start) for start in (1, 2)}
    for start, steps in from_empty.items():
        assert _on(steps, 0) == (EMPTY, None, 0) and _on(steps, 2) == (UNKNOWN, None, None), start
        assert _is(_on(steps, 3)[1], "0.1") and _is(_on(steps, 3)[2], "0.1"), start
        assert _is(_on(steps, 4)[2], "0.12"), start
    for start, steps in from_unknown.items():
        assert _on(steps, 2)[0] is UNKNOWN, start
        assert _on(steps, 3)[0] is MEASURED and _on(steps, 3)[2] == 0, start
        assert _is(_on(steps, 4)[2], D(560) / 550 - 1), start


@pytest.mark.asyncio
async def test_units_in_transit_that_count_for_nothing_make_the_day_unknown(tmp_path):
    """10 K brought in at a cost of 100, not quoted until day 4: held, they are worth that cost; on their way, with no cost
    on the transfer, the engine gives them no value. Not a loss of 1 000: nothing is known until day 4, when they arrive
    and close at 110, and with no money moved K made +10 %. With 5 A paid 500 that very day, at a close of 98, the slice of
    the two follows the rule of a day with new money: 1.1 * 1 590 / 1 600 - 1."""
    rows = [_deposit(0, "1000"), _deposit(0, "10", broker="other"), _Row(T.ADJUSTMENT, 0, "10", asset="K", unit_cost="100"), *_transfer("K", "10", 2, 4), _buy(4, "A", "5", "500")]
    async with _stored(tmp_path, _Book(rows, {"A": {4: 98}, "K": {4: 110}})) as stored:
        run = await _run(stored, 5)
        assert [run.daily_states.state_on(_day(day)).nav_value for day in (1, 3)] == [2010, 1010], "precondition: no value on the way"
        alone, both = _series(stored, run, "K"), _series(stored, run, "K", "A")
    assert [_on(alone, day)[0] for day in range(6)] == [_on(both, day)[0] for day in range(6)] == [MEASURED, MEASURED, UNKNOWN, UNKNOWN, MEASURED, MEASURED]
    assert _is(_on(alone, 4)[1], "0.1") and _is(_on(alone, 4)[2], "0.1")
    assert _is(_on(both, 4)[1], "0.093125") and _is(_on(both, 4)[2], "0.093125")


@pytest.mark.asyncio
async def test_units_in_transit_without_a_value_make_the_day_unknown(tmp_path):
    """10 U on their way on days 2 and 3, quoted in dollars without a rate: at no broker, but not gone."""
    book = _Book([_deposit(0, "1000"), _deposit(0, "10", broker="other"), _buy(0, "U", "10", "500"), *_transfer("U", "10", 2, 4)], {"U": dict.fromkeys(range(6), 100)}, currencies={"U": "USD"})
    async with _stored(tmp_path, book) as stored:
        steps = _series(stored, await _run(stored, 5), "U")
    assert [_on(steps, day)[0] for day in range(6)] == [UNKNOWN] * 6


@pytest.mark.asyncio
async def test_an_open_short_makes_the_slice_unknown_until_it_is_covered(tmp_path):
    """10 A at «main». «other» sells 5 it does not have for 500 on day 2 and buys them back for 495 on day 4: the slice
    keeps 5 on the way from 1 020 to 990. The slice of a short alone is unknown while it is open, then empty."""
    rows = [
        *HELD,
        _deposit(0, "100", broker="other"),
        *(row for asset in ("A", "S") for row in (_Row(T.SELL, 2, "-5", "500", asset, broker="other", name=f"{asset} short"), _buy(4, asset, "5", "495", broker="other", name=f"{asset} back"))),
    ]
    async with _stored(tmp_path, _Book(rows, {"A": {0: 100, 1: 102, 2: 101, 3: 100, 4: 99, 5: 99}, "S": dict.fromkeys(range(6), 100)})) as stored:
        run = await _run(stored, 5)
        assert [_value(stored, run, day, "A") for day in (1, 4)] == [1020, 990]
        steps, short = _series(stored, run, "A"), _series(stored, run, "S")
    assert [_on(steps, day) for day in (2, 3)] == [(UNKNOWN, None, None)] * 2
    expected = (D("990") + 5 - 1020) / 1020
    state, period, cumulative = _on(steps, 4)
    assert state is MEASURED and _is(period, expected) and _is(cumulative, D("1.02") * (1 + expected) - 1)
    assert [_on(short, day)[0] for day in range(1, 6)] == [EMPTY, UNKNOWN, UNKNOWN, EMPTY, EMPTY]


@pytest.mark.asyncio
@pytest.mark.parametrize("quoted", [range(6), (0, 4, 5)], ids=["quoted-every-day", "nothing-else-that-day"])
@pytest.mark.parametrize(
    "movement",
    [
        pytest.param(_buy(2, "A", "1", "100", currency="CHF"), id="purchase"),
        pytest.param(_Row(T.SELL, 2, "-1", "100", "A", currency="CHF"), id="sale"),
        pytest.param(_Row(T.DIVIDEND, 2, amount="20", asset="A", currency="CHF"), id="dividend"),
        pytest.param(_fee(2, "-5", asset="A", currency="CHF"), id="fee"),
    ],
)
async def test_money_without_a_rate_leaves_the_slice_unknown_from_that_day_on(tmp_path, movement, quoted):
    """In francs, with no rate stored. The other asset is measured as before, and so is a period that starts after it."""
    book = _Book([*HELD, _buy(0, "B", "10", "500", name="B"), movement], {"A": {day: 100 + day for day in quoted}, "B": {day: 50 + day for day in quoted}})
    async with _stored(tmp_path, book) as stored:
        run = await _run(stored, 5)
        assert "CHF/EUR" in run.missing_fx, "precondition: the movement has no value in euros"
        slices = {assets: [_on(_series(stored, run, *assets), day)[0] for day in range(6)] for assets in (("A",), ("A", "B"), ("B",))}
        returns = [_on(_series(stored, run, "A"), day)[1] for day in range(1, 6)]
        later = _series(stored, run, "A", start=4)
    assert slices == {("A",): [MEASURED] * 2 + [UNKNOWN] * 4, ("A", "B"): [MEASURED] * 2 + [UNKNOWN] * 4, ("B",): [MEASURED] * 6}
    assert _is(returns[0], "0.01" if 1 in quoted else "0") and returns[1:] == [None] * 4
    assert [_on(later, day)[0] for day in (4, 5)] == [MEASURED] * 2 and _is(_on(later, 5)[2], D(1) / 104)


@pytest.mark.asyncio
@pytest.mark.parametrize("quoted", [True, False], ids=["quoted", "never-quoted"])
async def test_units_brought_in_at_a_cost_without_a_rate_leave_the_slice_unknown(tmp_path, quoted):
    """What came in with them is not known in euros, whatever they are worth."""
    async with _stored(tmp_path, _Book([*HELD, _Row(T.ADJUSTMENT, 2, "10", asset="K", unit_cost="90", unit_cost_currency="CHF")], {**FLAT, "K": {0: 100} if quoted else {}})) as stored:
        run = await _run(stored, 4)
        assert "CHF/EUR" in run.missing_fx, "precondition: the cost has no value in euros"
        assert [_on(_series(stored, run, "K"), day)[0] for day in range(5)] == [EMPTY] * 2 + [UNKNOWN] * 3
        assert [_on(_series(stored, run, "A"), day)[0] for day in range(5)] == [MEASURED] * 5


# =============================================================================
# 6. NOTHING LOST BETWEEN THE SLICES, AND A CALENDAR NEVER WALKED
# =============================================================================


@pytest.mark.asyncio
@pytest.mark.parametrize("share", ["1", "0.5"])
@pytest.mark.parametrize(
    ("book", "last_day", "outside"),
    [
        pytest.param(STORY, 13, STORY_OUTSIDE, id="story"),
        pytest.param(SOLD_IN_PART, 1, {}, id="bought-and-sold-in-a-day"),
        pytest.param(MOVED, 1, {}, id="moved-in-a-day"),
        pytest.param(EMPTIED_THEN_FILLED, 12, {}, id="emptied-then-filled"),
        pytest.param(FREE_COSTS, 12, {2: "-5", 5: "-7", 7: "-9"}, id="costs-without-a-link"),
        pytest.param(DOLLARS_FOR_MORE, 1, {1: "-50"}, id="slip-of-a-conversion"),
    ],
)
async def test_the_slices_add_up_to_the_gain_of_the_run(tmp_path, book, last_day, outside, share):
    """Every day, what the assets' values gained beyond their money is the change of the run's total P&L, less what
    belongs to no asset (``outside``: costs that name none, the slip of a conversion, the interest on the cash)."""
    async with _stored(tmp_path, _Book(book.rows, book.closes, book.currencies, book.usd_per_eur, book.split_ratio, share)) as stored:
        if book is STORY:
            await _add_rates(stored, STORY_RATES)
        run = await _run(stored, last_day)
    value_before = pnl_before = ZERO
    for day in range(last_day + 1):
        state = run.daily_states.state_on(_day(day))
        value = state.market_value + state.in_transit_asset_market_value
        money = sum((row.money for row in run.position_days if row.date == _day(day)), ZERO)
        assert abs((value - value_before - money) - (state.total_pnl - pnl_before - D(outside.get(day, "0")) * D(share))) <= SAME, day
        value_before, pnl_before = value, state.total_pnl
    assert pnl_before != 0, "precondition: the run gained or lost"


class _TooManyStepsError(AssertionError):
    pass


@contextmanager
def _no_more_than(limit: int) -> Iterator[None]:
    """Fails when the Python code run inside goes through more than ``limit`` lines and jumps: a count, not a clock."""
    monitoring, tool = sys.monitoring, next(number for number in (3, 4) if sys.monitoring.get_tool(number) is None)
    done = 0

    def count(*_event) -> None:
        nonlocal done
        done += 1
        if done > limit:
            monitoring.set_events(tool, 0)
            raise _TooManyStepsError(f"more than {limit} lines run")

    monitoring.use_tool_id(tool, "test_perimeter_returns")
    events = monitoring.events.LINE | monitoring.events.JUMP
    try:
        for event in (monitoring.events.LINE, monitoring.events.JUMP):
            monitoring.register_callback(tool, event, count)
        monitoring.set_events(tool, events)
        yield
    finally:
        monitoring.set_events(tool, 0)
        for event in (monitoring.events.LINE, monitoring.events.JUMP):
            monitoring.register_callback(tool, event, None)
        monitoring.free_tool_id(tool)


def test_the_counter_sees_a_walk():
    with pytest.raises(_TooManyStepsError), _no_more_than(100_000):
        assert [START + timedelta(days=number) for number in range(100_001)]


@pytest.mark.asyncio
@pytest.mark.parametrize("assets", [(), ("A",)], ids=["whole", "slice"])
async def test_a_quiet_stretch_of_twenty_centuries_is_not_walked(tmp_path, assets):
    """The typo of the year 1: bought on 0001-01-01, the next quotes in 2025. Under 100 000 lines for 739 000 days."""
    first = (date.min - START).days
    rows = [_deposit(first, "1000"), _buy(first, "A", "10", "1000")]
    async with _stored(tmp_path, _Book(rows, {"A": {first: 100, 0: 110, 1: 121}})) as stored:
        run = await _run(stored, 1)
        with _no_more_than(100_000):
            steps = _series(stored, run, *assets)
    assert steps[0].date == date.min and len(steps) < 10
    assert _on(steps, first // 2)[:2] == (MEASURED, ZERO)
    assert [_is(_on(steps, day)[1], "0.1") for day in (0, 1)] == [True, True]
    assert _is(_on(steps, 1)[2], "0.21")
