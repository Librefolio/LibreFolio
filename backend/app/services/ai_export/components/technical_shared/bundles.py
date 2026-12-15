"""The curated indicator and annotation bundles of the technical wave, and the Compact history set."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from types import MappingProxyType

from backend.app.schemas.signals.annotations import SignalAnnotationRequest, SignalLineCrossoverRequest, SignalThresholdCrossingRequest
from backend.app.schemas.signals.inputs import SignalBandValueSource, SignalOutputValueSource, SignalPriceValueSource
from backend.app.schemas.signals.result import SignalRequest, SignalResult
from backend.app.schemas.signals.vocabulary import SignalBandComponent, SignalPriceField
from backend.app.services.ai_export.components.types import DetailLevel, TemporalAggregatorSpec
from backend.app.services.signals.registry import SignalPluginRegistry

# =============================================================================
# Shared temporal aggregator metadata (matches catalog.py's own constant)
# =============================================================================

#: Same `kind`/description as catalog.py's private `_OHLC_BUCKET_AGGREGATOR` -
#: kept as an independent value here since catalog.py is read-only reference
#: for this workstream (not imported), but `TemporalAggregatorSpec` equality is
#: value-based so both builder modules share one canonical constant.
OHLC_BUCKET_AGGREGATOR = TemporalAggregatorSpec(kind="ohlc_bucket", description="Adaptive OHLC bucket aggregation (30/14/7 day cap), owned by the temporal engine workstream")
SIGNAL_PROFILE_BUCKET_AGGREGATOR = TemporalAggregatorSpec(
    kind="signal_profile_bucket",
    description="Plugin-declared signal profile aggregation with dated row cells",
)

_AI_EXPORT_ANNOTATION_ABSOLUTE_EPSILON = 1e-12
_AI_EXPORT_ANNOTATION_RELATIVE_EPSILON = 1e-12


# =============================================================================
# Curated indicator/annotation bundles (requirement 1)
# =============================================================================
#
# Two fixed, domain-specific bundles - one for every Asset-like target
# (Asset itself, plus Portfolio/Broker per-asset technical analysis) and one
# for FX - each an exact, explicit replica of the legacy `ASSET_FULL_BUNDLE`/
# `FX_FULL_BUNDLE` signal set and annotation topology (see
# `backend/app/services/ai_export/profiles/{asset,fx}.py`, read-only
# reference; never imported at runtime). The same bundle is requested
# regardless of `BuildScope.detail_level`. Prices use the detail-owned
# `BuildContext.bucket_plan`; each indicator resolves a plugin-owned temporal
# class plus the request detail into its own plan. The computed
# signal/annotation set itself never changes; at Compact detail only, the
# history components (indicators and events) publish a reduced subset of it
# (see `HistorySignalProfile` below).
#
# Unlike the legacy profile system, no global max-event `EventLimitSpec`, no
# `SignalOutputMode`/`requested_components` narrowing and no `SignalEligibility`
# marker are replicated here. The central detail-owned event policy preserves a
# complete recent window plus a minimum latest count per entity/annotation:
# `SignalPluginRegistry`'s own `compatible_domains` gating naturally omits
# FX-incompatible plugins (ATR/MFI/OBV are simply absent from the FX bundle
# by construction), and `SignalService`'s own `requires_meaningful_volume`
# check naturally omits MFI/OBV whenever the source's volume isn't
# authoritative - neither is re-implemented here (requirement 7).


@dataclass(frozen=True, slots=True)
class CuratedSignalSpec:
    """One explicitly-curated indicator: a stable ``instance_id`` bound to a plugin code/params."""

    instance_id: str
    signal_code: str
    params: Mapping[str, object] = MappingProxyType({})


#: Exact replica of legacy `ASSET_FULL_BUNDLE`'s 20 signal instances (see
#: `profiles/asset.py` lines 320-437) - reused unchanged for Asset and every
#: Portfolio/Broker per-asset technical section.
ASSET_CURATED_SIGNALS: tuple[CuratedSignalSpec, ...] = (
    CuratedSignalSpec("ema_20", "EMA", MappingProxyType({"period": 20, "offset": 0.0})),
    CuratedSignalSpec("ema_50", "EMA", MappingProxyType({"period": 50, "offset": 0.0})),
    CuratedSignalSpec("ema_200", "EMA", MappingProxyType({"period": 200, "offset": 0.0})),
    CuratedSignalSpec("sma_50", "SMA", MappingProxyType({"period": 50})),
    CuratedSignalSpec("sma_200", "SMA", MappingProxyType({"period": 200})),
    CuratedSignalSpec("kama_20", "KAMA", MappingProxyType({"period": 20})),
    CuratedSignalSpec("aroon_25", "AROON", MappingProxyType({"period": 25})),
    CuratedSignalSpec("adx_14", "ADX", MappingProxyType({"period": 14})),
    CuratedSignalSpec("donchian_20", "DONCHIAN", MappingProxyType({"period": 20})),
    CuratedSignalSpec("rsi_14", "RSI", MappingProxyType({"period": 14, "overbought": 70, "oversold": 30})),
    CuratedSignalSpec("macd_12_26_9", "MACD", MappingProxyType({"fastPeriod": 12, "slowPeriod": 26, "signalPeriod": 9})),
    CuratedSignalSpec("ppo_12_26_9", "PPO", MappingProxyType({"fastPeriod": 12, "slowPeriod": 26, "signalPeriod": 9})),
    CuratedSignalSpec("roc_20", "ROC", MappingProxyType({"period": 20})),
    CuratedSignalSpec("stoch_rsi_14_3", "STOCH_RSI", MappingProxyType({"period": 14, "dPeriod": 3, "overbought": 80, "oversold": 20})),
    CuratedSignalSpec("cci_20", "CCI", MappingProxyType({"period": 20})),
    CuratedSignalSpec("bollinger_20_2", "BOLLINGER", MappingProxyType({"period": 20, "multiplier": 2.0})),
    CuratedSignalSpec("atr_14", "ATR", MappingProxyType({"period": 14})),
    CuratedSignalSpec("natr_14", "NATR", MappingProxyType({"period": 14})),
    CuratedSignalSpec("mfi_14", "MFI", MappingProxyType({"period": 14, "overbought": 80, "oversold": 20})),
    CuratedSignalSpec("obv", "OBV"),
)

#: Exact replica of legacy `FX_FULL_BUNDLE`'s 12 signal instances (see
#: `profiles/fx.py` lines 233-292) - no ADX/AROON/DONCHIAN/CCI/ATR/NATR/MFI/OBV
#: by design (no volume, no high/low needed for FX conversion series).
FX_CURATED_SIGNALS: tuple[CuratedSignalSpec, ...] = (
    CuratedSignalSpec("ema_20", "EMA", MappingProxyType({"period": 20, "offset": 0.0})),
    CuratedSignalSpec("ema_50", "EMA", MappingProxyType({"period": 50, "offset": 0.0})),
    CuratedSignalSpec("ema_200", "EMA", MappingProxyType({"period": 200, "offset": 0.0})),
    CuratedSignalSpec("sma_50", "SMA", MappingProxyType({"period": 50})),
    CuratedSignalSpec("sma_200", "SMA", MappingProxyType({"period": 200})),
    CuratedSignalSpec("kama_20", "KAMA", MappingProxyType({"period": 20})),
    CuratedSignalSpec("rsi_14", "RSI", MappingProxyType({"period": 14, "overbought": 70, "oversold": 30})),
    CuratedSignalSpec("macd_12_26_9", "MACD", MappingProxyType({"fastPeriod": 12, "slowPeriod": 26, "signalPeriod": 9})),
    CuratedSignalSpec("ppo_12_26_9", "PPO", MappingProxyType({"fastPeriod": 12, "slowPeriod": 26, "signalPeriod": 9})),
    CuratedSignalSpec("roc_20", "ROC", MappingProxyType({"period": 20})),
    CuratedSignalSpec("stoch_rsi_14_3", "STOCH_RSI", MappingProxyType({"period": 14, "dPeriod": 3, "overbought": 80, "oversold": 20})),
    CuratedSignalSpec("bollinger_20_2", "BOLLINGER", MappingProxyType({"period": 20, "multiplier": 2.0})),
)

# -----------------------------------------------------------------------------
# The history Signal set at Compact detail (78 L7, the developer's D5 of 23/11/2026)
# -----------------------------------------------------------------------------
#
# Only Compact reduces the Signal set; Standard and Full differ from it in density only. The reduction is a
# publication rule, never a computation one: every instance above is still computed at every detail, so the
# summary components (coverage, breadth, digest, context events, market contexts) read the same results at every
# detail, and an event's value bounds still read every result. Only the history components publish less:
# `{portfolio,broker}.technical_{indicators,events}`, `asset.{indicators,states_events}`,
# `fx.{indicators,states_events}`. The Asset set keeps MACD rather than PPO because the Asset events sit on MACD
# (`macd_signal`, `macd_histogram_zero`); the FX set keeps PPO, where its events sit. Every crossover between two
# instances (EMA 20/50, EMA 50/200) joins two instances both sets keep.

#: The 10 of the 20 Asset instances an Asset, Portfolio or Broker history publishes at Compact detail.
ASSET_COMPACT_HISTORY_INSTANCE_IDS: frozenset[str] = frozenset({"ema_20", "ema_50", "ema_200", "rsi_14", "roc_20", "macd_12_26_9", "bollinger_20_2", "natr_14", "adx_14", "obv"})

#: The 7 of the 12 FX instances an FX history publishes at Compact detail.
FX_COMPACT_HISTORY_INSTANCE_IDS: frozenset[str] = frozenset({"ema_20", "ema_50", "ema_200", "rsi_14", "roc_20", "ppo_12_26_9", "bollinger_20_2"})


@dataclass(frozen=True, slots=True)
class HistoryPublication:
    """What one history component publishes at one detail level.

    ``listed_instance_ids`` is ``None`` when every computed instance is published (Standard, Full). The two
    ``compact_unlisted_*`` tuples are ``None`` outside Compact, so the payloads of Standard and Full carry no list.
    """

    listed_instance_ids: frozenset[str] | None
    compact_unlisted_instance_ids: tuple[str, ...] | None
    compact_unlisted_event_instance_ids: tuple[str, ...] | None

    def lists(self, instance_id: str) -> bool:
        return self.listed_instance_ids is None or instance_id in self.listed_instance_ids

    def listed_results(self, results: Sequence[SignalResult]) -> tuple[SignalResult, ...]:
        return tuple(result for result in results if self.lists(result.instance_id))


def history_publication(*, fx: bool, detail_level: DetailLevel | None) -> HistoryPublication:
    """The history Signal set for one domain family (FX, or every Asset-like target) at one detail level.

    At Compact: the instances not listed are every requested one outside the reduced set, whatever its status (the
    coverage component states the status); the event list keeps only those of them that carry an annotation in the
    topology, so it never names an instance that has no events at any detail. Both sorted by ``instance_id``, the
    coverage component's own order.
    """
    if detail_level != DetailLevel.COMPACT:
        return HistoryPublication(listed_instance_ids=None, compact_unlisted_instance_ids=None, compact_unlisted_event_instance_ids=None)
    specs = FX_CURATED_SIGNALS if fx else ASSET_CURATED_SIGNALS
    listed = FX_COMPACT_HISTORY_INSTANCE_IDS if fx else ASSET_COMPACT_HISTORY_INSTANCE_IDS
    annotations = build_fx_annotation_requests() if fx else build_asset_annotation_requests()
    annotated = {annotation.attach_to_instance_id for annotation in annotations}
    unlisted = tuple(sorted(spec.instance_id for spec in specs if spec.instance_id not in listed))
    return HistoryPublication(
        listed_instance_ids=listed,
        compact_unlisted_instance_ids=unlisted,
        compact_unlisted_event_instance_ids=tuple(instance_id for instance_id in unlisted if instance_id in annotated),
    )


def _signal_requests(specs: Sequence[CuratedSignalSpec]) -> tuple[SignalRequest, ...]:
    return tuple(SignalRequest(instance_id=spec.instance_id, signal_code=spec.signal_code, params=dict(spec.params)) for spec in specs)


def build_asset_signal_requests() -> tuple[SignalRequest, ...]:
    """The fixed, explicit Asset-bundle signal requests (Asset and Portfolio/Broker per-asset)."""
    return _signal_requests(ASSET_CURATED_SIGNALS)


def build_fx_signal_requests() -> tuple[SignalRequest, ...]:
    """The fixed, explicit FX-bundle signal requests."""
    return _signal_requests(FX_CURATED_SIGNALS)


def _own_param_value(specs: Sequence[CuratedSignalSpec], instance_id: str, param_key: str) -> float:
    """Reads a threshold value from a curated instance's *own* requested params (RSI/MFI/STOCH_RSI).

    These plugins expose `overbought`/`oversold` as tunable parameters whose
    defaults the curated bundle deliberately keeps at the plugins' own
    declared defaults - reading the value back from the instance's own
    params (rather than hardcoding it a second time) keeps the annotation
    threshold and the actually-computed parameter a single source of truth.
    """
    for spec in specs:
        if spec.instance_id == instance_id:
            return float(spec.params[param_key])
    raise ValueError(f"no curated signal instance {instance_id!r} in bundle")


def _declared_zero_level(signal_code: str, output_key: str) -> float:
    """Reads a plugin's own declared "zero" reference level for one output (ROC/PPO) - never hardcoded."""
    plugin_class = SignalPluginRegistry.get_plugin(signal_code)
    if plugin_class is None:
        raise ValueError(f"unknown curated plugin signal_code={signal_code!r}")
    output_spec = next((spec for spec in plugin_class.output_specs if spec.key == output_key), None)
    if output_spec is None:
        raise ValueError(f"{signal_code} declares no output {output_key!r}")
    level = next((lvl for lvl in output_spec.default_reference_levels if lvl.key == "zero"), None)
    if level is None:
        raise ValueError(f"{signal_code}.{output_key} declares no 'zero' reference level")
    return level.value


