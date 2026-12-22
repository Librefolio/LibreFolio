<!--
  ProfileRealignModal — the window of «Riallinea» of the «Profilo» tab (87 B7, RA-1): the same «Arricchitori» section as
  «Sincronizza tutto», for this asset alone, with the enrichers it will read, the Timeout field of «Sincronizza», Cancel
  and Start. Opening it only finds which enrichers the asset has: the read starts with «Avvia». The Timeout is only how
  long the browser waits for the answer (`syncRequestTimeoutMs`); the server goes on past it. After the read only Close
  is left, and closing never stops a read (`refresh` is the page's, and outlives the window). The «Riallinea» after a
  save of the asset does not pass here.

  Each enricher publishes `data-code` and `data-state`: `ready`, `off` (this instance does not serve it) or
  `not-configured`.

  Pattern: Svelte 5 Runes, Tailwind CSS 4, colour roles only.
-->
<script lang="ts">
    import {untrack} from 'svelte';
    import {RefreshCw} from 'lucide-svelte';
    import {_ as t} from '$lib/i18n';
    import ModalBase from '$lib/components/ui/modals/ModalBase.svelte';
    import SyncTimeoutField from '$lib/components/ui/modals/SyncTimeoutField.svelte';
    import {Button, CloseButton} from '$lib/components/ui/button';
    import EnricherTile from '$lib/features/assets/enrichers/EnricherTile.svelte';
    import {syncRequestTimeoutMs} from '$lib/utils/sync/syncHelpers';
    import ProfileBulkRefreshSection from './ProfileBulkRefreshSection.svelte';
    import type {ProfileBulkRefresh} from './profileBulkRefresh.svelte';
    import {loadProfileSources, profileSourceName, type ProfileSource} from './profileSources';

    interface Props {
        open: boolean;
        /** The asset of the page. */
        asset: {id: number; display_name: string; icon_url?: string | null; asset_type?: string | null};
        /** The page's run, which outlives the window (`createProfileBulkRefresh`). */
        refresh: ProfileBulkRefresh;
        onclose: () => void;
    }

    let {open, asset, refresh, onclose}: Props = $props();

    const DEFAULT_TIMEOUT_SEC = 20;
    let timeoutSec = $state(DEFAULT_TIMEOUT_SEC);

    const assets = $derived(new Map([[asset.id, {display_name: asset.display_name, icon_url: asset.icon_url ?? null, asset_type: asset.asset_type ?? null}]]));

    // Opening reads nothing from the enrichers: it finds which the asset has. A read under way is left alone, and shown.
    let wasOpen = false;
    $effect(() => {
        const isOpen = open;
        const id = asset.id;
        untrack(() => {
            if (isOpen && !wasOpen && refresh.run !== 'running') {
                timeoutSec = DEFAULT_TIMEOUT_SEC;
                void refresh.open([id]);
            }
            wasOpen = isOpen;
        });
    });

    /** The enrichers' names, icons and settings; `null` until read. */
    let sources = $state<Record<string, ProfileSource> | null>(null);
    $effect(() => {
        if (open) void loadProfileSources().then((known) => (sources = known));
    });

    /** With the catalogue unread (it answers empty) none is claimed off: unknown is not off. */
    function availability(code: string, known: Record<string, ProfileSource>): 'ready' | 'off' | 'not-configured' {
        if (!Object.keys(known).length) return 'ready';
        const source = known[code];
        if (!source) return 'off';
        return source.configured === false ? 'not-configured' : 'ready';
    }

    const running = $derived(refresh.run === 'running');
    const ended = $derived(refresh.run === 'done' || refresh.run === 'serverRunning' || refresh.run === 'failed');
    /** Why «Avvia» is off, once that is known; while still finding out it is off without a reason. */
    const blocked = $derived(refresh.status === 'unknown' ? {text: $t('assets.profile.bulk.unknown'), code: 'enrichers-unknown'} : refresh.status === 'ready' && !refresh.assetIds.length ? {text: $t('assets.profile.refresh.noEnrichers'), code: 'no-enrichers'} : null);

    function start() {
        const translate = (key: string, values?: Record<string, string | number>) => $t(key, {values});
        void refresh.start(translate, {timeoutMs: syncRequestTimeoutMs(timeoutSec)});
    }
</script>

{#snippet enricherList()}
    {#if refresh.status === 'ready' && refresh.codes.length && sources}
        <ul class="flex flex-wrap gap-x-4 gap-y-2" data-testid="profile-realign-enrichers">
            {#each refresh.codes as code (code)}
                {@const use = availability(code, sources)}
                {@const name = profileSourceName(code, (key) => $t(key), sources)}
                <li class="flex min-w-0 items-center gap-1.5 text-xs" data-testid="profile-realign-enricher" data-code={code} data-state={use}>
                    <EnricherTile {code} {name} icon={sources[code]?.icon ?? null} size="sm" muted={use !== 'ready'} />
                    <span class="min-w-0 break-words font-medium {use === 'ready' ? 'text-lf-primary' : 'text-lf-muted'}">{name}</span>
                    {#if use === 'off'}
                        <span class="text-[11px] italic text-lf-muted">{$t('assets.enrichers.off')}</span>
                    {:else if use === 'not-configured'}
                        <span class="rounded-full bg-lf-warning-soft px-1.5 py-0.5 text-[10px] font-semibold text-lf-warning-on-soft">{$t('assets.enrichers.notConfigured')}</span>
                    {/if}
                </li>
            {/each}
        </ul>
    {/if}
{/snippet}

<ModalBase {open} maxWidth="lg" onRequestClose={onclose} testId="profile-realign-modal" labelledBy="profile-realign-title">
    <div class="flex max-h-[90vh] flex-col text-lf-primary">
        <header class="flex items-center justify-between gap-3 border-b border-lf-subtle px-4 py-4 sm:px-6">
            <h2 id="profile-realign-title" class="min-w-0 truncate text-lg font-semibold text-lf-primary">
                {$t('assets.profile.refresh.button')}
                <span class="text-sm font-normal text-lf-muted">· {asset.display_name}</span>
            </h2>
            <CloseButton onclick={onclose} data-testid="profile-realign-x" />
        </header>
        <div class="min-h-0 space-y-3 overflow-y-auto px-4 py-4 sm:px-6">
            <ProfileBulkRefreshSection {refresh} {assets} enrichers={enricherList} />
            {#if !ended}
                <SyncTimeoutField bind:value={timeoutSec} disabled={running} testId="profile-realign-timeout" />
            {/if}
        </div>
        <footer class="flex justify-end gap-2 border-t border-lf-subtle px-4 py-3 sm:px-6">
            <!-- «Annulla» only while there is something not to start: closing never stops a read -->
            <Button label={refresh.run === 'idle' ? $t('common.cancel') : $t('common.close')} data-testid="profile-realign-close" onclick={onclose} />
            {#if !ended}
                <Button
                    label={$t('assets.profile.refresh.start')}
                    busyLabel={$t('assets.profile.refresh.busy')}
                    icon={RefreshCw}
                    variant="primary"
                    busy={running}
                    disabled={refresh.status !== 'ready' || !refresh.assetIds.length}
                    reason={blocked?.text}
                    reasonCode={blocked?.code}
                    onclick={start}
                    data-testid="profile-realign-start"
                />
            {/if}
        </footer>
    </div>
</ModalBase>
