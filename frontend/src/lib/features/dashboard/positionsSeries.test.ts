/**
 * Unit tests for positionsSeries — the pure mapping behind the Dashboard's per-position return chart
 * (Y5-2, #48): the backend's `positions-series` answer and the Dashboard history in, chart lines out.
 *
 * The backend owns every figure (P&L, P&L %, base); the only step made here is a presentation shift:
 * the percentage view is «base 100», `100 * (1 + pnl_percent)` with `pnl_percent` a FRACTION (0.12 is
 * +12 %, drawn at 112). The portfolio line comes from the Dashboard history (`twrr`, `total_pnl`), not
 * from the positions' P&L, and says so by being its own `kind`.
 *
 * Pure tests only: no DOM, no ECharts. Amounts are decimals sent as strings, as the generated client
 * gives them; expectations on shifted fractions use `toBeCloseTo` (binary floats), the rest are exact.
 *
 * @vitest-environment node
 */

import {describe, expect, it} from 'vitest';
import {
    MAX_CHART_POSITIONS,
    PORTFOLIO_LINE_ID,
    assetColorRanks,
    assetIdOfLineId,
    lineDashes,
    lineOnDay,
    lineValue,
    portfolioLine,
    positionLine,
    positionLineId,
    positionLines,
    rankAssetsByWeight,
    regroupSelection,
    selectionKeys,
    type HistoryPointLike,
    type PositionSeries,
    type PositionSeriesPoint,
    type PositionsSeriesResponse,
} from './positionsSeries';
import {makePositionKey} from '$lib/features/dashboard/positionKey';

// =============================================================================
// Fixtures
// =============================================================================

function point(date: string, overrides: Partial<PositionSeriesPoint> = {}): PositionSeriesPoint {
    return {
        date,
        through: date,
        quantity: '10',
        market_value: '1100',
        cost_basis: '1000',
        pnl: '100',
        base: '1000',
        pnl_percent: '0.1',
        base100: '110',
        valuation_source: 'MARKET_PRICE',
        complete: true,
        ...overrides,
    };
}

function series(overrides: Partial<PositionSeries> = {}): PositionSeries {
    return {
        key: {asset_id: 12, broker_id: 3},
        asset_name: 'Acme Corp',
        asset_ticker: 'ACME',
        broker_name: 'Broker One',
        first_date: '2026-01-02',
        last_date: '2026-01-04',
        held_at_start: true,
        held_at_end: true,
        closed_on: null,
        complete: true,
        points: [point('2026-01-02'), point('2026-01-03', {pnl: '-50', pnl_percent: '-0.05', base100: '95'}), point('2026-01-04', {pnl: '0', pnl_percent: '0', base100: '100'})],
        ...overrides,
    };
}

function response(list: PositionSeries[]): PositionsSeriesResponse {
    return {currency: 'EUR', date_from: '2026-01-02', date_to: '2026-01-04', range: {start: '2026-01-02', end: '2026-01-04'}, series: list, missing_fx_pairs: []};
}

/** A history point as the backend says it (K7a L7): the P&L since the window's first point and the TWRR on an index of 100. */
function historyPoint(date: string, fromStart: string | null, base100?: string | null): HistoryPointLike {
    return {date, through: date, pnl_from_start: fromStart === null ? null : {code: 'EUR', amount: fromStart}, ...(base100 === undefined ? {} : {twrr_base100: base100})};
}

/** The values of a line, in order — null where the line breaks. */
const valuesOf = (line: {points: Array<{value: number | null}>}): Array<number | null> => line.points.map((p) => p.value);

// =============================================================================
// Constants and ids
// =============================================================================

describe('positionsSeries — constants and line ids', () => {
    it('caps the chart at 50 positions and names the portfolio line «portfolio»', () => {
        expect(MAX_CHART_POSITIONS).toBe(50);
        expect(PORTFOLIO_LINE_ID).toBe('portfolio');
    });

    it('builds the line id with the shared makePositionKey', () => {
        expect(positionLineId({asset_id: 12, broker_id: 3})).toBe('12-3');
        expect(positionLineId({asset_id: 12, broker_id: 3})).toBe(makePositionKey(12, 3));
    });

    it('collapses a null broker to 0, as makePositionKey does', () => {
        expect(positionLineId({asset_id: 12, broker_id: null})).toBe('12-0');
    });
});

