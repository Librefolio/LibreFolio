/**
 * FxPairSignal — which rates of a pair are drawn (K6-2).
 *
 * `computePoints()` turns the pair's rates, already in the direction the signal shows (DF-8h-7), into the points of the
 * overlay, on two paths: the pair's own days (`_unionAxis`, the detail pages) and the days of the chart.
 *
 * Contract: a point is drawn only for a finite rate above 0, on both paths; in the percentage view 0% is the first rate
 * drawn. A filter that leaves out only an absent rate and 0 draws a negative rate, NaN and ±Infinity, and fails here.
 *
 * Date alignment and labels are pinned in `__tests__/comparisonSignals.test.ts`.
 *
 * Registered in `scripts/test_runner/_frontend_fx.py`, `front_fx_unit`.
 */
import {describe, expect, it} from 'vitest';
import type {LineDataPoint} from '$lib/components/charts/LineChart.svelte';
import type {SignalStyle} from './ChartSignal';
import {FxPairSignal} from './FxPairSignal';

const style: SignalStyle = {color: '#3b82f6', lineWidth: 2, lineType: 'solid', markerStart: null, markerEnd: null};

const FIRST = '2026-03-02';
const ODD = '2026-03-03';
const LAST = '2026-03-04';

/** The chart's own days: the three the pair answers for. */
const chart: LineDataPoint[] = [
    {date: FIRST, value: 100},
    {date: ODD, value: 101},
    {date: LAST, value: 102},
];

/** A sound rate, the odd one, another sound rate. */
function rates(odd: unknown): LineDataPoint[] {
    return [
        {date: FIRST, value: 1.25},
        {date: ODD, value: odd as number},
        {date: LAST, value: 0.5},
    ];
}

const PATHS: Array<{path: string; unionAxis: boolean}> = [
    {path: 'the pair’s own days (_unionAxis)', unionAxis: true},
    {path: 'aligned to the chart’s days', unionAxis: false},
];

function signal(unionAxis: boolean, data: LineDataPoint[]): FxPairSignal {
    return new FxPairSignal('fx-1', style, {pairSlug: 'EUR-USD', _resolvedData: data, ...(unionAxis ? {_unionAxis: true} : {})});
}

describe.each(PATHS)('FxPairSignal.computePoints — $path', ({unionAxis}) => {
    const drawn = (odd: unknown) => signal(unionAxis, rates(odd)).computePoints(chart);
    const soundOnly = [
        {date: FIRST, value: 1.25},
        {date: LAST, value: 0.5},
    ];

    it.each<[string, unknown]>([
        ['a negative rate', -1.25],
        ['NaN', Number.NaN],
        ['+Infinity', Number.POSITIVE_INFINITY],
        ['-Infinity', Number.NEGATIVE_INFINITY],
        ['0', 0],
        ['null', null],
        ['undefined', undefined],
    ])('%s is not drawn, the sound rates around it are', (_label, odd) => {
        expect(drawn(odd)).toStrictEqual(soundOnly);
    });

    it('every sound rate is drawn, on its own date', () => {
        expect(drawn(4)).toStrictEqual(rates(4));
    });
});

describe.each(PATHS)('FxPairSignal.render, percentage view — $path', ({unionAxis}) => {
    const sound: LineDataPoint[] = [
        {date: ODD, value: 1.25},
        {date: LAST, value: 0.5},
    ];

    it.each<[string, LineDataPoint[]]>([
        ['a sound series', sound],
        ['a series that starts on a negative rate', [{date: FIRST, value: -1.25}, ...sound]],
    ])('%s: 0% is the first sound rate (1.25), then 0.5 is -60%', (_label, data) => {
        const rendered = signal(unionAxis, data).render(chart, 'percentage').data;

        expect(rendered.map((point) => point.date)).toEqual([ODD, LAST]);
        expect(rendered[0].value).toBeCloseTo(0, 10);
        expect(rendered[1].value).toBeCloseTo(-60, 10);
    });
});
