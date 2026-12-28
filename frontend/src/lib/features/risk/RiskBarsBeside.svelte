<!--
  L3's yearly bars beside the risk/return chart (TJ-F9, B46): from 50 rem (800 px) of the section's own width the bars
  stand on the left and the chart on the right, 2 to 3; below, one above the other, the bars first.

  The width that counts is the section's, not the screen's: the app's sidebar takes its share. The container is named, so
  no other container around it answers for it. The tracks are `minmax(0, …)`: a canvas never holds its column wide.
-->
<script lang="ts">
    import type {Snippet} from 'svelte';
    import {SCATTER_CHART_HEIGHT} from '$lib/components/charts/scatterChartHelpers';

    interface Props {
        bars: Snippet;
        /** The chart with its title, time bar and notes; absent while its figures load, a placeholder keeps its place. */
        chart?: Snippet;
        /** The chart's height: beside it, the bars' chart is as tall (`--risk-beside-height`). */
        chartHeight?: string;
    }

    let {bars, chart, chartHeight = SCATTER_CHART_HEIGHT}: Props = $props();
</script>

<div class="@container/risk-beside" style:--risk-beside-height={chartHeight}>
    <div class="grid grid-cols-1 items-start gap-4 @[50rem]/risk-beside:grid-cols-[minmax(0,2fr)_minmax(0,3fr)] @[50rem]/risk-beside:gap-7" data-testid="risk-bars-beside">
        <div class="min-w-0">{@render bars()}</div>
        <div class="min-w-0">
            {#if chart}
                {@render chart()}
            {:else}
                <div class="w-full animate-pulse rounded-lg bg-lf-panel" style:height={chartHeight} aria-hidden="true"></div>
            {/if}
        </div>
    </div>
</div>
