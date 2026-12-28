<!--
  CouponCalendarCell — one cell of the coupon calendar's table (plan PF, PF-C4): the date with the «next» pill, the days
  from «a», the period, the amount per 100 (each part of the day with its own amount, never a sum: the frontend counts
  nothing). The loyalty bonus explains who has the right to it (PF-C8); asking does not choose the row. Each publishes
  what it shows on a stable handle (`data-in-period`, `data-days`, `data-parts`, `data-known`), so a test never reads the translated text.

  Pattern: Svelte 5 Runes, Tailwind CSS 4, colour roles only.
-->
<script lang="ts">
    import {_ as t} from '$lib/i18n';
    import ExplainLabel from '$lib/components/ui/feedback/ExplainLabel.svelte';
    import {formatDay, formatDayRange} from '$lib/utils/core/formatAxisDate';
    import {daysWords, inPeriod, type CouponRow} from './couponCalendar';
    import {formatPer100} from './couponFormat';

    interface Props {
        row: CouponRow;
        column: 'date' | 'days' | 'period' | 'per100';
        referenceIsToday: boolean;
    }

    let {row, column, referenceIsToday}: Props = $props();

    const days = $derived(daysWords(row.daysFromReference, referenceIsToday));
    const single = $derived(row.parts.length === 1 && row.parts[0].kind === 'coupon');
</script>

{#if column === 'date'}
    <span class="inline-flex items-center gap-2 whitespace-nowrap" data-in-period={inPeriod(row)}>
        <span>{formatDay(row.payDate)}</span>
        {#if row.isNext}
            <span class="rounded-full border border-lf-info-line bg-lf-info-soft px-2 py-px text-xs font-medium text-lf-info-on-soft" data-testid="coupon-calendar-next-pill-{row.id}">{$t('couponCalendar.nextPill')}</span>
        {/if}
    </span>
{:else if column === 'days'}
    <span class="whitespace-nowrap text-lf-secondary" data-testid="coupon-calendar-days-{row.id}" data-days={row.daysFromReference}>{$t(days.key, {values: {count: days.count}})}</span>
{:else if column === 'period'}
    <span class="whitespace-nowrap text-lf-secondary">{row.periodStart && row.periodEnd ? formatDayRange(row.periodStart, row.periodEnd) : '—'}</span>
{:else}
    <span class="inline-flex flex-col tabular-nums" data-testid="coupon-calendar-per100-{row.id}" data-known={row.known ? 'true' : 'false'} data-parts={row.parts.map((part) => part.kind).join(',')}>
        {#each row.parts as part (part.kind)}
            <span class="whitespace-nowrap">
                {#if part.kind === 'loyalty_bonus'}
                    <!-- svelte-ignore a11y_click_events_have_key_events -->
                    <!-- svelte-ignore a11y_no_static_element_interactions (the click stays here: the row would take it as its choice) -->
                    <span class="text-lf-muted" onclick={(event) => event.stopPropagation()}>
                        <ExplainLabel text={$t('couponCalendar.parts.loyalty_bonus')} help={$t('couponCalendar.loyaltyHint')} testId="coupon-calendar-loyalty-help-{row.id}" />
                    </span>
                {:else if !single}
                    <span class="text-lf-muted">{$t(`couponCalendar.parts.${part.kind}`)}</span>
                {/if}
                {#if part.per100 === null}
                    <span class="italic text-lf-muted">{$t('couponCalendar.toBeFixed')}</span>
                {:else}
                    {formatPer100(part.per100)}
                {/if}
            </span>
        {/each}
    </span>
{/if}
