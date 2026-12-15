/**
 * The rows of the Performance chart (`performanceChartRows.ts`): what a position and an «other effect» become, the order and the
 * section row between them, the narrow layout's two slots per row, the bound of the x axis, and which component is outermost.
 * The component's own test (`PerformanceChart.test.ts`) reads the same rows through the chart it draws.
 */
import {describe, expect, it} from 'vitest';
import {buildChartRows, buildDisplayRows, COMPONENT_KEYS, componentValue, computeAxisBound, lastNegativeKey, lastPositiveKey, parseNumberOrZero, type AssetPeriodContribution, type AssetRow, type OtherPeriodEffect} from './performanceChartRows';

function position(id: number, over: Partial<AssetPeriodContribution> = {}): AssetPeriodContribution {
    return {asset_id: id, asset_name: `Asset ${id}`, asset_type: 'STOCK', broker_id: 1, broker_name: 'Broker', period_unrealized_delta: '100', period_realized_gain_loss: '-20', period_income: '5', period_fees_taxes: '3', period_pnl: '82', start_value: '1000', end_value: '1082', ...over};
}
const effect = (description: string, net: string, over: Partial<OtherPeriodEffect> = {}): OtherPeriodEffect => ({description, category: 'Other', period_pnl: net, ...over});

describe('parseNumberOrZero', () => {
    it('reads a decimal string, and gives 0 for a missing or unreadable value', () => {
        expect(parseNumberOrZero('12.5')).toBe(12.5);
        expect(parseNumberOrZero(null)).toBe(0);
        expect(parseNumberOrZero(undefined)).toBe(0);
        expect(parseNumberOrZero('not a number')).toBe(0);
    });
});

describe('buildChartRows', () => {
    it('writes the costs as a negative component, whatever sign the backend gave, and keeps zero as zero', () => {
        const rows = buildChartRows([position(1, {period_fees_taxes: '3'}), position(2, {period_fees_taxes: '-3'}), position(3, {period_fees_taxes: '0'})], [], 'Other');
        const costs = (rows as AssetRow[]).map((row) => [row.assetId, row.components.costs]).sort();
        expect(costs).toEqual([
            [1, -3],
            [2, -3],
            [3, 0],
        ]);
        expect(Object.is((rows as AssetRow[]).find((row) => row.assetId === 3)!.components.costs, 0)).toBe(true);
    });

    it('keeps the backend fractions, null when it sends none, and the costs fraction with the costs sign', () => {
        const [row] = buildChartRows([position(1, {period_pnl_percent: '0.0812', period_fees_taxes_percent: '0.0013', period_income_percent: null})], [], 'Other') as AssetRow[];
        expect(row.netPct).toBeCloseTo(0.0812);
        expect(row.componentPcts.costs).toBeCloseTo(-0.0013);
        expect(row.componentPcts.income).toBeNull();
    });

    it('orders the assets and the effects by the size of their net, gain or loss, and puts a section row between them', () => {
        const rows = buildChartRows([position(1, {period_pnl: '10'}), position(2, {period_pnl: '-500'}), position(3, {period_pnl: '200'})], [effect('small', '1'), effect('big', '-90')], 'Other period effects');
        expect(rows.map((row) => row.kind)).toEqual(['asset', 'asset', 'asset', 'section', 'other', 'other']);
        expect(rows.filter((row) => row.kind === 'asset').map((row) => row.net)).toEqual([-500, 200, 10]);
        expect(rows.filter((row) => row.kind === 'other').map((row) => row.net)).toEqual([-90, 1]);
        expect(rows.find((row) => row.kind === 'section')?.label).toBe('Other period effects');
    });

    it('has no section row when only one of the two kinds is there', () => {
        expect(buildChartRows([position(1)], [], 'x').map((row) => row.kind)).toEqual(['asset']);
        expect(buildChartRows([], [effect('a', '1')], 'x').map((row) => row.kind)).toEqual(['other']);
        expect(buildChartRows([], [], 'x')).toEqual([]);
    });

    it('gives each row its own key, even for the same asset twice', () => {
        const rows = buildChartRows([position(1), position(1)], [effect('a', '1'), effect('a', '1')], 'x');
        expect(new Set(rows.map((row) => row.key)).size).toBe(rows.length);
    });

    it('reads a missing broker as an empty name on an asset and as none on an effect', () => {
        const rows = buildChartRows([position(1, {broker_id: null, broker_name: null})], [effect('a', '1')], 'x');
        expect((rows[0] as AssetRow).brokerName).toBe('');
        expect(rows.find((row) => row.kind === 'other')).toMatchObject({brokerName: null, code: null});
    });
});

describe('buildDisplayRows', () => {
    const rows = buildChartRows([position(1), position(2)], [], 'x');

    it('gives one full slot per row on a wide container', () => {
        expect(buildDisplayRows(rows, false).map((entry) => entry.slot)).toEqual(['full', 'full']);
    });

    it('gives each row a label slot and then a bar slot on a narrow container', () => {
        const display = buildDisplayRows(rows, true);
        expect(display.map((entry) => entry.slot)).toEqual(['label', 'bar', 'label', 'bar']);
        expect(display[0].row).toBe(display[1].row);
    });
});

describe('computeAxisBound', () => {
    it('is at least 1, so an empty or all-zero chart still has an axis', () => {
        expect(computeAxisBound([])).toBe(1);
        expect(computeAxisBound(buildChartRows([position(1, {period_unrealized_delta: '0', period_realized_gain_loss: '0', period_income: '0', period_fees_taxes: '0', period_pnl: '0'})], [], 'x'))).toBe(1);
    });

    it('is 105% of the largest side of any row, an asset stack or a net', () => {
        const rows = buildChartRows([position(1, {period_unrealized_delta: '300', period_realized_gain_loss: '200', period_income: '0', period_fees_taxes: '0', period_pnl: '500'})], [effect('fx', '-800')], 'x');
        expect(computeAxisBound(rows)).toBeCloseTo(800 * 1.05);
        const stacked = buildChartRows([position(1, {period_unrealized_delta: '300', period_realized_gain_loss: '400', period_income: '0', period_fees_taxes: '0', period_pnl: '10'})], [], 'x');
        expect(computeAxisBound(stacked)).toBeCloseTo(700 * 1.05);
    });
});

describe('the outermost component of a stack side', () => {
    const [row] = buildChartRows([position(1, {period_unrealized_delta: '100', period_realized_gain_loss: '-20', period_income: '5', period_fees_taxes: '3'})], [], 'x');

    it('is the last of the stacking order on each side of zero', () => {
        expect(COMPONENT_KEYS).toEqual(['unrealized', 'realized', 'income', 'costs']);
        expect(lastPositiveKey(row)).toBe('income');
        expect(lastNegativeKey(row)).toBe('costs');
    });

    it('is none on a row that is not an asset, and on a side with no component', () => {
        const section = buildChartRows([position(1)], [effect('a', '1')], 'x').find((entry) => entry.kind === 'section')!;
        expect(lastPositiveKey(section)).toBeNull();
        expect(lastNegativeKey(section)).toBeNull();
        const onlyGain = buildChartRows([position(2, {period_unrealized_delta: '10', period_realized_gain_loss: '0', period_income: '0', period_fees_taxes: '0'})], [], 'x')[0];
        expect(lastNegativeKey(onlyGain)).toBeNull();
    });

    it('reads a component of an asset row and zero from any other row', () => {
        expect(componentValue(row, 'unrealized')).toBe(100);
        expect(componentValue(buildChartRows([], [effect('a', '1')], 'x')[0], 'unrealized')).toBe(0);
    });
});
