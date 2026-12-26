// @vitest-environment jsdom
/**
 * LotWacPriceChart: what the price chart shows and reports, apart from its lines.
 *
 *   - which of the two units can be chosen, and the fall back to money when percentages are gone;
 *   - when there is nothing to draw, and when the market price line is drawn;
 *   - a click on a lot's bubble picks the lot, a double click on an event's mark opens the event;
 *   - the bubble a warning row points at is the one highlighted;
 *   - the date range it reports, the 0 % line, the «from zero» axis, the given range and zoom window;
 *   - which income is marked.
 *
 * The lines and steps are in `LotWacPriceChart.steps.test.ts`, the figures of the marks' boxes in the quote-base file.
 * ECharts is a recorder (jsdom has no canvas): it keeps every `setOption` payload, every action and the handlers `on`
 * was given. No pixel, colour or translated text is asserted.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

const {chartInstances, echartsModule} = vi.hoisted(() => {
    interface FakeChart {
        options: Array<Record<string, unknown>>;
        actions: Array<Record<string, unknown>>;
        handlers: Map<string, Array<(event: unknown) => void>>;
        fire: (event: string, params: unknown) => void;
        [method: string]: unknown;
    }
    const chartInstances: FakeChart[] = [];
    function createFakeChart(dom: unknown): FakeChart {
        let disposed = false;
        const chart: FakeChart = {
            options: [],
            actions: [],
            handlers: new Map(),
            fire: (event, params) => {
                for (const handler of chart.handlers.get(event) ?? []) handler(params);
            },
            setOption: (option: Record<string, unknown>) => void chart.options.push(option),
            getOption: () => ({}),
            getDom: () => dom,
            getWidth: () => 1200,
            getHeight: () => 400,
            on: (event: string, handler: (event: unknown) => void) => void chart.handlers.set(event, [...(chart.handlers.get(event) ?? []), handler]),
            off: (event: string) => void chart.handlers.delete(event),
            getZr: () => ({on: () => {}, off: () => {}}),
            dispatchAction: (action: Record<string, unknown>) => void chart.actions.push(action),
            convertToPixel: (_finder: unknown, value: number) => value / 1_000_000_000,
            resize: () => {},
            clear: () => {},
            isDisposed: () => disposed,
            dispose: () => {
                disposed = true;
            },
        };
        chartInstances.push(chart);
        return chart;
    }
    return {
        chartInstances,
        echartsModule: {
            init: (dom: unknown) => createFakeChart(dom),
            format: {getTextRect: (text: string) => ({x: 0, y: 0, width: text.length * 7, height: 14})},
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

import {cleanup, fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import LotWacPriceChart from './LotWacPriceChart.svelte';

/** One stretch of average cost, with the change the backend sends when it knows one. */
const cost = (broker_id: number, ratio: string | null) => ({broker_id, date: '2026-01-02', through: '2026-01-31', wac: '10', pool_qty: '10', change_ratio: ratio});
const price = (ratio: string | null, value: string | null = '20') => ({date: '2026-01-02', through: '2026-01-31', market_price: value, currency: 'EUR', estimated: false, change_ratio: ratio});

const lot = (id: number, extra: Record<string, unknown> = {}) => ({
    lot_id: id,
    direction: 'LONG',
    opening_date: `2026-01-0${id + 4}`,
    opening_broker_id: 1,
    open_quantity: '10',
    original_quantity: '10',
    opening_unit_price: '10',
    total_return: '0.2',
    total_unit_value: '12',
    total_pnl: '20',
    original_cost: '100',
    asset_income: '0',
    value_source: 'MARKET_PRICE',
    ...extra,
});

const PROPS = {
    brokerWacHistory: [cost(1, '0')] as unknown[],
    cumulativeWacHistory: [] as unknown[],
    marketPriceHistory: [price('0.1')] as unknown[],
    range: {start: '2026-01-02', end: '2026-01-31'},
    lotEvents: [] as unknown[],
    lots: [] as unknown[],
    brokers: [{id: 1, name: 'Broker One'}],
    currency: 'EUR',
    xAxisRange: null as {min: string; max: string} | null,
};

interface Drawn {
    id?: string;
    name?: string;
    type?: string;
    data?: Array<Record<string, any>>;
}
interface Option {
    series: Drawn[];
    xAxis: {min?: string; max?: string};
    yAxis: {min?: unknown; max?: unknown};
    dataZoom: Array<{start: number; end: number}>;
}

