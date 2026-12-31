// @vitest-environment jsdom
/**
 * LotComparisonChart: what the Value | Return chart shows for the lots picked, apart from its steps.
 *
 *   - no lot picked, lots without history, and the choices each mode offers;
 *   - which lots have a line of their own on returns: one without a return keeps it in money, not in percentages;
 *   - the note on lots valued at cost;
 *   - which income is marked, in which order;
 *   - the dots of each lot under the pointer;
 *   - the line after fees and taxes: its legend entry, and how long it holds before an unknown day;
 *   - the «from zero» axis, the given range, and the axis under privacy.
 *
 * The sums and the step lines are in `LotComparisonChart.steps.test.ts`, the boxes in `lotComparisonTooltips.test.ts`.
 * ECharts is a recorder (jsdom has no canvas): it keeps every `setOption` payload and the handlers `on` was given.
 * No pixel, colour or translated text is asserted.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

const {chartInstances, echartsModule} = vi.hoisted(() => {
    interface FakeChart {
        options: Array<Record<string, unknown>>;
        cleared: number;
        handlers: Map<string, Array<(event: unknown) => void>>;
        zrHandlers: Map<string, Array<(event: unknown) => void>>;
        fire: (event: string, params: unknown) => void;
        [member: string]: unknown;
    }
    const chartInstances: FakeChart[] = [];
    function createFakeChart(dom: unknown): FakeChart {
        let disposed = false;
        const listen = (map: Map<string, Array<(event: unknown) => void>>) => (event: string, handler: (event: unknown) => void) => void map.set(event, [...(map.get(event) ?? []), handler]);
        const chart: FakeChart = {
            options: [],
            cleared: 0,
            handlers: new Map(),
            zrHandlers: new Map(),
            fire: (event, params) => {
                for (const handler of [...(chart.handlers.get(event) ?? []), ...(chart.zrHandlers.get(event) ?? [])]) handler(params);
            },
            setOption: (option: Record<string, unknown>) => void chart.options.push(option),
            getOption: () => ({}),
            getDom: () => dom,
            getWidth: () => 1200,
            getHeight: () => 400,
            on: (event: string, handler: (event: unknown) => void) => listen(chart.handlers)(event, handler),
            off: (event: string) => void chart.handlers.delete(event),
            getZr: () => ({on: (event: string, handler: (event: unknown) => void) => listen(chart.zrHandlers)(event, handler), off: (event: string) => void chart.zrHandlers.delete(event)}),
            dispatchAction: () => {},
            convertToPixel: (_finder: unknown, value: number) => value / 1_000_000_000,
            resize: () => {},
            clear: () => void (chart.cleared += 1),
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
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import LotComparisonChart from './LotComparisonChart.svelte';

const value = (lot_id: number, date: string, open_value: number) => ({lot_id, date, through: '2026-01-31', open_value: String(open_value), proceeds: '0', total_value: String(open_value), original_cost: '1000', pnl: String(open_value - 1000), income: '0'});
const ret = (lot_id: number, date: string, total_return: number | null) => ({lot_id, date, through: '2026-01-31', total_return: total_return == null ? null : String(total_return), relative_return: null});
const lot = (lot_id: number, extra: Record<string, unknown> = {}) => ({lot_id, direction: 'LONG', opening_date: `2026-01-0${lot_id + 1}`, opening_broker_id: 1, value_source: 'MARKET_PRICE', original_cost: '1000', ...extra});

/** Two lots with a return and a third without one (a free reward has none). */
const LOTS = [lot(1), lot(2), lot(3)];
const VALUE = [value(1, '2026-01-02', 1100), value(2, '2026-01-03', 1200), value(3, '2026-01-04', 300)];
const RETURN = [ret(1, '2026-01-02', 0.1), ret(2, '2026-01-03', 0.2), ret(3, '2026-01-04', null)];

