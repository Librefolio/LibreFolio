<!--
  The name cell of a cash row in the targets table (F3a of project 67, M3, M12): the cash icon and «Cash · Broker · EUR».
  The cash without a target of its own has no row (TL-2 of project 67): the plan counts it, the table does not show it.
  A row at 0 % beside «All the cash» says under its name that it is inside it (release 1.5).
-->
<script lang="ts">
    import {t} from '$lib/i18n';
    import type {DraftBroker} from '../draft.svelte';
    import {getPlannerProfile, testId} from '../profile';
    import CashEntryIcon from './CashEntryIcon.svelte';
    import MarqueeName from '$lib/components/ui/display/MarqueeName.svelte';
    import NowLine, {type NowLineContent} from './NowLine.svelte';

    /** Read once, while the component is created: the Tool's profile (F1 of project 67), the PAC's when none is set. */
    const profile = getPlannerProfile();

    interface Props {
        broker?: DraftBroker | null;
        currency?: string | null;
        /** «Now» under the name, in the targets table while its column is hidden (G5-1 of project 67). */
        now?: NowLineContent | null;
        /** A line under the name: that the entry is inside «All the cash». */
        note?: string | null;
    }

    let {broker = null, currency = null, now = null, note = null}: Props = $props();

    const label = $derived($t('tools.portfolioRebalancer.planner.targets.cashEntry', {values: {broker: broker?.name || '—', currency: currency ?? '—'}}));
</script>

<span class="flex min-w-0 items-center gap-2">
    <CashEntryIcon {broker} {currency} size={24} />
    {#if now || note}
        <!-- «Now» goes under the name (G5-1), and so does the note. -->
        <span class="flex min-w-0 flex-col">
            <MarqueeName text={label} />
            {#if note}<span class="text-xs text-lf-muted whitespace-normal" data-testid={testId('cash-entry-note', profile)}>{note}</span>{/if}
            {#if now}<NowLine {now} />{/if}
        </span>
    {:else}
        <MarqueeName text={label} />
    {/if}
</span>
