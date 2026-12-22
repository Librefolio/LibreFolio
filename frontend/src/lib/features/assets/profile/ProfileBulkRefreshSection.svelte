<!--
  ProfileBulkRefreshSection — the «Arricchitori» section (87 A5, B7): it reads the enrichers of every asset it was handed
  that has some, in one call. The enrichers are chosen asset by asset; here they are only called together. It has no
  button of its own: «Sincronizza tutto» starts it with the prices, the window of «Riallinea» with its «Avvia», and that
  window also hands it the list of the asset's enrichers (`enrichers`).
  With no asset that has enrichers it draws nothing, as a sync section with nothing to do.

  The server gives no progress, so none is drawn: while it reads the section says so, then it lists each asset with what
  happened. Closing the window does not stop the read (`profileBulkRefresh.svelte.ts` keeps it).

  It publishes `data-status`, `data-run`, `data-count`; a row publishes `data-outcome`, `data-note` (what it says, as a
  kind) and, for an asset read by another round (87 B5c), `data-read-elsewhere`: that row says «read», never a count.

  Pattern: Svelte 5 Runes, Tailwind CSS 4, colour roles only.
-->
<script lang="ts">
    import type {Snippet} from 'svelte';
    import {IdCard, RefreshCw} from 'lucide-svelte';
    import {_ as t} from '$lib/i18n';
    import {STATUS_ICONS, type SyncStatus} from '$lib/utils/sync/syncHelpers';
    import {STATUS_TONES} from '$lib/theme/toneClasses';
    import type {ProfileBulkRefresh} from './profileBulkRefresh.svelte';
    import {failedSources, readElsewhere, refreshOutcome, type ProfileRefreshOutcome} from './profileRefresh';
    import {loadProfileSources, profileSourceName, type ProfileSource} from './profileSources';
    import type {ProfileRefreshResult} from './profileStore';
    import {getAssetTypeIconUrl} from '$lib/utils/assetTypes';
    import FallbackImage from '$lib/components/ui/media/FallbackImage.svelte';

    interface Props {
        refresh: ProfileBulkRefresh;
        /** The window's assets, by id: the name and icon of a row. */
        assets: Map<number, {display_name: string; icon_url?: string | null; asset_type?: string | null}>;
        /** Drawn under the section's words: which enrichers will be read (the «Riallinea» window, RA-1). */
        enrichers?: Snippet;
    }

    let {refresh, assets, enrichers}: Props = $props();

    let sources = $state<Record<string, ProfileSource>>({});
    $effect(() => {
        void loadProfileSources().then((known) => (sources = known));
    });

    const STATUS: Record<ProfileRefreshOutcome, SyncStatus> = {written: 'ok', unchanged: 'ok', partial: 'partial', none: 'skipped', failed: 'failed'};

    /** What a row says, as a kind (`data-note`): a row read by another round (87 B5c) says «read», never a count nor
     * «nothing changed», since that round may have saved first. */
    type RowNote = 'written' | 'unchanged' | 'read' | 'none' | 'failed' | 'unanswered';

    function rowNote(outcome: ProfileRefreshOutcome, elsewhere: boolean): RowNote {
        if (outcome === 'none' || outcome === 'failed') return outcome;
        if (outcome === 'partial') return 'unanswered';
        return elsewhere ? 'read' : outcome;
    }

    function rowText(result: ProfileRefreshResult, note: RowNote, elsewhere: boolean): string {
        const written = $t('assets.profile.refresh.written', {values: {count: (result.written ?? []).length}});
        if (note === 'written') return written;
        if (note === 'unchanged') return $t('assets.profile.bulk.rowUnchanged');
        if (note === 'read') return $t('assets.profile.bulk.rowRead');
        if (note === 'none') return $t('assets.profile.bulk.rowNone');
        if (note === 'failed') return $t('assets.profile.bulk.rowFailed');
        const names = failedSources(result).map((code) => profileSourceName(code, (key) => $t(key), sources));
        const unanswered = $t('assets.profile.bulk.rowUnanswered', {values: {sources: names.join(', ')}});
        if (elsewhere) return `${$t('assets.profile.bulk.rowRead')} · ${unanswered}`;
        return (result.written ?? []).length ? `${written} · ${unanswered}` : unanswered;
    }

    const running = $derived(refresh.run === 'running');
    /** Nothing to show yet, or nothing to do: not opened, still finding who has enrichers, or none of its assets has some. */
    const hidden = $derived(refresh.run === 'idle' && (refresh.status === 'idle' || refresh.status === 'loading' || (refresh.status === 'ready' && !refresh.assetIds.length)));
