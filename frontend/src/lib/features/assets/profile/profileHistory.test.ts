/**
 * profileHistory — the big chart of «Storia del dato» (plan 68, E6b; the mock's shot 13): the steps of one voice from
 * its first day, a point where each step starts, coloured by who gave it (a source, or written by hand), and the line
 * closed on the last day. Only the voices whose value is a number get it; a text, a choice, a map do not.
 *
 * And the lanes of its versions (PF-T2, PF-T3, GR-8): the rails of the classification, with a stretch in the colour of who
 * wrote each version; the bands of a datum, each saying who wrote it; the codes a legend names (`shownSources`).
 */
import {describe, expect, it} from 'vitest';
import type {TimelineLane} from '$lib/components/charts/timelineLanes';
import type {ProfileStep, ProfileVoice} from './profileStore';
import {buildHistoryOption, compositionAxis, compositionLanes, historyAxis, historyCharted, historyLane, historyPeriod, historyPoints, shownSources} from './profileHistory';
import {compositionDays} from './profileTabState';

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
    const colors = {line: 'LINE', hand: 'HAND', before: 'BEFORE', card: 'CARD', axisLine: 'AXIS', axisLabel: 'LABEL', gridLine: 'GRID'};

    it('draws one stepped line in the line colour, a hand-written point in its own colour', () => {
        const option = buildHistoryOption(historyPoints(voice('percentage'), STEPS), colors) as unknown as {series: Array<{type: string; step: string; data: Array<{value: [string, number | null]; itemStyle?: {color: string}; symbolSize?: number}>; lineStyle: {color: string}}>};
        const [series] = option.series;
        expect(series.type).toBe('line');
        expect(series.step).toBe('end');
        expect(series.lineStyle.color).toBe('LINE');
        expect(series.data.map((datum) => datum.itemStyle?.color)).toEqual(['LINE', 'LINE', 'HAND', 'LINE', 'LINE']);
        expect((series.data.at(-1) as {symbol?: string}).symbol, 'the closing point draws no dot').toBe('none');
    });

    it('tells who wrote each point by its shape too: a disc of 9, a diamond of 12, a hollow diamond of 11 (GR-8)', () => {
        const steps = [step('2026-10-11', '2026-10-17', '0.0352', 'legacy'), step('2026-10-18', '2026-10-31', '0.0359', 'borsa_italiana'), step('2026-11-01', '2026-11-19', '0.034', 'user')];
        type Datum = {symbol?: string; symbolSize?: number; itemStyle: {color: string; borderColor?: string; borderWidth?: number}};
        const option = buildHistoryOption(historyPoints(voice('percentage'), steps), colors) as unknown as {series: Array<{symbol: string; symbolSize: number; data: Datum[]}>};
        const [series] = option.series;
        const look = series.data.map((datum) => [datum.symbol ?? series.symbol, datum.symbolSize ?? series.symbolSize, datum.itemStyle.color]);
        expect(look.slice(0, 3)).toEqual([
            ['diamond', 11, 'CARD'],
            ['circle', 9, 'LINE'],
            ['diamond', 12, 'HAND'],
        ]);
        expect(series.data[0].itemStyle.borderColor).toBe('BEFORE');
        expect(series.data[0].itemStyle.borderWidth, 'an edge that can be seen').toBeGreaterThanOrEqual(1);
        expect(look[3][0], 'the point that closes the line has no sign').toBe('none');
    });

    it('steps the time axis by days, and writes its labels as days', () => {
        const option = buildHistoryOption(historyPoints(voice('percentage'), STEPS), {...colors, formatDay: (iso: string) => `[${iso}]`}) as unknown as {xAxis: {minInterval: number; axisLabel: {formatter: (value: number) => string}}};
        expect(option.xAxis.minInterval).toBe(24 * 3600 * 1000);
        expect(option.xAxis.axisLabel.formatter(Date.UTC(2026, 10, 8))).toBe('[2026-11-08]');
    });
});

