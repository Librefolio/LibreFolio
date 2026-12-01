<script lang="ts">
    import {onDestroy} from 'svelte';
    import {goto} from '$app/navigation';

    import FxPairAddModal from '$lib/features/fx/FxPairAddModal.svelte';
    import {DataQualityBanner} from '$lib/components/ui/feedback';
    import PageSyncModal from '$lib/components/ui/modals/PageSyncModal.svelte';
    import {_ as t} from '$lib/i18n';
    import {assetStoreVersion, getAssetInfo} from '$lib/stores/reference/assetStore';
    import {fxRoutesVersion, getConfiguredPairSlugs} from '$lib/stores/reference/fxRoutesStore';
    import type {RiskPanelController} from '$lib/features/risk/riskPanelController.svelte';
    import {addPairSides, buildSyncTargets, labQualityAction} from '$lib/features/risk/syncTargets';

    import {RotateCw} from 'lucide-svelte';
    import RiskPeriodLine from './RiskPeriodLine.svelte';
    import RiskFreeRateField from '../RiskFreeRateField.svelte';
    import DocsLink from '$lib/components/ui/DocsLink.svelte';

    /**
     * Everything above the answer: what it is, how stale it is, how to refresh it.
     *
     * Extracted rather than copied. The scope picker changed, the four levels are
     * new, but "these prices are three days old and here is the button that fixes
     * it" is the same sentence on every risk surface — and two copies of one
     * sentence is how two pages begin to disagree about it.
     */
    interface Props {
        controller: RiskPanelController;
        title?: string;
        subtitle?: string;
        internalSubset?: boolean;
        /** Asset ids whose prices this answer rests on. */
        assetIds?: number[];
        dateStart: string;
        dateEnd: string;
        targetCurrency: string;
        showActions?: boolean;
        /** The user page the docs icon on the header's right edge opens (RN-13, B1): the risk tab of Dashboard and Broker unless told otherwise. */
        docsPath?: string;
        /** One asset (the Asset Detail): the docs icon opens the asset page and names the asset's questions (RN-17 c). */
        oneAsset?: boolean;
        /** The page has no benchmark row for the risk-free rate (the single asset): the field sits under the period line, on a row of its own. */
        riskFreeRate?: boolean;
    }

    let {controller, title = '', subtitle = '', internalSubset = false, assetIds = [], dateStart, dateEnd, targetCurrency, showActions = true, docsPath = 'user/dashboard/risk/', oneAsset = false, riskFreeRate = false}: Props = $props();

    let syncOpen = $state(false);

    /** The assets and the exchange-rate pairs this answer rests on: the one rule every risk surface reads. */
    let syncTargets = $derived.by(() => {
        void $assetStoreVersion;
        void $fxRoutesVersion;
        return buildSyncTargets(assetIds, targetCurrency, getAssetInfo, getConfiguredPairSlugs());
    });

    /** The «add FX pair» dialog an `add_fx_pair` chip opens (TC-23), and the sides it opens on. */
    let addPairOpen = $state(false);
    let addPairInitial = $state({base: '', quote: ''});
    let alive = true;
    onDestroy(() => (alive = false));

    /** The banner's actions, through the one rule every risk panel reads (`labQualityAction`). */
    function handleQualityAction(action: string, target: string | null): void {
        const next = labQualityAction(action, target);
        if (next?.kind === 'sync') syncOpen = true;
        else if (next?.kind === 'navigate') void goto(next.href);
        else if (next?.kind === 'add_pair') {
            addPairInitial = addPairSides(next.pair);
            addPairOpen = true;
        }
    }

    /**
     * Once the pair is saved, and again once its rates are synced, the answer is asked again, as
     * after this panel's own sync. Not once the panel is gone: the dialog's rate sync can outlive it.
     */
    async function refreshAfterPair(): Promise<void> {
        if (alive) await controller.handleSynced();
    }
</script>

<div class="flex flex-wrap items-start justify-between gap-3" data-testid="risk-panel-header">
    <div>
        <h2 class="text-lg font-semibold text-lf-primary" data-testid="risk-levels-title">{title || $t('risk.title')}</h2>
        {#if subtitle || internalSubset}
            <p class="text-sm text-lf-muted" data-testid="risk-scope-label">
                {internalSubset ? $t('risk.internalSubset') : subtitle}
            </p>
        {/if}
        <RiskPeriodLine {dateStart} {dateEnd} currency={targetCurrency} />
    </div>
    <div class="flex items-center gap-2">
        {#if showActions}
            <button
                type="button"
                class="flex items-center gap-1.5 rounded-lg border border-lf-subtle bg-lf-card px-3 py-1.5 text-xs text-lf-secondary disabled:opacity-50"
                onclick={() => (syncOpen = true)}
                disabled={syncTargets.assets.length === 0 && syncTargets.fxPairs.length === 0}
                data-testid="risk-sync-button"
            >
                <RotateCw size={14} />
                {$t('common.sync')}
            </button>
        {/if}
        {#if oneAsset}
            <DocsLink path="user/assets/detail/" label={$t('risk.docsHelp.headerAsset')} icon="book" size={16} testId="risk-levels-docs" />
        {:else}
            <DocsLink path={docsPath} label={$t('risk.docsHelp.header')} icon="book" size={16} testId="risk-levels-docs" />
        {/if}
    </div>
    {#if riskFreeRate}
        <!-- Under the period line, on a row of its own across the header (TL-E): on a phone its field reaches the right edge,
             past the docs icon's column. -mt-2 under the row gap keeps the 4 px it had inside the title's column. -->
        <div class="-mt-2 basis-full">
            <RiskFreeRateField class="" />
        </div>
    {/if}
</div>

{#if controller.loadError}
    <div class="rounded-xl border border-lf-danger-line bg-lf-danger-soft p-4 text-sm text-lf-danger-on-soft" data-testid="risk-load-error">
        {$t('risk.states.loadFailed')}
    </div>
{/if}

{#if controller.dataQualityIssues.length > 0}
    <DataQualityBanner issues={controller.dataQualityIssues} mode="grouped" onaction={(action, target) => handleQualityAction(action, target)} />
{/if}

<PageSyncModal bind:open={syncOpen} {dateStart} {dateEnd} assets={syncTargets.assets} fxPairs={syncTargets.fxPairs} onsynced={(detail) => controller.handleSynced(detail)} onclose={() => (syncOpen = false)} />

{#if addPairOpen}
    <FxPairAddModal bind:open={addPairOpen} initialBase={addPairInitial.base} initialQuote={addPairInitial.quote} oncreated={refreshAfterPair} onsynced={refreshAfterPair} />
{/if}
