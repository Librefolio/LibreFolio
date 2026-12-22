"""The statistics of a return series over rolling windows, every window in one vectorised pass.

Each function publishes, window by window, what the scalar function of :mod:`backend.app.services.risk.metrics` answers
for that window's observations; the loops kept here are the reference the oracle compares them with. Read by the rolling
signals.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from typing import Optional

import numpy as np
import pandas as pd

from backend.app.services.financial_math.returns import positive_annualization_factor
from backend.app.services.risk.metrics import ZERO_TOLERANCE, daily_risk_free_rate


def rolling_single_values(
    returns: Sequence[float],
    window: int,
    metric: Callable[[Sequence[float]], Optional[float]],
) -> tuple[list[Optional[float]], int]:
    """Evaluate a rolling metric and retain the initial valuation alignment.

    Kept after the vectorised helpers landed, deliberately. This loop is metric-agnostic
    and therefore cannot itself be vectorised — handing an arbitrary ``Callable`` to
    ``rolling().apply()`` leaves it interpreted. Its value now is as the **executable
    reference semantics**: the oracle drives the vectorised helpers and this loop over
    the same samples and asserts both the values and the undefined count agree. Delete
    it and the migration loses the only thing that proves it did not change behaviour.
    """
    values: list[Optional[float]] = [None]
    undefined_windows = 0
    for end_index in range(len(returns)):
        if end_index + 1 < window:
            values.append(None)
            continue
        value = metric(returns[end_index + 1 - window : end_index + 1])
        undefined_windows += value is None
        values.append(value)
    return values, undefined_windows


def rolling_pair_values(
    primary: Sequence[float],
    comparison: Sequence[float],
    window: int,
    metric: Callable[[Sequence[float], Sequence[float]], Optional[float]],
) -> tuple[list[Optional[float]], int]:
    """Evaluate a paired rolling metric on an already aligned joint calendar.

    Reference semantics for :func:`rolling_beta_values`; see :func:`rolling_single_values`.
    """
    if len(primary) != len(comparison):
        raise ValueError("prepared primary and comparison returns are not aligned")
    values: list[Optional[float]] = [None]
    undefined_windows = 0
    for end_index in range(len(primary)):
        if end_index + 1 < window:
            values.append(None)
            continue
        value = metric(
            primary[end_index + 1 - window : end_index + 1],
            comparison[end_index + 1 - window : end_index + 1],
        )
        undefined_windows += value is None
        values.append(value)
    return values, undefined_windows


def _assemble_rolling_values(
    computed: np.ndarray,
    undefined: np.ndarray,
    window: int,
    observations: int,
) -> tuple[list[Optional[float]], int]:
    """Translate a vectorised result back into the ``(values, undefined_windows)`` contract.

    Three things happen here, and all three are the reason M1 is not a one-line swap.

    1. The leading ``None`` re-establishes the valuation baseline, so the output is
       one entry longer than the return series and aligns to the price points.
    2. Warm-up is decided **by index**, never by looking at the value. ``rolling``
       emits ``NaN`` both for a window that does not exist yet and for a window whose
       statistic is undefined; the two are the same float and cannot be told apart
       afterwards. Positions before ``window - 1`` are warm-up by construction.
    3. Only genuinely undefined full windows are counted, because that count drives a
       user-visible warning.
    """
    if observations < window:
        return [None] * (observations + 1), 0

    values: list[Optional[float]] = [None] * window
    undefined_windows = 0
    for index in range(window - 1, observations):
        if bool(undefined[index]):
            values.append(None)
            undefined_windows += 1
        else:
            values.append(float(computed[index]))
    return values, undefined_windows


def _require_dispersion_window(window: int) -> None:
    """Reject a window too narrow for a ``ddof=1`` statistic, exactly as the loop does.

    The scalar path reaches ``sample_variance``, which refuses a single observation. The
    vectorised path would instead reach pandas, whose ``calc_var`` needs ``nobs > ddof``
    and answers ``NaN`` — and ``NaN`` is not what the undefined test inspects, because
    that test correctly looks at the denominator. Every cell would therefore be published
    as a value, with an undefined count of zero, and the ``NaN`` would only surface much
    later as a Pydantic failure against ``SignalValuePoint.value`` (``FiniteFloat``).
    Raising here keeps the two paths on the same behaviour and the error at the cause.
    """
    if window < 2:
        raise ValueError("sample variance requires at least two observations")


def rolling_annualized_volatility_values(
    returns: Sequence[float],
    window: int,
    annualization_factor: float,
    *,
    scale: float = 1.0,
) -> tuple[list[Optional[float]], int]:
    """Annualize rolling sample volatility (``ddof=1``), vectorised.

    Never undefined: a zero-dispersion window has zero volatility, which is a perfectly
    defined answer. Only ratios that divide by it become undefined.
    """
    observations = len(returns)
    if observations < window:
        return [None] * (observations + 1), 0
    _require_dispersion_window(window)
    factor = positive_annualization_factor(annualization_factor)
    series = pd.Series(returns, dtype="float64")
    volatility = series.rolling(window).std(ddof=1) * math.sqrt(factor) * scale
    return _assemble_rolling_values(
        volatility.to_numpy(),
        np.zeros(observations, dtype=bool),
        window,
        observations,
    )


def rolling_annualized_sharpe_values(
    returns: Sequence[float],
    window: int,
    annualization_factor: float,
    *,
    annual_risk_free_rate: float = 0.0,
) -> tuple[list[Optional[float]], int]:
    """Annualize the rolling Sharpe ratio, vectorised, preserving the undefined windows.

    The undefined test is applied to the rolling standard deviation with the same
    absolute tolerance the scalar metric uses, so the two paths place the boundary in
    exactly the same spot. Reading the output ``NaN`` instead would conflate warm-up
    with undefined and silently drop a user-visible warning.
    """
    observations = len(returns)
    if observations < window:
        return [None] * (observations + 1), 0
    _require_dispersion_window(window)
    factor = positive_annualization_factor(annualization_factor)
    period_risk_free_rate = daily_risk_free_rate(annual_risk_free_rate, factor)
    series = pd.Series(returns, dtype="float64")
    deviation = series.rolling(window).std(ddof=1)
    excess_mean = (series - period_risk_free_rate).rolling(window).mean()
    sharpe = excess_mean / deviation * math.sqrt(factor)
    undefined = np.abs(deviation.to_numpy()) <= ZERO_TOLERANCE
    return _assemble_rolling_values(sharpe.to_numpy(), undefined, window, observations)


def _window_sums(values: np.ndarray, window: int) -> np.ndarray:
    """Each full window's sum, computed afresh — aligned to the window's last index, ``NaN`` before the first.

    Not ``rolling().sum()``, which updates its sum incrementally: whether it lands on an exact zero once the last loss
    leaves the window depends on that update (on the oracle's sample it does). Summing each window anew makes a window
    without a loss exactly zero by construction, as the scalar path finds it — a residue would put ``NaN`` under a
    square root, or pass the undefined test and publish an Omega of 1e12.
    """
    sums = np.full(values.shape[0], np.nan)
    sums[window - 1 :] = np.lib.stride_tricks.sliding_window_view(values, window).sum(axis=1)
    return sums


def _shortfalls_below_target(
    returns: Sequence[float],
    window: int,
    annualization_factor: float,
    annual_target_return: float,
    *,
    measure: str,
) -> tuple[np.ndarray, float, float]:
    """The returns as an array, the annualization factor and the per-observation target, checked as the scalar path does.

    A window of one is refused with the scalar path's own sentence (``_sortino_inputs`` in ``risk/metrics.py``), so a
    caller cannot tell the two paths apart.
    """
    if window < 2:
        raise ValueError(f"{measure} requires at least two observations")
    factor = positive_annualization_factor(annualization_factor)
    target_daily = daily_risk_free_rate(annual_target_return, factor)
    return np.asarray(returns, dtype="float64"), factor, target_daily


def rolling_annualized_downside_deviation_values(
    returns: Sequence[float],
    window: int,
    annualization_factor: float,
    *,
    annual_target_return: float = 0.0,
    scale: float = 1.0,
) -> tuple[list[Optional[float]], int]:
    """The rolling semi-deviation: ``annualized_downside_deviation`` of each window, vectorised (RN-22).

    Over ``T`` and around the Sortino's target, not ``rolling().std()``. Never undefined: a window with no observation
    below the target has a semi-deviation of zero, a defined answer — only the ratios dividing by it are not.
    """
    observations = len(returns)
    if observations < window:
        return [None] * (observations + 1), 0
    values, factor, target_daily = _shortfalls_below_target(returns, window, annualization_factor, annual_target_return, measure="downside deviation")
    shortfalls = np.minimum(values - target_daily, 0.0)
    deviation = np.sqrt(_window_sums(shortfalls**2, window) / window) * math.sqrt(factor) * scale
    return _assemble_rolling_values(deviation, np.zeros(observations, dtype=bool), window, observations)


def rolling_omega_values(
    returns: Sequence[float],
    window: int,
    annualization_factor: float,
    *,
    annual_target_return: float = 0.0,
) -> tuple[list[Optional[float]], int]:
    """The rolling Omega: ``omega_ratio`` of each window, gains over losses around the target, vectorised (RN-22).

    Undefined where the scalar Omega is: a window whose semi-deviation is within ``ZERO_TOLERANCE`` of zero, the test
    ``_no_downside`` applies to the Sortino and the Omega alike — read on that quantity, never on the resulting
    ``inf`` or ``NaN``.
    """
    observations = len(returns)
    if observations < window:
        return [None] * (observations + 1), 0
    values, _, target_daily = _shortfalls_below_target(returns, window, annualization_factor, annual_target_return, measure="Omega")
    excess = values - target_daily
    gains = _window_sums(np.maximum(excess, 0.0), window)
    losses = _window_sums(np.maximum(-excess, 0.0), window)
    period_downside_deviation = np.sqrt(_window_sums(np.minimum(excess, 0.0) ** 2, window) / window)
    undefined = np.abs(period_downside_deviation) <= ZERO_TOLERANCE
    with np.errstate(divide="ignore", invalid="ignore"):
        omega = np.where(undefined, np.nan, gains / np.where(undefined, 1.0, losses))
    return _assemble_rolling_values(omega, undefined, window, observations)


def rolling_beta_values(
    primary: Sequence[float],
    comparison: Sequence[float],
    window: int,
) -> tuple[list[Optional[float]], int]:
    """Compute rolling sample beta on an aligned joint calendar, vectorised.

    Undefined exactly where the scalar metric is: when the comparison variance
    vanishes. The test is on the variance, matching the scalar tolerance, not on the
    resulting ``NaN``.
    """
    if len(primary) != len(comparison):
        raise ValueError("prepared primary and comparison returns are not aligned")
    observations = len(primary)
    if observations < window:
        return [None] * (observations + 1), 0
    _require_dispersion_window(window)
    primary_series = pd.Series(primary, dtype="float64")
    comparison_series = pd.Series(comparison, dtype="float64")
    comparison_variance = comparison_series.rolling(window).var(ddof=1)
    covariance = primary_series.rolling(window).cov(comparison_series, ddof=1)
    values = covariance / comparison_variance
    undefined = np.abs(comparison_variance.to_numpy()) <= ZERO_TOLERANCE
    return _assemble_rolling_values(values.to_numpy(), undefined, window, observations)


__all__ = [
    "rolling_annualized_downside_deviation_values",
    "rolling_annualized_sharpe_values",
    "rolling_annualized_volatility_values",
    "rolling_beta_values",
    "rolling_omega_values",
    "rolling_pair_values",
    "rolling_single_values",
]
