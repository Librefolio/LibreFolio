<!--
  PageSyncModal — Combined sync modal for asset detail page.
  Fires asset price sync + FX rate sync in parallel via SyncModalBase sections.
-->
<script lang="ts">
    import SyncModalBase from '$lib/components/ui/modals/SyncModalBase.svelte';
    import SyncResultRow from '$lib/components/ui/modals/SyncResultRow.svelte';
    import SyncFxProviderChain from '$lib/components/ui/modals/SyncFxProviderChain.svelte';
    import SyncPairIdentity from '$lib/components/ui/modals/SyncPairIdentity.svelte';
    import SyncProviderBadge from '$lib/components/ui/modals/SyncProviderBadge.svelte';
    import {_ as t} from '$lib/i18n';
    import type {SyncRequestOptions, SyncResult, SyncSection} from '$lib/utils/sync/syncHelpers';
    import {loadStoredPriceCounts, type StoredPriceCount} from '$lib/utils/sync/storedPriceCounts';
    import {fxSyncBusyReason, requestAssetSync, requestFxSync, storedPriceWarning} from '$lib/utils/sync/syncRequests';
    import {ensureAssetProvidersCached, getAssetProviderIconUrl} from '$lib/utils/providerHelpers';
    import {getCurrencyGraph} from '$lib/stores/currencyGraphStore';

    import {getAssetTypeIconUrl} from '$lib/utils/assetTypes';

    interface AssetSyncItem {
        id: number;
        display_name: string;
        icon_url?: string | null;
        asset_type?: string | null;
        provider_code?: string | null;
    }

    interface PageSyncCompletion {
        accepted: boolean;
    }

    interface Props {
        open: boolean;
        dateStart: string;
        dateEnd: string;
        /** Assets to sync (main + comparison with provider) */
        assets: AssetSyncItem[];
        /** FX pair slugs to sync (only configured ones) */
        fxPairs: string[];
        /** The pairs whose shown rates already hold a stored row in the range: the dialog warns (C-66). The assets are counted by the server when it opens. */
        fxPairsWithDataInRange?: string[];
        /** Called after all syncs complete */
        onsynced: (detail: PageSyncCompletion) => void;
        onclose: () => void;
    }

    let {open = $bindable(), dateStart, dateEnd, assets, fxPairs, fxPairsWithDataInRange = [], onsynced, onclose}: Props = $props();

    let syncModalBase: SyncModalBase | undefined = $state(undefined);
    let acceptedInCurrentRun = false;
    let openGeneration = 0;
    let wasOpen = false;

    // Build asset lookup for rendering
    let assetMap = $derived(new Map(assets.map((a) => [a.id.toString(), a])));

    // Ensure provider icons are cached
    $effect(() => {
        if (open !== wasOpen) {
            openGeneration += 1;
            acceptedInCurrentRun = false;
            wasOpen = open;
        }
        if (open) {
            ensureAssetProvidersCached();
            getCurrencyGraph();
        }
    });

    function recordAccepted(results: SyncResult[], generation: number): SyncResult[] {
        if (open && generation === openGeneration && results.some((result) => result.status === 'ok' || result.status === 'partial')) {
            acceptedInCurrentRun = true;
        }
        return results;
    }

    function handleSynced() {
        const accepted = acceptedInCurrentRun;
        acceptedInCurrentRun = false;
        onsynced({accepted});
    }

    // =========================================================================
    // Sync functions: the generation is read before the request, so an answer to a closed run is not accepted
    // =========================================================================

    async function doAssetSync(targetIds: string[], options: SyncRequestOptions): Promise<SyncResult[]> {
        const generation = openGeneration;
        return recordAccepted(await requestAssetSync(targetIds, {start: dateStart, end: dateEnd}, options), generation);
    }

    async function doFxSync(targetIds: string[], options: SyncRequestOptions): Promise<SyncResult[]> {
        const generation = openGeneration;
        return recordAccepted(await requestFxSync(targetIds, {start: dateStart, end: dateEnd}, options), generation);
    }

    // =========================================================================
    // Sections
    // =========================================================================

    let assetTargetIds = $derived(assets.filter((a) => !!a.provider_code).map((a) => a.id.toString()));

    // The prices stored in the range the sync would replace, counted by the server (X-R29) when the dialog opens
    let stored = $state<ReadonlyMap<number, StoredPriceCount>>(new Map());
    let countGeneration = 0;
    $effect(() => {
        const ids = assetTargetIds.map(Number);
        const range = {start: dateStart, end: dateEnd};
        const mine = ++countGeneration;
        if (!open || ids.length === 0) {
            stored = new Map();
            return;
        }
        loadStoredPriceCounts(ids, range)
            .then((counts) => {
                if (mine === countGeneration) stored = counts;
            })
            .catch((error) => {
                console.error('Stored prices not counted before the sync', error);
                if (mine === countGeneration) stored = new Map();
            });
    });

    /** A pair of this sync is syncing already (81 U35): Start is off, with the reason. */
    let busyReason = $derived(fxSyncBusyReason(fxPairs, $t));

    let sections: SyncSection[] = $derived([
        {
            id: 'assets',
            title: `📊 ${$t('assets.sync.assetsCount') ?? 'Assets'}`,
            doSyncFn: doAssetSync,
            targetIds: assetTargetIds,
            resultRow: assetResultRow,
            countLabel: $t('assets.sync.assetsCount') ?? 'assets',
            ...storedPriceWarning(stored),
        },
        {
            id: 'fx',
            title: `💱 ${$t('fx.sync.pairsCount') ?? 'FX Pairs'}`,
            doSyncFn: doFxSync,
            targetIds: fxPairs,
            resultRow: fxResultRow,
            countLabel: $t('fx.sync.pairsCount') ?? 'pairs',
            existingIds: fxPairsWithDataInRange,
        },
    ]);
