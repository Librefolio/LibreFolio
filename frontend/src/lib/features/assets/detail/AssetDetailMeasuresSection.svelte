<!--
  AssetDetailMeasuresSection — the foldable frame of the asset detail page's measures: its header, with the
  «measuring» badge, «Add measure» and the chevron. The page renders the two measure panels inside it
  (children): it keeps their instances, to add points and clear them. Svelte 5 runes.
-->
<script lang="ts">
    import type {Snippet} from 'svelte';
    import {_ as t} from '$lib/i18n';
    import {ChevronDown, Plus, Ruler} from 'lucide-svelte';
    import {Button} from '$lib/components/ui/button';
    import DocsLink from '$lib/components/ui/DocsLink.svelte';

    interface Props {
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

    let {mode, open, measureModeActive, canAddMeasure, ontoggle, onaddmeasure, children}: Props = $props();
</script>

<div class="bg-lf-card text-lf-primary rounded-xl shadow-sm shadow-lf-shadow-card border border-lf-subtle" data-testid="asset-detail-measures-section" data-mode={mode}>
    <!-- The fold toggle and the manual's icon side by side, never nested (RN-13, B1): a click or an Enter on the icon opens
         the manual and leaves the panel as it is. -->
    <div class="flex items-center">
        <div
            class="flex min-w-0 flex-1 items-center justify-between px-4 py-2.5 cursor-pointer select-none hover:bg-lf-hover transition-colors rounded-tl-xl"
            role="button"
            tabindex="0"
            data-testid="asset-detail-measures-toggle"
            onclick={ontoggle}
            onkeydown={(e) => {
                if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    ontoggle();
                }
            }}
        >
            <div class="flex items-center gap-2 text-sm font-medium text-lf-secondary">
                <Ruler class="text-violet-500" size={15} />
                {$t('common.measures')}
                {#if measureModeActive}
                    <span class="text-[10px] px-1.5 py-0.5 bg-violet-100 dark:bg-violet-900/40 text-violet-600 dark:text-violet-400 rounded-full">{$t('measure.active')}</span>
                {/if}
            </div>
            <div class="flex items-center gap-1.5">
                <Button
                    label={$t('common.addMeasure')}
                    icon={Plus}
                    variant="secondary"
                    dashed
                    size="xs"
                    display="auto"
                    hideWordBelow="sm"
                    reason={canAddMeasure ? undefined : $t('assetDetail.addMeasureNoPoints')}
                    reasonCode={canAddMeasure ? undefined : 'no-points'}
                    data-testid="asset-detail-add-measure-btn"
                    onclick={(e) => {
                        e.stopPropagation();
                        onaddmeasure();
                    }}
                />
                <ChevronDown class="transition-transform text-lf-muted {open ? 'rotate-180' : ''}" size={15} />
            </div>
        </div>
        <div class="shrink-0 px-3">
            <DocsLink path="user/assets/detail/measures/" label={$t('assetDetail.docsHelp.measures')} icon="book" size={16} testId="asset-detail-measures-docs" />
        </div>
    </div>
    {@render children()}
</div>
