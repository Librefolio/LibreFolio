<!--
  AssetDetailToolbarActions — the actions of the asset detail page's toolbar: AI export, Edit, Sync (or
  Recalculate, crossed out with its reason when it is blocked) and Refresh. Svelte 5 runes.

  On the «Profilo» tab (`realign`, 87 B4, D-19): «Riallinea» in place of Sync — it reads the asset's enrichers again and
  saves (the page runs it). Its own icon (`refresh-ccw-dot`, B-6), so a phone, which shows icons only, does not take it
  for Sync. With enrichers: the last read in its help and in `data-last-read`; busy (the standard button's spinner and
  «Riallineamento…») while the page runs it, `data-state` `running`. None: off with its reason (`no-enrichers`), the word
  crossed out (B-5). Not known yet: off. It never inherits Sync's block: a manual-only or archived asset may have enrichers.
-->
<script lang="ts">
    import {_ as t} from '$lib/i18n';
    import {Pencil, RefreshCcwDot, RefreshCw, RotateCw} from 'lucide-svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {formatProfileDay} from '$lib/features/assets/profile/profileTabState';
    import {uiLocale} from '$lib/stores/app/uiLocale';
    import AiExportMenu, {type AiExportMenuLabels} from '$lib/features/ai-export/AiExportMenu.svelte';
    import type {AiExportStep, PreparedAiExport} from '$lib/features/ai-export/aiExportClipboard';
    import type {AiExportOptionsSelection} from '$lib/features/ai-export/aiExportOptions';
    import type {AiExportCatalogCompatibilityResult} from '$lib/features/ai-export/catalog/compatibility';
    import {getAiExportErrorMessage} from '$lib/features/ai-export/ui';
    import {toasts} from '$lib/stores/app/toastStore.svelte';

    interface Props {
        /** The toolbar shows the labels of its actions, not only their icons (PageToolbar's layout). */
        showActionLabels: boolean;
        /** The asset the page shows: the AI export remembers its options per asset. */
        assetId: number;
        aiExportCompatibility: AiExportCatalogCompatibilityResult;
        aiExportLabels: AiExportMenuLabels;
        /** The AI export catalogue is loading or failed, or the asset is not loaded yet. */
        aiExportDisabled: boolean;
        onaiexportprepare: (options: AiExportOptionsSelection, onstep: (step: AiExportStep) => void, signal: AbortSignal) => Promise<PreparedAiExport>;
        onaiexportcopied: (result: PreparedAiExport) => void;
        /** The asset or its classification is not loaded yet. */
        editDisabled: boolean;
        onedit: () => void;
        /** No sync for this asset: manual only, or archived. */
        syncBlocked: boolean;
        syncDisabledReason: string;
        syncing: boolean;
        /** A parametric provider: the action recalculates the series. */
        isParametric: boolean;
        providerAssignmentLoaded: boolean;
        onsync: () => void;
        /** The page is loading what the user asked for (`pageBusy.busy`, Y11): the Refresh button waits for it. */
        busy: boolean;
        onrefresh: () => void;
        /**
         * The «Profilo» tab: «Riallinea» in place of Sync. `enrichers`: how many the asset has and its last read (`null`: not
         * known yet); `running`: the page is running it for this asset; `onrun`: run it.
         */
        realign?: {enrichers: {count: number; lastRead: string | null} | null; running: boolean; onrun: () => void} | null;
    }

    let {showActionLabels, assetId, aiExportCompatibility, aiExportLabels, aiExportDisabled, onaiexportprepare, onaiexportcopied, editDisabled, onedit, syncBlocked, syncDisabledReason, syncing, isParametric, providerAssignmentLoaded, onsync, busy, onrefresh, realign = null}: Props = $props();

    const noEnrichers = $derived(realign?.enrichers?.count === 0);
    /** Sync's word: «Ricalcola» for a parametric provider. */
    const syncLabel = $derived(isParametric ? $t('assetDetail.recalculate') : $t('common.sync'));
    const realignHelp = $derived(realign?.enrichers?.lastRead ? $t('assets.profile.refresh.hint', {values: {date: formatProfileDay(realign.enrichers.lastRead, uiLocale())}}) : $t('assets.profile.refresh.hintNever'));
</script>

<AiExportMenu
    domain="asset"
    compatibility={aiExportCompatibility}
    memoryKey={`asset:${assetId}`}
    defaultSelectionId="asset.market_analysis"
    disabled={aiExportDisabled}
    labels={aiExportLabels}
    showLabel={showActionLabels}
    onprepare={onaiexportprepare}
    oncopied={onaiexportcopied}
    onerror={(error) => toasts.error(getAiExportErrorMessage($t, error))}
/>
<Button label={$t('common.edit')} icon={Pencil} size="sm" display="auto" hideWord={!showActionLabels} disabled={editDisabled} data-testid="asset-detail-edit-btn" onclick={() => onedit()} />
{#snippet struckRealign()}<span class="line-through">{$t('assets.profile.refresh.button')}</span>{/snippet}
{#snippet struckSync()}<span class="line-through">{syncLabel}</span>{/snippet}
{#if realign}
    <Button
        label={$t('assets.profile.refresh.button')}
        icon={RefreshCcwDot}
        variant="secondary"
        size="sm"
        display="auto"
        hideWord={!showActionLabels}
        help={noEnrichers ? undefined : realignHelp}
        disabled={realign.enrichers === null}
        reason={noEnrichers ? $t('assets.profile.refresh.noEnrichers') : undefined}
        reasonCode={noEnrichers ? 'no-enrichers' : undefined}
        busy={realign.running}
        busyLabel={$t('assets.profile.refresh.busy')}
        children={noEnrichers ? struckRealign : undefined}
        data-testid="asset-detail-realign-btn"
        data-state={realign.running ? 'running' : 'idle'}
        data-last-read={realign.enrichers?.lastRead ?? ''}
        onclick={() => realign?.onrun()}
    />
{:else}
    <!-- Blocked (manual only, or archived): off with its reason, the word crossed out (as «Riallinea» without enrichers). -->
    <Button
        label={syncLabel}
        icon={RotateCw}
        size="sm"
        display="auto"
        hideWord={!showActionLabels}
        disabled={syncBlocked || !providerAssignmentLoaded}
        reason={syncBlocked ? syncDisabledReason : undefined}
        reasonCode={syncBlocked ? 'sync-blocked' : undefined}
        busy={syncing}
        busyLabel={$t('common.syncing')}
        children={syncBlocked ? struckSync : undefined}
        data-testid="asset-detail-sync-btn"
        onclick={onsync}
    />
{/if}
<Button label={$t('common.refresh')} icon={RefreshCw} size="sm" display="auto" hideWord={!showActionLabels} {busy} data-testid="asset-detail-refresh-btn" data-busy={busy ? 'true' : 'false'} onclick={() => onrefresh()} />
