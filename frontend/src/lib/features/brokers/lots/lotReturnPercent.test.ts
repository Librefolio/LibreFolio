/**
 * The lot charts' returns in percent, and the absolute bubble's height.
 *
 * - A backend return (a fraction, as text) becomes percent once, where it is read, by moving the decimal point
 *   (`ratioToPercent`): `0.07` is 7, not 7.000000000000001. No chart multiplies by 100.
 * - The absolute bubble sits at the lot's `total_unit_value` from the backend, rescaled to the chart's quote base.
 * - The comparison chart draws an income marker in percent only on the lots it draws a return for: a lot without a
 *   positive opening value is left out there, and no second filter on the value is needed.
 */
import {describe, expect, it} from 'vitest';
import {groupReturnPoints, returnValueForLotAt, type LotComparisonView, type LotModel, type LotReturnHistoryPoint, type LotSummarySchema} from './lotComparisonData';
import {buildReturnSeries} from './lotComparisonSeries';
import {chartNeutrals} from '$lib/theme/chartTheme';
import {buildLotBubblePoints, buildRenderableLotBubbles} from './lotWacBubbles';

const DAY = '2026-03-02';
const DAY_MS = Date.parse(`${DAY}T00:00:00Z`);

const returnPoint = (lotId: number, total: string | null, relative: string | null = null) => ({lot_id: lotId, date: DAY, total_return: total, relative_return: relative}) as unknown as LotReturnHistoryPoint;

const bubblePoints = (over: Record<string, unknown>) =>
    buildLotBubblePoints({
        lots: [{lot_id: 1, direction: 'LONG', opening_date: DAY, opening_broker_id: 1, open_quantity: '5', original_quantity: '5', opening_unit_price: '10', total_return: '0.07', total_unit_value: '12', total_pnl: '3.5', original_cost: '50', ...over} as unknown as LotSummarySchema],
        priceLookupPoints: [],
        selectedLotIds: new Set(),
        brokers: [],
        brokerName: () => 'Broker',
        isDark: false,
        neutrals: chartNeutrals(false),
    });

describe('lot returns in percent', () => {
    it('reads a backend fraction as percent without float noise', () => {
        const [point] = groupReturnPoints([returnPoint(1, '0.07', '-0.29')]).get(1)!;

        expect(point.totalReturnPct).toBe(7);
        expect(point.relativeReturnPct).toBe(-29);
    });

    it('keeps a fraction written with an exponent, and an unknown one unknown', () => {
        const points = groupReturnPoints([returnPoint(1, '1E-7'), returnPoint(2, null)]);

        expect(points.get(1)![0].totalReturnPct).toBeCloseTo(0.00001, 12);
        expect(points.get(2)![0].totalReturnPct).toBeNull();
    });

    it('gives a lot the return the backend sends, whatever its first value point says', () => {
        const view = {returnUnit: 'pct', returnPointsByLotId: groupReturnPoints([returnPoint(1, '0.07')]), valuePointsByLotId: new Map()} as unknown as LotComparisonView;

        expect(returnValueForLotAt(1, DAY_MS, view)).toBe(7);
    });

    it('draws the percent bubble at the exact percent', () => {
        const [bubble] = buildRenderableLotBubbles(bubblePoints({}), 'percentage', (value) => value);

        expect(bubble.yValue).toBe(7);
    });
});

describe('absolute bubble height', () => {
    const scale = (value: number | null) => (value === null ? null : value * 100);

    it('is the backend value per unit on the chart quote base, the connector still anchored on the cost', () => {
        const [bubble] = buildRenderableLotBubbles(bubblePoints({}), 'absolute', scale);

        expect(bubble.yValue).toBe(1200);
        expect(bubble.connectorBaseY).toBe(1000);
    });

    it('draws no bubble without that value', () => {
        expect(buildRenderableLotBubbles(bubblePoints({total_unit_value: null}), 'absolute', scale)).toEqual([]);
    });
});

describe('income markers of the return chart', () => {
    const lot = (lotId: number): LotModel => ({lotId, label: `Lot ${lotId}`, valueSource: null, costBasis: 'KNOWN'});

    function markerValues(active: LotModel[]): unknown[] {
        const view = {
            mode: 'return',
            returnUnit: 'pct',
            isDark: false,
            labels: {aggregateReturn: 'Total'},
            resolution: 'day',
            showAggregateReturn: false,
            aggregateReturnSeriesPoints: [],
            visibleLots: [lot(1), lot(2)],
            activeReturnLotsWithData: active,
            returnPointsByLotId: groupReturnPoints([returnPoint(1, '0.07'), returnPoint(2, '0.5')]),
            valuePointsByLotId: new Map(),
            incomeMarkerEvents: [{date: DAY, lot_ids: [1, 2]}],
            incomeTooltip: () => '',
        } as unknown as LotComparisonView;
        const marker = buildReturnSeries(view).find((series) => String((series as {id?: unknown}).id ?? (series as {name?: unknown}).name).includes('income'));
        return ((marker as {data?: Array<{value: [unknown, unknown]}>} | undefined)?.data ?? []).map((datum) => datum.value[1]);
    }

    it('marks only the lots whose return the chart draws', () => {
        expect(markerValues([lot(1)])).toEqual([7]);
    });
});