const PROPS = {
    selectedLots: LOTS as unknown[],
    valueHistory: VALUE as unknown[],
    returnHistory: RETURN as unknown[],
    range: {start: '2026-01-02', end: '2026-01-31'},
    brokers: [{id: 1, name: 'Broker One'}],
    currency: 'EUR',
    xAxisRange: null as {min: string; max: string} | null,
};

interface Drawn {
    id?: string;
    name?: string;
    type?: string;
    data?: any[];
}
interface Option {
    legend: {data: Array<string | {name: string; icon?: string}>};
    series: Drawn[];
    xAxis: {min?: string; max?: string};
    yAxis: {min?: unknown; max?: unknown; axisLabel: {formatter: (value: number) => string}};
}

const chart = () => chartInstances[chartInstances.length - 1];
const fullOptions = () => chartInstances.flatMap((instance) => instance.options).filter((option) => Array.isArray(option.series) && option.tooltip != null) as unknown as Option[];
const option = (): Option => fullOptions()[fullOptions().length - 1];
/** The payloads that only move the dots of the lots. */
const dotPayloads = () => chart().options.filter((payload) => payload.tooltip == null && Array.isArray(payload.series)) as unknown as Array<{series: Drawn[]}>;
/** The lots that have a line of their own (`return-<lot id>`). */
const lotsDrawn = (): number[] =>
    option()
        .series.flatMap((series) => /^return-(\d+)$/.exec(series.id ?? '')?.slice(1) ?? [])
        .map(Number);
const press = (testId: string) => fireEvent.click(screen.getByTestId(testId));

async function drawn(props: Record<string, unknown> = {}) {
    const view = render(LotComparisonChart, {props: {...PROPS, ...props} as never});
    await waitFor(() => expect(fullOptions().length).toBeGreaterThan(0), {timeout: 4_000});
    return view;
}

/** After a choice: the option drawn for it. */
async function redrawn(act: () => Promise<unknown>): Promise<Option> {
    const before = fullOptions().length;
    await act();
    await waitFor(() => expect(fullOptions().length).toBeGreaterThan(before));
    return option();
}

beforeAll(async () => {
    await setupI18n();
});
beforeEach(() => {
    chartInstances.length = 0;
    setPrivacyEnabled(false);
});
afterEach(() => {
    setPrivacyEnabled(false);
    cleanup();
});

describe('what there is to compare', () => {
    it('is nothing until a lot is picked: no chart, a place that says so', async () => {
        const view = render(LotComparisonChart, {props: {...PROPS, selectedLots: []} as never});

        expect(screen.getByTestId('lot-comparison-empty')).toBeInTheDocument();
        expect(screen.queryByTestId('lot-comparison-echart')).not.toBeInTheDocument();

        await view.rerender({selectedLots: LOTS} as never);

        expect(screen.queryByTestId('lot-comparison-empty')).not.toBeInTheDocument();
        await waitFor(() => expect(fullOptions().length).toBeGreaterThan(0));
    });

    it('draws nothing for picked lots that have no history, and clears what it had', async () => {
        const view = await drawn();
        const before = fullOptions().length;

        await view.rerender({valueHistory: [], returnHistory: []} as never);

        await waitFor(() => expect(chart().cleared).toBeGreaterThan(0));
        expect(fullOptions().length).toBe(before);
    });

    it('offers the «from zero» axis on values, and the unit and the axis on returns', async () => {
        await drawn();
        expect(screen.getByTestId('lot-comparison-mode-value')).toHaveAttribute('aria-pressed', 'true');
        expect(screen.getByTestId('lot-comparison-value-yaxis-toggle')).toBeInTheDocument();
        expect(screen.queryByTestId('lot-comparison-return-abs-pct-toggle')).not.toBeInTheDocument();

        await press('lot-comparison-mode-return');

        expect(screen.getByTestId('lot-comparison-mode-return')).toHaveAttribute('aria-pressed', 'true');
        expect(screen.getByTestId('lot-comparison-return-abs')).toHaveAttribute('aria-pressed', 'true');
        expect(screen.getByTestId('lot-comparison-return-yaxis-toggle')).toBeInTheDocument();
        expect(screen.queryByTestId('lot-comparison-value-yaxis-toggle')).not.toBeInTheDocument();
    });
});