// PF-T2 and GR-8: the versions of the classification, as the lanes of the timeline
describe('compositionLanes', () => {
    const text = {geography: 'Geo', sector: 'Sec', whoLabel: 'Who', day: (iso: string) => `d:${iso}`, who: (source: string) => `w:${source}`, before: 'before the profile (fixture)'};
    const VOICES = {
        geography: [step('2025-11-17', '2026-03-31', {USA: '1'}, 'justetf'), step('2026-04-01', '2026-11-17', {USA: '0.6'}, 'user')],
        sector: [step('2025-11-17', '2026-11-17', {Tech: '1'}, 'legacy')],
    };
    const DAYS = ['2026-04-01', '2025-11-17'];
    const END = '2026-11-17';
    const stretches = (lane: TimelineLane) => lane.segments?.map(({from, to, kind, who}) => [from, to, kind, who]);
    const marks = (lane: TimelineLane) => lane.marks?.map(({day, who}) => [day, who]);

    it('makes one lane for the countries and one for the sectors, each version a pickable mark from oldest to newest', () => {
        const lanes = compositionLanes(VOICES, DAYS, END, text);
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
        const [geography, sector] = compositionLanes(VOICES, DAYS, END, text);
        expect(geography.marks?.map((mark) => mark.who)).toEqual(['source', 'hand']);
        expect(sector.marks?.map((mark) => mark.who)).toEqual(['before']);
    });

    it('gives each mark a tooltip with its day and who wrote it, in the words the caller supplies', () => {
        const [geography] = compositionLanes(VOICES, DAYS, END, text);
        expect(geography.marks?.[1].tip).toEqual({title: 'd:2026-04-01', rows: [['Who', 'w:user']]});
    });

    it('writes the true day of a version the period cut, and no day for a value from before the profile (GR-D42)', () => {
        const cut = {
            geography: [{...step('2026-01-01', '2026-11-17', {USA: '1'}, 'justetf'), opened_on: '2025-10-04'} as ProfileStep],
            sector: [{...step('2026-01-01', '2026-11-17', {Tech: '1'}, 'legacy'), opened_on: '2019-03-01'} as ProfileStep],
        };
        const [geography, sector] = compositionLanes(cut, ['2026-01-01'], END, text);
        expect(geography.marks?.[0]).toMatchObject({day: '2026-01-01', tip: {title: 'd:2025-10-04', rows: [['Who', 'w:justetf']]}});
        expect(sector.marks?.[0].tip).toEqual({title: 'before the profile (fixture)', rows: [['Who', 'w:legacy']]});
    });

    it('marks only the days the stepper offers: a day merged into a newer one has no mark of its own', () => {
        const [geography] = compositionLanes(VOICES, ['2026-04-01'], END, text);
        expect(geography.marks?.map((mark) => mark.day)).toEqual(['2026-04-01']);
    });

    it('keeps both lanes when a voice has no version: a rail with nothing on it', () => {
        const lanes = compositionLanes({geography: VOICES.geography}, DAYS, END, text);
        expect(lanes).toHaveLength(2);
        expect(lanes[1]).toMatchObject({rail: true, marks: [], segments: []});
    });

    describe('the stretches of the rail (GR-D43)', () => {
        it('are in the colour of who wrote each version, up to the next one, the last to the end of the axis', () => {
            const [geography] = compositionLanes(VOICES, DAYS, END, text);
            expect(geography.rail).toBe(true);
            expect(stretches(geography)).toEqual([
                ['2025-11-17', '2026-04-01', 'thin', 'source'],
                ['2026-04-01', END, 'thin', 'hand'],
            ]);
        });

        it('are none for a value from before the profile: grey, though the value is there, up to the first one after it', () => {
            const [, sector] = compositionLanes(VOICES, DAYS, END, text);
            expect(sector).toMatchObject({rail: true, segments: []});
            expect(marks(sector)).toEqual([['2025-11-17', 'before']]);
            const [, followed] = compositionLanes({sector: [step('2025-11-17', '2026-03-31', {Tech: '1'}, 'legacy'), step('2026-04-01', END, {Tech: '0.5'}, 'justetf')]}, DAYS, END, text);
            expect(stretches(followed)).toEqual([['2026-04-01', END, 'thin', 'source']]);
        });

        it('end where a value was emptied by hand: grey after, and the mark still says who did it', () => {
            const emptied = {geography: [step('2025-11-17', '2026-03-31', {USA: '1'}, 'justetf'), step('2026-04-01', '2026-06-30', null, 'user'), step('2026-07-01', END, {USA: '0.6'}, 'justetf')]};
            const [geography] = compositionLanes(emptied, ['2026-07-01', '2026-04-01', '2025-11-17'], END, text);
            expect(stretches(geography)).toEqual([
                ['2025-11-17', '2026-04-01', 'thin', 'source'],
                ['2026-07-01', END, 'thin', 'source'],
            ]);
            expect(marks(geography)).toEqual([
                ['2025-11-17', 'source'],
                ['2026-04-01', 'hand'],
                ['2026-07-01', 'source'],
            ]);
        });

        it('follow every version, also one the stepper merged into a newer one: the colour changes there without a mark', () => {
            // By hand on 01/09; justETF gives the countries on 04/10 and the sectors on 11/10, both «as of 30/09»
            const dated = (date: string, through: string, value: unknown) => ({...step(date, through, value, 'justetf'), opened_on: date, source_date: '2026-09-30'}) as ProfileStep;
            const merged = {
                geography: [{...step('2026-09-01', '2026-10-03', {USA: '1'}, 'user'), opened_on: '2026-09-01', source_date: null} as ProfileStep, dated('2026-10-04', END, {USA: '0.6', JPN: '0.4'})],
                sector: [dated('2026-10-11', END, {Tech: '1'})],
            };
            const days = compositionDays(merged);
            expect(days, 'precondition: of the two days of justETF the stepper offers one').toEqual(['2026-10-11', '2026-09-01']);

            const [geography, sector] = compositionLanes(merged, days, END, text);
            expect(stretches(geography)).toEqual([
                ['2026-09-01', '2026-10-04', 'thin', 'hand'],
                ['2026-10-04', END, 'thin', 'source'],
            ]);
            expect(marks(geography), 'nothing marks 04/10').toEqual([['2026-09-01', 'hand']]);
            expect(stretches(sector)).toEqual([['2026-10-11', END, 'thin', 'source']]);
            expect(marks(sector)).toEqual([['2026-10-11', 'source']]);
        });
    });
});

