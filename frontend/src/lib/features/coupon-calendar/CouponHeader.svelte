<!--
  CouponHeader — the two boxes on top of the holder's coupon calendar (lot GR-7b, drawing K-B): what came in and what is
  expected, with the bar of the two; the next payment beside them.

  - One figure leads, «Incassato nel periodo»; the others are a step smaller.
  - The bar: full = collected in the period; tinted = expected in the 12 months after it, with the part already collected full
    **inside** it (PF-D64), never beside it; hatched, of a fixed width = something is still to be fixed. No bar when all is
    zero. What it draws is said in its accessible name.
  - The pills count the coupons not recorded and those still to be fixed.
  - The next payment names one bond and its gross amount in the bond's currency; the others of the same day are counted,
    never added (GR-D21).
  - The boxes stand side by side from 680 px of the card's own width, not of the window's.

  Pattern: Svelte 5 Runes, Tailwind CSS 4, colour roles only.
-->
<script lang="ts">
    import {_ as t} from '$lib/i18n';
    import CurrencyAmount from '$lib/components/ui/display/CurrencyAmount.svelte';
    import {isPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
    import {uiLocale} from '$lib/stores/app/uiLocale';
    import {expectedBackground} from '$lib/theme/expectedTint';
    import {hatchBackground, missingHatchOfRole} from '$lib/theme/missingHatch';
    import {formatCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
    import {formatDay} from '$lib/utils/core/formatAxisDate';
    import {daysWords} from './couponCalendar';
    import {headerBar, nextPayment} from './couponHeader';
    import type {MineRow, PortfolioCouponCalendar} from './portfolioCoupons';

    interface Props {
        calendar: PortfolioCouponCalendar;
        /** The rows of the card's table (`mineRows`). */
        rows: readonly MineRow[];
    }

    let {calendar, rows}: Props = $props();

    const PERSONAL = {sensitivity: 'personal'} as const;
    const PILL = 'inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-xs font-semibold';
    const HATCH = hatchBackground(missingHatchOfRole('--lf-cat-stock'));
    const EXPECTED = expectedBackground('--lf-cat-stock');

    const next12 = $derived(calendar.next_12_months);
    const bar = $derived(headerBar(calendar));
    const next = $derived(nextPayment(rows, calendar.today));
    const nextWords = $derived(next ? daysWords(next.row.daysFromReference, calendar.period_to === calendar.today) : null);
    /** Rows of the period not recorded: a past payment day with no income found. */
    const notRecorded = $derived(rows.filter((row) => row.state === 'notRecorded' && row.payDate <= calendar.period_to).length);

    /** The bar in words, with the texts of the figures beside it. */
    const barWords = $derived.by(() => {
        void isPrivacyEnabled();
        void uiLocale();
        const money = (amount: string) => formatCurrencyAmountPlain(Number(amount), calendar.currency, PERSONAL);
        const row = (label: string, amount: string) => $t('couponCalendar.mine.tip.row', {values: {label, value: money(amount)}});
        return [
            row($t('couponCalendar.mine.collected'), calendar.period_collected.gross),
            row($t('couponCalendar.mine.next12'), next12.expected),
            ...(Number(next12.collected) > 0 ? [`${$t('couponCalendar.mine.alreadyCollected')} ${money(next12.collected)}`] : []),
            ...(notRecorded > 0 ? [$t('couponCalendar.mine.notRecordedCount', {values: {count: notRecorded}})] : []),
            ...(next12.unknown > 0 ? [$t('couponCalendar.mine.toBeFixedCount', {values: {count: next12.unknown}})] : []),
        ].join('. ');
    });
</script>

<div class="@container">
    <div class="grid gap-2.5 {next ? '@min-[680px]:grid-cols-[minmax(0,1.75fr)_minmax(0,1fr)]' : ''}">
        <div class="min-w-0 rounded-[10px] border border-lf-subtle bg-lf-panel p-3">
            <div class="flex flex-wrap items-end gap-x-7 gap-y-1">
                <div data-testid="portfolio-coupons-collected">
                    <div class="text-xs text-lf-secondary">{$t('couponCalendar.mine.collected')}</div>
                    <div class="text-[21px] font-extrabold tabular-nums"><CurrencyAmount amount={Number(calendar.period_collected.gross)} code={calendar.currency} options={PERSONAL} /></div>
                </div>
                <div data-testid="portfolio-coupons-next12" data-unknown={next12.unknown}>
                    <div class="text-xs text-lf-secondary">{$t('couponCalendar.mine.next12')}</div>
                    <div class="text-[17px] font-extrabold tabular-nums"><CurrencyAmount amount={Number(next12.expected)} code={calendar.currency} options={PERSONAL} /></div>
                    {#if Number(next12.collected) > 0}
                        <div class="text-xs text-lf-secondary">{$t('couponCalendar.mine.alreadyCollected')} <CurrencyAmount amount={Number(next12.collected)} code={calendar.currency} options={PERSONAL} /></div>
                    {/if}
                </div>
            </div>

            {#if bar}
                <div class="mt-2.5 flex h-2.5 gap-0.5 overflow-hidden rounded-full bg-lf-card" role="img" aria-label={barWords} data-testid="portfolio-coupons-bar">
                    {#if bar.collected > 0}
                        <span class="block min-w-1.5 bg-lf-cat-stock" style:flex="{bar.collected} 1 0" data-testid="portfolio-coupons-bar-collected"></span>
                    {/if}
                    {#if bar.expected > 0}
                        <span class="block min-w-1.5 overflow-hidden border-[1.5px] border-lf-cat-stock" style:background={EXPECTED} style:flex="{bar.expected} 1 0" data-testid="portfolio-coupons-bar-expected">
                            {#if bar.already > 0}
                                <span class="block h-full bg-lf-cat-stock" style:width="{bar.already * 100}%" data-testid="portfolio-coupons-bar-already" data-share={bar.already.toFixed(3)}></span>
                            {/if}
                        </span>
                    {/if}
                    {#if bar.unknown > 0}
                        <span class="block w-6.5 flex-none border-[1.5px] border-dashed border-lf-cat-stock" style:background={HATCH} data-testid="portfolio-coupons-bar-unknown"></span>
                    {/if}
                </div>
                <!-- Not tied to the pieces' widths: with many years beside 12 months a word would not fit under its piece. -->
                <div class="mt-1 flex flex-wrap justify-between gap-x-3 text-xs text-lf-secondary" aria-hidden="true">
                    {#if bar.collected > 0}<span>{$t('couponCalendar.mine.bar.period')}</span>{/if}
                    {#if bar.expected > 0}<span>{$t('couponCalendar.mine.bar.next12')}</span>{/if}
                    {#if bar.unknown > 0}<span>{$t('couponCalendar.toBeFixed')}</span>{/if}
                </div>
            {/if}

            {#if notRecorded > 0 || next12.unknown > 0}
                <div class="mt-2 flex flex-wrap gap-1.5">
                    {#if notRecorded > 0}
                        <span class="{PILL} border-lf-warning-line bg-lf-warning-soft text-lf-warning-on-soft" data-testid="portfolio-coupons-not-recorded" data-count={notRecorded}><span aria-hidden="true">!</span>{$t('couponCalendar.mine.notRecordedCount', {values: {count: notRecorded}})}</span>
                    {/if}
                    {#if next12.unknown > 0}
                        <span class="{PILL} border-transparent bg-lf-cat-stock-soft text-lf-cat-stock-on-soft" data-testid="portfolio-coupons-to-be-fixed" data-count={next12.unknown}><span aria-hidden="true">?</span>{$t('couponCalendar.mine.toBeFixedCount', {values: {count: next12.unknown}})}</span>
                    {/if}
                </div>
            {/if}
        </div>

        {#if next && nextWords}
            <div class="min-w-0 rounded-[10px] border border-l-4 border-lf-subtle border-l-lf-cat-stock bg-lf-panel p-3" data-testid="portfolio-coupons-next" data-day={next.row.payDate} data-asset={next.row.assetId}>
                <div class="flex flex-wrap items-center justify-between gap-2">
                    <span class="text-xs text-lf-secondary">{$t('couponCalendar.next')}</span>
                    <span class="{PILL} border-lf-info-line bg-lf-info-soft text-lf-info-on-soft">{$t(nextWords.key, {values: {count: nextWords.count}})}</span>
                </div>
                <div class="my-1 text-lg font-extrabold">{formatDay(next.row.payDate)}</div>
                <div class="text-sm">
                    <b class="break-words">{next.row.bondName}</b> ·
                    <span class="whitespace-nowrap" data-testid="portfolio-coupons-next-amount" data-amount={next.unknown ?? 'known'}>
                        {#if next.amount !== null}
                            <CurrencyAmount amount={Number(next.amount)} code={next.row.currency} options={PERSONAL} /> {$t('couponCalendar.mine.gross')}
                        {:else}
                            {$t(next.unknown === 'toBeFixed' ? 'couponCalendar.toBeFixed' : 'couponCalendar.mine.amountNotKnown')}
                        {/if}
                    </span>
                </div>
                {#if next.others > 0}
                    <div class="text-xs text-lf-secondary" data-testid="portfolio-coupons-next-others" data-count={next.others}>{$t('couponCalendar.mine.moreBonds', {values: {count: next.others}})}</div>
                {/if}
            </div>
        {/if}
    </div>
</div>
