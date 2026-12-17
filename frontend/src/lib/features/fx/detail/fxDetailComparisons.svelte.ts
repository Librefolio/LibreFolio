/**
 * fxDetailComparisons.svelte.ts — what the FX pair page compares its pair with: the assets of its `asset-comparison`
 * signals (their prices and events over the period on screen) and the rates of the pairs of its `fx-pair` signals.
 *
 * The loading is the two detail pages' own (`features/signals/comparisonLoader`); this module says what it means for a
 * pair: the pair and its direction, the request's identity, the rates the page must hold. The functions are used by their
 * bare names (`const {maybeLoadComparison} = comparisons`).
 *
 * @module features/fx/detail/fxDetailComparisons
 */

import type {SignalConfig} from '$lib/features/signals';
import {comparisonAssetIds} from '$lib/features/signals/chartPageSignals';
import {createComparisonLoader} from '$lib/features/signals/comparisonLoader.svelte';
import {loadComparisonAssetsData, type ComparisonAssetsLoadResult} from '$lib/features/signals/loadComparisonData';

type ComparisonAssets = Parameters<typeof loadComparisonAssetsData>[2];

/** What the page holds and the comparisons read: getters, so that each read sees the page as it is now. */
export interface FxDetailComparisonsDeps {
    /** The pair on the page and the direction it is shown in. */
    pair: () => {canonicalSlug: string; urlBase: string; urlQuote: string};
    signals: () => SignalConfig[];
    /** The period on screen; `isMax`: the «All» preset, whose comparisons start from the oldest day (`min`). */
    period: () => {start: string; end: string; isMax: boolean};
    /** The assets the page knows. */
    assets: () => ComparisonAssets;
    /** Whether the page is still on screen. */
    mounted: () => boolean;
    /** Whether the page holds the rates of its own pair. */
    hasChartData: () => boolean;
    /** With «All», the From the date picker shows follows the oldest comparison (Y2-CMP); `null`: none is on the chart. */
    showEarliestStart: (loaded: ComparisonAssetsLoadResult | null) => void;
    /** The overlays are drawn again from what the stores now hold. */
    refreshOverlays: () => void;
}

export function createFxDetailComparisons(deps: FxDetailComparisonsDeps) {
    /** The first day the comparisons ask for: with «All», the oldest one (`min`). Read each time, from the page as it is now. */
    const comparisonStart = () => (deps.period().isMax ? 'min' : deps.period().start);

    function comparisonLoadFingerprint(configs: SignalConfig[]): string {
        return JSON.stringify({
            peers: configs
                .filter((config) => config.signalType === 'asset-comparison')
                .map((config) => ({configId: config.id, assetId: Number(config.params.assetId)}))
                .filter((peer) => Number.isSafeInteger(peer.assetId) && peer.assetId > 0)
                .sort((left, right) => left.configId.localeCompare(right.configId)),
            start: comparisonStart(),
            end: deps.period().end,
        });
    }

    const loader = createComparisonLoader({
        mounted: deps.mounted,
        subject: () => deps.pair().canonicalSlug,
        orientation: () => `${deps.pair().urlBase}-${deps.pair().urlQuote}`,
        signals: deps.signals,
        range: () => ({start: comparisonStart(), end: deps.period().end}),
        period: deps.period,
        assets: deps.assets,
        peerIds: (configs) => comparisonAssetIds(configs),
        fingerprint: comparisonLoadFingerprint,
        hasOwnData: deps.hasChartData,
        ownPairSlug: () => deps.pair().canonicalSlug,
        showEarliestStart: deps.showEarliestStart,
        refreshOverlays: deps.refreshOverlays,
    });

    return {
        /** The events of the compared assets, by asset id. */
        get events() {
            return loader.events;
        },
        /** Whether the last `maybeLoadComparison` asked the server (it sets it before its first await). */
        get lastLoadAskedServer() {
            return loader.lastLoadAskedServer;
        },
        /** The page is left: an answer still on its way is no longer wanted. */
        cancel: loader.cancel,
        comparisonLoadFingerprint,
        invalidateComparisonState: loader.invalidate,
        maybeLoadComparison: loader.maybeLoadComparison,
        loadSignalFxPairs: loader.loadSignalFxPairs,
    };
}
