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

import {cleanup, render, setupI18n, waitFor} from '$test/component';
import {formatCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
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
