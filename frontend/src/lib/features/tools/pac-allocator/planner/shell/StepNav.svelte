<script lang="ts">
    import {Circle, CircleAlert, CircleCheck, CircleDot} from 'lucide-svelte';
    import {t} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {pressable} from '$lib/components/ui/button/pressable.svelte';
    import {STEP_FALLBACKS, stepKey} from '../labels';
    import type {PlannerStep} from '../types';
    import {getPlannerProfile, domId, testId} from '../profile';

    /** Read once, while the component is created: the Tool's profile (F1 of project 67), the PAC's when none is set. */
    const profile = getPlannerProfile();

    interface Props {
        current: PlannerStep;
        /** The steps on screen, in order (R9.4: FX only when a rate is needed). */
        steps?: readonly PlannerStep[];
        visited: ReadonlySet<PlannerStep>;
        problemSteps: ReadonlySet<PlannerStep>;
        variant: 'vertical' | 'horizontal' | 'compact';
        disabled?: boolean;
        onselect: (step: PlannerStep) => void;
    }

    let {current, steps = profile.steps, visited, problemSteps, variant, disabled = false, onselect}: Props = $props();

    let open = $state(false);

    const index = $derived(steps.indexOf(current));
    const progress = $derived([Math.round(((index + 1) / steps.length) * 100), '%'].join(''));

    function stepState(step: PlannerStep): 'current' | 'problem' | 'visited' | 'pending' {
        if (step === current) return 'current';
        if (!visited.has(step)) return 'pending';
        return problemSteps.has(step) ? 'problem' : 'visited';
    }

    function label(step: PlannerStep): string {
        return $t(stepKey(step), {default: STEP_FALLBACKS[step]});
    }

    function choose(step: PlannerStep): void {
        open = false;
        onselect(step);
    }

    const stateLabels = $derived({
        current: $t('tools.pacAllocator.planner.nav.current', {default: 'current step'}),
        problem: $t('tools.pacAllocator.planner.nav.problem', {default: 'to complete'}),
        visited: $t('tools.pacAllocator.planner.nav.visited', {default: 'visited'}),
        pending: $t('tools.pacAllocator.planner.nav.pending', {default: 'not visited'}),
    });
</script>

{#snippet marker(step: PlannerStep)}
    {@const value = stepState(step)}
    {#if value === 'current'}
        <CircleDot class="h-4 w-4 shrink-0 text-lf-link" aria-hidden="true" />
    {:else if value === 'problem'}
        <CircleAlert class="h-4 w-4 shrink-0 text-lf-warning" aria-hidden="true" />
    {:else if value === 'visited'}
        <CircleCheck class="h-4 w-4 shrink-0 text-lf-success" aria-hidden="true" />
    {:else}
        <Circle class="h-4 w-4 shrink-0 text-lf-muted" aria-hidden="true" />
    {/if}
{/snippet}

{#snippet list(horizontal: boolean)}
    <ol class={horizontal ? 'flex flex-wrap gap-1' : 'space-y-1'}>
        {#each steps as step, position (step)}
            {@const value = stepState(step)}
            <li>
                <!-- 85 BTN-1: the current step's fill and aria-current="step" are drawn by no variant (EXCEPTIONS of
                     button-ratchet.mjs); `pressable` gives the row the standard behaviour. -->
                <button
                    type="button"
                    use:pressable={{label: label(step), wordVisible: () => true}}
                    class="lf-btn relative flex w-full items-center gap-2 rounded-lg px-2 py-1.5 text-left text-sm focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-lf-focus disabled:cursor-not-allowed disabled:opacity-60 {value === 'current'
                        ? 'bg-lf-selected font-semibold text-lf-primary'
                        : 'text-lf-secondary hover:bg-lf-hover'}"
                    aria-current={value === 'current' ? 'step' : undefined}
                    {disabled}
                    data-testid={testId('nav-step', profile)}
                    data-step={step}
                    data-state={value}
                    onclick={() => choose(step)}
                >
                    {@render marker(step)}
                    <span class="tabular-nums">{position + 1}</span>
                    <span>{label(step)}</span>
                    <span class="sr-only">({stateLabels[value]})</span>
                </button>
            </li>
        {/each}
    </ol>
{/snippet}

<nav aria-label={$t('tools.pacAllocator.planner.nav.label', {default: 'Configuration progress'})} data-testid={testId('nav', profile)} data-variant={variant}>
    {#if variant === 'compact'}
        <div class="flex items-center justify-between gap-2">
            <p class="text-sm font-medium" data-testid={testId('nav-position', profile)}>
                {$t('tools.pacAllocator.planner.nav.position', {default: '{index}/{total} {step}', values: {index: index + 1, total: steps.length, step: label(current)}})}
            </p>
            <Button label={$t('tools.pacAllocator.planner.nav.steps', {default: 'Steps'})} size="sm" compact expanded={open} aria-controls={domId('nav-list', profile)} {disabled} data-testid={testId('nav-toggle', profile)} onclick={() => (open = !open)} />
        </div>
        <div class="mt-2 h-1.5 w-full rounded bg-lf-neutral" aria-hidden="true">
            <div class="h-1.5 rounded bg-lf-checked motion-safe:transition-[width]" style:width={progress}></div>
        </div>
        {#if open}
            <div id={domId('nav-list', profile)} class="mt-2" data-testid={testId('nav-list', profile)}>{@render list(false)}</div>
        {/if}
    {:else}
        {@render list(variant === 'horizontal')}
    {/if}
</nav>
