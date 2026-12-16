<!--
  DetailChartSection — the chart card of the two detail pages (asset and FX pair): the primary-mode toggle and the window of
  the rolling return, the aesthetics panel, the toolbar, the chart, and what stands in its place while the rolling return has
  nothing to draw.

  It draws what the page holds and calls back; the panels, the editor and the measure tool belong to the page. What differs
  between the two pages comes in as props (the test ids follow `idPrefix`, the `data-*` attributes, the labels, the chart's own
  props) or as snippets (the empty state, what stands under the chart). The FX pair page reaches it through
  `features/fx/detail/FxDetailChartSection.svelte`.
-->
<script lang="ts" module>
    import type {CalendarReturnPresetKey, CalendarReturnWindowSelection, CalendarReturnWindowUnit} from '$lib/components/charts/calendarReturnWindow';
    import type {AssetChartPrimaryMode} from '$lib/features/assets/detail/AssetChartModeToggle.svelte';
    import type {CalendarReturnView, CalendarReturnViewState} from '$lib/features/signals/calendarReturn';

    /** The rolling return as the card draws it: read through getters, so each read sees the page as it is now. */
    export interface DetailRollingReturn {
        readonly primaryMode: AssetChartPrimaryMode;
        readonly returnView: CalendarReturnView;
        readonly windowSelection: CalendarReturnWindowSelection;
        /** `loading` before the first answer, not idle. */
        readonly chartState: CalendarReturnViewState;
        customAmount: number;
        customUnit: CalendarReturnWindowUnit;
        customEditing: boolean;
        setPrimaryMode: (mode: AssetChartPrimaryMode) => void;
        setCalendarPreset: (preset: CalendarReturnPresetKey) => void;
        setCalendarCustom: (amount: number, unit: CalendarReturnWindowUnit) => void;
    }
</script>