// =============================================================================
// lineValue
// =============================================================================

describe('positionsSeries — lineValue', () => {
    it('absolute: the P&L as a number', () => {
        expect(lineValue({pnl: '123.45', base100: '150'}, 'absolute')).toBe(123.45);
        expect(lineValue({pnl: '-7', base100: null}, 'absolute')).toBe(-7);
        expect(lineValue({pnl: '0', base100: null}, 'absolute')).toBe(0);
    });

    it('percentage: the backend’s «base 100», read as it comes (K7a L7: no 100 × (1 + fraction) in the browser)', () => {
        expect(lineValue({pnl: '120', base100: '112'}, 'percentage')).toBe(112);
        expect(lineValue({pnl: '-50', base100: '95.0000000000001'}, 'percentage')).toBeCloseTo(95, 9);
        expect(lineValue({pnl: '0', base100: '100'}, 'percentage')).toBe(100);
    });

    it('percentage: the line never reads pnl_percent, so a fraction without base100 is a gap', () => {
        expect(lineValue({pnl: '0', pnl_percent: '0.12'} as never, 'percentage')).toBeNull();
    });

    it('percentage: a null base100 (the backend had no base) is a gap, never 100', () => {
        expect(lineValue({pnl: '0', base100: null}, 'percentage')).toBeNull();
    });

    it('absolute: a null pnl is a gap, never 0', () => {
        expect(lineValue({pnl: null, base100: '110'}, 'absolute')).toBeNull();
    });

    it('each view reads only its own field', () => {
        expect(lineValue({pnl: null, base100: '110'}, 'percentage')).toBe(110);
        expect(lineValue({pnl: '5', base100: null}, 'absolute')).toBe(5);
    });

    it('a field that is not a finite number is a gap', () => {
        expect(lineValue({pnl: 'Infinity', base100: 'NaN'}, 'absolute')).toBeNull();
        expect(lineValue({pnl: 'Infinity', base100: 'NaN'}, 'percentage')).toBeNull();
        expect(lineValue({pnl: 'not a number', base100: '-Infinity'}, 'percentage')).toBeNull();
    });
});

// =============================================================================
// positionLine / positionLines
// =============================================================================

describe('positionsSeries — positionLine', () => {
    it('maps a series to a position line: id, points in order, flags', () => {
        const line = positionLine(series(), 'absolute');
        expect(line.id).toBe('12-3');
        expect(line.kind).toBe('position');
        expect(line.points.map((p) => p.date)).toEqual(['2026-01-02', '2026-01-03', '2026-01-04']);
        expect(valuesOf(line)).toEqual([100, -50, 0]);
        expect(line.closedOn).toBeNull();
        expect(line.complete).toBe(true);
    });

    it('the percentage view shifts the same points onto 100', () => {
        const line = positionLine(series(), 'percentage');
        const values = valuesOf(line);
        expect(values[0]).toBeCloseTo(110, 9);
        expect(values[1]).toBeCloseTo(95, 9);
        expect(values[2]).toBe(100);
    });

    it('keeps a null value as null, in place, so the line breaks there', () => {
        const line = positionLine(series({points: [point('2026-01-02'), point('2026-01-03', {pnl: null, pnl_percent: null, base100: null}), point('2026-01-04', {pnl: '30', pnl_percent: '0.03', base100: '103'})]}), 'absolute');
        expect(valuesOf(line)).toEqual([100, null, 30]);
        expect(line.points).toHaveLength(3);
    });

    it('label: the asset name, never the ticker, then « · » and the broker name (F-1)', () => {
        expect(positionLine(series(), 'absolute').label).toBe('Acme Corp · Broker One');
    });

    it('label: the asset name whether the ticker is there, absent or null', () => {
        expect(positionLine(series({asset_ticker: null}), 'absolute').label).toBe('Acme Corp · Broker One');
        expect(positionLine(series({asset_ticker: undefined}), 'absolute').label).toBe('Acme Corp · Broker One');
    });

    it('label: no « · » suffix when the broker name is null (a broker-less position)', () => {
        const line = positionLine(series({key: {asset_id: 12, broker_id: null}, broker_name: null}), 'absolute');
        expect(line.label).toBe('Acme Corp');
        expect(line.label).not.toContain(' · ');
        expect(line.id).toBe('12-0');
    });

    it('carries closed_on and complete from the series', () => {
        const line = positionLine(series({closed_on: '2026-01-03', held_at_end: false, complete: false}), 'absolute');
        expect(line.closedOn).toBe('2026-01-03');
        expect(line.complete).toBe(false);
    });

    it('an empty series gives a line with no points', () => {
        const line = positionLine(series({points: [], first_date: null, last_date: null}), 'percentage');
        expect(line.points).toEqual([]);
        expect(line.kind).toBe('position');
    });
});

