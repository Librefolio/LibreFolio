<!--
  FxSyncModal — Thin wrapper around SyncModalBase for FX pair sync.
  Builds a single SyncSection with FX-specific doSyncFn and resultRow snippet.
-->
<script lang="ts">
    import SyncModalBase from '$lib/components/ui/modals/SyncModalBase.svelte';
    import SyncResultRow from '$lib/components/ui/modals/SyncResultRow.svelte';
    import SyncFxProviderChain from '$lib/components/ui/modals/SyncFxProviderChain.svelte';
    import SyncPairIdentity from '$lib/components/ui/modals/SyncPairIdentity.svelte';
    import {_ as t} from '$lib/i18n';
    import {get} from 'svelte/store';
    import type {SyncRequestOptions, SyncResult, SyncSection} from '$lib/utils/sync/syncHelpers';
    import {fxSyncBusyReason, requestFxSync} from '$lib/utils/sync/syncRequests';
    import {formatSyncDetail} from '$lib/utils/providerHelpers';
    import {getCurrencyGraph} from '$lib/stores/currencyGraphStore';

    interface Props {
        open: boolean;
        dateStart: string;
        dateEnd: string;
        pairs: string[];
        /** The pairs whose shown rates already hold a stored row in the range: the dialog warns (C-66). */
        withDataInRange?: string[];
        onsynced: () => void;
        onclose: () => void;
        /** z-index for stacking above other modals */
        zIndex?: number;
    }

    let {open = $bindable(), dateStart, dateEnd, pairs, withDataInRange = [], onsynced, onclose, zIndex = 50}: Props = $props();

    let syncModalBase: SyncModalBase | undefined = $state(undefined);

    /** A pair of this sync is syncing already (81 U35): Start is off, with the reason. */
    let busyReason = $derived(fxSyncBusyReason(pairs, $t));

    // Ensure FX provider icons are cached when modal opens
    $effect(() => {
        if (open) getCurrencyGraph();
    });

    function doSyncFn(targetIds: string[], options: SyncRequestOptions): Promise<SyncResult[]> {
        return requestFxSync(targetIds, {start: dateStart, end: dateEnd}, options);
    }

    let sections: SyncSection[] = $derived([
        {
            id: 'fx',
            title: `💱 ${$t('fx.sync.pairsCount') ?? 'FX Pairs'}`,
            doSyncFn,
            targetIds: pairs,
            resultRow: fxResultRow,
            countLabel: $t('fx.sync.pairsCount') ?? 'pairs',
            existingIds: withDataInRange,
        },
    ]);
</script>

<SyncModalBase
    bind:open
    bind:this={syncModalBase}
    {dateEnd}
    {dateStart}
    description={$t('fx.sync.description') ?? 'Synchronize exchange rates from configured providers for the selected date range.'}
    {onclose}
    {onsynced}
    {sections}
    {zIndex}
    startBlockedReason={busyReason}
    testId="fx-sync-modal"
    title={$t('common.syncFxRates') ?? 'Sync FX Rates'}
></SyncModalBase>

{#snippet fxResultRow(pr: SyncResult, syncing: boolean)}
    {@const tooltipMsg = `${pr.points_fetched ?? 0}↓ ${pr.points_changed ?? 0}Δ` + formatSyncDetail(pr, get(t))}
    <SyncResultRow countIcon={null} identityWidth="max-w-none" onRetry={(id) => syncModalBase?.handleRetrySingle(id)} result={pr} statusTooltip={tooltipMsg} {syncing} {identity} {provider} />
{/snippet}

{#snippet identity(pr: SyncResult)}
    <SyncPairIdentity pair={pr.id} />
{/snippet}

{#snippet provider(code: string)}
    <SyncFxProviderChain providerUsed={code} />
{/snippet}
