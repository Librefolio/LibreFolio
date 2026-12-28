<!--
  The import wizard's step bar: the steps the walk goes through, the current one marked, the finished ones reachable.
  Presentation only — which steps exist and where a click leads is wizardSteps.svelte.ts.
-->
<script lang="ts">
    import {_ as t} from '$lib/i18n';
    import {Check} from 'lucide-svelte';
    import type {StepId} from './wizardTypes';

    interface Props {
        steps: ReadonlyArray<{id: StepId; titleKey: string}>;
        currentIndex: number;
        /** A click on a finished step. */
        onSelect: (id: StepId) => void;
    }

    let {steps, currentIndex, onSelect}: Props = $props();
</script>

<!-- A step indicator (85 BTN-4): each step a tab, the finished ones reachable; `aria-current="step"` marks where the walk is. -->
<div class="flex items-center justify-center gap-0 px-6 py-3 border-b border-lf-subtle" role="tablist" aria-label={$t('importWizard.stepsLabel')} data-testid="import-wizard-stepper">
    {#each steps as step, i}
        {@const stepNum = i + 1}
        {@const isCompleted = i < currentIndex}
        {@const isCurrent = i === currentIndex}
        {@const isFuture = i > currentIndex}
        {@const isClickable = i < currentIndex}

        {#if i > 0}
            <div class="w-8 sm:w-12 h-0.5 mx-1 {isCompleted || isCurrent ? 'bg-lf-checked' : 'bg-lf-neutral'}" aria-hidden="true"></div>
        {/if}

        <button
            type="button"
            role="tab"
            aria-selected={isCurrent}
            aria-label={$t(step.titleKey)}
            class="flex items-center gap-1.5 px-2 py-1 rounded-lg transition-colors
                {isClickable ? 'cursor-pointer hover:bg-lf-hover' : 'cursor-default'}
                {isCurrent ? 'font-semibold' : ''}"
            onclick={() => isClickable && onSelect(step.id)}
            disabled={isFuture}
            aria-current={isCurrent ? 'step' : undefined}
            data-testid="import-wizard-step-{stepNum}"
            data-step-id={step.id}
        >
            <span
                class="flex items-center justify-center w-6 h-6 rounded-full text-xs font-bold
                    {isCompleted ? 'bg-lf-checked text-lf-on-checked' : ''}
                    {isCurrent ? 'bg-lf-checked text-lf-on-checked' : ''}
                    {isFuture ? 'bg-lf-neutral text-lf-secondary' : ''}"
            >
                {#if isCompleted}
                    <Check size={14} />
                {:else}
                    {stepNum}
                {/if}
            </span>
            <span class="hidden sm:inline text-xs {isFuture ? 'text-lf-muted' : 'text-lf-secondary'}">
                {$t(step.titleKey)}
            </span>
        </button>
    {/each}
</div>
