<!--
  L3WindowControls — the window each point of L3's trajectory is measured on (release 1.5, TJ-F3): 3, 6 or 12 months, the
  page's period, or a length the reader types (weeks, months or years, from 3 months to 3 years).
-->
<script lang="ts">
    import {_ as t} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import ButtonGroup from '$lib/components/ui/button/ButtonGroup.svelte';
    import ExplainLabel from '$lib/components/ui/feedback/ExplainLabel.svelte';
    import SimpleSelect from '$lib/components/ui/select/SimpleSelect.svelte';
    import {untrack} from 'svelte';

    import {isAllowedWindow, L3_WINDOW_PRESETS, type L3Window, type L3WindowUnit} from './l3Trajectory';

    interface Props {
        window: L3Window;
        onchoose: (window: L3Window) => void;
    }

    let {window: selected, onchoose}: Props = $props();

    const UNITS: L3WindowUnit[] = ['weeks', 'months', 'years'];

    /** The custom fields are open: a choice not yet applicable keeps the window in force. */
    let editing = $state(untrack(() => selected.kind === 'custom'));
    let amount = $state(untrack(() => (selected.kind === 'custom' ? selected.amount : 2)));
    let unit = $state<L3WindowUnit>(untrack(() => (selected.kind === 'custom' ? selected.unit : 'years')));
    let allowed = $derived(isAllowedWindow(amount, unit));
    let unitOptions = $derived(UNITS.map((value) => ({value, label: $t(`datePicker.granularity.${value}`)})));

    function preset(key: (typeof L3_WINDOW_PRESETS)[number]['key'] | 'period'): void {
        editing = false;
        onchoose({kind: 'preset', preset: key});
    }

    function applyCustom(): void {
        if (isAllowedWindow(amount, unit)) onchoose({kind: 'custom', amount, unit});
    }

    function edit(): void {
        editing = true;
        applyCustom();
    }

    const pressed = (key: string): boolean => !editing && selected.kind === 'preset' && selected.preset === key;
</script>

<div class="flex flex-wrap items-center gap-x-2 gap-y-1.5" data-testid="risk-l3-window" data-window={selected.kind === 'preset' ? selected.preset : 'custom'}>
    <ExplainLabel class="text-xs text-lf-muted" text={$t('risk.levels.l3.trajectory.window')} help={$t('risk.levels.l3.trajectory.windowHelp')} testId="risk-l3-window-help" />
    <ButtonGroup label={$t('risk.levels.l3.trajectory.window')}>
        {#each L3_WINDOW_PRESETS as option (option.key)}
            <Button size="xs" label={$t(`datePicker.presets.${option.unit}`, {values: {n: option.count}})} display="text" pressed={pressed(option.key)} onclick={() => preset(option.key)} data-testid="risk-l3-window-{option.key}" />
        {/each}
        <Button size="xs" label={$t('risk.levels.l3.trajectory.period')} display="text" help={$t('risk.levels.l3.trajectory.periodHelp')} pressed={pressed('period')} onclick={() => preset('period')} data-testid="risk-l3-window-period" />
        <Button size="xs" label={$t('risk.levels.l3.trajectory.custom')} display="text" pressed={editing} onclick={edit} data-testid="risk-l3-window-custom" />
    </ButtonGroup>
    {#if editing}
        <div class="flex items-center gap-1.5">
            <input
                type="number"
                min="1"
                step="1"
                class="w-16 rounded-md border border-lf-input bg-lf-field px-2 py-1 text-xs text-lf-primary focus:border-lf-focus aria-invalid:border-lf-danger"
                aria-label={$t('risk.levels.l3.trajectory.customAmount')}
                aria-invalid={!allowed}
                value={amount}
                oninput={(event) => (amount = Number(event.currentTarget.value))}
                onchange={applyCustom}
                data-testid="risk-l3-window-amount"
            />
            <SimpleSelect
                compact
                value={unit}
                options={unitOptions}
                ariaLabel={$t('risk.levels.l3.trajectory.customUnit')}
                testId="risk-l3-window-unit"
                onchange={(next) => {
                    unit = next as L3WindowUnit;
                    applyCustom();
                }}
            />
        </div>
        {#if !allowed}
            <span class="text-xs text-lf-danger" data-testid="risk-l3-window-limits">{$t('risk.levels.l3.trajectory.customLimits')}</span>
        {/if}
    {/if}
</div>
