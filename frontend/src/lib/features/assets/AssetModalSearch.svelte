<!--
  AssetModalSearch — the «Search online» block of the asset window: the suggestion badges of an import and the search
  field. What a chosen result writes into the form is the window's job.
-->
<script lang="ts">
    import type {ComponentProps} from 'svelte';
    import {_ as t} from '$lib/i18n';
    import {Search} from 'lucide-svelte';
    import {Button} from '$lib/components/ui/button';
    import {guideAnchor} from '$lib/features/onboarding/guideAnchors.svelte';
    import {getIndexColor} from '$lib/utils/colors';
    import AssetSearchAutocomplete from './AssetSearchAutocomplete.svelte';

    type SearchProps = ComponentProps<typeof AssetSearchAutocomplete>;

    interface Props {
        editMode: boolean;
        /** Suggestions above the field (create mode only): each puts its value in the field. */
        badges: Array<{label: string; value: string}>;
        /** The query the field opens with: a new one remounts the field. */
        query: string;
        hints: SearchProps['hints'];
        reportContext: SearchProps['reportContext'];
        onselect: SearchProps['onselect'];
    }

    let {editMode, badges, query = $bindable(), hints, reportContext, onselect}: Props = $props();
</script>

<div use:guideAnchor={'asset.search'} data-testid="asset-tour-search">
    {#if !editMode && badges.length > 0}
        <!-- All three (title, badges, input) in one space-y-1.5 wrapper → uniform 6px gaps -->
        <div class="space-y-1.5">
            <div class="flex items-center gap-2 text-xs font-semibold text-lf-muted uppercase tracking-wider">
                <Search size={12} />
                <span>{$t('assets.modal.searchOnline')}</span>
            </div>
            <div class="flex flex-wrap items-center gap-1.5">
                <span class="flex items-center gap-1 text-xs text-lf-muted shrink-0">
                    <Search size={11} class="opacity-60" />
                    {$t('assets.modal.searchSuggestions')}:
                </span>
                {#each badges as badge, i}
                    {@const color = getIndexColor(i, 200)}
                    <!-- The suggestion's colour belongs to the data: a swatch beside the word, the button keeps its look (rule 13) -->
                    {#snippet swatch()}
                        <span class="inline-block h-2.5 w-2.5 shrink-0 rounded-full" style="background-color:{color.vivid}" aria-hidden="true"></span>
                    {/snippet}
                    <Button label={badge.label} size="xs" pill leading={swatch} data-testid="asset-modal-search-badge-{i}" onclick={() => (query = badge.value)} />
                {/each}
            </div>
            {#key query}
                <AssetSearchAutocomplete {onselect} initialQuery={query} hideTitle={true} {hints} {reportContext} />
            {/key}
        </div>
    {:else}
        {#key query}
            <AssetSearchAutocomplete {onselect} initialQuery={editMode ? '' : query} {hints} {reportContext} />
        {/key}
    {/if}
</div>
