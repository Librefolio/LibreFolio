<!--
  The implied rate of a currency conversion («@ 0.8554») and its tooltip: the day's market rate and the spread against it
  (H2-4). The transaction form, the bulk editor's promote suggestion and the import preview draw it. Each keeps its own
  look (`chipClass`), and gets the market rate its own way.
-->
<script lang="ts">
    import {Info} from 'lucide-svelte';
    import Tooltip from '$lib/components/ui/feedback/Tooltip.svelte';
    import {buildFxTooltipData, buildFxTooltipHtml, computeFxConversionInfo} from '$lib/features/fx/fxConversionHelper';
    import type {FxDataPoint} from '$lib/features/fx/fxStoreRegistry';
    import {t} from '$lib/i18n';
    import {formatFixed} from '$lib/utils/core/formatFixed';
    import {formatCurrencyPairHtml} from '$lib/utils/currency/currencyFormat';

    interface Props {
        from: {code: string; amount: number};
        to: {code: string; amount: number};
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

    let {from, to, marketPoint, loading = false, onopen, variant, chipClass, testId}: Props = $props();

    let info = $derived(computeFxConversionInfo(from.amount, from.code, to.amount, to.code));
    let data = $derived(info ? buildFxTooltipData(info, marketPoint) : null);

    /** `Tooltip` asks this at the moment of opening, by every path (hover, click, tap, keyboard). */
    function opening(): boolean {
        onopen?.();
        return true;
    }
</script>

{#if info && data}
    <Tooltip html={buildFxTooltipHtml(data, $t, loading)} position="bottom" showIf={opening}>
        <span class="inline-flex items-center {chipClass}" data-testid={testId}>
            {#if variant === 'icon'}<Info size={12} /><span class="font-mono">{formatFixed(info.impliedRate, 4)}</span>{:else}{@html formatCurrencyPairHtml(info.base, info.quote, 'conversion')}<span class="font-mono">@ {formatFixed(info.impliedRate, 4)}</span
                >{/if}{#if data.staleDays != null && data.staleDays > 0}<span class="text-lf-warning">⚠️</span>{/if}
        </span>
    </Tooltip>
{/if}