describe('positionsSeries — positionLines', () => {
    it('one line per series, in the order of the response', () => {
        const a = series({key: {asset_id: 5, broker_id: 1}});
        const b = series({key: {asset_id: 2, broker_id: null}, broker_name: null});
        const c = series({key: {asset_id: 9, broker_id: 4}});
        expect(positionLines(response([a, b, c]), 'absolute').map((l) => l.id)).toEqual(['5-1', '2-0', '9-4']);
    });

    it('the view reaches every line', () => {
        const lines = positionLines(response([series(), series({key: {asset_id: 2, broker_id: 1}})]), 'percentage');
        for (const line of lines) expect(valuesOf(line)[2]).toBe(100);
    });

    it('an empty response gives no lines', () => {
        expect(positionLines(response([]), 'absolute')).toEqual([]);
    });

    it('null and undefined give no lines', () => {
        expect(positionLines(null, 'absolute')).toEqual([]);
        expect(positionLines(undefined, 'percentage')).toEqual([]);
    });
});

// =============================================================================
// portfolioLine
// =============================================================================

describe('positionsSeries — portfolioLine', () => {
    const history: HistoryPointLike[] = [historyPoint('2026-01-02', '0', '100'), historyPoint('2026-01-03', '150.5', '102'), historyPoint('2026-01-04', '-100', '98.5')];

    it('absolute: the P&L since the window’s first point, as the backend says it (the browser subtracts nothing)', () => {
        const line = portfolioLine(history, 'absolute', 'Portfolio');
        expect(line).not.toBeNull();
        expect(valuesOf(line!)).toEqual([0, 150.5, -100]);
    });

    it('absolute: a history whose first point is not 0 is drawn as it comes (the origin is the backend’s)', () => {
        const line = portfolioLine([historyPoint('2026-01-02', '12'), historyPoint('2026-01-03', '50')], 'absolute', 'P');
        expect(valuesOf(line!)).toEqual([12, 50]);
    });

    it('absolute: a point without pnl_from_start (null) is a gap, never 0', () => {
        const line = portfolioLine([historyPoint('2026-01-02', '0'), historyPoint('2026-01-03', null), historyPoint('2026-01-04', '5')], 'absolute', 'P');
        expect(valuesOf(line!)).toEqual([0, null, 5]);
    });

    it('percentage: the backend’s «base 100» of the TWRR', () => {
        expect(valuesOf(portfolioLine(history, 'percentage', 'Portfolio')!)).toEqual([100, 102, 98.5]);
    });

    it('percentage: a point without twrr_base100 (absent or null) is a gap', () => {
        const line = portfolioLine([historyPoint('2026-01-02', '0', '100'), historyPoint('2026-01-03', '5'), historyPoint('2026-01-04', '9', null), historyPoint('2026-01-05', '9', '110')], 'percentage', 'P');
        expect(valuesOf(line!)).toEqual([100, null, null, 110]);
    });

    it('percentage does not need pnl_from_start, absolute does not need twrr_base100', () => {
        const noTwrr = portfolioLine([historyPoint('2026-01-02', '0'), historyPoint('2026-01-03', '20')], 'absolute', 'P');
        expect(valuesOf(noTwrr!)).toEqual([0, 20]);
        const noPnl = portfolioLine(
            [
                {date: '2026-01-02', through: '2026-01-02', twrr_base100: '100'},
                {date: '2026-01-03', through: '2026-01-03', twrr_base100: '103'},
            ],
            'percentage',
            'P',
        );
        expect(valuesOf(noPnl!)).toEqual([100, 103]);
    });

    it('is the portfolio line: its id, its kind, the label it was given, never closed, complete', () => {
        const line = portfolioLine(history, 'absolute', 'My label');
        expect(line!.id).toBe(PORTFOLIO_LINE_ID);
        expect(line!.kind).toBe('portfolio');
        expect(line!.label).toBe('My label');
        expect(line!.closedOn).toBeNull();
        expect(line!.complete).toBe(true);
    });

    it('keeps the dates of the history, in order', () => {
        expect(portfolioLine(history, 'percentage', 'P')!.points.map((p) => p.date)).toEqual(['2026-01-02', '2026-01-03', '2026-01-04']);
    });

    it('is a step line: each point holds to the next date', () => {
        expect(portfolioLine(history, 'absolute', 'P')!.stepped).toBe(true);
    });

    it('closes the line on the last day of the last step, so it reaches the end of the window', () => {
        const steps: HistoryPointLike[] = [
            {date: '2026-01-02', through: '2026-01-10', pnl_from_start: {code: 'EUR', amount: '0'}, twrr_base100: '100'},
            {date: '2026-01-11', through: '2026-01-31', pnl_from_start: {code: 'EUR', amount: '150'}, twrr_base100: '102'},
        ];
        const line = portfolioLine(steps, 'absolute', 'P')!;
        expect(line.points.map((point) => point.date)).toEqual(['2026-01-02', '2026-01-11', '2026-01-31']);
        expect(valuesOf(line)).toEqual([0, 150, 150]);
        expect(portfolioLine(steps, 'percentage', 'P')!.points.map((point) => point.value)).toEqual([100, 102, 102]);
    });

    it('a window of a history that starts in the year 1 is a handful of points', () => {
        const typo: HistoryPointLike[] = [
            {date: '0001-01-01', through: '2025-12-31', pnl_from_start: {code: 'EUR', amount: '0'}, twrr_base100: '100'},
            {date: '2026-01-01', through: '2026-03-01', pnl_from_start: {code: 'EUR', amount: '5'}, twrr_base100: '101'},
        ];
        expect(portfolioLine(typo, 'absolute', 'P')!.points).toHaveLength(3);
    });

    it('an empty history is no line at all (null), in both views', () => {
        expect(portfolioLine([], 'absolute', 'P')).toBeNull();
        expect(portfolioLine([], 'percentage', 'P')).toBeNull();
    });

    it('does not mutate the history it is given', () => {
        const copy = JSON.parse(JSON.stringify(history));
        portfolioLine(history, 'absolute', 'P');
        portfolioLine(history, 'percentage', 'P');
        expect(history).toEqual(copy);
    });
});