describe('shownSources — who the legend names (GR-D46)', () => {
    const named = (...args: Parameters<typeof shownSources>) => [...shownSources(...args)].sort();
    const MANY = [step('2026-01-01', '2026-01-31', '1', 'legacy'), step('2026-02-01', '2026-02-28', '2', 'justetf'), step('2026-03-01', '2026-03-31', null, 'user'), step('2026-04-01', '2026-04-30', '3', 'justetf'), step('2026-05-01', '2026-05-31', '4', 'borsa_italiana')];

    it('names each code once, for every version when each has its mark', () => {
        expect(named(MANY)).toEqual(['borsa_italiana', 'justetf', 'legacy', 'user']);
        expect(named([])).toEqual([]);
    });

    it('names the versions that have a mark, whatever their value', () => {
        expect(named(MANY, ['2026-01-01', '2026-03-01'])).toEqual(expect.arrayContaining(['legacy', 'user']));
    });

    it('names a version with no mark when it colours its stretch', () => {
        expect(named(MANY, ['2026-05-01']), 'justETF wrote two stretches').toEqual(['borsa_italiana', 'justetf']);
    });

    it('leaves out who has neither: before the profile and an emptying colour nothing', () => {
        expect(named([MANY[0], MANY[2]], [])).toEqual([]);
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

describe('historyLane — the datum of «Storia del dato» (PF-T3)', () => {
    const TEXT_VOICE = {key: 'replication', shape: 'choice', groups: ['fund'], volatile: false} as unknown as ProfileVoice;
    const MAP_VOICE = {key: 'geography', shape: 'map', groups: ['classification'], volatile: false} as unknown as ProfileVoice;
    const STEPS = [
        {date: '2026-08-14', through: '2026-09-30', value: 'full', source: 'justetf', update_id: 1},
        {date: '2026-10-01', through: '2026-12-16', value: 'sampled', source: 'user', update_id: 2},
    ] as ProfileStep[];
    const TEXT = {label: 'Replication', whoLabel: 'Who', whenLabel: 'True from', day: (iso: string) => `day ${iso}`, who: (source: string) => `by ${source}`, value: (stored: unknown) => `value ${String(stored)}`, before: 'before the profile (fixture)'};

    it('draws one band per period a value was true, with the value written inside, up to the next one', () => {
        const lane = historyLane(TEXT_VOICE, STEPS, '2026-12-16', undefined, TEXT);
        expect(lane).toMatchObject({id: 'replication', label: 'Replication'});
        expect(lane.segments?.map(({from, to, kind, text}) => ({from, to, kind, text}))).toEqual([
            {from: '2026-08-14', to: '2026-10-01', kind: 'text', text: 'value full'},
            {from: '2026-10-01', to: '2026-12-16', kind: 'text', text: 'value sampled'},
        ]);
        expect(lane.segments?.[0].tip).toEqual({title: 'value full', rows: [['True from', 'day 2026-08-14']]});
    });

    it('says «true from: before the profile» of a value from before it, never the day, which is a convention (GR-D42)', () => {
        const [first] = historyLane(voice('text'), [step('2026-08-14', '2026-11-17', 'full', 'legacy')], '2026-11-17', undefined, TEXT).segments!;
        expect(first.tip?.rows).toEqual([['True from', 'by legacy']]);
    });

    it('puts the mark of each version on the day it is true from, in the tone of who wrote it', () => {
        const lane = historyLane(TEXT_VOICE, STEPS, '2026-12-16', undefined, TEXT);
        expect(lane.marks?.map(({day, who, pickable}) => ({day, who, pickable}))).toEqual([
            {day: '2026-08-14', who: 'source', pickable: true},
            {day: '2026-10-01', who: 'hand', pickable: true},
        ]);
        expect(lane.marks?.[1].tip).toEqual({title: 'day 2026-10-01', rows: [['Who', 'by user']]});
    });

    it('lights the band that holds the day chosen, the last band up to its end', () => {
        const on = (cursor?: string) => historyLane(TEXT_VOICE, STEPS, '2026-12-16', cursor, TEXT).segments?.map((segment) => segment.on);
        expect(on('2026-09-30')).toEqual([true, false]);
        expect(on('2026-10-01')).toEqual([false, true]);
        expect(on('2026-12-16')).toEqual([false, true]);
        expect(on()).toEqual([false, false]);
    });

    it('draws a distribution as thin bands: it has no room for a text', () => {
        const lane = historyLane(MAP_VOICE, [{date: '2026-08-31', through: '2026-12-16', value: {CHN: '1'}, source: 'justetf', update_id: 7}] as ProfileStep[], '2026-12-16', undefined, TEXT);
        expect(lane.segments).toHaveLength(1);
        expect(lane.segments?.[0]).toMatchObject({from: '2026-08-31', to: '2026-12-16', kind: 'thin', who: 'source'});
        expect(lane.segments?.[0].text).toBeUndefined();
    });

    it('draws a plan (a table) as thin bands too: its days would read against the band’s own', () => {
        const PLAN = {key: 'coupon_schedule', shape: 'table', groups: ['bond'], volatile: false} as unknown as ProfileVoice;
        const lane = historyLane(PLAN, [{date: '2026-08-31', through: '2026-12-16', value: [{from: '2026-01-01', to: '2030-01-01'}], source: 'user', update_id: 8}] as ProfileStep[], '2026-12-16', undefined, TEXT);
        expect(lane.segments?.map((segment) => segment.kind)).toEqual(['thin']);
    });

    it('writes a long text on one line, and clips it in the tooltip', () => {
        const long = `A fund.\n\nIt follows ${'an index '.repeat(20)}`;
        const lane = historyLane(TEXT_VOICE, [{date: '2026-08-14', through: '2026-12-16', value: long, source: 'justetf', update_id: 9}] as ProfileStep[], '2026-12-16', undefined, {...TEXT, value: String});
        expect(lane.segments?.[0].text).toMatch(/^A fund\. It follows an index /);
        expect(lane.segments?.[0].text).not.toContain('\n');
        expect(lane.segments?.[0].tip?.title.length).toBeLessThanOrEqual(81);
        expect(lane.segments?.[0].tip?.title.endsWith('…')).toBe(true);
    });

    it('writes «—» on the band of a cleared value', () => {
        const lane = historyLane(TEXT_VOICE, [{date: '2026-08-14', through: '2026-12-16', value: null, source: 'user', update_id: 3}] as ProfileStep[], '2026-12-16', undefined, TEXT);
        expect(lane.segments?.[0].text).toBe('—');
        expect(lane.segments?.[0].who, 'in the colour of who cleared it').toBe('hand');
    });

    describe('who wrote it (GR-8)', () => {
        const at = (date: string, value: unknown, source: string, extra: Partial<ProfileStep> = {}) => ({date, through: '2026-12-16', value, source, update_id: 1, ...extra}) as ProfileStep;
        const THREE = [at('2026-08-01', 'full', 'legacy'), at('2026-09-01', 'sampled', 'justetf'), at('2026-10-01', 'swap', 'user')];

        it('is on each band, with its name in the caller’s words', () => {
            const lane = historyLane(TEXT_VOICE, THREE, '2026-12-16', undefined, TEXT);
            expect(lane.segments?.map(({kind, who, whoName}) => [kind, who, whoName])).toEqual([
                ['text', 'before', 'by legacy'],
                ['text', 'source', 'by justetf'],
                ['text', 'hand', 'by user'],
            ]);
            expect(lane.rail ?? false, 'bands have no rail').toBe(false);
        });

        it.each([
            ['text', true],
            ['choice', false],
            ['percentage', false],
            ['number', false],
            ['amount', false],
            ['date', false],
            ['country', false],
        ])('lets only a free text be shortened: %s (GR-D45)', (shape, shorten) => {
            const lane = historyLane({...TEXT_VOICE, shape} as ProfileVoice, THREE, '2026-12-16', undefined, TEXT);
            expect(lane.segments?.map((segment) => segment.shorten ?? false)).toEqual([shorten, shorten, shorten]);
        });

        it.each(['map', 'table'])('is the colour of a stretch on a rail for a %s: none before the profile, none after an emptying', (shape) => {
            const lane = historyLane({...MAP_VOICE, shape} as ProfileVoice, [...THREE, at('2026-11-01', null, 'user'), at('2026-12-01', 'again', 'justetf')], '2026-12-16', '2026-11-01', TEXT);
            expect(lane.rail).toBe(true);
            expect(lane.segments?.map(({from, to, kind, who}) => [from, to, kind, who])).toEqual([
                ['2026-09-01', '2026-10-01', 'thin', 'source'],
                ['2026-10-01', '2026-11-01', 'thin', 'hand'],
                ['2026-12-01', '2026-12-16', 'thin', 'source'],
            ]);
            expect(
                lane.marks?.map(({day, who}) => [day, who]),
                'every version keeps its mark',
            ).toEqual([
                ['2026-08-01', 'before'],
                ['2026-09-01', 'source'],
                ['2026-10-01', 'hand'],
                ['2026-11-01', 'hand'],
                ['2026-12-01', 'source'],
            ]);
        });

        it('titles a mark with the true day of its version, and before the profile with those words and no day (GR-D42)', () => {
            const lane = historyLane(TEXT_VOICE, [at('2026-08-01', 'full', 'legacy', {opened_on: '2019-03-01'}), at('2026-09-01', 'sampled', 'justetf', {opened_on: '2026-08-28'})], '2026-12-16', undefined, TEXT);
            expect(lane.marks?.map((mark) => mark.tip)).toEqual([
                {title: 'before the profile (fixture)', rows: [['Who', 'by legacy']]},
                {title: 'day 2026-08-28', rows: [['Who', 'by justetf']]},
            ]);
        });
    });
});

describe('historyAxis and historyPeriod (PF-T3, PF-D41)', () => {
    const STEPS = [{date: '2026-03-01'}, {date: '2026-10-01'}] as ProfileStep[];

    it('runs from the first value to today, or to «a» when «a» is later: the whole history, whatever the period', () => {
        expect(historyAxis(STEPS, {start: '2026-09-01', end: '2026-12-16', all: false}, '2026-12-16')).toEqual({start: '2026-03-01', end: '2026-12-16'});
        expect(historyAxis(STEPS, {start: '2026-09-01', end: '2027-01-31', all: false}, '2026-12-16')).toEqual({start: '2026-03-01', end: '2027-01-31'});
        expect(historyAxis(STEPS, undefined, '2026-12-16')).toEqual({start: '2026-03-01', end: '2026-12-16'});
    });

    it('widens back when «a» is before the first value, so its mark stays on the axis', () => {
        expect(historyAxis(STEPS, {start: '2026-01-01', end: '2026-02-01', all: false}, '2026-12-16').start).toBe('2026-02-01');
    });

    it('never narrower than 30 days: a datum written today still has an axis', () => {
        expect(historyAxis([{date: '2026-12-16'}] as ProfileStep[], undefined, '2026-12-16')).toEqual({start: '2026-11-16', end: '2026-12-16'});
    });

    it('the band is the page’s period, cut to the axis; «Tutti» starts where the axis does', () => {
        const axis = {start: '2026-03-01', end: '2026-12-16'};
        expect(historyPeriod(axis, {start: '2026-09-01', end: '2026-11-30', all: false})).toEqual({from: '2026-09-01', to: '2026-11-30'});
        expect(historyPeriod(axis, {start: '2025-01-01', end: '2026-12-16', all: false})).toEqual({from: '2026-03-01', to: '2026-12-16'});
        expect(historyPeriod(axis, {start: '1900-01-01', end: '2026-12-16', all: true})).toEqual({from: '2026-03-01', to: '2026-12-16'});
        expect(historyPeriod(axis, undefined)).toBeUndefined();
    });
});
