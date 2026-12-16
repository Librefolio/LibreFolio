/**
 * profileHistory — the big chart of «Storia del dato» (plan 68, E6b; the mock's shot 13): the steps of one voice from
 * its first day, a point where each step starts, coloured by who gave it (a source, or written by hand), and the line
 * closed on the last day. Only the voices whose value is a number get it; a text, a choice, a map do not.
 */
import {describe, expect, it} from 'vitest';
import type {ProfileStep, ProfileVoice} from './profileStore';
import {buildHistoryOption, compositionAxis, compositionLanes, historyPoints, historyCharted} from './profileHistory';

function voice(shape: string, extra: Partial<ProfileVoice> = {}): ProfileVoice {
    return {key: 'yield_gross', shape, groups: ['bond'], volatile: true, ...extra} as unknown as ProfileVoice;
}

function step(date: string, through: string, value: unknown, source: string): ProfileStep {
    return {date, through, value, source, update_id: 1} as unknown as ProfileStep;
}

const STEPS = [step('2026-10-11', '2026-10-17', '0.0352', 'borsa_italiana'), step('2026-10-18', '2026-10-31', '0.0359', 'borsa_italiana'), step('2026-11-01', '2026-11-07', '0.034', 'user'), step('2026-11-08', '2026-11-19', '0.0361', 'borsa_italiana')];

describe('historyCharted', () => {
    it('charts a number, a percentage and an amount; never a text, a choice or a map', () => {
        expect(['number', 'percentage', 'amount'].map((shape) => historyCharted(voice(shape)))).toEqual([true, true, true]);
        expect(['text', 'choice', 'map', 'date', 'country', 'table'].map((shape) => historyCharted(voice(shape)))).toEqual([false, false, false, false, false, false]);
    });
});

describe('historyPoints', () => {
    it('puts a point where each step starts, with who gave it, and closes the line on the last day', () => {
        const points = historyPoints(voice('percentage'), STEPS);
        expect(points.map((point) => [point.date, point.value, point.byHand, point.marked])).toEqual([
            ['2026-10-11', 3.52, false, true],
            ['2026-10-18', 3.59, false, true],
            ['2026-11-01', 3.4, true, true],
            ['2026-11-08', 3.61, false, true],
            ['2026-11-19', 3.61, false, false],
        ]);
    });

    it('keeps the stored value of each step, for the tooltip to write it as the profile does', () => {
        const points = historyPoints(voice('percentage'), STEPS);
        expect(points.map((point) => point.stored)).toEqual(['0.0352', '0.0359', '0.034', '0.0361', '0.0361']);
    });

    it('draws an amount in the currency of the last reading: a step in another currency breaks the line (§3.7)', () => {
        const amount = voice('amount', {key: 'fund_size'});
        const points = historyPoints(amount, [step('2026-09-01', '2026-09-30', {amount: '50000000', currency: 'USD'}, 'justetf'), step('2026-10-01', '2026-10-31', {amount: '52000000', currency: 'EUR'}, 'justetf'), step('2026-11-01', '2026-11-19', {amount: '55000000', currency: 'EUR'}, 'justetf')]);
        expect(points.map((point) => point.value)).toEqual([null, 52000000, 55000000, 55000000]);
    });

    it('breaks the line over a step left empty', () => {
        const points = historyPoints(voice('number'), [step('2026-10-01', '2026-10-09', '2.1', 'user'), step('2026-10-10', '2026-10-19', null, 'user'), step('2026-10-20', '2026-10-20', '2.3', 'borsa_italiana')]);
        expect(points.map((point) => point.value)).toEqual([2.1, null, 2.3]);
    });
});

