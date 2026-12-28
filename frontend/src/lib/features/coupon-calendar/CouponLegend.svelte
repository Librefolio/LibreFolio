<!--
  CouponLegend — the legend under the two forms of the holder's coupon calendar: every sign of the drawing with its word. The
  signs of «Per mese» are the pieces of `CouponMonthBars`, drawn in HTML with the same colours, edges, hatch and symbols.

  Pattern: Svelte 5 Runes, Tailwind CSS 4, colour roles only.
-->
<script lang="ts">
    import {_ as t} from '$lib/i18n';
    import {hatchBackground, missingHatchOfRole} from '$lib/theme/missingHatch';

    interface Props {
        form: 'months' | 'bonds';
        /** The rows the chart can choose: with none, the hint about the click is left out. */
        clickable?: boolean;
    }

    let {form, clickable = true}: Props = $props();

    const ENTRY = 'inline-flex items-center gap-1.5';
    const PIECE = 'inline-flex h-3.5 w-4 shrink-0 items-center justify-center rounded text-[11px] leading-none font-extrabold';
    const HATCH = hatchBackground(missingHatchOfRole('--lf-cat-stock'));
</script>

<ul class="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-lf-muted" data-testid="portfolio-coupons-legend" data-form={form}>
    {#if form === 'months'}
        <li class={ENTRY} data-testid="portfolio-coupons-legend-collected"><span class="{PIECE} bg-lf-cat-stock" aria-hidden="true"></span>{$t('couponCalendar.mine.legend.collected')}</li>
        <li class={ENTRY} data-testid="portfolio-coupons-legend-notRecorded">
            <span class="{PIECE} border-[1.8px] border-lf-warning bg-lf-warning-soft text-lf-warning-on-soft" aria-hidden="true">!</span>{$t('couponCalendar.mine.legend.notRecorded')}
        </li>
        <li class={ENTRY} data-testid="portfolio-coupons-legend-expected"><span class="{PIECE} border-[1.8px] border-lf-cat-stock bg-lf-cat-stock-soft" aria-hidden="true"></span>{$t('couponCalendar.mine.legend.expected')}</li>
        <li class={ENTRY} data-testid="portfolio-coupons-legend-unknown">
            <span class="{PIECE} border-[1.8px] border-dashed border-lf-cat-stock" style:background={HATCH} aria-hidden="true"><span class="rounded-full bg-lf-card px-0.5 text-lf-cat-stock">?</span></span>{$t('couponCalendar.mine.legend.unknown')}
        </li>
        {#if clickable}<li class="italic">{$t('couponCalendar.mine.legend.clickMonth')}</li>{/if}
    {:else}
        <li class="inline-flex items-center gap-1"><span class="inline-block h-3 w-[3px] bg-lf-cat-stock" aria-hidden="true"></span>{$t('couponCalendar.mine.state.collected')}</li>
        <li class="inline-flex items-center gap-1"><span class="inline-block h-3 w-1.5 rounded-sm border border-lf-cat-stock" aria-hidden="true"></span>{$t('couponCalendar.mine.state.expected')}</li>
        <li class="inline-flex items-center gap-1"><span class="inline-block h-3 w-[3px] bg-current text-lf-warning" aria-hidden="true"></span>{$t('couponCalendar.mine.state.notRecorded')}</li>
        <li class="inline-flex items-center gap-1"><span class="inline-block h-3 w-0.5 bg-current text-lf-secondary" aria-hidden="true"></span>{$t('couponCalendar.toBeFixed')}</li>
        <li class="inline-flex items-center gap-1"><span class="inline-block h-2 w-4 rounded-sm bg-lf-input" aria-hidden="true"></span>{$t('couponCalendar.mine.legend.held')}</li>
        <li class="inline-flex items-center gap-1"><span class="inline-block h-4 w-[3px] bg-current text-lf-primary" aria-hidden="true"></span>{$t('couponCalendar.legend.maturity')}</li>
        {#if clickable}<li class="italic">{$t('couponCalendar.mine.legend.clickTick')}</li>{/if}
    {/if}
</ul>
