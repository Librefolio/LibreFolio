/**
 * detailSignalViews.ts — what the asset and the FX pair detail pages derive from their signals in the same way: the compared
 * lines by the state of their rolling return, the event markers of the compared assets and each signal's summary in the
 * signals panel.
 *
 * The pages pass in what they hold; the only thing read besides it is the currencies' reference table, for their flags.
 * The sources are read only when a builder needs them, so a page can hand in an object of getters and its `$derived`
 * depends on what was really read.
 *
 * @module features/signals/detailSignalViews
 */

import type {EventMarker} from '$lib/components/charts/PriceChartFull.svelte';
import {getCurrencyInfo} from '$lib/stores/reference/currencyStore';
import {getSignalInputFirstDate, getSignalProblem, renderedSignalPointCount, type RenderedSignal, type SignalConfig, type SignalInstanceResult} from '$lib/features/signals';
import type {CalendarReturnViewState} from './calendarReturn';
import type {SignalDataSummary} from './components/ChartSignalsSection.svelte';

/** The compared lines by the state of their rolling return; a view still loading (or idle) is in none. */
export type ViewsByState<K> = Record<'ready' | 'partial' | 'unavailable' | 'error', K[]>;

/** The keys of `entries` by the state of their view, in the order given. */
export function byViewState<K>(entries: Iterable<readonly [K, CalendarReturnViewState | undefined]>): ViewsByState<K> {
    const byState: ViewsByState<K> = {ready: [], partial: [], unavailable: [], error: []};
    for (const [key, state] of entries) {
        if (state === 'ready' || state === 'partial' || state === 'unavailable' || state === 'error') byState[state].push(key);
    }
    return byState;
}

/** The compared assets by the state of their view (asset ids, ascending). */
export function assetViewStates(views: ReadonlyMap<number, {readonly state: CalendarReturnViewState}>): ViewsByState<number> {
    const byState = byViewState(Array.from(views, ([assetId, view]) => [assetId, view.state] as const));
    for (const ids of Object.values(byState)) ids.sort((left, right) => left - right);
    return byState;
}

/** What a stored event says of its currency and, when the server converted it, of where it came from. */
export function conversionFields(event: any, currency: string | undefined) {
    const originalValueRaw = event.original_value?.amount;
    const originalCurrency = event.original_value?.code;
    return {
        currencyFlag: currency ? getCurrencyInfo(currency).flag_emoji : undefined,
        originalValue: originalValueRaw != null ? Number(originalValueRaw) : undefined,
        originalCurrency: originalCurrency ?? undefined,
        originalCurrencyFlag: originalCurrency ? getCurrencyInfo(originalCurrency).flag_emoji : undefined,
        fxRateDate: event.fx_info?.fx_rate_date ?? undefined,
        fxDaysBack: event.fx_info?.fx_days_back ?? undefined,
    };
}

/** What the markers of the compared assets read of a page. */
export interface ComparisonMarkerSource {
    /** The events of the compared assets, by asset id, as the server sends them. */
    readonly comparisonEvents: ReadonlyMap<number, any[]>;
    /** The assets the page knows: the name of a compared one, and the units its events are quoted on. */
    readonly assets: ReadonlyArray<{id: number; display_name: string; quote_base_quantity?: number | null}>;
    readonly overlaySignals: ReadonlyArray<Pick<RenderedSignal, 'label' | 'color'>>;
    /** The name of a compared asset the page does not know. */
    assetFallbackLabel(assetId: number): string;
    /** The emoji of an event type: the backend's type table, handed in because the chart code never imports a feature. */
    readonly eventTypeEmoji?: (type: string) => string;
}

/**
 * The event markers of the compared assets, each in the colour of its asset's line.
 *
 * `keep` leaves an event out by returning `false`.
 */