describe('which lots the return mode draws a line for', () => {
    it('has a line for every lot with a history in money, and only for those with a return in percentages', async () => {
        await drawn();
        await redrawn(() => press('lot-comparison-mode-return'));
        expect(lotsDrawn()).toEqual([1, 2, 3]);

        await redrawn(() => press('lot-comparison-return-pct'));
        expect(lotsDrawn()).toEqual([1, 2]);
    });

    it('has nothing to draw in percentages when no picked lot has a return', async () => {
        await drawn({selectedLots: [lot(3)], valueHistory: [VALUE[2]], returnHistory: [RETURN[2]]});
        await redrawn(() => press('lot-comparison-mode-return'));

        await press('lot-comparison-return-pct');

        await waitFor(() => expect(chart().cleared).toBeGreaterThan(0));
    });
});

describe('the note on lots valued at cost', () => {
    const note = () => screen.queryByTestId('lot-comparison-estimated-at-cost-legend');

    it('shows on values when a picked lot is valued at cost, and not on returns', async () => {
        await drawn({selectedLots: [lot(1), lot(2, {value_source: 'ESTIMATED_AT_COST'})]});
        expect(note()).toBeInTheDocument();

        await press('lot-comparison-mode-return');

        expect(note()).not.toBeInTheDocument();
    });

    it('does not show when every picked lot has a market price', async () => {
        await drawn();
        expect(note()).not.toBeInTheDocument();
    });
});

describe('the income marked on the chart', () => {
    const income = (id: number, type: string, date: string | null, broker_id = 1) => ({id, type, date, broker_id, lot_ids: [1], amount: '5', currency: 'EUR'});
    const marks = () => option().series.flatMap((series) => (series.data ?? []).filter((datum) => datum?.incomeEvent));

    it('takes dividends and interest that have a date, by date, then kind, then broker', async () => {
        const events = [income(1, 'INTEREST', '2026-01-20'), income(2, 'DIVIDEND', '2026-01-20', 2), income(3, 'DIVIDEND', '2026-01-20', 1), income(4, 'DIVIDEND', '2026-01-10'), income(5, 'FEE', '2026-01-15'), income(6, 'DIVIDEND', null)];

        await drawn({incomeEvents: events});

        expect(marks().map((datum) => datum.incomeEvent.id)).toEqual([4, 3, 2, 1]);
    });
});

describe('the dots of the lots under the pointer', () => {
    const day = (iso: string) => new Date(`${iso}T00:00:00`).getTime();
    const point = (iso: string) => chart().fire('updateAxisPointer', {axesInfo: [{axisDim: 'x', value: day(iso)}]});

    it('come with the pointer on returns, once per day, and go when it leaves', async () => {
        await drawn();
        await redrawn(() => press('lot-comparison-mode-return'));

        point('2026-01-10');
        expect(dotPayloads()).toHaveLength(1);
        expect(dotPayloads()[0].series[0].data!.length).toBeGreaterThan(0);

        point('2026-01-10');
        expect(dotPayloads()).toHaveLength(1);

        chart().fire('globalout', {});
        expect(dotPayloads()).toHaveLength(2);
        expect(dotPayloads()[1].series[0].data).toEqual([]);
    });

    it('are none on values', async () => {
        await drawn();

        point('2026-01-10');

        expect(dotPayloads().flatMap((payload) => payload.series[0].data)).toEqual([]);
    });
});

