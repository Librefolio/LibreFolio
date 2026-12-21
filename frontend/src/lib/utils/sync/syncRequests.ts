/**
 * The requests of the sync dialogs, and how their answers become result rows: one implementation for the prices of the
 * assets and one for the FX rates, shared by AssetSyncModal, FxSyncModal and PageSyncModal.
 *
 * @module utils/sync/syncRequests
 */
import {get} from 'svelte/store';
import {zodiosApi} from '$lib/api';
import {_ as t} from '$lib/i18n';
import {asFxSyncBusy, FxSyncBusyError, fxPairsSyncing, fxSyncBusyText, guardedFxSync} from '$lib/features/fx/fxSyncGuard.svelte';
import type {StoredPriceCount} from '$lib/utils/sync/storedPriceCounts';
import type {SyncRequestOptions, SyncResult} from '$lib/utils/sync/syncHelpers';
import type {SyncRange} from '$lib/utils/sync/syncRange';

/** `POST /assets/prices/sync` for the assets of `targetIds` over `range`: one result row per asset in the answer. */
export async function requestAssetSync(targetIds: string[], {start, end}: SyncRange, options: SyncRequestOptions): Promise<SyncResult[]> {
    const items = targetIds.map((id) => ({
        asset_id: parseInt(id),
        date_range: {start, end},
    }));
    const response = await zodiosApi.sync_prices_bulk_api_v1_assets_prices_sync_post(items, {timeout: options.timeoutMs});
    const r = response as any;
    return (r.results ?? []).map(
        (ar: any) =>
            ({
                id: ar.asset_id.toString(),
                status: ar.status,
                points_fetched: ar.points_fetched ?? 0,
                points_changed: ar.points_changed ?? 0,
                provider_used: ar.provider_used,
                message: ar.message,
                errors: ar.errors ?? [],
                elapsed_ms: ar.elapsed_ms,
                inserted_count: ar.inserted_count,
                updated_count: ar.updated_count,
                events_fetched: ar.events_fetched,
                events_changed: ar.events_changed,
                history_starts: ar.history_starts,
            }) satisfies SyncResult,
    );
}

/**
 * `POST /fx/currencies/sync` for the pairs of `targetIds` over `range`: one result row per pair in the answer. One sync
 * per pair at a time (81 U35): a busy pair ends the request here, said in the reader's language.
 */
export async function requestFxSync(targetIds: string[], {start, end}: SyncRange, options: SyncRequestOptions): Promise<SyncResult[]> {
    let response;
    try {
        response = await guardedFxSync(targetIds, () => zodiosApi.sync_rates_api_v1_fx_currencies_sync_post({pairs: targetIds, start, end}, {timeout: options.timeoutMs}));
    } catch (error) {
        const busy = asFxSyncBusy(error);
        throw busy ? new Error(fxSyncBusyText(get(t), busy)) : error;
    }
    const r = response as any;
    return (r.results ?? []).map(
        (pr: any) =>
            ({
                id: pr.pair,
                status: pr.status,
                points_fetched: pr.points_fetched ?? 0,
                points_changed: pr.points_changed ?? 0,
                provider_used: pr.provider_used,
                message: pr.message,
                errors: pr.errors ?? [],
                elapsed_ms: pr.elapsed_ms,
                detail: pr.detail,
            }) satisfies SyncResult,
    );
}

/**
 * Why a sync of `pairs` cannot start: one of them is syncing already (81 U35). `null` when none is. Call it from a
 * `$derived`, so it follows the pairs being synced.
 */
export function fxSyncBusyReason(pairs: string[], translate: Parameters<typeof fxSyncBusyText>[0]): string | null {
    const busy = fxPairsSyncing(pairs);
    return busy.length > 0 ? fxSyncBusyText(translate, new FxSyncBusyError(busy, null)) : null;
}

/** What an asset section warns about before Start: the ids that hold stored prices, and how many were entered by hand. */
export function storedPriceWarning(counts: ReadonlyMap<number, StoredPriceCount>): {existingIds: string[]; manualCount: number} {
    return {
        existingIds: [...counts].filter(([, count]) => count.stored > 0).map(([id]) => String(id)),
        manualCount: [...counts.values()].reduce((sum, count) => sum + count.manual, 0),
    };
}
