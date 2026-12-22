"""What each asset paid for its risk on every instant of the period, at the rate of the request."""

from __future__ import annotations

from typing import Optional

from pydantic import Field

from backend.app.schemas.risk.outputs import RiskTrajectoryRatio, RiskTrajectoryRatios, RiskTrajectoryRatiosOutput
from backend.app.schemas.risk.results import RiskWarning
from backend.app.schemas.risk.series import RiskFreeReference
from backend.app.schemas.risk.vocabulary import RiskMode, RiskOutputKind, RiskScopeKind
from backend.app.services.platform.data_quality_thresholds import RISK_MIN_OBSERVATIONS
from backend.app.services.platform.provider_registry import register_plugin
from backend.app.services.risk.base import RiskAnalytic, RiskComputation, RiskExecutionContext
from backend.app.services.risk.metrics import capital_market_line_slope
from backend.app.services.risk.registry import RiskAnalyticRegistry
from backend.app.services.risk.rolling import window_positions, window_ratios
from backend.app.services.risk.trajectory import TrajectoryParams, published, require_trajectory, subject_key, trajectory_computation, trajectory_tracks


class TrajectoryRatiosParams(TrajectoryParams):
    # The benchmark has ratios and a line of its own.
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
class TrajectoryRatiosAnalytic(RiskAnalytic):
    """The layer to ask again when only the rate changes: no position reads it.

    ``capital_market_line_slope`` is the slope of the line from the rate through the asset's point on that instant, not a
    Sharpe ratio: the two charge the rate differently (``risk/metrics.py``).
    """

    analytic_code = "trajectory_ratios"
    algorithm_version = "1.0.0"
    name_i18n_key = "risk.analytics.trajectoryRatios.name"
    description_i18n_key = "risk.analytics.trajectoryRatios.description"
    output_kind = RiskOutputKind.TRAJECTORY_RATIOS
    supported_scopes = (RiskScopeKind.ASSET, RiskScopeKind.ASSET_SET, RiskScopeKind.PORTFOLIO)
    supported_modes = (RiskMode.HISTORICAL,)
    params_model = TrajectoryRatiosParams
    min_observations = RISK_MIN_OBSERVATIONS

    def compute(self, params: TrajectoryRatiosParams, context: RiskExecutionContext) -> RiskComputation:
        trajectory = require_trajectory(context)
        rate = params.risk_free_annual_rate
        subjects: dict[str, RiskTrajectoryRatios] = {}
        undefined_sharpe: list[int] = []
        undefined_sortino: list[int] = []
        for track in trajectory_tracks(trajectory, context, params.comparison_asset_id):
            ratios = window_ratios(track.samples, annual_risk_free_rate=rate, annual_target_return=params.target_annual_return)
            positions = window_positions(track.samples, track.sessions)
            columns = zip(ratios.sharpe, ratios.sortino, positions.expected_return, positions.volatility, strict=True)
            points = [RiskTrajectoryRatio(sharpe=published(sharpe), sortino=published(sortino), capital_market_line_slope=published(capital_market_line_slope(expected_return, volatility, rate))) for sharpe, sortino, expected_return, volatility in track.where_present(columns)]
            subjects[subject_key(track.asset_id)] = RiskTrajectoryRatios(points=dict(zip(track.present_instants, points, strict=True)))
            if track.undefined_at_the_end(ratios.sharpe):
                undefined_sharpe.append(track.asset_id)
            if track.undefined_at_the_end(ratios.sortino):
                undefined_sortino.append(track.asset_id)

        warnings: list[RiskWarning] = []
        if undefined_sharpe:
            warnings.append(
                RiskWarning(
                    code="sharpe_undefined",
                    message_i18n_key="risk.warnings.sharpe_undefined_assets",
                    message="Sharpe is undefined for one or more assets at the end of the period because their volatility is zero.",
                    details={"asset_ids": undefined_sharpe},
                )
            )
        if undefined_sortino:
            warnings.append(
                RiskWarning(
                    code="sortino_undefined",
                    message_i18n_key="risk.warnings.sortino_undefined_assets",
                    message="Sortino is undefined for one or more assets at the end of the period because their downside deviation is zero.",
                    details={"asset_ids": undefined_sortino},
                )
            )
        return trajectory_computation(
            trajectory,
            RiskTrajectoryRatiosOutput(**trajectory.head, subjects=subjects),
            method=self.analytic_code,
            comparison_asset_id=params.comparison_asset_id,
            warnings=warnings,
            risk_free=RiskFreeReference(annual_rate=rate, source="analytic_param", currency=context.target_currency),
        )
