/**
 * assetDetailOverlays.ts — what the asset detail chart draws over the prices, computed from the page's state.
 *
 * Moved out of the page: the line's points, the calendar return's comparison lines and states, the event markers and the
 * signals panel's summaries. Every function but `toLineData` reads the page through `AssetDetailOverlaysInput`, an
 * object of getters, so a `$derived` that calls it depends on exactly what its body reads.
 *
 * @module features/assets/detail/assetDetailOverlays
 */

import type {LineDataPoint} from '$lib/components/charts/LineChart.svelte';
import type {EventMarker} from '$lib/components/charts/PriceChartFull.svelte';
import type {SignalDataSummary} from '$lib/features/signals/components/ChartSignalsSection.svelte';
import {getCurrencyInfo} from '$lib/stores/reference/currencyStore';
import {getFxStore} from '$lib/features/fx/fxStoreRegistry';
import type {RenderedSignal, SignalConfig, SignalInstanceResult, SignalProblem} from '$lib/features/signals';
import type {CalendarReturnView} from '$lib/features/signals/calendarReturn';
import {assetViewStates, byViewState, comparisonEventMarkers, signalSummaries} from '$lib/features/signals/detailSignalViews';

/** What the builders read of the page. */
export interface AssetDetailOverlaysInput {
    readonly signals: SignalConfig[];
    readonly assets: Array<{id: number; display_name: string; icon_url?: string | null; asset_type?: string | null; quote_base_quantity?: number | null}>;
    readonly events: any[];
    readonly comparisonEvents: Map<number, any[]>;
    readonly displayCurrency: string;
    readonly assetCurrency: string | undefined;
    /** How many units the page's own asset is quoted for: its events are quoted on the same base. */
    readonly assetQuoteBase?: number | null;
    /** The emoji of an event type: the backend's type table, handed in because the chart code never imports a feature. */
    readonly eventTypeEmoji?: (type: string) => string;
    readonly primaryMode: string;
    readonly calendarSnapshotIsCurrent: boolean;
    readonly calendarReturnView: CalendarReturnView;
    readonly calendarComparisonViews: Map<number, CalendarReturnView>;
    readonly calendarComparisonProblems: Map<number, SignalProblem>;
    readonly calendarPairViews: Map<string, CalendarReturnView>;
    readonly signalDefinitionsByType: Map<string, {source?: string}>;
    readonly signalInstanceResults: SignalInstanceResult[];
    readonly backendOverlaySignals: RenderedSignal[];
    readonly overlaySignals: RenderedSignal[];
    /** The assets compared by `configs`, without the page's own. */
    comparisonAssetIds(configs: SignalConfig[]): number[];
    assetFallbackLabel(assetId: number): string;
}

/** The stored prices as the chart's line, with their staleness and original currency. */
export function toLineData(chartData: any[]): LineDataPoint[] {
    return chartData.map((p: any) => ({
        date: p.date,
        value: Number(p.close ?? 0),
        staleDays: Math.max(p.backward_fill_info?.days_back ?? 0, p.backward_fill_info?.fx_days_back ?? 0),
        fxStaleDays: p.backward_fill_info?.fx_days_back ?? 0,
        originalCurrency: p.original_currency ?? undefined,
        originalCurrencyFlag: p.original_currency ? getCurrencyInfo(p.original_currency).flag_emoji : undefined,
        originalValue: p.original_close != null ? Number(p.original_close) : undefined,
        open: p.open != null ? Number(p.open) : null,
        high: p.high != null ? Number(p.high) : null,
        low: p.low != null ? Number(p.low) : null,
        close: Number(p.close ?? 0),
        volume: p.volume != null ? Number(p.volume) : null,
    }));
}

/** The rolling return chart’s days: the asset’s own and those of every compared asset it can draw. */
export function buildCalendarChartData(input: AssetDetailOverlaysInput) {
    if (!input.calendarSnapshotIsCurrent) return [];
    const primaryByDate = new Map(input.calendarReturnView.points.map((point) => [point.date, point]));
    const dates = new Set(primaryByDate.keys());
    for (const assetId of input.comparisonAssetIds(input.signals)) {
        const view = input.calendarComparisonViews.get(assetId);
        if (!view || !['ready', 'partial'].includes(view.state)) continue;
        for (const point of view.points) dates.add(point.date);
    }
    return [...dates].sort((left, right) => left.localeCompare(right)).map((date) => primaryByDate.get(date) ?? {date, value: 0, missing: true});
}

/** A compared asset has at least one real point of rolling return. */
export function hasFactualPeerData(input: AssetDetailOverlaysInput): boolean {
    return (
        input.calendarSnapshotIsCurrent &&
        input.comparisonAssetIds(input.signals).some((assetId) => {
            const view = input.calendarComparisonViews.get(assetId);
            return !!view && ['ready', 'partial'].includes(view.state) && view.points.some((point) => !point.missing);
        })
    );
}

