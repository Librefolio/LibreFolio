/**
 * FxPairSignal — Overlay signal sourced from a real FX pair (data from backend).
 *
 * The parent component pre-fetches data from the TimeSeriesStore and injects it
 * via `params._resolvedData` before calling `computePoints()`.
 * The '_' prefix ensures `_resolvedData` is excluded from `toConfig()` serialization.
 *
 * No maxInstances limit — user can overlay multiple FX pairs on the same chart.
 * If the same pair is added twice, points overlap harmlessly (not permanent).
 */

import {ChartSignal, type RenderedSignal, type SignalParamDescriptor} from './ChartSignal';
import type {LineDataPoint} from '$lib/components/charts/LineChart.svelte';
import {getCurrencyInfo} from '$lib/stores/reference/currencyStore';
import {rebasePoint} from '$lib/utils/core/changePct';
import {parseFxRate} from '$lib/features/fx/fxStoreRegistry';
import {drawnSignalColour} from './signalColour';

export class FxPairSignal extends ChartSignal {
    static override signalType = 'fx-pair';
    static override displayName = 'FX Pair'; // i18n: 'signals.fxPair'
    static override icon = '💱';
    static category: 'indicator' | 'comparison' | 'benchmark' = 'comparison';

    static override paramDescriptors: SignalParamDescriptor[] = [
        {
            key: 'pairSlug',
            label: 'chartSettings.params.currencyPair',
            type: 'select',
            default: '',
            dynamicOptionsKey: 'configuredFxPairs', // resolved at runtime by the modal
            tooltip: 'chartSettings.tooltips.fxPair',
        },
    ];

    computePoints(baseData: LineDataPoint[]): LineDataPoint[] {
        // _resolvedData is injected by the parent before calling computePoints
        const resolvedData = this.params._resolvedData as LineDataPoint[] | undefined;
        if (!resolvedData?.length || !baseData.length) return [];

        // The data comes in the direction the signal shows (`_inverted`): its source read it, the backend's inverse the
        // other way (DF-8h-7). Drawn as given, never divided here.
        const points: LineDataPoint[] = [];
        if (this.params._unionAxis === true) {
            // On a detail page the chart's axis is the union of its days and the pair's (Y2-CMP): the pair's own days, which the chart finds by date
            for (const point of resolvedData) {
                // A rate is a finite number above 0: anything else draws no point
                const value = parseFxRate(point.value);
                if (value !== null) points.push({date: point.date, value});
            }
            return points;
        }

        // Build date→value lookup, then align to base chart's date axis
        const lookup = new Map(resolvedData.map((d) => [d.date, d.value]));
        for (const bd of baseData) {
            const value = parseFxRate(lookup.get(bd.date));
            if (value !== null) points.push({date: bd.date, value});
        }

        return points;
    }

    /**
     * Override render() for FxPairSignal: in percentage mode, normalize to the
     * signal's OWN first value (not the base chart's p0).
     *
     * Rationale: FxPair comparison data has a completely different scale
     * (e.g. EUR/USD ~1.10 vs GBP/JPY ~190). Normalizing both curves to their
     * own starting point makes them start at 0% and shows relative movement,
     * which is the only meaningful comparison in percentage mode.
     */
    override render(baseData: LineDataPoint[], viewMode: 'absolute' | 'percentage'): RenderedSignal {
        const absData = this.computePoints(baseData);

        let data = absData;
        if (viewMode === 'percentage' && absData.length > 0) {
            const p0 = absData[0].value; // OWN first value, not base chart's
            data = absData.map((d) => rebasePoint(d, p0));
        }

        return {
            id: this.id,
            label: this.getLabel(),
            data,
            color: drawnSignalColour(this.style.color),
            lineWidth: this.style.lineWidth,
            lineType: this.style.lineType,
            markerStart: this.style.markerStart,
            markerEnd: this.style.markerEnd,
            yAxisIndex: 0,
            aggregationProfile: 'last_with_range',
            connectNulls: false,
            ...(this.params._unionAxis === true ? {extendsAxis: true} : {}),
        };
    }

    getLabel(): string {
        const slug = String(this.params.pairSlug || '');
        const isInverted = Boolean(this.params._inverted);
        if (!slug) return ChartSignal.text('chartSettings.signals.fxPair', {});
        const [a, b] = slug.split('-');
        const base = isInverted ? b : a;
        const quote = isInverted ? a : b;
        const baseFlag = getCurrencyInfo(base).flag_emoji;
        const quoteFlag = getCurrencyInfo(quote).flag_emoji;
        return `${baseFlag} ${base} → ${quoteFlag} ${quote}`;
    }
}
