<!--
  PortfolioCouponsCard — «Calendario delle cedole» at the bottom of the «Panoramica» of the Dashboard and of a broker's page
  (plan PF, PF-C6): the holder's coupons from the report's `coupon_calendar` section.

  - Two forms and a switch: «Per mese» (the bars, `CouponMonthBars`) and «Per obbligazione» (the lanes,
    `TimelineLanesChart`); it opens on «Per mese» and remembers the choice in the browser, per user (`storageKey`).
  - A summary (PF-D36, PF-D48), `CouponHeader`; the signs of the chart in words, `CouponLegend`. Words and figures from «a»,
    states from today (PF-D40); when «a» is not today a line says so.
  - The table of the payment days from «da» (`DataTable`), open on the page of «next»: date (with the «next» pill), days,
    bond, per 100 (its parts), your nominal, expected gross, collected (the net under it when taxes are linked), state.
  - A click on a row (or Enter on it) opens the asset on its profile tab.
  - One selection, made on the charts: a month chosen on the bars highlights all its rows, a tick on the lanes its row; a
    second click, or a click on nothing, chooses nothing. It publishes it on the root: `data-selected` (row ids, joined by a
    comma) and `data-month` (the month key).
  - Under the table, in words: the bonds without a calendar (what their profile lacks, a link to it), the bonds whose
    amounts «per te» cannot be counted (PF-D45, PF-D54, PF-C8), incomes that found no coupon (PF-D34), the exchange rates missing.
  - Personal amounts through the money formatters (`personal`), the nominal through `maskableQuantity`; per 100 is public.

  Pattern: Svelte 5 Runes, Tailwind CSS 4, colour roles only.
