"""The oracle of the windows counted in calendar days (TJ-B1): ``risk/rolling.py`` against the scalar functions in a loop.

A window ends on an instant and holds the return dates of the calendar days behind it; its first return runs from the value
on the baseline, the day before the window opens. The judge takes the exact slice of observations of each window and calls
the scalar functions of ``risk/metrics.py`` on it, one window at a time, with the tolerance of ``test_risk_metrics_oracle.py``.

The second half is about the portfolio (TJ-B4): one length per instant, and two series read on the days they share.

Pure: no database, no network. The API is reached through its modules, so a missing function fails the case that needs it,
after the case has checked its own premises on the scalar functions.
"""

from __future__ import annotations

import math
import random
from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import date, timedelta
from decimal import Decimal

import numpy as np
import pytest

from backend.app.schemas.common import DateRangeModel
from backend.app.services.financial_math.portfolio.perimeter_returns import PerimeterState, PerimeterStep
from backend.app.services.financial_math.returns import float_price_return, observed_annualization, positive_annualization_factor
from backend.app.services.market_series import prepare_asset_series_set_from_readings, prepare_union_calendar_series
from backend.app.services.risk import metrics, rolling
from backend.app.services.risk.results import portfolio_twrr_returns
from backend.app.services.risk_plugins.comparison.plugin import _pair_over_primary_spans
from backend.test_scripts.test_services.test_series_preparation import DenseReading, dense_asset, every_calendar_day, weekdays

REL_TOLERANCE = 1e-9
ABS_TOLERANCE = 1e-12
NAN = float("nan")

FIRST = date(2024, 1, 1)
LAST = date(2025, 12, 31)
CALENDARS = {"weekdays": weekdays, "every-day": every_calendar_day}


# =============================================================================
# Series, and the judge
# =============================================================================

Path = dict[date, Decimal]
"""What a series is worth on each calendar day from its first price on, quoted or not."""


def random_path(seed: int, first: date = FIRST) -> Path:
    """A value that moves every calendar day: on a weekday calendar the weekends move it too, as an exchange rate does."""
    generator = np.random.default_rng(seed)
    value, path = Decimal("100"), {}
    for day in every_calendar_day(first, LAST):
        path[day] = value
        value = (value * (1 + Decimal(str(round(float(generator.normal(0.0004, 0.011)), 8))))).quantize(Decimal("0.000001"))
    return path


def path_of(calendar: Sequence[date], returns: Sequence[float]) -> Path:
    """The path whose returns between the days of ``calendar`` are ``returns``: 100 on the day before, still between two days."""
    value = Decimal("100")
    path = {calendar[0] - timedelta(days=1): value}
    moves = dict(zip(calendar, returns, strict=True))
    for day in every_calendar_day(calendar[0], calendar[-1]):
        if day in moves:
            value *= 1 + Decimal(repr(moves[day]))
        path[day] = value
    return path


def returns_and_closes(path: Path, calendar: Sequence[date]) -> tuple[list[float], list[Decimal | None]]:
    """One return and one close per calendar day: NaN and None before the series starts."""
    closes = [path.get(day) for day in calendar]
    previous = [path.get(calendar[0] - timedelta(days=1)), *closes[:-1]] if calendar else []
    return [float_price_return(start, end) if start is not None and end is not None else NAN for start, end in zip(previous, closes, strict=True)], closes


def samples_of(windows, path: Path, calendar: Sequence[date]):
    returns, closes = returns_and_closes(path, calendar)
    return rolling.window_samples(windows, returns, closes, [path.get(baseline) for baseline in windows.baselines])


@dataclass(frozen=True)
class Slice:
    """The observations of one window, and the factor they are annualized with."""

    returns: list[float]
    factor: float


def slices_of(path: Path, calendar: Sequence[date], instants: Sequence[date], window_days: int) -> list[Slice | None]:
    """The judge's windows, found by scanning the calendar; None where the series has no full window."""
    slices: list[Slice | None] = []
    for instant in instants:
        baseline = instant - timedelta(days=window_days)
        days = [day for day in calendar if baseline < day <= instant]
        if baseline not in path or len(days) < 2:
            slices.append(None)
            continue
        values = [path[baseline], *(path[day] for day in days)]
        slices.append(Slice([float_price_return(start, end) for start, end in zip(values, values[1:], strict=False)], observed_annualization(len(days), baseline, days[-1])[1]))
    return slices


def judged(slices: Sequence[Slice | None], measure) -> list[float | None]:
    return [None if item is None else measure(item.returns, item.factor) for item in slices]


def judged_ratios(slices: Sequence[Slice | None], *, rate: float = 0.0, target: float = 0.0) -> dict[str, list[float | None]]:
    return {
        "sharpe": judged(slices, lambda returns, factor: metrics.annualized_sharpe(returns, factor, annual_risk_free_rate=rate)),
        "sortino": judged(slices, lambda returns, factor: metrics.annualized_sortino(returns, factor, annual_target_return=target)),
    }


COMPARISON_FIELDS = ("active_return", "tracking_error", "information_ratio", "correlation", "beta")


def judged_comparison(primary: Sequence[Slice | None], comparison: Sequence[Slice | None]) -> dict[str, list[float | None]]:
    summaries = [None if left is None or right is None else metrics.comparison_summary(left.returns, right.returns, left.factor) for left, right in zip(primary, comparison, strict=True)]
    return {name: [None if summary is None else getattr(summary, name) for summary in summaries] for name in COMPARISON_FIELDS}


def assert_measures(result, expected: dict[str, list[float | None]], label: str = "") -> None:
    """Each measure is a list with the judge's gaps in the judge's places, and the judge's numbers elsewhere."""
    for name, wanted in expected.items():
        actual = getattr(result, name)
        assert isinstance(actual, list), f"{label} {name}"
        assert [value is None for value in actual] == [value is None for value in wanted], f"{label} {name}: the undefined windows differ"
        assert all(value is None or math.isfinite(value) for value in actual), f"{label} {name}: a non-finite value"
        assert [value for value in actual if value is not None] == pytest.approx([value for value in wanted if value is not None], rel=REL_TOLERANCE, abs=ABS_TOLERANCE), f"{label} {name}"


def judged_positions(slices: Sequence[Slice | None]) -> dict[str, list[float | None]]:
    volatility = judged(slices, metrics.annualized_volatility)
    return {
        "volatility": volatility,
        "expected_return": judged(slices, metrics.annualized_expected_return),
        "window_return": judged(slices, lambda returns, _factor: metrics.compounded_return(returns)),
        "volatility_error": [None if item is None else metrics.volatility_standard_error(value, len(item.returns)) for item, value in zip(slices, volatility, strict=True)],
        "expected_return_error": [None if item is None else metrics.expected_return_standard_error(value, len(item.returns), item.factor) for item, value in zip(slices, volatility, strict=True)],
    }


def assert_positions(samples, slices: Sequence[Slice | None], label: str = "") -> None:
    assert_measures(rolling.window_positions(samples), judged_positions(slices), label)


# =============================================================================
# The scalar standard errors
# =============================================================================


def test_the_standard_error_of_a_volatility_is_the_volatility_over_the_root_of_twice_the_observations():
    assert metrics.volatility_standard_error(0.20, 50) == pytest.approx(0.02, rel=1e-12)
    assert metrics.volatility_standard_error(0.12, 72) == pytest.approx(0.01, rel=1e-12)
    assert metrics.volatility_standard_error(0.0, 10) == 0.0


def test_the_standard_error_of_an_expected_return_is_the_volatility_over_the_root_of_the_years():
    # 1008 observations at 252 a year are four years, 63 a quarter of one.
    assert metrics.expected_return_standard_error(0.20, 1008, 252.0) == pytest.approx(0.10, rel=1e-12)
    assert metrics.expected_return_standard_error(0.20, 63, 252.0) == pytest.approx(0.40, rel=1e-12)
    assert metrics.expected_return_standard_error(0.0, 10, 252.0) == 0.0


@pytest.mark.parametrize("observations", [0, -3])
def test_a_standard_error_needs_an_observation(observations):
    volatility_error, expected_return_error = metrics.volatility_standard_error, metrics.expected_return_standard_error

    with pytest.raises(ValueError):
        volatility_error(0.2, observations)
    with pytest.raises(ValueError):
        expected_return_error(0.2, observations, 252.0)


