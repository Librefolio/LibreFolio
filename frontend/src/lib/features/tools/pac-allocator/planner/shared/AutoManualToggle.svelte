<!--
  «Auto | Manual» for a fact LibreFolio can supply (an Asset price, an FX rate): the same pill pair
  as the WAC preview of the transaction form, so the two switches read alike. Two exclusive values:
  radios in a named radiogroup, as the WAC preview's (85 BTN-4, BTN-1).
-->
<script lang="ts">
    import {t} from '$lib/i18n';

    interface Props {
        manual: boolean;
        /** Names the fact for assistive technology: «Price of VWCE». */
        label: string;
        onchange: (manual: boolean) => void;
        testid: string;
    }

    let {manual, label, onchange, testid}: Props = $props();

    const ON_AUTO = 'bg-lf-selected font-medium text-lf-link';
    const ON_MANUAL = 'bg-lf-neutral font-medium text-lf-secondary';
    const OFF = 'text-lf-muted hover:text-lf-secondary';
    const RADIO = 'rounded px-1.5 py-0.5 cursor-pointer focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-lf-focus';
</script>

<div class="flex shrink-0 items-center gap-1 text-xs" role="radiogroup" aria-label={label} data-testid={testid} data-mode={manual ? 'manual' : 'auto'}>
    <button type="button" role="radio" class="{RADIO} {manual ? OFF : ON_AUTO}" aria-checked={!manual} data-testid="{testid}-auto" onclick={() => manual && onchange(false)}>
        {$t('tools.pacAllocator.planner.mode.auto', {default: 'Auto'})}
    </button>
    <span class="text-lf-muted" aria-hidden="true">|</span>
    <button type="button" role="radio" class="{RADIO} {manual ? ON_MANUAL : OFF}" aria-checked={manual} data-testid="{testid}-manual" onclick={() => !manual && onchange(true)}>
        {$t('tools.pacAllocator.planner.mode.manual', {default: 'Manual'})}
    </button>
</div>