// =============================================================================
// selectionKeys
// =============================================================================

describe('positionsSeries — selectionKeys', () => {
    it('one key per row, in the order given', () => {
        expect(
            selectionKeys([
                {assetId: 7, brokerId: 2},
                {assetId: 3, brokerId: 1},
            ]),
        ).toEqual([
            {asset_id: 7, broker_id: 2},
            {asset_id: 3, broker_id: 1},
        ]);
    });

    it('keeps a null broker as null (not 0)', () => {
        expect(selectionKeys([{assetId: 7, brokerId: null}])).toEqual([{asset_id: 7, broker_id: null}]);
    });

    it('drops a duplicate (assetId, brokerId), keeping the first occurrence in place', () => {
        const keys = selectionKeys([
            {assetId: 1, brokerId: 1},
            {assetId: 2, brokerId: 1},
            {assetId: 1, brokerId: 1},
            {assetId: 1, brokerId: null},
            {assetId: 1, brokerId: null},
        ]);
        expect(keys).toEqual([
            {asset_id: 1, broker_id: 1},
            {asset_id: 2, broker_id: 1},
            {asset_id: 1, broker_id: null},
        ]);
    });

    it('the same asset at two brokers is two keys', () => {
        expect(
            selectionKeys([
                {assetId: 1, brokerId: 1},
                {assetId: 1, brokerId: 2},
            ]),
        ).toHaveLength(2);
    });

    it('is capped at MAX_CHART_POSITIONS by default, keeping the first ones', () => {
        const rows = Array.from({length: MAX_CHART_POSITIONS + 20}, (_, i) => ({assetId: i + 1, brokerId: 1}));
        const keys = selectionKeys(rows);
        expect(keys).toHaveLength(MAX_CHART_POSITIONS);
        expect(keys[0]).toEqual({asset_id: 1, broker_id: 1});
        expect(keys[MAX_CHART_POSITIONS - 1]).toEqual({asset_id: MAX_CHART_POSITIONS, broker_id: 1});
    });

    it('an explicit max wins over the default', () => {
        const rows = Array.from({length: 10}, (_, i) => ({assetId: i + 1, brokerId: null}));
        expect(selectionKeys(rows, 3).map((k) => k.asset_id)).toEqual([1, 2, 3]);
    });

    it('the cap counts distinct keys: duplicates do not use the budget', () => {
        const keys = selectionKeys(
            [
                {assetId: 1, brokerId: 1},
                {assetId: 1, brokerId: 1},
                {assetId: 2, brokerId: 1},
                {assetId: 3, brokerId: 1},
            ],
            2,
        );
        expect(keys.map((k) => k.asset_id)).toEqual([1, 2]);
    });

    it('nothing in, nothing out', () => {
        expect(selectionKeys([])).toEqual([]);
    });
});

