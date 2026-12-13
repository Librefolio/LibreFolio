/**
 * CompoundSignal — Synthetic signal: compound growth (exponential / interesse composto).
 *
 * Mathematical formula (for reference):
 *   absolute:   y(t) = y0 × (1 + offset/100) × (1 + rate)^t
 *   percentage: pct(t) = ((y(t) / y0) − 1) × 100
 *   where t = daysSinceStart / 365, rate = annualRate / 100
 *
 * Since we need ALL data points in sequence, we compute iteratively: each point multiplies the
 * previous value by the daily growth factor raised to the days elapsed since the previous point
 * (one Math.pow() call per point, on the gap between two points), so a gap in the data compounds
 * correctly. This is equivalent to the closed form above, in O(N) steps.
 *
 * Unlimited instances per chart.
 *
 * For detailed mathematical theory, see:
 * docs/financial-theory/technical-analysis/synthetic-benchmarks/compound.en.md
 *
 * @financial-math-exception A what-if curve: compound growth drawn from the annual rate and the offset the
 * user enters, to compare with the series on screen. It is a hypothetical path, not a figure of the user's
 * holdings, so it stays in the browser (developer docs, financial_math/layer_rules.md, rule 6).
 */

import {ChartSignal, type SignalParamDescriptor} from './ChartSignal';
import type {LineDataPoint} from '$lib/components/charts/LineChart.svelte';
import {formatPercent} from '$lib/utils/core/formatPercent';

export class CompoundSignal extends ChartSignal {
    static override signalType = 'compound';
    static override displayName = 'Compound Growth'; // i18n: 'signals.compound'
    static override icon = '📊';
    static category: 'indicator' | 'comparison' | 'benchmark' = 'benchmark';
    static docsPath = 'financial-theory/technical-analysis/synthetic-benchmarks/compound/';

    static override paramDescriptors: SignalParamDescriptor[] = [
        {
            key: 'annualRate',
            label: 'Annual Rate',
            type: 'number',
            default: 8,
            min: -100,
            max: 1000,
            step: 0.5,
            suffix: 'percentPerYear',
            tooltip: 'chartSettings.tooltips.annualRate',
        },
        {
            key: 'offset',
            label: 'Offset',
            type: 'number',
            default: 0,
            min: -100,
            max: 100,
            step: 0.5,
            suffix: '%',
            tooltip: 'chartSettings.tooltips.offset',
        },
    ];

    computePoints(baseData: LineDataPoint[]): LineDataPoint[] {
        if (!baseData.length) return [];

        const rate = Number(this.params.annualRate ?? 8) / 100;
        const offset = Number(this.params.offset ?? 0) / 100;
        const y0 = baseData[0].value;

        // Starting value with offset applied
        const startValue = y0 * (1 + offset);

        // Daily growth factor: (1 + rate)^(1/365)
        // We compute this once and multiply iteratively, which is much cheaper
        // than calling Math.pow() for every single data point.
        const dailyFactor = Math.pow(1 + rate, 1 / 365);

        const result: LineDataPoint[] = [];
        let currentValue = startValue;
        let prevDate = baseData[0].date;

        for (let i = 0; i < baseData.length; i++) {
            const d = baseData[i];
            if (i === 0) {
                result.push({date: d.date, value: startValue});
            } else {
                const daysDelta = ChartSignal.daysBetween(prevDate, d.date);
                currentValue *= Math.pow(dailyFactor, daysDelta);
                prevDate = d.date;
                result.push({date: d.date, value: currentValue});
            }
        }

        return result;
    }

    getLabel(): string {
        const rate = Number(this.params.annualRate ?? 8);
        const offset = Number(this.params.offset ?? 0);
        const label = ChartSignal.text('chartSettings.signals.compoundLabel', {rate: formatPercent(rate, {signed: false, trim: true})});
        // The sign travels with the number: a hard-coded `+` in front of a
        // negative offset reads as `+-5%`, which users reported. The
        // descriptor allows `min: -100`, so a benchmark below the start is a
        // legitimate thing to draw.
        return offset !== 0 ? `${label} ${formatPercent(offset, {trim: true})}` : label;
    }
}
