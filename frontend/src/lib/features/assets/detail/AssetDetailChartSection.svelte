<!--
  AssetDetailChartSection — the chart card of the asset detail page: `DetailChartSection` with what only this page draws
  (the attributes of the rolling return and its window, the asset on the chart, the empty state of an asset, the problem
  of the rolling return under the chart).

  It draws what the page holds and calls back; the panels, the editor and the measure tool belong to the page. The FX
  page's twin is `features/fx/detail/FxDetailChartSection.svelte`.
-->
<script lang="ts">
    import type {ComponentProps} from 'svelte';
    import {_ as t} from '$lib/i18n';
    import {Pencil} from 'lucide-svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import type PriceChartFull from '$lib/components/charts/PriceChartFull.svelte';
    import type ChartAestheticsSection from '$lib/components/charts/ChartAestheticsSection.svelte';
    import type {ChartType, ViewMode} from '$lib/components/charts/ChartToolbar.svelte';
    import type {LineDataPoint} from '$lib/components/charts/LineChart.svelte';
    import DetailChartSection from '$lib/features/detail-chart/DetailChartSection.svelte';
    import {getSignalProblemSeverity} from '$lib/features/signals';
    import {formatSignalProblem} from '$lib/features/signals/components/chartSignalsHelpers';
    import type {ViewsByState} from '$lib/features/signals/detailSignalViews';
    import {problemTranslator} from '$lib/features/signals/pageSignalHelpers';
    import type {ChartSettings} from '$lib/stores/chartSettingsStore.svelte';
    import {currencyStoreVersion, getCurrencyInfo} from '$lib/stores/reference/currencyStore';
    import type {AssetDetail} from '$lib/types';
    import type {createAssetDetailRollingReturn} from './assetDetailRollingReturn.svelte';

    type ChartProps = ComponentProps<typeof PriceChartFull>;
    type AestheticsProps = ComponentProps<typeof ChartAestheticsSection>;

    interface Props {
        rollingReturn: ReturnType<typeof createAssetDetailRollingReturn>;
        settings: ChartSettings;
        viewMode: ViewMode;
        chartType: ChartType;
        loading: boolean;
        /** Published as `data-series-state` on the card. */
        seriesState: string;
        lineData: LineDataPoint[];
        /** The rolling return's lines, the asset's and its comparisons'. */
        calendarChartData: ChartProps['data'];
        asset: AssetDetail | null;
        displayCurrency: string;
        /** The compared assets and FX pairs of the rolling return by the state of their view. */
        comparisonState: ViewsByState<number>;
        pairComparisonState: ViewsByState<string>;
        showAesthetics: boolean;
        showDataEditor: boolean;
        /** The measure tool of the mode on screen is on. */
        measureActive: boolean;
        /** The asset has no provider: its prices are typed by hand. */
        isManualOnly: boolean;
        /** Its provider generates the prices on a schedule. */
        isParametric: boolean;
        aestheticsAxisRows: AestheticsProps['axisRows'];
        disabledFields: AestheticsProps['disabledFields'];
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
        onlineshapechange: AestheticsProps['onlineshapechange'];
        onaestheticschange: AestheticsProps['onchange'];
        onaxischange: AestheticsProps['onaxischange'];
        onmeasureclick: (date: string, value: number) => void;
        onmeasurehover: (date: string, value: number) => void;
        oncharttypechange: (type: ChartType) => void;
        onviewmodechange: (mode: ViewMode) => void;
        /** A double click on a price or an event while the editor is open: the editor scrolls to its day. */
        oneditordate: (date: string, tab: 'prices' | 'events') => void;
        /** Open the data editor (the prices typed by hand). */
        oninsertmanually: () => void;
        oneditasset: () => void;
        onsync: () => void;
    }

    let {
        rollingReturn,
        settings,
        viewMode,
        chartType,
        loading,
        seriesState,
        lineData,
        calendarChartData,
        asset,
        displayCurrency,
        comparisonState,
        pairComparisonState,
        showAesthetics,
        showDataEditor,
        measureActive,
        isManualOnly,
        isParametric,
        aestheticsAxisRows,
        disabledFields,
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
        onlineshapechange,
        onaestheticschange,
        onaxischange,
        onmeasureclick,
        onmeasurehover,
        oncharttypechange,
        onviewmodechange,
        oneditordate,
        oninsertmanually,
        oneditasset,
        onsync,
    }: Props = $props();

    let primaryMode = $derived(rollingReturn.primaryMode);
    let returnView = $derived(rollingReturn.returnView);
    /** The chart card's `data-*` attributes, what the page's E2E read off it. */
    let dataAttributes = $derived.by(() => {
        const inReturnView = primaryMode === 'calendar-return';
        const windowSelection = rollingReturn.windowSelection;
        const custom = inReturnView && windowSelection.kind === 'custom' ? windowSelection : null;
        return {
            'data-window-days': inReturnView ? rollingReturn.windowDays : undefined,
            'data-window-kind': inReturnView ? windowSelection.kind : undefined,
            'data-window-amount': custom?.customAmount,
            'data-window-unit': custom?.customUnit,
            'data-calendar-range-days': rollingReturn.rangeDays,
            'data-calendar-comparison-ready': inReturnView ? comparisonState.ready.join(',') : undefined,
            'data-calendar-comparison-partial': inReturnView ? comparisonState.partial.join(',') : undefined,
            'data-calendar-comparison-unavailable': inReturnView ? comparisonState.unavailable.join(',') : undefined,
            'data-calendar-comparison-error': inReturnView ? comparisonState.error.join(',') : undefined,
            'data-calendar-pair-comparison-ready': inReturnView ? pairComparisonState.ready.join(',') : undefined,
            'data-calendar-pair-comparison-partial': inReturnView ? pairComparisonState.partial.join(',') : undefined,
            'data-calendar-pair-comparison-unavailable': inReturnView ? pairComparisonState.unavailable.join(',') : undefined,
            'data-calendar-pair-comparison-error': inReturnView ? pairComparisonState.error.join(',') : undefined,
            'data-calendar-primary-problem-code': inReturnView ? (returnView.problem?.code ?? undefined) : undefined,
            'data-calendar-primary-problem-status': inReturnView ? (returnView.problem?.status ?? undefined) : undefined,
            'data-series-state': seriesState,
        };
    });
    let problemMessage = $derived(returnView.problem ? formatSignalProblem(returnView.problem, problemTranslator($t), (field) => $t(`signals.dataFields.${field}`)) : null);
    let problemSeverity = $derived(returnView.problem ? getSignalProblemSeverity(returnView.problem) : null);
    /** Whether the prices are shown converted out of the asset's own currency. */
    let showsConverted = $derived(primaryMode === 'price' && displayCurrency !== asset?.currency);
    /**
     * What only this page gives the chart: the data, the asset's identity and currencies, the measure and editor hooks.
     * Getters, not a `$derived` object: each prop of the chart depends on its own state only, as when it was written out.
     */
    const chartProps = {
        get data() {
            return primaryMode === 'price' ? lineData : calendarChartData;
        },
        get currency() {
            return primaryMode === 'price' ? displayCurrency : '';
        },
        get mainSeriesLabel() {
            return primaryMode === 'price' ? (asset?.display_name ?? '') : $t('signals.riskRollingReturn.name');
        },
        get mainIconUrl() {
            return asset?.icon_url;
        },
        get mainAssetType() {
            return asset?.asset_type;
        },
        get measureMode() {
            return measureActive;
        },
        onMeasureClick: (date: string, value: number) => onmeasureclick(date, value),
        onMeasureHover: (date: string, value: number) => onmeasurehover(date, value),
        get externalChartType() {
            return primaryMode === 'price' ? chartType : ('line' as const);
        },
        onChartTypeChange: (type: ChartType) => oncharttypechange(type),
        onViewModeChange: (mode: ViewMode) => onviewmodechange(mode),
        get disableCandlestick() {
            return primaryMode === 'calendar-return';
        },
        get displayCurrency() {
            return showsConverted ? displayCurrency : undefined;
        },
        get displayCurrencyFlag() {
            void $currencyStoreVersion; // the currency list may arrive after the card (a page opened directly)
            return showsConverted ? getCurrencyInfo(displayCurrency).flag_emoji : undefined;
        },
        get mainCurrency() {
            return primaryMode === 'price' ? (asset?.currency ?? undefined) : undefined;
        },
        get mainCurrencyFlag() {
            void $currencyStoreVersion;
            return primaryMode === 'price' && asset?.currency ? getCurrencyInfo(asset.currency).flag_emoji : undefined;
        },
        onDblClick: (date: string) => {
            if (primaryMode === 'price' && showDataEditor) oneditordate(date, 'prices');
        },
        onEventDblClick: (date: string) => {
            if (primaryMode === 'price' && showDataEditor) oneditordate(date, 'events');
        },
    };