def _line_crossover(key: str, attach_to_instance_id: str, left, right) -> SignalLineCrossoverRequest:
    return SignalLineCrossoverRequest(
        key=key,
        attach_to_instance_id=attach_to_instance_id,
        left=left,
        right=right,
        observed_only=True,
        epsilon=_AI_EXPORT_ANNOTATION_ABSOLUTE_EPSILON,
        relative_epsilon=_AI_EXPORT_ANNOTATION_RELATIVE_EPSILON,
    )


def _threshold_crossing(key: str, attach_to_instance_id: str, source, threshold: float) -> SignalThresholdCrossingRequest:
    return SignalThresholdCrossingRequest(
        key=key,
        attach_to_instance_id=attach_to_instance_id,
        source=source,
        threshold=threshold,
        observed_only=True,
        epsilon=_AI_EXPORT_ANNOTATION_ABSOLUTE_EPSILON,
        relative_epsilon=_AI_EXPORT_ANNOTATION_RELATIVE_EPSILON,
    )


def _price_source() -> SignalPriceValueSource:
    return SignalPriceValueSource(field=SignalPriceField.CLOSE)


def _output_source(instance_id: str, series_key: str) -> SignalOutputValueSource:
    return SignalOutputValueSource(instance_id=instance_id, series_key=series_key)


