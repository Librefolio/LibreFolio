"""The oracle of the windows counted in calendar days (TJ-B1): ``risk/rolling.py`` against the scalar functions in a loop.

A window ends on an instant and holds the return dates of the calendar days behind it; its first return runs from the value
on the baseline, the day before the window opens. The judge takes the exact slice of observations of each window and calls
the scalar functions of ``risk/metrics.py`` on it, one window at a time, with the tolerance of ``test_risk_metrics_oracle.py``.

Pure: no database, no network. The API is reached through its modules, so a missing function fails the case that needs it,
after the case has checked its own premises on the scalar functions.
"""

from __future__ import annotations

import math
import random
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

import numpy as np
import pytest

from backend.app.schemas.common import DateRangeModel
from backend.app.services.financial_math.returns import float_price_return, observed_annualization, positive_annualization_factor
from backend.app.services.market_series import prepare_asset_series_set_from_readings, prepare_union_calendar_series
from backend.app.services.risk import metrics, rolling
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


def assert_positions(samples, slices: Sequence[Slice | None], label: str = "") -> None:
    positions = rolling.window_positions(samples)
    volatility = judged(slices, metrics.annualized_volatility)
    assert_measures(
        positions,
        {
            "volatility": volatility,
            "expected_return": judged(slices, metrics.annualized_expected_return),
            "window_return": judged(slices, lambda returns, _factor: metrics.compounded_return(returns)),
            "volatility_error": [None if item is None else metrics.volatility_standard_error(value, len(item.returns)) for item, value in zip(slices, volatility, strict=True)],
            "expected_return_error": [None if item is None else metrics.expected_return_standard_error(value, len(item.returns), item.factor) for item, value in zip(slices, volatility, strict=True)],
        },
        label,
    )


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
