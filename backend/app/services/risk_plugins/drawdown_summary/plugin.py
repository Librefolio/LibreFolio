"""Dated current and maximum drawdown episodes from the primary return series."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from backend.app.schemas.risk.outputs import RiskDrawdownOutput, RiskDrawdownPoint
from backend.app.schemas.risk.results import RiskWarning
from backend.app.schemas.risk.vocabulary import RiskDrawdownRecoveryStatus, RiskErrorCode, RiskMode, RiskOutputKind, RiskReturnBasis, RiskScopeKind
from backend.app.services.platform.provider_registry import register_plugin
from backend.app.services.risk.analytic_helpers import rally_and_depth_fields, require_primary_returns
from backend.app.services.risk.base import RiskAnalytic, RiskComputation, RiskExecutionContext, RiskSeriesInputs, RiskUnavailableError
from backend.app.services.risk.metrics import drawdown_episodes
from backend.app.services.risk.registry import RiskAnalyticRegistry

#: The label of the series the drawdown was measured on, as `historical_kpi` names it: the TWRR of what was held, for a
#: portfolio, a broker or a slice of its assets. An asset's closes keep `price_only_close`, the label AI Export reads.
_CALCULATION_BASIS: dict[RiskReturnBasis | None, str] = {
    RiskReturnBasis.TWRR: "historical_twrr",
    RiskReturnBasis.PRICE_ONLY: "price_only_close",
}


class DrawdownSummaryParams(BaseModel):
    model_config = ConfigDict(extra="forbid")


@register_plugin(RiskAnalyticRegistry)
class DrawdownSummaryAnalytic(RiskAnalytic):
    analytic_code = "drawdown_summary"
    # 1.1.0 — the reported numbers are unchanged; the payload additionally carries the
    # dated underwater curve, so a client can tell a genuinely flat series apart from a
    # server that predates the field.
    # 1.2.0 (P19, CP-13a) — numbers unchanged; the payload additionally carries
    # maximum_drawdown_trough_to_peak_ratio, and remaining_to_peak_ratio is null for a total loss,
    # announced by the non-degrading warning total_loss_no_recovery.
    # 1.3.0 (RN-14) — the twins of the episode: the largest rally, dated, and «below the peak, on average» (ADD).
    # 1.4.0 (release 1.5, Trajectory) — a portfolio's real history counts what moved its value after the last observation of the
    # period: the day it last moved is one too. Nothing changes where nothing moved.
    # 1.7.0 (release 1.5, Trajectory) — a day of a portfolio's real history on which nothing of a known value is above zero has an
    # unknown return, where it read as a loss of everything: there is no drawdown for a period that holds one.
    algorithm_version = "1.7.0"
    name_i18n_key = "risk.analytics.drawdownSummary.name"
    description_i18n_key = "risk.analytics.drawdownSummary.description"
    output_kind = RiskOutputKind.DRAWDOWN
    supported_scopes = (
        RiskScopeKind.ASSET,
        RiskScopeKind.PORTFOLIO,
    )
    supported_modes = (RiskMode.HISTORICAL,)
    params_model = DrawdownSummaryParams
    min_observations = 2
    series_inputs = RiskSeriesInputs.PRIMARY

    def compute(self, params: DrawdownSummaryParams, context: RiskExecutionContext) -> RiskComputation:
        dates, returns = require_primary_returns(context)
        baseline = context.primary_baseline_date
        if baseline is None or baseline >= dates[0]:
            raise RiskUnavailableError(
                "Primary return baseline is unavailable",
                code=RiskErrorCode.DATA_UNAVAILABLE,
            )
        report = drawdown_episodes(
            returns,
            dates=dates,
            baseline_date=baseline,
        )
        calculation_basis = _CALCULATION_BASIS.get(context.primary_return_basis, "price_only_close")
        # ``report.drawdowns`` spans (baseline, *dates); the baseline entry is always
        # 0.0 by construction, so the dated series drops it, as RiskComparisonPoint does.
        underwater_series = [RiskDrawdownPoint(date=observed, drawdown=min(0.0, value)) for observed, value in zip(dates, report.drawdowns[1:], strict=True)]
        warnings: tuple[RiskWarning, ...] = ()
        if report.maximum_drawdown_trough_to_peak_ratio is None or report.remaining_to_peak_ratio is None:
            # A total loss (P19): the drawdown itself is exact, only the gain that would recover it is undefined.
            warnings = (
                RiskWarning(
                    code="total_loss_no_recovery",
                    message_i18n_key="risk.warnings.total_loss_no_recovery",
                    message="The value fell to zero: no gain can bring it back to its peak, so the recovery needed is not shown.",
                    degrades_result=False,
                ),
            )
        return RiskComputation(
            output=RiskDrawdownOutput(
                current_drawdown=report.current_drawdown,
                current_peak_date=report.current_peak_date,
                current_drawdown_duration_days=report.current_drawdown_duration_days,
                maximum_drawdown=report.maximum_drawdown,
                maximum_drawdown_peak_date=report.maximum_drawdown_peak_date,
                maximum_drawdown_trough_date=report.maximum_drawdown_trough_date,
                maximum_drawdown_recovery_status=RiskDrawdownRecoveryStatus(report.maximum_drawdown_recovery_status),
                maximum_drawdown_recovery_date=report.maximum_drawdown_recovery_date,
                maximum_drawdown_duration_days=report.maximum_drawdown_duration_days,
                maximum_drawdown_recovered_ratio=report.maximum_drawdown_recovered_ratio,
                maximum_drawdown_trough_to_peak_ratio=report.maximum_drawdown_trough_to_peak_ratio,
                remaining_to_peak_ratio=report.remaining_to_peak_ratio,
                available_start=report.available_start,
                available_end=report.available_end,
                n_observations=report.n_observations,
                coverage=max(0.0, min(1.0, context.coverage)),
                calculation_basis=calculation_basis,
                return_basis=context.primary_return_basis,
                underwater_series=underwater_series,
                **rally_and_depth_fields(returns, report.drawdowns, baseline_date=baseline, dates=dates),
            ),
            method=calculation_basis,
            return_basis=context.primary_return_basis,
            warnings=warnings,
        )
