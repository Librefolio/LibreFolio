"""Where each asset stood on every instant of the period: how much it moved against how much it returned."""

from __future__ import annotations

from typing import Optional

from pydantic import Field

from backend.app.schemas.risk.outputs import RiskTrajectoryPosition, RiskTrajectoryPositionsOutput, RiskTrajectorySubject
from backend.app.schemas.risk.vocabulary import RiskMode, RiskOutputKind, RiskScopeKind, RiskTrajectoryRole
from backend.app.services.platform.data_quality_thresholds import RISK_MIN_OBSERVATIONS
from backend.app.services.platform.provider_registry import register_plugin
from backend.app.services.risk.base import RiskAnalytic, RiskComputation, RiskExecutionContext
from backend.app.services.risk.registry import RiskAnalyticRegistry
from backend.app.services.risk.rolling import window_positions
from backend.app.services.risk.trajectory import AssetTrack, TrajectoryParams, published, require_trajectory, subject_key, trajectory_computation, trajectory_tracks


class TrajectoryPositionsParams(TrajectoryParams):
    # The benchmark is a point like the others; without one the scope's assets are drawn alone.
    comparison_asset_id: Optional[int] = Field(
        None,
        ge=1,
        json_schema_extra={"x-control": "comparison_asset", "x-i18n-key": "chartSettings.params.comparisonAsset", "x-control-order": 2},
    )


@register_plugin(RiskAnalyticRegistry)
class TrajectoryPositionsAnalytic(RiskAnalytic):
    """The layer the other two attach to: the points, who they are and why one is missing.

    A point is today's point measured on the window that ends on its instant: the last one, on the period's own window, is
    the point ``asset_set_risk_return`` gives. No weight enters it, so the mode is historical on every scope.
    """

    analytic_code = "trajectory_positions"
    algorithm_version = "1.0.0"
    name_i18n_key = "risk.analytics.trajectoryPositions.name"
    description_i18n_key = "risk.analytics.trajectoryPositions.description"
    output_kind = RiskOutputKind.TRAJECTORY_POSITIONS
    supported_scopes = (RiskScopeKind.ASSET, RiskScopeKind.ASSET_SET, RiskScopeKind.PORTFOLIO)
    supported_modes = (RiskMode.HISTORICAL,)
    params_model = TrajectoryPositionsParams
    min_observations = RISK_MIN_OBSERVATIONS

    def compute(self, params: TrajectoryPositionsParams, context: RiskExecutionContext) -> RiskComputation:
        trajectory = require_trajectory(context)
        subjects = {
            subject_key(track.asset_id): RiskTrajectorySubject(
                asset_id=track.asset_id,
                label=trajectory.labels.get(track.asset_id, f"#{track.asset_id}"),
                role=RiskTrajectoryRole.ASSET if track.asset_id in context.scope_asset_ids else RiskTrajectoryRole.BENCHMARK,
                points=dict(zip(track.present_instants, _points(track), strict=True)),
                absent=list(track.absences),
            )
            for track in trajectory_tracks(trajectory, context, params.comparison_asset_id)
        }
        return trajectory_computation(
            trajectory,
            RiskTrajectoryPositionsOutput(**trajectory.head, subjects=subjects),
            method=self.analytic_code,
            comparison_asset_id=params.comparison_asset_id,
        )


def _points(track: AssetTrack) -> list[RiskTrajectoryPosition]:
    measured = window_positions(track.samples, track.sessions)
    columns = zip(measured.volatility, measured.expected_return, measured.volatility_error, measured.expected_return_error, measured.window_return, strict=True)
    return [RiskTrajectoryPosition(x=published(x), y=published(y), x_err=published(x_err), y_err=published(y_err), window_return=published(window_return)) for (x, y, x_err, y_err, window_return) in track.where_present(columns)]