</script>

<SyncModalBase
    bind:open
    bind:this={syncModalBase}
    {dateEnd}
    {dateStart}
    description={$t('assetDetail.pageSyncDescription') ?? 'Synchronize asset prices and FX rates for this page.'}
    {onclose}
    onsynced={handleSynced}
    {sections}
    startBlockedReason={busyReason}
    testId="page-sync-modal"
    title={$t('common.sync') ?? 'Sync'}
></SyncModalBase>

<!-- Asset result row snippet -->
{#snippet assetResultRow(pr: SyncResult, syncing: boolean)}
    <SyncResultRow onRetry={(id) => syncModalBase?.handleRetrySingle(id)} result={pr} {syncing} identity={assetIdentity} provider={assetProvider} />
{/snippet}

{#snippet assetIdentity(pr: SyncResult)}
    {@const asset = assetMap.get(pr.id)}
    {#if asset?.icon_url}
        <img src={asset.icon_url} alt="" class="w-4 h-4 rounded-sm object-contain shrink-0" />
    {:else if asset?.asset_type}
        <img src={getAssetTypeIconUrl(asset.asset_type)} alt="" class="w-4 h-4 object-contain shrink-0" />
    {/if}
    <span class="truncate" title={asset?.display_name ?? pr.id}>{asset?.display_name ?? `Asset #${pr.id}`}</span>
{/snippet}

{#snippet assetProvider(code: string)}
    <SyncProviderBadge {code} iconUrl={getAssetProviderIconUrl(code)} />
{/snippet}

<!-- FX result row snippet -->
{#snippet fxResultRow(pr: SyncResult, syncing: boolean)}
    <SyncResultRow countIcon={null} identityWidth="max-w-none" onRetry={(id) => syncModalBase?.handleRetrySingle(id)} result={pr} {syncing} identity={fxIdentity} provider={fxProvider} />
{/snippet}

{#snippet fxIdentity(pr: SyncResult)}
    <SyncPairIdentity pair={pr.id} />
{/snippet}

{#snippet fxProvider(code: string)}
    <SyncFxProviderChain providerUsed={code} />
{/snippet}
