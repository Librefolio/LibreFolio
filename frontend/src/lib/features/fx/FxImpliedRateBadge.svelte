<!--
  The implied rate of a currency conversion («@ 0.8554») and its tooltip: the day's market rate and the spread against it
  (H2-4). The transaction form, the bulk editor's promote suggestion and the import preview draw it. Each keeps its own
  look (`chipClass`), and gets the market rate its own way.

  The rate is decimal text, never a float (DF-8h-8): from the two amounts the user types (form, Bulk) it is computed
  here, `|to| / |from|` at 15 significant digits (`computeFxConversionInfo`), every digit shown, four decimals at least;
  the import preview passes the rate its parse computed (`parsed`, from `pair_rates`), drawn compact as a table number
  (`compact`, DF-8 Q2). The whole value is in `data-rate`, and the tooltip writes it whole.
-->
<script lang="ts">
    import {Info} from 'lucide-svelte';
    import Tooltip from '$lib/components/ui/feedback/Tooltip.svelte';
    import {buildFxTooltipData, buildFxTooltipHtml, computeFxConversionInfo, type FxConversionInfo} from '$lib/features/fx/fxConversionHelper';
    import type {FxDataPoint} from '$lib/features/fx/fxStoreRegistry';
    import {t} from '$lib/i18n';
    import {formatCompactNumberHtml, formatExactQuantityPlain} from '$lib/utils/core/quantityHtml';
    import {formatCurrencyPairHtml} from '$lib/utils/currency/currencyFormat';

    interface Props {
        /** The two amounts as decimal text, as the form and the bulk editor hold them. */
        from: {code: string; amount: string};
        to: {code: string; amount: string};
        /** The rate the import's parse computed for the pair (`pair_rates`): drawn instead of one computed from the
         *  amounts; null when the parse gave none (no chip). Absent: computed from the amounts. */
        parsed?: FxConversionInfo | null;
        /** A table cell: the rate compact (DF-8 Q2), its whole value to copy. */
        compact?: boolean;
        /** The day's market rate; null or absent when there is none. */
        marketPoint: FxDataPoint | null | undefined;
        /** The market rate is still being asked for: the tooltip says so instead of «not available». */
        loading?: boolean;
        /** Called at each opening of the tooltip: a caller that fetches the rate on demand does it here. */
        onopen?: () => void;
        /** `icon`: an info icon before the rate (the form). `pair`: the currency pair before «@ rate». */
        variant: 'icon' | 'pair';
        chipClass: string;
        testId?: string;
    }

    let {from, to, parsed, compact = false, marketPoint, loading = false, onopen, variant, chipClass, testId}: Props = $props();

    let info = $derived(parsed !== undefined ? parsed : computeFxConversionInfo(from.amount, from.code, to.amount, to.code));
    let data = $derived(info ? buildFxTooltipData(info, marketPoint) : null);

    /** `Tooltip` asks this at the moment of opening, by every path (hover, click, tap, keyboard). */
    function opening(): boolean {
        onopen?.();
        return true;
    }
</script>

{#snippet rate(text: string)}
    {#if compact}{@html formatCompactNumberHtml(text)}{:else}{formatExactQuantityPlain(text, {minFraction: 4})}{/if}
{/snippet}

{#if info && data}
    <Tooltip html={buildFxTooltipHtml(data, $t, loading)} position="bottom" showIf={opening}>
        <span class="inline-flex items-center {chipClass}" data-testid={testId} data-rate={info.impliedRate}>
            {#if variant === 'icon'}<Info size={12} /><span class="font-mono">{@render rate(info.impliedRate)}</span>{:else}{@html formatCurrencyPairHtml(info.base, info.quote, 'conversion')}<span class="font-mono">@ {@render rate(info.impliedRate)}</span
                >{/if}{#if data.staleDays != null && data.staleDays > 0}<span class="text-lf-warning">⚠️</span>{/if}
        </span>
    </Tooltip>
{/if}