<script lang="ts">
    import type {ComponentProps, Snippet} from 'svelte';
    import {_ as t} from '$lib/i18n';
    import {Pencil, RefreshCw, Ruler, Settings} from 'lucide-svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import CloseButton from '$lib/components/ui/button/CloseButton.svelte';
    import PriceChartFull from '$lib/components/charts/PriceChartFull.svelte';
    import ChartAestheticsSection from '$lib/components/charts/ChartAestheticsSection.svelte';
    import type {ViewMode} from '$lib/components/charts/ChartToolbar.svelte';
    import AssetCalendarWindowControls from '$lib/features/assets/detail/AssetCalendarWindowControls.svelte';
    import AssetChartModeToggle from '$lib/features/assets/detail/AssetChartModeToggle.svelte';
    import {guideAnchor, guideAnchors} from '$lib/features/onboarding/guideAnchors.svelte';
    import {formatSignalProblem} from '$lib/features/signals/components/chartSignalsHelpers';
    import {problemTranslator} from '$lib/features/signals/pageSignalHelpers';
    import {lineShapeFollowsGlobal, resolveLineShape, type ChartSettings} from '$lib/stores/chartSettingsStore.svelte';

    type ChartProps = ComponentProps<typeof PriceChartFull>;
    type AestheticsProps = ComponentProps<typeof ChartAestheticsSection>;

    interface Props {
        /** Which page: it names the test ids of the card and of its controls. */
        idPrefix: 'asset' | 'fx';
        /** The `data-*` attributes of the card, beyond the view and the mode. */
        dataAttributes?: Record<`data-${string}`, string | number | undefined>;
        /** The guide's anchors: the card, and the pencil that opens the editor. */
        guideAnchorId: string;
        editorAnchorId: string;
        rollingReturn: DetailRollingReturn;
        settings: ChartSettings;
        viewMode: ViewMode;
        loading: boolean;
        loadingLabel: string;
        /** Whether there is a price line to draw. */
        hasPrices: boolean;
        showAesthetics: boolean;
        showDataEditor: boolean;
        /** The pencil's label for the editor's present state, and its test id. */
        editLabel: string;
        editTestId: string;
        /** Whether the measure tool is on (the ruler's pressed state). */
        measureActive: boolean;
        /** The ruler shows on the rolling return too, not only on prices. */
        measureInReturnView?: boolean;
        aestheticsAxisRows: AestheticsProps['axisRows'];
        disabledFields?: AestheticsProps['disabledFields'];
        primaryAxisScale: ChartSettings['axisScales']['absolute'];
        priceOverlaySignals: ChartProps['overlaySignals'];
        calendarOverlaySignals: ChartProps['overlaySignals'];
        priceEventMarkers: ChartProps['eventMarkers'];
        overlaySignalInfoMap: ChartProps['overlaySignalInfoMap'];
        calendarOverlaySignalInfoMap: ChartProps['overlaySignalInfoMap'];
        /** What only this page gives the chart: the data and its names, the measure and editor hooks. */
        chartProps: Partial<ChartProps> & Pick<ChartProps, 'data'>;
        /** The toggle of the primary mode stays above the empty state. */
        toggleWhenEmpty?: boolean;
        emptyState: Snippet;
        belowChart?: Snippet;
        ontogglemeasure: () => void;
        ontoggleeditor: () => void;
        ontoggleaesthetics: () => void;
        oncloseaesthetics: () => void;
        onlineshapechange: AestheticsProps['onlineshapechange'];
        onaestheticschange: AestheticsProps['onchange'];
        onaxischange: AestheticsProps['onaxischange'];
    }

    let {
        idPrefix,
        dataAttributes = {},
        guideAnchorId,
        editorAnchorId,
        rollingReturn,
        settings,
        viewMode,
        loading,
        loadingLabel,
        hasPrices,
        showAesthetics,
        showDataEditor,
        editLabel,
        editTestId,
        measureActive,
        measureInReturnView = false,
        aestheticsAxisRows,
        disabledFields,
        primaryAxisScale,
        priceOverlaySignals,
        calendarOverlaySignals,
        priceEventMarkers,
        overlaySignalInfoMap,
        calendarOverlaySignalInfoMap,
        chartProps,
        toggleWhenEmpty = false,
        emptyState,
        belowChart,
        ontogglemeasure,
        ontoggleeditor,
        ontoggleaesthetics,
        oncloseaesthetics,
        onlineshapechange,
        onaestheticschange,
        onaxischange,
    }: Props = $props();

    let primaryMode = $derived(rollingReturn.primaryMode);
    let returnView = $derived(rollingReturn.returnView);
    let chartState = $derived(rollingReturn.chartState);
    let problemMessage = $derived(returnView.problem ? formatSignalProblem(returnView.problem, problemTranslator($t), (field) => $t(`signals.dataFields.${field}`)) : null);

    // The editor Button is the guide's anchor of its step: a component takes no action, so it registers its own element.
    let editButton = $state<HTMLElement | undefined>(undefined);
    $effect(() => {
        if (editButton) return guideAnchors.register(editorAnchorId, editButton);
    });
</script>

