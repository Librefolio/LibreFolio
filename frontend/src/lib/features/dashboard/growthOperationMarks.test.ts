/**
 * The marks of the user's operations on the Growth chart (CO-1): which days hold one, which days share one, and where it stands.
 *
 * Pure: the pixels are handed in. A mark stands on the operation's own day on the daily line, at the height the line has that
 * day, and on the drawn point when the line is summed up by week, month or candle. Groups are formed from the scale alone, so
 * panning never regroups, and two groups are never closer than the gap.
 */
import {describe, expect, it} from 'vitest';
import {daysBetween} from '$lib/utils/dateOnly';
import type {AggregatedResolutionData, BucketInfo} from './growthChartData';
import {groupOperations, isOperationType, markOffsets, OPERATION_GAP_PX, operationsWithin, type OperationHeights, type OperationRow} from './growthOperationMarks';

let nextId = 1;
const op = (date: string, type: string, extra: Partial<OperationRow> = {}): OperationRow => ({id: nextId++, date, type, broker_id: 1, asset_id: 1, quantity: '1', cash: {code: 'EUR', amount: '-10'}, ...extra});

/** A drawn grid: `[start, end]` of each bucket, the point drawn on its last day. */
function entryOf(spans: Array<[string, string]>, kind: 'daily' | 'weekly' | 'ladder' = 'daily'): Pick<AggregatedResolutionData, 'buckets' | 'ladder' | 'resolution'> {
    const buckets = spans.map(([bucketStart, bucketEnd]): BucketInfo => ({date: bucketEnd, bucketStart, bucketEnd, resolution: kind === 'weekly' ? 'weekly' : 'daily'}));
    return {buckets, ladder: kind === 'ladder', resolution: kind === 'weekly' ? 'weekly' : 'daily'};
}
const day = (date: string): [string, string] => [date, date];
const DAILY = entryOf([day('2026-01-01'), day('2026-01-11'), day('2026-01-21'), day('2026-01-31')]);
const LINE: OperationHeights = {lines: [{values: [0, 100, 50, 50], stepped: false}]};
const pixels = (perDay: number) => (date: string) => daysBetween('2026-01-01', date) * perDay;
const NONE = new Set<never>();

const group = (rows: OperationRow[], perDay = 20, heights: OperationHeights = LINE, entry = DAILY, hidden: ReadonlySet<string> = NONE) => groupOperations({rows, hidden: hidden as never, entry, heights, pixelOf: pixels(perDay)});
const shape = (groups: ReturnType<typeof group>) => groups.map((found) => [found.x, found.types.map((mark) => [mark.type, mark.rows.length])]);

describe('groupOperations — a mark per type and day', () => {
    it('two purchases of a day are one mark; a purchase and a dividend are two, in the fixed order', () => {
        const groups = group([op('2026-01-11', 'DIVIDEND'), op('2026-01-11', 'BUY'), op('2026-01-11', 'BUY')]);
        expect(shape(groups)).toEqual([
            [
                '2026-01-11',
                [
                    ['BUY', 2],
                    ['DIVIDEND', 1],
                ],
            ],
        ]);
    });

    it('nothing to mark: no rows, a type without a sign, a day outside the drawn ones, a hidden type', () => {
        expect(group([])).toEqual([]);
        expect(group([op('2026-01-11', 'FEE'), op('2026-01-11', 'TRANSFER')])).toEqual([]);
        expect(group([op('2025-12-31', 'BUY'), op('2026-02-01', 'BUY')])).toEqual([]);
        expect(group([op('2026-01-11', 'BUY'), op('2026-01-11', 'SELL')], 20, LINE, DAILY, new Set(['BUY'])).map((found) => found.types[0].type)).toEqual(['SELL']);
        expect(['BUY', 'SELL', 'DIVIDEND', 'INTEREST', 'REWARD', 'DEPOSIT', 'WITHDRAWAL'].every(isOperationType)).toBe(true);
        expect(isOperationType('ADJUSTMENT')).toBe(false);
    });

    it('rows in any order come out by day, then by id', () => {
        const [first, second] = [op('2026-01-12', 'BUY'), op('2026-01-11', 'BUY')];
        expect(group([first, second], 1)[0].types[0].rows).toEqual([second, first]);
    });
});

describe('operationsWithin — only what the drawn days hold', () => {
    it('drops the rows before the first day and after the last, whatever the answer held, and the types without a mark', () => {
        const [first, last] = [op('2026-01-07', 'BUY'), op('2026-01-15', 'SELL')];
        const rows = [op('2026-01-06', 'BUY'), first, op('2026-01-10', 'FEE'), last, op('2026-01-16', 'REWARD')];
        expect(operationsWithin(rows, {start: '2026-01-07', end: '2026-01-15'})).toEqual([first, last]);
    });

    it('drops nothing by day while the drawn days are not known', () => {
        expect(operationsWithin([op('2026-01-06', 'BUY')], null)).toHaveLength(1);
    });
});