// =============================================================================
// rankAssetsByWeight
// =============================================================================

describe('positionsSeries — rankAssetsByWeight', () => {
    it('closed assets: the last day an asset was held is the `through` of its last step, not the day the step starts', () => {
        // Asset 1 left on 10 January, asset 2 on 19 February. Asset 2's last step STARTS before asset 1's (5 January vs 11 January
        // is the other way round: asset 1's starts on the 1st, asset 2's on the 11th), but ends later, so asset 2 closed last.
        const rank = rankAssetsByWeight(
            [],
            [
                {
                    date: '2026-01-01',
                    through: '2026-01-10',
                    components: [
                        {id: 1, amount: 10},
                        {id: 2, amount: 10},
                    ],
                },
                {date: '2026-01-11', through: '2026-02-19', components: [{id: 2, amount: 10}]},
            ],
        );
        expect(rank.get(2)).toBe(0);
        expect(rank.get(1)).toBe(1);
    });

    const noHistory: Array<{date: string; components: Array<{id: number | null; amount: number}>}> = [];

    it('assets held today: rank 0 is the heaviest, descending by amount', () => {
        const rank = rankAssetsByWeight(
            [
                {id: 10, amount: 100},
                {id: 20, amount: 300},
                {id: 30, amount: 200},
            ],
            noHistory,
        );
        expect(rank.get(20)).toBe(0);
        expect(rank.get(30)).toBe(1);
        expect(rank.get(10)).toBe(2);
        expect(rank.size).toBe(3);
    });

    it('ties on amount: the lower id first', () => {
        const rank = rankAssetsByWeight(
            [
                {id: 9, amount: 50},
                {id: 4, amount: 50},
                {id: 6, amount: 50},
            ],
            noHistory,
        );
        expect(rank.get(4)).toBe(0);
        expect(rank.get(6)).toBe(1);
        expect(rank.get(9)).toBe(2);
    });

    it('the Liquidity slice (id null) has no rank and does not take one', () => {
        const rank = rankAssetsByWeight(
            [
                {id: null, amount: 9999},
                {id: 1, amount: 10},
                {id: 2, amount: 5},
            ],
            noHistory,
        );
        expect(rank.get(1)).toBe(0);
        expect(rank.get(2)).toBe(1);
        expect(rank.size).toBe(2);
    });

    it('a slice with no amount (0 or negative) is not held today', () => {
        const rank = rankAssetsByWeight(
            [
                {id: 1, amount: 10},
                {id: 2, amount: 0},
                {id: 3, amount: -5},
            ],
            noHistory,
        );
        expect(rank.get(1)).toBe(0);
        expect(rank.has(2)).toBe(false);
        expect(rank.has(3)).toBe(false);
    });

    it('assets that are only in the history come after the held ones', () => {
        const rank = rankAssetsByWeight(
            [{id: 1, amount: 1}],
            [
                {
                    date: '2026-01-01',
                    components: [
                        {id: 1, amount: 500},
                        {id: 2, amount: 900},
                    ],
                },
            ],
        );
        expect(rank.get(1)).toBe(0);
        expect(rank.get(2)).toBe(1);
    });

    it('closed assets: the most recently closed first (the last date with an amount decides)', () => {
        const rank = rankAssetsByWeight(
            [{id: 1, amount: 100}],
            [
                {
                    date: '2026-01-01',
                    components: [
                        {id: 2, amount: 10},
                        {id: 3, amount: 10},
                        {id: 4, amount: 10},
                    ],
                },
                {
                    date: '2026-02-01',
                    components: [
                        {id: 3, amount: 10},
                        {id: 4, amount: 10},
                    ],
                },
                {
                    date: '2026-03-01',
                    components: [{id: 4, amount: 10}],
                },
            ],
        );
        // held: 1; then 4 (last seen 03-01), 3 (02-01), 2 (01-01)
        expect(rank.get(1)).toBe(0);
        expect(rank.get(4)).toBe(1);
        expect(rank.get(3)).toBe(2);
        expect(rank.get(2)).toBe(3);
    });

    it('the history order of the input does not matter: dates decide', () => {
        const rank = rankAssetsByWeight(
            [],
            [
                {date: '2026-03-01', components: [{id: 4, amount: 10}]},
                {date: '2026-01-01', components: [{id: 2, amount: 10}]},
                {date: '2026-02-01', components: [{id: 3, amount: 10}]},
            ],
        );
        expect(rank.get(4)).toBe(0);
        expect(rank.get(3)).toBe(1);
        expect(rank.get(2)).toBe(2);
    });

    it('closed assets with the same last date: the lower id first', () => {
        const rank = rankAssetsByWeight(
            [],
            [
                {
                    date: '2026-01-05',
                    components: [
                        {id: 8, amount: 1},
                        {id: 3, amount: 1},
                        {id: 5, amount: 1},
                    ],
                },
            ],
        );
        expect(rank.get(3)).toBe(0);
        expect(rank.get(5)).toBe(1);
        expect(rank.get(8)).toBe(2);
    });

    it('a day with a zero or negative amount is not a day the asset was held', () => {
        const rank = rankAssetsByWeight(
            [],
            [
                {date: '2026-01-01', components: [{id: 2, amount: 10}]},
                {date: '2026-06-01', components: [{id: 2, amount: 0}]},
                {date: '2026-03-01', components: [{id: 3, amount: 10}]},
                {date: '2026-06-02', components: [{id: 3, amount: -4}]},
            ],
        );
        // 3 was last held on 03-01, 2 on 01-01: 3 closed more recently
        expect(rank.get(3)).toBe(0);
        expect(rank.get(2)).toBe(1);
    });

    it('an asset held today is ranked by today’s amount, not by its history', () => {
        const rank = rankAssetsByWeight(
            [
                {id: 1, amount: 10},
                {id: 2, amount: 20},
            ],
            [
                {
                    date: '2026-01-01',
                    components: [
                        {id: 1, amount: 9000},
                        {id: 2, amount: 1},
                    ],
                },
            ],
        );
        expect(rank.get(2)).toBe(0);
        expect(rank.get(1)).toBe(1);
        expect(rank.size).toBe(2);
    });

    it('the Liquidity slice in the history gets no rank either', () => {
        const rank = rankAssetsByWeight(
            [],
            [
                {
                    date: '2026-01-01',
                    components: [
                        {id: null, amount: 1000},
                        {id: 7, amount: 1},
                    ],
                },
            ],
        );
        expect(rank.get(7)).toBe(0);
        expect(rank.size).toBe(1);
    });

    it('ranks are consecutive from 0 across the two groups', () => {
        const rank = rankAssetsByWeight(
            [
                {id: 1, amount: 3},
                {id: 2, amount: 2},
            ],
            [
                {date: '2026-01-01', components: [{id: 5, amount: 1}]},
                {date: '2026-02-01', components: [{id: 6, amount: 1}]},
            ],
        );
        expect([...rank.values()].sort((a, b) => a - b)).toEqual([0, 1, 2, 3]);
        expect(rank.get(6)).toBe(2);
        expect(rank.get(5)).toBe(3);
    });

    it('empty inputs give an empty map', () => {
        expect(rankAssetsByWeight([], []).size).toBe(0);
    });
});

