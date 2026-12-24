"""The portfolio's track (TJ-B4): where the portfolio, a broker or a slice stands on every instant, read from its own daily returns.

THE JUDGE is today's historical analytics. The point of an instant is what they answer for the period its window covers: the
perimeter's series asked for those days alone (``perimeter_returns``), read on its observation days
(``portfolio_twrr_returns``) and measured by the scalar functions of ``risk/metrics.py``. The books run on the real engine,
with the private SQLite files of ``test_portfolio_twrr_new_money.py``; every number and name is invented.

Pure with respect to the lane: no server, no network, no lane database. The new module and the new analytic are looked up when
a case runs, after it has checked its own premises, so that a missing one fails that case alone.
"""

from __future__ import annotations

import importlib
import math
import random
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import date, timedelta
from decimal import Decimal
from itertools import groupby, pairwise

import pytest
from pydantic import TypeAdapter, ValidationError

from backend.app.schemas.common import DateRangeModel
from backend.app.schemas.prices import FAPriceQueryResult
from backend.app.schemas.risk.outputs import RiskAnalyticOutput
from backend.app.schemas.risk.vocabulary import RiskMode, RiskReturnBasis, RiskScopeKind
from backend.app.services.financial_math.portfolio.engine import PortfolioCalculationEngine
from backend.app.services.financial_math.portfolio.held_spans import asset_held_spans
from backend.app.services.financial_math.portfolio.models import PortfolioCalculationResult
from backend.app.services.financial_math.portfolio.perimeter_returns import PerimeterState, PerimeterStep, perimeter_returns
from backend.app.services.financial_math.portfolio.weights_on_dates import WeightsOnDate, weights_on_dates
from backend.app.services.financial_math.returns import float_price_return, observed_annualization
from backend.app.services.market_series import UnionAssetSeries, prepare_union_calendar_series
from backend.app.services.platform.data_quality_thresholds import RISK_MIN_OBSERVATIONS
from backend.app.services.risk import analytic_helpers, metrics
from backend.app.services.risk.base import RiskUnavailableError
from backend.app.services.risk.results import observation_days, portfolio_twrr_returns
from backend.app.services.risk.trajectory import trajectory_instants
from backend.app.services.risk_plugins.comparison.plugin import _pair_over_primary_spans
from backend.test_scripts.test_services import test_portfolio_twrr_new_money as books
from backend.test_scripts.test_services.test_portfolio_twrr_new_money import _Book, _buy, _day, _deposit, _Row, _Stored, _stored
from backend.test_scripts.test_services.test_risk_rolling_windows import Slice, assert_measures, judged_comparison, judged_positions, judged_ratios, series_of_the_period
from backend.test_scripts.test_services.test_risk_trajectory import END, PUBLISHED, WINTER, Reading, absences, analytic, asset, build, closes, compute, context_of, floats_of
from backend.test_scripts.test_services.test_series_preparation import every_calendar_day, weekdays

# Runs around every test here too
_empty_caches = books._empty_caches

D = Decimal
T = books.T
ONE_DAY = timedelta(days=1)
NO_FULL_WINDOW, UNKNOWN_VALUE, NO_VALUE, TOTAL_LOSS, TOO_FEW = "no_full_window", "unknown_value", "no_value", "total_loss", "too_few_observations"

#: Day 0 is Monday 6 January 2025. The bar goes from day 44 to day 150, one instant a day, and a window has 40 days.
WINDOW, FIRST_INSTANT, LAST_DAY = 40, 44, 150
INSTANTS = [_day(day) for day in range(FIRST_INSTANT, LAST_DAY + 1)]


def module():
    return importlib.import_module("backend.app.services.risk.portfolio_track")


# =============================================================================
# A perimeter on a real engine run, and the judge
# =============================================================================


@dataclass(frozen=True)
class Perimeter:
    """One engine run, the whole scope or a slice of it, and the days its assets are quoted on."""

    run: PortfolioCalculationResult
    quotes: Mapping[int, frozenset[date]]  # of the whole history
    slice_ids: tuple[int, ...] | None = None

    def read(self, start: date | None, end: date | None = None) -> tuple[PerimeterStep, ...]:
        return perimeter_returns(self.run, slice_asset_ids=self.slice_ids, date_from=start, date_to=end or _day(LAST_DAY))

    def observations(self, read_from: date) -> frozenset[date]:
        """The days the returns are read on, over a reading that starts on ``read_from``."""
        last = _day(LAST_DAY)
        held = {asset_id: spans for asset_id, spans in self.held_spans.items() if any(end >= read_from for _start, end in spans)}
        quotes = {asset_id: frozenset(day for day in self.quotes[asset_id] if day >= read_from) for asset_id in held}
        spans = {asset_id: (min(self.quotes[asset_id]), max(self.quotes[asset_id])) for asset_id in held if self.quotes[asset_id]}
        return observation_days(quotes, spans, held, date_from=read_from, date_to=last)

    @property
    def held_spans(self) -> dict[int, tuple[tuple[date, date], ...]]:
        return {asset_id: spans for asset_id, spans in asset_held_spans(self.run).items() if self.slice_ids is None or asset_id in self.slice_ids}

    @property
    def held_quote_days(self) -> frozenset[date]:
        return frozenset(day for asset_id, spans in self.held_spans.items() for day in self.quotes[asset_id] if any(start <= day <= end for start, end in spans))

    @property
    def first_day(self) -> date | None:
        return next((step.date for step in self.read(None) if step.state is PerimeterState.MEASURED), None)

    def track(self, instants: Sequence[date], window_days: int):
        read_from = instants[0] - timedelta(days=window_days - 1)
        reading = module().PortfolioReading(
            read=self.read,
            read_from=read_from,
            observation_days=self.observations(read_from),
            held_quote_days=self.held_quote_days,
            first_day=self.first_day,
            weights=tuple(weights_on_dates(self.run, instants, slice_asset_ids=self.slice_ids)),
        )
        return module().build_portfolio_track(reading, instants, window_days)


