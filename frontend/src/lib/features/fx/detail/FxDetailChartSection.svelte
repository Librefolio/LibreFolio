<!--
  FxDetailChartSection — the chart card of the FX pair page: `DetailChartSection` with what only this page draws (the
  attributes of the rolling return, the pair on the chart, the empty state of a pair).

  It draws what the page holds and calls back; the panels, the editor and the measure tool belong to the page.
-->
<script lang="ts">
    import type {ComponentProps} from 'svelte';
    import {_ as t} from '$lib/i18n';
    import {Pencil} from 'lucide-svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import type PriceChartFull from '$lib/components/charts/PriceChartFull.svelte';
    import type ChartAestheticsSection from '$lib/components/charts/ChartAestheticsSection.svelte';
    import type {ViewMode} from '$lib/components/charts/ChartToolbar.svelte';
    import type {LineDataPoint} from '$lib/components/charts/LineChart.svelte';
    import DetailChartSection from '$lib/features/detail-chart/DetailChartSection.svelte';
    import type {ChartSettings} from '$lib/stores/chartSettingsStore.svelte';
    import type {createFxDetailRollingReturn} from './fxDetailRollingReturn.svelte';

    type ChartProps = ComponentProps<typeof PriceChartFull>;
    type AestheticsProps = ComponentProps<typeof ChartAestheticsSection>;

    interface Props {
        rollingReturn: ReturnType<typeof createFxDetailRollingReturn>;
        settings: ChartSettings;
        viewMode: ViewMode;
        loading: boolean;
        /** Published as `data-series-state` on the card. */
        seriesState: string;
        lineData: LineDataPoint[];
        displayBase: string;
        displayQuote: string;
        baseFlag: string;
        quoteFlag: string;
        canonicalSlug: string;
        showAesthetics: boolean;
        showDataEditor: boolean;
        measureMode: boolean;
        /** The pair has no provider: its rates are typed by hand. */
        isManualOnly: boolean;
        pairSyncing: boolean;
        aestheticsAxisRows: AestheticsProps['axisRows'];
        primaryAxisScale: ChartSettings['axisScales']['absolute'];
        priceOverlaySignals: ChartProps['overlaySignals'];
        calendarOverlaySignals: ChartProps['overlaySignals'];
        priceEventMarkers: ChartProps['eventMarkers'];
        overlaySignalInfoMap: ChartProps['overlaySignalInfoMap'];
        calendarOverlaySignalInfoMap: ChartProps['overlaySignalInfoMap'];
        ontogglemeasure: () => void;
        ontoggleeditor: () => void;
        ontoggleaesthetics: () => void;
        oncloseaesthetics: () => void;
        onviewmodechange: NonNullable<ChartProps['onViewModeChange']>;
        onmeasureclick: NonNullable<ChartProps['onMeasureClick']>;
        onmeasurehover: NonNullable<ChartProps['onMeasureHover']>;
        onpointclick: (date: string) => void;
        oninsertmanually: () => void;
        onsync: () => void;
        onlineshapechange: AestheticsProps['onlineshapechange'];
        onaestheticschange: AestheticsProps['onchange'];
        onaxischange: AestheticsProps['onaxischange'];
    }

    let {
        rollingReturn,
        settings,
        viewMode,
        loading,
        seriesState,
        lineData,
        displayBase,
        displayQuote,
        baseFlag,
        quoteFlag,
        canonicalSlug,
        showAesthetics,
        showDataEditor,
        measureMode,
        isManualOnly,
        pairSyncing,
        aestheticsAxisRows,
        primaryAxisScale,
        priceOverlaySignals,
        calendarOverlaySignals,
        priceEventMarkers,
        overlaySignalInfoMap,
        calendarOverlaySignalInfoMap,
        ontogglemeasure,
        ontoggleeditor,
        ontoggleaesthetics,
        oncloseaesthetics,
        onviewmodechange,
        onmeasureclick,
        onmeasurehover,
        onpointclick,
        oninsertmanually,
        onsync,
        onlineshapechange,
        onaestheticschange,
        onaxischange,
    }: Props = $props();

    let primaryMode = $derived(rollingReturn.primaryMode);
    let inReturnView = $derived(primaryMode === 'calendar-return');
    let dataAttributes = $derived({
        'data-window-days': inReturnView ? rollingReturn.windowDays : undefined,
        'data-series-state': seriesState,
        'data-calendar-comparison-ready': inReturnView ? rollingReturn.comparisonState.ready.join(',') : undefined,
        'data-calendar-comparison-partial': inReturnView ? rollingReturn.comparisonState.partial.join(',') : undefined,
        'data-calendar-comparison-unavailable': inReturnView ? rollingReturn.comparisonState.unavailable.join(',') : undefined,
        'data-calendar-comparison-error': inReturnView ? rollingReturn.comparisonState.error.join(',') : undefined,
        'data-calendar-asset-comparison-ready': inReturnView ? rollingReturn.assetComparisonState.ready.join(',') : undefined,
        'data-calendar-asset-comparison-partial': inReturnView ? rollingReturn.assetComparisonState.partial.join(',') : undefined,
        'data-calendar-asset-comparison-unavailable': inReturnView ? rollingReturn.assetComparisonState.unavailable.join(',') : undefined,
        'data-calendar-asset-comparison-error': inReturnView ? rollingReturn.assetComparisonState.error.join(',') : undefined,
    });
    /** Getters, not a `$derived` object: each prop of the chart depends on its own state only, as when it was written out. */
    const chartProps = {
        get data() {
            return primaryMode === 'price' ? lineData : rollingReturn.returnView.points;
        },
        get currency() {
            return primaryMode === 'price' ? displayQuote : '';
        },
        get mainSeriesLabel() {
            const pair = `${baseFlag} ${displayBase} → ${quoteFlag} ${displayQuote}`;
            return primaryMode === 'price' ? pair : `${pair} · ${$t('signals.riskRollingReturn.name')}`;
        },
        get measureMode() {
            return primaryMode === 'price' && measureMode;
        },
        disableCandlestick: true,
        get onViewModeChange() {
            return onviewmodechange;
        },
        get onMeasureClick() {
            return onmeasureclick;
        },
        get onMeasureHover() {
            return onmeasurehover;
        },
        onPointClick: (date: string) => primaryMode === 'price' && onpointclick(date),
    };