// =============================================================================
// positionLine on steps, lineOnDay
// =============================================================================

describe('positionsSeries — a position as steps (D-P4)', () => {
    /** Three steps: 2 to 10 January at +100, 11 to 20 January at -50, 21 to 31 January at 0. */
    const steps = series({
        first_date: '2026-01-02',
        last_date: '2026-01-31',
        points: [point('2026-01-02', {through: '2026-01-10'}), point('2026-01-11', {through: '2026-01-20', pnl: '-50', pnl_percent: '-0.05'}), point('2026-01-21', {through: '2026-01-31', pnl: '0', pnl_percent: '0'})],
    });

    it('is one point per step and a closing point on the last day of the last step, drawn as steps', () => {
        const line = positionLine(steps, 'absolute');
        expect(line.stepped).toBe(true);
        expect(line.points).toEqual([
            {date: '2026-01-02', value: 100},
            {date: '2026-01-11', value: -50},
            {date: '2026-01-21', value: 0},
            {date: '2026-01-31', value: 0},
        ]);
    });

    it('a closed position ends on its last day: the closing point is that day', () => {
        const closed = series({closed_on: '2026-01-20', held_at_end: false, last_date: '2026-01-20', points: [point('2026-01-02', {through: '2026-01-10'}), point('2026-01-11', {through: '2026-01-20', pnl: '-50', pnl_percent: '-0.05'})]});
        expect(positionLine(closed, 'absolute').points.map((entry) => entry.date)).toEqual(['2026-01-02', '2026-01-11', '2026-01-20']);
    });

    it('a one-day step needs no closing point', () => {
        expect(positionLine(series(), 'absolute').points).toHaveLength(3);
    });

    it('a history that starts in the year 1 is a handful of points', () => {
        const long = series({first_date: '0001-01-01', last_date: '2026-03-01', points: [point('0001-01-01', {through: '2025-12-31'}), point('2026-01-01', {through: '2026-03-01'})]});
        expect(positionLine(long, 'absolute').points).toHaveLength(3);
    });

    it('lineOnDay reads the step holding the day, with its own date', () => {
        const line = positionLine(steps, 'absolute');
        expect(lineOnDay(line, '2026-01-02')).toEqual({date: '2026-01-02', value: 100});
        expect(lineOnDay(line, '2026-01-10')).toEqual({date: '2026-01-02', value: 100});
        expect(lineOnDay(line, '2026-01-11')).toEqual({date: '2026-01-11', value: -50});
        expect(lineOnDay(line, '2026-01-19')).toEqual({date: '2026-01-11', value: -50});
        expect(lineOnDay(line, '2026-01-31')).toEqual({date: '2026-01-31', value: 0});
    });

    it('lineOnDay is null before the first point and after the last: the line does not exist that day', () => {
        const line = positionLine(steps, 'absolute');
        expect(lineOnDay(line, '2026-01-01')).toBeNull();
        expect(lineOnDay(line, '2026-02-01')).toBeNull();
        expect(lineOnDay({...line, points: []}, '2026-01-05')).toBeNull();
    });

    it('lineOnDay keeps an unknown value null (the line breaks there), not zero', () => {
        const unknown = series({points: [point('2026-01-02', {through: '2026-01-10', pnl: null, pnl_percent: null}), point('2026-01-11', {through: '2026-01-31'})]});
        expect(lineOnDay(positionLine(unknown, 'absolute'), '2026-01-05')).toEqual({date: '2026-01-02', value: null});
    });
});

