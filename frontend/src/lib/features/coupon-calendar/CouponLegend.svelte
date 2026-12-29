<!--
  CouponLegend — the legend under the coupon charts: every sign of the drawing with its word (but the
  track of the asset's profile, which has none: GR-D38). The signs of «Per mese» are the
  pieces of `CouponMonthBars`; those of «Per obbligazione» and of the asset's profile are the capsules, the flag, the dot and
  the track of `TimelineLanesChart`. Drawn in HTML with the same colours, edges, hatch and symbols.

  Pattern: Svelte 5 Runes, Tailwind CSS 4, colour roles only.
-->
<script lang="ts">
    import {Check, Flag} from 'lucide-svelte';

    import {_ as t} from '$lib/i18n';
    import {expectedBackground} from '$lib/theme/expectedTint';
    import {hatchBackground, missingHatchOfRole} from '$lib/theme/missingHatch';

    interface Props {
        /** `months` and `bonds`: the holder's two forms; `profile`: the calendar of the asset's profile. */
        form: 'months' | 'bonds' | 'profile';
        /** The rows the chart can choose: with none, the hint about the click is left out. */
        clickable?: boolean;
        testId?: string;
    }

    let {form, clickable = true, testId = 'portfolio-coupons-legend'}: Props = $props();

    const ENTRY = 'inline-flex items-center gap-1.5';
    const PIECE = 'inline-flex h-3.5 w-4 shrink-0 items-center justify-center rounded text-[11px] leading-none font-extrabold';
    const CAPSULE = 'inline-flex h-4 w-[18px] shrink-0 items-center justify-center rounded-full text-[11px] leading-none font-extrabold';
    const HATCH = hatchBackground(missingHatchOfRole('--lf-cat-stock'));
    const EXPECTED = expectedBackground('--lf-cat-stock');
</script>

<ul class="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-lf-muted" data-testid={testId} data-form={form}>
    {#if form === 'months'}
        <li class={ENTRY} data-testid="{testId}-collected"><span class="{PIECE} bg-lf-cat-stock" aria-hidden="true"></span>{$t('couponCalendar.mine.legend.collected')}</li>
        <li class={ENTRY} data-testid="{testId}-notRecorded"><span class="{PIECE} border-[1.8px] border-lf-warning bg-lf-warning-soft text-lf-warning-on-soft" aria-hidden="true">!</span>{$t('couponCalendar.mine.legend.notRecorded')}</li>
        <li class={ENTRY} data-testid="{testId}-expected"><span class="{PIECE} border-[1.8px] border-lf-cat-stock" style:background={EXPECTED} aria-hidden="true"></span>{$t('couponCalendar.mine.legend.expected')}</li>
        <li class={ENTRY} data-testid="{testId}-unknown">
            <span class="{PIECE} border-[1.8px] border-dashed border-lf-cat-stock" style:background={HATCH} aria-hidden="true"><span class="rounded-full bg-lf-card px-0.5 text-lf-cat-stock">?</span></span>{$t('couponCalendar.mine.legend.unknown')}
        </li>
        {#if clickable}<li class="italic">{$t('couponCalendar.mine.legend.clickMonth')}</li>{/if}
    {:else}
        {#if form === 'bonds'}
            <li class={ENTRY} data-testid="{testId}-collected">
                <span class="{CAPSULE} bg-lf-cat-stock text-lf-on-status" aria-hidden="true"><Check size={11} strokeWidth={3} /></span>{$t('couponCalendar.mine.state.collected')}
            </li>
        {:else}
            <li class={ENTRY} data-testid="{testId}-paid"><span class="{CAPSULE} bg-current text-lf-muted" aria-hidden="true"></span>{$t('couponCalendar.legend.paid')}</li>
        {/if}
        <li class={ENTRY} data-testid="{testId}-expected">
            <span class="{CAPSULE} border-2 border-lf-cat-stock" style:background={EXPECTED} aria-hidden="true"><span class="h-1 w-1 rounded-full bg-lf-cat-stock"></span></span>{$t(form === 'bonds' ? 'couponCalendar.mine.state.expected' : 'couponCalendar.state.expected')}
        </li>
        {#if form === 'bonds'}
            <li class={ENTRY} data-testid="{testId}-notRecorded"><span class="{CAPSULE} bg-lf-warning text-lf-on-status" aria-hidden="true">!</span>{$t('couponCalendar.mine.state.notRecorded')}</li>
        {/if}
        <li class={ENTRY} data-testid="{testId}-unknown"><span class="{CAPSULE} border-2 border-dashed border-lf-cat-stock bg-lf-card text-lf-cat-stock" aria-hidden="true">?</span>{$t('couponCalendar.toBeFixed')}</li>
        <li class={ENTRY} data-testid="{testId}-maturity">
            <Flag size={14} class="shrink-0 fill-current text-lf-primary" aria-hidden="true" />{$t('couponCalendar.legend.maturity')}
        </li>
        {#if form === 'bonds'}
            <li class={ENTRY} data-testid="{testId}-held"><span class="inline-block h-3 w-6 shrink-0 rounded-full border-[1.6px] border-lf-track-line bg-lf-track" aria-hidden="true"></span>{$t('couponCalendar.mine.legend.held')}</li>
            <li class={ENTRY} data-testid="{testId}-notHeld"><span class="inline-block h-1.5 w-1.5 shrink-0 rounded-full bg-current text-lf-muted" aria-hidden="true"></span>{$t('couponCalendar.mine.legend.notHeld')}</li>
        {:else}
            <li class="{ENTRY} lowercase" data-testid="{testId}-period"><span class="inline-block h-3 w-5 shrink-0 rounded-sm border border-dashed border-lf-period-line bg-lf-period" aria-hidden="true"></span>{$t('couponCalendar.legend.period')}</li>
        {/if}
        {#if clickable}<li class="italic">{$t(form === 'bonds' ? 'couponCalendar.mine.legend.clickTick' : 'couponCalendar.legend.click')}</li>{/if}
    {/if}
</ul>