</script>

<DetailChartSection
    idPrefix="asset"
    {dataAttributes}
    guideAnchorId="asset.detail.chart"
    editorAnchorId="asset.detail.editor"
    {rollingReturn}
    {settings}
    {viewMode}
    {loading}
    loadingLabel={$t('assetDetail.loadingPrices')}
    hasPrices={lineData.length > 0}
    {showAesthetics}
    {showDataEditor}
    editLabel={showDataEditor ? $t('common.closeEditor') : $t('assetDetail.editData')}
    editTestId="asset-detail-editdata-btn"
    {measureActive}
    measureInReturnView
    {aestheticsAxisRows}
    {disabledFields}
    {primaryAxisScale}
    {priceOverlaySignals}
    {calendarOverlaySignals}
    {priceEventMarkers}
    {overlaySignalInfoMap}
    {calendarOverlaySignalInfoMap}
    {chartProps}
    toggleWhenEmpty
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
            <p class="text-lf-muted mb-3">{$t('assetDetail.noDataManual')}</p>
            <div class="flex items-center gap-2 justify-center">
                <Button label={$t('fxDetail.insertManually')} icon={Pencil} variant="primary" onclick={oninsertmanually} />
                <Button label={$t('common.edit')} disabled={!asset} onclick={oneditasset} />
            </div>
        {:else if isParametric}
            <p class="text-lf-muted mb-3">{$t('assetDetail.noDataScheduled')}</p>
            <Button label={$t('common.edit')} variant="primary" disabled={!asset} onclick={oneditasset} />
        {:else}
            <p class="text-lf-muted mb-3">{$t('assetDetail.noData')}</p>
            <div class="flex items-center gap-2 justify-center">
                <Button label={$t('assetDetail.syncPrices')} variant="primary" onclick={onsync} />
                <!-- I-bis #6 — Add manually: open data editor pre-filtered on Prices tab -->
                <Button label={$t('assetDetail.addPricesManually')} icon={Pencil} data-testid="asset-detail-add-prices-manually" onclick={oninsertmanually} />
            </div>
        {/if}
    {/snippet}
    {#snippet belowChart()}
        {#if primaryMode === 'calendar-return' && returnView.problem}
            <p class="mt-2 text-center text-xs {problemSeverity === 'error' ? 'text-lf-danger' : 'text-lf-warning'}" data-testid="asset-calendar-primary-problem" data-problem-code={returnView.problem.code} data-problem-status={returnView.problem.status}>
                {problemMessage}
            </p>
        {:else if primaryMode === 'calendar-return' && returnView.state === 'partial'}
            <p class="mt-2 text-center text-xs text-lf-warning" data-testid="asset-calendar-return-partial">
                {$t('chartSettings.signalProblems.partialResult')}
            </p>
        {/if}
    {/snippet}
</DetailChartSection>
