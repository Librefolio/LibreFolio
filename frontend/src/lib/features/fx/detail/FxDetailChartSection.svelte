<!--
  FxDetailChartSection — the chart card of the FX pair page: the primary-mode toggle and the window of the rolling return,
  the aesthetics panel, the toolbar, the chart, and what stands in its place while there is nothing to draw.

  It draws what the page holds and calls back; the panels, the editor and the measure tool belong to the page.
-->
<script lang="ts">
    import type {ComponentProps} from 'svelte';
    import {_ as t} from '$lib/i18n';
    import {Pencil, RefreshCw, Ruler, Settings} from 'lucide-svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import CloseButton from '$lib/components/ui/button/CloseButton.svelte';
    import PriceChartFull from '$lib/components/charts/PriceChartFull.svelte';
    import ChartAestheticsSection from '$lib/components/charts/ChartAestheticsSection.svelte';
    import type {ViewMode} from '$lib/components/charts/ChartToolbar.svelte';
    import type {LineDataPoint} from '$lib/components/charts/LineChart.svelte';
    import AssetCalendarWindowControls from '$lib/features/assets/detail/AssetCalendarWindowControls.svelte';
    import AssetChartModeToggle from '$lib/features/assets/detail/AssetChartModeToggle.svelte';
    import {guideAnchor, guideAnchors} from '$lib/features/onboarding/guideAnchors.svelte';
    import {formatSignalProblem} from '$lib/features/signals/components/chartSignalsHelpers';
    import {problemTranslator} from '$lib/features/signals/pageSignalHelpers';
    import {lineShapeFollowsGlobal, resolveLineShape, type ChartSettings} from '$lib/stores/chartSettingsStore.svelte';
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
    let calendarReturnView = $derived(rollingReturn.returnView);
    let calendarWindowDays = $derived(rollingReturn.windowDays);
    let calendarChartState = $derived(rollingReturn.chartState);
    let calendarComparisonState = $derived(rollingReturn.comparisonState);
    let calendarAssetComparisonState = $derived(rollingReturn.assetComparisonState);
    let calendarProblemMessage = $derived(calendarReturnView.problem ? formatSignalProblem(calendarReturnView.problem, problemTranslator($t), (field) => $t(`signals.dataFields.${field}`)) : null);

    // The editor Button is the guide's anchor of its step: a component takes no action, so it registers its own element.
    let editButton = $state<HTMLElement | undefined>(undefined);
    $effect(() => {
        if (editButton) return guideAnchors.register('fx.detail.editor', editButton);
    });
</script>

<div
    class="bg-lf-card rounded-xl shadow-sm shadow-lf-shadow-card border border-lf-subtle p-4"
    data-testid="fx-detail-chart"
    data-view-mode={viewMode}
    data-primary-mode={primaryMode}
    data-window-days={primaryMode === 'calendar-return' ? calendarWindowDays : undefined}
    data-series-state={seriesState}
    data-calendar-comparison-ready={primaryMode === 'calendar-return' ? calendarComparisonState.ready.join(',') : undefined}
    data-calendar-comparison-partial={primaryMode === 'calendar-return' ? calendarComparisonState.partial.join(',') : undefined}
    data-calendar-comparison-unavailable={primaryMode === 'calendar-return' ? calendarComparisonState.unavailable.join(',') : undefined}
    data-calendar-comparison-error={primaryMode === 'calendar-return' ? calendarComparisonState.error.join(',') : undefined}
    data-calendar-asset-comparison-ready={primaryMode === 'calendar-return' ? calendarAssetComparisonState.ready.join(',') : undefined}
    data-calendar-asset-comparison-partial={primaryMode === 'calendar-return' ? calendarAssetComparisonState.partial.join(',') : undefined}
    data-calendar-asset-comparison-unavailable={primaryMode === 'calendar-return' ? calendarAssetComparisonState.unavailable.join(',') : undefined}
    data-calendar-asset-comparison-error={primaryMode === 'calendar-return' ? calendarAssetComparisonState.error.join(',') : undefined}
    use:guideAnchor={'fx.detail.chart'}