</script>

<DetailChartSection
    idPrefix="fx"
    {dataAttributes}
    guideAnchorId="fx.detail.chart"
    editorAnchorId="fx.detail.editor"
    {rollingReturn}
    {settings}
    {viewMode}
    {loading}
    loadingLabel={$t('fxDetail.loadingRates')}
    hasPrices={lineData.length > 0}
    {showAesthetics}
    {showDataEditor}
    editLabel={showDataEditor ? $t('common.closeEditor') : $t('fxDetail.editRates')}
    editTestId="fx-detail-edit-btn"
    measureActive={measureMode}
    {aestheticsAxisRows}
    {primaryAxisScale}
    {priceOverlaySignals}
    {calendarOverlaySignals}
    {priceEventMarkers}
    {overlaySignalInfoMap}
    {calendarOverlaySignalInfoMap}
    {chartProps}
    {ontogglemeasure}
    {ontoggleeditor}
    {ontoggleaesthetics}
    {oncloseaesthetics}
    {onlineshapechange}
    {onaestheticschange}
    {onaxischange}
>
    {#snippet emptyState()}
        {#if isManualOnly}
            <p class="text-lf-muted mb-3">
                {$t('fxDetail.noDataManual')}
            </p>
            <Button label={$t('fxDetail.insertManually')} variant="warning" onclick={oninsertmanually} />
        {:else}
            <p class="text-lf-muted mb-3">{$t('fxDetail.noData')}</p>
            <div class="flex items-center gap-2 justify-center">
                <Button label={$t('fxDetail.syncRates')} variant="primary" reason={pairSyncing ? $t('fx.sync.alreadyRunning', {values: {pairs: canonicalSlug.replace('-', '/')}}) : undefined} reasonCode="pair-syncing" onclick={onsync} />
                <Button label={$t('fxDetail.insertManually')} icon={Pencil} onclick={oninsertmanually} data-testid="fx-detail-add-rates-manually" />
            </div>
        {/if}
    {/snippet}
</DetailChartSection>
