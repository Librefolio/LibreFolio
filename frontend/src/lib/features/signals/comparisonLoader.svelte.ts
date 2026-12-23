/**
 * comparisonLoader.svelte.ts — what a detail page (asset, FX pair) compares its subject with: the prices and events of the
 * assets of its `asset-comparison` signals, and the rates of the pairs of its `fx-pair` signals.
 *
 * The page draws and decides when to ask; this module holds the events the server answered, remembers what it has applied so
 * a repeat asks nothing (and keeps the answers in the shared cache, N64b), drops an answer the page has moved past, and loads.
 * What differs between the pages comes in through the dependencies, as getters, so that each read sees the page as it is now.
 *
 * @module features/signals/comparisonLoader
 */

import type {SignalConfig} from '$lib/features/signals';
import {ensureSignalFxPairs, fxPairSlugsOf} from '$lib/features/signals/comparisonSeries';
import {applyComparisonAssetsData, clearComparisonAssetsData, comparisonAnswerGenerations, comparisonAnswerIsCacheable, comparisonAnswerKey, loadComparisonAssetsData, type ComparisonAssetsLoadResult} from '$lib/features/signals/loadComparisonData';
import {getClientSessionGeneration, isClientSessionCurrent} from '$lib/stores/app/clientSession';
import {comparisonSeriesAnswers} from '$lib/stores/signalResultCache';
import {logLocalError} from '$lib/api/apiErrorConsole';

type ComparisonAssets = Parameters<typeof loadComparisonAssetsData>[2];

export interface ComparisonLoaderDeps {
    /** Whether the page is still on screen. */
    mounted: () => boolean;
    /** Whether the view on screen draws comparisons (the asset page only under prices). Default: always. */
    drawsComparisons?: () => boolean;
    /** What the page is about (the asset id, the pair): an answer for another one is dropped. */
    subject: () => string;
    /** The way the subject is shown, when it changes what is asked (a pair and its inverse). */
    orientation?: () => string;
    signals: () => SignalConfig[];
    /** The period the comparisons are asked over; with «All» it starts from `min`. */
    range: () => {start: string; end: string};
    /** The period on screen, for the rates of the `fx-pair` signals; `isMax`: the «All» preset. */
    period: () => {start: string; end: string; isMax: boolean};
    /** The assets the page knows. */
    assets: () => ComparisonAssets;
    /** The compared assets of a list of signals. */
    peerIds: (configs: SignalConfig[]) => number[];
    /** What identifies the request of a list of signals. */
    fingerprint: (configs: SignalConfig[]) => string;
    /** Whether the events held still answer the applied request. Default: yes. */
    isHeld?: (configs: SignalConfig[], events: Map<number, any[]>) => boolean;
    /** Whether the page holds its own prices: before that there is nothing to compare with. */
    hasOwnData: () => boolean;
    /** The currency the comparisons are converted into; none: their own. */
    targetCurrency?: () => string | undefined;
    /** The pair the page draws itself, left out of the `fx-pair` rates. */
    ownPairSlug?: () => string | undefined;
    /** With «All», the From the date picker shows follows the oldest comparison (Y2-CMP); `null`: none is on the chart. */
    showEarliestStart: (loaded: ComparisonAssetsLoadResult | null) => void;
    /** The overlays are drawn again from what the stores now hold. */
    refreshOverlays: () => void;
}

