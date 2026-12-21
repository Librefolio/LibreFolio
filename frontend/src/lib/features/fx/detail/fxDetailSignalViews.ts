/**
 * fxDetailSignalViews.ts — what the FX pair page derives from its saved signals: what a sync would ask, the event markers
 * of the compared assets and each signal's summary in the signals panel.
 *
 * Pure: the page passes in what it holds, nothing here reads a store or a translator.
 *
 * @module features/fx/detail/fxDetailSignalViews
 */

import type {EventMarker} from '$lib/components/charts/PriceChartFull.svelte';
import type {RenderedSignal, SignalConfig, SignalDefinition, SignalInstanceResult} from '$lib/features/signals';
import type {SignalDataSummary} from '$lib/features/signals/components/ChartSignalsSection.svelte';
import {comparisonEventMarkers, signalSummaries} from '$lib/features/signals/detailSignalViews';

/** An asset the page knows, as far as a sync or a marker needs it. */
export interface FxDetailAsset {
    id: number;
    display_name: string;
    icon_url?: string | null;
    asset_type?: string | null;
    /** How many units the asset's quotes refer to: its events are quoted on the same base. */
    quote_base_quantity?: number | null;
}

/** The events of the compared assets, by asset id, as the server sends them. */
export type ComparisonEvents = ReadonlyMap<number, any[]>;

/** The pairs a sync of the page asks: its own first, then the ones its `fx-pair` signals compare, each once. */
export function fxDetailSyncPairs(ownSlug: string, signals: readonly SignalConfig[]): string[] {
    const slugs = new Set<string>([ownSlug]);
    for (const config of signals) {
        if (config.signalType !== 'fx-pair') continue;
        const pairSlug = String(config.params.pairSlug || '');
        if (pairSlug) slugs.add(pairSlug);
    }
    return Array.from(slugs);
}

/** The compared assets a sync of the page asks, each once; an asset the page does not know is left out. */
export function fxDetailSyncAssets(signals: readonly SignalConfig[], assets: readonly FxDetailAsset[]) {
    const items: Array<{id: number; display_name: string; icon_url?: string | null; asset_type?: string | null; provider_code?: string | null}> = [];
    const seen = new Set<number>();
    for (const config of signals) {
        if (config.signalType !== 'asset-comparison') continue;
        const assetId = Number(config.params.assetId);
        if (!assetId || seen.has(assetId)) continue;
        seen.add(assetId);
        const asset = assets.find((candidate) => candidate.id === assetId);
        if (asset) items.push({id: assetId, display_name: asset.display_name, icon_url: asset.icon_url ?? undefined, asset_type: asset.asset_type ?? null, provider_code: 'unknown'});
    }
    return items;
}

/** The chart's event markers: those of the compared assets (an FX pair has none), in the colour of the asset's line. */
export function fxDetailEventMarkers(events: ComparisonEvents, assets: readonly FxDetailAsset[], overlaySignals: readonly RenderedSignal[], unknownAssetName: (assetId: number) => string, emojiOfType?: (type: string) => string): EventMarker[] {
    return comparisonEventMarkers({comparisonEvents: events, assets, overlaySignals, assetFallbackLabel: unknownAssetName, eventTypeEmoji: emojiOfType});
}

export interface FxDetailSummaryInput {
    signals: readonly SignalConfig[];
    definitionsByType: ReadonlyMap<string, SignalDefinition>;
    instanceResults: readonly SignalInstanceResult[];
    /** The lines drawn from the backend's results. */
    backendSignals: readonly RenderedSignal[];
    comparisonEvents: ComparisonEvents;
    /** Every rate held for a compared pair. */
    pairPoints: (pairSlug: string) => ReadonlyArray<{date: string}>;
}

/** Each signal's summary for the signals panel (points, events, first day, problem), by config id. */
export function fxDetailSignalSummaries(input: FxDetailSummaryInput): Map<string, SignalDataSummary> {
    const source = {signals: input.signals, signalDefinitionsByType: input.definitionsByType, signalInstanceResults: input.instanceResults, backendOverlaySignals: input.backendSignals, comparisonEvents: input.comparisonEvents};
    return signalSummaries(source, input.pairPoints);
}
