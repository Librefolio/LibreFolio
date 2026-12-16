<!--
  PortfolioCouponsCard — «Calendario delle cedole» at the bottom of the «Panoramica» of the Dashboard and of a broker's page
  (plan PF, PF-C6): the holder's coupons from the report's `coupon_calendar` section.

  - Two forms and a switch: «Per mese» (the bars, `CouponMonthBars`) and «Per obbligazione» (the lanes,
    `TimelineLanesChart`); it opens on «Per mese» and remembers the choice in the browser, per user (`storageKey`).
  - A summary (PF-D36, PF-D48): «Incassato nel periodo», «Attesi nei prossimi 12 mesi» with what of them is already
    collected and how many are still to be fixed, «Prossima cedola». Words and figures from «a», states from today (PF-D40);
    when «a» is not today a line says so.
  - The table of the payment days from «da» (`DataTable`), open on the page of «next»: date (with the «next» pill), days,
    bond, per 100 (its parts), your nominal, expected gross, collected (the net under it when taxes are linked), state.
  - One selection: a month chosen on the bars chooses all its rows; a row chooses its month on the bars and its tick on the
    lanes; a second click, or a click on nothing, chooses nothing. It publishes it on the root: `data-selected` (row ids,
    joined by a comma) and `data-month` (the month key).
  - Under the table, in words: the bonds without a calendar (what their profile lacks, a link to it), the bonds whose
    amounts «per te» cannot be counted (PF-D45, PF-D54), incomes that found no coupon (PF-D34), the exchange rates missing.
  - Personal amounts through `CurrencyAmount` (`personal`), the nominal through `maskableQuantity`; per 100 is public.

  Pattern: Svelte 5 Runes, Tailwind CSS 4, colour roles only.
