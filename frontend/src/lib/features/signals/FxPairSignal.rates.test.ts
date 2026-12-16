/**
 * FxPairSignal — which rates of a pair are drawn (K6-2).
 *
 * `computePoints()` turns the pair's stored rates into the points of the overlay, on two paths: the pair's own days
 * (`_unionAxis`, the detail pages) and the days of the chart. Both left out only an absent rate and 0, so a negative
 * rate or a NaN was drawn, and inverted as well.
 *
 * Contract: a point is drawn only for a finite rate above 0, straight or inverted (`_inverted`), on both paths.
 *
 * RED (before the cure): a negative rate, NaN, +Infinity and -Infinity are drawn. GUARD (green before and after): 0 and
 * an absent rate are left out, a sound rate is drawn as it is, or as 1 / rate.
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

/** A sound rate, the odd one, another sound rate. 1.25 and 0.5 have exact inverses (0.8 and 2). */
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

const DIRECTIONS: Array<{direction: string; inverted: boolean; sound: [number, number]}> = [
    {direction: 'straight', inverted: false, sound: [1.25, 0.5]},
    {direction: 'inverted', inverted: true, sound: [0.8, 2]},
];

const CASES = PATHS.flatMap((path) => DIRECTIONS.map((direction) => ({...path, ...direction})));

function signal(unionAxis: boolean, inverted: boolean, data: LineDataPoint[]): FxPairSignal {
    return new FxPairSignal('fx-1', style, {pairSlug: 'EUR-USD', _inverted: inverted, _resolvedData: data, ...(unionAxis ? {_unionAxis: true} : {})});
}

describe.each(CASES)('FxPairSignal.computePoints — $path, $direction', ({unionAxis, inverted, sound}) => {
    const drawn = (odd: unknown) => signal(unionAxis, inverted, rates(odd)).computePoints(chart);
    const soundOnly = [
        {date: FIRST, value: sound[0]},
        {date: LAST, value: sound[1]},
    ];

    it.each<[string, number]>([
        ['a negative rate', -1.25],
        ['NaN', Number.NaN],
        ['+Infinity', Number.POSITIVE_INFINITY],
        ['-Infinity', Number.NEGATIVE_INFINITY],
    ])('RED: %s is not drawn, the sound rates around it are', (_label, odd) => {
        expect(drawn(odd)).toStrictEqual(soundOnly);
    });

    it.each<[string, unknown]>([
        ['0', 0],
        ['null', null],
        ['undefined', undefined],
    ])('GUARD: %s is not drawn, the sound rates around it are', (_label, odd) => {
        expect(drawn(odd)).toStrictEqual(soundOnly);
    });

    it('GUARD: every sound rate is drawn, on its own date', () => {
        expect(drawn(4).map((point) => point.date)).toEqual([FIRST, ODD, LAST]);
        expect(drawn(4).map((point) => point.value)).toEqual([sound[0], inverted ? 0.25 : 4, sound[1]]);
    });
});

describe.each(DIRECTIONS)('FxPairSignal.render — percentage view over a series that starts on a bad rate, $direction', ({inverted}) => {
    const sound: LineDataPoint[] = [
        {date: ODD, value: 1.25},
        {date: LAST, value: 0.5},
    ];

    /** 0% on the first sound rate, then straight 1.25 → 0.5 is -60 %, inverted 0.8 → 2 is +150 %. */
    function expectFromFirstSound(unionAxis: boolean, data: LineDataPoint[]) {
        const rendered = signal(unionAxis, inverted, data).render(chart, 'percentage').data;

        expect(rendered.map((point) => point.date)).toEqual([ODD, LAST]);
        expect(rendered[0].value).toBeCloseTo(0, 10);
        expect(rendered[1].value).toBeCloseTo(inverted ? 150 : -60, 10);
    }

    it.each(PATHS)('GUARD: $path — 0% is the first rate of a sound series', ({unionAxis}) => {
        expectFromFirstSound(unionAxis, sound);
    });

    it.each(PATHS)('RED: $path — 0% is the first sound rate, never the negative one before it', ({unionAxis}) => {
        expectFromFirstSound(unionAxis, [{date: FIRST, value: -1.25}, ...sound]);
    });
});
