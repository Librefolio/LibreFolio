// @vitest-environment jsdom
/**
 * TimelineLanesChart — the lane timeline's wiring, read off the real component (PF-T1, plan PF).
 *
 * Only `echarts` is replaced, by a recorder, as in `ScatterChart.test.ts`: every `setOption` payload, every listener of the
 * chart and of its canvas layer (`getZr()`), every `dispatchAction`. A test reads what the component decided to draw and
 * delivers a click the way ECharts does. The model (`timelineLanes.ts`) has its own spec; here is what the component owns:
 *
 * - the state it publishes on its root, because an E2E cannot click a canvas — `data-selected`, `data-cursor`, `data-zoom`;
 * - a click on a tick reports its id, the second click on it reports nothing, a click on nothing reports nothing;
 * - marks closer than 18 px draw as one group, a click on it narrows the zoom, a click on a single version moves the cursor;
 * - a chosen tick outside the window moves the window;
 * - a theme change reads the colours again (nothing is kept from the first draw);
 * - the vertical mark on «to» says the date when «to» is not today (PF-D40, PF-D41);
 * - at 375 px the lane name goes above the lane;
 * - the tooltip escapes what the lanes carry.
 *
 * Not asserted: pixels, and any translated text — the zoom buttons are found by `data-testid`.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

type Listener = (params: unknown) => void;

interface FakeChart {
    setOptionCalls: {option: Record<string, unknown>; opts: unknown}[];
    actions: Record<string, unknown>[];
    listeners: Map<string, Listener[]>;
    zrListeners: Map<string, Listener[]>;
    width: number;
    setOption(option: Record<string, unknown>, opts?: unknown): void;
    getOption(): Record<string, unknown>;
    on(event: string, queryOrListener: unknown, listener?: unknown): FakeChart;
    off(event: string, listener?: Listener): FakeChart;
    dispatchAction(action: Record<string, unknown>): void;
    getZr(): {on(event: string, listener: Listener): void; off(event: string, listener?: Listener): void};
    resize(): void;
    getDom(): HTMLElement;
    getWidth(): number;
    getHeight(): number;
    isDisposed(): boolean;
    dispose(): void;
}

const DAY = 86_400_000;

const {charts, tuning, echartsModule} = vi.hoisted(() => {
    const charts: FakeChart[] = [];
    /** The width the fake chart reports: a test sets it before it mounts. */
    const tuning = {width: 900};

    function createFakeChart(dom: HTMLElement): FakeChart {
        let disposed = false;
        let merged: Record<string, unknown> = {};
        const chart: FakeChart = {
            setOptionCalls: [],
            actions: [],
            listeners: new Map(),
            zrListeners: new Map(),
            width: tuning.width,
            setOption(option, opts) {
                chart.setOptionCalls.push({option, opts});
                merged = {...merged, ...option};
            },
            getOption: () => merged,
            on(event, queryOrListener, listener) {
                const handler = typeof queryOrListener === 'function' ? queryOrListener : listener;
                if (typeof handler !== 'function') throw new Error(`on('${event}') was called without a handler`);
                chart.listeners.set(event, [...(chart.listeners.get(event) ?? []), handler as Listener]);
                return chart;
            },
            off(event, listener) {
                chart.listeners.set(event, listener ? (chart.listeners.get(event) ?? []).filter((entry) => entry !== listener) : []);
                return chart;
            },
            dispatchAction: (action) => {
                chart.actions.push(action);
            },
            getZr: () => ({
                on(event, handler) {
                    chart.zrListeners.set(event, [...(chart.zrListeners.get(event) ?? []), handler]);
                },
                off(event, handler) {
                    chart.zrListeners.set(event, handler ? (chart.zrListeners.get(event) ?? []).filter((entry) => entry !== handler) : []);
                },
            }),
            resize: () => {},
            getDom: () => dom,
            getWidth: () => chart.width,
            getHeight: () => 200,
            isDisposed: () => disposed,
            dispose: () => {
                disposed = true;
                chart.listeners.clear();
                chart.zrListeners.clear();
            },
        };
        charts.push(chart);
        return chart;
    }

    return {charts, tuning, echartsModule: {init: (dom: HTMLElement) => createFakeChart(dom), graphic: {clipRectByRect: (rect: unknown) => rect}}};
});