def _band_source(instance_id: str, series_key: str, component: SignalBandComponent) -> SignalBandValueSource:
    return SignalBandValueSource(instance_id=instance_id, series_key=series_key, component=component)


def build_asset_annotation_requests() -> tuple[SignalAnnotationRequest, ...]:
    """The fixed, explicit Asset-bundle annotation topology - exact replica of legacy `_asset_annotations`.

    Threshold values are read from the plugin's own declared metadata
    wherever available (RSI/MFI/STOCH_RSI's own `overbought`/`oversold`
    params); ADX's trend threshold (25) and MACD's histogram-zero threshold
    (0) have no plugin-declared reference level to source from, so they are
    explicit topology values (allowed per requirement). Events are restricted
    to observed market dates and use a deterministic absolute+relative epsilon.
    No legacy 10/40/120 caps are applied.
    """
    specs = ASSET_CURATED_SIGNALS
    return (
        _line_crossover("price_ema_20", "ema_20", _price_source(), _output_source("ema_20", "ema")),
        _line_crossover("ema_20_ema_50", "ema_20", _output_source("ema_20", "ema"), _output_source("ema_50", "ema")),
        _line_crossover("ema_50_ema_200", "ema_50", _output_source("ema_50", "ema"), _output_source("ema_200", "ema")),
        _threshold_crossing("rsi_14_oversold_30", "rsi_14", _output_source("rsi_14", "rsi"), _own_param_value(specs, "rsi_14", "oversold")),
        _threshold_crossing("rsi_14_overbought_70", "rsi_14", _output_source("rsi_14", "rsi"), _own_param_value(specs, "rsi_14", "overbought")),
        _line_crossover("macd_signal", "macd_12_26_9", _output_source("macd_12_26_9", "macd"), _output_source("macd_12_26_9", "signal")),
        _threshold_crossing("macd_histogram_zero", "macd_12_26_9", _output_source("macd_12_26_9", "histogram"), 0.0),
        _threshold_crossing("mfi_14_oversold_20", "mfi_14", _output_source("mfi_14", "mfi"), _own_param_value(specs, "mfi_14", "oversold")),
        _threshold_crossing("mfi_14_overbought_80", "mfi_14", _output_source("mfi_14", "mfi"), _own_param_value(specs, "mfi_14", "overbought")),
        _line_crossover("price_bollinger_lower", "bollinger_20_2", _price_source(), _band_source("bollinger_20_2", "bands", SignalBandComponent.LOWER)),
        _line_crossover("price_bollinger_middle", "bollinger_20_2", _price_source(), _band_source("bollinger_20_2", "bands", SignalBandComponent.MIDDLE)),
        _line_crossover("price_bollinger_upper", "bollinger_20_2", _price_source(), _band_source("bollinger_20_2", "bands", SignalBandComponent.UPPER)),
        _threshold_crossing("adx_14_trend_25", "adx_14", _output_source("adx_14", "adx"), 25.0),
        _line_crossover("stoch_rsi_k_d", "stoch_rsi_14_3", _output_source("stoch_rsi_14_3", "k"), _output_source("stoch_rsi_14_3", "d")),
        _threshold_crossing("stoch_rsi_k_oversold_20", "stoch_rsi_14_3", _output_source("stoch_rsi_14_3", "k"), _own_param_value(specs, "stoch_rsi_14_3", "oversold")),
        _threshold_crossing("stoch_rsi_k_overbought_80", "stoch_rsi_14_3", _output_source("stoch_rsi_14_3", "k"), _own_param_value(specs, "stoch_rsi_14_3", "overbought")),
        _line_crossover("price_donchian_lower", "donchian_20", _price_source(), _band_source("donchian_20", "channels", SignalBandComponent.LOWER)),
        _line_crossover("price_donchian_middle", "donchian_20", _price_source(), _band_source("donchian_20", "channels", SignalBandComponent.MIDDLE)),
        _line_crossover("price_donchian_upper", "donchian_20", _price_source(), _band_source("donchian_20", "channels", SignalBandComponent.UPPER)),
    )