-->
<script lang="ts">
    import {tick} from 'svelte';
    import {goto} from '$app/navigation';
    import {ChartColumn, ChartGantt, ExternalLink, HandCoins, TriangleAlert} from 'lucide-svelte';
    import {_ as t} from '$lib/i18n';
    import TimelineLanesChart from '$lib/components/charts/TimelineLanesChart.svelte';
    import type {TimelineTip} from '$lib/components/charts/timelineLanes';
    import {type ColumnDef, DataTable} from '$lib/components/table';
    import ViewModeToggle from '$lib/components/ui/ViewModeToggle.svelte';
    import {isPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
    import {uiLocale} from '$lib/stores/app/uiLocale';
    import {ensureAssetsLoaded} from '$lib/stores/reference/assetStore';
    import {formatCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
    import {formatDay} from '$lib/utils/core/formatAxisDate';
    import {maskableQuantity} from '$lib/utils/privacy/maskable';
    import {daysWords, inPeriod, periodRowClass} from './couponCalendar';
    import {formatPer100} from './couponFormat';
    import CouponHeader from './CouponHeader.svelte';
    import {nextPayment} from './couponHeader';
    import CouponLegend from './CouponLegend.svelte';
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
    const next = $derived(nextPayment(rows, calendar.today));
    const referenceIsToday = $derived(calendar.period_to === calendar.today);
    const bars = $derived(monthBars(calendar));
    const barsOpen = $derived(barsWindow(bars, calendar));
    const axis = $derived(mineAxis(calendar));
    const tableFrom = $derived(one(calendar.period_from) ?? axis.start);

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

    // The rows' icons come from the asset catalogue, which the page may not have asked for yet.
    $effect(() => {
        if (rows.length > 0) void ensureAssetsLoaded();
    });

    function goTo(id: string | undefined): void {
        if (id) void tick().then(() => table?.navigateToRowId(id, {scroll: false, highlight: false}));
    }

    function openAsset(assetId: number): void {
        void goto(`/assets/${assetId}?tab=profile`);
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

    // The table opens on the page of «next», and goes back to it only when «next» is another row: a new answer of the same
    // report (a refresh in the background) leaves it on the page the user moved to.
    const nextId = $derived(next?.row.id ?? null);
    $effect(() => {
        if (table && nextId) goTo(nextId);
    });

    function money(amount: string | null | undefined, code: string): string {
        return amount === null || amount === undefined ? '—' : formatCurrencyAmountPlain(Number(amount), code, {sensitivity: 'personal'});
    }

    /** What is missing that is no voice of the profile by its own name: the quantity as a nominal (PF-D54), and the interest
     *  start date when only the loyalty bonus lacks it (PF-C8). */
    const OWN_WORDS: Record<string, string> = {nominal: 'couponCalendar.mine.nominalVoice', loyalty_interest_start: 'couponCalendar.mine.loyaltyStartVoice'};

    function voices(keys: readonly string[]): string {
        return keys.map((key) => $t(OWN_WORDS[key] ?? `assets.profile.voices.${key}`)).join(', ');
    }

    /** Why amounts «per te» are missing. With only the bonus's interest start missing the coupons are counted, so the line
     *  speaks of the bonus alone; any other reason, or more than one, is a list of what is missing. */
    function amountsNotice(missing: readonly string[]): string {
        if (missing.length === 1 && missing[0] === 'loyalty_interest_start') return $t('couponCalendar.mine.loyaltyNotCounted');
        return $t('couponCalendar.mine.amountsMissing', {values: {missing: voices(missing)}});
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
    // Each column is as wide as what it draws (the style below), `minWidth` its floor; the table scrolls inside its card.
    // The bond's column is the exception: its name scrolls inside the floor, and takes the spare width.
    const column = (id: PortfolioCouponsColumn, header: () => string, minWidth: number, align?: 'right'): ColumnDef<MineRow> => ({id, header, type: 'custom', sortable: false, filterable: false, minWidth, align, cell: cell(id)});
    const columns: ColumnDef<MineRow>[] = $derived([
        column('date', () => $t('common.date'), 130),
        column('bond', () => $t('couponCalendar.mine.columns.bond'), 170),
        column('state', () => $t('couponCalendar.columns.state'), 100),
        column('days', () => $t('couponCalendar.columns.days'), 100),
        column('per100', () => $t('couponCalendar.columns.per100'), 100, 'right'),
        column('nominal', () => $t('couponCalendar.mine.columns.nominal'), 100, 'right'),
        column('expected', () => $t('couponCalendar.mine.columns.expected'), 110, 'right'),
        column('collected', () => $t('couponCalendar.mine.tip.collected'), 110, 'right'),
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

    <CouponHeader {calendar} {rows} />

    {#if !referenceIsToday}
        <p class="text-xs text-lf-secondary" data-testid="portfolio-coupons-ref-note">{$t('couponCalendar.mine.refNote', {values: {date: formatDay(calendar.period_to)}})}</p>
    {/if}

    {#if form === 'bonds'}
        <TimelineLanesChart {lanes} start={axis.start} end={axis.end} today={calendar.today} period={axis.period} periodBand={true} periodLabel={$t('couponCalendar.legend.period')} {selected} open={axis.open} onpick={pickTick} nameWidth={140} testId="portfolio-coupons-lanes" />
    {:else}
        <CouponMonthBars {bars} currency={calendar.currency} selected={month} open={barsOpen} reference={calendar.period_to} onpick={pickMonth} testId="portfolio-coupons-bars" />
    {/if}
    <CouponLegend form={form === 'bonds' ? 'bonds' : 'months'} clickable={rows.length > 0} />

    {#if rows.length > 0}
        <div class="flex flex-wrap items-center gap-x-4 gap-y-1">
            <h3 class="text-sm font-semibold text-lf-secondary">{$t('couponCalendar.mine.tableTitle', {values: {date: formatDay(tableFrom)}})}</h3>
            {#if rows.some(inPeriod)}
                <!-- The card opens on «Per mese», which does not draw the period: here is what the background of its rows means. -->
                <span class="inline-flex items-center gap-1.5 text-xs text-lf-muted" data-testid="portfolio-coupons-table-period"><span class="inline-block h-3 w-3 shrink-0 rounded-sm border border-lf-period-line bg-lf-period" aria-hidden="true"></span>{$t('couponCalendar.legend.period')}</span>
            {/if}
        </div>
        <div class="coupon-table min-w-0" data-testid="portfolio-coupons-table">
            <DataTable
                bind:this={table}
                data={rows}
                {columns}
                getRowId={(row) => row.id}
                getRowClass={periodRowClass}
                storageKey="portfolio-coupons-table"
                tableLayout="auto"
                enableSelection={false}
                onRowClick={(row) => openAsset(row.assetId)}
                focusableRows
                highlightedRowIds={selected}
                enableSorting={false}
                enableColumnResize={false}
                enableColumnFilters={false}
                enableColumnVisibility={false}
                defaultPageSize={10}
            />
        </div>
    {/if}

    {#if withoutCalendar.length > 0 || amountsMissing.length > 0 || unmatched > 0 || fxPairs.length > 0}
        <ul class="flex flex-col gap-1 text-sm text-lf-secondary">
            {#each withoutCalendar as bond (bond.asset_id)}
                <li class="flex items-start gap-1.5" data-testid="portfolio-coupons-without-{bond.asset_id}" data-missing={bond.missing.join(',')}>
                    <TriangleAlert size={14} class="mt-0.5 shrink-0 text-lf-warning" aria-hidden="true" />
                    <span
                        ><b class="text-lf-primary">{bond.name}</b>: {$t('couponCalendar.mine.without', {values: {missing: voices(bond.missing)}})}
                        <a class="inline-flex items-center gap-1 whitespace-nowrap text-lf-link hover:underline focus-visible:outline-lf-focus" href="/assets/{bond.asset_id}?tab=profile" data-testid="portfolio-coupons-profile-link-{bond.asset_id}"
                            >{$t('couponCalendar.mine.profileLink')}<ExternalLink size={12} aria-hidden="true" /></a
                        ></span
                    >
                </li>
            {/each}
            {#each amountsMissing as bond (bond.asset_id)}
                <li class="flex items-start gap-1.5" data-testid="portfolio-coupons-amounts-missing-{bond.asset_id}" data-missing={(bond.amounts_missing ?? []).join(',')}>
                    <TriangleAlert size={14} class="mt-0.5 shrink-0 text-lf-warning" aria-hidden="true" />
                    <span
                        ><b class="text-lf-primary">{bond.name}</b>: {amountsNotice(bond.amounts_missing ?? [])}
                        <a class="inline-flex items-center gap-1 whitespace-nowrap text-lf-link hover:underline focus-visible:outline-lf-focus" href="/assets/{bond.asset_id}?tab=profile" data-testid="portfolio-coupons-profile-link-{bond.asset_id}"
                            >{$t('couponCalendar.mine.profileLink')}<ExternalLink size={12} aria-hidden="true" /></a
                        ></span
                    >
                </li>
            {/each}
            {#if unmatched > 0}
                <li class="flex items-start gap-1.5" data-testid="portfolio-coupons-unmatched" data-count={unmatched}><TriangleAlert size={14} class="mt-0.5 shrink-0 text-lf-warning" aria-hidden="true" />{$t('couponCalendar.mine.unmatched', {values: {count: unmatched}})}</li>
            {/if}
            {#if fxPairs.length > 0}
                <li class="flex items-start gap-1.5" data-testid="portfolio-coupons-fx-missing" data-pairs={fxPairs.join(',')}><TriangleAlert size={14} class="mt-0.5 shrink-0 text-lf-warning" aria-hidden="true" />{$t('couponCalendar.mine.fxMissing', {values: {pairs: fxPairs.join(', ')}})}</li>
            {/if}
        </ul>
    {/if}
</section>

<style>
    /* A `DataTable` cell counts nothing towards its column's width (`max-width: 0`): here every column but the bond's is as
       wide as its content, in any language and for any amount, so nothing is cut on a phone. */
    .coupon-table :global(td[data-column-id]:not([data-column-id='bond'])) {
        max-width: none;
    }

    /* The spare width goes to the bond: the other columns ask for none. */
    .coupon-table :global(th[data-testid^='dt-header-']:not([data-testid='dt-header-bond'])) {
        width: 1px !important;
    }

    .coupon-table :global(th[data-testid='dt-header-bond']) {
        width: auto !important;
    }
</style>
