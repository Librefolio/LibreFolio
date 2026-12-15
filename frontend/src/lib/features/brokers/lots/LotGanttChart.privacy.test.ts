// @vitest-environment jsdom
/**
 * LotGanttChart: in privacy mode the segment tooltip keeps the lot's opening price and hides its value and cost.
 *
 * The product owner's criterion (22/09/2026): a figure is personal when it lets you infer what the user owns. A price per
 * unit does not (the price chart, the lots table and the custody modal show it in the clear); the lot's value and cost
 * do. The tooltip wrote the opening price through the masked money formatter, so privacy mode hid a price the other
 * lot views show.
 *
 * ECharts is a recorder (jsdom has no canvas): it keeps every `setOption` payload.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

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

import {render, setupI18n, waitFor} from '$test/component';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {formatCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';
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
afterEach(() => setPrivacyEnabled(false));

describe('the Gantt segment tooltip in privacy mode', () => {
    const lot = {
        lot_id: 1,
        asset_id: 9,
        direction: 'LONG',
        opening_broker_id: 1,
        opening_transaction_id: 1,
        opening_date: '2026-01-05',
        original_quantity: '10',
        open_quantity: '10',
        states: ['OPEN'],
        opening_unit_price: '12.5',
        original_cost: '125',
        open_value: '9900',
        total_value: '9900',
        total_pnl: '30',
        total_return: '0.003',
    };
    const segment = {fragment_id: 'a', lot_id: 1, direction: 'LONG', custody_type: 'BROKER', broker_id: 1, quantity: '10', unit_price: '12.5', start_date: '2026-01-05', end_date: null};

    async function segmentTooltip(privacy: boolean): Promise<string> {
        setPrivacyEnabled(privacy);
        render(LotGanttChart, {props: {lots: [lot], segments: [segment], events: [], brokers, currency: 'EUR', xAxisRange: {min: '2026-01-02', max: '2026-01-31'}} as never});
        await waitFor(() => expect(fullOption()).toBeDefined(), {timeout: 5_000});
        return fullOption()!.tooltip.formatter({seriesName: '__segments', dataIndex: 0});
    }

    it('keeps the opening price in the clear', async () => {
        expect(await segmentTooltip(true)).toContain(formatCurrencyAmountPlain(12.5, 'EUR', {sensitivity: 'public'}));
    });

    it('hides the lot value, the figure that says what the user holds', async () => {
        const html = await segmentTooltip(true);
        expect(html).toContain(PRIVACY_PLACEHOLDER);
        expect(html).not.toMatch(/9[,.\s\u00a0\u202f]?900/);
    });

    it('shows the lot value when privacy is off (control)', async () => {
        expect(await segmentTooltip(false)).toMatch(/9[,.\s\u00a0\u202f]?900/);
    });
});