const chart = () => chartInstances[chartInstances.length - 1];
const fullOptions = () => (chartInstances[0]?.options ?? []).filter((option) => Array.isArray(option.series)) as unknown as Option[];
const option = (): Option => fullOptions()[fullOptions().length - 1];
const seriesById = (id: string) => option().series.find((series) => series.id === id);
const BUBBLES = 'lot-performance-bubbles';
const bubbleIds = (): number[] => (seriesById(BUBBLES)?.data ?? []).map((datum) => datum.lotBubbleId as number);
const root = () => screen.getByTestId('lot-wac-price-chart');
const absolute = () => screen.getByTestId('lot-wac-toggle-absolute');
const percentage = () => screen.getByTestId('lot-wac-toggle-percentage');

async function mounted(props: Record<string, unknown> = {}) {
    const callbacks = {onSelectionChange: vi.fn(), onEventDoubleClick: vi.fn(), onRangeComputed: vi.fn(), onLoadingChange: vi.fn()};
    const view = render(LotWacPriceChart, {props: {...PROPS, ...callbacks, ...props} as never});
    return {view, ...callbacks};
}

async function drawn(props: Record<string, unknown> = {}) {
    const result = await mounted(props);
    await waitFor(() => expect(fullOptions().length).toBeGreaterThan(0), {timeout: 4_000});
    return result;
}

async function inPercentage(): Promise<void> {
    await fireEvent.click(percentage());
    await waitFor(() => expect(option().series.some((series) => series.name === '__zero-baseline')).toBe(true));
}

beforeAll(async () => {
    await setupI18n();
});
beforeEach(() => {
    chartInstances.length = 0;
});
afterEach(() => {
    vi.useRealTimers();
    cleanup();
});

describe('the two units', () => {
    it('start in money, and move to percentages when the backend sends one', async () => {
        await drawn();
        expect(absolute()).toHaveAttribute('aria-pressed', 'true');
        expect(percentage()).not.toHaveAttribute('data-disabled-reason');
        expect(screen.getByTestId('lot-wac-yaxis-toggle')).toBeInTheDocument();

        await inPercentage();

        expect(percentage()).toHaveAttribute('aria-pressed', 'true');
        expect(absolute()).toHaveAttribute('aria-pressed', 'false');
        // The «from zero» choice is one of money only.
        expect(screen.queryByTestId('lot-wac-yaxis-toggle')).not.toBeInTheDocument();
    });

    it.each([
        ['no line has a change and no lot a return', {brokerWacHistory: [cost(1, null)], marketPriceHistory: [price(null)], lots: [lot(1, {total_return: null})]}],
        ['the only return is a short lot’s, which has no bubble', {brokerWacHistory: [cost(1, null)], marketPriceHistory: [price(null)], lots: [lot(1, {direction: 'SHORT'})]}],
    ])('keep percentages shut when %s', async (_case, props) => {
        await drawn(props);
        expect(percentage()).toHaveAttribute('data-disabled-reason', 'no-percent-data');

        await fireEvent.click(percentage());

        expect(absolute()).toHaveAttribute('aria-pressed', 'true');
        expect(screen.getByTestId('lot-wac-yaxis-toggle')).toBeInTheDocument();
    });

    it('go back to money when the percentages go away', async () => {
        const {view} = await drawn();
        await inPercentage();

        await view.rerender({brokerWacHistory: [cost(1, null)], marketPriceHistory: [price(null)]} as never);

        await waitFor(() => expect(absolute()).toHaveAttribute('aria-pressed', 'true'));
        expect(percentage()).toHaveAttribute('data-disabled-reason', 'no-percent-data');
    });
});

