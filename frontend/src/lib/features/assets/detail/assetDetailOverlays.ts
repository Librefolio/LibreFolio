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
import {getSignalInputFirstDate, getSignalProblem, renderedSignalPointCount, type RenderedSignal, type SignalConfig, type SignalInstanceResult, type SignalProblem} from '$lib/features/signals';
import type {CalendarReturnView, CalendarReturnViewState} from '$lib/features/signals/calendarReturn';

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
    const byState: Record<'ready' | 'partial' | 'unavailable' | 'error', string[]> = {ready: [], partial: [], unavailable: [], error: []};
    for (const [configId, view] of input.calendarPairViews) {
        if (view.state === 'ready' || view.state === 'partial' || view.state === 'unavailable' || view.state === 'error') byState[view.state].push(configId);
    }
    return byState;
}

/** The compared assets by the state of their rolling-return view (asset ids, sorted). */
export function groupCalendarComparisonStates(input: AssetDetailOverlaysInput) {
    const state: Record<CalendarReturnViewState, number[]> = {
        idle: [],
        loading: [],
        ready: [],
        partial: [],
        unavailable: [],
        error: [],
    };
    if (!input.calendarSnapshotIsCurrent) return state;
    for (const [assetId, view] of input.calendarComparisonViews) {
        state[view.state].push(assetId);
    }
    for (const ids of Object.values(state)) {
        ids.sort((left, right) => left - right);
    }
    return state;
}

/** Event markers of the chart: the asset’s own and the compared assets’. */
export function buildChartEventMarkers(input: AssetDetailOverlaysInput): EventMarker[] {
    const markers: EventMarker[] = [];
    const wantConversion = input.displayCurrency && input.assetCurrency && input.displayCurrency !== input.assetCurrency;

    // Own asset events
    for (const ev of input.events) {
        const evCurrency = ev.value?.code ?? input.assetCurrency ?? '';
        const originalValueRaw = ev.original_value?.amount;
        const originalCurrency = ev.original_value?.code;
        // Hide event if conversion was requested but did not apply.
        // Heuristic: asset native currency ≠ displayCurrency AND event currency stays
        // ≠ displayCurrency AND no original_* populated → FX missing.
        if (wantConversion && evCurrency !== input.displayCurrency && !originalCurrency) {
            continue;
        }
        markers.push({
            date: ev.date,
            type: ev.type ?? 'OTHER',
            emoji: input.eventTypeEmoji?.(ev.type ?? 'OTHER'),
            quoteBase: input.assetQuoteBase ?? undefined,
            value: ev.value?.amount != null ? Number(ev.value.amount) : undefined,
            currency: evCurrency,
            currencyFlag: evCurrency ? getCurrencyInfo(evCurrency).flag_emoji : undefined,
            notes: ev.notes ?? undefined,
            originalValue: originalValueRaw != null ? Number(originalValueRaw) : undefined,
            originalCurrency: originalCurrency ?? undefined,
            originalCurrencyFlag: originalCurrency ? getCurrencyInfo(originalCurrency).flag_emoji : undefined,
            fxRateDate: ev.fx_info?.fx_rate_date ?? undefined,
            fxDaysBack: ev.fx_info?.fx_days_back ?? undefined,
        });
    }

    // Comparison asset events
    for (const [aid, evts] of input.comparisonEvents) {
        const targetAsset = input.assets.find((a) => a.id === aid);
        const label = targetAsset?.display_name ?? input.assetFallbackLabel(aid);
        // Find signal color for this comparison asset
        const sigColor = input.overlaySignals.find((s) => s.label === label)?.color;
        for (const ev of evts) {
            const evCurrency = ev.value?.code ?? '';
            const originalValueRaw = ev.original_value?.amount;
            const originalCurrency = ev.original_value?.code;
            if (wantConversion && evCurrency && evCurrency !== input.displayCurrency && !originalCurrency) {
                continue;
            }
            markers.push({
                date: ev.date,
                type: ev.type ?? 'OTHER',
                emoji: input.eventTypeEmoji?.(ev.type ?? 'OTHER'),
                quoteBase: targetAsset?.quote_base_quantity ?? undefined,
                value: ev.value?.amount != null ? Number(ev.value.amount) : undefined,
                currency: evCurrency,
                currencyFlag: evCurrency ? getCurrencyInfo(evCurrency).flag_emoji : undefined,
                notes: ev.notes ?? undefined,
                assetLabel: label,
                signalColor: sigColor,
                originalValue: originalValueRaw != null ? Number(originalValueRaw) : undefined,
                originalCurrency: originalCurrency ?? undefined,
                originalCurrencyFlag: originalCurrency ? getCurrencyInfo(originalCurrency).flag_emoji : undefined,
                fxRateDate: ev.fx_info?.fx_rate_date ?? undefined,
                fxDaysBack: ev.fx_info?.fx_days_back ?? undefined,
            });
        }
    }

    return markers;
}

