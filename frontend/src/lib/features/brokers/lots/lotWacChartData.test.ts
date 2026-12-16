/**
 * The WAC chart's data (`lotWacChartData.ts`) reads what the backend says (K7a L8, DEC-8.1): the percentage view is the
 * `change_ratio` of each point (K8), and an event's quantity and unit cost before and after are the `lot_quantity_*` and
 * `lot_unit_cost_*` of its row — neither is worked out in the browser. Every ratio below is deliberately NOT what the
 * point's own value would give, so a test passes only by reading the field.
 */
import {describe, expect, it} from 'vitest';
import {buildLotWacChartData, eventStateOf, type LotTimelineEventSchema} from './lotWacChartData';
import {marketPriceLine} from './lotWacPriceChartHelpers';

const same = (value: number | null) => value;

function build(overrides: Partial<Parameters<typeof buildLotWacChartData>[0]> = {}) {
    return buildLotWacChartData({
        brokerWacHistory: [],
        cumulativeWacHistory: [],
        marketLine: [],
        lotEvents: [],
        brokers: [],
        combinedName: 'All',
        brokerName: (id) => `Broker ${id}`,
        scaleUnitPrice: same,
        ...overrides,
    });
}

const wac = (broker_id: number, date: string, value: string, pool_qty: string, change_ratio?: string | null) => ({broker_id, date, through: date, wac: value, pool_qty, ...(change_ratio === undefined ? {} : {change_ratio})}) as never;

describe('buildLotWacChartData — the percentage view is the backend’s change_ratio', () => {
    it('a broker line: percent is change_ratio as a percentage (0.5 reads 50), whatever the wac says', () => {
        const data = build({brokerWacHistory: [wac(1, '2026-01-02', '100', '5', '0'), wac(1, '2026-01-03', '120', '5', '0.5')]});
        expect(data.realSeries[0].points.map((point) => point.percent)).toEqual([0, 50]);
        expect(data.realSeries[0].points.map((point) => point.absolute)).toEqual([100, 120]);
        expect(data.realSeries[0].hasPercentData).toBe(true);
    });

    it('a point with no change_ratio (absent or null) has no percent, never a number worked out from the wac', () => {
        const data = build({brokerWacHistory: [wac(1, '2026-01-02', '100', '5'), wac(1, '2026-01-03', '120', '5', null)]});
        expect(data.realSeries[0].points.map((point) => point.percent)).toEqual([null, null]);
        expect(data.realSeries[0].hasPercentData).toBe(false);
        expect(data.hasPercentData).toBe(false);
    });

    it('the combined line reads its own change_ratio', () => {
        const data = build({
            brokerWacHistory: [wac(1, '2026-01-02', '100', '5', '0'), wac(2, '2026-01-02', '110', '5', '0')],
            cumulativeWacHistory: [
                {date: '2026-01-02', through: '2026-01-02', wac: '105', pool_qty: '10', change_ratio: '0'},
                {date: '2026-01-03', through: '2026-01-03', wac: '110', pool_qty: '10', change_ratio: '0.25'},
            ] as never,
        });
        expect(data.combinedSeries?.points.map((point) => point.percent)).toEqual([0, 25]);
    });

    it('the market line carries the backend’s change_ratio, and the markers sit on the percent of the day they resolve to', () => {
        const marketLine = marketPriceLine([
            {date: '2026-01-02', market_price: '50', estimated: false, change_ratio: '0'},
            {date: '2026-01-03', market_price: '60', estimated: false, change_ratio: '0.4'},
        ] as never);
        const event = {lot_id: 1, transaction_id: 7, date: '2026-01-03', kind: 'BUY', broker_id: 1, quantity: '1'} as unknown as LotTimelineEventSchema;
        const data = build({marketLine, lotEvents: [event]});
        expect(data.marketPricePoints.map((point) => point.percent)).toEqual([0, 40]);
        expect(data.markerSeries.find((series) => series.category === 'buy')?.points[0].percent).toBe(40);
    });

    it('a market price without change_ratio has no percent', () => {
        const data = build({marketLine: marketPriceLine([{date: '2026-01-02', market_price: '50'}] as never)});
        expect(data.marketPricePoints.map((point) => point.percent)).toEqual([null]);
    });
});

describe('eventStateOf — the lot’s state around an event is the row’s own', () => {
    const row = (extra: Record<string, unknown>) => ({lot_id: 1, transaction_id: 1, date: '2026-01-02', kind: 'SELL', quantity: '3', ...extra}) as unknown as LotTimelineEventSchema;

    it('reads lot_quantity_before/after and lot_unit_cost_before/after', () => {
        expect(eventStateOf(row({lot_quantity_before: '10', lot_quantity_after: '7', lot_unit_cost_before: '2.5', lot_unit_cost_after: '2.5'}))).toEqual({
            quantityBefore: 10,
            quantityAfter: 7,
            unitPriceBefore: 2.5,
            unitPriceAfter: 2.5,
        });
    });

    it('the row that opens a lot has no “before”; a closed lot has no unit cost after', () => {
        expect(eventStateOf(row({kind: 'BUY', lot_quantity_before: null, lot_quantity_after: '10', lot_unit_cost_before: null, lot_unit_cost_after: '2'}))).toEqual({
            quantityBefore: null,
            quantityAfter: 10,
            unitPriceBefore: null,
            unitPriceAfter: 2,
        });
        expect(eventStateOf(row({lot_quantity_before: '3', lot_quantity_after: '0', lot_unit_cost_before: '2', lot_unit_cost_after: null})).unitPriceAfter).toBeNull();
    });

    it('a row without the fields reads as all null: nothing is replayed', () => {
        expect(eventStateOf(row({}))).toEqual({quantityBefore: null, quantityAfter: null, unitPriceBefore: null, unitPriceAfter: null});
    });
});
