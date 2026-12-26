<!--
  CouponCalendar — the coupon calendar of one bond (plan PF, PF-C4): the summary («next coupon», its days from «a» and its
  amount per 100), the bond's rule, the lanes chart (`TimelineLanesChart`: «Piano» and «Cedole») and the table of its
  payment days (`CouponCalendarTable`). The holder's calendar of the dashboard (PF-C6) is its own card,
  `PortfolioCouponsCard`, on the report's section.

  - One selection (study §11.3): a click on a tick chooses its row, a click on a row chooses its tick; a second click, or a
    click on nothing, chooses nothing. The chart moves to a chosen tick, the table to its page.
  - It publishes its choice on the root: `data-selected` (the chosen rows' ids, joined by a comma).
  - It counts nothing: dates, amounts, «next» and the days come from the route (`couponCalendar.ts` only arranges them).

  Pattern: Svelte 5 Runes, Tailwind CSS 4, colour roles only.
-->
<script lang="ts">
    import {_ as t} from '$lib/i18n';
    import TimelineLanesChart from '$lib/components/charts/TimelineLanesChart.svelte';
    import {formatDay} from '$lib/utils/core/formatAxisDate';
    import type {CouponCalendarData} from './couponCalendarApi';
    import {couponAxis, couponRows, daysWords, nextRow, profileLanes, togglePick, type CouponLaneTexts, type CouponRow, type CouponView, type RateBand} from './couponCalendar';
    import CouponCalendarTable from './CouponCalendarTable.svelte';
    import {one} from './widened';
    import {formatPer100, formatRate} from './couponFormat';

    interface Props {
        assetId: number;
        calendar: CouponCalendarData;
        /** «da» and «a» of the page. */
        view: CouponView;
        /** The real today. */
        today: string;
        /** `per100`: amounts per 100 of nominal (the asset's profile). */
        mode?: 'per100';
        testId?: string;
    }

    let {assetId, calendar, view, today, mode = 'per100', testId = 'coupon-calendar'}: Props = $props();

    /** Every payment day of the bond (the chart's ticks) and the ones from «da» (the table's rows). */
    const allRows = $derived(couponRows(assetId, calendar, {from: null, to: view.to}));
    const rows = $derived(couponRows(assetId, calendar, view));
    const rowIds = $derived(new Set(rows.map((row) => row.id)));
    const next = $derived(nextRow(allRows));
    const axis = $derived(couponAxis(calendar, view));
    const referenceIsToday = $derived(view.to === today);
    /** A zero coupon pays no coupon: only its redemption, the maturity tick. Said by its type, never guessed from the rows. */
    /** The bond's rule, read back from the client's widened fields (`widened.ts`). */
    const rule = $derived({
        interestStart: one(calendar.rule.interest_start_date),
        maturity: one(calendar.rule.maturity_date),
        frequency: one(calendar.rule.coupon_frequency),
        type: one(calendar.rule.coupon_type),
        dayCount: one(calendar.rule.day_count),
    });
    const zero = $derived(rule.type === 'zero_coupon');

    let selected = $state<string[]>([]);
    let table = $state<ReturnType<typeof CouponCalendarTable> | null>(null);

    function rateText(band: RateBand): string {
        return $t('couponCalendar.rate', {values: {rate: formatRate(band.rate)}});
    }

    function amountText(row: CouponRow): string {
        return row.parts.map((part) => (part.per100 === null ? $t('couponCalendar.toBeFixed') : formatPer100(part.per100))).join(' + ');
    }

    const texts: CouponLaneTexts = $derived({
        planLabel: $t('couponCalendar.lanes.plan'),
        couponsLabel: $t('couponCalendar.lanes.coupons'),
        rateBand: rateText,
        rateTip: (band) => ({
            title: rateText(band),
            rows: [
                [$t('datePicker.from'), formatDay(band.from)],
                [$t('datePicker.to'), formatDay(band.to)],
            ],
        }),
        rowTip: (row) => {
            const days = daysWords(row.daysFromReference, referenceIsToday);
            return {
                title: $t('couponCalendar.tick.coupon', {values: {date: formatDay(row.payDate)}}),
                rows: [...row.parts.map((part) => [$t(`couponCalendar.parts.${part.kind}`), part.per100 === null ? $t('couponCalendar.toBeFixed') : formatPer100(part.per100)] as const), [$t('couponCalendar.columns.state'), $t(`couponCalendar.state.${row.state}`)] as const],
                note: $t(days.key, {values: {count: days.count}}),
            };
        },
        maturityTip: (day, redemption) => ({
            title: $t('couponCalendar.tick.maturity', {values: {date: formatDay(day)}}),
            rows: [[$t('couponCalendar.tick.redemption'), redemption === null ? $t('couponCalendar.tick.notKnown') : formatPer100(redemption)]],
        }),
    });

    const lanes = $derived(profileLanes(calendar, allRows, rowIds, view, texts));

    const meta = $derived(
        [
            ['interestStart', rule.interestStart ? formatDay(rule.interestStart) : null],
            ['maturity', rule.maturity ? formatDay(rule.maturity) : null],
            ['frequency', rule.frequency ? $t(`assets.profile.choices.coupon_frequency.${rule.frequency}`) : null],
            ['type', rule.type ? $t(`assets.profile.choices.coupon_type.${rule.type}`) : null],
            ['dayCount', rule.dayCount ? $t(`assets.profile.choices.day_count.${rule.dayCount}`) : null],
        ].filter((entry): entry is [string, string] => entry[1] !== null),
    );

    /** A row chosen in the table: its tick on the chart. */
    function pickRow(id: string): void {
        selected = togglePick(selected, [id]);
    }

    /** A tick chosen on the chart (the chart has already applied «a second click chooses nothing»): its row in the table. */
    function pickTick(id: string | null): void {
        selected = id === null ? [] : [id];
        if (id !== null) table?.navigate(id);
    }
</script>

<div class="flex flex-col gap-3 text-lf-primary" data-testid={testId} data-selected={selected.join(',')} data-mode={mode}>
    {#if next}
        {@const days = daysWords(next.daysFromReference, referenceIsToday)}
        <!-- On a phone each figure is a row, its label on the left and its value on the right; from `sm` they are side by side. -->
        <div class="flex flex-col gap-1 sm:flex-row sm:flex-wrap sm:items-start sm:gap-x-6">
            <div class="flex items-baseline justify-between gap-3 sm:flex-col sm:items-start sm:gap-0">
                <span class="text-xs text-lf-muted">{$t('couponCalendar.next')}</span>
                <span class="text-right text-base font-semibold sm:text-left" data-testid="coupon-calendar-next" data-day={next.payDate}>
                    {formatDay(next.payDate)}
                    <span class="ml-1 text-sm font-normal text-lf-secondary" data-testid="coupon-calendar-next-days" data-days={next.daysFromReference}>{$t(days.key, {values: {count: days.count}})}</span>
                </span>
            </div>
            <div class="flex items-baseline justify-between gap-3 sm:flex-col sm:items-start sm:gap-0">
                <span class="text-xs text-lf-muted">{$t('couponCalendar.per100')}</span>
                <span class="text-right text-base font-semibold tabular-nums sm:text-left">{amountText(next)}</span>
            </div>
        </div>
    {/if}
    {#if meta.length > 0}
        <dl class="flex flex-col gap-1 border-t border-lf-subtle pt-2 text-xs sm:flex-row sm:flex-wrap sm:gap-x-5 sm:border-t-0 sm:pt-0" data-testid="coupon-calendar-rule">
            {#each meta as [key, value] (key)}
                <div class="flex justify-between gap-3 sm:justify-start sm:gap-1">
                    <dt class="text-lf-muted">{$t(`couponCalendar.meta.${key}`)}</dt>
                    <dd class="text-right text-lf-secondary sm:text-left">{value}</dd>
                </div>
            {/each}
        </dl>
    {/if}
    <TimelineLanesChart {lanes} start={axis.start} end={axis.end} {today} period={axis.period} periodBand={true} {selected} open={axis.open} onpick={pickTick} testId="coupon-calendar-chart" />
    <ul class="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-lf-muted" data-testid="coupon-calendar-legend">
        <li class="inline-flex items-center gap-1"><span class="inline-block h-3 w-[3px] bg-current text-lf-muted" aria-hidden="true"></span>{$t('couponCalendar.state.paid')}</li>
        <li class="inline-flex items-center gap-1"><span class="inline-block h-3 w-1.5 rounded-sm border border-lf-input" aria-hidden="true"></span>{$t('couponCalendar.state.expected')}</li>
        <li class="inline-flex items-center gap-1"><span class="inline-block h-3 w-0.5 bg-current text-lf-secondary" aria-hidden="true"></span>{$t('couponCalendar.toBeFixed')}</li>
        <li class="inline-flex items-center gap-1"><span class="inline-block h-4 w-[3px] bg-current text-lf-primary" aria-hidden="true"></span>{$t('couponCalendar.legend.maturity')}</li>
        <li class="inline-flex items-center gap-1"><span class="inline-block h-3 w-4 rounded-sm bg-lf-neutral" aria-hidden="true"></span>{$t('couponCalendar.legend.period')}</li>
        {#if rows.length > 0}<li class="italic">{$t('couponCalendar.legend.click')}</li>{/if}
    </ul>
    {#if zero}
        <p class="text-sm text-lf-secondary" data-testid="coupon-calendar-zero">{$t('couponCalendar.zeroCoupon', {values: {date: formatDay(axis.end)}})}</p>
    {:else if rows.length === 0}
        <p class="text-sm text-lf-secondary" data-testid="coupon-calendar-empty">{$t('couponCalendar.empty', {values: {date: formatDay(view.from ?? axis.start)}})}</p>
    {:else}
        <CouponCalendarTable bind:this={table} {rows} {selected} onpick={pickRow} {referenceIsToday} />
    {/if}
</div>