@dataclass(frozen=True)
class Judged:
    """What today's analytics say of the period of one window: why there is no figure, or the returns and where they start."""

    reason: str | None = None
    baseline: date | None = None
    dates: tuple[date, ...] = ()
    returns: Slice | None = None


def judged_window(perimeter: Perimeter, observed: Collection[date], instant: date, window_days: int) -> Judged:
    opening = instant - timedelta(days=window_days - 1)
    if perimeter.first_day is None or opening < perimeter.first_day:
        return Judged(NO_FULL_WINDOW)
    series = perimeter.read(opening, instant)
    if any(step.state is PerimeterState.UNKNOWN for step in series):
        return Judged(UNKNOWN_VALUE)
    if series[-1].state is not PerimeterState.MEASURED:
        return Judged(NO_VALUE)
    try:
        baseline, dates, returns, _days, factor, _coverage = portfolio_twrr_returns(
            series,
            frozenset(day for day in observed if opening <= day <= instant),
            opening_observed=series[0].opens_from_zero and opening in perimeter.held_quote_days,
        )
    except RiskUnavailableError:
        return Judged(TOTAL_LOSS)
    if len(returns) < RISK_MIN_OBSERVATIONS:
        return Judged(TOO_FEW, dates=dates)
    return Judged(None, baseline, dates, Slice(list(returns), factor))


def judged_bar(perimeter: Perimeter, window_days: int) -> list[Judged]:
    observed = perimeter.observations(INSTANTS[0] - timedelta(days=window_days - 1))
    return [judged_window(perimeter, observed, instant, window_days) for instant in INSTANTS]


def judged_against(judged: Judged, benchmark: UnionAssetSeries, instant: date) -> tuple[Slice | None, Slice | None]:
    """What today's ``comparison`` pairs over the same period, the portfolio's side and the benchmark's; none without a price to start from."""
    opening = None if judged.returns is None else benchmark.reference_closes.get(judged.baseline)
    if opening is None:
        return None, None
    levels = [(judged.baseline, opening), *((point.valuation_date, point.target_close) for point in benchmark.prepared.valuations.points if judged.baseline < point.valuation_date <= instant)]
    points = [(day, before, float_price_return(start, end)) for (before, start), (day, end) in pairwise(levels)]
    pairs = _pair_over_primary_spans(judged.dates, judged.returns.returns, judged.baseline, points)
    if len(pairs) < RISK_MIN_OBSERVATIONS:
        return None, None
    factor = observed_annualization(len(pairs), pairs[0].span_start, pairs[-1].point_date)[1]
    return Slice([pair.primary_return for pair in pairs], factor), Slice([pair.comparison_return for pair in pairs], factor)


async def perimeter_of(stored: _Stored, book: _Book, *, broker: str | None = None, assets: Sequence[str] | None = None) -> Perimeter:
    run = await PortfolioCalculationEngine(stored.db).calculate(user_id=stored.user_id, broker_ids=[stored.brokers[broker]] if broker else None, date_to=_day(LAST_DAY), target_currency="EUR", include_positions=True)
    quotes = {asset_id: frozenset(map(_day, book.closes.get(name, ()))) for name, asset_id in stored.assets.items()}
    return Perimeter(run, quotes, None if assets is None else tuple(stored.assets[name] for name in assets))


# =============================================================================
# The books
# =============================================================================


def quoted(seed: int, first: int = 0, last: int = LAST_DAY, start: float = 100.0, **fixed: str) -> dict[int, str]:
    """A close on every weekday, never the one before it; ``fixed``: the closes of some days, by name (``d64="40"``)."""
    generator = random.Random(seed)
    closes, value = {}, start
    for day in range(first, last + 1):
        if day % 7 < 5:
            value *= 1 + generator.choice((-1, 1)) * generator.uniform(0.001, 0.015)
            closes[day] = f"{value:.4f}"
    return closes | {int(name[1:]): close for name, close in fixed.items()}


A, B = quoted(1), quoted(2, start=50.0)


def at(close: str, first: int, last: int) -> dict[str, str]:
    """The weekdays of a stretch, all at one close: what ``quoted`` takes."""
    return {f"d{day}": close for day in range(first, last + 1) if day % 7 < 5}


def _sell(day: int, asset_name: str, quantity: str, amount: str, **extra) -> _Row:
    return _Row(T.SELL, day, f"-{quantity}", amount, asset_name, **extra)