describe('groupOperations — near days', () => {
    const rows = [op('2026-01-05', 'BUY'), op('2026-01-07', 'BUY'), op('2026-01-09', 'BUY')];

    it('share a mark, on the first of them, and split when the zoom gives them room', () => {
        const near = group(rows, OPERATION_GAP_PX / 5);
        expect(shape(near)).toEqual([['2026-01-05', [['BUY', 3]]]]);
        expect(near[0].types[0]).toMatchObject({from: '2026-01-05', to: '2026-01-09', slots: 3});
        expect(shape(group(rows, OPERATION_GAP_PX / 2))).toEqual(rows.map((row) => [row.date, [['BUY', 1]]]));
    });

    it('never leave two groups closer than the gap', () => {
        const many = Array.from({length: 30}, (_, index) => op(`2026-01-${String(index + 1).padStart(2, '0')}`, 'BUY'));
        const at = group(many, 5).map((found) => pixels(5)(found.x));
        expect(at.length).toBeGreaterThan(1);
        at.slice(1).forEach((x, index) => expect(x - at[index]).toBeGreaterThanOrEqual(OPERATION_GAP_PX));
    });

    it('do not regroup when the window is panned', () => {
        const panned = groupOperations({rows, hidden: NONE, entry: DAILY, heights: LINE, pixelOf: (date) => pixels(4)(date) - 733});
        expect(shape(panned)).toEqual(shape(group(rows, 4)));
    });

    it('a type’s span is its own days, not the group’s', () => {
        const [found] = group([op('2026-01-05', 'BUY'), op('2026-01-07', 'SELL'), op('2026-01-07', 'SELL')], 1);
        expect(found.types.map(({type, from, to, slots}) => [type, from, to, slots])).toEqual([
            ['BUY', '2026-01-05', '2026-01-05', 1],
            ['SELL', '2026-01-07', '2026-01-07', 1],
        ]);
    });
});

describe('groupOperations — the height', () => {
    it('is the line’s on its own day: on the segment, or held by a step', () => {
        const row = [op('2026-01-06', 'BUY')];
        expect(group(row)[0].value).toBeCloseTo(50);
        expect(group(row, 20, {lines: [{values: [0, 100, 50, 50], stepped: true}]})[0].value).toBe(0);
    });

    it('is the next line’s where the first has no value yet, and there is no mark where none has', () => {
        const row = [op('2026-01-06', 'BUY')];
        const late = {values: [null, 100, 50, 50], stepped: false};
        expect(group(row, 20, {lines: [late, {values: [7, 7, 7, 7], stepped: true}]})[0].value).toBe(7);
        expect(group(row, 20, {lines: [late]})).toEqual([]);
    });

    it('joins the true values of a line that skips days', () => {
        expect(group([op('2026-01-11', 'BUY')], 20, {lines: [{values: [0, null, 40, 50], stepped: false}]})[0].value).toBeCloseTo(20);
    });

    it('holds the last value after the last point', () => {
        expect(group([op('2026-01-31', 'BUY')], 20, {lines: [{values: [0, 100, 50, null], stepped: true}]})[0].value).toBe(50);
    });
});

describe('groupOperations — summed up lines and candles', () => {
    const weeks = entryOf(
        [
            ['2026-01-01', '2026-01-04'],
            ['2026-01-05', '2026-01-11'],
            ['2026-01-12', '2026-01-18'],
        ],
        'weekly',
    );

    it('stand on the drawn point of their week', () => {
        const [found] = group([op('2026-01-06', 'BUY'), op('2026-01-09', 'BUY')], 20, {lines: [{values: [1, 2, 3], stepped: false}]}, weeks);
        expect(found).toMatchObject({x: '2026-01-11', value: 2, index: 1});
        expect(found.types[0]).toMatchObject({from: '2026-01-05', to: '2026-01-11', slots: 1});
    });

    it('stand on the candle that holds their days: its high, and its low when they go under it', () => {
        const candles = entryOf(
            [
                ['2026-01-01', '2026-01-04'],
                ['2026-01-05', '2026-01-11'],
                ['2026-01-12', '2026-01-18'],
            ],
            'ladder',
        );
        const heights: OperationHeights = {candles: [{high: 9, low: 1}, {high: 8, low: 2}, null]};
        const groups = group([op('2026-01-06', 'BUY'), op('2026-01-11', 'BUY'), op('2026-01-13', 'BUY')], 20, heights, candles);
        expect(groups, 'a candle that is not there holds no mark').toHaveLength(1);
        expect(groups[0]).toMatchObject({x: '2026-01-11', value: 8, low: 2});
        expect(groups[0].types[0].rows).toHaveLength(2);
    });
});

describe('markOffsets — above the line, or below without room', () => {
    it('stacks upwards, one gap apart', () => {
        expect(markOffsets({count: 3, y: 200, topPx: 10, candles: false})).toEqual({below: false, offsets: [-14, -31, -48]});
        expect(markOffsets({count: 1, y: 200, topPx: 10, candles: true})).toEqual({below: false, offsets: [-11]});
    });

    it('goes below when the stack would leave the plot', () => {
        expect(markOffsets({count: 2, y: 40, topPx: 10, candles: false})).toEqual({below: true, offsets: [14, 31]});
        expect(markOffsets({count: 1, y: 40, topPx: 10, candles: false}).below).toBe(false);
    });
});
