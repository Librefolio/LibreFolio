"""Reference-level classification and the weighted/unweighted breadth of a held-asset universe."""

from __future__ import annotations

import math
from collections.abc import Sequence
from decimal import Decimal

from backend.app.schemas.signals.outputs import SignalReferenceLevel
from backend.app.schemas.signals.vocabulary import SignalStatus
from backend.app.services.ai_export.components.technical_payloads import (
    BreadthStateBucket,
    UniverseBreadthPayload,
)
from backend.app.services.ai_export.components.technical_shared.asset_universe import TechnicalUniverseBundle
from backend.app.services.ai_export.components.technical_shared.bundles import ASSET_CURATED_SIGNALS
from backend.app.services.financial_math.weights import share_of
from backend.app.services.signals.registry import SignalPluginRegistry

# Absolute tolerance for "value == reference level" comparisons. Signal series
# values reaching this classifier have already been rounded/quantized by the
# owning plugin's own computation (Decimal-derived, converted to float once at
# the very output boundary), so residual floating-point noise is far below
# this bound; it exists only to guard against that noise, never to widen a
# plugin-declared threshold.
_REFERENCE_LEVEL_EQUALITY_TOLERANCE = 1e-9


def classify_reference_level_state(value: float, levels: Sequence[SignalReferenceLevel]) -> str | None:
    """Classifies `value` against the plugin's own declared reference level(s).

    - Degenerate single-level case (e.g. ROC/PPO/AROON-oscillator's "zero"):
      every value is informative relative to that one level - never collapsed
      to a single constant state. Returns ``below_<key>`` / ``at_<key>`` /
      ``above_<key>`` (equality within a tiny float tolerance, see
      `_REFERENCE_LEVEL_EQUALITY_TOLERANCE`).
    - 2+-level case (e.g. RSI/MFI/STOCH_RSI oversold/overbought): preserves the
      existing region behavior - below the lowest level / above the highest /
      "neutral" between.

    Uses only the plugin's own declared reference levels (labels + values) -
    never a hardcoded threshold.
    """
    if not levels:
        return None
    if len(levels) == 1:
        level = levels[0]
        if math.isclose(value, level.value, rel_tol=0.0, abs_tol=_REFERENCE_LEVEL_EQUALITY_TOLERANCE):
            return f"at_{level.key}"
        return f"below_{level.key}" if value < level.value else f"above_{level.key}"
    ordered = sorted(levels, key=lambda level: level.value)
    lowest, highest = ordered[0], ordered[-1]
    if value <= lowest.value:
        return lowest.key
    if value >= highest.value:
        return highest.key
    return "neutral"


def build_breadth_payload(universe: TechnicalUniverseBundle) -> UniverseBreadthPayload:  # noqa: C901 — guard-clause classification pipeline + rollup packing
    """`portfolio.technical_breadth` / `broker.technical_breadth`: reconciled weighted/unweighted breadth.

    Analyzes every `ASSET_CURATED_SIGNALS` plugin output that declares
    reference levels (e.g. RSI/MFI/STOCH_RSI's oversold/overbought, ROC's
    zero - discovered generically from `output_spec.default_reference_levels`,
    never hardcoded) over the *complete* eligible universe (requirement 5).
    For each such (signal_code, output_key), each eligible asset's *latest*
    value is classified via `classify_reference_level_state`;
    `unweighted_ratio`/`technical_normalized_weight_ratio` are relative to the
    assets for which that particular indicator actually produced a classifiable
    value (so the ratios for one indicator's states always reconcile to 1.0), and
    `covered_asset_count` (top-level) is the number of eligible assets with
    at least one classifiable indicator value. MFI naturally drops out of an
    all-MANUAL/mixed-volume universe via `SignalService`'s own
    volume-capability gating - no manual gating here.
    """
    eligible_asset_count = len(universe.asset_ids)
    leg_count = universe.period_position_leg_count
    contributor_asset_count = universe.period_contributor_asset_count
    eligible_total = sum(universe.weights.values(), Decimal(0))

    # (signal_code, output_key) -> {asset_id: (state, weight)}
    classifications: dict[tuple[str, str], dict[int, tuple[str, Decimal]]] = {}
    covered_asset_ids: set[int] = set()

    for asset_id in universe.asset_ids:
        result_by_asset = universe.price_results.by_asset_id.get(asset_id)
        if result_by_asset is None:
            continue
        weight = universe.weights.get(asset_id, Decimal(0))
        signals_by_instance = {result.instance_id: result for result in result_by_asset.signals}
        for spec in ASSET_CURATED_SIGNALS:
            result = signals_by_instance.get(spec.instance_id)
            if result is None or result.status not in (SignalStatus.OK, SignalStatus.PARTIAL):
                continue
            plugin_class = SignalPluginRegistry.get_plugin(spec.signal_code)
            if plugin_class is None:
                continue
            for output_spec in plugin_class.output_specs:
                if not output_spec.supports_reference_levels or not output_spec.default_reference_levels:
                    continue
                series = next((series for series in result.series if series.key == output_spec.key), None)
                if series is None or not series.points:
                    continue
                latest_value = series.points[-1].value
                if latest_value is None:
                    continue
                state = classify_reference_level_state(float(latest_value), output_spec.default_reference_levels)
                if state is None:
                    continue
                bucket_key = (spec.signal_code, output_spec.key)
                classifications.setdefault(bucket_key, {})[asset_id] = (state, weight)
                covered_asset_ids.add(asset_id)

    states: list[BreadthStateBucket] = []
    for signal_code, output_key in sorted(classifications):
        by_asset = classifications[(signal_code, output_key)]
        covered_count = len(by_asset)
        covered_weight = sum((weight for _state, weight in by_asset.values()), Decimal(0))
        state_counts: dict[str, int] = {}
        state_weights: dict[str, Decimal] = {}
        for _asset_id, (state, weight) in by_asset.items():
            state_counts[state] = state_counts.get(state, 0) + 1
            state_weights[state] = state_weights.get(state, Decimal(0)) + weight
        for state in sorted(state_counts):
            unweighted_count = state_counts[state]
            unweighted_ratio = (unweighted_count / covered_count) if covered_count else 0.0
            weighted_share = share_of(state_weights[state], covered_weight)
            states.append(
                BreadthStateBucket(
                    signal_code=signal_code,
                    output_key=output_key,
                    state=state,
                    covered_asset_count=covered_count,
                    covered_portfolio_weight_ratio=float(covered_weight),
                    unweighted_count=unweighted_count,
                    unweighted_ratio=unweighted_ratio,
                    technical_normalized_weight_ratio=None if weighted_share is None else float(weighted_share),
                )
            )

    covered_total = sum((universe.weights.get(asset_id, Decimal(0)) for asset_id in covered_asset_ids), Decimal(0))
    covered_share = share_of(covered_total, eligible_total)
    return UniverseBreadthPayload(
        eligible_asset_count=eligible_asset_count,
        period_position_leg_count=leg_count,
        period_contributor_asset_count=contributor_asset_count,
        covered_asset_count=len(covered_asset_ids),
        eligible_portfolio_weight_ratio=float(eligible_total),
        covered_portfolio_weight_ratio=float(covered_total),
        covered_weight_ratio=None if covered_share is None else float(covered_share),
        states=tuple(states),
    )
