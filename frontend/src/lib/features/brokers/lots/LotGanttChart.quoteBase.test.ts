// @vitest-environment jsdom
/**
 * LotGanttChart: the segment tooltip writes the lot's unit price on the asset's quote scale.
 *
 * The lots analysis sends unit prices per single unit (cost ÷ quantity) with the asset's `quote_base_quantity`: a bond quoted
 * per 100 nominal bought at 98.70 arrives as 0.987. The segment tooltip's «Opening price»
 * printed it as it arrived, 0.987 for a bond the price chart beside it shows at 98.70.
 *
 * ECharts is a recorder (jsdom has no canvas): it keeps every `setOption` payload.
 */
import {beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

const {chartInstances, echartsModule} = vi.hoisted(() => {
    interface FakeChart {
        options: Array<Record<string, unknown>>;
    }
    const chartInstances: FakeChart[] = [];
    function createFakeChart(dom: unknown): FakeChart {
        const options: Array<Record<string, unknown>> = [];
        const base: Record<string, unknown> = {
            options,
            setOption: (option: Record<string, unknown>) => options.push(option),
            getOption: () => ({}),
            getDom: () => dom,
            getWidth: () => 1200,
            getHeight: () => 400,
            isDisposed: () => false,
            getZr: () => ({on: () => {}, off: () => {}}),
            convertToPixel: (_finder: unknown, value: unknown) => (Array.isArray(value) ? [0, 0] : 0),
        };
        const chart = new Proxy(base, {get: (target, name) => (name in target ? target[name as string] : typeof name === 'symbol' || name === 'then' ? undefined : () => undefined)}) as unknown as FakeChart;
        chartInstances.push(chart);
        return chart;
    }
    return {
        chartInstances,
        echartsModule: {
            init: (dom: unknown) => createFakeChart(dom),
            format: {getTextRect: (text: string) => ({x: 0, y: 0, width: text.length * 7, height: 14})},
            graphic: {clipRectByRect: (rect: unknown) => rect},
        },
    };
});

vi.mock('echarts', () => echartsModule);
vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy(
        {},
        {
            get() {
                return vi.fn(async () => ({items: []}));
            },
        },
    ),
}));

