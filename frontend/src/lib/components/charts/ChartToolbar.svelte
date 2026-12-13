<!--
  ChartToolbar — Toolbar for chart type and view mode selection.
  Note: Measure mode is always-on (3-click cycle), no toggle button needed.
  85 BTN-3: two `ButtonGroup`s of `pressed` Buttons, named in the user's language.
-->
<script lang="ts">
    import Button from '$lib/components/ui/button/Button.svelte';
    import ButtonGroup from '$lib/components/ui/button/ButtonGroup.svelte';
    import {_ as t} from '$lib/i18n';

    // =========================================================================
    // Types
    // =========================================================================

    export type ChartType = 'line' | 'candlestick';
    export type ViewMode = 'absolute' | 'percentage';

    interface Props {
        chartType?: ChartType;
        viewMode?: ViewMode;
        onChartTypeChange?: (type: ChartType) => void;
        onViewModeChange?: (mode: ViewMode) => void;
        /** Disable candlestick option (e.g., when stub not yet implemented) */
        disableCandlestick?: boolean;
    }

    let {chartType = 'line', viewMode = 'absolute', onChartTypeChange, onViewModeChange, disableCandlestick = false}: Props = $props();
</script>

<div class="flex flex-wrap items-center gap-2 text-sm text-lf-primary">
    <!-- Chart Type Toggle -->
    <ButtonGroup label={$t('chart.typeGroup')}>
        <Button label={$t('chart.typeLine')} shortLabel={$t('chart.typeLineShort')} pressed={chartType === 'line'} onclick={() => onChartTypeChange?.('line')} data-testid="chart-type-line" />
        <Button label={$t('chart.typeCandlestick')} shortLabel={$t('chart.typeCandlestickShort')} pressed={chartType === 'candlestick'} disabled={disableCandlestick} onclick={() => onChartTypeChange?.('candlestick')} data-testid="chart-type-candlestick" />
    </ButtonGroup>

    <!-- Divider -->
    <div class="w-px h-6 bg-lf-subtle hidden sm:block"></div>

    <!-- View Mode Toggle -->
    <ButtonGroup label={$t('chart.viewGroup')}>
        <Button label={$t('chart.showAbsolute')} shortLabel={$t('chart.viewAbsoluteShort')} pressed={viewMode === 'absolute'} onclick={() => onViewModeChange?.('absolute')} />
        <Button label={$t('chart.showPercentage')} shortLabel={$t('chart.viewPercentageShort')} pressed={viewMode === 'percentage'} onclick={() => onViewModeChange?.('percentage')} />
    </ButtonGroup>
</div>