def _withdraw(day: int, amount: str) -> _Row:
    return _Row(T.WITHDRAWAL, day, amount=f"-{amount}")


def _fee_in_francs(day: int) -> _Row:
    """A cost of A with no rate in the book: whoever holds A does not know its money from that day on."""
    return _Row(T.FEE, day, amount="-5", asset="A", currency="CHF")


PLAIN = _Book(
    [
        _deposit(0, "10000"),
        _buy(0, "A", "40", "4000"),
        _buy(16, "B", "50", "2500", name="B"),
        _deposit(60, "3000"),
        _buy(60, "A", "25", "2600", name="more A"),
        _Row(T.FEE, 60, amount="-9", charge_of="more A"),
        _sell(85, "B", "30", "1500"),
        _withdraw(100, "700"),
        _Row(T.DIVIDEND, 110, amount="60", asset="A"),
    ],
    {"A": A, "B": B},
)
#: 5 100 out on day 64, a Wednesday.
EMPTIED = (_deposit(0, "5000"), _buy(0, "A", "40", "4000"), _sell(64, "A", "40", "4100"), _withdraw(64, "5100"))
#: 1 000 paid in and 2 000 of A bought: worth nothing with A at 50, in debt below it.
ON_CREDIT = (_deposit(0, "1000"), _buy(0, "A", "20", "2000"))
REFILL = (_deposit(70, "6000"), _buy(70, "B", "60", "3100", name="B"))
#: Beside 40 A at one broker, 5 more sold by another that has none, bought back on day 73: their debt has no value.
SHORT = [_deposit(0, "5000"), _deposit(0, "900", broker="other"), _buy(0, "A", "40", "4000"), _sell(64, "A", "5", "500", broker="other"), _buy(73, "A", "5", "510", name="back", broker="other")]


@dataclass(frozen=True)
class Case:
    book: _Book
    reasons: tuple[str | None, ...]  # what the judge answers along the bar, None for a point: the premise of the case
    assets: tuple[str, ...] | None = None  # a slice
    opens: tuple[int, int] | None = None  # a day that starts from zero, and the day the window opened there runs from


FULL, YOUNG = (None,), (NO_FULL_WINDOW, None)
CASES = {
    "plain": Case(PLAIN, FULL),
    "a-slice": Case(PLAIN, FULL, assets=("A",)),
    "a-slice-bought-later": Case(PLAIN, YOUNG, assets=("B",), opens=(16, 15)),
    # Day 30 is a Wednesday, day 33 a Saturday nobody quotes: 4 100 paid, away from the close of the day.
    "from-zero-on-an-observed-day": Case(_Book([_deposit(30, "5000"), _buy(30, "A", "40", "4100")], {"A": A}), YOUNG, opens=(30, 29)),
    "from-zero-on-a-day-not-observed": Case(_Book([_deposit(33, "5000"), _buy(33, "A", "40", "4100")], {"A": A}), YOUNG, opens=(33, 33)),
    "from-zero-in-cash": Case(_Book([_deposit(30, "5000"), _buy(37, "A", "40", "4100")], {"A": A}), YOUNG, opens=(30, 30)),
    "emptied-then-refilled": Case(_Book([*EMPTIED, _deposit(79, "9000"), _buy(79, "B", "150", "7900", name="B")], {"A": A, "B": B}), (None, NO_VALUE, TOO_FEW, None), opens=(79, 78)),
    "refilled-on-a-day-not-observed": Case(_Book([*EMPTIED, _deposit(82, "9000"), _buy(82, "B", "150", "7900", name="B")], {"A": A, "B": B}), (None, NO_VALUE, TOO_FEW, None), opens=(82, 82)),
    # Emptied on day 64: the day after is one that starts from zero, and quoted
    "refilled-the-day-after": Case(_Book([*EMPTIED, _deposit(65, "9000"), _buy(65, "B", "150", "7900", name="B")], {"A": A, "B": B}), FULL, opens=(65, 64)),
    "in-debt-then-above-it": Case(_Book(ON_CREDIT, {"A": quoted(1, **at("40", 64, 69))}), (None, NO_VALUE, TOTAL_LOSS, None)),
    "refilled-from-debt": Case(_Book([*ON_CREDIT, *REFILL], {"A": quoted(1, **at("40", 64, 69)), "B": B}), (None, NO_VALUE, TOTAL_LOSS, None)),
    "total-loss-then-above-it": Case(_Book(ON_CREDIT, {"A": quoted(1, **at("50", 64, 69))}), (None, NO_VALUE, TOTAL_LOSS, None)),
    "total-loss-then-refilled": Case(_Book([*ON_CREDIT, *REFILL], {"A": quoted(1, **at("50", 64, 69)), "B": B}), (None, NO_VALUE, TOTAL_LOSS, None)),
    "two-total-losses": Case(_Book([*ON_CREDIT, _deposit(70, "500")], {"A": quoted(1, **at("50", 64, 69), **at("25", 98, 104))}), (None, NO_VALUE, TOTAL_LOSS, NO_VALUE, TOTAL_LOSS, None)),
    # Nobody quotes a loan: every day is read, and only the interest moves it.
    "loans-alone": Case(_Book([_deposit(0, "5000"), _buy(0, "L", "1", "2000"), _buy(20, "M", "1", "1500", name="M"), *(_Row(T.INTEREST, day, amount=f"{day % 11 + 3}", asset="L") for day in range(5, LAST_DAY, 9))]), FULL),
    "a-slice-without-a-value-for-a-while": Case(_Book(SHORT, {"A": A}), (None, UNKNOWN_VALUE, None), assets=("A",)),
    # The reading starts on day 5: from there on everything after day 10 is unknown, from day 10 on nothing is.
    "a-slice-with-a-cost-without-a-rate": Case(_Book([*PLAIN.rows, _fee_in_francs(10)], PLAIN.closes), (UNKNOWN_VALUE, None), assets=("A", "B")),
}