vi.mock('echarts', () => echartsModule);

import {tick} from 'svelte';
import type {ComponentProps} from 'svelte';

import {cleanup, fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import {setRoleReader} from '$lib/theme/roleColors';
import {notifyChartColorsChange} from '$lib/theme/themeMode';
import {dayMs} from './timelineLanes';
import type {TimelineLane} from './timelineLanes';
import TimelineLanesChart from './TimelineLanesChart.svelte';

const TEST_ID = 'timeline-under-test';
const WAIT = {timeout: 2_000};

/** The three shapes of lane: bands with a text, ticks, and marks. */
const LANES: TimelineLane[] = [
    {
        id: 'plan',
        label: 'Plan (fixture)',
        segments: [
            {from: '2026-01-01', to: '2026-07-01', kind: 'text', text: 'first step', on: true},
            {from: '2026-07-01', to: '2027-01-01', kind: 'text', text: 'second step'},
        ],
    },
    {
        id: 'coupons',
        label: 'Coupons (fixture)',
        ticks: [
            {id: 'c1', day: '2026-03-01', tone: 'collected'},
            {id: 'c2', day: '2026-09-01', tone: 'expected'},
            {id: null, day: '2027-01-01', tone: 'end'},
        ],
    },
    {
        id: 'versions',
        label: 'Versions (fixture)',
        segments: [{from: '2026-01-01', to: '2027-01-01', kind: 'thin'}],
        marks: [
            {day: '2026-02-01', who: 'source', pickable: true},
            {day: '2026-02-05', who: 'hand', pickable: true},
            {day: '2026-02-09', who: 'source', pickable: true},
            {day: '2026-11-01', who: 'hand', pickable: true},
        ],
    },
];

function mount(props: Partial<ComponentProps<typeof TimelineLanesChart>> = {}) {
    const all = Object.defineProperties({lanes: LANES, start: '2026-01-01', end: '2027-01-01', today: '2026-12-15', todayLabel: 'today (fixture)', testId: TEST_ID}, Object.getOwnPropertyDescriptors(props)) as ComponentProps<typeof TimelineLanesChart>;
    const utils = render(TimelineLanesChart, all);
    return {...utils, host: screen.getByTestId(TEST_ID)};
}

async function firstDraw(): Promise<FakeChart> {
    await waitFor(() => expect(charts[0]?.setOptionCalls.length ?? 0, 'TimelineLanesChart never called setOption').toBeGreaterThan(0), WAIT);
    return charts[0];
}

interface Series {
    id: string;
    type: string;
    data: any[];
    markLine?: {data: any[]};
    markArea?: {data: any[]};
}

/** The series the chart drew last: ECharts merges by id, so the last payload that names one wins. */
function seriesOf(chart: FakeChart, id: string): Series {
    for (const call of [...chart.setOptionCalls].reverse()) {
        const found = ((call.option.series ?? []) as Series[]).find((entry) => entry.id === id);
        if (found) return found;
    }
    throw new Error(`no series "${id}" was drawn`);
}

function lastOption(chart: FakeChart): Record<string, any> {
    return chart.setOptionCalls.at(-1)!.option as Record<string, any>;
}

function emit(chart: FakeChart, params: unknown): void {
    for (const listener of [...(chart.listeners.get('click') ?? [])]) listener.call(chart, params);
}

function emitZr(chart: FakeChart, params: unknown): void {
    for (const listener of [...(chart.zrListeners.get('click') ?? [])]) listener.call(chart, params);
}

const clickTick = (chart: FakeChart, id: string | null) => emit(chart, {componentType: 'series', seriesId: 'ticks', data: {tick: {id}}});

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    charts.length = 0;
    tuning.width = 900;
    document.documentElement.classList.remove('dark');
    setRoleReader(null);
});

afterEach(() => {
    cleanup();
    setRoleReader(null);
});