def build_fx_annotation_requests() -> tuple[SignalAnnotationRequest, ...]:
    """The fixed, explicit FX-bundle annotation topology - exact replica of legacy `_fx_annotations`.

    PPO's own declared "zero" reference level lives on its ``ppo`` output
    (not ``histogram``); its value (0.0) is still sourced from that plugin
    metadata rather than a second hardcoded literal, then attached to the
    ``histogram`` threshold - explicit cross-output topology, generic value.
    ROC's zero level is declared directly on its sole ``roc`` output, so it
    is fully generic. No legacy 10/40/120 caps (requirement 4).
    """
    specs = FX_CURATED_SIGNALS
    return (
        _line_crossover("rate_ema_20", "ema_20", _price_source(), _output_source("ema_20", "ema")),
        _line_crossover("ema_20_ema_50", "ema_20", _output_source("ema_20", "ema"), _output_source("ema_50", "ema")),
        _line_crossover("ema_50_ema_200", "ema_50", _output_source("ema_50", "ema"), _output_source("ema_200", "ema")),
        _threshold_crossing("rsi_14_oversold_30", "rsi_14", _output_source("rsi_14", "rsi"), _own_param_value(specs, "rsi_14", "oversold")),
        _threshold_crossing("rsi_14_overbought_70", "rsi_14", _output_source("rsi_14", "rsi"), _own_param_value(specs, "rsi_14", "overbought")),
        _line_crossover("ppo_signal", "ppo_12_26_9", _output_source("ppo_12_26_9", "ppo"), _output_source("ppo_12_26_9", "signal")),
        _threshold_crossing("ppo_histogram_zero", "ppo_12_26_9", _output_source("ppo_12_26_9", "histogram"), _declared_zero_level("PPO", "ppo")),
        _line_crossover("rate_bollinger_lower", "bollinger_20_2", _price_source(), _band_source("bollinger_20_2", "bands", SignalBandComponent.LOWER)),
        _line_crossover("rate_bollinger_middle", "bollinger_20_2", _price_source(), _band_source("bollinger_20_2", "bands", SignalBandComponent.MIDDLE)),
        _line_crossover("rate_bollinger_upper", "bollinger_20_2", _price_source(), _band_source("bollinger_20_2", "bands", SignalBandComponent.UPPER)),
        _threshold_crossing("roc_20_zero", "roc_20", _output_source("roc_20", "roc"), _declared_zero_level("ROC", "roc")),
        _line_crossover("stoch_rsi_k_d", "stoch_rsi_14_3", _output_source("stoch_rsi_14_3", "k"), _output_source("stoch_rsi_14_3", "d")),
        _threshold_crossing("stoch_rsi_k_oversold_20", "stoch_rsi_14_3", _output_source("stoch_rsi_14_3", "k"), _own_param_value(specs, "stoch_rsi_14_3", "oversold")),
        _threshold_crossing("stoch_rsi_k_overbought_80", "stoch_rsi_14_3", _output_source("stoch_rsi_14_3", "k"), _own_param_value(specs, "stoch_rsi_14_3", "overbought")),
    )