# =============================================================================
# Every point is the measure of the period its window covers
# =============================================================================


def benchmark_of(closes: Mapping[int, str], window_days: int) -> UnionAssetSeries:
    """A benchmark on its own days, valued on every day a window of the portfolio can run from."""
    baselines = {instant - timedelta(days=days) for instant in INSTANTS for days in (window_days - 1, window_days)}
    prepared = prepare_union_calendar_series([asset(9, {_day(day): close for day, close in closes.items()})], requested_range=DateRangeModel(start=min(baselines) + ONE_DAY, end=INSTANTS[-1]), target_currency="EUR", reference_days=sorted(baselines))
    return prepared.series[0]


#: The first has a day of its own every weekend, the second its own holidays, the third is born on day 60.
BENCHMARKS = {
    "every-day": {day: f"{80 + 9 * math.sin(day * 1.7) + day / 9:.3f}" for day in range(-5, LAST_DAY + 1)},
    "own-holidays": {day: close for day, close in quoted(7, first=-3).items() if random.Random(day).random() > 0.2},
    "young": quoted(8, first=60),
}


def assert_judged(track, judge: Sequence[Judged]) -> None:
    """Where there is a point, and its measures; and the last window, which the metadata of an answer describe."""
    slices = [judged.returns for judged in judge]
    assert list(track.reasons) == [judged.reason for judged in judge]
    assert_measures(track.positions(), judged_positions(slices))
    assert_measures(track.ratios(annual_risk_free_rate=0.02, annual_target_return=0.01), judged_ratios(slices, rate=0.02, target=0.01))
    if judge[-1].returns is not None:
        baseline, days, factor = track.last_window()
        assert (baseline, tuple(days), factor) == (judge[-1].baseline, judge[-1].dates, judge[-1].returns.factor)


@pytest.mark.asyncio
@pytest.mark.parametrize("name", CASES)
async def test_every_point_is_the_measure_of_the_period_its_window_covers(tmp_path, name):
    case = CASES[name]
    async with _stored(tmp_path, case.book) as stored:
        perimeter = await perimeter_of(stored, case.book, assets=case.assets)
    judge = judged_bar(perimeter, WINDOW)
    assert tuple(reason for reason, _stretch in groupby(judged.reason for judged in judge)) == case.reasons
    if case.opens is not None:
        opened, runs_from = case.opens
        assert judge[opened + WINDOW - 1 - FIRST_INSTANT].baseline == _day(runs_from)

    track = perimeter.track(INSTANTS, WINDOW)

    assert_judged(track, judge)
    for label, prices in BENCHMARKS.items():
        benchmark = benchmark_of(prices, WINDOW)
        primary, comparison = zip(*(judged_against(judged, benchmark, instant) for judged, instant in zip(judge, INSTANTS, strict=True)), strict=True)
        assert any(item is not None for item in primary), label
        assert_measures(track.against(benchmark), judged_comparison(primary, comparison), label)


@pytest.mark.asyncio
@pytest.mark.parametrize("name", ["plain", "from-zero-on-an-observed-day", "emptied-then-refilled", "in-debt-then-above-it", "a-slice-without-a-value-for-a-while"])
async def test_twenty_observations_are_enough_and_every_other_reason_comes_first(tmp_path, name):
    """28 days hold 19 or 20 weekdays: a window with 19 has no point, for that reason only when no other holds."""
    case = CASES[name]
    async with _stored(tmp_path, case.book) as stored:
        perimeter = await perimeter_of(stored, case.book, assets=case.assets)
    judge = judged_bar(perimeter, 28)
    assert {None, TOO_FEW, *case.reasons} == {judged.reason for judged in judge}
    if name == "plain":
        assert {len(judged.dates) for judged in judge if judged.reason == TOO_FEW} == {19}
        assert 20 in {len(judged.dates) for judged in judge if judged.reason is None}

    assert_judged(perimeter.track(INSTANTS, 28), judge)


