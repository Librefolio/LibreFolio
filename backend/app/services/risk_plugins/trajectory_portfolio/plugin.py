"""Where the portfolio itself stood on every instant of the period, and what it was made of."""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal
from typing import Optional

from pydantic import Field

from backend.app.schemas.common import DateRangeModel
from backend.app.schemas.risk.outputs import RiskTrajectoryHolding, RiskTrajectoryPortfolioOutput, RiskTrajectoryPortfolioPoint, RiskTrajectoryPortfolioTrack
from backend.app.schemas.risk.results import RiskWarning
from backend.app.schemas.risk.series import RiskFreeReference
from backend.app.schemas.risk.vocabulary import RiskErrorCode, RiskMode, RiskOutputKind, RiskReturnBasis, RiskScopeKind
from backend.app.services.financial_math.portfolio.weights_on_dates import WeightsOnDate
from backend.app.services.platform.data_quality_thresholds import RISK_MIN_OBSERVATIONS
from backend.app.services.platform.provider_registry import register_plugin
from backend.app.services.risk.analytic_helpers import cash_above_noise
from backend.app.services.risk.base import RiskAnalytic, RiskComputation, RiskExecutionContext, RiskUnavailableError
from backend.app.services.risk.metrics import capital_market_line_slope
from backend.app.services.risk.portfolio_track import PortfolioTrack
from backend.app.services.risk.registry import RiskAnalyticRegistry
from backend.app.services.risk.trajectory import MAX_WINDOW_DAYS, MIN_WINDOW_DAYS, Trajectory, TrajectoryParams, absence_stretches, published, subject_key


class TrajectoryPortfolioParams(TrajectoryParams):
    # Without one the portfolio has its position and its ratios, and nothing to compare them with.
    comparison_asset_id: Optional[int] = Field(
        None,
        ge=1,
        json_schema_extra={"x-control": "comparison_asset", "x-i18n-key": "chartSettings.params.comparisonAsset", "x-control-order": 2},
    )
    risk_free_annual_rate: float = Field(
        0.0,
        gt=-1,
        json_schema_extra={"x-i18n-key": "chartSettings.params.riskFreeAnnualRate", "x-control-order": 3, "x-step": 0.001},
    )
    target_annual_return: float = Field(
        0.0,
        gt=-1,
        json_schema_extra={"x-i18n-key": "risk.params.targetAnnualReturn", "x-control-order": 4, "x-step": 0.001},
    )


@register_plugin(RiskAnalyticRegistry)
class TrajectoryPortfolioAnalytic(RiskAnalytic):
    """The fourth layer: the portfolio among its assets, and the weights that made it.

    It is measured on its own returns, not rebuilt from the assets' and today's weights: a purchase from cash moves the
    weights and not the point. A point is what ``historical_kpi`` gives for the period its window covers.
    """

    analytic_code = "trajectory_portfolio"
    # 1.1.0 (release 1.5, Trajectory) — a portfolio's real history counts what moved its value after the last observation of the
    # window: the day it last moved is one too. Nothing changes where nothing moved.
    # 1.2.0 (release 1.5, Trajectory) — the benchmark stands at its last price on every day an asset held then was quoted, one sold
    # since included, and where the value first or last moved with nothing quoted in hand: a point no more depends on what was
    # sold after it. Nothing changes where every asset is still held.
    # 1.5.0 (release 1.5, Trajectory) — a day on which nothing of a known value is above zero costs the windows
    # that hold it, where it read as a loss of everything.
    algorithm_version = "1.5.0"
    name_i18n_key = "risk.analytics.trajectoryPortfolio.name"
    description_i18n_key = "risk.analytics.trajectoryPortfolio.description"
    output_kind = RiskOutputKind.TRAJECTORY_PORTFOLIO
    supported_scopes = (RiskScopeKind.PORTFOLIO,)
    supported_modes = (RiskMode.HISTORICAL,)
    params_model = TrajectoryPortfolioParams
    min_observations = RISK_MIN_OBSERVATIONS

    def compute(self, params: TrajectoryPortfolioParams, context: RiskExecutionContext) -> RiskComputation:
        trajectory = context.trajectory
        track = trajectory.portfolio if trajectory is not None else None
        if track is None:
            raise RiskUnavailableError("The portfolio's own series is not prepared", code=RiskErrorCode.DATA_UNAVAILABLE)
        points = _points(track, trajectory, params)
        weights = track.reading.weights
        held_now = context.requested_scope_asset_ids
        output = RiskTrajectoryPortfolioOutput(
            **trajectory.head,
            portfolio=RiskTrajectoryPortfolioTrack(
                first_day=track.reading.first_day,
                appears_on=None if track.reading.first_day is None else track.reading.first_day + timedelta(days=trajectory.window_days - 1),
                longest_window_days=_longest_window_days(track),
                points={instant: point for instant, point in zip(track.instants, points, strict=True) if point is not None},
                absent=list(absence_stretches(track.instants, track.reasons)),
            ),
            subjects={subject_key(asset_id): _holding(asset_id, trajectory.labels.get(asset_id, f"#{asset_id}"), weights) for asset_id in held_now},
            cash_weights={day.date: None if day.cash_share is None else published(cash_above_noise(float(day.cash_share))) for day in weights},
            sold_weights={day.date: _sold_weight(day, frozenset(held_now)) for day in weights},
        )
        return self._computation(track, output, params, context, _undefined_at_the_end(points[-1], params.comparison_asset_id is not None))

    def _computation(self, track: PortfolioTrack, output: RiskTrajectoryPortfolioOutput, params: TrajectoryPortfolioParams, context: RiskExecutionContext, warnings: tuple[RiskWarning, ...]) -> RiskComputation:
        """The result, its metadata those of the last instant's window."""
        baseline, days, annualization_factor = track.last_window()
        candidates = sum(1 for day in track.reading.observation_days if baseline < day <= track.instants[-1])
        if candidates and days and days[-1] not in track.reading.observation_days:
            candidates += 1  # the day the value last moved, after the last observation
        return RiskComputation(
            output=output,
            method=self.analytic_code,
            warnings=warnings,
            comparison_asset_id=params.comparison_asset_id,
            risk_free=RiskFreeReference(annual_rate=params.risk_free_annual_rate, source="analytic_param", currency=context.target_currency),
            analyzed_range=DateRangeModel(start=days[0], end=days[-1]) if days else DateRangeModel(start=baseline + timedelta(days=1), end=track.instants[-1]),
            n_observations=len(days),
            calendar_days=(days[-1] - baseline).days if days else 0,
            annualization_factor=annualization_factor,
            coverage=min(1.0, len(days) / candidates) if candidates else float(bool(days)),
            return_basis=RiskReturnBasis.TWRR,
        )


