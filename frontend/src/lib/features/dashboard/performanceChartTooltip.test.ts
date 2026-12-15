/**
 * The Performance chart's tooltip and its position (`performanceChartTooltip.ts`). What the tooltip writes for an amount under each
 * locale and under privacy is pinned through the chart in `PerformanceChart.test.ts`.
 */
import {describe, expect, it} from 'vitest';
import {buildPerformanceLabels} from './performanceChartLabels';
import type {AssetRow, ChartRow} from './performanceChartRows';
import {buildPerformanceTooltip, createPerformanceTooltipPosition, type PerformanceView} from './performanceChartTooltip';

const keep = (key: string): string => key;
const view = (over: Partial<PerformanceView> = {}): PerformanceView => ({t: keep, labels: buildPerformanceLabels(keep), currency: 'EUR', isDark: false, scope: undefined, ...over});

const asset: AssetRow = {
    key: 'a',
    kind: 'asset',
    label: 'Alpha',
    assetId: 1,
    assetTicker: 'ALP',
    brokerName: 'Broker One',
    startValue: 1000,
    endValue: 1100,
    net: 100,
    netPct: 0.1,
    isFullySold: false,
    components: {unrealized: 120, realized: 0, income: 5, costs: -25},
    componentPcts: {unrealized: 0.12, realized: null, income: 0.005, costs: -0.025},
};
const other: ChartRow = {key: 'o', kind: 'other', label: 'Unallocated costs', code: null, category: 'Cost', brokerName: null, net: -45};

describe('buildPerformanceTooltip', () => {
    it('writes the title with the ticker, the status, the net, the four components and the values', () => {
        const html = buildPerformanceTooltip(asset, view());
        expect(html).toContain('Alpha (ALP)');
        expect(html).toContain('Open at period end');
        for (const caption of ['Period P&L', 'Unrealized Δ', 'Realized Sales', 'Income', 'Costs', 'Start Value', 'End Value', 'Broker']) {
            expect(html, caption).toContain(caption);
        }
        expect(html).toContain('Broker One');
    });

    it('says Closed for a fully sold asset, and writes a dash for a missing broker', () => {
        expect(buildPerformanceTooltip({...asset, isFullySold: true}, view())).toContain('Closed by period end');
        expect(buildPerformanceTooltip({...asset, brokerName: ''}, view())).toContain('—');
    });

    it('writes an effect with its category, its net and its broker, and no tooltip for the section row', () => {
        const html = buildPerformanceTooltip(other, view());
        expect(html).toContain('Unallocated costs');
        expect(html).toContain('Cost');
        expect(html).toContain('—');
        expect(buildPerformanceTooltip({key: 's', kind: 'section', label: 'x', net: 0}, view())).toBe('');
    });

    it('paints in the theme it is given', () => {
        expect(buildPerformanceTooltip(asset, view({isDark: true}))).not.toBe(buildPerformanceTooltip(asset, view({isDark: false})));
    });
});

describe('createPerformanceTooltipPosition', () => {
    const size = {contentSize: [200, 100] as [number, number], viewSize: [800, 600] as [number, number]};

    it('centres the tooltip above the point, clear of the bar', () => {
        const position = createPerformanceTooltipPosition(() => null);
        expect(position([400, 300], null, null, null, size)).toEqual([300, 184]);
    });

    it('keeps it inside the view on the left and on the right', () => {
        const position = createPerformanceTooltipPosition(() => null);
        expect(position([10, 300], null, null, null, size)[0]).toBe(8);
        expect(position([790, 300], null, null, null, size)[0]).toBe(800 - 200 - 8);
    });

    it('lets it go above the top edge, and pulls it up above the bottom of the visible window', () => {
        expect(createPerformanceTooltipPosition(() => null)([400, 20], null, null, null, size)[1]).toBeLessThan(0);
        expect(createPerformanceTooltipPosition(() => 150)([400, 300], null, null, null, size)[1]).toBe(150 - 100 - 8);
    });
});