@pytest.mark.asyncio
async def test_two_costs_without_a_rate_can_hide_a_past_point_and_never_give_a_wrong_one(tmp_path):
    """The declared limit of a slice: the last instant is exact, a past one may be called unknown."""
    book = _Book([*PLAIN.rows, _fee_in_francs(10), _fee_in_francs(70)], PLAIN.closes)
    async with _stored(tmp_path, book) as stored:
        perimeter = await perimeter_of(stored, book, assets=("A", "B"))
    judge = judged_bar(perimeter, WINDOW)
    assert [reason for reason, _stretch in groupby(judged.reason for judged in judge)] == [UNKNOWN_VALUE, None, UNKNOWN_VALUE, None]

    track = perimeter.track(INSTANTS, WINDOW)

    hidden = [reason == UNKNOWN_VALUE and judged.reason is None for reason, judged in zip(track.reasons, judge, strict=True)]
    assert_judged(track, [Judged(UNKNOWN_VALUE) if lost else judged for judged, lost in zip(judge, hidden, strict=True)])
    # DECLARED LIMIT, pinned: the windows between the two costs, 10 to 49 up to 30 to 69, have a figure today and no point here.
    assert [FIRST_INSTANT + index for index, lost in enumerate(hidden) if lost] == list(range(49, 70))
    assert (track.reasons[60 - FIRST_INSTANT], judge[60 - FIRST_INSTANT].returns is not None) == (UNKNOWN_VALUE, True)
    # The last instant has one, and it is today's.
    assert track.reasons[-1] is None
    today = judged_positions([judge[-1].returns])
    assert (track.positions().volatility[-1], track.positions().window_return[-1]) == pytest.approx((today["volatility"][0], today["window_return"][0]))


@pytest.mark.asyncio
async def test_a_purchase_from_cash_does_not_move_the_point(tmp_path):
    """The last day, with and without 20 B bought at the close: the same point, other weights."""
    purchase = _buy(LAST_DAY, "B", "20", str(20 * D(B[LAST_DAY])), name="at the close")
    points, weights = [], []
    for index, book in enumerate((PLAIN, _Book([*PLAIN.rows, purchase], PLAIN.closes))):
        folder = tmp_path / str(index)
        folder.mkdir()
        async with _stored(folder, book) as stored:
            perimeter = await perimeter_of(stored, book)
            weights.append(weights_on_dates(perimeter.run, INSTANTS[-1:])[0].weights[stored.assets["B"]])
        track = perimeter.track(INSTANTS, WINDOW)
        points.append((track.positions(), track.ratios(annual_risk_free_rate=0.02, annual_target_return=0.0)))
    assert weights[0] < weights[1]

    assert points[0] == points[1]


# =============================================================================
# What the layer answers
# =============================================================================

LAYER = "trajectory_portfolio"
COMPARED = ("beta", "correlation", "active_return", "tracking_error", "information_ratio")
#: From Thursday 1 January to Friday 27 March 2026, thirteen Fridays: 14 instants, on windows of 91 days.
WINTER_INSTANTS = trajectory_instants(WINTER)[0]
#: The first day a window of 91 days of the first instant covers.
SINCE = WINTER.start - timedelta(days=90)


def walk(first: date, seed: int = 3) -> dict[date, Decimal]:
    """What the portfolio is worth from the eve of its first day on: a move every weekday, the first one included."""
    generator = random.Random(seed)
    value, path = D(100), {first - ONE_DAY: D(100)}
    for day in every_calendar_day(first, END):
        value = value * (1 + D(generator.randint(-90, 95)) / 10_000) if day.weekday() < 5 else value
        path[day] = value
    return path


def held(day: date, weights: Mapping[int, str | None], cash: str | None, *, held_ids: Collection[int] | None = None, unvalued: Collection[int] = ()) -> WeightsOnDate:
    """The weights of a day; without ``held_ids`` the assets held are those with a number."""
    shares = {asset_id: None if weight is None else D(weight) for asset_id, weight in weights.items()}
    return WeightsOnDate(date=day, weights=shares, cash_share=None if cash is None else D(cash), held_asset_ids=frozenset(asset_id for asset_id, share in shares.items() if share is not None) if held_ids is None else frozenset(held_ids), unvalued_asset_ids=frozenset(unvalued))


def answer(
    *,
    first_day: date | None = SINCE,
    path: Mapping[date, Decimal] | None = None,
    window_days: int = 91,
    weights: Sequence[WeightsOnDate] | None = None,
    scope: Sequence[int] = (1,),
    readings: Sequence[Reading] = (),
    labels: Mapping[int, str] | None = None,
    **params,
):
    """The layer on a portfolio made by hand, read on the weekdays from ``first_day`` on, beside the tracks of ``readings``."""
    path = path if path is not None else walk(first_day or SINCE)
    days = [] if first_day is None else weekdays(first_day, END)

    def read(day: date):
        return () if first_day is None else tuple(series_of_the_period(path, max(day, first_day), END, opened=first_day))

    reading = module().PortfolioReading(
        read=read,
        read_from=WINTER.start - timedelta(days=window_days - 1),
        observation_days=frozenset(days),
        held_quote_days=frozenset(days),
        first_day=first_day,
        weights=tuple(weights or (held(day, {1: "0.9"}, "0.1") for day in WINTER_INSTANTS)),
    )
    trajectory = build(readings, WINTER, window_days)
    with_portfolio = replace(trajectory, portfolio=module().build_portfolio_track(reading, WINTER_INSTANTS, window_days), labels={**trajectory.labels, **(labels or {})})
    return compute(LAYER, context_of(scope, period=WINTER, scope_kind=RiskScopeKind.PORTFOLIO, trajectory=with_portfolio), **params)