@pytest.mark.parametrize("factor", [0.0, -252.0, NAN, float("inf")])
def test_the_standard_error_of_an_expected_return_checks_the_factor_as_the_house_does(factor):
    with pytest.raises(ValueError) as house:
        positive_annualization_factor(factor)
    expected_return_error = metrics.expected_return_standard_error

    with pytest.raises(ValueError) as refused:
        expected_return_error(0.2, 10, factor)

    assert str(refused.value) == str(house.value)


# =============================================================================
# The windows
# =============================================================================

GAPPED = [date(2026, 1, 5), date(2026, 1, 6), date(2026, 1, 7), date(2026, 1, 20)]
GAPPED_INSTANTS = [date(2026, 1, 3), date(2026, 1, 9), date(2026, 1, 11), date(2026, 1, 12), date(2026, 1, 13), date(2026, 1, 20)]


def test_a_window_holds_the_days_after_its_baseline_up_to_its_instant():
    windows = rolling.dated_windows(GAPPED, GAPPED_INSTANTS, 5)

    assert list(windows.instants) == GAPPED_INSTANTS
    assert list(windows.baselines) == [date(2025, 12, 29), date(2026, 1, 4), date(2026, 1, 6), date(2026, 1, 7), date(2026, 1, 8), date(2026, 1, 15)]
    # The 6th and the 7th of January are baselines of their windows, not observations.
    assert windows.counts.tolist() == [0, 3, 1, 0, 0, 1]
    assert {row: int(windows.first_index[row]) for row in (1, 2, 5)} == {1: 0, 2: 2, 5: 3}
    # From the baseline to the last observation, not to the instant: 3 in 3 days, 1 in 1 day, 1 in 5 days.
    assert [windows.annualization[row] for row in (1, 2, 5)] == [365.0, 365.0, 73.0]
    assert all(math.isnan(windows.annualization[row]) for row in (0, 3, 4))


@pytest.mark.parametrize("window_days", [0, -1])
def test_a_window_needs_a_day(window_days):
    dated_windows = rolling.dated_windows

    with pytest.raises(ValueError):
        dated_windows(GAPPED, GAPPED_INSTANTS, window_days)


@pytest.mark.parametrize("calendar", [[GAPPED[0], GAPPED[0], GAPPED[1]], [GAPPED[1], GAPPED[0]]], ids=["repeated", "descending"])
def test_the_calendar_must_ascend(calendar):
    dated_windows = rolling.dated_windows

    with pytest.raises(ValueError):
        dated_windows(calendar, GAPPED_INSTANTS, 5)


def test_a_window_with_fewer_than_two_observations_is_absent():
    path = path_of(GAPPED, [0.01, -0.02, 0.03, 0.04])
    path[date(2025, 12, 29)] = Decimal("100")  # so that every baseline has a value, the empty windows' included
    slices = slices_of(path, GAPPED, GAPPED_INSTANTS, 5)
    assert [item is not None for item in slices] == [False, True, False, False, False, False]

    samples = samples_of(rolling.dated_windows(GAPPED, GAPPED_INSTANTS, 5), path, GAPPED)

    assert samples.present.dtype == bool
    assert samples.present.tolist() == [item is not None for item in slices]
    assert_positions(samples, slices)
    assert_measures(rolling.window_ratios(samples), judged_ratios(slices))
    assert_measures(rolling.window_comparison(samples, samples), judged_comparison(slices, slices))


def test_no_instants_and_an_empty_calendar_give_no_numbers():
    no_instants = samples_of(rolling.dated_windows(GAPPED, [], 5), path_of(GAPPED, [0.01, -0.02, 0.03, 0.04]), GAPPED)
    assert (rolling.window_positions(no_instants).volatility, rolling.window_ratios(no_instants).sharpe, rolling.window_comparison(no_instants, no_instants).beta) == ([], [], [])

    no_calendar = rolling.window_samples(rolling.dated_windows([], GAPPED_INSTANTS[:2], 5), [], [], [None, Decimal("100")])
    assert no_calendar.present.tolist() == [False, False]
    assert rolling.window_positions(no_calendar).expected_return == rolling.window_ratios(no_calendar).sortino == rolling.window_comparison(no_calendar, no_calendar).active_return == [None, None]


# =============================================================================
# What a window reads
# =============================================================================


def test_the_first_return_runs_from_the_value_on_the_baseline():
    """The exchange rate moved on Sunday the 4th, when the market was closed: Monday's return entry runs from Friday's close
    (+10 %), the window that opens on Monday starts from Sunday's value (110 / 95)."""
    calendar = [date(2026, 1, 2), date(2026, 1, 5), date(2026, 1, 6), date(2026, 1, 7)]
    closes = [Decimal("100"), Decimal("110"), Decimal("121"), Decimal("108.9")]
    returns = np.array([NAN, 0.10, 0.10, -0.10])
    observed = [110 / 95 - 1, 0.10, -0.10]

    windows = rolling.dated_windows(calendar, [date(2026, 1, 7)], 3)
    samples = rolling.window_samples(windows, returns, closes, [Decimal("95")])
    positions = rolling.window_positions(samples)

    assert positions.window_return == pytest.approx([108.9 / 95 - 1], rel=1e-12)
    assert positions.volatility == pytest.approx([metrics.annualized_volatility(observed, 365.0)], rel=REL_TOLERANCE)
    assert positions.expected_return == pytest.approx([math.fsum(observed) / 3 * 365], rel=REL_TOLERANCE)
    assert rolling.window_ratios(samples).sharpe == pytest.approx([metrics.annualized_sharpe(observed, 365.0)], rel=REL_TOLERANCE)
    # What the caller holds is read, not changed.
    assert returns.tolist()[1:] == [0.10, 0.10, -0.10]


@pytest.mark.parametrize(
    ("position", "field", "value"),
    [
        pytest.param(1, "returns", NAN, id="nan-inside"),
        pytest.param(2, "returns", NAN, id="nan-last"),
        pytest.param(1, "returns", float("inf"), id="infinite"),
        pytest.param(0, "closes", None, id="no-first-close"),
        pytest.param(1, "closes", None, id="no-close-inside"),
        pytest.param(2, "closes", None, id="no-last-close"),
    ],
)
def test_a_hole_inside_a_present_window_is_refused_and_ignored_in_an_absent_one(position, field, value):
    calendar = GAPPED[:3]
    returns, closes = returns_and_closes(path_of(calendar, [0.01, -0.02, 0.03]), calendar)
    (returns if field == "returns" else closes)[position] = value

    windows = rolling.dated_windows(calendar, [calendar[-1]], 3)
    window_samples = rolling.window_samples

    assert window_samples(windows, returns, closes, [None]).present.tolist() == [False]
    with pytest.raises(ValueError):
        window_samples(windows, returns, closes, [Decimal("100")])


@pytest.mark.parametrize("change", [-1, 1], ids=["one-short", "one-long"])
@pytest.mark.parametrize("field", ["returns", "closes", "baseline_closes"])
def test_a_series_that_does_not_fit_the_calendar_or_the_instants_is_refused(field, change):
    """The windows end before the last calendar day, so an entry missing or left over at the end touches none of them: only
    the check of the lengths can tell."""
    path = path_of(GAPPED, [0.01, -0.02, 0.03, 0.04])
    windows = rolling.dated_windows(GAPPED, [GAPPED[1], GAPPED[2]], 2)
    returns, closes = returns_and_closes(path, GAPPED)
    series = {"returns": returns, "closes": closes, "baseline_closes": [path[baseline] for baseline in windows.baselines]}
    assert rolling.window_samples(windows, **series).present.tolist() == [True, True], "premise: the right lengths are accepted"

    values = series[field]
    series[field] = values[:-1] if change < 0 else [*values, values[-1]]

    with pytest.raises(ValueError, match="one return and one close per calendar day, and one baseline close per instant"):
        rolling.window_samples(windows, **series)


def test_a_young_series_is_absent_until_its_first_price_is_on_a_baseline():
    first_price = date(2025, 5, 5)
    calendar = weekdays(FIRST, LAST)
    path = random_path(5, first_price)
    instants = [first_price, first_price + timedelta(days=90), first_price + timedelta(days=91), first_price + timedelta(days=92), LAST]
    slices = slices_of(path, calendar, instants, 91)
    assert [item is not None for item in slices] == [False, False, True, True, True]
    older = random_path(6)

    windows = rolling.dated_windows(calendar, instants, 91)
    samples, older_samples = samples_of(windows, path, calendar), samples_of(windows, older, calendar)

    assert samples.present.tolist() == [False, False, True, True, True]
    assert older_samples.present.tolist() == [True] * 5
    assert_positions(samples, slices)
    # A comparison needs both, whichever of the two is the young one.
    older_slices = slices_of(older, calendar, instants, 91)
    assert_measures(rolling.window_comparison(samples, older_samples), judged_comparison(slices, older_slices))
    assert_measures(rolling.window_comparison(older_samples, samples), judged_comparison(older_slices, slices))


