/**
 * The asset opened for inspection from the import wizard («assets» and «review» steps): its form data, the request that
 * loads it, and what a saved change refreshes. A newer request, a reset or the wizard closing drops an older answer.
 *
 * Call during component initialisation: it drops the request in flight when the wizard is destroyed.
 */
import {onDestroy} from 'svelte';
import {loadAssetEditData, type AssetEditData} from '$lib/features/assets/assetEditData';
import {refreshAllAssets} from '$lib/stores/reference/assetStore';
import {getClientSessionGeneration, isClientSessionCurrent} from '$lib/stores/app/clientSession';
import {toasts} from '$lib/stores/app/toastStore.svelte';
import {extractErrorMessage} from '$lib/utils/trySave';

export interface AssetInspectorDeps {
    t: (key: string) => string;
    open: () => boolean;
    /** The wizard's data epoch: a refresh started before a reset is dropped. */
    wizardDataEpoch: () => number;
    refreshCandidates: () => Promise<boolean>;
    /** After a saved change: the review recomputes its duplicate report when it is stale. */
    recheckReview: () => Promise<void>;
}

export function createAssetInspector(deps: AssetInspectorDeps) {
    /**
     * Asset opened for inspection from the resolution step. Picking the right instrument
     * from a list of names is guesswork when two of them read alike — the currency, the
     * identifiers and the provider decide it, and they are only visible in the asset form.
     */
    let inspectAssetData = $state<AssetEditData | null>(null);
    let inspectAssetLoading = $state(false);
    let inspectRequestEpoch = 0;
    onDestroy(() => (inspectRequestEpoch += 1));

    async function openAssetInspector(assetId: number) {
        if (inspectAssetLoading) return;
        const request = ++inspectRequestEpoch;
        const session = getClientSessionGeneration();
        const current = () => deps.open() && request === inspectRequestEpoch && isClientSessionCurrent(session);
        inspectAssetLoading = true;
        try {
            const data = await loadAssetEditData(assetId);
            if (current()) inspectAssetData = data;
        } catch (error: unknown) {
            if (current()) toasts.error(extractErrorMessage(error, deps.t('common.errorOccurred')));
        } finally {
            if (request === inspectRequestEpoch) inspectAssetLoading = false;
        }
    }

    async function refreshAssetCatalog(): Promise<void> {
        const context = deps.wizardDataEpoch();
        const session = getClientSessionGeneration();
        const current = () => deps.open() && context === deps.wizardDataEpoch() && isClientSessionCurrent(session);
        try {
            await refreshAllAssets();
            if (!current() || !(await deps.refreshCandidates())) return;
            await deps.recheckReview();
        } catch (error: unknown) {
            if (current()) toasts.error(extractErrorMessage(error, deps.t('common.errorOccurred')));
        }
    }

    async function handleInspectedAssetUpdated() {
        const request = ++inspectRequestEpoch;
        inspectAssetData = null;
        inspectAssetLoading = true;
        try {
            await refreshAssetCatalog();
        } finally {
            if (request === inspectRequestEpoch) inspectAssetLoading = false;
        }
    }

    function reset() {
        inspectRequestEpoch += 1;
        inspectAssetData = null;
        inspectAssetLoading = false;
    }

    return {
        get data() {
            return inspectAssetData;
        },
        get loading() {
            return inspectAssetLoading;
        },
        openAssetInspector,
        refreshAssetCatalog,
        handleInspectedAssetUpdated,
        close: () => {
            inspectAssetData = null;
        },
        reset,
    };
}