<div class="bg-lf-card rounded-xl shadow-sm shadow-lf-shadow-card border border-lf-subtle p-4" data-testid={`${idPrefix}-detail-chart`} data-view-mode={viewMode} data-primary-mode={primaryMode} {...dataAttributes} use:guideAnchor={guideAnchorId}>
    {#if primaryMode === 'price' && loading && !hasPrices}
        <div class="h-96 flex items-center justify-center">
            <div class="text-center">
                <RefreshCw size={24} class="animate-spin text-lf-link mx-auto mb-2" />
                <p class="text-sm text-lf-muted">{loadingLabel}</p>
            </div>
        </div>
    {:else if (primaryMode === 'price' && hasPrices) || primaryMode === 'calendar-return'}
        <div class="mb-3 flex flex-wrap items-center justify-between gap-2" data-testid={`${idPrefix}-chart-primary-controls`}>
            <AssetChartModeToggle {primaryMode} onselect={rollingReturn.setPrimaryMode} {idPrefix} />
            {#if primaryMode === 'calendar-return'}
                <AssetCalendarWindowControls
                    selection={rollingReturn.windowSelection}
                    bind:customAmount={rollingReturn.customAmount}
                    bind:customUnit={rollingReturn.customUnit}
                    bind:customEditing={rollingReturn.customEditing}
                    onpreset={rollingReturn.setCalendarPreset}
                    oncustom={rollingReturn.setCalendarCustom}
                    {idPrefix}
                />
            {/if}
        </div>

        <!-- Aesthetics panel (ABOVE chart, shown only when gear is active) -->
        {#if showAesthetics}
            <div data-testid={`${idPrefix}-detail-aesthetics-panel`} class="mb-3 pb-3 border-b border-lf-subtle relative">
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
                    {disabledFields}
                />
            </div>
        {/if}

        {#if primaryMode === 'calendar-return' && chartState === 'loading'}
            <div class="h-96 flex items-center justify-center" data-testid={`${idPrefix}-calendar-return-loading`}>
                <RefreshCw size={24} class="animate-spin text-lf-link" />
            </div>
        {:else if primaryMode === 'calendar-return' && chartState === 'unavailable'}
            <div class="h-96 flex items-center justify-center text-sm text-lf-muted" data-testid={`${idPrefix}-calendar-return-unavailable`}>
                <span data-testid={`${idPrefix}-calendar-primary-problem`} data-problem-code={returnView.problem?.code} data-problem-status={returnView.problem?.status}>
                    {problemMessage ?? $t('chartSettings.signalProblems.unavailable')}
                </span>
            </div>
        {:else if primaryMode === 'calendar-return' && chartState === 'error'}
            <div class="h-96 flex items-center justify-center text-sm text-lf-danger" data-testid={`${idPrefix}-calendar-return-error`}>
                <span data-testid={`${idPrefix}-calendar-primary-problem`} data-problem-code={returnView.problem?.code} data-problem-status={returnView.problem?.status}>
                    {problemMessage ?? $t('chartSettings.signalResultsUnavailable')}
                </span>
            </div>
        {:else}
            <div class="relative">
                <!-- Right toolbar -->
                <div class="absolute top-0 right-0 flex items-center gap-1.5 {idPrefix === 'asset' ? 'z-20' : 'z-10'}">
                    {#if primaryMode === 'price' || measureInReturnView}
                        <Button label={measureActive ? $t('common.exitMeasure') : $t('common.addMeasure')} icon={Ruler} display="icon" size="sm" pressed={measureActive} onclick={ontogglemeasure} data-testid={`${idPrefix}-detail-measure-btn`} />
                    {/if}
                    {#if primaryMode === 'price'}
                        <!-- colour: closest role, to review: the editor toggle's amber is a mode accent, not a warning; the warning tone keeps the hue (as the editor panel it opens); no role for a toolbar accent -->
                        <Button label={editLabel} icon={Pencil} display="icon" size="sm" pressed={showDataEditor} tone="warning" bind:element={editButton} onclick={ontoggleeditor} data-testid={editTestId} />
                    {/if}
                    <!-- colour: closest role, to review: the aesthetics toggle's emerald is an accent, not a state; success tint chosen, alternative bg-lf-selected text-lf-link -->
                    <!-- A toggle that also discloses its panel: `aria-expanded` passed through (no ▾ beside an icon). -->
                    <Button label={$t('common.aesthetics')} icon={Settings} display="icon" size="sm" pressed={showAesthetics} tone="success" aria-expanded={showAesthetics} onclick={ontoggleaesthetics} data-testid={`${idPrefix}-detail-aesthetics-toggle`} />
                </div>

                <PriceChartFull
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
                    hideToolbar={true}
                    externalViewMode={primaryMode === 'price' ? viewMode : 'absolute'}
                    editMode={primaryMode === 'price' && showDataEditor}
                    valueUnit={primaryMode === 'calendar-return' ? 'percentage' : 'price'}
                    hideViewModeToggle={primaryMode === 'calendar-return'}
                    showMainDelta={primaryMode === 'price'}
                    mainPointContext={primaryMode === 'calendar-return' ? returnView.contextByDate : undefined}
                    staleLabel={(days) => $t('chart.tooltip.stale', {values: {days}})}
                    fxStaleLabel={$t('chart.tooltip.fxStale')}
                    {...chartProps}
                />
            </div>
            {@render belowChart?.()}
        {/if}
    {:else}
        {#if toggleWhenEmpty}
            <div class="mb-3 flex flex-wrap items-center justify-between gap-2" data-testid={`${idPrefix}-chart-primary-controls`}>
                <AssetChartModeToggle {primaryMode} onselect={rollingReturn.setPrimaryMode} {idPrefix} />
            </div>
        {/if}
        <div class="h-96 flex items-center justify-center">
            <div class="text-center">
                {@render emptyState()}
            </div>
        </div>
    {/if}
</div>