import {cleanup, render, screen, setupI18n, waitFor} from '$test/component';
import {formatCompactCurrencyAmountPlain, formatCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
import LotGanttChart from './LotGanttChart.svelte';

interface Drawn {
    name?: string;
    data?: Array<{meta?: {event?: {kind?: string}}}>;
    tooltip?: {formatter?: (param: unknown) => string};
}
interface DrawnOption {
    series: Drawn[];
    tooltip: {formatter: (params: unknown) => string};
}

const brokers = [{id: 1, name: 'Broker One'}];

/** The last full option of the first chart: the one holding the series and the tooltip. */
function fullOption(): DrawnOption | undefined {
    return [...(chartInstances[0]?.options ?? [])].reverse().find((option) => Array.isArray(option.series) && option.tooltip != null) as unknown as DrawnOption | undefined;
}

beforeAll(async () => {
    await setupI18n();
});
beforeEach(() => {
    chartInstances.length = 0;
});

describe('the Gantt segment tooltip', () => {
    const lot = {
        lot_id: 1,
        asset_id: 9,
        direction: 'LONG',
        opening_broker_id: 1,
        opening_transaction_id: 1,
        opening_date: '2026-01-05',
        original_quantity: '10000',
        open_quantity: '10000',
        states: ['OPEN'],
        original_cost: '9870',
        open_value: '9900',
        total_value: '9900',
        total_pnl: '30',
        total_return: '0.003',
    };
    const segment = {fragment_id: 'a', lot_id: 1, direction: 'LONG', custody_type: 'BROKER', broker_id: 1, quantity: '10000', unit_price: '0.987', start_date: '2026-01-05', end_date: null};

    async function segmentTooltip(lotFields: Record<string, unknown>, quoteBaseQuantity: number): Promise<string> {
        render(LotGanttChart, {props: {lots: [{...lot, ...lotFields}], segments: [segment], events: [], brokers, currency: 'EUR', xAxisRange: {min: '2026-01-02', max: '2026-01-31'}, quoteBaseQuantity} as never});
        await waitFor(() => expect(fullOption()).toBeDefined(), {timeout: 5_000});
        return fullOption()!.tooltip.formatter({seriesName: '__segments', dataIndex: 0});
    }

    it('writes the opening price per 100 for a bond quoted per 100', async () => {
        expect(await segmentTooltip({opening_unit_price: '0.987'}, 100)).toContain(formatCurrencyAmountPlain(98.7, 'EUR'));
    });

    it("writes the fragment's price per 100 when the lot has no opening price", async () => {
        expect(await segmentTooltip({opening_unit_price: null}, 100)).toContain(formatCurrencyAmountPlain(98.7, 'EUR'));
    });

    it('writes the price as it arrives for an asset quoted per unit', async () => {
        expect(await segmentTooltip({opening_unit_price: '12.5'}, 1)).toContain(formatCurrencyAmountPlain(12.5, 'EUR'));
    });

    // DF-8 (15/12): the opening price is a unit price, public, and written as a table writes it: two decimals, or as many as its
    // first two significant digits need under 1, trailing zeros dropped down to two.
    it('writes the opening price compact, as the tables do: 0.026009 reads 0.026, 123.456789 reads 123.46', async () => {
        expect(await segmentTooltip({opening_unit_price: '0.026009'}, 1)).toContain(formatCompactCurrencyAmountPlain('0.026009', 'EUR', {sensitivity: 'public'}));
        expect(formatCompactCurrencyAmountPlain('0.026009', 'EUR', {sensitivity: 'public'}), 'control: the compact text has 3 decimals').toMatch(/0[.,]026(?!\d)/);
        chartInstances.length = 0;
        cleanup();
        expect(await segmentTooltip({opening_unit_price: '123.456789'}, 1)).toContain(formatCompactCurrencyAmountPlain('123.456789', 'EUR', {sensitivity: 'public'}));
    });

    // K7a L6: the legend's «in transit» badge wears the role the chart draws a transit segment with (`LOT_GANTT_COLORS.inTransit`,
    // `--lf-cat-stock`), through the utilities of that role, not through a palette violet that follows no theme.
    it('writes the in-transit legend badge in the role of the transit segments, not in a palette colour', async () => {
        await segmentTooltip({}, 1);
        const badge = screen.getByTestId('lot-gantt-legend-transit');
        expect(badge.className).toContain('border-lf-cat-stock');
        expect(badge.className).toContain('text-lf-cat-stock-on-soft');
        expect(badge.className, 'no palette class, no dark: half').not.toMatch(/violet|dark:/);
    });

    it('writes a scaled opening price without the noise of the product: 0.29 per unit is 29.00 per 100', async () => {
        expect(await segmentTooltip({opening_unit_price: '0.29'}, 100)).toContain(formatCompactCurrencyAmountPlain('29', 'EUR', {sensitivity: 'public'}));
    });

    it('names the lot in the header with its year, and a short lot «Short» (as the comparison chart does)', async () => {
        const long = await segmentTooltip({opening_unit_price: '0.987'}, 100);
        expect(long).toContain('Lot 01/05/26');
        chartInstances.length = 0;
        cleanup();
        render(LotGanttChart, {props: {lots: [{...lot, direction: 'SHORT'}], segments: [{...segment, direction: 'SHORT'}], events: [], brokers, currency: 'EUR', xAxisRange: {min: '2026-01-02', max: '2026-01-31'}, quoteBaseQuantity: 100} as never});
        await waitFor(() => expect(fullOption()).toBeDefined(), {timeout: 5_000});
        expect(fullOption()!.tooltip.formatter({seriesName: '__segments', dataIndex: 0})).toContain('Short 01/05/26');
    });
});
