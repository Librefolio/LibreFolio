"""Observed-frequency rolling volatility signal."""

from __future__ import annotations

from collections.abc import Sequence

from pydantic import BaseModel, ConfigDict, Field

from backend.app.schemas.signals.inputs import SignalEventPoint, SignalExecutionContext, SignalInputRequirements, SignalPricePoint, SignalWarmupRequirement
from backend.app.schemas.signals.outputs import SignalAxisSpec, SignalOutputSpec
from backend.app.schemas.signals.result import SignalComputation
from backend.app.schemas.signals.vocabulary import SignalAggregationProfile, SignalAxisRole, SignalCategory, SignalDomain, SignalPriceField, SignalSeriesKind, SignalUnit
from backend.app.services.platform.provider_registry import register_plugin
from backend.app.services.risk.rolling import rolling_annualized_volatility_values
from backend.app.services.signals.base import SignalPlugin
from backend.app.services.signals.registry import SignalPluginRegistry
from backend.app.services.signals.risk_adapters import (
    build_line_computation,
    observed_annualization_factor,
    prepared_primary_returns,
)


class RollingVolatilityParams(BaseModel):
    """Rolling-volatility parameters."""

    model_config = ConfigDict(extra="forbid")

    window: int = Field(
        default=30,
        ge=2,
        le=500,
        json_schema_extra={
            "x-i18n-key": "chartSettings.params.window",
            "x-control-order": 1,
            "x-suffix": "observations",
            "x-step": 1,
            "x-tooltip-key": "signals.tooltips.riskWindow",
        },
    )


@register_plugin(SignalPluginRegistry)
class RollingVolatilityPlugin(SignalPlugin):
    """Annualize rolling sample volatility with the observed calendar factor."""

    signal_code = "RISK_ROLLING_VOLATILITY"
    # 1.1.0 — the prepared series drop stored carries and read the market holidays.
    implementation_version = "1.1.0"
    computes_on_quote_days = False
    display_name_key = "signals.riskRollingVolatility.name"
    description_key = "signals.riskRollingVolatility.description"
    semantic_id = "rolling_realized_volatility"
    semantic_description = "Annualizes rolling sample volatility at observed frequency."
    icon = "〽️"
    docs_path = "financial-theory/technical-analysis/risk-metrics/volatility/"
    category = SignalCategory.RISK
    params_model = RollingVolatilityParams
    input_requirements = SignalInputRequirements(
        price_fields=[SignalPriceField.CLOSE],
        uses_prepared_asset_series=True,
    )
    output_specs = (
        SignalOutputSpec(
            key="rolling_volatility",
            label_key="signals.riskRollingVolatility.output",
            description_key="signals.riskRollingVolatility.outputDescription",
            semantic_id="rolling_realized_volatility.value",
            semantic_description="Annualized sample standard deviation of price-only returns.",
            kind=SignalSeriesKind.LINE,
            aggregation_profile=SignalAggregationProfile.LAST_WITH_RANGE,
            unit=SignalUnit.PERCENTAGE,
            axis=SignalAxisSpec(
                key="risk_volatility",
                role=SignalAxisRole.INDEPENDENT,
                minimum=0.0,
            ),
        ),
    )
    compatible_domains = (SignalDomain.ASSET,)

    @classmethod
    def warmup_requirement(
        cls,
        params: RollingVolatilityParams,
        context: SignalExecutionContext,
    ) -> SignalWarmupRequirement:
        del context
        return SignalWarmupRequirement(
            minimum_points=params.window + 1,
            stabilization_points=0,
            total_points=params.window + 1,
            normalized_tolerance=1e-6,
        )

    def compute(
        self,
        price_points: Sequence[SignalPricePoint],
        event_points: Sequence[SignalEventPoint],
        params: RollingVolatilityParams,
        context: SignalExecutionContext,
    ) -> SignalComputation:
        del event_points
        annualization_factor = observed_annualization_factor(context)
        returns = prepared_primary_returns(context, price_points)
        values, _ = rolling_annualized_volatility_values(
            returns,
            params.window,
            annualization_factor,
            scale=100.0,
        )
        return build_line_computation(self.output_specs[0], price_points, values)


__all__ = ["RollingVolatilityParams", "RollingVolatilityPlugin"]
