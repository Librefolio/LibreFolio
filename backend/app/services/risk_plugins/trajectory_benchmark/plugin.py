"""Each asset against one benchmark on every instant of the period."""

from __future__ import annotations

from pydantic import Field

from backend.app.schemas.risk.outputs import RiskTrajectoryBenchmarkOutput, RiskTrajectoryComparison, RiskTrajectoryComparisons
from backend.app.schemas.risk.results import RiskWarning
from backend.app.schemas.risk.vocabulary import RiskErrorCode, RiskMode, RiskOutputKind, RiskScopeKind
from backend.app.services.platform.data_quality_thresholds import RISK_MIN_OBSERVATIONS
from backend.app.services.platform.provider_registry import register_plugin
from backend.app.services.risk.base import RiskAnalytic, RiskComputation, RiskExecutionContext, RiskUnavailableError
from backend.app.services.risk.registry import RiskAnalyticRegistry
from backend.app.services.risk.rolling import window_comparison
from backend.app.services.risk.trajectory import TrajectoryParams, published, require_trajectory, subject_key, trajectory_computation, trajectory_tracks


class TrajectoryBenchmarkParams(TrajectoryParams):
    comparison_asset_id: int = Field(
        ge=1,
        json_schema_extra={"x-control": "comparison_asset", "x-i18n-key": "chartSettings.params.comparisonAsset", "x-control-order": 2},
    )


@register_plugin(RiskAnalyticRegistry)
class TrajectoryBenchmarkAnalytic(RiskAnalytic):
    """The measures that need a second series, on the instants where both the asset and the benchmark have a point.

    The benchmark is the yardstick, never a subject, also when it is one of the scope's assets: its beta against itself would
    be 1 by construction. Its own position and ratios are in the other two layers.
    """

    analytic_code = "trajectory_benchmark"
    algorithm_version = "1.0.0"
    name_i18n_key = "risk.analytics.trajectoryBenchmark.name"
    description_i18n_key = "risk.analytics.trajectoryBenchmark.description"
    output_kind = RiskOutputKind.TRAJECTORY_BENCHMARK
    supported_scopes = (RiskScopeKind.ASSET, RiskScopeKind.ASSET_SET, RiskScopeKind.PORTFOLIO)
    supported_modes = (RiskMode.HISTORICAL,)
    params_model = TrajectoryBenchmarkParams
    min_observations = RISK_MIN_OBSERVATIONS

    def compute(self, params: TrajectoryBenchmarkParams, context: RiskExecutionContext) -> RiskComputation:
        trajectory = require_trajectory(context)
        benchmark = trajectory.tracks.get(params.comparison_asset_id)
        if benchmark is None:
            raise RiskUnavailableError(
                f"Asset {params.comparison_asset_id} has no price to compare with over this period",
                code=RiskErrorCode.DATA_UNAVAILABLE,
                details={"asset_id": params.comparison_asset_id},
            )
        subjects: dict[str, RiskTrajectoryComparisons] = {}
        undefined_beta: list[int] = []
        undefined_correlation: list[int] = []
        for track in trajectory_tracks(trajectory, context, None):
            if track.asset_id == benchmark.asset_id:
                continue
            against = window_comparison(track.samples, benchmark.samples)
            columns = zip(trajectory.instants, against.beta, against.correlation, against.active_return, against.tracking_error, against.information_ratio, strict=True)
            subjects[subject_key(track.asset_id)] = RiskTrajectoryComparisons(
                points={
                    instant: RiskTrajectoryComparison(
                        beta=published(beta),
                        correlation=published(correlation),
                        active_return=published(active_return),
                        tracking_error=published(tracking_error),
                        information_ratio=published(information_ratio),
                    )
                    for instant, beta, correlation, active_return, tracking_error, information_ratio in columns
                    if active_return is not None  # one of the two has no point on this instant
                }
            )
            if benchmark.samples.present[-1]:
                if track.undefined_at_the_end(against.beta):
                    undefined_beta.append(track.asset_id)
                if track.undefined_at_the_end(against.correlation):
                    undefined_correlation.append(track.asset_id)

        warnings: list[RiskWarning] = []
        if undefined_beta:
            warnings.append(
                RiskWarning(
                    code="comparison_beta_undefined",
                    message_i18n_key="risk.warnings.comparison_beta_undefined_assets",
                    message="Beta is undefined for one or more assets at the end of the period because the comparison asset has zero variance.",
                    details={"asset_ids": undefined_beta},
                )
            )
        if undefined_correlation:
            warnings.append(
                RiskWarning(
                    code="comparison_correlation_undefined",
                    message_i18n_key="risk.warnings.comparison_correlation_undefined_assets",
                    message="Correlation is undefined for one or more assets at the end of the period because at least one series has zero variance.",
                    details={"asset_ids": undefined_correlation},
                )
            )
        return trajectory_computation(
            trajectory,
            RiskTrajectoryBenchmarkOutput(**trajectory.head, subjects=subjects),
            method=self.analytic_code,
            comparison_asset_id=params.comparison_asset_id,
            warnings=warnings,
        )