describe('buildHistoryOption', () => {
    const colors = {line: 'LINE', hand: 'HAND', axisLine: 'AXIS', axisLabel: 'LABEL', gridLine: 'GRID'};

    it('draws one stepped line in the line colour, a hand-written point in its own colour', () => {
        const option = buildHistoryOption(historyPoints(voice('percentage'), STEPS), colors) as unknown as {series: Array<{type: string; step: string; data: Array<{value: [string, number | null]; itemStyle?: {color: string}; symbolSize?: number}>; lineStyle: {color: string}}>};
        const [series] = option.series;
        expect(series.type).toBe('line');
        expect(series.step).toBe('end');
        expect(series.lineStyle.color).toBe('LINE');
        expect(series.data.map((datum) => datum.itemStyle?.color)).toEqual(['LINE', 'LINE', 'HAND', 'LINE', 'LINE']);
        expect((series.data.at(-1) as {symbol?: string}).symbol, 'the closing point draws no dot').toBe('none');
        expect((series as unknown as {symbolSize: number}).symbolSize, 'a dot on every step').toBeGreaterThan(0);
    });

    it('steps the time axis by days, and writes its labels as days', () => {
        const option = buildHistoryOption(historyPoints(voice('percentage'), STEPS), {...colors, formatDay: (iso: string) => `[${iso}]`}) as unknown as {xAxis: {minInterval: number; axisLabel: {formatter: (value: number) => string}}};
        expect(option.xAxis.minInterval).toBe(24 * 3600 * 1000);
        expect(option.xAxis.axisLabel.formatter(Date.UTC(2026, 10, 8))).toBe('[2026-11-08]');
    });
});

// PF-T2: the versions of the classification, as the lanes of the timeline (plan PF, lot PF-T2)
describe('compositionLanes', () => {
    const text = {geography: 'Geo', sector: 'Sec', whoLabel: 'Who', day: (iso: string) => `d:${iso}`, who: (source: string) => `w:${source}`};
    const VOICES = {
        geography: [step('2025-11-17', '2026-03-31', {USA: '1'}, 'justetf'), step('2026-04-01', '2026-11-17', {USA: '0.6'}, 'user')],
        sector: [step('2025-11-17', '2026-11-17', {Tech: '1'}, 'legacy')],
    };
    const DAYS = ['2026-04-01', '2025-11-17'];

    it('makes one lane for the countries and one for the sectors, each version a pickable mark from oldest to newest', () => {
        const lanes = compositionLanes(VOICES, DAYS, text);
        expect(lanes.map((lane) => [lane.id, lane.label])).toEqual([
            ['geography', 'Geo'],
            ['sector', 'Sec'],
        ]);
        expect(lanes[0].marks?.map((mark) => [mark.day, mark.pickable])).toEqual([
            ['2025-11-17', true],
            ['2026-04-01', true],
        ]);
    });

    it('says who wrote a version: a source, a hand, or the value from before the profile', () => {
        const [geography, sector] = compositionLanes(VOICES, DAYS, text);
        expect(geography.marks?.map((mark) => mark.who)).toEqual(['source', 'hand']);
        expect(sector.marks?.map((mark) => mark.who)).toEqual(['before']);
    });

    it('gives each mark a tooltip with its day and who wrote it, in the words the caller supplies', () => {
        const [geography] = compositionLanes(VOICES, DAYS, text);
        expect(geography.marks?.[1].tip).toEqual({title: 'd:2026-04-01', rows: [['Who', 'w:user']]});
    });

    it('draws only the days the stepper offers: a day merged into a newer one has no mark of its own', () => {
        const [geography] = compositionLanes(VOICES, ['2026-04-01'], text);
        expect(geography.marks?.map((mark) => mark.day)).toEqual(['2026-04-01']);
    });

    it('keeps both lanes when a voice has no version, with no marks', () => {
        const lanes = compositionLanes({geography: VOICES.geography}, DAYS, text);
        expect(lanes).toHaveLength(2);
        expect(lanes[1].marks).toEqual([]);
    });
});

describe('compositionAxis', () => {
    const DAYS = ['2026-04-01', '2025-11-17'];

    it('runs from the period’s first day to its last', () => {
        expect(compositionAxis(DAYS, {start: '2025-01-01', end: '2026-11-17', all: false})).toEqual({start: '2025-01-01', end: '2026-11-17'});
    });

    it('opens on the oldest version for «Tutti»', () => {
        expect(compositionAxis(DAYS, {start: '2000-01-01', end: '2026-11-17', all: true})).toEqual({start: '2025-11-17', end: '2026-11-17'});
    });

    it('never cuts a version off, whatever the period says', () => {
        expect(compositionAxis(DAYS, {start: '2026-01-01', end: '2026-02-01', all: false})).toEqual({start: '2025-11-17', end: '2026-04-01'});
    });

    it('stands on the versions alone when the page gives no period', () => {
        expect(compositionAxis(DAYS)).toEqual({start: '2025-11-17', end: '2026-04-01'});
    });
});