export function createComparisonLoader(deps: ComparisonLoaderDeps) {
    let comparisonEvents = $state<Map<number, any[]>>(new Map());
    let requestGeneration = 0;
    let appliedFingerprint: string | null = null;
    let inFlight: {fingerprint: string; promise: Promise<void>} | null = null;
    /**
     * N64 (Q1): whether the last call of `maybeLoadComparison` asked the server. Set before its first await, so the trigger
     * reads it right after the call: the busy token goes with a request, never with a load the caches answered whole.
     */
    let lastLoadAskedServer = false;

    const draws = () => deps.drawsComparisons?.() ?? true;
    const comparisonSignals = () => deps.signals().filter((signal) => signal.signalType === 'asset-comparison');
    const orientation = () => deps.orientation?.() ?? '';

    /** The answer still on its way is no longer wanted: a later request, a sync or the page leaving replaces it. */
    function cancel(): void {
        requestGeneration += 1;
        inFlight = null;
    }

    /** Forget what was applied: the next load asks (or reads the cache) again. */
    function forgetApplied(): void {
        appliedFingerprint = null;
    }

    function invalidate(): void {
        cancel();
        forgetApplied();
        comparisonEvents = clearComparisonAssetsData(comparisonSignals());
        deps.refreshOverlays();
    }

    function apply(loaded: ComparisonAssetsLoadResult, fingerprint: string): void {
        comparisonEvents = applyComparisonAssetsData(comparisonSignals(), loaded);
        appliedFingerprint = fingerprint;
        deps.showEarliestStart(loaded);
        deps.refreshOverlays();
    }

    /**
     * Load the comparison assets' data if any comparison signal is configured. A repeat of the applied request asks nothing
     * unless `force`; the request in flight is joined. Rejects on a failed load only with `propagateError`.
     */
    function maybeLoadComparison(requestedSignalConfigs: SignalConfig[] = deps.signals(), force = false, propagateError = false): Promise<void> {
        lastLoadAskedServer = false;
        const subject = deps.subject();
        const shownAs = orientation();
        const sessionGeneration = getClientSessionGeneration();
        const requestedFingerprint = deps.fingerprint(requestedSignalConfigs);
        if (!force && inFlight?.fingerprint === requestedFingerprint) {
            lastLoadAskedServer = true;
            return inFlight.promise;
        }
        if (!force && appliedFingerprint === requestedFingerprint && (deps.isHeld?.(requestedSignalConfigs, comparisonEvents) ?? true)) {
            return Promise.resolve();
        }
        inFlight = null;
        const requestVersion = ++requestGeneration;
        const current = () => deps.mounted() && draws() && deps.subject() === subject && orientation() === shownAs && isClientSessionCurrent(sessionGeneration) && requestVersion === requestGeneration && deps.fingerprint(deps.signals()) === requestedFingerprint;
        if (!current()) return Promise.resolve();
        if (requestedFingerprint !== appliedFingerprint) {
            comparisonEvents = clearComparisonAssetsData(comparisonSignals());
            deps.refreshOverlays();
        }
        const requestedAssetIds = deps.peerIds(requestedSignalConfigs);
        if (requestedAssetIds.length === 0) {
            appliedFingerprint = requestedFingerprint;
            deps.showEarliestStart(null);
            return Promise.resolve();
        }
        if (!deps.hasOwnData()) return Promise.resolve();
        // N64b: the same request over the same price data comes back from the cache, in this very tick: nothing is asked, no
        // busy token opens (`lastLoadAskedServer` stays false). Any invalidation of a peer's store, a sync, a refresh (forced)
        // misses.
        const range = deps.range();
        const targetCurrency = deps.targetCurrency?.();
        const answerKey = comparisonAnswerKey(requestedAssetIds, range, targetCurrency);
        const answerGenerations = comparisonAnswerGenerations(requestedAssetIds, deps.assets(), targetCurrency);
        const cachedLoad = !force && answerGenerations !== null ? comparisonSeriesAnswers.get(answerKey, answerGenerations) : null;
        if (cachedLoad !== null) {
            apply(cachedLoad, requestedFingerprint);
            return Promise.resolve();
        }
        lastLoadAskedServer = true;
        const promise = (async () => {
            try {
                const loaded = await loadComparisonAssetsData(requestedAssetIds, deps.range(), deps.assets(), undefined, targetCurrency);
                if (!current()) return;
                if (answerGenerations !== null && comparisonAnswerIsCacheable(loaded)) comparisonSeriesAnswers.set(answerKey, answerGenerations, loaded);
                apply(loaded, requestedFingerprint);
            } catch (error) {
                if (!current()) return;
                logLocalError('Failed to load comparison asset data:', error);
                if (propagateError) throw error;
            }
        })();
        inFlight = {fingerprint: requestedFingerprint, promise};
        const clearInFlight = () => {
            if (inFlight?.promise === promise) inFlight = null;
        };
        void promise.then(clearInFlight, clearInFlight);
        return promise;
    }

    /**
     * Y-41: load into the FX store the rates of the pairs the saved `fx-pair` signals name, over the period on screen, then
     * redraw. A signal draws from the store, which only a sync or a refresh filled before: on a clean load, or on a pair just
     * chosen, it said «no data». The store finds its own gaps, so a pair it already holds asks nothing; the page's own pair is
     * loaded by the chart. Never throws (`ensureSignalFxPairs`).
     */
    async function loadSignalFxPairs(requestedSignalConfigs: SignalConfig[] = deps.signals()): Promise<void> {
        if (!draws() || fxPairSlugsOf(requestedSignalConfigs, deps.ownPairSlug?.()).length === 0) return;
        const subject = deps.subject();
        const sessionGeneration = getClientSessionGeneration();
        const {start, end, isMax} = deps.period();
        const range = {start, end};
        await ensureSignalFxPairs(requestedSignalConfigs, deps.ownPairSlug?.(), range, isMax);
        const now = deps.period();
        if (!deps.mounted() || deps.subject() !== subject || !isClientSessionCurrent(sessionGeneration) || now.start !== range.start || now.end !== range.end) return;
        deps.refreshOverlays();
    }

    return {
        /** The events of the compared assets, by asset id. */
        get events() {
            return comparisonEvents;
        },
        /** A page that reads the same events off another load (the asset page's rolling return) writes them here. */
        set events(value: Map<number, any[]>) {
            comparisonEvents = value;
        },
        /** Whether the last `maybeLoadComparison` asked the server (it sets it before its first await). */
        get lastLoadAskedServer() {
            return lastLoadAskedServer;
        },
        cancel,
        forgetApplied,
        invalidate,
        maybeLoadComparison,
        loadSignalFxPairs,
    };
}
