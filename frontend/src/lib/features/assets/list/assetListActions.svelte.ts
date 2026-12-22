/**
 * assetListActions.svelte.ts — what the Assets list does to its assets, one at a time (a card or a row) and on the table's
 * selection: add, edit, sync, reload, merge, delete, bulk edit. It holds the state of the windows these open, which
 * `AssetListDialogs` draws from it; the list itself and its prices stay the page's, reached through `deps`.
 *
 * @module features/assets/list/assetListActions
 */

import {Pencil, RefreshCw, RotateCw, Trash2} from 'lucide-svelte';
import {zodiosApi} from '$lib/api';
import {logLocalError} from '$lib/api/apiErrorConsole';
import {selectionToolbarActions} from '$lib/components/table/selectionActions';
import type {BulkAction} from '$lib/components/table/types';
import {loadAssetEditData, type AssetEditData} from '$lib/features/assets/assetEditData';
import type {AssetRow} from '$lib/features/assets/AssetTable.svelte';
import type {BulkAsset} from '$lib/features/assets/bulk/assetBulkEdit';
import type {AssetInfo, AssetState} from '$lib/features/assets/list/assetListPrices';
import {refreshIfEnriched} from '$lib/features/assets/profile/profileEnrichers';
import {profileRealign} from '$lib/features/assets/profile/profileRealign.svelte';
import {onboardingGuide} from '$lib/features/onboarding/onboardingGuide.svelte';
import {buildTransactionsFiltersUrl} from '$lib/features/transactions/filterState';
import {getClientSessionGeneration, isClientSessionCurrent} from '$lib/stores/app/clientSession';
import {pageBusy} from '$lib/stores/app/pageBusy.svelte';
import {toasts} from '$lib/stores/app/toastStore.svelte';
import {invalidateAfterMutation} from '$lib/stores/reference/assetStore';
import {entityDetailLinkHtml} from '$lib/utils/core/entityLink';
import {escapeHtml} from '$lib/utils/core/escapeHtml';
import type {AssetCreateSyncResult} from '$lib/utils/sync/syncHelpers';
import {historyStartsNote} from '$lib/utils/sync/syncToastHelpers';
import {extractErrorMessage} from '$lib/utils/trySave';

/** What the page holds and the actions use: getters, so that each read sees the page as it is now. */
export interface AssetListActionsDeps {
    /** Every asset of the list. */
    assets: () => AssetState[];
    /** Takes deleted assets out of the list, without reading it again. */
    removeAssets: (ids: number[]) => void;
    /** The rows ticked in the three tables, in the order of the panels. */
    selectedRows: () => AssetRow[];
    clearSelection: () => void;
    /** The period a sync asks for: its first day is «min» under «All». */
    syncRange: () => {start: string; end: string};
    loadAssets: (opts?: {soft?: boolean}) => Promise<unknown>;
    fetchAllPriceData: () => Promise<unknown>;
    invalidateAssetPrices: (assetId: number) => void;
    /** «All» looks for its first day again with the next prices. */
    rearmFirstDays: () => void;
    refreshLivePrices: () => void;
    /** The translator of the current language. */
    t: () => (key: string, options?: any) => string;
}

export interface DeleteResultRow {
    label: string;
    success: boolean;
    detail?: string;
    action?: {href: string; label: string; testId?: string};
}