describe('TimelineLanesChart — what it publishes', () => {
    it('puts the test id, the chosen ticks, the cursor and the window on its root', async () => {
        const {host} = mount({selected: ['c1'], cursor: '2026-02-10'});
        await firstDraw();

        expect(host).toHaveAttribute('data-testid', TEST_ID);
        expect(host).toHaveAttribute('data-selected', 'c1');
        expect(host).toHaveAttribute('data-cursor', '2026-02-10');
        expect(host).toHaveAttribute('data-zoom', '2026-01-01/2027-01-01');
    });

    it('publishes an empty selection and an empty cursor as present, empty attributes', async () => {
        const {host} = mount();
        await firstDraw();

        expect(host).toHaveAttribute('data-selected', '');
        expect(host).toHaveAttribute('data-cursor', '');
    });

    it('joins several chosen ticks (a whole month) with a comma', async () => {
        const {host} = mount({selected: ['c1', 'c2']});
        await firstDraw();

        expect(host).toHaveAttribute('data-selected', 'c1,c2');
    });

    it('opens on the days asked, and says so in data-zoom', async () => {
        const {host} = mount({open: {from: '2026-03-01', to: '2026-06-01'}});
        await firstDraw();

        const [from, to] = host.getAttribute('data-zoom')!.split('/');
        expect(from >= '2026-02-27' && from <= '2026-03-03').toBe(true);
        expect(to >= '2026-05-29' && to <= '2026-06-03').toBe(true);
    });
});

describe('TimelineLanesChart — the three shapes of lane', () => {
    it('draws bands, ticks and marks from one model', async () => {
        mount();
        const chart = await firstDraw();

        expect(seriesOf(chart, 'segs').data).toHaveLength(3);
        expect(seriesOf(chart, 'ticks').data).toHaveLength(3);
        expect(seriesOf(chart, 'marks').data.length).toBeGreaterThan(0);
        expect(lastOption(chart).yAxis.data).toEqual(['Plan (fixture)', 'Coupons (fixture)', 'Versions (fixture)']);
    });
});

describe('TimelineLanesChart — clicks (test 3)', () => {
    it('a click on a tick reports its id', async () => {
        const onpick = vi.fn();
        mount({onpick});
        const chart = await firstDraw();

        clickTick(chart, 'c2');

        expect(onpick).toHaveBeenCalledExactlyOnceWith('c2');
    });

    it('the second click on the chosen tick reports nothing', async () => {
        const onpick = vi.fn();
        mount({onpick, selected: ['c2']});
        const chart = await firstDraw();

        clickTick(chart, 'c2');

        expect(onpick).toHaveBeenCalledExactlyOnceWith(null);
    });

    it('a tick with no id (the maturity) cannot be chosen', async () => {
        const onpick = vi.fn();
        mount({onpick, selected: ['c1']});
        const chart = await firstDraw();

        clickTick(chart, null);

        expect(onpick).not.toHaveBeenCalled();
    });

    it('a click on nothing reports nothing, while something is chosen', async () => {
        const onpick = vi.fn();
        mount({onpick, selected: ['c1']});
        const chart = await firstDraw();

        emitZr(chart, {target: undefined});

        expect(onpick).toHaveBeenCalledExactlyOnceWith(null);
    });

    it('a click on a drawn shape is not a click on nothing', async () => {
        const onpick = vi.fn();
        mount({onpick, selected: ['c1']});
        const chart = await firstDraw();

        emitZr(chart, {target: {}});

        expect(onpick).not.toHaveBeenCalled();
    });

    it('a click on a single version moves the cursor to its day', async () => {
        const oncursor = vi.fn();
        mount({oncursor});
        const chart = await firstDraw();
        const single = seriesOf(chart, 'marks').data.find((datum) => datum.mark?.day === '2026-11-01');

        emit(chart, {componentType: 'series', seriesId: 'marks', data: single});

        expect(oncursor).toHaveBeenCalledExactlyOnceWith('2026-11-01');
    });

    it('works without callbacks: nobody listening, nothing throws', async () => {
        mount();
        const chart = await firstDraw();

        expect(() => {
            clickTick(chart, 'c1');
            emitZr(chart, {target: undefined});
        }).not.toThrow();
    });
});