def _points(track: PortfolioTrack, trajectory: Trajectory, params: TrajectoryPortfolioParams) -> list[Optional[RiskTrajectoryPortfolioPoint]]:
    """One point per instant, None where the portfolio has none."""
    positions = track.positions()
    ratios = track.ratios(annual_risk_free_rate=params.risk_free_annual_rate, annual_target_return=params.target_annual_return)
    benchmark = trajectory.tracks.get(params.comparison_asset_id) if params.comparison_asset_id is not None else None
    against = track.against(benchmark.series, trajectory.benchmark_last_prices) if benchmark is not None else None
    points: list[Optional[RiskTrajectoryPortfolioPoint]] = []
    for row, reason in enumerate(track.reasons):
        if reason is not None:
            points.append(None)
            continue
        volatility, expected_return = positions.volatility[row], positions.expected_return[row]
        compared = {name: published(getattr(against, name)[row]) for name in ("beta", "correlation", "active_return", "tracking_error", "information_ratio")} if against is not None else {}
        points.append(
            RiskTrajectoryPortfolioPoint(
                x=published(volatility),
                y=published(expected_return),
                x_err=published(positions.volatility_error[row]),
                y_err=published(positions.expected_return_error[row]),
                window_return=published(positions.window_return[row]),
                sharpe=published(ratios.sharpe[row]),
                sortino=published(ratios.sortino[row]),
                capital_market_line_slope=published(capital_market_line_slope(expected_return, volatility, params.risk_free_annual_rate)),
                **compared,
            )
        )
    return points


def _longest_window_days(track: PortfolioTrack) -> Optional[int]:
    """The longest window that ends on the last instant and starts no earlier than the portfolio."""
    first_day = track.reading.first_day
    days = 0 if first_day is None else (track.instants[-1] - first_day).days + 1
    return min(days, MAX_WINDOW_DAYS) if days >= MIN_WINDOW_DAYS else None


def _holding(asset_id: int, label: str, weights: tuple[WeightsOnDate, ...]) -> RiskTrajectoryHolding:
    return RiskTrajectoryHolding(
        asset_id=asset_id,
        label=label,
        weights={day.date: published(float(weight)) for day in weights if (weight := day.weights.get(asset_id)) is not None},
        unvalued=[day.date for day in weights if asset_id in day.held_asset_ids and (asset_id in day.unvalued_asset_ids or day.weights.get(asset_id) is None)],
    )


def _sold_weight(day: WeightsOnDate, held_now: frozenset[int]) -> Optional[float]:
    if day.cash_share is None:
        return None
    return published(float(sum((weight for asset_id, weight in day.weights.items() if weight is not None and asset_id not in held_now), Decimal("0"))))


def _undefined_at_the_end(last: Optional[RiskTrajectoryPortfolioPoint], compared: bool) -> tuple[RiskWarning, ...]:
    """What the last point, where the page opens, cannot say: the notes the historical measures give for the same reason."""
    if last is None:
        return ()
    warnings: list[RiskWarning] = []
    if last.sharpe is None:
        warnings.append(RiskWarning(code="sharpe_undefined", message_i18n_key="risk.warnings.sharpe_undefined", message="Sharpe is undefined at the end of the period because volatility is zero."))
    if last.sortino is None:
        warnings.append(RiskWarning(code="sortino_undefined", message_i18n_key="risk.warnings.sortino_undefined", message="Sortino is undefined at the end of the period because downside deviation is zero."))
    if compared and last.active_return is not None:
        if last.beta is None:
            warnings.append(RiskWarning(code="comparison_beta_undefined", message_i18n_key="risk.warnings.comparison_beta_undefined", message="Beta is undefined at the end of the period because the comparison asset has zero variance."))
        if last.correlation is None:
            warnings.append(RiskWarning(code="comparison_correlation_undefined", message_i18n_key="risk.warnings.comparison_correlation_undefined", message="Correlation is undefined at the end of the period because at least one series has zero variance."))
    return tuple(warnings)