def the_benchmark(first: date = SINCE - timedelta(days=7)) -> Reading:
    return asset(9, closes(weekdays(first, END), 9))


def test_a_point_has_the_measures_of_the_track_with_six_decimals():
    """The last instant by hand: the 91 days up to 27 March open at the close of Saturday 27 December, on Friday's level."""
    path, benchmark = walk(SINCE), closes(weekdays(SINCE - timedelta(days=7), END), 9)
    days = weekdays(date(2025, 12, 28), END)
    levels = [path[date(2025, 12, 27)], *(path[day] for day in days)]
    returns = [float_price_return(start, end) for start, end in pairwise(levels)]
    prices = [D(benchmark[date(2025, 12, 26)]), *(D(benchmark[day]) for day in days)]
    factor = len(days) * 365 / 90
    wanted = {
        "x": metrics.annualized_volatility(returns, factor),
        "y": metrics.annualized_expected_return(returns, factor),
        "x_err": metrics.volatility_standard_error(metrics.annualized_volatility(returns, factor), len(days)),
        "y_err": metrics.expected_return_standard_error(metrics.annualized_volatility(returns, factor), len(days), factor),
        "window_return": float(levels[-1] / levels[0] - 1),
        "sharpe": metrics.annualized_sharpe(returns, factor, annual_risk_free_rate=0.02),
        "sortino": metrics.annualized_sortino(returns, factor, annual_target_return=0.01),
        "capital_market_line_slope": metrics.capital_market_line_slope(metrics.annualized_expected_return(returns, factor), metrics.annualized_volatility(returns, factor), 0.02),
    }
    summary = metrics.comparison_summary(returns, [float_price_return(start, end) for start, end in pairwise(prices)], factor)

    result = answer(path=path, readings=[the_benchmark()], comparison_asset_id=9, risk_free_annual_rate=0.02, target_annual_return=0.01)

    output = result.output
    assert output.instants == list(WINTER_INSTANTS) == list(output.portfolio.points)
    assert (output.window_days, output.step_weeks, output.portfolio.absent) == (91, 1, [])
    point = output.portfolio.points[END].model_dump()
    assert point == pytest.approx(wanted | {name: getattr(summary, name) for name in COMPARED}, abs=PUBLISHED)
    figures = list(floats_of(output.model_dump()))
    assert figures and [value for value in figures if value != round(value, 6)] == []
    assert (result.return_basis, result.n_observations, result.calendar_days, result.annualization_factor) == (RiskReturnBasis.TWRR, len(days), 90, factor)
    assert (result.comparison_asset_id, result.risk_free.annual_rate, result.risk_free.currency, result.warnings) == (9, 0.02, "EUR", ())


@pytest.mark.parametrize("window_days", [91, 120])
def test_the_portfolio_has_no_key_before_its_first_full_window(window_days):
    """Born on Wednesday 5 November: its first window of 91 days ends on 3 February, one of 120 on 4 March."""
    born = date(2025, 11, 5)
    full = [day for day in WINTER_INSTANTS if day >= born + timedelta(days=window_days - 1)]
    assert (full[0], len(WINTER_INSTANTS) - len(full)) == ((date(2026, 2, 6), 6) if window_days == 91 else (date(2026, 3, 6), 10))

    portfolio = answer(first_day=born, window_days=window_days).output.portfolio

    assert (portfolio.first_day, portfolio.appears_on) == (born, born + timedelta(days=window_days - 1))
    assert list(portfolio.points) == full
    assert absences(portfolio.absent) == [(NO_FULL_WINDOW, WINTER_INSTANTS[0], WINTER_INSTANTS[-len(full) - 1])]


@pytest.mark.parametrize(("days_held", "longest"), [(1, None), (90, None), (91, 91), (400, 400), (1095, 1095), (1096, 1095)])
def test_the_longest_window_it_can_fill_at_the_end(days_held, longest):
    portfolio = answer(first_day=END - timedelta(days=days_held - 1)).output.portfolio

    assert portfolio.longest_window_days == longest
    assert (END in portfolio.points) == (days_held >= 91)


def test_the_day_it_appears_can_be_in_the_future():
    portfolio = answer(first_day=date(2026, 3, 2), window_days=365).output.portfolio

    assert (portfolio.first_day, portfolio.appears_on, portfolio.points) == (date(2026, 3, 2), date(2027, 3, 1), {})


def test_a_portfolio_that_never_held_a_thing_says_so():
    nothing = [held(day, {}, None) for day in WINTER_INSTANTS]

    output = answer(first_day=None, weights=nothing, scope=()).output

    portfolio = output.portfolio
    assert (portfolio.first_day, portfolio.appears_on, portfolio.longest_window_days, portfolio.points) == (None, None, None, {})
    assert absences(portfolio.absent) == [(NO_FULL_WINDOW, WINTER_INSTANTS[0], END)]
    assert (output.subjects, set(output.cash_weights.values()), set(output.sold_weights.values())) == ({}, {None}, {None})
    assert list(output.cash_weights) == list(output.sold_weights) == list(WINTER_INSTANTS)