/** Per signal, what the signals panel says of its data: points, events, first date, problem. */
export function buildSignalSummaries(input: AssetDetailOverlaysInput): Map<string, SignalDataSummary> {
    const result = new Map<string, SignalDataSummary>();
    const instanceById = new Map(input.signalInstanceResults.map((item) => [item.config.id, item]));
    for (const cfg of input.signals) {
        const definition = input.signalDefinitionsByType.get(cfg.signalType);
        if (definition?.source === 'backend') {
            const rendered = input.backendOverlaySignals.filter((signal) => signal.id === cfg.id || signal.id.startsWith(`${cfg.id}:`));
            const dates = rendered.flatMap((signal) => signal.data.map((point) => point.date)).sort();
            result.set(cfg.id, {
                pointCount: renderedSignalPointCount(rendered),
                eventCounts: {},
                firstDate: dates[0] ?? null,
                inputFirstDate: getSignalInputFirstDate(instanceById.get(cfg.id)),
                problem: getSignalProblem(instanceById.get(cfg.id)) ?? undefined,
            });
        } else if (cfg.signalType === 'asset-comparison') {
            const targetId = Number(cfg.params.assetId);
            if (!targetId) continue;
            if (input.primaryMode === 'calendar-return') {
                const calendarView = input.calendarComparisonViews.get(targetId);
                const availablePoints = calendarView?.points.filter((point) => !point.missing) ?? [];
                result.set(cfg.id, {
                    pointCount: availablePoints.length,
                    eventCounts: {},
                    firstDate: null,
                    problem: input.calendarComparisonProblems.get(targetId) ?? undefined,
                    comparisonStatusAuthoritative: true,
                });
                continue;
            }
            const resolvedData = cfg.params._resolvedData as Array<{date: string; value: number}> | undefined;
            const evts = input.comparisonEvents.get(targetId) ?? [];
            const eventCounts: Record<string, number> = {};
            for (const ev of evts) {
                const t = ev.type ?? 'OTHER';
                eventCounts[t] = (eventCounts[t] ?? 0) + 1;
            }
            result.set(cfg.id, {
                pointCount: resolvedData?.length ?? 0,
                eventCounts,
                firstDate: resolvedData && resolvedData.length > 0 ? resolvedData[0].date : null,
            });
        } else if (cfg.signalType === 'fx-pair') {
            const pairSlug = String(cfg.params.pairSlug || '');
            if (!pairSlug) continue;
            try {
                const store = getFxStore(pairSlug);
                const storeData = store.getAllSorted();
                result.set(cfg.id, {
                    pointCount: storeData.length,
                    eventCounts: {},
                    firstDate: storeData.length > 0 ? storeData[0].date : null,
                });
            } catch {
                result.set(cfg.id, {pointCount: 0, eventCounts: {}, firstDate: null});
            }
        }
    }
    return result;
}
