"""Real `ComponentSpec` implementations for the Asset/FX technical wave.

Owns exactly the seven `asset.{ohlc_returns,indicators,states_events}` /
`fx.{rate_ohlc,returns_volatility,indicators,states_events}` component IDs
(matching the placeholders declared verbatim in `backend.app.services.
ai_export.components.catalog`, so a future catalog wiring can swap the
placeholder builders for these without touching any `component_id`/`domains`/
`dependencies` metadata).

- Asset builders load the single `BuildScope.asset_id` target's prices +
  curated signals once (`technical_shared.load_asset_price_results`, backed
  by `AssetSourceManager.get_prices_bulk`) and reuse the same
  `ASSET_PRICE_RESULTS_RESOURCE` cache entry across all three components.
- FX builders load the daily base->quote rate series once
  (`technical_shared.load_fx_rate_series`, routed through the existing
  `backend.app.services.fx.conversion.convert_bulk` service - no invented economics) and
  the curated signal bundle computed over it once
  (`technical_shared.load_fx_technical_bundle`), reused across all four
  components.
- `fx.returns_volatility` is the one series this technical wave computes
  itself (day-over-day pct change of the rate series): no signal plugin
  covers FX returns/volatility, so this module derives it directly from the
  already-loaded rate series - never inventing a rate, only a period-over-
  period ratio of already-authoritative rates.

This module is intentionally NOT wired into `backend.app.services.ai_export.
components.catalog` (that file is owned by the parent integration step) -
see the plan's Phase 0 AI Export refinement, "shared technical wave" section.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from backend.app.services.ai_export.components.envelope import SectionEnvelope
from backend.app.services.ai_export.components.resources import FxRateSeriesResource
from backend.app.services.ai_export.components.spec import ComponentSpec
from backend.app.services.ai_export.components.technical_payloads import (
    AssetOhlcReturnsPayload,
    FxRateOhlcPayload,
    FxReturnsVolatilityPayload,
    ReturnVolatilityBucket,
    SingleTargetIndicatorsPayload,
    TechnicalEventsPayload,
)
from backend.app.services.ai_export.components.technical_shared import (
    NO_PRICE_IN_PERIOD,
    OHLC_BUCKET_AGGREGATOR,
    SIGNAL_PROFILE_BUCKET_AGGREGATOR,
    build_events_payload,
    build_indicator_table_payloads,
    build_price_buckets,
    coherent_price_currency,
    history_publication,
    latest_point_value,
    load_asset_price_results,
    load_fx_rate_series,
    load_fx_technical_bundle,
    load_series_gaps,
    observations_to_rate_points,
    observed_returns,
    price_result_to_close_points,
    price_series_gap,
    price_series_seed,
    rate_series_seed,
    return_volatility,
    signal_results_to_discrete_events,
)
from backend.app.services.ai_export.components.types import Domain, PeriodBehavior
from backend.app.services.ai_export.dependencies import BuildContext
from backend.app.services.ai_export.temporal.aggregators import aggregate_continuous_multi_output
from backend.app.services.ai_export.temporal.plan import BucketPlan
from backend.app.services.ai_export.temporal.points import ContinuousMultiOutputPoint
from backend.app.services.ai_export.temporal.warmup import slice_to_requested_period

# =============================================================================
# asset.ohlc_returns
# =============================================================================


async def _build_asset_ohlc_returns(context: BuildContext, dependencies: Mapping[str, SectionEnvelope]) -> AssetOhlcReturnsPayload:
    scope = context.scope
    assert scope is not None and scope.asset_id is not None
    price_results = await load_asset_price_results(context)
    result = price_results.by_asset_id.get(scope.asset_id)

    points = (
        price_result_to_close_points(
            result,
            start=scope.period_start,
            end=scope.period_end,
        )
        if result is not None
        else ()
    )
    context.register_price_sampling()
    buckets = build_price_buckets(points, context.bucket_plan, key="close")
    latest_close, latest_date = latest_point_value(points, key="close")
    reason_code = price_series_gap(result)
    # E-23: the runs of empty buckets with a market-open day; with no price inside the period, the whole period, with
    # the last price stored before it. No gap without a series (no stored price, mixed currencies).
    price_gaps = await load_series_gaps(points, context.bucket_plan, key="close", seed=price_series_seed(result)) if reason_code in (None, NO_PRICE_IN_PERIOD) else ()

    return AssetOhlcReturnsPayload(
        asset_id=scope.asset_id,
        currency=coherent_price_currency(result),
        reason_code=reason_code,
        buckets=buckets,
        latest_close=latest_close,
        latest_date=latest_date,
        price_gaps=price_gaps,
    )


ASSET_OHLC_RETURNS_SPEC = ComponentSpec(
    component_id="asset.ohlc_returns",
    version=2,
    domains=frozenset({Domain.ASSET}),
    output_model=AssetOhlcReturnsPayload,
    builder=_build_asset_ohlc_returns,
    dependencies=("asset.identity",),
    period_behavior=PeriodBehavior.AGGREGATED,
    aggregator=OHLC_BUCKET_AGGREGATOR,
)


# =============================================================================
# asset.indicators
# =============================================================================


async def _build_asset_indicators(context: BuildContext, dependencies: Mapping[str, SectionEnvelope]) -> SingleTargetIndicatorsPayload:
    scope = context.scope
    assert scope is not None and scope.asset_id is not None
    price_results = await load_asset_price_results(context)
    result = price_results.by_asset_id.get(scope.asset_id)
    signals = result.signals if result is not None else ()
    publication = history_publication(fx=False, detail_level=scope.detail_level)
    indicators = build_indicator_table_payloads(publication.listed_results(signals), context)
    return SingleTargetIndicatorsPayload(indicators=indicators, compact_unlisted_instance_ids=publication.compact_unlisted_instance_ids)


ASSET_INDICATORS_SPEC = ComponentSpec(
    component_id="asset.indicators",
    # 78 L7: at Compact the reduced history Signal set, and the instances it does not list
    version=2,
    domains=frozenset({Domain.ASSET}),
    output_model=SingleTargetIndicatorsPayload,
    builder=_build_asset_indicators,
    dependencies=("asset.ohlc_returns",),
    period_behavior=PeriodBehavior.AGGREGATED,
    aggregator=SIGNAL_PROFILE_BUCKET_AGGREGATOR,
)


# =============================================================================
# asset.states_events
# =============================================================================


async def _build_asset_states_events(context: BuildContext, dependencies: Mapping[str, SectionEnvelope]) -> TechnicalEventsPayload:
    scope = context.scope
    assert scope is not None and scope.asset_id is not None
    price_results = await load_asset_price_results(context)
    result = price_results.by_asset_id.get(scope.asset_id)
    signals = result.signals if result is not None else ()
    publication = history_publication(fx=False, detail_level=scope.detail_level)
    events = signal_results_to_discrete_events(
        signals,
        entity_id=f"asset:{scope.asset_id}",
        asset_id=scope.asset_id,
        publication=publication,
    )
    return build_events_payload(events, context, publication=publication)


ASSET_STATES_EVENTS_SPEC = ComponentSpec(
    component_id="asset.states_events",
    # 78 L7: at Compact only the events of the listed instances, and the unlisted instances that carry events
    version=2,
    domains=frozenset({Domain.ASSET}),
    output_model=TechnicalEventsPayload,
    builder=_build_asset_states_events,
    period_behavior=PeriodBehavior.WINDOWED,
)


# =============================================================================
# fx.rate_ohlc
# =============================================================================


async def _build_fx_rate_ohlc(context: BuildContext, dependencies: Mapping[str, SectionEnvelope]) -> FxRateOhlcPayload:
    scope = context.scope
    assert scope is not None and scope.base_currency is not None and scope.quote_currency is not None
    rate_series = await load_fx_rate_series(context)
    points = observations_to_rate_points(rate_series, start=scope.period_start, end=scope.period_end)
    context.register_price_sampling()
    buckets = build_price_buckets(points, context.bucket_plan, key="rate")
    latest_rate, latest_date = latest_point_value(points, key="rate")
    # E-23: the runs of empty buckets with a market-open day, each with the last rate stored before it
    rate_gaps = await load_series_gaps(points, context.bucket_plan, key="rate", seed=rate_series_seed(rate_series, scope.period_start))

    return FxRateOhlcPayload(
        base_currency=scope.base_currency,
        quote_currency=scope.quote_currency,
        buckets=buckets,
        latest_rate=latest_rate,
        latest_date=latest_date,
        rate_gaps=rate_gaps,
    )


FX_RATE_OHLC_SPEC = ComponentSpec(
    component_id="fx.rate_ohlc",
    version=2,
    domains=frozenset({Domain.FX}),
    output_model=FxRateOhlcPayload,
    builder=_build_fx_rate_ohlc,
    dependencies=("fx.pair_identity",),
    period_behavior=PeriodBehavior.AGGREGATED,
    aggregator=OHLC_BUCKET_AGGREGATOR,
)


# =============================================================================
# fx.returns_volatility
# =============================================================================


def _daily_return_points(rate_series: FxRateSeriesResource, *, start, end) -> tuple[ContinuousMultiOutputPoint, ...]:
    """Return changes between genuine FX observations, excluding carry-forward."""
    observed = tuple((observation.requested_date, observation.rate) for observation in rate_series.observations if (not observation.backward_filled and observation.actual_date == observation.requested_date))
    points = tuple(ContinuousMultiOutputPoint(date=day, values={"return": change}) for day, change in observed_returns(observed))
    return slice_to_requested_period(points, start, end)


def _build_return_volatility_buckets(points: Sequence[ContinuousMultiOutputPoint], plan: BucketPlan) -> tuple[ReturnVolatilityBucket, ...]:
    aggregates = aggregate_continuous_multi_output(points, plan)
    buckets: list[ReturnVolatilityBucket] = []
    for aggregate in aggregates:
        volatility = return_volatility([point.values["return"] for point in points if aggregate.bucket.contains(point.date)])
        buckets.append(
            ReturnVolatilityBucket(
                start_date=aggregate.bucket.start_date,
                end_date=aggregate.bucket.end_date,
                calendar_days=aggregate.bucket.day_count,
                first={key: float(value) for key, value in aggregate.first.items()} if aggregate.first else None,
                minimum={key: float(value) for key, value in aggregate.minimum.items()} if aggregate.minimum else None,
                maximum={key: float(value) for key, value in aggregate.maximum.items()} if aggregate.maximum else None,
                last={key: float(value) for key, value in aggregate.last.items()} if aggregate.last else None,
                observation_count=aggregate.observation_count,
                volatility=volatility,
            )
        )
    return tuple(buckets)


async def _build_fx_returns_volatility(context: BuildContext, dependencies: Mapping[str, SectionEnvelope]) -> FxReturnsVolatilityPayload:
    scope = context.scope
    assert scope is not None and scope.base_currency is not None and scope.quote_currency is not None
    rate_series = await load_fx_rate_series(context)
    points = _daily_return_points(rate_series, start=scope.period_start, end=scope.period_end)
    buckets = _build_return_volatility_buckets(points, context.bucket_plan)

    return FxReturnsVolatilityPayload(
        base_currency=scope.base_currency,
        quote_currency=scope.quote_currency,
        buckets=buckets,
    )


FX_RETURNS_VOLATILITY_SPEC = ComponentSpec(
    component_id="fx.returns_volatility",
    version=2,
    domains=frozenset({Domain.FX}),
    output_model=FxReturnsVolatilityPayload,
    builder=_build_fx_returns_volatility,
    dependencies=("fx.rate_ohlc",),
    period_behavior=PeriodBehavior.WINDOWED,
)


# =============================================================================
# fx.indicators
# =============================================================================


async def _build_fx_indicators(context: BuildContext, dependencies: Mapping[str, SectionEnvelope]) -> SingleTargetIndicatorsPayload:
    bundle = await load_fx_technical_bundle(context)
    publication = history_publication(fx=True, detail_level=context.scope.detail_level if context.scope is not None else None)
    indicators = build_indicator_table_payloads(publication.listed_results(bundle.signal_results), context)
    return SingleTargetIndicatorsPayload(indicators=indicators, compact_unlisted_instance_ids=publication.compact_unlisted_instance_ids)


FX_INDICATORS_SPEC = ComponentSpec(
    component_id="fx.indicators",
    # 78 L7: at Compact the reduced history Signal set, and the instances it does not list
    version=2,
    domains=frozenset({Domain.FX}),
    output_model=SingleTargetIndicatorsPayload,
    builder=_build_fx_indicators,
    dependencies=("fx.rate_ohlc",),
    period_behavior=PeriodBehavior.AGGREGATED,
    aggregator=SIGNAL_PROFILE_BUCKET_AGGREGATOR,
)


# =============================================================================
# fx.states_events
# =============================================================================


async def _build_fx_states_events(context: BuildContext, dependencies: Mapping[str, SectionEnvelope]) -> TechnicalEventsPayload:
    scope = context.scope
    assert scope is not None and scope.base_currency is not None and scope.quote_currency is not None
    bundle = await load_fx_technical_bundle(context)
    publication = history_publication(fx=True, detail_level=scope.detail_level)
    events = signal_results_to_discrete_events(
        bundle.signal_results,
        entity_id=f"fx:{scope.base_currency}/{scope.quote_currency}",
        publication=publication,
    )
    return build_events_payload(events, context, publication=publication)


FX_STATES_EVENTS_SPEC = ComponentSpec(
    component_id="fx.states_events",
    # 78 L7: at Compact only the events of the listed instances, and the unlisted instances that carry events
    version=2,
    domains=frozenset({Domain.FX}),
    output_model=TechnicalEventsPayload,
    builder=_build_fx_states_events,
    period_behavior=PeriodBehavior.WINDOWED,
)


ASSET_FX_TECHNICAL_COMPONENTS: tuple[ComponentSpec, ...] = (
    ASSET_OHLC_RETURNS_SPEC,
    ASSET_INDICATORS_SPEC,
    ASSET_STATES_EVENTS_SPEC,
    FX_RATE_OHLC_SPEC,
    FX_RETURNS_VOLATILITY_SPEC,
    FX_INDICATORS_SPEC,
    FX_STATES_EVENTS_SPEC,
)


__all__ = [
    "ASSET_FX_TECHNICAL_COMPONENTS",
    "ASSET_INDICATORS_SPEC",
    "ASSET_OHLC_RETURNS_SPEC",
    "ASSET_STATES_EVENTS_SPEC",
    "FX_INDICATORS_SPEC",
    "FX_RATE_OHLC_SPEC",
    "FX_RETURNS_VOLATILITY_SPEC",
    "FX_STATES_EVENTS_SPEC",
]
