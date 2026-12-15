/**
 * fxDetailSync.svelte.ts — the syncs the FX pair page starts from its own controls: the rates of one pair (a signal's
 * pair or the page's own) and the prices of one compared asset.
 *
 * The page draws and owns its data; this module asks the server, says what happened in a toast, and tells the page what to
 * load again. The functions are used by their bare names (`const {handleSyncPair, handleSyncAsset} = sync`).
 *
 * @module features/fx/detail/fxDetailSync
 */

import {get} from 'svelte/store';
import {zodiosApi} from '$lib/api';
import {_ as t} from '$lib/i18n';
import type {SignalConfig} from '$lib/features/signals';
import {asFxSyncBusy, fxSyncBusyFor, fxSyncBusyText, guardedFxSync} from '$lib/features/fx/fxSyncGuard.svelte';
import {ensureFxRangeLoaded, getFxStore} from '$lib/features/fx/fxStoreRegistry';
import {getClientSessionGeneration, isClientSessionCurrent} from '$lib/stores/app/clientSession';
import {toasts} from '$lib/stores/app/toastStore.svelte';
import {comparisonSeriesAnswers} from '$lib/stores/signalResultCache';
import {formatProviderText, formatSyncDetail} from '$lib/utils/providerHelpers';
import {buildAssetSyncToast, buildFxSyncToast} from '$lib/utils/sync/syncToastHelpers';

/** What the page holds and the syncs read: getters, so that each read sees the page as it is now. */
export interface FxDetailSyncDeps {
    pair: () => {canonicalSlug: string; urlBase: string; urlQuote: string};
    signals: () => SignalConfig[];
    /** The period on screen; `syncStart`: where a sync starts (with «All», the oldest day). */
    period: () => {start: string; end: string; syncStart: string};
    mounted: () => boolean;
    /** The page's comparison loads: the fingerprint of a list of signals, and the load itself. */
    comparisonLoadFingerprint: (configs: SignalConfig[]) => string;
    maybeLoadComparison: (configs: SignalConfig[], force: boolean) => Promise<void>;
    /** The page asks everything again (its own pair was synced). */
    refresh: () => Promise<void>;
    /** The overlays are drawn again from what the stores now hold. */
    refreshOverlays: () => void;
}

export function createFxDetailSync(deps: FxDetailSyncDeps) {
    const assetSyncRequestGenerations = new Map<number, number>();
    const activeAssetSyncRequests = new Map<number, number>();
    let syncingComparisonAssetIds = $state<Set<number>>(new Set());

    async function handleSyncPair(slug: string) {
        // One sync per pair at a time (81 U35): asked before the sync starts, so a refused press leaves the running sync's alone.
        const busyNow = fxSyncBusyFor([slug]);
        if (busyNow) {
            toasts.warning(fxSyncBusyText(get(t), busyNow));
            return;
        }
        try {
            const {start, end, syncStart} = deps.period();
            const response = await guardedFxSync([slug], () =>
                zodiosApi.sync_rates_api_v1_fx_currencies_sync_post({
                    pairs: [slug],
                    start: syncStart,
                    end,
                }),
            );
            const r = (response as any)?.results?.[0];
            if (r) {
                const tr = get(t);
                const toast = buildFxSyncToast(r, slug, tr, formatProviderText, formatSyncDetail);
                toasts[toast.variant](toast.message);
            }
            // Invalidate store + refresh if it's our pair, also reload overlay data
            getFxStore(slug).invalidateRange(start, end);
            if (slug === deps.pair().canonicalSlug) {
                await deps.refresh();
            } else {
                // Overlay pair: re-fetch data from DB so the chart updates
                await ensureFxRangeLoaded(slug, start, end);
                deps.refreshOverlays();
            }
        } catch (e: any) {
            const busy = asFxSyncBusy(e);
            const tr = get(t);
            // One sync per pair at a time (81 U35): say it and make the reader wait; nothing failed.
            if (busy) toasts.warning(fxSyncBusyText(tr, busy));
            else toasts.error(tr('fxDetail.syncFailed', {values: {error: e?.message || tr('common.unknownError')}}));
        }
    }

    async function handleSyncAsset(assetId: number) {
        if (activeAssetSyncRequests.has(assetId)) return;
        const requestGeneration = (assetSyncRequestGenerations.get(assetId) ?? 0) + 1;
        assetSyncRequestGenerations.set(assetId, requestGeneration);
        activeAssetSyncRequests.set(assetId, requestGeneration);
        syncingComparisonAssetIds = new Set(activeAssetSyncRequests.keys());
        try {
            await runSyncAsset(assetId, requestGeneration);
        } finally {
            if (activeAssetSyncRequests.get(assetId) === requestGeneration) {
                activeAssetSyncRequests.delete(assetId);
            }
            syncingComparisonAssetIds = new Set(activeAssetSyncRequests.keys());
        }
    }

    async function runSyncAsset(assetId: number, requestGeneration: number) {
        const {canonicalSlug: slug, urlBase: base, urlQuote: quote} = deps.pair();
        const sessionGeneration = getClientSessionGeneration();
        const requestedStart = deps.period().syncStart;
        const requestedEnd = deps.period().end;
        const requestedSignals = deps.signals();
        const requestedFingerprint = deps.comparisonLoadFingerprint(requestedSignals);
        const current = () =>
            deps.mounted() &&
            isClientSessionCurrent(sessionGeneration) &&
            deps.pair().canonicalSlug === slug &&
            deps.pair().urlBase === base &&
            deps.pair().urlQuote === quote &&
            activeAssetSyncRequests.get(assetId) === requestGeneration &&
            deps.period().syncStart === requestedStart &&
            deps.period().end === requestedEnd &&
            deps.comparisonLoadFingerprint(deps.signals()) === requestedFingerprint;
        try {
            const response = await zodiosApi.sync_prices_bulk_api_v1_assets_prices_sync_post([
                {
                    asset_id: assetId,
                    date_range: {start: requestedStart, end: requestedEnd},
                },
            ]);
            // N64b: the synced asset's prices may have changed under every kept comparison series, even when this answer finds
            // the page moved on: each is asked again.
            comparisonSeriesAnswers.clear();
            if (!current()) return;
            const r = (response as any)?.results?.[0];
            const tr = get(t);
            if (r) {
                const toast = buildAssetSyncToast(r, tr('common.sync'), tr);
                toasts[toast.variant](toast.message);
            } else {
                toasts.error(`${tr('common.sync')} — ${tr('prices.sync.noResponse')}`);
            }
            if (r?.status !== 'ok' && r?.status !== 'partial') return;
            await deps.maybeLoadComparison(requestedSignals, true);
        } catch (e: any) {
            const tr = get(t);
            if (current()) toasts.error(tr('fxDetail.syncFailed', {values: {error: e?.message || tr('common.unknownError')}}));
        }
    }

    return {
        /** The ids of the compared assets whose sync is running. */
        get syncingAssetIds() {
            return syncingComparisonAssetIds;
        },
        handleSyncPair,
        handleSyncAsset,
    };
}