def test_the_volatility_error_can_count_the_assets_own_sessions():
    """An asset carried beside a more open market: fewer sessions than the window's observations make its volatility less
    sure. The expected return is as sure as the time that passed, whatever the sessions."""
    calendar = weekdays(FIRST, LAST)
    instants = [date(2024, 6, 28), date(2024, 12, 31), LAST]
    samples = samples_of(rolling.dated_windows(calendar, instants, 91), random_path(51), calendar)
    plain = rolling.window_positions(samples)
    sessions = [50, 8, int(samples.windows.counts[2])]

    counted = rolling.window_positions(samples, sessions)

    # A volatility over √(2 × 50) and √(2 × 8): a tenth and a quarter of it.
    assert counted.volatility_error == pytest.approx([plain.volatility[0] / 10, plain.volatility[1] / 4, plain.volatility_error[2]], rel=REL_TOLERANCE)
    for name in ("volatility", "expected_return", "expected_return_error", "window_return"):
        assert getattr(counted, name) == getattr(plain, name), name
    assert rolling.window_positions(samples, None) == plain
    assert rolling.window_positions(samples, samples.windows.counts.tolist()) == plain


@pytest.mark.parametrize("sessions", [[], [20], [20, 20, 20]], ids=["none", "one-short", "one-long"])
def test_the_sessions_are_one_per_window(sessions):
    calendar = weekdays(FIRST, LAST)
    samples = samples_of(rolling.dated_windows(calendar, [date(2024, 12, 31), LAST], 91), random_path(52), calendar)
    window_positions = rolling.window_positions
    assert window_positions(samples, sessions=[20, 20]).volatility_error[0] is not None, "premise: one per window is accepted"

    with pytest.raises(ValueError):
        window_positions(samples, sessions=sessions)


def test_an_absent_window_has_no_error_whatever_its_sessions():
    calendar = weekdays(FIRST, LAST)
    first_price = date(2025, 5, 5)
    samples = samples_of(rolling.dated_windows(calendar, [first_price, date(2025, 6, 30), LAST], 91), random_path(53, first_price), calendar)
    assert samples.present.tolist() == [False, False, True]

    positions = rolling.window_positions(samples, [0, 41, 60])

    assert positions.volatility_error[:2] == positions.expected_return_error[:2] == [None, None]
    assert positions.volatility_error[2] == pytest.approx(positions.volatility[2] / math.sqrt(120), rel=REL_TOLERANCE)


def test_a_comparison_refuses_two_series_read_on_different_windows():
    path = path_of(GAPPED, [0.01, -0.02, 0.03, 0.04])
    one, same_days = (samples_of(rolling.dated_windows(GAPPED, GAPPED_INSTANTS, 5), path, GAPPED) for _ in range(2))
    window_comparison = rolling.window_comparison

    with pytest.raises(ValueError):
        window_comparison(one, same_days)


# =============================================================================
# Every measure against the loop
# =============================================================================


@pytest.mark.parametrize("window_days", [91, 182, 365])
@pytest.mark.parametrize("kind", CALENDARS)
@pytest.mark.parametrize("seed", [11, 12, 13])
def test_every_measure_is_the_scalar_one_on_the_slice(seed, kind, window_days):
    calendar = CALENDARS[kind](FIRST, LAST)
    # Every sixth day, weekends included, from before the first price to after the last.
    instants = every_calendar_day(FIRST - timedelta(days=12), LAST + timedelta(days=20))[::6]
    primary, comparison = random_path(seed), random_path(seed + 100, date(2024, 4, 13))
    slices, comparison_slices = (slices_of(path, calendar, instants, window_days) for path in (primary, comparison))
    assert 40 < sum(item is not None for item in comparison_slices) < sum(item is not None for item in slices) < len(instants)

    windows = rolling.dated_windows(calendar, instants, window_days)
    samples, comparison_samples = samples_of(windows, primary, calendar), samples_of(windows, comparison, calendar)

    assert samples.present.tolist() == [item is not None for item in slices]
    assert [factor for factor, present in zip(windows.annualization.tolist(), samples.present, strict=True) if present] == [item.factor for item in slices if item is not None]
    assert_positions(samples, slices)
    # The rate of the Sharpe and the target of the Sortino are two parameters.
    for rate, target in ((0.0, 0.0), (0.03, 0.03), (0.03, 0.0), (0.0, 0.03)):
        assert_measures(rolling.window_ratios(samples, annual_risk_free_rate=rate, annual_target_return=target), judged_ratios(slices, rate=rate, target=target), f"rate {rate}, target {target}")
    assert_measures(rolling.window_comparison(samples, comparison_samples), judged_comparison(slices, comparison_slices))


def test_the_rates_default_to_zero():
    calendar = weekdays(FIRST, LAST)
    samples = samples_of(rolling.dated_windows(calendar, [LAST], 91), random_path(21), calendar)

    assert rolling.window_ratios(samples) == rolling.window_ratios(samples, annual_risk_free_rate=0.0, annual_target_return=0.0)


# =============================================================================
# Flat stretches and undefined ratios
# =============================================================================


@pytest.mark.parametrize("constant", [0.0, 0.004, -0.004])  # 0.004 has no exact binary form: its mean may be a digit away
@pytest.mark.parametrize("kind", CALENDARS)
def test_a_window_inside_a_flat_stretch_has_a_position_and_no_ratio(kind, constant):
    calendar = CALENDARS[kind](FIRST, date(2024, 12, 31))
    flat_from, flat_to = date(2024, 4, 1), date(2024, 9, 30)
    generator = random.Random(31)
    # Wild moves around the stretch: a running sum would carry their residue into it.
    noisy = [generator.uniform(-0.2, 0.2) for _ in calendar]
    flat = [constant if flat_from <= day <= flat_to else generator.uniform(-0.2, 0.2) for day in calendar]
    still = [0.001 if flat_from <= day <= flat_to else generator.uniform(-0.2, 0.2) for day in calendar]
    instants = every_calendar_day(date(2024, 3, 1), date(2024, 12, 31))
    inside = [row for row, instant in enumerate(instants) if flat_from <= instant - timedelta(days=91) and instant <= flat_to]
    assert len(inside) > 80
    slices = {name: slices_of(path_of(calendar, returns), calendar, instants, 91) for name, returns in (("noisy", noisy), ("flat", flat), ("still", still))}
    ratios = judged_ratios(slices["flat"])
    against_flat, flat_against_still = judged_comparison(slices["noisy"], slices["flat"]), judged_comparison(slices["flat"], slices["still"])
    undefined = [ratios["sharpe"], against_flat["beta"], against_flat["correlation"], flat_against_still["information_ratio"]] + ([ratios["sortino"]] if constant >= 0 else [])
    assert all(values[row] is None for values in undefined for row in inside), "premise: the scalar functions find no ratio there"

    windows = rolling.dated_windows(calendar, instants, 91)
    samples = {name: samples_of(windows, path_of(calendar, returns), calendar) for name, returns in (("noisy", noisy), ("flat", flat), ("still", still))}

    assert_positions(samples["flat"], slices["flat"])
    for rate in (0.0, 0.03):
        assert_measures(rolling.window_ratios(samples["flat"], annual_risk_free_rate=rate, annual_target_return=rate), judged_ratios(slices["flat"], rate=rate, target=rate), f"rate {rate}")
    assert_measures(rolling.window_comparison(samples["noisy"], samples["flat"]), against_flat, "noisy against flat")
    assert_measures(rolling.window_comparison(samples["flat"], samples["noisy"]), judged_comparison(slices["flat"], slices["noisy"]), "flat against noisy")
    assert_measures(rolling.window_comparison(samples["flat"], samples["still"]), flat_against_still, "flat against flat")
    # Undefined is not absent: the windows are there, with a volatility of zero.
    positions = rolling.window_positions(samples["flat"])
    assert all(samples["flat"].present[row] for row in inside)
    assert max(abs(positions.volatility[row]) for row in inside) <= 1e-15
    assert max(abs(positions.volatility_error[row]) for row in inside) <= 1e-15