// =============================================================================
// One colour per asset (B8), one pattern per broker
// =============================================================================

describe('positionsSeries — one rank per asset for every chart that colours by asset', () => {
    it('the assets no list knows (the lines of a position sold out in the period) come after the ranked ones, the lower id first', () => {
        const rank = rankAssetsByWeight([{id: 20, amount: 300}], [{date: '2026-01-01', through: '2026-01-10', components: [{id: 5, amount: 10}]}], [9, 7, 20, 5]);
        expect([...rank.entries()]).toEqual([
            [20, 0],
            [5, 1],
            [7, 2],
            [9, 3],
        ]);
    });

    it('extras never move a rank the pie reads: the ranks without them are a prefix of the ranks with them', () => {
        const today = [
            {id: 10, amount: 100},
            {id: 20, amount: 300},
        ];
        const without = rankAssetsByWeight(today, []);
        const withExtras = rankAssetsByWeight(today, [], [3, 99, 10]);
        for (const [id, rank] of without) expect(withExtras.get(id)).toBe(rank);
    });

    it('assetColorRanks reads the backend’s decimals as strings, and gives the same ranks the numeric form does', () => {
        const ranks = assetColorRanks(
            [
                {id: 1, amount: '10.5'},
                {id: 2, amount: '300'},
                {id: null, amount: '5000'},
            ],
            [{date: '2026-01-01', through: '2026-01-31', components: [{id: 4, amount: '8'}]}],
        );
        expect([...ranks.entries()]).toEqual([
            [2, 0],
            [1, 1],
            [4, 2],
        ]);
    });

    it('assetColorRanks tolerates a point with no components and a slice with no amount', () => {
        expect(assetColorRanks([{id: 1}], [{date: '2026-01-01'}]).size).toBe(0);
    });

    it('assetIdOfLineId: the asset of «asset-broker», none for the portfolio', () => {
        expect(assetIdOfLineId('22-1')).toBe(22);
        expect(assetIdOfLineId('44-0')).toBe(44);
        expect(assetIdOfLineId(PORTFOLIO_LINE_ID)).toBeNull();
    });
});