describe('what there is to draw', () => {
    it('is nothing without a history: the chart says so and draws no option', async () => {
        const {onLoadingChange} = await mounted({brokerWacHistory: [], marketPriceHistory: []});

        // The drawing is attempted (the chart is there) before anything is asked of what it drew.
        await waitFor(() => expect(chartInstances.length).toBeGreaterThan(0));
        expect(onLoadingChange).toHaveBeenCalledWith(false);
        expect(root().dataset.state).toBe('empty');
        expect(root().dataset.priceLine).toBe('absent');
        expect(fullOptions()).toEqual([]);
    });

    it('is the bubbles alone, in percentages, for lots with a return and no history', async () => {
        await mounted({brokerWacHistory: [], marketPriceHistory: [], lots: [lot(1)]});
        expect(root().dataset.state).toBe('empty');

        await fireEvent.click(percentage());

        await waitFor(() => expect(root().dataset.state).toBe('drawn'));
        await waitFor(() => expect(bubbleIds()).toEqual([1]));
        expect(root().dataset.priceLine).toBe('absent');
    });

    it('includes the market price line when the market has a price', async () => {
        await drawn();
        expect(root().dataset.state).toBe('drawn');
        expect(root().dataset.priceLine).toBe('drawn');
    });

    it('draws the costs without a price line when the market has no price', async () => {
        await drawn({marketPriceHistory: [price(null, null)]});
        expect(root().dataset.state).toBe('drawn');
        expect(root().dataset.priceLine).toBe('absent');
    });

    it('drops the price line in percentages when the market sends no change', async () => {
        await drawn({marketPriceHistory: [price(null)]});
        expect(root().dataset.priceLine).toBe('drawn');

        await inPercentage();

        expect(root().dataset.state).toBe('drawn');
        expect(root().dataset.priceLine).toBe('absent');
    });

    it('goes back to empty when the history goes', async () => {
        const {view} = await drawn();

        await view.rerender({brokerWacHistory: [], marketPriceHistory: []} as never);

        await waitFor(() => expect(root().dataset.state).toBe('empty'));
    });
});

describe('a click on a lot’s bubble', () => {
    const LOTS = [lot(1), lot(2)];

    it('adds the lot to the ones picked, and takes a picked one away', async () => {
        const {onSelectionChange} = await drawn({lots: LOTS, selectedLotIds: [1]});

        chart().fire('click', {data: {lotBubbleId: 2}});
        expect(onSelectionChange).toHaveBeenLastCalledWith([1, 2]);

        chart().fire('click', {data: {lotBubbleId: 1}});
        expect(onSelectionChange).toHaveBeenLastCalledWith([]);
    });

    it('reads the lots picked at the time of the click', async () => {
        const {view, onSelectionChange} = await drawn({lots: LOTS});

        await view.rerender({selectedLotIds: [2]} as never);
        chart().fire('click', {data: {lotBubbleId: 1}});

        expect(onSelectionChange).toHaveBeenLastCalledWith([2, 1]);
    });

    it('picks nothing for a click that is not on a bubble', async () => {
        const {onSelectionChange} = await drawn({lots: LOTS});

        chart().fire('click', {data: {name: 'a mark'}});
        chart().fire('click', {});

        expect(onSelectionChange).not.toHaveBeenCalled();
    });
});

describe('a double click on the mark of an event', () => {
    const buy = {lot_id: 1, transaction_id: 7, broker_id: 1, date: '2026-01-05', kind: 'BUY', quantity: '10', unit_price: '10', opening_value: '100'};

    it('opens that event', async () => {
        const {onEventDoubleClick} = await drawn({lotEvents: [buy]});
        const mark = option()
            .series.filter((series) => series.type === 'scatter')
            .flatMap((series) => series.data ?? [])
            .find((datum) => datum.meta?.event)!;

        chart().fire('dblclick', {seriesType: 'scatter', data: mark});

        expect(onEventDoubleClick).toHaveBeenCalledTimes(1);
        expect(onEventDoubleClick.mock.calls[0][0]).toMatchObject({kind: 'BUY', transaction_id: 7});
    });

    it('opens nothing on a line, or on a mark without an event', async () => {
        const {onEventDoubleClick} = await drawn({lotEvents: [buy]});

        chart().fire('dblclick', {seriesType: 'line', data: {meta: {event: buy}}});
        chart().fire('dblclick', {seriesType: 'scatter', data: {value: ['2026-01-05', 10]}});

        expect(onEventDoubleClick).not.toHaveBeenCalled();
    });
});