export function createAssetListActions(deps: AssetListActionsDeps) {
    /** Set of asset IDs currently syncing (for per-card/row rotating icon) */
    let syncingAssetIds = $state<Set<number>>(new Set());

    // Delete dialog (single)
    let deleteDialogOpen = $state(false);
    let deletingAsset: AssetRow | null = $state(null);
    let mergeModalOpen = $state(false);
    let mergingAsset: AssetRow | null = $state(null);
    let singleDeleteResults = $state<DeleteResultRow[]>([]);

    // Bulk delete confirmation dialog
    let bulkDeleteDialogOpen = $state(false);
    // Bulk edit of the selected assets (lane 65): a snapshot of the selection taken when the pencil is pressed.
    let bulkEditOpen = $state(false);
    let bulkEditAssets = $state<BulkAsset[]>([]);
    let deletingAssets = $state<AssetRow[]>([]);
    let bulkDeleteResults = $state<DeleteResultRow[]>([]);

    // Sync modal
    let syncModalOpen = $state(false);
    /** The card or row Sync waiting for the user's yes: the prices already stored in its range, and the manual ones (X-R61). */
    let syncConfirm = $state<{asset: any; stored: number; manual: number} | null>(null);
    let syncModalAssets = $state<AssetInfo[]>([]);
    /** The assets of the «Profilo» section: an asset without a price provider may have enrichers (87, A5). */
    let syncModalProfileAssets = $state<AssetInfo[]>([]);

    // Asset modal (create/edit)
    let assetModalOpen = $state(false);
    let assetTourPreview = $state(false);
    let assetModalEditMode = $state(false);
    let assetModalEditData = $state<AssetEditData | null>(null);
    let assetEditLoading = $state(false);
    let assetEditRequest = 0;

    /** The page leaves: an edit still being read opens no window. */
    function dispose() {
        assetEditRequest += 1;
    }

    // =========================================================================
    // Add and edit
    // =========================================================================

    function openAssetCreate() {
        assetEditRequest += 1;
        assetEditLoading = false;
        assetModalEditMode = false;
        assetModalEditData = null;
        assetModalOpen = true;
    }

    function handleAddAsset() {
        if (onboardingGuide.active?.flow === 'asset_page_guide') {
            onboardingGuide.dismissHost();
        }
        assetTourPreview = false;
        openAssetCreate();
        onboardingGuide.maybeStartContextual('asset_guide');
    }

    async function handleEditAsset(asset: {id: number}) {
        const request = ++assetEditRequest;
        const session = getClientSessionGeneration();
        assetEditLoading = true;
        try {
            const data = await loadAssetEditData(asset.id);
            if (request !== assetEditRequest || !isClientSessionCurrent(session)) return;
            assetModalEditMode = true;
            assetModalEditData = data;
            assetModalOpen = true;
        } catch (error: unknown) {
            if (request === assetEditRequest && isClientSessionCurrent(session)) toasts.error(extractErrorMessage(error, deps.t()('common.errorOccurred')));
        } finally {
            if (request === assetEditRequest) assetEditLoading = false;
        }
    }

    /** The toast of one asset's sync: the points fetched and changed, or the failure with its first error. */
    function reportSyncResult(asset: any, r: AssetCreateSyncResult | null | undefined, linkCreatedAsset = false) {
        const t = deps.t();
        if (r && (!r.errors || r.errors.length === 0)) {
            const fetched = r.points_fetched ?? 0;
            const changed = (r.inserted_count ?? 0) + (r.updated_count ?? 0);
            const note = historyStartsNote(r, t);
            toasts.success(
                t('assets.sync.toastOk', {
                    values: {name: linkCreatedAsset ? entityDetailLinkHtml({kind: 'asset', id: asset.id}, asset.display_name) : escapeHtml(asset.display_name), fetched, changed},
                }) + (note ? `\n${note}` : ''),
            );
        } else {
            const note = historyStartsNote(r, t);
            toasts.error(
                t('assets.sync.toastFailed', {
                    values: {name: asset.display_name},
                }) +
                    (r?.errors?.[0] ? ': ' + r.errors[0] : '') +
                    (note ? `\n${note}` : ''),
            );
        }
    }

    /** A new asset is listed at once; with a provider, its card shows the one sync AssetModal runs for it (O-20). */
    async function handleAssetCreated(assetId: number, detail?: {syncing: boolean; enrichersSaved: boolean}) {
        if (detail?.syncing) syncingAssetIds = new Set([...syncingAssetIds, assetId]);
        realignAfterSave(assetId, detail?.enrichersSaved);
        // A reload after the user's own write: it holds the page's Refresh button (Y11). The sync that follows has
        // the card's indicator, and the reload after it (`handleCreatedAssetSynced`) does not hold the button (P3).
        await pageBusy.track('assets-reload', () => deps.loadAssets({soft: true}));
    }

    /**
     * A save of the asset window that wrote enrichers (creation or edit) starts their read on the server: «Riallinea»
     * runs now, as on the asset page (87 B5, B7), with its notice; it joins that read, and the asset page hears its end.
     */
    function realignAfterSave(assetId: number, enrichersSaved: boolean | undefined) {
        if (enrichersSaved) void profileRealign.run(assetId, (key, values) => deps.t()(key, {values}), {afterSave: true});
    }

    /** The one sync of a new asset ended (AssetModal, O-20): its toast, then the price data again. */
    async function handleCreatedAssetSynced(assetId: number, result: AssetCreateSyncResult | null) {
        try {
            if (!deps.assets().some((a) => a.id === assetId)) await deps.loadAssets();
            const created = deps.assets().find((a) => a.id === assetId);
            if (created) reportSyncResult(created, result, true);
            deps.invalidateAssetPrices(assetId);
            deps.rearmFirstDays();
            await deps.fetchAllPriceData();
        } finally {
            syncingAssetIds = new Set([...syncingAssetIds].filter((id) => id !== assetId));
        }
    }

    /** The asset window saved an edit. */
    function handleAssetUpdated(detail: {assetId: number; enrichersSaved?: boolean}) {
        realignAfterSave(detail.assetId, detail.enrichersSaved);
        void pageBusy.track('assets-reload', () => deps.loadAssets({soft: true}));
    }

    function closeAssetModal() {
        assetModalOpen = false;
        assetTourPreview = false;
        if (onboardingGuide.active?.flow === 'asset_guide') {
            onboardingGuide.dismissHost({restartAtFirst: true});
        }
    }

    // =========================================================================
    // Sync and reload
    // =========================================================================

    /**
     * The card's or row's Sync (X-R61): it asks first when the range already holds stored prices, which the sync
     * replaces; the count comes from the backend (X-R29), manual ones apart. A count that cannot be read does not
     * stop the sync.
     */
    async function handleSyncAsset(asset: any) {
        let counted: {stored_count?: number; manual_count?: number} | undefined;
        try {
            const response = await zodiosApi.count_stored_prices_api_v1_assets_prices_stored_count_post([{asset_id: asset.id, date_range: deps.syncRange()}]);
            counted = (response as any)?.items?.[0];
        } catch (e) {
            logLocalError(`Stored prices not counted before the sync (asset ${asset.id})`, e, 'warn');
        }
        if ((counted?.stored_count ?? 0) > 0) {
            syncConfirm = {asset, stored: counted!.stored_count!, manual: counted!.manual_count ?? 0};
            return;
        }
        await runSyncAsset(asset);
    }

    async function confirmSyncAsset() {
        const pending = syncConfirm;
        syncConfirm = null;
        if (pending) await runSyncAsset(pending.asset);
    }

    function cancelSyncAsset() {
        syncConfirm = null;
    }

    /** The card's or row's Sync: the prices and, when the asset has some, its enrichers, together (87 B7); the card
     * spins until both have ended, and each tells how it went with its own notice. */
    async function runSyncAsset(asset: any) {
        syncingAssetIds = new Set([...syncingAssetIds, asset.id]);
        try {
            await Promise.all([runSyncAssetPrices(asset), refreshIfEnriched(asset.id, (key, values) => deps.t()(key, {values}))]);
        } finally {
            syncingAssetIds = new Set([...syncingAssetIds].filter((id) => id !== asset.id));
        }
    }

    async function runSyncAssetPrices(asset: any) {
        try {
            const response = await zodiosApi.sync_prices_bulk_api_v1_assets_prices_sync_post([
                {
                    asset_id: asset.id,
                    date_range: deps.syncRange(),
                },
            ]);
            reportSyncResult(asset, (response as any)?.results?.[0]);
            deps.invalidateAssetPrices(asset.id);
            deps.rearmFirstDays();
            await deps.fetchAllPriceData();
        } catch (e: any) {
            toasts.error(
                deps.t()('assets.sync.toastFailed', {
                    values: {name: asset.display_name},
                }) +
                    ': ' +
                    (e?.message || 'unknown'),
            );
        }
    }

    /** Open sync modal for all assets that have a provider */
    function handleSyncAllAssets() {
        syncModalAssets = deps.assets().filter((a) => !!a.provider_code);
        syncModalProfileAssets = deps.assets();
        syncModalOpen = true;
    }

    /** The sync modal wrote prices: every asset's are read again, live ones included. */
    function handleSynced() {
        for (const a of deps.assets()) deps.invalidateAssetPrices(a.id);
        deps.rearmFirstDays();
        void deps.fetchAllPriceData();
        deps.refreshLivePrices();
    }

    async function handleRefreshAsset(asset: any) {
        deps.invalidateAssetPrices(asset.id);
        deps.rearmFirstDays();
        await deps.fetchAllPriceData();
    }

    // =========================================================================
    // Delete and merge
    // =========================================================================

    /** The confirmation's row for an asset its transactions keep, with the link to them (X-R18). */
    function blockedDeleteResult(asset: {id: number; display_name: string}, count: number, label?: string): DeleteResultRow {
        return {
            label: label || asset.display_name,
            success: false,
            detail: `${deps.t()('assets.delete.resultHasTransactions')} (${count})`,
            action: {
                href: buildTransactionsFiltersUrl({asset_id: asset.id}),
                label: deps.t()('transactions.title'),
                testId: 'asset-delete-transactions-link',
            },
        };
    }

    function handleDeleteAsset(asset: any) {
        deletingAsset = asset;
        // X-R18: the list row already counts the asset's transactions (every broker), and any refuses the delete:
        // the confirmation opens already blocked, with the link, instead of asking for what cannot happen. A card
        // hands over a slimmer object, so the row is found by id. At 0 it asks, and the backend still decides.
        const txCount = deps.assets().find((row) => row.id === asset.id)?.tx_count ?? 0;
        singleDeleteResults = txCount > 0 ? [blockedDeleteResult(asset, txCount)] : [];
        deleteDialogOpen = true;
    }

    function cancelDeleteAsset() {
        deleteDialogOpen = false;
        deletingAsset = null;
        singleDeleteResults = [];
    }

    async function confirmDeleteAsset() {
        if (!deletingAsset) return;
        try {
            const response = await zodiosApi.delete_assets_bulk_api_v1_assets_delete(undefined, {
                queries: {asset_ids: [deletingAsset.id]},
            });
            const r = (response as any)?.results?.[0];
            if (r?.success) {
                // Evict from the shared cache so other pages (transactions
                // cell, dashboard) drop the deleted asset without a reload.
                invalidateAfterMutation(deletingAsset.id);
                deps.removeAssets([deletingAsset.id]);
                toasts.success(deps.t()('assets.delete.toastOk', {values: {name: deletingAsset!.display_name}}));
                deleteDialogOpen = false;
                deletingAsset = null;
            } else if (r?.error_code === 'HAS_TRANSACTIONS') {
                singleDeleteResults = [blockedDeleteResult(deletingAsset, Number(r.transaction_count ?? 0), r.display_name)];
                toasts.error(deps.t()('assets.delete.hasTransactions', {values: {name: deletingAsset!.display_name}}));
            } else {
                toasts.error(r?.message || deps.t()('assets.delete.toastFailed', {values: {name: deletingAsset!.display_name}}));
                deleteDialogOpen = false;
                deletingAsset = null;
            }
        } catch (e: any) {
            toasts.error(deps.t()('assets.delete.toastFailed', {values: {name: deletingAsset!.display_name}}));
            deleteDialogOpen = false;
            deletingAsset = null;
        }
    }

    function handleMergeAsset(asset: any) {
        mergingAsset = asset;
        mergeModalOpen = true;
    }

    /** The merge window merged the asset into another one. */
    async function handleMerged() {
        if (mergingAsset) invalidateAfterMutation(mergingAsset.id);
        await pageBusy.track('assets-reload', () => deps.loadAssets({soft: true}));
    }

    function closeMergeModal() {
        mergeModalOpen = false;
        mergingAsset = null;
    }

    // =========================================================================
    // Bulk Actions (table selection)
    // =========================================================================

    function handleBulkSyncAssets(rows: AssetRow[] = deps.selectedRows()) {
        syncModalAssets = rows.filter((r) => !!r.provider_code);
        syncModalProfileAssets = rows;
        syncModalOpen = true;
    }

    /** «Reload» on the selected assets only (Q-SEL-10): their cached prices go, the others are kept, as a row's own Reload does. */
    async function handleBulkRefreshAssets(rows: AssetRow[] = deps.selectedRows()) {
        for (const row of rows) deps.invalidateAssetPrices(row.id);
        deps.rearmFirstDays();
        await pageBusy.track('assets-bulk-refresh', () => deps.fetchAllPriceData());
        deps.clearSelection();
    }

    /**
     * 77 SEL-B: the page's fixed panel (Q-SEL-7: the selection spans the three tables, so it stays a page panel, with no
     * bar at their top), through the rule of every table: each action with the number of assets it acts on. «Sync» takes
     * the assets with a provider only, and is not there when none has one (Q-SEL-17).
     */
    let selectionActions = $derived<BulkAction<AssetRow>[]>([
        {id: 'edit', icon: Pencil, label: () => deps.t()('assets.bulkEdit.action', {values: {count: deps.selectedRows().length}}), shortLabel: () => deps.t()('common.edit'), primary: true, onClick: () => handleBulkEditAssets()},
        {id: 'sync', icon: RotateCw, label: () => deps.t()('common.sync'), appliesTo: (row) => !!row.provider_code, onClick: (rows) => handleBulkSyncAssets(rows)},
        {id: 'refresh', icon: RefreshCw, label: () => deps.t()('common.refresh'), onClick: (rows) => handleBulkRefreshAssets(rows)},
        {id: 'delete', icon: Trash2, label: () => deps.t()('common.delete'), variant: 'danger', onClick: () => handleBulkDeleteAssets()},
    ]);
    let toolbarActions = $derived(selectionToolbarActions(selectionActions, deps.selectedRows()));

    /** The selected assets, in the order of the selection, as the list holds them now. */
    function selectedBulkAssets() {
        const byId = new Map(deps.assets().map((a) => [a.id, a]));
        return deps
            .selectedRows()
            .map((row) => byId.get(row.id))
            .filter((a): a is AssetState => a !== undefined)
            .map((a) => ({id: a.id, display_name: a.display_name, asset_type: a.asset_type, active: a.active, is_benchmark: a.is_benchmark, quote_base_quantity: a.quote_base_quantity, icon_url: a.icon_url, user_url: a.user_url}));
    }

    /** The pencil: the selected assets, in the order of the selection, as the list holds them now. */
    function handleBulkEditAssets() {
        bulkEditAssets = selectedBulkAssets();
        bulkEditOpen = true;
    }

    /**
     * The bulk edit saved (all or nothing): drop the cached rows and reload the list. The modal stays open on its summary
     * and the rows stay selected, so the same assets can be edited again: the modal gets the reloaded values.
     */
    async function handleBulkEditSaved(saved: {ids: number[]}) {
        invalidateAfterMutation(saved.ids);
        await pageBusy.track('assets-reload', () => deps.loadAssets({soft: true}));
        if (bulkEditOpen) bulkEditAssets = selectedBulkAssets();
    }

    function closeBulkEdit() {
        bulkEditOpen = false;
    }

    function handleBulkDeleteAssets() {
        deletingAssets = [...deps.selectedRows()];
        bulkDeleteDialogOpen = true;
    }

    async function confirmBulkDeleteAssets() {
        const ids = deletingAssets.map((r) => r.id);
        if (ids.length === 0) return;
        try {
            const response = await zodiosApi.delete_assets_bulk_api_v1_assets_delete(undefined, {
                queries: {asset_ids: ids},
            });
            const res = response as any;
            const succeeded = res.results?.filter((r: any) => r.success).map((r: any) => r.asset_id) ?? [];
            // Evict each successfully-deleted asset from the shared cache.
            if (succeeded.length > 0) invalidateAfterMutation(succeeded);
            deps.removeAssets(succeeded);

            // Populate results for the ConfirmModal
            bulkDeleteResults = (res.results ?? []).map((r: any) => {
                const blocked = r.error_code === 'HAS_TRANSACTIONS';
                return {
                    label: r.display_name || `Asset #${r.asset_id}`,
                    success: r.success,
                    detail: r.success ? deps.t()('assets.delete.resultDeleted') : blocked ? `${deps.t()('assets.delete.resultHasTransactions')} (${Number(r.transaction_count ?? 0)})` : r.message || 'Error',
                    action: blocked
                        ? {
                              href: buildTransactionsFiltersUrl({asset_id: r.asset_id}),
                              label: deps.t()('transactions.title'),
                              testId: `asset-bulk-delete-transactions-${r.asset_id}`,
                          }
                        : undefined,
                };
            });
        } catch (e: any) {
            toasts.error(deps.t()('assets.delete.bulkFailed', {values: {error: e?.message || deps.t()('common.unknownError')}}));
            bulkDeleteDialogOpen = false;
            deletingAssets = [];
            deps.clearSelection();
        }
    }

    function closeBulkDeleteDialog() {
        // Show summary toast on close
        const successes = bulkDeleteResults.filter((r) => r.success).length;
        const failures = bulkDeleteResults.filter((r) => !r.success).length;
        if (successes > 0) {
            toasts.success(deps.t()('assets.delete.bulkOk', {values: {n: successes}}));
        }
        if (failures > 0) {
            toasts.warning(deps.t()('assets.delete.bulkPartial', {values: {failed: failures}}));
        }
        bulkDeleteDialogOpen = false;
        bulkDeleteResults = [];
        deletingAssets = [];
        deps.clearSelection();
    }

    return {
        dispose,

        /** The assets whose own sync is running. */
        get syncingAssetIds() {
            return syncingAssetIds;
        },
        /** Whether an asset's data is being read before its edit window opens. */
        get assetEditLoading() {
            return assetEditLoading;
        },
        /** The selection panel's actions, each with the number of assets it acts on. */
        get toolbarActions() {
            return toolbarActions;
        },

        // The windows, as `AssetListDialogs` draws them.
        get deleteDialogOpen() {
            return deleteDialogOpen;
        },
        get deletingAsset() {
            return deletingAsset;
        },
        get singleDeleteResults() {
            return singleDeleteResults;
        },
        get bulkDeleteDialogOpen() {
            return bulkDeleteDialogOpen;
        },
        get deletingAssets() {
            return deletingAssets;
        },
        get bulkDeleteResults() {
            return bulkDeleteResults;
        },
        get bulkEditOpen() {
            return bulkEditOpen;
        },
        get bulkEditAssets() {
            return bulkEditAssets;
        },
        get syncConfirm() {
            return syncConfirm;
        },
        get syncModalOpen() {
            return syncModalOpen;
        },
        set syncModalOpen(open: boolean) {
            syncModalOpen = open;
        },
        get syncModalAssets() {
            return syncModalAssets;
        },
        get syncModalProfileAssets() {
            return syncModalProfileAssets;
        },
        get assetModalOpen() {
            return assetModalOpen;
        },
        set assetModalOpen(open: boolean) {
            assetModalOpen = open;
        },
        get assetTourPreview() {
            return assetTourPreview;
        },
        get assetModalEditMode() {
            return assetModalEditMode;
        },
        get assetModalEditData() {
            return assetModalEditData;
        },
        get mergeModalOpen() {
            return mergeModalOpen;
        },
        set mergeModalOpen(open: boolean) {
            mergeModalOpen = open;
        },
        get mergingAsset() {
            return mergingAsset;
        },

        handleAddAsset,
        handleEditAsset,
        handleAssetCreated,
        handleCreatedAssetSynced,
        handleAssetUpdated,
        closeAssetModal,
        handleSyncAsset,
        confirmSyncAsset,
        cancelSyncAsset,
        handleSyncAllAssets,
        handleSynced,
        handleRefreshAsset,
        handleDeleteAsset,
        cancelDeleteAsset,
        confirmDeleteAsset,
        handleMergeAsset,
        handleMerged,
        closeMergeModal,
        handleBulkEditSaved,
        closeBulkEdit,
        confirmBulkDeleteAssets,
        closeBulkDeleteDialog,
    };
}