BOUNDARY_DAYS = every_calendar_day(date(2026, 1, 1), date(2026, 1, 10))
SHAPE = [1.0, -1.0, 2.0, -1.0, 1.0, -1.0, 1.0, -2.0, 1.0, 1.0]
ORDINARY = [0.010, -0.020, 0.015, 0.012, -0.008, 0.003, -0.011, 0.006, 0.009, -0.004]
SHAPE_DEVIATION = metrics.sample_standard_deviation(SHAPE)
SHAPE_SHORTFALL = math.sqrt(math.fsum(min(value, 0.0) ** 2 for value in SHAPE) / len(SHAPE))


@pytest.mark.parametrize("times_the_tolerance", [0.99, 1.01])
@pytest.mark.parametrize("measure", ["sharpe", "sortino", "information_ratio", "correlation", "correlation-of-the-comparison", "beta"])
def test_a_ratio_is_undefined_exactly_where_the_scalar_one_is(measure, times_the_tolerance):
    """Each denominator just below and just above ``ZERO_TOLERANCE``: a deviation, but for the beta, which cuts on a variance."""
    limit = times_the_tolerance * metrics.ZERO_TOLERANCE
    scale = {"sortino": limit / SHAPE_SHORTFALL, "beta": math.sqrt(limit) / SHAPE_DEVIATION}.get(measure, limit / SHAPE_DEVIATION)
    tiny = [value * scale for value in SHAPE]
    primary, comparison = {"information_ratio": (tiny, [0.0] * 10), "correlation-of-the-comparison": (ORDINARY, tiny), "beta": (ORDINARY, tiny)}.get(measure, (tiny, ORDINARY))
    name = measure.partition("-")[0]
    paths = [path_of(BOUNDARY_DAYS, returns) for returns in (primary, comparison)]
    slices = [slices_of(path, BOUNDARY_DAYS, BOUNDARY_DAYS[-1:], 10) for path in paths]
    ratios, comparisons = judged_ratios(slices[0]), judged_comparison(*slices)
    assert ((ratios | comparisons)[name] == [None]) == (times_the_tolerance < 1), "premise: the scalar function cuts between the two"

    windows = rolling.dated_windows(BOUNDARY_DAYS, BOUNDARY_DAYS[-1:], 10)
    samples = [samples_of(windows, path, BOUNDARY_DAYS) for path in paths]

    assert_measures(rolling.window_ratios(samples[0]), ratios)
    assert_measures(rolling.window_comparison(*samples), comparisons)


def test_a_window_without_a_loss_has_a_sharpe_and_no_sortino():
    path = path_of(BOUNDARY_DAYS, [abs(value) for value in ORDINARY])
    slices = slices_of(path, BOUNDARY_DAYS, BOUNDARY_DAYS[-1:], 10)

    samples = samples_of(rolling.dated_windows(BOUNDARY_DAYS, BOUNDARY_DAYS[-1:], 10), path, BOUNDARY_DAYS)
    ratios = rolling.window_ratios(samples)

    assert ratios.sortino == [None]
    assert ratios.sharpe == pytest.approx(judged_ratios(slices)["sharpe"], rel=REL_TOLERANCE)
    # Above a target that some days miss, it has one.
    asked = rolling.window_ratios(samples, annual_target_return=3.0)
    assert asked.sortino == pytest.approx(judged_ratios(slices, target=3.0)["sortino"], rel=REL_TOLERANCE)


def test_a_series_against_itself():
    calendar = weekdays(FIRST, LAST)
    path = random_path(41)
    windows = rolling.dated_windows(calendar, [date(2025, 6, 1), LAST], 182)

    for other in (samples_of(windows, path, calendar), samples_of(windows, dict(path), calendar)):
        against_itself = rolling.window_comparison(samples_of(windows, path, calendar), other)
        assert (against_itself.active_return, against_itself.tracking_error, against_itself.information_ratio) == ([0.0, 0.0], [0.0, 0.0], [None, None])
        assert against_itself.beta == against_itself.correlation == pytest.approx([1.0, 1.0], rel=1e-12)


# =============================================================================
# One window is the period the risk page measures (B19)
# =============================================================================

HISTORY = date(2025, 9, 1)
END = date(2026, 3, 27)
HOLIDAYS = frozenset({date(2025, 12, 25), date(2026, 1, 1)})
OPEN_DAYS = [day for day in weekdays(HISTORY - timedelta(days=3), END) if day not in HOLIDAYS]


def random_closes(seed: int, days: Sequence[date]) -> dict[date, str]:
    generator = random.Random(seed)
    cents, closes = 10_000, {}
    for day in days:
        cents += generator.randint(-150, 160)
        closes[day] = str(Decimal(cents) / 100)
    return closes


def stored_every_day(closes: dict[date, str]) -> dict[date, str]:
    """The same closes as a source that stores a row on closed days too, repeating the last one."""
    rows: dict[date, str] = {}
    for day in every_calendar_day(min(closes), END):
        rows[day] = closes.get(day, rows.get(day - timedelta(days=1), ""))
    return rows


def dated_series(item, calendar: Sequence[date], baselines: Sequence[date]):
    """What ``window_samples`` asks of a series prepared on the union calendar."""
    returns = {point.date: point.value for point in item.prepared.returns.points}
    closes = {point.valuation_date: point.target_close for point in item.prepared.valuations.points}
    return [returns.get(day, NAN) for day in calendar], [closes.get(day) for day in calendar], [item.reference_closes.get(day) for day in baselines]


@pytest.mark.parametrize("window_days", [60, 91])
def test_a_window_gives_the_numbers_of_the_period_it_covers(window_days):
    """Asked for [start, end], the risk page prepares that period alone and measures it at its own factor. The window of the
    same days, read out of one long preparation, gives the same numbers."""
    first = HISTORY - timedelta(days=3)
    # The rate steps on Sundays, 21 December among them: the baseline of the 91 days that end on 22 March.
    rates = {day: str(Decimal("0.90") + Decimal(index % 5) / 100) for index, day in enumerate(day for day in every_calendar_day(first, END) if day.weekday() == 6 or day == first)}
    young_day = date(2025, 12, 22)
    readings = {
        1: DenseReading(dense_asset(1, random_closes(1, OPEN_DAYS), first=first)),
        2: DenseReading(dense_asset(2, stored_every_day(random_closes(2, OPEN_DAYS)), usd=rates, first=first)),
        3: DenseReading(dense_asset(3, random_closes(3, [day for day in OPEN_DAYS if day >= young_day]), first=first)),
    }
    instants = [date(2026, 2, 10), date(2026, 3, 17), date(2026, 3, 22), END]  # a Tuesday, a Tuesday, a Sunday, a Friday
    baselines = [instant - timedelta(days=window_days) for instant in instants]
    periods = []
    for instant, baseline in zip(instants, baselines, strict=True):
        usable = [asset_id for asset_id in readings if asset_id != 3 or young_day <= baseline]
        period = DateRangeModel(start=baseline + timedelta(days=1), end=instant)
        assert (period.end - period.start).days + 1 == window_days
        prepared = prepare_asset_series_set_from_readings([readings[asset_id] for asset_id in usable], requested_range=period, target_currency="EUR", market_holidays=HOLIDAYS)
        assert prepared.baseline_date == baseline, "premise: the period starts from the window's baseline"
        periods.append((prepared, {item.valuations.asset_id: [point.value for point in item.returns.points] for item in prepared.series}))
    union = prepare_union_calendar_series(list(readings.values()), requested_range=DateRangeModel(start=HISTORY, end=END), target_currency="EUR", market_holidays=HOLIDAYS, reference_days=baselines)
    series = {item.prepared.valuations.asset_id: item for item in union.series}
    slices = {asset_id: [Slice(returns[asset_id], prepared.annualization_factor) if asset_id in returns else None for prepared, returns in periods] for asset_id in readings}
    assert any(item is None for item in slices[3]) and any(item is not None for item in slices[3]), "premise: the young asset is there for some windows only"

    windows = rolling.dated_windows(union.calendar, instants, window_days)
    samples = {asset_id: rolling.window_samples(windows, *dated_series(item, union.calendar, baselines)) for asset_id, item in series.items()}

    assert windows.counts.tolist() == [prepared.n_observations for prepared, _returns in periods]
    assert windows.annualization.tolist() == [prepared.annualization_factor for prepared, _returns in periods]
    for asset_id, asset_samples in samples.items():
        assert_positions(asset_samples, slices[asset_id], f"asset {asset_id}")
        assert_measures(rolling.window_ratios(asset_samples, annual_risk_free_rate=0.03, annual_target_return=0.03), judged_ratios(slices[asset_id], rate=0.03, target=0.03), f"asset {asset_id}")
    for primary, comparison in ((1, 2), (2, 1), (3, 1)):
        assert_measures(rolling.window_comparison(samples[primary], samples[comparison]), judged_comparison(slices[primary], slices[comparison]), f"asset {primary} against {comparison}")