describe('pointing at a lot from elsewhere', () => {
    const pulse = (view: {component: unknown}, lotId: number) => (view.component as {pulseLot: (id: number) => void}).pulseLot(lotId);
    const pulses = () => chart().actions.filter((action) => action.type === 'highlight' || action.type === 'downplay');

    it('highlights that lot’s bubble three times, and no other', async () => {
        const {view} = await drawn({lots: [lot(1, {total_unit_value: null}), lot(2), lot(3)]});
        // The first lot has no value, so no bubble: the others are not where their lot is in the list.
        const index = bubbleIds().indexOf(3);
        expect(index).toBeGreaterThanOrEqual(0);
        vi.useFakeTimers();

        pulse(view, 3);
        vi.runAllTimers();

        expect(pulses().map((action) => action.type)).toEqual(['highlight', 'downplay', 'highlight', 'downplay', 'highlight', 'downplay']);
        expect(pulses().every((action) => action.seriesId === BUBBLES && action.dataIndex === index)).toBe(true);
    });

    it('does nothing for a lot without a bubble', async () => {
        const {view} = await drawn({lots: [lot(1, {total_unit_value: null}), lot(2)]});
        vi.useFakeTimers();

        pulse(view, 1);
        pulse(view, 99);
        vi.runAllTimers();

        expect(pulses()).toEqual([]);
    });

    it('starts over on the lot asked last', async () => {
        const {view} = await drawn({lots: [lot(1), lot(2)]});
        const second = bubbleIds().indexOf(2);
        vi.useFakeTimers();

        pulse(view, 1);
        pulse(view, 2);
        vi.runAllTimers();

        expect(pulses().length).toBe(6);
        expect(pulses().every((action) => action.dataIndex === second)).toBe(true);
    });
});

describe('the frame of the drawing', () => {
    it('reports the first and last day it draws', async () => {
        const {onRangeComputed, onLoadingChange} = await drawn();

        await waitFor(() => expect(onRangeComputed).toHaveBeenCalledWith('2026-01-02', '2026-01-31'));
        expect(onLoadingChange).toHaveBeenCalledWith(false);
    });

    it('takes the dates of the axis from the range given', async () => {
        await drawn({xAxisRange: {min: '2025-12-01', max: '2026-02-28'}});

        expect(option().xAxis.min).toBe('2025-12-01');
        expect(option().xAxis.max).toBe('2026-02-28');
    });

    it('draws the 0 % line in percentages only, with 0 inside the axis', async () => {
        // A loss only: without the clamp the axis would stop below 0.
        await drawn({brokerWacHistory: [cost(1, '-0.2')], marketPriceHistory: [price('-0.1')]});
        expect(option().series.some((series) => series.name === '__zero-baseline')).toBe(false);

        await inPercentage();

        expect(option().yAxis.max).toBeGreaterThanOrEqual(0);
        expect(option().yAxis.min).toBeLessThan(0);
    });

    it('starts the money axis at zero on request, and fits the figures again', async () => {
        await drawn();
        expect(option().yAxis.min).toBeGreaterThan(0);

        await fireEvent.click(screen.getByTestId('lot-wac-yaxis-zero'));
        await waitFor(() => expect(option().yAxis.min).toBe(0));
        expect(screen.getByTestId('lot-wac-yaxis-zero')).toHaveAttribute('aria-pressed', 'true');

        await fireEvent.click(screen.getByTestId('lot-wac-yaxis-auto'));
        await waitFor(() => expect(option().yAxis.min).toBeGreaterThan(0));
    });

    it('keeps the zoom window of the Gantt when it redraws, and takes a new one', async () => {
        const {view} = await drawn({externalZoomStart: 25, externalZoomEnd: 75});
        expect(option().dataZoom.map(({start, end}) => [start, end])).toEqual(option().dataZoom.map(() => [25, 75]));
        expect(option().dataZoom.length).toBeGreaterThan(0);

        chart().actions.length = 0;
        await view.rerender({externalZoomStart: 10, externalZoomEnd: 60} as never);

        await waitFor(() => expect(chart().actions).toContainEqual({type: 'dataZoom', start: 10, end: 60}));
    });
});

describe('the income marked on the price', () => {
    const income = (id: number, type: string, date: string | null) => ({id, type, date, lot_ids: [1], amount: '5', currency: 'EUR', broker_id: 1});
    const incomeMarks = () => option().series.flatMap((series) => (series.data ?? []).filter((datum) => datum.incomeEvent));

    it('marks dividends and interest that have a date, in money only', async () => {
        const events = [income(1, 'DIVIDEND', '2026-01-10'), income(2, 'INTEREST', '2026-01-20'), income(3, 'FEE', '2026-01-15'), income(4, 'DIVIDEND', null)];
        await drawn({incomeEvents: events});

        expect(incomeMarks().map((datum) => datum.incomeEvent.id)).toEqual([1, 2]);
        expect(incomeMarks().map((datum) => datum.value[0])).toEqual(['2026-01-10', '2026-01-20']);

        await inPercentage();

        expect(incomeMarks()).toEqual([]);
    });
});