</script>

{#if !hidden}
    <section
        class="space-y-2 border-t border-lf-subtle pt-3 text-lf-primary"
        data-testid="asset-sync-profile"
        data-status={refresh.status}
        data-run={refresh.run}
        data-count={refresh.assetIds.length}
        data-busy={running || refresh.status === 'loading' ? 'true' : 'false'}
        aria-busy={running || refresh.status === 'loading'}
    >
        <h3 class="flex items-center gap-1.5 text-sm font-semibold text-lf-primary">
            <IdCard size={16} class="text-lf-muted" aria-hidden="true" />
            {$t('assets.profile.bulk.title')}
        </h3>

        {#if refresh.status === 'unknown'}
            <p class="text-sm text-lf-warning" role="status" data-testid="asset-sync-profile-unknown">{$t('assets.profile.bulk.unknown')}</p>
        {:else if refresh.status === 'ready' && refresh.assetIds.length && refresh.run === 'idle'}
            <p class="text-sm text-lf-secondary">
                {$t('assets.profile.bulk.description', {values: {count: refresh.assetIds.length}})}
            </p>
        {/if}

        {@render enrichers?.()}

        <div aria-live="polite">
            {#if running}
                <p class="flex items-center gap-1.5 text-xs text-lf-muted" data-testid="asset-sync-profile-running">
                    <RefreshCw size={12} class="animate-spin" aria-hidden="true" />
                    {$t('assets.profile.bulk.running')}
                </p>
            {:else if refresh.run === 'serverRunning'}
                <p class="text-sm text-lf-info" data-testid="asset-sync-profile-server-running">{$t('assets.profile.bulk.stillRunning')}</p>
            {:else if refresh.run === 'failed'}
                <p class="text-sm text-lf-danger" data-testid="asset-sync-profile-failed">{$t('assets.profile.refresh.failed')}</p>
            {/if}
        </div>

        {#if refresh.run === 'done'}
            <ul class="space-y-1.5" data-testid="asset-sync-profile-results">
                {#each refresh.results as result (result.asset_id)}
                    {@const outcome = refreshOutcome(result)}
                    {@const elsewhere = outcome !== 'failed' && outcome !== 'none' && readElsewhere(result)}
                    {@const note = rowNote(outcome, elsewhere)}
                    {@const asset = assets.get(result.asset_id)}
                    {@const status = STATUS[outcome]}
                    {@const StatusIcon = STATUS_ICONS[status]}
                    <li class="flex items-center gap-2 text-xs text-lf-secondary" data-testid="asset-sync-profile-row" data-asset-id={result.asset_id} data-outcome={outcome} data-note={note} data-read-elsewhere={elsewhere ? 'true' : undefined}>
                        <StatusIcon size={14} class="{STATUS_TONES.syncIcon[status]} shrink-0" />
                        {#if asset?.icon_url}<FallbackImage sources={[asset.icon_url, getAssetTypeIconUrl(asset.asset_type)]} class="h-4 w-4 shrink-0 rounded-sm object-contain" />{/if}
                        <span class="max-w-[45%] shrink-0 truncate font-medium" title={asset?.display_name}>{asset?.display_name ?? `#${result.asset_id}`}</span>
                        <span class="min-w-0 break-words text-lf-muted">{rowText(result, note, elsewhere)}</span>
                    </li>
                {/each}
            </ul>
        {/if}
    </section>
{/if}