ONE_DAY = timedelta(days=1)


def january(day: int) -> date:
    """January 2026: the 5th is a Monday."""
    return date(2026, 1, day)


def assert_same_windows(actual, expected) -> None:
    """The same windows, bit for bit."""
    assert list(actual.instants) == list(expected.instants)
    assert list(actual.baselines) == list(expected.baselines)
    assert actual.first_index.tolist() == expected.first_index.tolist()
    assert actual.counts.tolist() == expected.counts.tolist()
    assert np.array_equal(actual.annualization, expected.annualization, equal_nan=True)
    assert actual.calendar_length == expected.calendar_length


# =============================================================================
# One length per instant
# =============================================================================


@pytest.mark.parametrize("sequence", [list, tuple])
def test_each_instant_can_have_its_own_length(sequence):
    windows = rolling.dated_windows(GAPPED, [january(9), january(11), january(20)], sequence([5, 3, 15]))

    assert list(windows.baselines) == [january(4), january(8), january(5)]
    assert windows.counts.tolist() == [3, 0, 3]  # the 5th, 6th and 7th; none; the 6th, 7th and 20th
    assert [int(windows.first_index[row]) for row in (0, 2)] == [0, 1]
    # 3 observations in 3 days, and 3 in 15.
    assert [windows.annualization[row] for row in (0, 2)] == [365.0, 73.0]
    assert math.isnan(windows.annualization[1])


@pytest.mark.parametrize("kind", CALENDARS)
def test_the_windows_of_many_lengths_are_those_asked_one_instant_at_a_time(kind):
    calendar = CALENDARS[kind](FIRST, LAST)
    instants = every_calendar_day(FIRST, LAST)[::9]
    lengths = random.Random(5).choices([1, 2, 30, 91, 365], k=len(instants))
    alone = [rolling.dated_windows(calendar, [instant], days) for instant, days in zip(instants, lengths, strict=True)]
    assert len({(instant - part.baselines[0]).days for instant, part in zip(instants, alone, strict=True)}) == 5

    together = rolling.dated_windows(calendar, instants, lengths)

    assert list(together.instants) == instants
    assert list(together.baselines) == [part.baselines[0] for part in alone]
    assert together.first_index.tolist() == [int(part.first_index[0]) for part in alone]
    assert together.counts.tolist() == [int(part.counts[0]) for part in alone]
    assert np.array_equal(together.annualization, [part.annualization[0] for part in alone], equal_nan=True)
    assert together.calendar_length == len(calendar)


def test_one_length_is_that_length_for_every_instant():
    calendar = weekdays(FIRST, LAST)
    instants = every_calendar_day(FIRST, LAST)[::9]
    one = rolling.dated_windows(calendar, instants, 91)

    assert_same_windows(rolling.dated_windows(calendar, instants, [91] * len(instants)), one)


def test_no_instants_and_no_lengths_give_no_windows():
    windows = rolling.dated_windows(GAPPED, [], [])

    assert (list(windows.instants), list(windows.baselines), windows.counts.tolist(), windows.annualization.tolist()) == ([], [], [], [])


@pytest.mark.parametrize(
    "lengths",
    [[5, 5, 0, 5, 5, 5], [5, 5, 5, 5, 5, -1], [5] * 5, [5] * 7, [5], []],
    ids=["a-zero", "a-negative", "one-short", "one-long", "one-for-all", "none"],
)
def test_the_lengths_are_one_per_instant_and_at_least_a_day(lengths):
    assert len(GAPPED_INSTANTS) == 6
    dated_windows = rolling.dated_windows

    with pytest.raises(ValueError):
        dated_windows(GAPPED, GAPPED_INSTANTS, lengths)


# =============================================================================
# The portfolio's windows are the historical measures of the period they cover
# =============================================================================

OPENED = date(2025, 9, 3)  # a Wednesday: the day the portfolio starts from zero
SEEN = date(2026, 6, 30)
PORTFOLIO_WINDOW = 120


def portfolio_index(seed: int) -> Path:
    """100 on the eve of the first day, then a move on each weekday, the first one included; still at weekends."""
    generator = random.Random(seed)
    value = Decimal("100")
    path = {OPENED - ONE_DAY: value}
    for day in every_calendar_day(OPENED, SEEN):
        if day.weekday() < 5:
            value = (value * (1 + Decimal(str(round(generator.gauss(0.0004, 0.01), 8))))).quantize(Decimal("0.000001"))
        path[day] = value
    return path


def series_of_the_period(path: Path, start: date, end: date, *, opened: date = OPENED) -> list[PerimeterStep]:
    """The portfolio's series over a period: it counts from the close of its first day, or from zero when the portfolio opens on it."""
    base = path[start - ONE_DAY if start == opened else start]
    steps: list[PerimeterStep] = []
    for day in every_calendar_day(start, end):
        if steps and path[day] == path[day - ONE_DAY]:
            steps[-1] = replace(steps[-1], through=day)
        else:
            steps.append(PerimeterStep(date=day, through=day, state=PerimeterState.MEASURED, period_return=path[day] / path[day - ONE_DAY] - 1, cumulative=path[day] / base - 1, opens_from_zero=day == opened))
    return steps


@pytest.mark.parametrize("first_day_observed", [True, False], ids=["first-day-observed", "first-day-not-observed"])
@pytest.mark.parametrize("seed", [21, 22])
def test_a_window_of_the_portfolio_gives_the_historical_measures_of_the_period_it_covers(seed, first_day_observed):
    path = portfolio_index(seed)
    observed = [day for day in weekdays(OPENED, SEEN) if first_day_observed or day != OPENED]
    first_full = OPENED + timedelta(days=PORTFOLIO_WINDOW - 1)
    instants = [first_full - ONE_DAY, first_full, *every_calendar_day(first_full + ONE_DAY, SEEN)[::5], SEEN]
    openings = [instant - timedelta(days=PORTFOLIO_WINDOW - 1) for instant in instants]
    assert openings[:2] == [OPENED - ONE_DAY, OPENED]
    assert {opening.weekday() for opening in openings} == set(range(7))

    baselines, slices = [], []
    for opening, instant in zip(openings, instants, strict=True):
        if opening < OPENED:
            baselines.append(None)
            slices.append(None)
            continue
        days = frozenset(day for day in observed if day >= opening)
        baseline, dates, returns, _days, factor, _coverage = portfolio_twrr_returns(series_of_the_period(path, opening, instant), days, opening_observed=opening == OPENED and first_day_observed)
        assert len(dates) == len(returns) > 70
        baselines.append(baseline)
        slices.append(Slice(list(returns), factor))
    assert baselines[1] == (OPENED - ONE_DAY if first_day_observed else OPENED)

    # The first day counts in the first window whether it is an observation or not: the level it opens at is the eve's.
    lengths = [PORTFOLIO_WINDOW if first_day_observed and opening == OPENED else PORTFOLIO_WINDOW - 1 for opening in openings]
    opening_levels = [None if opening < OPENED else path[opening - ONE_DAY if opening == OPENED else opening] for opening in openings]
    windows = rolling.dated_windows(observed, instants, lengths)
    samples = rolling.window_samples(windows, *returns_and_closes(path, observed), opening_levels)

    assert list(windows.baselines)[1:] == baselines[1:]
    assert windows.counts.tolist()[1:] == [len(item.returns) for item in slices[1:]]
    assert_positions(samples, slices)
    assert_measures(rolling.window_ratios(samples, annual_risk_free_rate=0.02, annual_target_return=0.01), judged_ratios(slices, rate=0.02, target=0.01))


# =============================================================================
# Two series on the days they share, by hand
# =============================================================================


def levels_of(levels: dict[int, str], openings: Sequence[str | None], number=Decimal):
    """The value at the end of each day of January 2026, and where each window opens."""
    return rolling.DatedLevels([january(day) for day in levels], [number(value) for value in levels.values()], [None if value is None else number(value) for value in openings])


