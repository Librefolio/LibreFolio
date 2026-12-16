/**
 * assetDetailSync.ts — the sync actions of the asset detail page: one asset (the page's or a compared one) and one FX pair.
 *
 * Moved out of the page: `handleSyncAsset` (one press at a time per asset), the sync it runs, and `handleSyncPair` (one
 * press at a time per pair). The bodies are the page's own; the page's state is read through `AssetDetailSyncInput`, an
 * object of getters, with a setter where a body writes. Every answer is dropped, after the caches are emptied, when the
 * page moved on while the request was in flight (`current()`): the route, the session, the range, the display currency,
 * the mode, the window and the signal data.
 *
 * @module features/assets/detail/assetDetailSync
 */

import {get} from 'svelte/store';
import {_ as t} from '$lib/i18n';
import {zodiosApi} from '$lib/api';
import {toasts} from '$lib/stores/app/toastStore.svelte';
import {ensureFxRangeLoaded, getFxStore} from '$lib/features/fx/fxStoreRegistry';
import {asFxSyncBusy, fxSyncBusyFor, fxSyncBusyText, guardedFxSync} from '$lib/features/fx/fxSyncGuard.svelte';
import {invalidateAssetPriceStore} from '$lib/stores/assetPriceStoreRegistry';
import {buildComparisonSyncRange, clearComparisonAssetsData, collectConfiguredComparisonFxSlugs} from '$lib/features/signals/loadComparisonData';
import {signalDataContextFingerprint} from '$lib/features/signals/chartPageSignals';
import {buildAssetSyncToast, buildFxSyncToast} from '$lib/utils/sync/syncToastHelpers';
import {clearAssetPageAnswers} from '$lib/stores/signalResultCache';
import {mergeChartPointsIncremental} from '$lib/features/assets/detail/assetDetailChartPoints';
import {getClientSessionGeneration, isClientSessionCurrent} from '$lib/stores/app/clientSession';
import type {SignalConfig} from '$lib/features/signals';
import {joinPairCodes} from '$lib/utils/fx/pairSlug';

/** What the sync actions read of the page, and write: getters, with a setter for what a body assigns. */
export interface AssetDetailSyncInput {
    readonly pageAlive: boolean;
    /** The asset of the page's route: an answer for another route is dropped. */
    readonly pageAssetId: number;
    readonly syncDateStart: string;
    readonly dateStart: string;
    readonly dateEnd: string;
    readonly displayCurrency: string;
    readonly primaryMode: 'price' | 'calendar-return';
    readonly calendarWindowDays: number;
    readonly signals: SignalConfig[];
    readonly allAssets: Array<{id: number; currency?: string}>;
    readonly comparisonEvents: Map<number, any[]>;
    readonly allConfiguredFxSlugs: string[];
    readonly assetInfo: {currency: string} | null;
    chartData: any[];
    chartRequestGeneration: number;
    comparisonRequestGeneration: number;
    comparisonInFlight: {fingerprint: string; promise: Promise<void>} | null;
    comparisonAppliedFingerprint: string | null;
    overlayDataVersion: number;
    loadChartData(force?: boolean, requestedSignalConfigs?: SignalConfig[]): Promise<void>;
    maybeLoadComparison(propagateError?: boolean, requestedSignalConfigs?: SignalConfig[], force?: boolean): Promise<void>;
    rearmMaxPendingBeforeReload(): void;
}

/**
 * The page's sync actions. Create it while the page initialises: the asset ids it is syncing are a `$state` the page's
 * comparison rows read (`syncingComparisonAssetIds`).
 */