def test_the_weights_tell_a_number_from_unknown_and_from_not_held():
    """1 is held all along. 2 is bought on the 2nd instant. 3 has no price: on the 1st instant nobody values it, on the 2nd one
    broker of two does. On the 3rd the portfolio is worth nothing, and no share exists."""
    first, second, third = WINTER_INSTANTS[:3]
    weights = [
        held(first, {1: "0.8", 2: None, 3: None}, "0.2", held_ids=(1, 3), unvalued=(3,)),
        held(second, {1: "0.5", 2: "0.3", 3: "0.1"}, "0.1", unvalued=(3,)),
        held(third, {1: None, 2: None, 3: None}, None, held_ids=(1, 2)),
        *(held(day, {1: "0.5", 2: "0.3", 3: "0.1"}, "0.1") for day in WINTER_INSTANTS[3:]),
    ]

    # 2 is too young for a window and 3 has no track at all: both keep their name and their weight.
    young = asset(2, closes(weekdays(second, END), 2))
    output = answer(weights=weights, scope=(1, 2, 3), readings=[asset(1, closes(weekdays(SINCE, END), 1)), young], labels={3: "Unpriced"}).output

    assert {key: (subject.asset_id, subject.label) for key, subject in output.subjects.items()} == {"asset:1": (1, "Asset 1"), "asset:2": (2, "Asset 2"), "asset:3": (3, "Unpriced")}
    states = {asset_id: [("number" if day in subject.weights else "") + ("unvalued" if day in subject.unvalued else "") for day in (first, second, third)] for asset_id, subject in output.subjects.items()}
    assert states == {"asset:1": ["number", "number", "unvalued"], "asset:2": ["", "number", "unvalued"], "asset:3": ["unvalued", "numberunvalued", ""]}
    assert [output.subjects[f"asset:{asset_id}"].weights[second] for asset_id in (1, 2, 3)] == [0.5, 0.3, 0.1]
    assert (output.cash_weights[third], output.sold_weights[third]) == (None, None)


def test_the_weight_of_a_short_is_a_number_below_zero():
    """Nothing would read «not held that day»; the cash its sale brought in can pass 100 %."""
    weights = [held(day, {1: "0.1", 2: "-0.3"}, "1.2") for day in WINTER_INSTANTS]

    output = answer(weights=weights, scope=(1, 2)).output

    assert output.subjects["asset:2"].weights == dict.fromkeys(WINTER_INSTANTS, -0.3)
    assert output.subjects["asset:2"].unvalued == []
    assert set(output.cash_weights.values()) == {1.2}


def test_the_weights_the_cash_and_the_assets_sold_since_make_one():
    """4 and 5 are sold for good before the end; 5 has no value on the first instant, and none is counted."""
    weights = [held(day, {1: "0.25", 4: "0.4", 5: "0.15"}, "0.2") if day < date(2026, 2, 1) else held(day, {1: "0.7", 4: None, 5: None}, "0.3") for day in WINTER_INSTANTS]
    weights[0] = held(WINTER_INSTANTS[0], {1: "0.4", 4: "0.5", 5: None}, "0.1", held_ids=(1, 4, 5), unvalued=(5,))

    output = answer(weights=weights, scope=(1,)).output

    assert list(output.subjects) == ["asset:1"]
    assert [output.sold_weights[day] for day in (WINTER_INSTANTS[0], WINTER_INSTANTS[1], END)] == [0.5, 0.55, 0.0]
    for day in WINTER_INSTANTS:
        assert output.subjects["asset:1"].weights[day] + output.cash_weights[day] + output.sold_weights[day] == pytest.approx(1, abs=3e-6), day


@pytest.mark.parametrize(("cash", "shown"), [("0.2", 0.2), ("0.000001", 0.000001), ("0.0000000009", 0.0), ("0", 0.0), ("-0.0000000001", 0.0), ("-0.3", 0.0), (None, None)])
def test_cash_below_the_noise_or_below_zero_is_none(cash, shown):
    """An overdrawn account holds no cash; without a value there is no share to speak of."""
    weights = [held(day, {1: "0.8"} if cash is not None else {1: None}, cash, held_ids=(1,)) for day in WINTER_INSTANTS]

    output = answer(weights=weights).output

    assert {(value, str(value)) for value in output.cash_weights.values()} == {(shown, str(shown))}


def test_the_noise_of_the_cash_is_the_one_of_the_other_analytics():
    noise = analytic_helpers.WEIGHT_NOISE
    context = replace(context_of((1,)), cash_weight=0.5, excluded_weight=0.5 - 2 * noise)
    assert analytic_helpers.held_cash_weight(context) > 0

    cash_above_noise = analytic_helpers.cash_above_noise

    assert [cash_above_noise(value) for value in (0.3, 2 * noise, noise / 2, 0.0, -0.4)] == [0.3, 2 * noise, 0.0, 0.0, 0.0]