-->
<script lang="ts">
    import {tick} from 'svelte';
    import {ChartColumn, ChartGantt, ExternalLink, HandCoins, TriangleAlert} from 'lucide-svelte';
    import {_ as t} from '$lib/i18n';
    import TimelineLanesChart from '$lib/components/charts/TimelineLanesChart.svelte';
    import type {TimelineTip} from '$lib/components/charts/timelineLanes';
    import {type ColumnDef, DataTable} from '$lib/components/table';
    import ViewModeToggle from '$lib/components/ui/ViewModeToggle.svelte';
    import CurrencyAmount from '$lib/components/ui/display/CurrencyAmount.svelte';
    import {isPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
    import {uiLocale} from '$lib/stores/app/uiLocale';
    import {formatCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
    import {formatDay} from '$lib/utils/core/formatAxisDate';
    import {maskableQuantity} from '$lib/utils/privacy/maskable';
    import {daysWords, togglePick} from './couponCalendar';
    import {formatPer100} from './couponFormat';
    import CouponMonthBars from './CouponMonthBars.svelte';
    import {barsWindow, monthBars} from './couponMonthBars';
    import PortfolioCouponsCell, {type PortfolioCouponsColumn} from './PortfolioCouponsCell.svelte';
    import {mineAxis, mineLanes, mineRows, monthOfRows, rowsOfMonth, type MineLaneTexts, type MineRow, type PortfolioCouponBond, type PortfolioCouponCalendar} from './portfolioCoupons';
    import {one} from './widened';

    interface Props {
        calendar: PortfolioCouponCalendar;
        /** Where the chosen form is remembered (user-scoped by `ViewModeToggle`). */
        storageKey?: string;
        testId?: string;
    }

    let {calendar, storageKey = 'portfolio-coupons-form', testId = 'portfolio-coupons'}: Props = $props();

    let form = $state<string>('months');
    const rows = $derived(mineRows(calendar));
    const rowIds = $derived(new Set(rows.map((row) => row.id)));
    const next = $derived(rows.find((row) => row.isNext) ?? null);
    const referenceIsToday = $derived(calendar.period_to === calendar.today);
    const bars = $derived(monthBars(calendar));
    const barsOpen = $derived(barsWindow(bars, calendar));
    const axis = $derived(mineAxis(calendar));
    const tableFrom = $derived(one(calendar.period_from) ?? axis.start);
    /** Rows of the period not recorded (a past payment day with no income found), beside «Incassato nel periodo». */
    const notRecorded = $derived(rows.filter((row) => row.state === 'notRecorded' && row.payDate <= calendar.period_to).length);

    /**
     * One selection (study §11.3): the rows chosen, and the month they were chosen by (or belong to). A new answer of the
     * report (another period, a broker left out) keeps only the rows it still has: a choice never points at a row gone.
     */
    let picked = $state<string[]>([]);
    let pickedMonth = $state<string | null>(null);
    const selected = $derived(picked.filter((id) => rowIds.has(id)));
    /** The chosen month: gone with its rows, or with its bar when it was chosen with none. */
    const month = $derived.by(() => {
        if (pickedMonth === null) return null;
        if (picked.length > 0) return selected.length > 0 ? pickedMonth : null;
        return bars.some((bar) => bar.key === pickedMonth) ? pickedMonth : null;
    });
    let table = $state<ReturnType<typeof DataTable> | null>(null);

    function goTo(id: string | undefined): void {
        if (id) void tick().then(() => table?.navigateToRowId(id, {scroll: false, highlight: false}));
    }

    function pickRow(id: string): void {
        picked = togglePick(selected, [id]);
        pickedMonth = picked.length > 0 ? monthOfRows(rows, picked) : null;
    }

    function pickMonth(key: string | null): void {
        pickedMonth = key;
        picked = key === null ? [] : rowsOfMonth(rows, key);
        goTo(picked[0]);
    }

    function pickTick(id: string | null): void {
        picked = id === null ? [] : [id];
        pickedMonth = id === null ? null : monthOfRows(rows, picked);
        goTo(id ?? undefined);
    }

    const chosen = $derived(selected.length === 1 ? selected[0] : null);
    $effect(() => {
        if (chosen === null) table?.clearSelection();
    });

    // The table opens on the page of «next», and goes back to it only when «next» is another row: a new answer of the same
    // report (a refresh in the background) leaves it on the page the user moved to.
    const nextId = $derived(next?.id ?? null);
    $effect(() => {
        if (table && nextId) goTo(nextId);
    });

    function money(amount: string | null | undefined, code: string): string {
        return amount === null || amount === undefined ? '—' : formatCurrencyAmountPlain(Number(amount), code, {sensitivity: 'personal'});
    }

    function voices(keys: readonly string[]): string {
        return keys.map((key) => (key === 'nominal' ? $t('couponCalendar.mine.nominalVoice') : $t(`assets.profile.voices.${key}`))).join(', ');
    }

    /** The lanes' tooltips: amounts masked while privacy is on (the derivation reads the flag, so a switch redraws them). */
    const texts: MineLaneTexts = $derived.by(() => {
        void isPrivacyEnabled();
        void uiLocale();
        return {
            heldTip: (_bond, span) => {
                const through = one(span.through);
                return {
                    title: through ? $t('couponCalendar.mine.tip.heldSpan', {values: {from: formatDay(span.start), to: formatDay(through)}}) : $t('couponCalendar.mine.tip.heldFrom', {values: {from: formatDay(span.start)}}),
                    rows: [[$t('couponCalendar.mine.tip.nominal'), maskableQuantity(Number(span.nominal).toLocaleString(uiLocale(), {maximumFractionDigits: 2}))]],
                };
            },
            dayTip: (bond, day): TimelineTip => {
                const parts = (day.parts ?? []).map((part) => [$t(`couponCalendar.parts.${part.kind}`), one(part.amount_per_100) === null ? $t('couponCalendar.toBeFixed') : formatPer100(one(part.amount_per_100) as string)] as const);
                if (day.status === 'not_held') return {title: $t('couponCalendar.tick.coupon', {values: {date: formatDay(day.pay_date)}}), rows: parts, note: $t('couponCalendar.mine.tip.notHeld')};
                const row = rows.find((candidate) => candidate.assetId === bond.asset_id && candidate.payDate === day.pay_date);
                const words = daysWords(day.days_from_reference, referenceIsToday);
                return {
                    title: $t('couponCalendar.tick.coupon', {values: {date: formatDay(day.pay_date)}}),
                    rows: [
                        ...parts,
                        [$t('couponCalendar.mine.tip.expected'), money(one(day.expected), bond.currency)],
                        [$t('couponCalendar.mine.tip.collected'), money(one(day.collected), bond.currency)],
                        ...(row ? [[$t('couponCalendar.columns.state'), $t(`couponCalendar.mine.state.${row.state}`)] as const] : []),
                    ],
                    note: $t(words.key, {values: {count: words.count}}),
                };
            },
            maturityTip: (bond) => {
                const redemption = one(bond.redemption);
                const per100 = redemption ? one(redemption.amount_per_100) : null;
                return {
                    title: $t('couponCalendar.tick.maturity', {values: {date: formatDay(bond.maturity_date)}}),
                    rows: [[$t('couponCalendar.tick.redemption'), per100 === null ? $t('couponCalendar.tick.notKnown') : formatPer100(per100)]],
                };
            },
        };
    });
    const lanes = $derived(mineLanes(calendar, rowIds, texts));

    const cell = (column: PortfolioCouponsColumn) => (row: MineRow) => ({type: 'custom' as const, component: PortfolioCouponsCell, props: {row, column, referenceIsToday}});
    const columns: ColumnDef<MineRow>[] = $derived([
        {id: 'date', header: () => $t('couponCalendar.columns.date'), type: 'custom', sortable: false, filterable: false, minWidth: 130, cell: cell('date')},
        {id: 'days', header: () => $t('couponCalendar.columns.days'), type: 'custom', sortable: false, filterable: false, cell: cell('days')},
        {id: 'bond', header: () => $t('couponCalendar.mine.columns.bond'), type: 'custom', sortable: false, filterable: false, minWidth: 140, cell: cell('bond')},
        {id: 'per100', header: () => $t('couponCalendar.columns.per100'), type: 'custom', sortable: false, filterable: false, align: 'right', cell: cell('per100')},
        {id: 'nominal', header: () => $t('couponCalendar.mine.columns.nominal'), type: 'custom', sortable: false, filterable: false, align: 'right', cell: cell('nominal')},
        {id: 'expected', header: () => $t('couponCalendar.mine.columns.expected'), type: 'custom', sortable: false, filterable: false, align: 'right', cell: cell('expected')},
        {id: 'collected', header: () => $t('couponCalendar.mine.columns.collected'), type: 'custom', sortable: false, filterable: false, align: 'right', cell: cell('collected')},
        {id: 'state', header: () => $t('couponCalendar.columns.state'), type: 'custom', sortable: false, filterable: false, cell: cell('state')},
    ]);

    const amountsMissing = $derived((calendar.bonds ?? []).filter((bond: PortfolioCouponBond) => (bond.amounts_missing ?? []).length > 0));
    const fxPairs = $derived(calendar.missing_fx_pairs ?? []);
    const withoutCalendar = $derived(calendar.without_calendar ?? []);
    const unmatched = $derived(calendar.unmatched_income ?? 0);
</script>

<section class="flex min-w-0 flex-col gap-3 rounded-xl border border-lf-subtle bg-lf-card p-4 text-lf-primary shadow-sm shadow-lf-shadow-card" data-testid={testId} data-form={form} data-selected={selected.join(',')} data-month={month ?? ''}>
    <div class="flex flex-wrap items-center justify-between gap-2">
        <div class="flex items-center gap-2 text-lf-secondary">
            <HandCoins size={20} />
            <h2 class="font-semibold">{$t('couponCalendar.mine.title')}</h2>
        </div>
        <ViewModeToggle
            bind:mode={form}
            {storageKey}
            compact
            showLabels
            groupLabel={$t('couponCalendar.mine.form.label')}
            testId="portfolio-coupons-form"
            options={[
                {value: 'months', icon: ChartColumn, label: $t('couponCalendar.mine.form.months'), testId: 'portfolio-coupons-form-months'},
                {value: 'bonds', icon: ChartGantt, label: $t('couponCalendar.mine.form.bonds'), testId: 'portfolio-coupons-form-bonds'},
            ]}
        />
    </div>

    {#if !referenceIsToday}
        <p class="text-xs text-lf-secondary" data-testid="portfolio-coupons-ref-note">{$t('couponCalendar.mine.refNote', {values: {date: formatDay(calendar.period_to)}})}</p>
    {/if}

    <div class="flex flex-wrap items-start gap-x-8 gap-y-2">
        <div class="flex flex-col" data-testid="portfolio-coupons-collected">
            <span class="text-xs text-lf-muted">{$t('couponCalendar.mine.collected')}</span>
            <span class="text-lg font-semibold tabular-nums"><CurrencyAmount amount={Number(calendar.period_collected.gross)} code={calendar.currency} options={{sensitivity: 'personal'}} /></span>
            {#if notRecorded > 0}<span class="text-xs text-lf-warning">{$t('couponCalendar.mine.notRecordedCount', {values: {count: notRecorded}})}</span>{/if}
        </div>
        <div class="flex flex-col" data-testid="portfolio-coupons-next12" data-unknown={calendar.next_12_months.unknown}>
            <span class="text-xs text-lf-muted">{$t('couponCalendar.mine.next12')}</span>
            <span class="text-lg font-semibold tabular-nums"><CurrencyAmount amount={Number(calendar.next_12_months.expected)} code={calendar.currency} options={{sensitivity: 'personal'}} /></span>
            {#if Number(calendar.next_12_months.collected) > 0}
                <span class="text-xs text-lf-secondary">{$t('couponCalendar.mine.alreadyCollected')} <CurrencyAmount amount={Number(calendar.next_12_months.collected)} code={calendar.currency} options={{sensitivity: 'personal'}} /></span>
            {/if}
            {#if calendar.next_12_months.unknown > 0}<span class="text-xs text-lf-secondary">{$t('couponCalendar.mine.toBeFixedCount', {values: {count: calendar.next_12_months.unknown}})}</span>{/if}
        </div>
        {#if next}
            {@const words = daysWords(next.daysFromReference, referenceIsToday)}
            <div class="flex flex-col" data-testid="portfolio-coupons-next" data-day={next.payDate} data-asset={next.assetId}>
                <span class="text-xs text-lf-muted">{$t('couponCalendar.next')}</span>
                <span class="text-lg font-semibold">{formatDay(next.payDate)} <span class="text-sm font-normal text-lf-secondary">{$t(words.key, {values: {count: words.count}})}</span></span>
                <span class="text-xs text-lf-secondary">{next.bondName}</span>
            </div>
        {/if}
    </div>

    {#if form === 'bonds'}
        <TimelineLanesChart {lanes} start={axis.start} end={axis.end} today={calendar.today} period={axis.period} periodBand={true} {selected} open={axis.open} onpick={pickTick} nameWidth={140} testId="portfolio-coupons-lanes" />
        <ul class="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-lf-muted" data-testid="portfolio-coupons-legend">
            <li class="inline-flex items-center gap-1"><span class="inline-block h-3 w-[3px] bg-lf-cat-stock" aria-hidden="true"></span>{$t('couponCalendar.mine.state.collected')}</li>
            <li class="inline-flex items-center gap-1"><span class="inline-block h-3 w-1.5 rounded-sm border border-lf-cat-stock" aria-hidden="true"></span>{$t('couponCalendar.mine.state.expected')}</li>
            <li class="inline-flex items-center gap-1"><span class="inline-block h-3 w-[3px] bg-current text-lf-warning" aria-hidden="true"></span>{$t('couponCalendar.mine.legend.notRecorded')}</li>
            <li class="inline-flex items-center gap-1"><span class="inline-block h-3 w-0.5 bg-current text-lf-secondary" aria-hidden="true"></span>{$t('couponCalendar.legend.unknown')}</li>
            <li class="inline-flex items-center gap-1"><span class="inline-block h-2 w-4 rounded-sm bg-lf-input" aria-hidden="true"></span>{$t('couponCalendar.mine.legend.held')}</li>
            <li class="inline-flex items-center gap-1"><span class="inline-block h-4 w-[3px] bg-current text-lf-primary" aria-hidden="true"></span>{$t('couponCalendar.legend.maturity')}</li>
            {#if rows.length > 0}<li class="italic">{$t('couponCalendar.mine.legend.clickTick')}</li>{/if}
        </ul>
    {:else}
        <CouponMonthBars {bars} currency={calendar.currency} selected={month} open={barsOpen} onpick={pickMonth} testId="portfolio-coupons-bars" />
        <ul class="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-lf-muted" data-testid="portfolio-coupons-legend">
            <li class="inline-flex items-center gap-1"><span class="inline-block h-2.5 w-2.5 rounded-sm bg-lf-cat-stock" aria-hidden="true"></span>{$t('couponCalendar.mine.legend.collected')}</li>
            <li class="inline-flex items-center gap-1"><span class="inline-block h-2.5 w-2.5 rounded-sm border border-lf-cat-stock" aria-hidden="true"></span>{$t('couponCalendar.mine.legend.expected')}</li>
            <li class="inline-flex items-center gap-1"><span class="inline-block h-2.5 w-2.5 rounded-sm border border-dashed border-lf-cat-stock" aria-hidden="true"></span>{$t('couponCalendar.mine.legend.unknown')}</li>
            {#if rows.length > 0}<li class="italic">{$t('couponCalendar.mine.legend.clickMonth')}</li>{/if}
        </ul>
    {/if}

    {#if rows.length > 0}
        <h3 class="text-sm font-semibold text-lf-secondary">{$t('couponCalendar.mine.tableTitle', {values: {date: formatDay(tableFrom)}})}</h3>
        <div class="min-w-0" data-testid="portfolio-coupons-table">
            <DataTable
                bind:this={table}
                data={rows}
                {columns}
                getRowId={(row) => row.id}
                storageKey="portfolio-coupons-table"
                tableLayout="auto"
                selectionMode="single"
                selectedRowId={chosen}
                onRowClick={(row) => pickRow(row.id)}
                focusableRows
                highlightedRowIds={selected.length > 1 ? selected : undefined}
                enableSorting={false}
                enableColumnFilters={false}
                enableColumnVisibility={false}
                defaultPageSize={10}
            />
        </div>
    {/if}

    {#if withoutCalendar.length > 0 || amountsMissing.length > 0 || unmatched > 0 || fxPairs.length > 0}
        <ul class="flex flex-col gap-1 text-sm text-lf-secondary">
            {#each withoutCalendar as bond (bond.asset_id)}
                <li class="flex flex-wrap items-center gap-1" data-testid="portfolio-coupons-without-{bond.asset_id}" data-missing={bond.missing.join(',')}>
                    <TriangleAlert size={14} class="shrink-0 text-lf-warning" aria-hidden="true" />
                    <span><b class="text-lf-primary">{bond.name}</b>: {$t('couponCalendar.mine.without', {values: {missing: voices(bond.missing)}})}</span>
                    <a class="inline-flex items-center gap-1 text-lf-link hover:underline focus-visible:outline-lf-focus" href="/assets/{bond.asset_id}?tab=profile" data-testid="portfolio-coupons-profile-link-{bond.asset_id}"
                        >{$t('couponCalendar.mine.profileLink')}<ExternalLink size={12} aria-hidden="true" /></a
                    >
                </li>
            {/each}
            {#each amountsMissing as bond (bond.asset_id)}
                <li class="flex flex-wrap items-center gap-1" data-testid="portfolio-coupons-amounts-missing-{bond.asset_id}" data-missing={(bond.amounts_missing ?? []).join(',')}>
                    <TriangleAlert size={14} class="shrink-0 text-lf-warning" aria-hidden="true" />
                    <span><b class="text-lf-primary">{bond.name}</b>: {$t('couponCalendar.mine.amountsMissing', {values: {missing: voices(bond.amounts_missing ?? [])}})}</span>
                    <a class="inline-flex items-center gap-1 text-lf-link hover:underline focus-visible:outline-lf-focus" href="/assets/{bond.asset_id}?tab=profile" data-testid="portfolio-coupons-profile-link-{bond.asset_id}"
                        >{$t('couponCalendar.mine.profileLink')}<ExternalLink size={12} aria-hidden="true" /></a
                    >
                </li>
            {/each}
            {#if unmatched > 0}
                <li class="flex items-center gap-1" data-testid="portfolio-coupons-unmatched" data-count={unmatched}><TriangleAlert size={14} class="shrink-0 text-lf-warning" aria-hidden="true" />{$t('couponCalendar.mine.unmatched', {values: {count: unmatched}})}</li>
            {/if}
            {#if fxPairs.length > 0}
                <li class="flex items-center gap-1" data-testid="portfolio-coupons-fx-missing" data-pairs={fxPairs.join(',')}><TriangleAlert size={14} class="shrink-0 text-lf-warning" aria-hidden="true" />{$t('couponCalendar.mine.fxMissing', {values: {pairs: fxPairs.join(', ')}})}</li>
            {/if}
        </ul>
    {/if}
</section>