describe('TimelineLanesChart — groups of marks (tests 1 and 2)', () => {
    it('draws three marks 9 and 10 px apart as one group with its count, and a far one alone', async () => {
        mount();
        const chart = await firstDraw();

        const data = seriesOf(chart, 'marks').data;
        expect(data).toHaveLength(2);
        expect(data.find((datum) => datum.group)?.group).toHaveLength(3);
    });

    it('draws them apart when the zoom opens the axis wide enough', async () => {
        mount({open: {from: '2026-01-25', to: '2026-02-25'}});
        const chart = await firstDraw();

        const data = seriesOf(chart, 'marks').data;
        expect(data).toHaveLength(4);
        expect(data.some((datum) => datum.group)).toBe(false);
    });

    it('a click on a group narrows the zoom to it', async () => {
        mount();
        const chart = await firstDraw();
        const group = seriesOf(chart, 'marks').data.find((datum) => datum.group);

        emit(chart, {componentType: 'series', seriesId: 'marks', data: group});

        const zoom = chart.actions.find((action) => action.type === 'dataZoom');
        expect(zoom, 'no dataZoom action was dispatched').toBeDefined();
        expect(zoom!.startValue as number).toBeLessThan(dayMs('2026-02-01'));
        expect(zoom!.endValue as number).toBeGreaterThan(dayMs('2026-02-09'));
        expect((zoom!.endValue as number) - (zoom!.startValue as number)).toBeLessThan(200 * DAY);
    });
});

describe('TimelineLanesChart — the window follows the chosen tick (test 4)', () => {
    it('moves the window to hold a tick that lies outside it', async () => {
        const {host} = mount({open: {from: '2026-01-01', to: '2026-04-01'}, selected: ['c2']});
        await firstDraw();

        const [from, to] = host.getAttribute('data-zoom')!.split('/');
        expect(from <= '2026-09-01' && to >= '2026-09-01', `window ${from}/${to} does not hold 2026-09-01`).toBe(true);
    });

    it('moves it when the selection changes after the first draw', async () => {
        const {host, rerender} = mount({open: {from: '2026-01-01', to: '2026-04-01'}});
        await firstDraw();
        expect(host.getAttribute('data-zoom')!.split('/')[1] < '2026-09-01').toBe(true);

        await rerender({selected: ['c2']});
        await tick();

        await waitFor(() => {
            const [from, to] = host.getAttribute('data-zoom')!.split('/');
            expect(from <= '2026-09-01' && to >= '2026-09-01').toBe(true);
        }, WAIT);
    });
});

describe('TimelineLanesChart — the zoom buttons', () => {
    it('«all» shows the whole axis, «in» narrows, «out» widens', async () => {
        const {host} = mount({open: {from: '2026-03-01', to: '2026-06-01'}});
        await firstDraw();
        const span = () => {
            const [from, to] = host.getAttribute('data-zoom')!.split('/');
            return dayMs(to) - dayMs(from);
        };
        const opened = span();

        await fireEvent.click(screen.getByTestId(`${TEST_ID}-zoom-in`));
        expect(span()).toBeLessThan(opened);

        await fireEvent.click(screen.getByTestId(`${TEST_ID}-zoom-out`));
        await fireEvent.click(screen.getByTestId(`${TEST_ID}-zoom-out`));
        expect(span()).toBeGreaterThan(opened);

        await fireEvent.click(screen.getByTestId(`${TEST_ID}-zoom-all`));
        expect(host).toHaveAttribute('data-zoom', '2026-01-01/2027-01-01');
    });
});