describe('the line after fees and taxes', () => {
    const costs = (point: ReturnType<typeof value>, through: string, allocated_fees: string | null) => ({...point, through, allocated_fees, allocated_taxes: '0'});
    const net = () => option().series.find((series) => series.id === 'value-net');
    const legendNames = () => option().legend.data.map((entry) => (typeof entry === 'string' ? entry : entry.name));

    it('has a legend entry of its own drawn as dashes, and one legend name per line', async () => {
        await drawn({selectedLots: [lot(1)], valueHistory: [costs(value(1, '2026-01-02', 1100), '2026-01-31', '5')], returnHistory: [RETURN[0]]});

        expect(net()).toBeDefined();
        expect(option().legend.data.find((entry) => typeof entry !== 'string' && entry.name === net()?.name)).toMatchObject({icon: expect.stringMatching(/^path:/)});
        expect(new Set(legendNames()).size).toBe(option().legend.data.length);
        expect(legendNames()).toHaveLength(6);
    });

    it('holds up to the day before its costs become unknown, and starts again when they are known', async () => {
        const valueHistory = [costs(value(1, '2026-01-02', 1100), '2026-01-12', '5'), costs(value(1, '2026-01-13', 1200), '2026-01-20', null), costs(value(1, '2026-01-21', 1300), '2026-01-31', '5')];
        await drawn({selectedLots: [lot(1)], valueHistory, returnHistory: [RETURN[0]]});
        const byDay = new Map(net()?.data?.map((point) => point.value));

        expect(byDay.get('2026-01-12')).toBe(1095);
        expect(byDay.get('2026-01-13')).toBeNull();
        expect(byDay.get('2026-01-21')).toBe(1295);
    });

    it('is not there for lots with no costs', async () => {
        await drawn({selectedLots: [lot(1)], valueHistory: [costs(value(1, '2026-01-02', 1100), '2026-01-31', '0')], returnHistory: [RETURN[0]]});

        expect(net()).toBeUndefined();
        expect(legendNames()).toHaveLength(5);
    });
});

describe('the frame of the drawing', () => {
    it('starts the value axis at zero on request', async () => {
        await drawn();
        expect(option().yAxis.min).toBeGreaterThan(0);

        const fromZero = await redrawn(() => press('lot-comparison-value-yaxis-zero'));
        expect(fromZero.yAxis.min).toBe(0);

        const fitted = await redrawn(() => press('lot-comparison-value-yaxis-auto'));
        expect(fitted.yAxis.min).toBeGreaterThan(0);
    });

    it('keeps zero inside the return axis on request, whatever the returns', async () => {
        await drawn();
        await redrawn(() => press('lot-comparison-mode-return'));

        const fromZero = await redrawn(() => press('lot-comparison-return-yaxis-zero'));
        const bound = (given: unknown, extent: {min: number; max: number}) => (given as (extent: {min: number; max: number}) => number)(extent);

        expect(bound(fromZero.yAxis.min, {min: 5, max: 9})).toBe(0);
        expect(bound(fromZero.yAxis.min, {min: -5, max: 9})).toBe(-5);
        expect(bound(fromZero.yAxis.max, {min: -9, max: -5})).toBe(0);
        expect(bound(fromZero.yAxis.max, {min: -9, max: 5})).toBe(5);
    });

    it('takes the dates of the axis from the range given, and none without one', async () => {
        const view = await drawn();
        expect(option().xAxis).not.toHaveProperty('min');

        const ranged = await redrawn(() => view.rerender({xAxisRange: {min: '2025-12-01', max: '2026-02-28'}} as never));

        expect([ranged.xAxis.min, ranged.xAxis.max]).toEqual(['2025-12-01', '2026-02-28']);
    });

    it('writes the value axis again when privacy is turned on, without the figures', async () => {
        await drawn();
        const shown = option().yAxis.axisLabel.formatter(1234);
        expect(shown).toMatch(/1/);

        const masked = await redrawn(async () => setPrivacyEnabled(true));

        expect(masked.yAxis.axisLabel.formatter(1234)).not.toMatch(/\d/);
    });
});