def assert_window(samples, row: int, returns: list[float], window_return: float) -> None:
    assert samples.present[row]
    assert samples.values[row][samples.inside[row]].tolist() == pytest.approx(returns, rel=1e-12)
    assert samples.window_return[row] == pytest.approx(window_return, rel=1e-12)


@pytest.mark.parametrize("comparison_number", [Decimal, float])
def test_a_move_on_a_day_only_one_series_has_is_compounded(comparison_number):
    # Both have the 5th and the 9th. The primary alone has the 6th and the 10th, the comparison the 4th, the 7th and the 11th.
    # The levels on the baseline, the 3rd, are not where the window opens: a portfolio that starts that day opens at the eve's.
    primary_levels = {3: "80", 5: "110", 6: "99", 9: "118.8", 10: "150"}
    comparison_levels = {3: "160", 4: "252", 5: "210", 7: "189", 9: "226.8", 11: "300"}
    windows = rolling.dated_windows([january(day) for day in primary_levels], [january(11)], 8)
    assert windows.baselines == (january(3),)

    primary, comparison = rolling.common_day_samples(windows, levels_of(primary_levels, ["100"], float), levels_of(comparison_levels, ["200"], comparison_number))

    # From the 5th to the 9th both gain 8%: without the 6th and the 7th each would have gained 20%.
    assert_window(primary, 0, [0.10, 0.08], 0.188)
    assert_window(comparison, 0, [0.05, 0.08], 0.134)
    shared = primary.windows
    assert shared is comparison.windows
    assert (list(shared.instants), list(shared.baselines)) == ([january(11)], [january(3)])
    assert (shared.calendar_length, shared.first_index.tolist(), shared.counts.tolist()) == (3, [1], [2])  # the 3rd, the 5th and the 9th
    assert shared.annualization.tolist() == pytest.approx([2 * 365 / 6], rel=1e-15)  # to the 9th, the last day both have
    assert rolling.window_comparison(primary, comparison).active_return == pytest.approx([0.188 - 0.134], rel=1e-12)


LEADING = {
    # The comparison has no day of the window up to the 6th: it is worth there what it opened at.
    "no-comparison-day-before": ({5: "125", 6: "120", 7: "132", 9: "118.8"}, {7: "210", 9: "231"}, 6),
    # It has the 5th and the 6th, days the primary lacks: it is worth 250 on the 7th.
    "a-comparison-day-before": ({7: "120", 8: "132", 9: "118.8"}, {5: "300", 6: "250", 8: "262.5", 9: "288.75"}, 7),
    # It has the 6th, after the day dropped: its move from the 5th to the 7th is one.
    "a-comparison-day-between": ({5: "120", 7: "132", 9: "118.8"}, {6: "300", 7: "210", 9: "231"}, 5),
}


@pytest.mark.parametrize("name", LEADING)
def test_the_first_primary_days_the_comparison_lacks_are_dropped(name):
    """The window then starts on the last of them. The 2nd, before the window, is a day of both and says nothing about it."""
    inside_primary, inside_comparison, start = LEADING[name]
    primary_levels, comparison_levels = {2: "70", **inside_primary}, {2: "140", **inside_comparison}
    windows = rolling.dated_windows([january(day) for day in primary_levels], [january(9)], 5)
    assert windows.baselines == (january(4),)

    primary, comparison = rolling.common_day_samples(windows, levels_of(primary_levels, ["100"]), levels_of(comparison_levels, ["200"]))

    # 120 to 132 to 118.8, not from the 100 the window opened at.
    assert_window(primary, 0, [0.10, -0.10], -0.01)
    assert_window(comparison, 0, [0.05, 0.10], 0.155)
    shared = primary.windows
    assert shared is comparison.windows
    assert list(shared.baselines) == [january(start)]
    assert (shared.calendar_length, shared.first_index.tolist(), shared.counts.tolist()) == (3, [1], [2])
    assert shared.annualization.tolist() == pytest.approx([2 * 365 / (9 - start)], rel=1e-15)


def test_a_day_can_open_a_window_and_be_inside_another():
    """The comparison lacks the 7th: the first window runs across it, the second starts there. Each opens at its own level."""
    primary_levels = {5: "110", 6: "121", 7: "110", 8: "133.1", 9: "119.79", 12: "125"}
    comparison_levels = {5: "210", 6: "220.5", 8: "242.55", 9: "254.6775"}
    windows = rolling.dated_windows([january(day) for day in primary_levels], [january(9), january(12)], [5, 6])
    assert windows.baselines == (january(4), january(6))

    primary, comparison = rolling.common_day_samples(windows, levels_of(primary_levels, ["100", "121"]), levels_of(comparison_levels, ["200", "220.5"]))

    assert list(primary.windows.baselines) == [january(4), january(7)]
    assert primary.windows.counts.tolist() == [4, 2]
    assert primary.windows.annualization.tolist() == pytest.approx([4 * 365 / 5, 2 * 365 / 2], rel=1e-15)
    assert_window(primary, 0, [0.10, 0.10, 0.10, -0.10], 0.1979)
    assert_window(primary, 1, [0.21, -0.10], 0.089)
    assert_window(comparison, 0, [0.05, 0.05, 0.10, 0.05], 0.2733875)
    assert_window(comparison, 1, [0.10, 0.05], 0.155)


MIXED_NUMBERS = {
    "decimal-days": (lambda _index: Decimal, float),
    "decimal-openings": (lambda _index: float, Decimal),
    "a-mix-of-days": (lambda index: Decimal if index % 2 else float, float),
}


@pytest.mark.parametrize("mix", MIXED_NUMBERS)
@pytest.mark.parametrize("side", ["primary", "comparison"])
def test_decimals_and_floats_in_one_series_give_the_numbers_of_the_floats(side, mix):
    """The comparison lacks the 6th and the 7th: the first window opens on the 7th, at the level of a day, the second where asked."""
    number_of_day, number_of_opening = MIXED_NUMBERS[mix]
    days = {"primary": [january(day) for day in (6, 7, 8, 9, 12)], "comparison": [january(day) for day in (5, 8, 9, 12)]}
    levels = {"primary": ["110.1", "121.7", "133.3", "119.9", "125.3"], "comparison": ["210.1", "220.7", "242.9", "254.3"]}
    openings = {"primary": ["100.3", "104.9"], "comparison": ["200.7", "205.1"]}
    windows = rolling.dated_windows(days["primary"], [january(9), january(12)], 5)
    floats = {name: rolling.DatedLevels(days[name], [float(value) for value in levels[name]], [float(value) for value in openings[name]]) for name in days}
    mixed = rolling.DatedLevels(days[side], [number_of_day(index)(value) for index, value in enumerate(levels[side])], [number_of_opening(value) for value in openings[side]])
    assert {type(value) for value in (*mixed.levels, *mixed.opening_levels)} == {Decimal, float}

    wanted = rolling.common_day_samples(windows, **floats)
    actual = rolling.common_day_samples(windows, **(floats | {side: mixed}))

    assert wanted[0].present.tolist() == [True, True]
    assert list(wanted[0].windows.baselines) == [january(7), january(7)]
    assert_same_windows(actual[0].windows, wanted[0].windows)
    for one, other in zip(actual, wanted, strict=True):
        assert one.values.tolist() == other.values.tolist()
        assert one.window_return.tolist() == other.window_return.tolist()


# =============================================================================
# Two series on the days they share, against today's comparison
# =============================================================================


def without_holidays(days: Sequence[date], seed: int) -> list[date]:
    """One day in six is a holiday, each calendar its own."""
    generator = random.Random(seed)
    return [day for day in days if generator.random() > 1 / 6]


OWN_CALENDARS = {
    "every-day-comparison": lambda _seed: (weekdays(FIRST, LAST), every_calendar_day(FIRST, LAST)),
    "every-day-primary": lambda _seed: (every_calendar_day(FIRST, LAST), weekdays(FIRST, LAST)),
    "own-holidays": lambda seed: (without_holidays(weekdays(FIRST, LAST), seed), without_holidays(weekdays(FIRST, LAST), seed + 1000)),
}


def points_inside(path: Path, days: Sequence[date], baseline: date, instant: date) -> list[tuple[date, date, float]]:
    """The returns of a series inside a window, each with its day and the one it runs from; the first runs from the baseline."""
    inside = [baseline, *(day for day in days if baseline < day <= instant)]
    return [(day, before, float_price_return(path[before], path[day])) for before, day in zip(inside, inside[1:], strict=False)]


