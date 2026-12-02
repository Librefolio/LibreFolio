<!--
  ProfileRealignModal — the window of «Riallinea» of the «Profilo» tab (87 B7): the same «Arricchitori» section as
  «Sincronizza tutto», for this asset alone, and nothing else. The click on «Riallinea» is the action, so the read starts
  as soon as the window knows the asset has enrichers. No dates, no timeout, no Start: only Close, which leaves the read
  going (`refresh` is the page's, and outlives the window).

  Pattern: Svelte 5 Runes, Tailwind CSS 4, colour roles only.
-->
<script lang="ts">
    import {untrack} from 'svelte';
    import {_ as t} from '$lib/i18n';
    import ModalBase from '$lib/components/ui/modals/ModalBase.svelte';
    import {Button, CloseButton} from '$lib/components/ui/button';
    import ProfileBulkRefreshSection from './ProfileBulkRefreshSection.svelte';
    import type {ProfileBulkRefresh} from './profileBulkRefresh.svelte';

    interface Props {
        open: boolean;
        /** The asset of the page. */
        asset: {id: number; display_name: string; icon_url?: string | null};
        /** The page's run, which outlives the window (`createProfileBulkRefresh`). */
        refresh: ProfileBulkRefresh;
        onclose: () => void;
    }

    let {open, asset, refresh, onclose}: Props = $props();

    const assets = $derived(new Map([[asset.id, {display_name: asset.display_name, icon_url: asset.icon_url ?? null}]]));

    // Opening is the action: find whether the asset has enrichers and read them at once. A read under way is left alone.
    let wasOpen = false;
    $effect(() => {
        const isOpen = open;
        const id = asset.id;
        untrack(() => {
            if (isOpen && !wasOpen && refresh.run !== 'running') {
                const translate = (key: string, values?: Record<string, string | number>) => $t(key, {values});
                void refresh.open([id]).then(() => refresh.start(translate));
            }
            wasOpen = isOpen;
        });
    });
</script>

<ModalBase {open} maxWidth="lg" onRequestClose={onclose} testId="profile-realign-modal" labelledBy="profile-realign-title">
    <div class="flex max-h-[90vh] flex-col text-lf-primary">
        <header class="flex items-center justify-between gap-3 border-b border-lf-subtle px-4 py-4 sm:px-6">
            <h2 id="profile-realign-title" class="min-w-0 truncate text-lg font-semibold text-lf-primary">
                {$t('assets.profile.refresh.button')}
                <span class="text-sm font-normal text-lf-muted">· {asset.display_name}</span>
            </h2>
            <CloseButton onclick={onclose} data-testid="profile-realign-x" />
        </header>
        <div class="min-h-0 overflow-y-auto px-4 py-4 sm:px-6">
            <ProfileBulkRefreshSection {refresh} {assets} />
        </div>
        <footer class="flex justify-end border-t border-lf-subtle px-4 py-3 sm:px-6">
            <Button label={$t('common.close')} data-testid="profile-realign-close" onclick={onclose} />
        </footer>
    </div>
</ModalBase>