>
    {#if primaryMode === 'price' && loading && lineData.length === 0}
        <div class="h-96 flex items-center justify-center">
            <div class="text-center">
                <RefreshCw size={24} class="animate-spin text-lf-link mx-auto mb-2" />
                <p class="text-sm text-lf-muted">{$t('fxDetail.loadingRates')}</p>
            </div>
        </div>
    {:else if (primaryMode === 'price' && lineData.length > 0) || primaryMode === 'calendar-return'}
        <div class="mb-3 flex flex-wrap items-center justify-between gap-2" data-testid="fx-chart-primary-controls">
            <AssetChartModeToggle {primaryMode} onselect={rollingReturn.setPrimaryMode} idPrefix="fx" />
            {#if primaryMode === 'calendar-return'}
                <AssetCalendarWindowControls
                    selection={rollingReturn.windowSelection}
                    bind:customAmount={rollingReturn.customAmount}
                    bind:customUnit={rollingReturn.customUnit}
                    bind:customEditing={rollingReturn.customEditing}
                    onpreset={rollingReturn.setCalendarPreset}
                    oncustom={rollingReturn.setCalendarCustom}
                    idPrefix="fx"
                />
            {/if}
        </div>

        <!-- Aesthetics panel (ABOVE chart, shown only when gear is active) -->
        {#if showAesthetics}
            <div data-testid="fx-detail-aesthetics-panel" class="mb-3 pb-3 border-b border-lf-subtle relative">
                <div class="absolute top-0 right-0">
                    <CloseButton size="sm" onclick={oncloseaesthetics} />
                </div>
                <ChartAestheticsSection
                    colorByBaseline={settings.colorByBaseline}
                    areaFill={settings.areaFill}
                    gridLines={settings.gridLines}
                    staleGradient={settings.staleGradient}
                    lineShape={resolveLineShape(settings)}
                    lineShapeFollowsGlobal={!settings.lineShape && lineShapeFollowsGlobal()}
                    {onlineshapechange}
                    axisRows={aestheticsAxisRows}
                    onchange={onaestheticschange}
                    {onaxischange}
                />
            </div>
        {/if}

        {#if primaryMode === 'calendar-return' && calendarChartState === 'loading'}
            <div class="h-96 flex items-center justify-center" data-testid="fx-calendar-return-loading">
                <RefreshCw size={24} class="animate-spin text-lf-link" />
            </div>
        {:else if primaryMode === 'calendar-return' && calendarChartState === 'unavailable'}
            <div class="h-96 flex items-center justify-center text-sm text-lf-muted" data-testid="fx-calendar-return-unavailable">
                <span data-testid="fx-calendar-primary-problem" data-problem-code={calendarReturnView.problem?.code} data-problem-status={calendarReturnView.problem?.status}>
                    {calendarProblemMessage ?? $t('chartSettings.signalProblems.unavailable')}
                </span>
            </div>
        {:else if primaryMode === 'calendar-return' && calendarChartState === 'error'}
            <div class="h-96 flex items-center justify-center text-sm text-lf-danger" data-testid="fx-calendar-return-error">
                <span data-testid="fx-calendar-primary-problem" data-problem-code={calendarReturnView.problem?.code} data-problem-status={calendarReturnView.problem?.status}>
                    {calendarProblemMessage ?? $t('chartSettings.signalResultsUnavailable')}
                </span>
            </div>
        {:else}
            <div class="relative">
                <!-- Right toolbar -->
                <div class="absolute top-0 right-0 z-10 flex items-center gap-1.5">
                    {#if primaryMode === 'price'}
                        <Button label={measureMode ? $t('common.exitMeasure') : $t('common.addMeasure')} icon={Ruler} display="icon" size="sm" pressed={measureMode} onclick={ontogglemeasure} data-testid="fx-detail-measure-btn" />
                        <!-- colour: closest role, to review: the editor toggle's amber is the warning tint (as the editor panel it opens); no role for a toolbar accent -->
                        <Button label={showDataEditor ? $t('common.closeEditor') : $t('fxDetail.editRates')} icon={Pencil} display="icon" size="sm" pressed={showDataEditor} tone="warning" bind:element={editButton} onclick={ontoggleeditor} data-testid="fx-detail-edit-btn" />
                    {/if}
                    <!-- colour: closest role, to review: the aesthetics toggle's emerald is an accent, not a state; success tint chosen, alternative bg-lf-selected text-lf-link -->
                    <!-- A toggle that also discloses its panel: `aria-expanded` passed through (no ▾ beside an icon). -->
                    <Button label={$t('common.aesthetics')} icon={Settings} display="icon" size="sm" pressed={showAesthetics} tone="success" aria-expanded={showAesthetics} onclick={ontoggleaesthetics} data-testid="fx-detail-aesthetics-toggle" />
                </div>

                <PriceChartFull
                    data={primaryMode === 'price' ? lineData : calendarReturnView.points}
                    currency={primaryMode === 'price' ? displayQuote : ''}
                    mainSeriesLabel={primaryMode === 'price' ? `${baseFlag} ${displayBase} → ${quoteFlag} ${displayQuote}` : `${baseFlag} ${displayBase} → ${quoteFlag} ${displayQuote} · ${$t('signals.riskRollingReturn.name')}`}
                    chartHeight="400px"
                    overlaySignals={primaryMode === 'price' ? priceOverlaySignals : calendarOverlaySignals}
                    eventMarkers={primaryMode === 'price' ? priceEventMarkers : []}
                    overlaySignalInfoMap={primaryMode === 'price' ? overlaySignalInfoMap : calendarOverlaySignalInfoMap}
                    colorByBaseline={settings.colorByBaseline}
                    areaFill={settings.areaFill}
                    showGridLines={settings.gridLines}
                    showGradient={settings.staleGradient}
                    lineShape={resolveLineShape(settings)}
                    yAxisMode={primaryAxisScale.mode}
                    yAxisMin={primaryAxisScale.min}
                    yAxisMax={primaryAxisScale.max}
                    secondaryAxisScales={settings.axisScales.secondary}
                    measureMode={primaryMode === 'price' && measureMode}
                    onMeasureClick={onmeasureclick}
                    onMeasureHover={onmeasurehover}
                    hideToolbar={true}
                    disableCandlestick={true}
                    externalViewMode={primaryMode === 'price' ? viewMode : 'absolute'}
                    onViewModeChange={onviewmodechange}
                    editMode={primaryMode === 'price' && showDataEditor}
                    valueUnit={primaryMode === 'calendar-return' ? 'percentage' : 'price'}
                    hideViewModeToggle={primaryMode === 'calendar-return'}
                    showMainDelta={primaryMode === 'price'}
                    mainPointContext={primaryMode === 'calendar-return' ? calendarReturnView.contextByDate : undefined}
                    onPointClick={(date, _value) => primaryMode === 'price' && onpointclick(date)}
                    staleLabel={(days) => $t('chart.tooltip.stale', {values: {days}})}
                    fxStaleLabel={$t('chart.tooltip.fxStale')}
                />
            </div>
        {/if}
    {:else}
        <div class="h-96 flex items-center justify-center">
            <div class="text-center">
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
            </div>
        </div>
    {/if}
</div>