def test_the_rate_moves_the_ratios_alone():
    plain, dear, asked = (answer(readings=[the_benchmark()], comparison_asset_id=9, **params).output for params in ({}, {"risk_free_annual_rate": 0.03}, {"target_annual_return": 0.05}))

    assert plain.model_dump(exclude={"portfolio"}) == dear.model_dump(exclude={"portfolio"}) == asked.model_dump(exclude={"portfolio"})
    moved = [{name for name, value in point.model_dump().items() if value != getattr(output.portfolio.points[day], name)} for output in (dear, asked) for day, point in plain.portfolio.points.items()]
    assert moved == [{"sharpe", "capital_market_line_slope"}] * len(WINTER_INSTANTS) + [{"sortino"}] * len(WINTER_INSTANTS)


@pytest.mark.parametrize(
    ("readings", "params"),
    [
        pytest.param([], {}, id="not-asked"),
        pytest.param([Reading(FAPriceQueryResult(asset_id=9, prices=[]))], {"comparison_asset_id": 9}, id="never-priced"),
    ],
)
def test_without_a_benchmark_the_point_stays_and_the_comparison_is_null(readings, params):
    result = answer(readings=readings, **params)

    assert list(result.output.portfolio.points) == list(WINTER_INSTANTS)
    for point in result.output.portfolio.points.values():
        assert [getattr(point, name) for name in COMPARED] == [None] * 5
        assert None not in (point.sharpe, point.sortino, point.capital_market_line_slope)
    assert result.warnings == ()


def test_a_young_benchmark_is_compared_once_it_fills_the_window():
    """First priced on Monday 3 November. A window opens at the close of its first day, 90 days before its last: Friday 6
    February is the first instant with a price to start from, as for an asset."""
    born = date(2025, 11, 3)
    portfolio = answer(readings=[the_benchmark(born)], comparison_asset_id=9).output.portfolio

    assert list(portfolio.points) == list(WINTER_INSTANTS)
    assert [day for day, point in portfolio.points.items() if point.beta is not None] == [day for day in WINTER_INSTANTS if day >= date(2026, 2, 6)]
    assert all(len({getattr(point, name) is None for name in COMPARED}) == 1 for point in portfolio.points.values())


def test_a_measure_undefined_at_the_end_is_null_and_named():
    """A portfolio that stands still has no Sharpe, no Sortino, no slope and no correlation; its beta is 0. The benchmark that
    stands still takes the beta too."""
    still = dict.fromkeys(every_calendar_day(SINCE - ONE_DAY, END), D(100))

    moving, flat = (answer(path=still, readings=[reading], comparison_asset_id=9) for reading in (the_benchmark(), asset(9, dict.fromkeys(weekdays(SINCE - timedelta(days=7), END), "50"))))

    for result, undefined in ((moving, {"sharpe", "sortino", "capital_market_line_slope", "correlation"}), (flat, {"sharpe", "sortino", "capital_market_line_slope", "correlation", "beta", "information_ratio"})):
        point = result.output.portfolio.points[END].model_dump()
        assert (point["x"], {name for name, value in point.items() if value is None}) == (0.0, undefined)
        assert {warning.code for warning in result.warnings} == {"sharpe_undefined", "sortino_undefined", "comparison_correlation_undefined"} | ({"comparison_beta_undefined"} if "beta" in undefined else set())


def test_a_measure_undefined_in_the_past_is_not_named():
    """Still until New Year's Day: null on that instant, a number and no warning at the end."""
    path = walk(SINCE)
    path |= {day: path[WINTER.start] for day in path if day <= WINTER.start}

    result = answer(path=path)

    points = result.output.portfolio.points
    assert (points[WINTER_INSTANTS[0]].sharpe, points[END].sharpe is None, result.warnings) == (None, False, ())


def test_an_answer_survives_the_wire():
    output = answer(readings=[the_benchmark()], comparison_asset_id=9).output
    adapter = TypeAdapter(RiskAnalyticOutput)

    assert output.kind == LAYER
    assert adapter.validate_json(output.model_dump_json()) == output


def test_what_the_layer_declares():
    plugin = analytic(LAYER)

    assert plugin.supported_scopes == (RiskScopeKind.PORTFOLIO,)
    assert plugin.supported_modes == (RiskMode.HISTORICAL,)
    assert (plugin.output_kind, plugin.min_observations, plugin.algorithm_version) == (LAYER, RISK_MIN_OBSERVATIONS, "1.5.0")
    assert (plugin.name_i18n_key, plugin.description_i18n_key) == ("risk.analytics.trajectoryPortfolio.name", "risk.analytics.trajectoryPortfolio.description")


def test_the_layer_takes_what_the_page_sends_and_nothing_else():
    plugin = analytic(LAYER)
    asked = {"window_days": 182, "comparison_asset_id": 9, "risk_free_annual_rate": 0.02, "target_annual_return": 0.05}

    assert plugin.validate_params(asked).model_dump() == asked
    assert plugin.validate_params({}).model_dump() == {"window_days": None, "comparison_asset_id": None, "risk_free_annual_rate": 0.0, "target_annual_return": 0.0}
    for wrong in ({"window_days": 90}, {"window_days": 1096}, {"comparison_asset_id": 0}, {"risk_free_annual_rate": -1.0}, {"target_annual_return": -1.0}, {"surprise": 1}):
        with pytest.raises(ValidationError):
            plugin.validate_params(asked | wrong)