describe('TimelineLanesChart — the vertical mark on «to» (PF-D40, PF-D41)', () => {
    /** The text of the mark standing on `day`. */
    const markLabel = (chart: FakeChart, day: string): string => {
        const line = seriesOf(chart, 'segs').markLine!.data.find((entry) => entry.xAxis === dayMs(day));
        return typeof line.label.formatter === 'function' ? line.label.formatter({}) : line.label.formatter;
    };

    it('says the word when «to» is today', async () => {
        mount({period: {from: '2026-06-15', to: '2026-12-15'}});
        const chart = await firstDraw();

        expect(markLabel(chart, '2026-12-15')).toBe('today (fixture)');
    });

    it('says the date when «to» is in the past', async () => {
        mount({period: {from: '2026-01-15', to: '2026-06-15'}, today: '2026-12-15'});
        const chart = await firstDraw();

        const text = markLabel(chart, '2026-06-15');
        expect(text).not.toBe('today (fixture)');
        expect(text).toMatch(/2026/);
    });

    it('draws the band of the period, and the cursor line when there is a cursor', async () => {
        mount({period: {from: '2026-06-15', to: '2026-12-15'}, cursor: '2026-02-10'});
        const chart = await firstDraw();

        const series = seriesOf(chart, 'segs');
        expect(series.markArea?.data).toHaveLength(1);
        expect(series.markLine!.data.some((entry) => entry.xAxis === dayMs('2026-02-10'))).toBe(true);
    });

    // PF-T2: the classification card's axis is the period itself, so a band over all of it says nothing: the mark stays
    it('draws no band with `periodBand` off, and keeps the mark on the last day of the period', async () => {
        mount({period: {from: '2026-06-15', to: '2026-12-15'}, periodBand: false});
        const chart = await firstDraw();

        const series = seriesOf(chart, 'segs');
        expect(series.markArea).toBeUndefined();
        expect(series.markLine!.data.some((entry) => entry.xAxis === dayMs('2026-12-15'))).toBe(true);
    });
});

describe('TimelineLanesChart — the theme (test 5)', () => {
    /** A reader whose answer depends on the theme of the page: a colour kept from the first draw would be the wrong one. */
    const themedReader = () => setRoleReader(() => (document.documentElement.classList.contains('dark') ? '#112233' : '#aabbcc'));
    const colours = (chart: FakeChart) => JSON.stringify(lastOption(chart).xAxis) + JSON.stringify(seriesOf(chart, 'segs').markLine);

    it('reads the colours again when the page changes theme', async () => {
        themedReader();
        mount();
        const chart = await firstDraw();
        const before = colours(chart);
        const draws = chart.setOptionCalls.length;

        document.documentElement.classList.add('dark');

        await waitFor(() => expect(chart.setOptionCalls.length).toBeGreaterThan(draws), WAIT);
        expect(colours(chart)).not.toBe(before);
        expect(colours(chart)).toContain('#112233');
    });

    it('reads them again when the Designer Lab changes the colours', async () => {
        let answer = '#aabbcc';
        setRoleReader(() => answer);
        mount();
        const chart = await firstDraw();
        const draws = chart.setOptionCalls.length;

        answer = '#445566';
        notifyChartColorsChange();

        await waitFor(() => expect(chart.setOptionCalls.length).toBeGreaterThan(draws), WAIT);
        expect(colours(chart)).toContain('#445566');
    });
});

describe('TimelineLanesChart — a phone (test 6)', () => {
    it('puts the lane name above its lane and keeps the plot inside the box at 375 px', async () => {
        tuning.width = 375;
        mount();
        const chart = await firstDraw();

        const option = lastOption(chart);
        expect(option.yAxis.axisLabel.inside).toBe(true);
        expect(option.grid.left).toBeLessThan(24);
        expect(option.grid.left + option.grid.right).toBeLessThan(375 / 4);
    });

    it('keeps the name at the left of a wide card', async () => {
        tuning.width = 1000;
        mount();
        const chart = await firstDraw();

        const option = lastOption(chart);
        expect(option.yAxis.axisLabel.inside).not.toBe(true);
        expect(option.grid.left).toBeGreaterThanOrEqual(80);
    });
});

describe('TimelineLanesChart — the tooltip', () => {
    it('escapes what the lanes carry', async () => {
        const hostile: TimelineLane[] = [{id: 'x', label: 'x', ticks: [{id: 'a', day: '2026-03-01', tone: 'collected', tip: {title: '<img src=x onerror=alert(1)>', rows: [['<b>k</b>', '<i>v</i>']], note: '<u>n</u>'}}]}];
        mount({lanes: hostile});
        const chart = await firstDraw();
        const datum = seriesOf(chart, 'ticks').data[0];

        const html = (lastOption(chart).tooltip.formatter as (p: unknown) => string)({data: datum});

        expect(html).not.toMatch(/<img|<b>|<i>|<u>/);
        expect(html).toContain('&lt;img');
    });
});