describe('positionsSeries — lineDashes: the same asset at two brokers keeps its colour, the pattern tells the lines apart', () => {
    it('a line alone is solid, and so is the portfolio’s', () => {
        const dashes = lineDashes(['portfolio', '11-1', '22-2']);
        expect(dashes.get('11-1')).toBe('solid');
        expect(dashes.get('22-2')).toBe('solid');
        expect(dashes.has('portfolio')).toBe(false);
    });

    it('two brokers of one asset: the first (lower broker id) solid, the other dashed, whatever the order of the lines', () => {
        for (const ids of [
            ['22-1', '22-2'],
            ['22-2', '22-1'],
        ]) {
            const dashes = lineDashes(ids);
            expect(dashes.get('22-1')).toBe('solid');
            expect(dashes.get('22-2')).toBe('dashed');
        }
    });

    it('a third and a fourth broker get their own patterns, a fifth starts again', () => {
        const dashes = lineDashes(['5-1', '5-2', '5-3', '5-4', '5-5']);
        const looks = ['5-1', '5-2', '5-3', '5-4'].map((id) => JSON.stringify(dashes.get(id)));
        expect(new Set(looks).size).toBe(4);
        expect(dashes.get('5-5')).toBe('solid');
    });

    it('other assets do not count: 11-2 beside 22-1 is a line alone', () => {
        expect(lineDashes(['22-1', '11-2']).get('11-2')).toBe('solid');
    });
});

describe('positionsSeries — regroupSelection: the ticked lines follow the «Globale / Broker» switch (project 74)', () => {
    const row = (assetId: number, brokerId: number | null) => ({key: makePositionKey(assetId, brokerId), assetId, brokerId});
    const brokerRows = [row(7, 1), row(7, 2), row(8, 1)];

    it('to Globale: each ticked asset once, summed over its brokers (broker null), in the order ticked', () => {
        expect(regroupSelection([row(8, 1), row(7, 2), row(7, 1)], 'asset', brokerRows)).toEqual([row(8, null), row(7, null)]);
    });

    it('to Broker: a ticked asset becomes every row of it at a broker, in the rows’ order', () => {
        expect(regroupSelection([row(7, null)], 'broker', brokerRows)).toEqual([row(7, 1), row(7, 2)]);
    });

    it('to Broker: an asset with no row at a broker any more (sold in the period) is dropped, and the chart’s cap holds', () => {
        expect(regroupSelection([row(9, null)], 'broker', brokerRows)).toEqual([]);
        const many = Array.from({length: MAX_CHART_POSITIONS + 5}, (_, index) => row(100 + index, 1));
        expect(
            regroupSelection(
                many.map((entry) => row(entry.assetId, null)),
                'broker',
                many,
            ),
        ).toHaveLength(MAX_CHART_POSITIONS);
    });

    it('rows already in the target grouping stay as they are', () => {
        expect(regroupSelection([row(7, 1)], 'broker', brokerRows)).toEqual([row(7, 1)]);
        expect(regroupSelection([row(7, null)], 'asset', brokerRows)).toEqual([row(7, null)]);
    });
});
