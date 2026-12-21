<!--
  DetailMeasuresSection — the foldable frame of the measures on the two detail pages (asset and FX pair): its header, with
  the «measuring» badge, «Add measure» and the guide's icon. The page renders its measure panels inside it (children): it
  keeps their instances, to add points and clear them. The test ids follow `idPrefix` (`asset-detail-measures-*`,
  `fx-detail-measures-*`). Svelte 5 runes.
-->
<script lang="ts">
    import type {Snippet} from 'svelte';
    import {_ as t} from '$lib/i18n';
    import {Plus, Ruler} from 'lucide-svelte';
    import {Button} from '$lib/components/ui/button';
    import DocsLink from '$lib/components/ui/DocsLink.svelte';

    interface Props {
        /** The page: its test ids are `<idPrefix>-detail-measures-*`, and its guide page is the icon's. */
        idPrefix: 'asset' | 'fx';
        /** The chart's primary mode, exposed as `data-mode`. */
        mode: string;
        /** The measures of the current mode are unfolded. */
        open: boolean;
        /** The measuring tool of the current mode is on. */
        measureModeActive: boolean;
        /** The current chart has at least two points to measure between. */
        canAddMeasure: boolean;
        ontoggle: () => void;
        onaddmeasure: () => void;
        children: Snippet;
    }

    let {idPrefix, mode, open, measureModeActive, canAddMeasure, ontoggle, onaddmeasure, children}: Props = $props();
</script>

<div class="bg-lf-card text-lf-primary rounded-xl shadow-sm shadow-lf-shadow-card border border-lf-subtle" data-testid={`${idPrefix}-detail-measures-section`} data-mode={mode}>
    <!-- 85 BTN-7: the fold toggle is one disclosure Button as wide as the row (ghost-strong, a header control; it draws its
         own ▾). «Add measure» and the guide's icon sit beside it, never inside (RN-13, B1): their click leaves the panel as it is. -->
    <div class="flex items-center gap-1.5 p-1.5">
        <!-- The badge rides inside the word (a rich word, `label` stays the name): with `spread` a `badge` would sit at the
             right edge, by the ▾, away from «Measures». -->
        <Button label={$t('common.measures')} variant="ghost-strong" spread expanded={open} class="min-w-0 flex-1" leading={measuresIcon} data-testid={`${idPrefix}-detail-measures-toggle`} onclick={ontoggle}>
            {$t('common.measures')}
            {#if measureModeActive}
                <span class="ml-1.5 text-[10px] px-1.5 py-0.5 bg-violet-100 dark:bg-violet-900/40 text-violet-600 dark:text-violet-400 rounded-full" data-testid={`${idPrefix}-detail-measures-active`}>{$t('measure.active')}</span>
            {/if}
        </Button>
        <Button
            label={$t('common.addMeasure')}
            icon={Plus}
            variant="secondary"
            dashed
            size="xs"
            display="auto"
            hideWordBelow="sm"
            reason={canAddMeasure ? undefined : $t('measure.addNoPoints')}
            reasonCode={canAddMeasure ? undefined : 'no-points'}
            data-testid={`${idPrefix}-detail-add-measure-btn`}
            onclick={onaddmeasure}
        />
        <div class="shrink-0 px-1.5">
            {#if idPrefix === 'asset'}
                <DocsLink path="user/assets/detail/measures/" label={$t('assetDetail.docsHelp.measures')} icon="book" size={16} testId="asset-detail-measures-docs" />
            {:else}
                <DocsLink path="user/fx/detail/measures/" label={$t('fx.docsHelp.measures')} icon="book" size={16} testId="fx-detail-measures-docs" />
            {/if}
        </div>
    </div>
    {@render children()}
</div>

{#snippet measuresIcon()}
    <Ruler class="text-violet-500" size={15} aria-hidden="true" />
{/snippet}
