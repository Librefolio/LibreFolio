<!--
  AssetDetailSignalsPanel — the foldable frame of the asset detail page's signals: its header and toggle.
  The page renders the signals section inside it (children), only while it is unfolded. Svelte 5 runes.
-->
<script lang="ts">
    import type {Snippet} from 'svelte';
    import {_ as t} from '$lib/i18n';
    import {TrendingUp} from 'lucide-svelte';
    import {Button} from '$lib/components/ui/button';

    interface Props {
        /** The panel is unfolded; kept by the page, which also opens it to configure a signal. */
        open: boolean;
        children: Snippet;
    }

    let {open = $bindable(), children}: Props = $props();
</script>

<div class="bg-lf-card text-lf-primary rounded-xl shadow-sm shadow-lf-shadow-card border border-lf-subtle">
    <!-- The header is the disclosure (85, the twin of the FX page): the word at the left, the turning ▾ at the right -->
    <div class="px-2 py-1.5" data-testid="asset-detail-signals-header">
        <Button label={$t('common.signals')} variant="ghost" size="sm" spread expanded={open} class="w-full" leading={signalsIcon} data-testid="asset-detail-signals-toggle" onclick={() => (open = !open)} />
    </div>
    {#if open}
        <div data-testid="asset-detail-signals-panel" class="px-4 pb-4 border-t border-lf-subtle pt-3">
            {@render children()}
        </div>
    {/if}
</div>

{#snippet signalsIcon()}
    <!-- colour: closest role, to review: decorative section icon in blue, mapped to the info state -->
    <TrendingUp class="text-lf-info" size={15} aria-hidden="true" />
{/snippet}
