/**
 * fxDetailComparisons.svelte.ts — what the FX pair page compares its pair with: the assets of its `asset-comparison`
 * signals (their prices and events over the period on screen) and the rates of the pairs of its `fx-pair` signals.
 *
 * The page draws and decides when to ask; this module holds the events the server answered, remembers what it has
 * applied so a repeat asks nothing, and loads. The functions are used by their bare names (`const {maybeLoadComparison} =
 * comparisons`).
 *
 * @module features/fx/detail/fxDetailComparisons
 */

import type {SignalConfig} from '$lib/features/signals';
import {ensureSignalFxPairs, fxPairSlugsOf} from '$lib/features/signals/comparisonSeries';
import {comparisonAssetIds} from '$lib/features/signals/chartPageSignals';
import {applyComparisonAssetsData, clearComparisonAssetsData, comparisonAnswerGenerations, comparisonAnswerIsCacheable, comparisonAnswerKey, loadComparisonAssetsData, type ComparisonAssetsLoadResult} from '$lib/features/signals/loadComparisonData';
import {getClientSessionGeneration, isClientSessionCurrent} from '$lib/stores/app/clientSession';
import {comparisonSeriesAnswers} from '$lib/stores/signalResultCache';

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
    // Comparison events (asset-comparison signals)
    let comparisonEvents = $state<Map<number, any[]>>(new Map());
    let comparisonRequestGeneration = 0;
    let comparisonAppliedFingerprint: string | null = null;
    let comparisonInFlight: {fingerprint: string; promise: Promise<void>} | null = null;
    /**
     * N64 (Q1): whether the last call of `maybeLoadComparison` asked the server. Set before its first await, so the trigger
     * reads it right after the call: the busy token goes with a request, never with a load the caches answered whole
     * (`trackComparisonLoad`).
     */
    let lastComparisonLoadAskedServer = false;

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

    function invalidateComparisonState() {
        comparisonRequestGeneration += 1;
        comparisonAppliedFingerprint = null;
        comparisonInFlight = null;
        comparisonEvents = clearComparisonAssetsData(deps.signals().filter((signal) => signal.signalType === 'asset-comparison'));
        deps.refreshOverlays();
    }

    /**
     * Load comparison asset data if any comparison signals are configured.
     * Called explicitly from onMount, handleRefresh, handleDateRangeChange, handleSignalsChange.
     */
    function maybeLoadComparison(requestedSignalConfigs: SignalConfig[] = deps.signals(), force = false): Promise<void> {
        const {canonicalSlug: slug, urlBase: base, urlQuote: quote} = deps.pair();
        const sessionGeneration = getClientSessionGeneration();
        lastComparisonLoadAskedServer = false;
        const requestedFingerprint = comparisonLoadFingerprint(requestedSignalConfigs);
        if (!force && comparisonInFlight?.fingerprint === requestedFingerprint) {
            lastComparisonLoadAskedServer = true;
            return comparisonInFlight.promise;
        }
        if (!force && comparisonAppliedFingerprint === requestedFingerprint) {
            return Promise.resolve();
        }
        comparisonInFlight = null;
        const requestVersion = ++comparisonRequestGeneration;
        const current = () =>
            deps.mounted() && isClientSessionCurrent(sessionGeneration) && deps.pair().canonicalSlug === slug && deps.pair().urlBase === base && deps.pair().urlQuote === quote && requestVersion === comparisonRequestGeneration && comparisonLoadFingerprint(deps.signals()) === requestedFingerprint;
        if (!current()) return Promise.resolve();
        if (requestedFingerprint !== comparisonAppliedFingerprint) {
            comparisonEvents = clearComparisonAssetsData(deps.signals().filter((signal) => signal.signalType === 'asset-comparison'));
            deps.refreshOverlays();
        }
        const requestedAssetIds = comparisonAssetIds(requestedSignalConfigs);
        if (requestedAssetIds.length === 0) {
            comparisonAppliedFingerprint = requestedFingerprint;
            deps.showEarliestStart(null);
            return Promise.resolve();
        }
        if (!deps.hasChartData()) return Promise.resolve();
        // N64b: the same request over the same price data comes back from the cache, in this very tick: nothing is asked, no
        // busy token opens (`lastComparisonLoadAskedServer` stays false). A peer's invalidated store, a sync of a peer, a
        // refresh (forced) miss.
        const answerKey = comparisonAnswerKey(requestedAssetIds, {start: comparisonStart(), end: deps.period().end});
        const answerGenerations = comparisonAnswerGenerations(requestedAssetIds, deps.assets());
        const cachedLoad = !force && answerGenerations !== null ? comparisonSeriesAnswers.get(answerKey, answerGenerations) : null;
        if (cachedLoad !== null) {
            comparisonEvents = applyComparisonAssetsData(
                deps.signals().filter((signal) => signal.signalType === 'asset-comparison'),
                cachedLoad,
            );
            comparisonAppliedFingerprint = requestedFingerprint;
            deps.showEarliestStart(cachedLoad);
            deps.refreshOverlays();
            return Promise.resolve();
        }
        lastComparisonLoadAskedServer = true;
        const promise = (async () => {
            try {
                const loaded = await loadComparisonAssetsData(requestedAssetIds, {start: comparisonStart(), end: deps.period().end}, deps.assets());
                if (!current()) return;
                if (answerGenerations !== null && comparisonAnswerIsCacheable(loaded)) comparisonSeriesAnswers.set(answerKey, answerGenerations, loaded);
                comparisonEvents = applyComparisonAssetsData(
                    deps.signals().filter((signal) => signal.signalType === 'asset-comparison'),
                    loaded,
                );
                comparisonAppliedFingerprint = requestedFingerprint;
                deps.showEarliestStart(loaded);
                deps.refreshOverlays();
            } catch (error) {
                if (!current()) return;
                console.error('Failed to load comparison asset data:', error);
            }
        })();
        comparisonInFlight = {fingerprint: requestedFingerprint, promise};
        const clearInFlight = () => {
            if (comparisonInFlight?.promise === promise) comparisonInFlight = null;
        };
        void promise.then(clearInFlight, clearInFlight);
        return promise;
    }

    /**
     * Y-41: load into the FX store the rates of the other pairs the saved `fx-pair` signals name, over the period on screen,
     * then redraw. A signal draws from the store, which only a sync or a refresh filled before: on a clean load, or on a pair
     * just chosen, it said «no data». The store finds its own gaps, so a pair it already holds asks nothing; the page's own
     * pair is loaded by the chart. Never throws (`ensureSignalFxPairs`).
     */
    async function loadSignalFxPairs(requestedSignalConfigs: SignalConfig[] = deps.signals()): Promise<void> {
        if (fxPairSlugsOf(requestedSignalConfigs, deps.pair().canonicalSlug).length === 0) return;
        const slug = deps.pair().canonicalSlug;
        const sessionGeneration = getClientSessionGeneration();
        const {start, end, isMax} = deps.period();
        const range = {start, end};
        await ensureSignalFxPairs(requestedSignalConfigs, slug, range, isMax);
        const now = deps.period();
        if (!deps.mounted() || deps.pair().canonicalSlug !== slug || !isClientSessionCurrent(sessionGeneration) || now.start !== range.start || now.end !== range.end) return;
        deps.refreshOverlays();
    }

    return {
        /** The events of the compared assets, by asset id. */
        get events() {
            return comparisonEvents;
        },
        /** Whether the last `maybeLoadComparison` asked the server (it sets it before its first await). */
        get lastLoadAskedServer() {
            return lastComparisonLoadAskedServer;
        },
        /** The page is left: an answer still on its way is no longer wanted. */
        cancel(): void {
            comparisonRequestGeneration += 1;
            comparisonInFlight = null;
        },
        comparisonLoadFingerprint,
        invalidateComparisonState,
        maybeLoadComparison,
        loadSignalFxPairs,
    };
}
