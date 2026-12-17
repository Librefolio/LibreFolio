<!--
  DetailSignalsPanel — the foldable frame of the signals on the two detail pages (asset and FX pair): its header and toggle.
  The page renders the signals section inside it (children), only while it is unfolded. The test ids follow `idPrefix`
  (`asset-detail-signals-*`, `fx-detail-signals-*`). Svelte 5 runes.
-->
<script lang="ts">
    import type {Snippet} from 'svelte';
    import {_ as t} from '$lib/i18n';
    import {TrendingUp} from 'lucide-svelte';
    import {Button} from '$lib/components/ui/button';

    interface Props {
        /** The page: its test ids are `<idPrefix>-detail-signals-*`. */
        idPrefix: 'asset' | 'fx';
        /** The panel is unfolded; kept by the page, which also opens it to configure a signal. */
        open: boolean;
        children: Snippet;
    }

    let {idPrefix, open = $bindable(), children}: Props = $props();
</script>

<div class="bg-lf-card text-lf-primary rounded-xl shadow-sm shadow-lf-shadow-card border border-lf-subtle">
    <!-- 85 BTN-7: the header is one disclosure Button as wide as the card (ghost-strong, a header control); it draws its own ▾ -->
    <div class="p-1.5" data-testid={`${idPrefix}-detail-signals-header`}>
        <Button label={$t('common.signals')} variant="ghost-strong" spread expanded={open} class="w-full" leading={signalsIcon} data-testid={`${idPrefix}-detail-signals-toggle`} onclick={() => (open = !open)} />
    </div>
    {#if open}
        <div data-testid={`${idPrefix}-detail-signals-panel`} class="px-4 pb-4 border-t border-lf-subtle pt-3">
            {@render children()}
        </div>
    {/if}
</div>

{#snippet signalsIcon()}
    <!-- colour: closest role, to review: decorative section icon in blue, mapped to the info state -->
    <TrendingUp class="text-lf-info" size={15} aria-hidden="true" />
{/snippet}