def common_slices(primary: tuple[Path, Sequence[date]], comparison: tuple[Path, Sequence[date]], baseline: date, instant: date) -> tuple[date | None, Slice | None, Slice | None]:
    """The judge of one window, today's pairs of two series, each a path and its days: where the first pair starts, and each side's slice."""
    if baseline not in primary[0] or baseline not in comparison[0]:
        return None, None, None
    points = points_inside(*primary, baseline, instant)
    pairs = _pair_over_primary_spans([day for day, _before, _return in points], [value for _day, _before, value in points], baseline, points_inside(*comparison, baseline, instant))
    if len(pairs) < 2:
        return None, None, None
    factor = observed_annualization(len(pairs), pairs[0].span_start, pairs[-1].point_date)[1]
    return pairs[0].span_start, Slice([pair.primary_return for pair in pairs], factor), Slice([pair.comparison_return for pair in pairs], factor)


@pytest.mark.parametrize("name", OWN_CALENDARS)
@pytest.mark.parametrize("seed", [31, 32, 33])
def test_the_measures_on_the_common_days_are_those_of_the_comparison_of_today(seed, name):
    primary_path, comparison_path = random_path(seed), random_path(seed + 100, first=date(2024, 3, 6))  # the comparison is younger
    primary_days, comparison_days = OWN_CALENDARS[name](seed)
    comparison_days = [day for day in comparison_days if day in comparison_path]
    instants = every_calendar_day(FIRST, LAST)[::5]
    lengths = random.Random(seed).choices([6, 30, 91], k=len(instants))
    baselines = [instant - timedelta(days=days) for instant, days in zip(instants, lengths, strict=True)]

    judged_windows = [common_slices((primary_path, primary_days), (comparison_path, comparison_days), baseline, instant) for baseline, instant in zip(baselines, instants, strict=True)]
    starts, primary_slices, comparison_slices = (list(column) for column in zip(*judged_windows, strict=True))
    moved = [start != baseline for start, baseline in zip(starts, baselines, strict=True) if start is not None]
    assert starts.count(None) >= 10  # the comparison has no price on those baselines
    assert (sum(moved) >= 10) == (name != "every-day-comparison")
    assert not all(moved)

    primary, comparison = rolling.common_day_samples(
        rolling.dated_windows(primary_days, instants, lengths),
        rolling.DatedLevels(primary_days, [float(primary_path[day]) for day in primary_days], [float(primary_path[day]) if day in primary_path else None for day in baselines]),
        rolling.DatedLevels(comparison_days, [comparison_path[day] for day in comparison_days], [comparison_path.get(day) for day in baselines]),
    )

    present = [start is not None for start in starts]
    assert primary.present.tolist() == comparison.present.tolist() == present
    shared = primary.windows
    assert shared.calendar_length == len(set(primary_days) & set(comparison_days))
    assert [day for day, full in zip(shared.baselines, present, strict=True) if full] == [start for start in starts if start is not None]
    assert shared.counts[present].tolist() == [len(item.returns) for item in primary_slices if item is not None]
    assert shared.annualization[present].tolist() == pytest.approx([item.factor for item in primary_slices if item is not None], rel=1e-15)
    expected = judged_comparison(primary_slices, comparison_slices)
    assert set(expected) == set(COMPARISON_FIELDS)
    assert_measures(rolling.window_comparison(primary, comparison), expected)
    # Each side on its own as well: the reference's own point is read on the same days.
    for samples, slices, label in ((primary, primary_slices, "primary"), (comparison, comparison_slices, "comparison")):
        assert_positions(samples, slices, label)
        assert_measures(rolling.window_ratios(samples, annual_risk_free_rate=0.02), judged_ratios(slices, rate=0.02), label)


@pytest.mark.parametrize("kind", CALENDARS)
def test_on_one_calendar_the_common_days_are_all_the_days(kind):
    calendar = CALENDARS[kind](FIRST, LAST)
    instants = every_calendar_day(FIRST, LAST)[::7]
    windows = rolling.dated_windows(calendar, instants, 91)
    paths = [random_path(41), random_path(42)]
    plain = [samples_of(windows, path, calendar) for path in paths]
    assert 0 < plain[0].present.sum() < len(instants)

    common = rolling.common_day_samples(windows, *(rolling.DatedLevels(calendar, [path[day] for day in calendar], [path.get(day) for day in windows.baselines]) for path in paths))

    assert_same_windows(common[0].windows, windows)
    wanted = rolling.window_comparison(*plain)
    assert_measures(rolling.window_comparison(*common), {field: getattr(wanted, field) for field in COMPARISON_FIELDS})
    for actual, expected in zip(common, plain, strict=True):
        assert actual.present.tolist() == expected.present.tolist()
        np.testing.assert_allclose(actual.values, expected.values, rtol=REL_TOLERANCE, atol=ABS_TOLERANCE)


# =============================================================================
# A day lost to the portfolio
# =============================================================================

RECIPE_WINDOW = 30


@dataclass(frozen=True)
class LostDay:
    """A portfolio that loses a day: a return of −100 %, or one nobody knows.

    The caller holds that day still in the chain of levels and gives no opening level to the windows that hold it. The judge
    reads two series that know nothing of it: the one before it, and the one that starts on it from another level.
    """

    day: date
    before: Path
    after: Path
    chain: dict[date, float]
    instants: list[date]
    baselines: list[date]

    def opening_levels(self) -> list[float | None]:
        return [None if baseline < self.day <= instant else self.chain.get(baseline) for baseline, instant in zip(self.baselines, self.instants, strict=True)]

    def series_of(self, baseline: date, instant: date) -> Path:
        """The series that holds the whole window; none does when the window holds the day."""
        return self.before if instant < self.day else self.after if baseline >= self.day else {}


def lost_day(day: date, seed: int) -> LostDay:
    before = {other: value for other, value in random_path(seed).items() if other < day}
    after = random_path(seed + 1, first=day)
    still = float(before[day - ONE_DAY])
    chain = {other: float(value) for other, value in before.items()} | {other: still * float(value / after[day]) for other, value in after.items()}
    ends_of_interest = {day - ONE_DAY, day, day + timedelta(days=RECIPE_WINDOW - 1), day + timedelta(days=RECIPE_WINDOW)}
    instants = sorted({*every_calendar_day(FIRST, LAST)[::4], *ends_of_interest})
    return LostDay(day, before, after, chain, instants, [instant - timedelta(days=RECIPE_WINDOW) for instant in instants])


LOST_DAYS = {"a-day-read": date(2024, 11, 6), "a-day-not-read": date(2024, 11, 9)}  # a Wednesday, a Saturday


def assert_lost_windows(lost: LostDay, present: list[bool]) -> None:
    """The judge itself: the windows that hold the day are absent, the last one before it and the first one after it are not."""
    by_instant = dict(zip(lost.instants, present, strict=True))
    first_after = lost.day + timedelta(days=RECIPE_WINDOW)
    assert [by_instant[instant] for instant in (lost.day - ONE_DAY, lost.day, first_after - ONE_DAY, first_after)] == [True, False, False, True]
    assert all(full == (not lost.day <= instant < first_after) for instant, full in by_instant.items() if instant >= FIRST + timedelta(days=RECIPE_WINDOW))


@pytest.mark.parametrize("name", LOST_DAYS)
@pytest.mark.parametrize("seed", [51, 61])
def test_a_lost_day_costs_the_windows_that_hold_it_and_no_other(seed, name):
    lost, calendar = lost_day(LOST_DAYS[name], seed), weekdays(FIRST, LAST)
    assert (lost.day in calendar) == (name == "a-day-read")
    slices = [slices_of(lost.series_of(baseline, instant), calendar, [instant], RECIPE_WINDOW)[0] for baseline, instant in zip(lost.baselines, lost.instants, strict=True)]
    present = [item is not None for item in slices]
    assert_lost_windows(lost, present)

    samples = rolling.window_samples(rolling.dated_windows(calendar, lost.instants, RECIPE_WINDOW), *returns_and_closes(lost.chain, calendar), lost.opening_levels())

    assert samples.present.tolist() == present
    assert_positions(samples, slices)
    assert_measures(rolling.window_ratios(samples, annual_risk_free_rate=0.02), judged_ratios(slices, rate=0.02))


