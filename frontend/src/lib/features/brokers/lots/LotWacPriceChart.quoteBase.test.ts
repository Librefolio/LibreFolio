// @vitest-environment jsdom
/**
 * LotWacPriceChart: the marker tooltips write unit prices on the asset's quote scale, as the lines and the market price are.
 *
 * The lots analysis sends unit prices per single unit (cost ÷ quantity) with the asset's `quote_base_quantity`: a bond quoted
 * per 100 nominal bought at 98.70 arrives as 0.987. The lines and bubbles were lifted to the quote scale and
 * the marker tooltips were not, so they read 0.987 under an axis reading 98.70.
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

import {render, setupI18n, waitFor} from '$test/component';
import {formatExactCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
import LotWacPriceChart from './LotWacPriceChart.svelte';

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

describe('the WAC chart marker tooltips', () => {
    /** A price per quote base as the marker tooltip writes it: a detail, every digit of its decimal text, public (DF-8h-3). */
    const price = (amount: string) => formatExactCurrencyAmountPlain(amount, 'EUR', {sensitivity: 'public'});
    const events = [
        {lot_id: 1, transaction_id: 1, date: '2026-01-05', kind: 'BUY', broker_id: 1, quantity: '10000', unit_price: '0.987', opening_value: '9870', lot_quantity_after: '10000', lot_unit_cost_after: '0.987'},
        {lot_id: 1, transaction_id: 2, date: '2026-01-12', kind: 'SPLIT', broker_id: 1, quantity: '20000', ratio: '2', lot_quantity_before: '10000', lot_quantity_after: '20000', lot_unit_cost_before: '0.987', lot_unit_cost_after: '0.4935'},
        {lot_id: 1, transaction_id: 3, date: '2026-01-20', kind: 'SELL', broker_id: 1, quantity: '500', unit_price: '1.25', close_unit_price: '1.25', proceeds: '625', realized_pnl: '12'},
    ];

    /** The tooltip of the marker of one kind, as ECharts asks its series for it. */
    async function markerTooltip(kind: string, quoteBaseQuantity: number): Promise<string> {
        render(LotWacPriceChart, {
            props: {
                brokerWacHistory: [{broker_id: 1, date: '2026-01-05', through: '2026-01-31', wac: '0.987', pool_qty: '10000'}],
                cumulativeWacHistory: [],
                marketPriceHistory: [{date: '2026-01-02', through: '2026-01-31', market_price: '99', currency: 'EUR', estimated: false}],
                range: {start: '2026-01-02', end: '2026-01-31'},
                lotEvents: events,
                lots: [],
                brokers,
                currency: 'EUR',
                xAxisRange: null,
                quoteBaseQuantity,
            } as never,
        });
        const found = () =>
            fullOption()
                ?.series.flatMap((series) => (series.data ?? []).map((datum) => ({series, datum})))
                .find(({datum}) => datum.meta?.event?.kind === kind);
        await waitFor(() => expect(found(), `the ${kind} marker is drawn`).toBeDefined(), {timeout: 5_000});
        const {series, datum} = found()!;
        return series.tooltip!.formatter!({data: datum});
    }

    it('writes the purchase price per 100 for a bond quoted per 100', async () => {
        expect(await markerTooltip('BUY', 100)).toContain(price('98.7'));
    });

    it('writes the sale price per 100 for a bond quoted per 100', async () => {
        expect(await markerTooltip('SELL', 100)).toContain(price('125'));
    });

    it('writes both sides of a split per 100 for a bond quoted per 100', async () => {
        const html = await markerTooltip('SPLIT', 100);
        expect(html).toContain(price('98.7'));
        expect(html).toContain(price('49.35'));
    });

    it('writes the price as it arrives for an asset quoted per unit', async () => {
        expect(await markerTooltip('SELL', 1)).toContain(price('1.25'));
    });
});