export function createAssetDetailSync(input: AssetDetailSyncInput) {
    const fxSyncRequestGenerations = new Map<string, number>();
    const activeFxSyncRequests = new Map<string, number>();
    const assetSyncRequestGenerations = new Map<number, number>();
    const activeAssetSyncRequests = new Map<number, number>();
    let syncingComparisonAssetIds = $state<Set<number>>(new Set());

    async function handleSyncAsset(assetId: number, opts: {silent?: boolean} = {}) {
        if (activeAssetSyncRequests.has(assetId)) return;
        const requestGeneration = (assetSyncRequestGenerations.get(assetId) ?? 0) + 1;
        assetSyncRequestGenerations.set(assetId, requestGeneration);
        activeAssetSyncRequests.set(assetId, requestGeneration);
        syncingComparisonAssetIds = new Set(activeAssetSyncRequests.keys());
        try {
            await runSyncAsset(assetId, opts, requestGeneration);
        } finally {
            if (activeAssetSyncRequests.get(assetId) === requestGeneration) {
                activeAssetSyncRequests.delete(assetId);
            }
            syncingComparisonAssetIds = new Set(activeAssetSyncRequests.keys());
        }
    }

    async function runSyncAsset(assetId: number, opts: {silent?: boolean}, requestGeneration: number) {
        const silent = opts.silent === true;
        const pageAssetId = input.pageAssetId;
        const sessionGeneration = getClientSessionGeneration();
        const requestedStart = input.syncDateStart;
        const requestedCacheStart = input.dateStart;
        const requestedEnd = input.dateEnd;
        const requestedDisplayCurrency = input.displayCurrency;
        const requestedPrimaryMode = input.primaryMode;
        const requestedCalendarWindow = input.calendarWindowDays;
        const calendarLookbackDays = requestedPrimaryMode === 'calendar-return' ? requestedCalendarWindow : 0;
        const requestedSyncRange = buildComparisonSyncRange({start: requestedStart, end: requestedEnd}, {calendarLookbackDays});
        const requestedCacheRange = buildComparisonSyncRange({start: requestedCacheStart, end: requestedEnd}, {calendarLookbackDays});
        const requestedSignals = input.signals;
        const requestedSignalDataFingerprint = signalDataContextFingerprint(requestedSignals);
        const comparisonAsset = input.allAssets.find((asset) => asset.id === assetId);
        const requiredFxSlugs = collectConfiguredComparisonFxSlugs(comparisonAsset?.currency, requestedDisplayCurrency, input.comparisonEvents.get(assetId) ?? [], input.allConfiguredFxSlugs);
        const requestedMainAssetCurrency = input.assetInfo?.currency;
        const mainConversionFxSlug = requestedMainAssetCurrency && requestedDisplayCurrency && requestedMainAssetCurrency !== requestedDisplayCurrency ? joinPairCodes([requestedMainAssetCurrency, requestedDisplayCurrency]) : null;
        const current = () =>
            input.pageAlive &&
            input.pageAssetId === pageAssetId &&
            isClientSessionCurrent(sessionGeneration) &&
            activeAssetSyncRequests.get(assetId) === requestGeneration &&
            input.syncDateStart === requestedStart &&
            input.dateStart === requestedCacheStart &&
            input.dateEnd === requestedEnd &&
            input.displayCurrency === requestedDisplayCurrency &&
            input.primaryMode === requestedPrimaryMode &&
            (requestedPrimaryMode !== 'calendar-return' || input.calendarWindowDays === requestedCalendarWindow) &&
            signalDataContextFingerprint(input.signals) === requestedSignalDataFingerprint;

        const assetRequest = zodiosApi.sync_prices_bulk_api_v1_assets_prices_sync_post([
            {
                asset_id: assetId,
                date_range: requestedSyncRange,
            },
        ]);
        const fxRequest =
            requiredFxSlugs.length > 0
                ? guardedFxSync(requiredFxSlugs, () =>
                      zodiosApi.sync_rates_api_v1_fx_currencies_sync_post({
                          pairs: requiredFxSlugs,
                          start: requestedSyncRange.start,
                          end: requestedSyncRange.end,
                      }),
                  )
                : Promise.resolve(null);
        const [assetOutcome, fxOutcome] = await Promise.allSettled([assetRequest, fxRequest]);
        // N64: a sync may have changed what a kept signal answer was computed from — this asset, a comparison peer, a
        // pair — even when its answer finds the page moved on: every answer is asked again, as before the cache.
        clearAssetPageAnswers();
        if (!current()) return;

        const tr = get(t);
        let acceptedSyncInvalidated = false;
        const invalidateAcceptedSyncRequests = () => {
            if (acceptedSyncInvalidated) return;
            acceptedSyncInvalidated = true;
            input.chartRequestGeneration += 1;
            input.comparisonRequestGeneration += 1;
            input.comparisonInFlight = null;
        };
        let assetSyncAccepted = false;
        if (assetOutcome.status === 'fulfilled') {
            const response = assetOutcome.value;
            const r = (response as any)?.results?.[0];
            if (!silent) {
                if (r) {
                    const toast = buildAssetSyncToast(r, tr('common.sync'), tr);
                    toasts[toast.variant](toast.message);
                } else {
                    toasts.error(`${tr('common.sync')} — ${tr('prices.sync.noResponse')}`);
                }
            }
            assetSyncAccepted = r?.status === 'ok' || r?.status === 'partial';
            if (assetSyncAccepted) invalidateAcceptedSyncRequests();

            // I-bis #24 (2026-04-24) — targeted post-sync refresh.
            //
            // Design rationale (post-§2a-1 retest feedback): prefer a
            // point-targeted merge over a full chart reload whenever the
            // backend returned a reliable ``changed_points`` delta. This is
            // the intended UX — when a current-price tick updates today's
            // OHLC, only that point changes and all derived signals
            // (EMA/MACD/RSI/Bollinger) recompute automatically via $derived
            // since they depend on ``chartData``.
            //
            // Full ``loadChartData()`` reload is used ONLY as a fallback
            // when the delta is either:
            //   (a) missing / above the backend cap (CHANGED_POINTS_PAYLOAD_CAP)
            //   (b) too large for an in-place merge (more than DELTA_MERGE_LIMIT)
            //   (c) tainted by side channels needing a full query:
            //       - display currency ≠ asset currency (delta is raw DB
            //         values, unsuitable for the FX-converted chart — would
            //         flash wrong numbers in the middle of the series)
            //       - events changed (events are reloaded by the query
            //         endpoint, not present in ``changed_points``)
            if (assetId === pageAssetId && r?.asset_id === assetId) {
                const changedPoints = Array.isArray(r.changed_points) ? r.changed_points : null;
                const isConvertedChart = !!(requestedDisplayCurrency && input.assetInfo?.currency && requestedDisplayCurrency !== input.assetInfo.currency);
                const eventsChanged = Number(r.events_changed ?? 0) > 0;
                const DELTA_MERGE_LIMIT = 50;

                const canMergeOnly = changedPoints && changedPoints.length > 0 && changedPoints.length <= DELTA_MERGE_LIMIT && !isConvertedChart && !eventsChanged;

                if (canMergeOnly) {
                    // In-place targeted refresh — no full reload, no flicker.
                    input.chartData = mergeChartPointsIncremental(input.chartData, changedPoints);
                } else if (changedPoints && changedPoints.length > 0) {
                    // Partial info available: merge for instant feedback,
                    // then still run a full reload to pick up FX/events.
                    if (!isConvertedChart) {
                        input.chartData = mergeChartPointsIncremental(input.chartData, changedPoints);
                    }
                    invalidateAssetPriceStore(pageAssetId);
                    input.rearmMaxPendingBeforeReload();
                    await input.loadChartData(true);
                    if (!current()) return;
                } else {
                    // No delta from backend (no changes, or above cap,
                    // or reload is needed anyway): full reload.
                    invalidateAssetPriceStore(pageAssetId);
                    input.rearmMaxPendingBeforeReload();
                    await input.loadChartData(true);
                    if (!current()) return;
                }
            }
        } else if (!silent) {
            const reason = assetOutcome.reason;
            toasts.error(get(t)('assets.sync.failedReason', {values: {error: reason instanceof Error ? reason.message : String(reason ?? get(t)('common.unknownError'))}}));
        }

        let fxSyncAccepted = false;
        const acceptedRequiredFxSlugs = new Set<string>();
        let mainConversionFxAccepted = false;
        if (fxOutcome.status === 'fulfilled' && fxOutcome.value) {
            const fxResults = Array.isArray((fxOutcome.value as any)?.results) ? (fxOutcome.value as any).results : [];
            for (const slug of requiredFxSlugs) {
                const result = fxResults.find((candidate: any) => candidate?.pair === slug);
                const toast = buildFxSyncToast(result, slug, tr);
                if (!silent) toasts[toast.variant](toast.message);
                if (result?.status === 'ok' || result?.status === 'partial') {
                    fxSyncAccepted = true;
                    acceptedRequiredFxSlugs.add(slug);
                    if (slug === mainConversionFxSlug) mainConversionFxAccepted = true;
                    invalidateAcceptedSyncRequests();
                    getFxStore(slug).invalidateAll();
                    try {
                        await ensureFxRangeLoaded(slug, requestedCacheRange.start, requestedCacheRange.end);
                    } catch (error: any) {
                        if (current() && !silent) toasts.error(get(t)('assets.sync.fxFailed', {values: {error: error?.message || get(t)('common.unknownError')}}));
                    }
                    if (!current()) return;
                }
            }
        } else if (fxOutcome.status === 'rejected' && !silent) {
            const reason = fxOutcome.reason;
            // One sync per pair at a time (81 U35): a pair already syncing is said as that, not as a failure.
            const busy = asFxSyncBusy(reason);
            if (busy) toasts.warning(fxSyncBusyText(tr, busy));
            else toasts.error(get(t)('assets.sync.fxFailed', {values: {error: reason instanceof Error ? reason.message : String(reason ?? get(t)('common.unknownError'))}}));
        }

        if (!current() || (!assetSyncAccepted && !fxSyncAccepted)) return;
        const allRequiredFxAccepted = requiredFxSlugs.length > 0 && requiredFxSlugs.every((slug) => acceptedRequiredFxSlugs.has(slug));
        if (allRequiredFxAccepted) input.comparisonAppliedFingerprint = null;
        if (mainConversionFxAccepted) invalidateAssetPriceStore(pageAssetId);
        // Reload comparison data for the synced asset, then trigger UI update.
        if (requestedPrimaryMode === 'calendar-return') {
            await input.loadChartData(mainConversionFxAccepted, requestedSignals);
            if (!current()) return;
            input.comparisonAppliedFingerprint = null;
            clearComparisonAssetsData(input.signals.filter((signal) => signal.signalType === 'asset-comparison'));
        } else {
            await input.loadChartData(mainConversionFxAccepted, requestedSignals);
            if (!current()) return;
            await input.maybeLoadComparison(false, requestedSignals, true);
            if (!current()) return;
        }
        input.overlayDataVersion++;
    }

    async function handleSyncPair(slug: string) {
        // One sync per pair at a time (81 U35): asked before the generation below is bumped, so a refused press never takes the
        // ownership of the sync that is running; the reader is told, nothing is sent.
        const busyNow = fxSyncBusyFor([slug]);
        if (busyNow) {
            toasts.warning(fxSyncBusyText(get(t), busyNow));
            return;
        }
        const pageAssetId = input.pageAssetId;
        const sessionGeneration = getClientSessionGeneration();
        const requestGeneration = (fxSyncRequestGenerations.get(slug) ?? 0) + 1;
        fxSyncRequestGenerations.set(slug, requestGeneration);
        activeFxSyncRequests.set(slug, requestGeneration);
        const requestedStart = input.syncDateStart;
        const requestedCacheStart = input.dateStart;
        const requestedEnd = input.dateEnd;
        const requestedDisplayCurrency = input.displayCurrency;
        const requestedPrimaryMode = input.primaryMode;
        const requestedSignals = input.signals;
        const requestedSignalDataFingerprint = signalDataContextFingerprint(requestedSignals);
        const current = () =>
            input.pageAlive &&
            input.pageAssetId === pageAssetId &&
            isClientSessionCurrent(sessionGeneration) &&
            requestGeneration === activeFxSyncRequests.get(slug) &&
            input.syncDateStart === requestedStart &&
            input.dateStart === requestedCacheStart &&
            input.dateEnd === requestedEnd &&
            input.displayCurrency === requestedDisplayCurrency &&
            input.primaryMode === requestedPrimaryMode &&
            signalDataContextFingerprint(input.signals) === requestedSignalDataFingerprint;
        try {
            const syncResponse = await guardedFxSync([slug], () =>
                zodiosApi.sync_rates_api_v1_fx_currencies_sync_post({
                    pairs: [slug],
                    start: requestedStart,
                    end: requestedEnd,
                }),
            );
            // N64: the rates may have changed under a converted answer, even when this one finds the page moved on.
            clearAssetPageAnswers();
            if (!current()) return;
            const tr = get(t);
            const r = (syncResponse as any)?.results?.[0];
            const toast = buildFxSyncToast(r, slug, tr);
            toasts[toast.variant](toast.message);
            if (r?.status !== 'ok' && r?.status !== 'partial') return;
            input.chartRequestGeneration += 1;
            input.comparisonRequestGeneration += 1;
            input.comparisonInFlight = null;
            // Refetch FX data into store after sync (invalidate + reload)
            getFxStore(slug).invalidateAll();
            try {
                await ensureFxRangeLoaded(slug, requestedCacheStart, requestedEnd);
            } catch (error: any) {
                if (current()) toasts.error(get(t)('assets.sync.fxFailed', {values: {error: error?.message || get(t)('common.unknownError')}}));
            }
            if (!current()) return;
            input.overlayDataVersion++;
            // Reload asset chart data to apply updated FX conversion
            invalidateAssetPriceStore(pageAssetId);
            await input.loadChartData(true, requestedSignals);
            if (!current()) return;
            if (requestedPrimaryMode === 'price') {
                await input.maybeLoadComparison(false, requestedSignals, true);
                if (!current()) return;
            } else {
                input.comparisonAppliedFingerprint = null;
                clearComparisonAssetsData(input.signals.filter((signal) => signal.signalType === 'asset-comparison'));
                input.overlayDataVersion++;
            }
        } catch (e: any) {
            const busy = asFxSyncBusy(e);
            // One sync per pair at a time (81 U35): a pair already syncing is said as that, not as a failure.
            if (current()) {
                if (busy) toasts.warning(fxSyncBusyText(get(t), busy));
                else toasts.error(get(t)('assets.sync.fxFailed', {values: {error: e?.message || get(t)('common.unknownError')}}));
            }
        } finally {
            if (requestGeneration === activeFxSyncRequests.get(slug)) {
                activeFxSyncRequests.delete(slug);
            }
        }
    }

    return {
        /** The compared assets whose sync is in flight. */
        get syncingComparisonAssetIds() {
            return syncingComparisonAssetIds;
        },
        handleSyncAsset,
        handleSyncPair,
    };
}