@pytest.mark.parametrize("calendars", OWN_CALENDARS)
@pytest.mark.parametrize("name", LOST_DAYS)
def test_a_lost_day_costs_both_series_the_windows_that_hold_it_and_no_other(name, calendars):
    lost, comparison_path = lost_day(LOST_DAYS[name], 71), random_path(81)
    primary_days, comparison_days = OWN_CALENDARS[calendars](71)
    judged_windows = [common_slices((lost.series_of(baseline, instant), primary_days), (comparison_path, comparison_days), baseline, instant) for baseline, instant in zip(lost.baselines, lost.instants, strict=True)]
    starts, primary_slices, comparison_slices = (list(column) for column in zip(*judged_windows, strict=True))
    present = [start is not None for start in starts]
    assert_lost_windows(lost, present)

    primary, comparison = rolling.common_day_samples(
        rolling.dated_windows(primary_days, lost.instants, RECIPE_WINDOW),
        rolling.DatedLevels(primary_days, [lost.chain[day] for day in primary_days], lost.opening_levels()),
        rolling.DatedLevels(comparison_days, [comparison_path[day] for day in comparison_days], [comparison_path.get(baseline) for baseline in lost.baselines]),
    )

    assert primary.present.tolist() == comparison.present.tolist() == present
    assert [day for day, full in zip(primary.windows.baselines, present, strict=True) if full] == [start for start in starts if start is not None]
    assert_measures(rolling.window_comparison(primary, comparison), judged_comparison(primary_slices, comparison_slices))
    assert_positions(primary, primary_slices, "primary")
    assert_positions(comparison, comparison_slices, "comparison")


# =============================================================================
# Absent windows, and refusals
# =============================================================================


def measures_of(primary, comparison) -> dict[str, list[float | None]]:
    """Every measure of a pair of series, by name."""
    compared = rolling.window_comparison(primary, comparison)
    measures = {field: getattr(compared, field) for field in COMPARISON_FIELDS}
    for side, samples in (("primary", primary), ("comparison", comparison)):
        positions, ratios = rolling.window_positions(samples), rolling.window_ratios(samples)
        measures |= {f"{side} {field}": getattr(positions, field) for field in ("volatility", "expected_return", "volatility_error", "expected_return_error", "window_return")}
        measures |= {f"{side} {field}": getattr(ratios, field) for field in ("sharpe", "sortino")}
    return measures


def test_a_window_without_a_start_or_with_fewer_than_two_common_days_is_absent():
    # Common: the 5th, the 6th, the 12th, the 19th and the 20th. Five windows of five days each.
    primary_levels = {5: "101", 6: "99", 12: "102", 13: "104", 19: "103", 20: "101", 26: "100", 27: "105"}
    comparison_levels = {5: "201", 6: "199", 12: "205", 14: "204", 19: "203", 20: "198", 28: "206"}
    instants = [january(day) for day in (9, 9, 16, 23, 30)]
    primary_openings = ["100", None, "99", "104", "101"]
    windows = rolling.dated_windows([january(day) for day in primary_levels], instants, 5)
    assert windows.counts.tolist() == [2, 2, 2, 2, 2]

    for comparison_openings, present in ((["200", "200", "199", "204", "198"], [True, False, False, True, False]), ([None, "200", "199", "204", "198"], [False, False, False, True, False])):
        primary, comparison = rolling.common_day_samples(windows, levels_of(primary_levels, primary_openings), levels_of(comparison_levels, comparison_openings))

        assert primary.windows.counts.tolist() == [2, 2, 1, 2, 0]
        assert primary.present.tolist() == comparison.present.tolist() == present
        for name, values in measures_of(primary, comparison).items():
            assert [value is not None for value in values] == present, name


@pytest.mark.parametrize("openings", [(None, "200"), ("100", None)], ids=["primary", "comparison"])
def test_a_start_that_moves_gives_no_level_to_a_series_that_opened_without_one(openings):
    primary_levels, comparison_levels, start = LEADING["a-comparison-day-before"]
    windows = rolling.dated_windows([january(day) for day in primary_levels], [january(9)], 5)

    primary, comparison = rolling.common_day_samples(windows, levels_of(primary_levels, openings[:1]), levels_of(comparison_levels, openings[1:]))

    assert (list(primary.windows.baselines), primary.windows.counts.tolist()) == ([january(start)], [2])
    for name, values in measures_of(primary, comparison).items():
        assert values == [None], name


@pytest.mark.parametrize("comparison_levels", [{6: "200", 8: "210"}, {}], ids=["no-day-in-common", "no-days"])
def test_two_series_without_a_common_day_have_no_measure(comparison_levels):
    primary_levels = {5: "101", 7: "99", 9: "102"}
    windows = rolling.dated_windows([january(day) for day in primary_levels], [january(9), january(12)], 5)

    primary, comparison = rolling.common_day_samples(windows, levels_of(primary_levels, ["100", "99"]), levels_of(comparison_levels, ["200", "200"]))

    assert primary.windows.calendar_length == 0
    assert primary.windows.counts.tolist() == [0, 0]
    for name, values in measures_of(primary, comparison).items():
        assert values == [None, None], name


def test_no_instants_give_no_common_windows():
    windows = rolling.dated_windows([january(5), january(6)], [], 5)
    levels = {5: "101", 6: "99"}

    primary, comparison = rolling.common_day_samples(windows, levels_of(levels, []), levels_of(levels, []))

    assert set(map(tuple, measures_of(primary, comparison).values())) == {()}


GOOD_LEVELS = {"days": [january(5), january(6), january(7)], "levels": [101.0, 99.0, 102.0], "opening_levels": [100.0, 99.0]}
BAD_LEVELS = {
    "a-level-short": {"levels": [101.0, 99.0]},
    "a-level-long": {"levels": [101.0, 99.0, 102.0, 103.0]},
    "an-opening-short": {"opening_levels": [100.0]},
    "an-opening-long": {"opening_levels": [100.0, 99.0, 98.0]},
    "a-day-repeated": {"days": [january(5), january(6), january(6)]},
    "days-descending": {"days": [january(5), january(7), january(6)]},
}


@pytest.mark.parametrize("bad", BAD_LEVELS)
@pytest.mark.parametrize("side", ["primary", "comparison"])
def test_a_series_of_levels_that_does_not_fit_is_refused(side, bad):
    windows = rolling.dated_windows(GOOD_LEVELS["days"], [january(8), january(9)], 4)
    common_day_samples, dated_levels = rolling.common_day_samples, rolling.DatedLevels
    fits = {"primary": GOOD_LEVELS, "comparison": GOOD_LEVELS}
    assert common_day_samples(windows, *(dated_levels(**fields) for fields in fits.values()))[0].present.tolist() == [True, True]
    refused = fits | {side: GOOD_LEVELS | BAD_LEVELS[bad]}

    with pytest.raises(ValueError):
        common_day_samples(windows, *(dated_levels(**fields) for fields in refused.values()))


NOT_A_LEVEL = {"zero": 0.0, "negative": -5.0, "nan": math.nan, "infinite": math.inf, "decimal-zero": Decimal("0"), "decimal-nan": Decimal("NaN")}


@pytest.mark.parametrize("value", NOT_A_LEVEL)
@pytest.mark.parametrize("field", ["levels", "opening_levels"])
@pytest.mark.parametrize("side", ["primary", "comparison"])
def test_a_level_that_is_not_a_positive_number_is_refused_even_in_an_absent_window(side, field, value):
    """The bad daily level is on the 2nd, which no window holds and the other series lacks."""
    window = rolling.dated_windows([january(5), january(6)], [january(8)], 4)
    common_day_samples, dated_levels = rolling.common_day_samples, rolling.DatedLevels
    other = "comparison" if side == "primary" else "primary"

    def series(first_level, opening, other_opening):
        return {side: dated_levels([january(2), january(5), january(6)], [first_level, 101.0, 99.0], [opening]), other: dated_levels([january(5), january(6)], [201.0, 199.0], [other_opening])}

    bad_level, bad_opening = (NOT_A_LEVEL[value], 100.0) if field == "levels" else (98.0, NOT_A_LEVEL[value])
    for other_opening, present in ((200.0, True), (None, False)):
        assert common_day_samples(window, **series(98.0, 100.0, other_opening))[0].present.tolist() == [present]
        with pytest.raises(ValueError):
            common_day_samples(window, **series(bad_level, bad_opening, other_opening))