export function comparisonEventMarkers(source: ComparisonMarkerSource, keep?: (event: any, marker: EventMarker) => boolean): EventMarker[] {
    const markers: EventMarker[] = [];
    for (const [assetId, events] of source.comparisonEvents) {
        const asset = source.assets.find((candidate) => candidate.id === assetId);
        const label = asset?.display_name ?? source.assetFallbackLabel(assetId);
        const signalColor = source.overlaySignals.find((signal) => signal.label === label)?.color;
        for (const event of events) {
            const marker: EventMarker = {
                date: event.date,
                type: event.type ?? 'OTHER',
                emoji: source.eventTypeEmoji?.(event.type ?? 'OTHER'),
                quoteBase: asset?.quote_base_quantity ?? undefined,
                value: event.value?.amount != null ? Number(event.value.amount) : undefined,
                currency: event.value?.code ?? '',
                notes: event.notes ?? undefined,
                assetLabel: label,
                signalColor,
                ...conversionFields(event, event.value?.code ?? ''),
            };
            if (keep?.(event, marker) ?? true) markers.push(marker);
        }
    }
    return markers;
}

/** What the signals panel's summaries read of a page. */
export interface SignalSummarySource {
    readonly signals: readonly SignalConfig[];
    readonly signalDefinitionsByType: ReadonlyMap<string, {source?: string}>;
    readonly signalInstanceResults: readonly SignalInstanceResult[];
    /** The lines drawn from the backend's results. */
    readonly backendOverlaySignals: readonly RenderedSignal[];
    readonly comparisonEvents: ReadonlyMap<number, any[]>;
}

/**
 * Each signal's summary for the signals panel (points, events, first day, problem), by config id.
 *
 * `pairPoints` gives every rate held for a compared pair. `comparisonSummary`, when it answers for a compared asset,
 * replaces the summary counted on its prices.
 */
export function signalSummaries(source: SignalSummarySource, pairPoints: (pairSlug: string) => ReadonlyArray<{date: string}>, comparisonSummary?: (assetId: number) => SignalDataSummary | undefined): Map<string, SignalDataSummary> {
    const result = new Map<string, SignalDataSummary>();
    const instanceById = new Map(source.signalInstanceResults.map((item) => [item.config.id, item]));
    for (const config of source.signals) {
        const definition = source.signalDefinitionsByType.get(config.signalType);
        if (definition?.source === 'backend') {
            const rendered = source.backendOverlaySignals.filter((signal) => signal.id === config.id || signal.id.startsWith(`${config.id}:`));
            const dates = rendered.flatMap((signal) => signal.data.map((point) => point.date)).sort();
            result.set(config.id, {
                pointCount: renderedSignalPointCount(rendered),
                eventCounts: {},
                firstDate: dates[0] ?? null,
                inputFirstDate: getSignalInputFirstDate(instanceById.get(config.id)),
                problem: getSignalProblem(instanceById.get(config.id)) ?? undefined,
            });
        } else if (config.signalType === 'asset-comparison') {
            const assetId = Number(config.params.assetId);
            if (!assetId) continue;
            const own = comparisonSummary?.(assetId);
            if (own) {
                result.set(config.id, own);
                continue;
            }
            const series = config.params._resolvedData as Array<{date: string; value: number}> | undefined;
            const eventCounts: Record<string, number> = {};
            for (const event of source.comparisonEvents.get(assetId) ?? []) {
                const type = event.type ?? 'OTHER';
                eventCounts[type] = (eventCounts[type] ?? 0) + 1;
            }
            result.set(config.id, {pointCount: series?.length ?? 0, eventCounts, firstDate: series && series.length > 0 ? series[0].date : null});
        } else if (config.signalType === 'fx-pair') {
            const pairSlug = String(config.params.pairSlug || '');
            if (!pairSlug) continue;
            try {
                const points = pairPoints(pairSlug);
                result.set(config.id, {pointCount: points.length, eventCounts: {}, firstDate: points.length > 0 ? points[0].date : null});
            } catch {
                result.set(config.id, {pointCount: 0, eventCounts: {}, firstDate: null});
            }
        }
    }
    return result;
}