/** The compared assets’ rolling returns, as chart lines. */
export function buildCalendarComparisonSignals(input: AssetDetailOverlaysInput): RenderedSignal[] {
    const rendered: RenderedSignal[] = [];
    if (!input.calendarSnapshotIsCurrent) return rendered;
    for (const config of input.signals) {
        if (config.signalType !== 'asset-comparison') continue;
        const assetId = Number(config.params.assetId);
        const view = input.calendarComparisonViews.get(assetId);
        if (!assetId || !view || !['ready', 'partial'].includes(view.state)) continue;
        const target = input.assets.find((asset) => asset.id === assetId);
        rendered.push({
            id: `${config.id}:calendar-return`,
            label: target?.display_name ?? String(config.params._assetDisplayName ?? input.assetFallbackLabel(assetId)),
            data: view.points,
            color: config.style.color,
            lineWidth: config.style.lineWidth,
            lineType: config.style.lineType,
            markerStart: config.style.markerStart,
            markerEnd: config.style.markerEnd,
            yAxisIndex: 0,
            axisRole: 'price',
            unit: 'percentage',
            connectNulls: false,
            aggregationProfile: 'last_with_range',
            iconUrl: target?.icon_url ?? null,
            assetType: target?.asset_type ?? null,
        });
    }
    return rendered;
}

/** The `fx-pair` signals compared in the rolling return by the state of their view (signal ids). */
export function groupCalendarPairStates(input: AssetDetailOverlaysInput) {
    return byViewState(Array.from(input.calendarPairViews, ([configId, view]) => [configId, view.state] as const));
}

/** The compared assets by the state of their rolling-return view (asset ids, sorted). */
export function groupCalendarComparisonStates(input: AssetDetailOverlaysInput) {
    return assetViewStates(input.calendarSnapshotIsCurrent ? input.calendarComparisonViews : new Map<number, CalendarReturnView>());
}

/** What a stored event says of its currency and, when the server converted it, of where it came from. */
function conversionFields(ev: any, currency: string | undefined) {
    const originalValueRaw = ev.original_value?.amount;
    const originalCurrency = ev.original_value?.code;
    return {
        currencyFlag: currency ? getCurrencyInfo(currency).flag_emoji : undefined,
        originalValue: originalValueRaw != null ? Number(originalValueRaw) : undefined,
        originalCurrency: originalCurrency ?? undefined,
        originalCurrencyFlag: originalCurrency ? getCurrencyInfo(originalCurrency).flag_emoji : undefined,
        fxRateDate: ev.fx_info?.fx_rate_date ?? undefined,
        fxDaysBack: ev.fx_info?.fx_days_back ?? undefined,
    };
}

/** Event markers of the chart: the asset’s own and the compared assets’. */
export function buildChartEventMarkers(input: AssetDetailOverlaysInput): EventMarker[] {
    const markers: EventMarker[] = [];
    const wantConversion = input.displayCurrency && input.assetCurrency && input.displayCurrency !== input.assetCurrency;

    // Own asset events
    for (const ev of input.events) {
        const evCurrency = ev.value?.code ?? input.assetCurrency ?? '';
        // Hide event if conversion was requested but did not apply.
        // Heuristic: asset native currency ≠ displayCurrency AND event currency stays
        // ≠ displayCurrency AND no original_* populated → FX missing.
        if (wantConversion && evCurrency !== input.displayCurrency && !ev.original_value?.code) {
            continue;
        }
        markers.push({
            date: ev.date,
            type: ev.type ?? 'OTHER',
            emoji: input.eventTypeEmoji?.(ev.type ?? 'OTHER'),
            quoteBase: input.assetQuoteBase ?? undefined,
            value: ev.value?.amount != null ? Number(ev.value.amount) : undefined,
            currency: evCurrency,
            notes: ev.notes ?? undefined,
            ...conversionFields(ev, evCurrency),
        });
    }

    // Comparison asset events: the same rule, but an event with no currency of its own is kept
    markers.push(
        ...comparisonEventMarkers(input, (ev, marker) => {
            if (wantConversion && marker.currency && marker.currency !== input.displayCurrency && !ev.original_value?.code) return null;
            return {...marker, ...conversionFields(ev, marker.currency)};
        }),
    );

    return markers;
}

/** The rolling return’s summary of a compared asset: its real points, and the problem its answer reported. */
function calendarComparisonSummary(input: AssetDetailOverlaysInput, assetId: number): SignalDataSummary {
    const calendarView = input.calendarComparisonViews.get(assetId);
    return {
        pointCount: calendarView?.points.filter((point) => !point.missing).length ?? 0,
        eventCounts: {},
        firstDate: null,
        problem: input.calendarComparisonProblems.get(assetId) ?? undefined,
        comparisonStatusAuthoritative: true,
    };
}

/** Per signal, what the signals panel says of its data: points, events, first date, problem. */
export function buildSignalSummaries(input: AssetDetailOverlaysInput): Map<string, SignalDataSummary> {
    return signalSummaries(
        input,
        (pairSlug) => getFxStore(pairSlug).getAllSorted(),
        (assetId) => (input.primaryMode === 'calendar-return' ? calendarComparisonSummary(input, assetId) : undefined),
    );
}
