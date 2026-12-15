"""Shared runtime helpers for the AI Export "technical wave" (Portfolio/Broker/Asset/FX).

This module owns every piece of logic reused by the four real domain builder
modules (`portfolio_broker_technical.py`, `asset_fx_technical.py`):

- two domain-specific curated indicator/annotation bundles - an exact,
  explicit replica of the legacy `ASSET_FULL_BUNDLE` (20 instances, reused
  unchanged across Asset/Portfolio-per-asset/Broker-per-asset) and
  `FX_FULL_BUNDLE` (12 instances) signal sets and annotation topology,
  computed unchanged at every detail level. Detail changes bucket granularity,
  public non-empty history-row density and event density and, at Compact only,
  the Signal set the history components publish (78 L7: the reduced
  `*_COMPACT_HISTORY_INSTANCE_IDS`); the computed set never changes, so every
  summary component reads the same results at every detail;
- price/rate loading with SignalService-computed warm-up, using
  `AssetSourceManager.get_prices_bulk` (Asset/Portfolio/Broker) or a
  backward-filled `FxRate` range query (FX), normalized into the shared
  `PriceResultsResource`/`FxRateSeriesResource` resource types;
- held-asset-universe resolution for Portfolio/Broker via `PortfolioService.get_report`;
- conversion helpers bridging `SignalResult`/price series into the temporal
  engine's typed points/aggregators, producing the `technical_payloads` models.

Nothing here duplicates indicator math or semantics: every semantic label
(`semantic_id`/`semantic_description`/`category`/output units) is read from
the owning plugin's own `describe_for_ai()`/`output_specs` at call time via
`SignalPluginRegistry`, never re-derived or hardcoded.

The package is split by concern (``bundles``, ``asset_universe``, ``fx_series``, ``price_series``,
``indicator_tables``, ``events``, ``breadth``); callers import the public names from here. A test that replaces a
collaborator (``convert_bulk``, ``ensure_market_holidays``, ``select_technical_events``) patches the submodule that
reads it.
"""

from backend.app.services.ai_export.components.technical_shared.asset_universe import (
    BROKER_TECHNICAL_BUNDLE_RESOURCE,
    BROKER_TECHNICAL_UNIVERSE_KWARGS,
    PORTFOLIO_TECHNICAL_BUNDLE_RESOURCE,
    PORTFOLIO_TECHNICAL_UNIVERSE_KWARGS,
    TechnicalUniverseBundle,
    compute_nav_weights,
    eligible_positions,
    load_asset_price_results,
    load_portfolio_or_broker_report,
    load_technical_universe_bundle,
    period_contributor_asset_count,
    period_position_leg_count,
)
from backend.app.services.ai_export.components.technical_shared.breadth import build_breadth_payload, classify_reference_level_state
from backend.app.services.ai_export.components.technical_shared.bundles import (
    ASSET_COMPACT_HISTORY_INSTANCE_IDS,
    ASSET_CURATED_SIGNALS,
    FX_COMPACT_HISTORY_INSTANCE_IDS,
    FX_CURATED_SIGNALS,
    OHLC_BUCKET_AGGREGATOR,
    SIGNAL_PROFILE_BUCKET_AGGREGATOR,
    CuratedSignalSpec,
    HistoryPublication,
    build_asset_annotation_requests,
    build_asset_signal_requests,
    build_fx_annotation_requests,
    build_fx_signal_requests,
    history_publication,
)
from backend.app.services.ai_export.components.technical_shared.events import EVENT_SELECTION_MINIMUM_LATEST, EVENT_SELECTION_RECENT_WINDOW_DAYS, SelectedTechnicalEvents, build_events_payload, select_technical_events, signal_results_to_discrete_events
from backend.app.services.ai_export.components.technical_shared.fx_series import FxRateHistoryError, FxTechnicalBundle, load_fx_rate_series, load_fx_technical_bundle
from backend.app.services.ai_export.components.technical_shared.indicator_tables import build_indicator_table_payloads
from backend.app.services.ai_export.components.technical_shared.price_series import (
    MIXED_PRICE_CURRENCIES,
    NO_PRICE_IN_PERIOD,
    NO_STORED_PRICE,
    build_price_buckets,
    coherent_price_currency,
    daily_return_volatility,
    is_market_open,
    latest_point_value,
    load_series_gaps,
    observations_to_rate_points,
    observed_returns,
    price_result_to_close_points,
    price_series_gap,
    price_series_seed,
    rate_series_seed,
    return_volatility,
    series_gaps,
)

__all__ = [
    "ASSET_COMPACT_HISTORY_INSTANCE_IDS",
    "ASSET_CURATED_SIGNALS",
    "BROKER_TECHNICAL_BUNDLE_RESOURCE",
    "BROKER_TECHNICAL_UNIVERSE_KWARGS",
    "EVENT_SELECTION_MINIMUM_LATEST",
    "EVENT_SELECTION_RECENT_WINDOW_DAYS",
    "FX_COMPACT_HISTORY_INSTANCE_IDS",
    "FX_CURATED_SIGNALS",
    "MIXED_PRICE_CURRENCIES",
    "NO_PRICE_IN_PERIOD",
    "NO_STORED_PRICE",
    "OHLC_BUCKET_AGGREGATOR",
    "PORTFOLIO_TECHNICAL_BUNDLE_RESOURCE",
    "PORTFOLIO_TECHNICAL_UNIVERSE_KWARGS",
    "SIGNAL_PROFILE_BUCKET_AGGREGATOR",
    "CuratedSignalSpec",
    "FxRateHistoryError",
    "FxTechnicalBundle",
    "HistoryPublication",
    "SelectedTechnicalEvents",
    "TechnicalUniverseBundle",
    "build_asset_annotation_requests",
    "build_asset_signal_requests",
    "build_breadth_payload",
    "build_events_payload",
    "build_fx_annotation_requests",
    "build_fx_signal_requests",
    "build_indicator_table_payloads",
    "build_price_buckets",
    "classify_reference_level_state",
    "coherent_price_currency",
    "compute_nav_weights",
    "daily_return_volatility",
    "eligible_positions",
    "history_publication",
    "is_market_open",
    "latest_point_value",
    "load_asset_price_results",
    "load_fx_rate_series",
    "load_fx_technical_bundle",
    "load_portfolio_or_broker_report",
    "load_series_gaps",
    "load_technical_universe_bundle",
    "observations_to_rate_points",
    "observed_returns",
    "period_contributor_asset_count",
    "period_position_leg_count",
    "price_result_to_close_points",
    "price_series_gap",
    "price_series_seed",
    "rate_series_seed",
    "return_volatility",
    "select_technical_events",
    "series_gaps",
    "signal_results_to_discrete_events",
]
