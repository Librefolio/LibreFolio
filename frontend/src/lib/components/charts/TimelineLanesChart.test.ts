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
 * - the tooltip escapes what the lanes carry;
 * - with coupons (GR-7c) each state has its own capsule, told by its shape and its sign, wide or narrow as the zoom goes, lane
 *   by lane (GR-D23; `data-capsules`: `wide`, `narrow`, `mixed`); the maturity's pole stands behind them and its flag above, so the last coupon can be chosen; the
 *   stretch that is yours is a track, the period a background with its words, its last day a pill. What is drawn is read by
 *   asking `renderItem` as ECharts does (`$test/customSeries`);
 * - with the versions of a profile (GR-8) the day chosen has a column behind the rails and a pill with the caller's words
 *   (`cursorLabel`), and texts are measured with the canvas (`textWidth`): what a band writes depends on it. The drawing
 *   itself: `timelineLanes.versions.test.ts`; what no lot changes: `timelineLanes.unchanged.test.ts`.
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

    type Rect = {x: number; y: number; width: number; height: number};
    /** As ECharts': what of `rect` is inside `box`, nothing when they do not meet. */
    function clipRectByRect(rect: Rect, box: Rect): Rect | undefined {
        const [x, y] = [Math.max(rect.x, box.x), Math.max(rect.y, box.y)];
        const [width, height] = [Math.min(rect.x + rect.width, box.x + box.width) - x, Math.min(rect.y + rect.height, box.y + box.height) - y];
        return width >= 0 && height >= 0 ? {x, y, width, height} : undefined;
    }

    return {charts, tuning, echartsModule: {init: (dom: HTMLElement) => createFakeChart(dom), graphic: {clipRectByRect}}};
});

vi.mock('echarts', () => echartsModule);

import {tick} from 'svelte';
import type {ComponentProps} from 'svelte';

import {cleanup, fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import {boxOf, drawCustomSeries, plotOf, wordsOf, type DrawnDatum, type DrawnElement} from '$test/customSeries';
import {mixOklab} from '$lib/theme/chartShades';
import {contrastRatio} from '$lib/theme/contrast';
import {chartRoles, setRoleReader} from '$lib/theme/roleColors';
import {notifyChartColorsChange} from '$lib/theme/themeMode';
import {dayMs} from './timelineLanes';
import type {LaneTick, TickTone, TimelineLane} from './timelineLanes';
import {resolveTimelineColors} from './timelineLanesOption';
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
        rail: true,
        segments: [{from: '2026-01-01', to: '2027-01-01', kind: 'thin', who: 'source'}],
        marks: [
            {day: '2026-02-01', who: 'source', pickable: true},
            {day: '2026-02-05', who: 'hand', pickable: true},
            {day: '2026-02-09', who: 'source', pickable: true},
            {day: '2026-11-01', who: 'hand', pickable: true},
        ],
    },
];

/** A chart without coupons: a lane of bands and a rail. */
const PLAIN = LANES.filter((lane) => !lane.ticks);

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

describe('TimelineLanesChart — the vertical mark on «to», without coupons (PF-D40, PF-D41)', () => {
    /** The text of the mark standing on `day`. */
    const markLabel = (chart: FakeChart, day: string): string => {
        const line = seriesOf(chart, 'segs').markLine!.data.find((entry) => entry.xAxis === dayMs(day));
        return typeof line.label.formatter === 'function' ? line.label.formatter({}) : line.label.formatter;
    };

    it('says the word when «to» is today', async () => {
        mount({lanes: PLAIN, period: {from: '2026-06-15', to: '2026-12-15'}});
        const chart = await firstDraw();

        expect(markLabel(chart, '2026-12-15')).toBe('today (fixture)');
    });

    it('says the date when «to» is in the past', async () => {
        mount({lanes: PLAIN, period: {from: '2026-01-15', to: '2026-06-15'}, today: '2026-12-15'});
        const chart = await firstDraw();

        const text = markLabel(chart, '2026-06-15');
        expect(text).not.toBe('today (fixture)');
        expect(text).toMatch(/2026/);
    });

    it('draws the band of the period, and no line on the day chosen: the column of GR-8 took its place', async () => {
        mount({lanes: PLAIN, period: {from: '2026-06-15', to: '2026-12-15'}, cursor: '2026-02-10'});
        const chart = await firstDraw();

        const series = seriesOf(chart, 'segs');
        expect(series.markArea?.data).toHaveLength(1);
        expect(series.markLine!.data.map((entry) => entry.xAxis)).toEqual([dayMs('2026-12-15')]);
    });

    // PF-T2: the classification card's axis is the period itself, so a band over all of it says nothing: the mark stays
    it('draws no band with `periodBand` off, and keeps the mark on the last day of the period', async () => {
        mount({lanes: PLAIN, period: {from: '2026-06-15', to: '2026-12-15'}, periodBand: false});
        const chart = await firstDraw();

        const series = seriesOf(chart, 'segs');
        expect(series.markArea).toBeUndefined();
        expect(series.markLine!.data.some((entry) => entry.xAxis === dayMs('2026-12-15'))).toBe(true);
    });
});

describe('TimelineLanesChart — the day chosen and its words (GR-8)', () => {
    /** How wide the canvas writes a letter. `textWidth` keeps the first canvas it gets, so the one of this file reads this at each measure; the coupons below count on 6. */
    let letter = 6;
    beforeEach(() => {
        vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue({font: '', measureText: (text: string) => ({width: text.length * letter})} as never);
    });
    afterEach(() => {
        letter = 6;
        vi.restoreAllMocks();
    });

    const elementsOf = (chart: FakeChart, id: string) => drawn(chart, id).flatMap(({elements}) => elements);
    const pillWords = (chart: FakeChart) => wordsOf(elementsOf(chart, 'pill'));
    const middleX = (element: DrawnElement) => middleOf(element).x;

    it('hands the words of the day chosen to the drawing: a column on the rail, a pill as wide as the canvas writes them', async () => {
        letter = 10;
        mount({lanes: PLAIN, cursor: '2026-06-01', cursorLabel: 'words of the caller'});
        const chart = await firstDraw();

        const [column] = elementsOf(chart, 'cursor');
        expect(column, 'no column was drawn').toBeDefined();
        expect(middleX(column)).toBeCloseTo(pixelOf(chart, '2026-06-01'), 4);
        expect(pillWords(chart)).toEqual(['words of the caller']);
        const pill = elementsOf(chart, 'pill').find((element) => element.type === 'rect')!;
        expect(pill.shape.width).toBeCloseTo('words of the caller'.length * 10 + 16, 4);
    });

    it('draws no pill when the caller gives no words', async () => {
        const {rerender} = mount({lanes: PLAIN, cursor: '2026-06-01', cursorLabel: 'words of the caller'});
        const chart = await firstDraw();
        expect(pillWords(chart), 'precondition: with the words there is one').toHaveLength(1);

        await rerender({cursorLabel: undefined});
        await waitFor(() => expect(pillWords(chart)).toEqual([]), WAIT);
        expect(elementsOf(chart, 'cursor'), 'the column stays').toHaveLength(1);
    });

    it('draws again when the day or its words change', async () => {
        const {rerender} = mount({lanes: PLAIN, cursor: '2026-06-01', cursorLabel: 'first words'});
        const chart = await firstDraw();

        // Twice: a second drawing still on its way after the first one would take the first change by chance
        for (const words of ['other words', 'and others again']) {
            await rerender({cursorLabel: words});
            await waitFor(() => expect(pillWords(chart)).toEqual([words]), WAIT);
        }

        await rerender({cursor: '2026-08-01'});
        await waitFor(() => expect(middleX(elementsOf(chart, 'cursor')[0])).toBeCloseTo(pixelOf(chart, '2026-08-01'), 4), WAIT);
    });

    it.each([
        {name: 'narrow letters: the figure is written', px: 2, written: ['0.1234 %']},
        {name: 'wide letters: it is left out, not cut', px: 60, written: []},
    ])('measures the figure of a band with the canvas — $name', async ({px, written}) => {
        letter = px;
        mount({lanes: [{id: 'ter', label: 'TER (fixture)', segments: [{from: '2026-03-01', to: '2026-07-01', kind: 'text', who: 'source', text: '0.1234 %'}]}]});
        const chart = await firstDraw();
        expect(wordsOf(elementsOf(chart, 'segs'))).toEqual(written);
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

// ─── the coupons ─────────────────────────────────────────────────────────────────────────────────────────────────────

/** A coupon every sixty days of 2026: 128 px apart on a year, 21 px apart on six (`SIX_YEARS`). */
const DAYS = ['2026-02-01', '2026-04-02', '2026-06-01', '2026-07-31', '2026-09-29'];
const TONES = ['collected', 'past', 'notRecorded', 'expected', 'unknown'] as const satisfies readonly TickTone[];
const SIX_YEARS = {start: '2022-01-01', end: '2028-01-01'};

const tickOf = (day: string, tone: TickTone, extra: Partial<LaneTick> = {}): LaneTick => ({id: tone === 'pre' || tone === 'end' ? null : day, day, tone, tip: {title: `${tone} ${day}`}, ...extra});
const couponLane = (ticks: LaneTick[], extra: Partial<TimelineLane> = {}): TimelineLane => ({id: 'bond', label: 'Bond (fixture)', ticks, ...extra});
/** One lane with a coupon in every state. */
const EVERY_TONE = [couponLane(TONES.map((tone, index) => tickOf(DAYS[index], tone)))];

/** The height of a lane, from the height the component gives its element. */
function laneHeightOf(chart: FakeChart): number {
    const {grid, yAxis} = lastOption(chart);
    return (parseFloat(chart.getDom().style.height) - grid.top - grid.bottom) / yAxis.data.length;
}
const plotNow = (chart: FakeChart) => plotOf(lastOption(chart), chart.width, laneHeightOf(chart));
const drawn = (chart: FakeChart, id: string): DrawnDatum[] => drawCustomSeries(lastOption(chart), id, chart.width, laneHeightOf(chart));
/** Where a day falls on the chart, in pixels. */
function pixelOf(chart: FakeChart, day: string): number {
    const {xAxis, dataZoom} = lastOption(chart);
    const {x, width} = plotNow(chart);
    const percent = ((dayMs(day) - xAxis.min) / (xAxis.max - xAxis.min)) * 100;
    return x + ((percent - dataZoom[0].start) / (dataZoom[0].end - dataZoom[0].start)) * width;
}

/** Drawn to take the click and nothing else. */
const isClear = ({style, invisible}: DrawnElement) => invisible === true || style?.opacity === 0 || style?.fill === 'transparent' || /^rgba\(.*,\s*0\)$/.test(String(style?.fill));

/** The capsule of a tick: 18 px high, less when its edge is drawn inside it. */
function capsuleOf({elements, datum}: DrawnDatum): DrawnElement {
    const found = elements.filter((element) => element.type === 'rect' && !isClear(element) && element.shape.height >= 14 && element.shape.height <= 18);
    if (found.length !== 1) throw new Error(`${datum.tick?.tone}: ${found.length} capsules drawn, not one`);
    return found[0];
}
const hasCapsule = ({elements}: DrawnDatum) => elements.some((element) => element.type === 'rect' && !isClear(element) && element.shape.height >= 14 && element.shape.height <= 18);

type Sign = '!' | '?' | 'check' | 'dot' | 'none';
/** The sign on a capsule and the colour it is drawn in: a letter, the lines of a check, a small disc. */
function signOf({elements}: DrawnDatum): {sign: Sign; colour?: string} {
    const text = elements.find((element) => element.type === 'text');
    if (text) return {sign: text.style.text, colour: text.style.fill};
    const line = elements.find((element) => ['polyline', 'path', 'line'].includes(element.type));
    if (line) return {sign: 'check', colour: line.style.stroke};
    const disc = elements.find((element) => element.type === 'circle');
    return disc ? {sign: 'dot', colour: disc.style.fill} : {sign: 'none'};
}

/** The smallest radius of a rectangle's corners. */
const radiusOf = ({shape}: DrawnElement): number => Math.min(...[shape.r ?? 0].flat());

const isDashed = ({style}: DrawnElement) => Array.isArray(style?.lineDash) || style?.lineDash === 'dashed';
const toneOf = ({datum}: DrawnDatum) => datum.tick.tone as TickTone;
const byTone = (ticks: DrawnDatum[], tone: TickTone): DrawnDatum => {
    const found = ticks.filter((entry) => toneOf(entry) === tone);
    if (found.length !== 1) throw new Error(`${found.length} ticks «${tone}», not one`);
    return found[0];
};

/** The shapes of a series from the bottom one up: ECharts paints by `z2`, then in the order of the data. */
const painted = (data: DrawnDatum[]) => data.flatMap(({datum, elements}) => elements.map((element) => ({datum, element}))).sort((a, b) => (a.element.z2 ?? 0) - (b.element.z2 ?? 0));

/** What takes a click at a point, the topmost shape first: the series and the datum ECharts would hand over. */
function clickAt(chart: FakeChart, x: number, y: number): void {
    const layers = (lastOption(chart).series as any[]).filter((series) => typeof series.renderItem === 'function' && !series.silent).sort((a, b) => (a.z ?? 2) - (b.z ?? 2));
    let hit: {seriesId: string; data: unknown} | null = null;
    for (const series of layers) {
        for (const {datum, element} of painted(drawn(chart, series.id))) {
            const box = element.silent ? null : boxOf(element);
            if (box && x >= box.left && x <= box.right && y >= box.top && y <= box.bottom) hit = {seriesId: series.id, data: datum};
        }
    }
    if (hit) emit(chart, {componentType: 'series', ...(hit as object)});
}

/** The middle of a shape. */
function middleOf(element: DrawnElement): {x: number; y: number} {
    const box = boxOf(element)!;
    return {x: (box.left + box.right) / 2, y: (box.top + box.bottom) / 2};
}

const tipOf = (chart: FakeChart, seriesId: string, datum: unknown): string => lastOption(chart).tooltip.formatter({componentType: 'series', seriesId, data: datum});

/** jsdom has no 2D context: this one measures a text at 6 px a character. */
function measureTexts(): void {
    vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue({font: '', measureText: (text: string) => ({width: text.length * 6})} as never);
}

describe('TimelineLanesChart — a coupon in each state', () => {
    afterEach(() => vi.restoreAllMocks());

    it.each([
        {tone: 'collected', sign: 'check', dashed: false},
        {tone: 'past', sign: 'none', dashed: false},
        {tone: 'notRecorded', sign: '!', dashed: false},
        {tone: 'expected', sign: 'dot', dashed: false},
        {tone: 'unknown', sign: '?', dashed: true},
    ] as const)('$tone: a capsule 20 px wide, its sign «$sign», its edge dashed: $dashed', async ({tone, sign, dashed}) => {
        mount({lanes: EVERY_TONE});
        const chart = await firstDraw();
        const tick = byTone(drawn(chart, 'ticks'), tone);
        const capsule = capsuleOf(tick);

        // Up to 2 px less: an edge drawn inside the capsule
        expect(20 - capsule.shape.width).toBeGreaterThanOrEqual(0);
        expect(20 - capsule.shape.width).toBeLessThanOrEqual(2);
        expect(radiusOf(capsule), 'round at both ends').toBeGreaterThanOrEqual(capsule.shape.height / 2);
        expect(middleOf(capsule).x).toBeCloseTo(pixelOf(chart, tick.datum.tick.day), 4);
        expect(signOf(tick).sign).toBe(sign);
        expect(isDashed(capsule)).toBe(dashed);
    });

    it('no two states look the same without their colours', async () => {
        mount({lanes: EVERY_TONE});
        const chart = await firstDraw();
        const looks = drawn(chart, 'ticks').map((tick) => `${signOf(tick).sign}, ${isDashed(capsuleOf(tick)) ? 'dashed' : 'whole'}`);
        expect(new Set(looks).size, looks.join(' | ')).toBe(TONES.length);
    });

    it('is full for what happened, tinted or empty with the coupon’s edge for what is to come', async () => {
        mount({lanes: EVERY_TONE});
        const chart = await firstDraw();
        const colors = resolveTimelineColors(false);
        const card = chartRoles(false).color('--lf-surface-card');
        const ticks = drawn(chart, 'ticks');
        const styleOf = (tone: TickTone) => capsuleOf(byTone(ticks, tone)).style;

        expect(styleOf('collected').fill).toBe(colors.coupon);
        expect(styleOf('past').fill).toBe(colors.pastTick);
        expect(styleOf('notRecorded').fill).toBe(colors.notRecorded);
        expect(styleOf('unknown')).toMatchObject({fill: card, stroke: colors.coupon});
        expect(styleOf('expected').stroke).toBe(colors.coupon);
        expect([card, colors.coupon], 'a tint of the coupon’s colour').not.toContain(styleOf('expected').fill);
    });

    it.each([{theme: 'light'}, {theme: 'dark'}])('its sign can be read on it, $theme theme', async ({theme}) => {
        document.documentElement.classList.toggle('dark', theme === 'dark');
        mount({lanes: EVERY_TONE});
        const chart = await firstDraw();
        const ticks = drawn(chart, 'ticks');
        for (const tone of ['collected', 'notRecorded', 'unknown', 'expected'] as const) {
            const tick = byTone(ticks, tone);
            expect(signOf(tick).colour, `${tone}: its sign`).toBeDefined();
            // The disc of an expected coupon is a shape, not a letter: 3:1
            expect(contrastRatio(signOf(tick).colour!, capsuleOf(tick).style.fill), tone).toBeGreaterThanOrEqual(tone === 'expected' ? 3 : 4.5);
        }
    });

    it('is narrow when they are close: the same fills and edges, no sign', async () => {
        mount({lanes: EVERY_TONE});
        const wide = drawn(await firstDraw(), 'ticks').map((tick) => capsuleOf(tick));
        cleanup();
        charts.length = 0;
        mount({lanes: EVERY_TONE, ...SIX_YEARS});
        const chart = await firstDraw();

        const ticks = drawn(chart, 'ticks');
        expect(ticks.map((tick) => signOf(tick).sign)).toEqual(TONES.map(() => 'none'));
        ticks
            .map((tick) => capsuleOf(tick))
            .forEach((capsule, index) => {
                const tone = TONES[index];
                expect(6 - capsule.shape.width, tone).toBeGreaterThanOrEqual(0);
                expect(6 - capsule.shape.width, tone).toBeLessThanOrEqual(2);
                expect(Math.max(...[capsule.shape.r ?? 0].flat()), tone).toBeLessThanOrEqual(3);
                expect([capsule.style.fill, capsule.style.stroke, isDashed(capsule)], tone).toEqual([wide[index].style.fill, wide[index].style.stroke, isDashed(wide[index])]);
            });
    });
});

describe('TimelineLanesChart — a day the bond was not yours', () => {
    const lanes = [couponLane([tickOf(DAYS[0], 'pre'), tickOf(DAYS[2], 'collected')])];

    it('is a dot 3 px in radius, no capsule', async () => {
        mount({lanes});
        const chart = await firstDraw();
        const pre = byTone(drawn(chart, 'ticks'), 'pre');
        const dots = pre.elements.filter((element) => element.type === 'circle' && !isClear(element));
        expect(dots).toHaveLength(1);
        expect(dots[0].shape).toMatchObject({cx: expect.closeTo(pixelOf(chart, DAYS[0]), 4), r: 3});
        expect(dots[0].style.fill).toBe(resolveTimelineColors(false).pastTick);
        expect(hasCapsule(pre)).toBe(false);
    });

    it('cannot be chosen, and keeps its tooltip', async () => {
        const onpick = vi.fn();
        mount({lanes, onpick});
        const chart = await firstDraw();
        const pre = byTone(drawn(chart, 'ticks'), 'pre');
        const dot = pre.elements.find((element) => element.type === 'circle');
        expect(dot, 'its dot').toBeDefined();
        const {x, y} = middleOf(dot!);

        clickAt(chart, x, y);
        expect(onpick).not.toHaveBeenCalled();
        expect(tipOf(chart, 'ticks', pre.datum)).toContain(`pre ${DAYS[0]}`);

        const coupon = middleOf(capsuleOf(byTone(drawn(chart, 'ticks'), 'collected')));
        clickAt(chart, coupon.x, coupon.y);
        expect(onpick, 'a coupon beside it can').toHaveBeenCalledExactlyOnceWith(DAYS[2]);
    });
});

describe('TimelineLanesChart — the maturity', () => {
    const LAST = DAYS[3];
    const coupons = [tickOf(DAYS[1], 'collected'), tickOf(LAST, 'expected')];
    const end = tickOf(LAST, 'end');

    describe.each([
        {order: 'after the coupons', ticks: [...coupons, end]},
        {order: 'before them', ticks: [end, ...coupons]},
    ])('given $order', ({ticks}) => {
        // Two lanes: the pole of the second stands behind the capsules of the first too
        const lanes = [couponLane(ticks), couponLane([tickOf(DAYS[0], 'collected'), tickOf(DAYS[2], 'end')], {id: 'other', label: 'Other (fixture)'})];

        it('is a pole drawn before every capsule, taller than one', async () => {
            mount({lanes});
            const chart = await firstDraw();
            const all = drawn(chart, 'ticks');
            expect(all.filter((tick) => toneOf(tick) === 'end')).toHaveLength(2);
            const tones = painted(all)
                .filter(({element}) => !isClear(element))
                .map(({datum}) => datum.tick.tone);
            expect(tones.lastIndexOf('end'), tones.join(', ')).toBeLessThan(tones.findIndex((tone) => tone !== 'end'));

            const colour = resolveTimelineColors(false).endTick;
            for (const pole of all.filter((tick) => toneOf(tick) === 'end')) {
                const boxes = pole.elements.filter(({style}) => style?.fill === colour || style?.stroke === colour).map((element) => boxOf(element)!);
                expect(boxes.length, 'the pole').toBeGreaterThan(0);
                expect(Math.max(...boxes.map((box) => box.bottom - box.top))).toBeGreaterThan(18);
                expect(hasCapsule(pole)).toBe(false);
            }
        });

        it('has its flag above the capsules, which says when and cannot be chosen', async () => {
            const onpick = vi.fn();
            mount({lanes, onpick});
            const chart = await firstDraw();
            const series = lastOption(chart).series as {id: string; z?: number}[];
            const [ticksAt, flagsAt] = ['ticks', 'flags'].map((id) => series.findIndex((entry) => entry.id === id));
            expect(flagsAt, 'the flags are a series of their own').toBeGreaterThanOrEqual(0);
            // ECharts draws by `z` (2 when it is not said), then in the order of the series
            const above = (series[flagsAt].z ?? 2) - (series[ticksAt].z ?? 2);
            expect(above > 0 || (above === 0 && flagsAt > ticksAt), 'above the capsules').toBe(true);

            const flags = drawn(chart, 'flags');
            expect(flags).toHaveLength(2);
            const flag = flags.find(({datum}) => tipOf(chart, 'flags', datum).includes(`end ${LAST}`));
            expect(flag, 'a flag with the tooltip of the maturity').toBeDefined();
            expect(flag!.elements.some(({style}) => style?.fill === resolveTimelineColors(false).endTick)).toBe(true);

            emit(chart, {componentType: 'series', seriesId: 'flags', data: flag!.datum});
            expect(onpick).not.toHaveBeenCalled();
        });

        it('leaves the coupon of the same day to be chosen', async () => {
            const onpick = vi.fn();
            mount({lanes, onpick});
            const chart = await firstDraw();
            const last = drawn(chart, 'ticks').find(({datum}) => datum.tick.id === LAST)!;
            const {x, y} = middleOf(capsuleOf(last));

            clickAt(chart, x, y);

            expect(onpick).toHaveBeenCalledExactlyOnceWith(LAST);
            expect(tipOf(chart, 'ticks', last.datum)).toContain(`expected ${LAST}`);
        });
    });
});

describe('TimelineLanesChart — where a coupon takes the click', () => {
    /** What of a tick can be clicked: the widest of its shapes. */
    function targetOf(tick: DrawnDatum) {
        const boxes = tick.elements.filter((element) => !element.silent && element.type === 'rect').map((element) => boxOf(element)!);
        return boxes.reduce((widest, box) => (box.right - box.left > widest.right - widest.left ? box : widest));
    }

    it('takes it 24 px wide and 32 high when it has the room, around the capsule', async () => {
        mount({lanes: EVERY_TONE});
        const chart = await firstDraw();
        for (const tick of drawn(chart, 'ticks')) {
            const {left, right, top, bottom} = targetOf(tick);
            expect(right - left, toneOf(tick)).toBeCloseTo(24, 6);
            expect(bottom - top, toneOf(tick)).toBeCloseTo(32, 6);
            expect((left + right) / 2, toneOf(tick)).toBeCloseTo(pixelOf(chart, tick.datum.tick.day), 4);
        }
    });

    it('never reaches its neighbour’s, and is still high enough for a finger', async () => {
        mount({lanes: [couponLane(Array.from({length: 12}, (_, month) => tickOf(`2026-${String(month + 1).padStart(2, '0')}-15`, 'expected')))], ...SIX_YEARS});
        const chart = await firstDraw();
        const targets = drawn(chart, 'ticks').map(targetOf);
        expect(pixelOf(chart, '2026-02-15') - pixelOf(chart, '2026-01-15'), 'precondition: closer than 24 px').toBeLessThan(24);
        targets.forEach((target, index) => {
            expect(target.bottom - target.top).toBeGreaterThanOrEqual(24);
            if (index > 0) expect(target.left, `coupon ${index}`).toBeGreaterThanOrEqual(targets[index - 1].right - 1e-6);
        });
    });

    it.each([
        {size: 'wide', axis: {}},
        {size: 'narrow', axis: SIX_YEARS},
    ])('the band behind a chosen one contains it, $size', async ({size, axis}) => {
        const {host} = mount({lanes: EVERY_TONE, selected: [DAYS[1]], ...axis});
        const chart = await firstDraw();
        expect(host).toHaveAttribute('data-capsules', size);
        const {selectedFill, selectedStroke} = resolveTimelineColors(false);
        const isBand = ({type, style}: DrawnElement) => type === 'rect' && style.fill === selectedFill;
        const ticks = drawn(chart, 'ticks');
        expect(
            ticks.filter(({elements}) => elements.some(isBand)).map(({datum}) => datum.tick.id),
            'one band, behind the chosen one',
        ).toEqual([DAYS[1]]);

        const chosen = ticks.find(({datum}) => datum.tick.id === DAYS[1])!;
        const band = chosen.elements.find(isBand)!;
        const [outer, inner] = [boxOf(band)!, boxOf(capsuleOf(chosen))!];
        expect(band.style.stroke).toBe(selectedStroke);
        expect(chosen.elements.indexOf(band)).toBeLessThan(chosen.elements.indexOf(capsuleOf(chosen)));
        expect(outer.bottom - outer.top).toBeCloseTo(32, 6);
        expect(outer.right - outer.left).toBeGreaterThanOrEqual((size === 'wide' ? 20 : 6) + 8);
        expect(outer.left).toBeLessThan(inner.left);
        expect(outer.right).toBeGreaterThan(inner.right);
        expect(outer.top).toBeLessThan(inner.top);
        expect(outer.bottom).toBeGreaterThan(inner.bottom);
    });
});

describe('TimelineLanesChart — the track', () => {
    const lanes = [
        couponLane([tickOf(DAYS[2], 'collected')], {
            segments: [
                {from: '2026-01-10', to: '2026-12-20', kind: 'life'},
                {from: '2026-03-01', to: '2026-10-01', kind: 'held'},
            ],
        }),
    ];

    /** Whether the corners of a rectangle on that side show: not when they are square, nor when they fall outside the plot, which cuts them. */
    function isRoundAt(chart: FakeChart, rect: DrawnElement, side: 'left' | 'right'): boolean {
        const radii = Array.isArray(rect.shape.r) ? rect.shape.r : [rect.shape.r, rect.shape.r, rect.shape.r, rect.shape.r];
        const radius = side === 'left' ? Math.max(radii[0], radii[3]) : Math.max(radii[1], radii[2]);
        const plot = plotNow(chart);
        const box = boxOf(rect)!;
        const outside = side === 'left' ? plot.x - box.left : box.right - (plot.x + plot.width);
        return radius > outside + 1e-6;
    }
    const segmentOf = (chart: FakeChart, kind: 'held' | 'life'): DrawnElement[] =>
        drawn(chart, 'segs')
            .filter(({datum}) => datum.seg.kind === kind)
            .flatMap(({elements}) => elements);
    const trackOf = (chart: FakeChart): DrawnElement => {
        const found = segmentOf(chart, 'held').filter((element) => element.type === 'rect');
        expect(found, 'one track').toHaveLength(1);
        return found[0];
    };

    it('is 14 px high with an edge of its own, round where the holding starts and ends', async () => {
        mount({lanes});
        const chart = await firstDraw();
        const {track, trackLine} = resolveTimelineColors(false);
        const drawnTrack = trackOf(chart);
        expect(drawnTrack.shape.height).toBe(14);
        expect(drawnTrack.style).toMatchObject({fill: track, stroke: trackLine, lineWidth: 1.6});
        expect(isDashed(drawnTrack)).toBe(false);
        const box = boxOf(drawnTrack)!;
        expect(box.left).toBeCloseTo(pixelOf(chart, '2026-03-01'), 4);
        expect(box.right).toBeCloseTo(pixelOf(chart, '2026-10-01'), 4);
        expect(middleOf(drawnTrack).y, 'the capsules stand on it').toBeCloseTo(middleOf(capsuleOf(drawn(chart, 'ticks')[0])).y, 6);
        expect([isRoundAt(chart, drawnTrack, 'left'), isRoundAt(chart, drawnTrack, 'right')]).toEqual([true, true]);
    });

    it('is a thin dashed line for the rest of the bond’s life', async () => {
        mount({lanes});
        const chart = await firstDraw();
        const life = segmentOf(chart, 'life');
        expect(life).toHaveLength(1);
        expect(['line', 'polyline']).toContain(life[0].type);
        expect(life[0].style).toMatchObject({stroke: resolveTimelineColors(false).trackOuter, lineWidth: 1.6});
        expect(isDashed(life[0])).toBe(true);
        const box = boxOf(life[0])!;
        expect(box.left).toBeCloseTo(pixelOf(chart, '2026-01-10'), 4);
        expect(box.right).toBeCloseTo(pixelOf(chart, '2026-12-20'), 4);
    });

    it.each([
        {cut: 'on the left', open: {from: '2026-05-01', to: '2026-12-01'}, round: [false, true]},
        {cut: 'on both sides', open: {from: '2026-05-01', to: '2026-08-01'}, round: [false, false]},
    ])('longer than the window, it is cut $cut by the edge, not rounded there', async ({open, round}) => {
        mount({lanes, open});
        const chart = await firstDraw();
        const rect = trackOf(chart);
        const plot = plotNow(chart);
        const box = boxOf(rect)!;
        const beyond = box.left < plot.x - 1e-6 || box.right > plot.x + plot.width + 1e-6;
        const {clip} = (lastOption(chart).series as {id: string; clip?: boolean}[]).find((series) => series.id === 'segs')!;
        expect(!beyond || clip === true, 'what goes past the plot is cut by it').toBe(true);
        expect(box.left, 'it reaches the edge').toBeLessThanOrEqual(plot.x + 1e-6);
        if (!round[1]) expect(box.right).toBeGreaterThanOrEqual(plot.x + plot.width - 1e-6);
        expect([isRoundAt(chart, rect, 'left'), isRoundAt(chart, rect, 'right')]).toEqual(round);
    });
});

describe('TimelineLanesChart — the period of a chart with coupons', () => {
    const PERIOD = {from: '2026-02-01', to: '2026-12-15'};
    const WORDS = 'chosen period (fixture)';
    beforeEach(measureTexts);
    afterEach(() => vi.restoreAllMocks());

    /** The background of the period: a mark area of a series, or a rectangle a series draws. */
    function groundOf(chart: FakeChart) {
        const {period} = resolveTimelineColors(false);
        expect(period, 'the period has a colour').toBeTruthy();
        for (const series of lastOption(chart).series as any[]) {
            const {itemStyle, data} = series.markArea ?? {};
            if (itemStyle?.color === period) {
                const [from, to] = data[0].map((edge: {xAxis: number}) => pixelOf(chart, new Date(edge.xAxis).toISOString().slice(0, 10)));
                return {left: from, right: to, stroke: itemStyle.borderColor, dashed: itemStyle.borderType === 'dashed' || Array.isArray(itemStyle.borderType)};
            }
            if (typeof series.renderItem !== 'function') continue;
            const rect = drawn(chart, series.id).flatMap(({elements}) => elements.filter(({type, style}) => type === 'rect' && style?.fill === period))[0];
            if (rect) return {...boxOf(rect)!, stroke: rect.style.stroke, dashed: isDashed(rect)};
        }
        throw new Error('no background in the period’s colour');
    }

    /** The pill on the last day: a label with a background on a mark line, or a text with its background or over a rectangle. */
    function pillOf(chart: FakeChart, day: string): {text: string; fill: string | undefined; colour: string} {
        for (const series of lastOption(chart).series as any[]) {
            const line = (series.markLine?.data ?? []).find((entry: any) => entry.xAxis === dayMs(day) && entry.label?.show !== false);
            if (line?.label?.backgroundColor) return {text: typeof line.label.formatter === 'function' ? line.label.formatter({}) : line.label.formatter, fill: line.label.backgroundColor, colour: line.label.color};
        }
        const elements = drawn(chart, 'period').flatMap((entry) => entry.elements);
        const x = pixelOf(chart, day);
        const isOn = (element: DrawnElement) => Math.abs((element.style?.x ?? element.x) - x) < 1;
        const text = elements.find((element) => element.type === 'text' && isOn(element));
        if (!text) throw new Error(`no pill on ${day}`);
        const under = elements.find((element) => element.type === 'rect' && boxOf(element)!.left < x && boxOf(element)!.right > x && element.style?.fill !== resolveTimelineColors(false).period);
        return {text: text.style.text, fill: text.style.backgroundColor ?? under?.style.fill, colour: text.style.fill};
    }

    it('is a background with a dashed edge, over its days', async () => {
        mount({lanes: EVERY_TONE, period: PERIOD, periodLabel: WORDS});
        const chart = await firstDraw();
        const ground = groundOf(chart);
        expect(ground.stroke).toBe(resolveTimelineColors(false).periodLine);
        expect(ground.dashed).toBe(true);
        expect(ground.left).toBeCloseTo(pixelOf(chart, PERIOD.from), 4);
        expect(ground.right).toBeCloseTo(pixelOf(chart, PERIOD.to), 4);
    });

    it('is named under the plot, from its first day, by words that take no click', async () => {
        mount({lanes: EVERY_TONE, period: PERIOD, periodLabel: WORDS});
        const chart = await firstDraw();
        const text = drawn(chart, 'period')
            .flatMap(({elements}) => elements)
            .find((element) => element.type === 'text' && element.style.text === WORDS);
        expect(text, 'the words are drawn by the series «period»').toBeDefined();
        const series = (lastOption(chart).series as {id: string; silent?: boolean}[]).find(({id}) => id === 'period')!;
        expect(series.silent === true || text!.silent === true).toBe(true);
        expect(text!.style.x ?? text!.x).toBeCloseTo(pixelOf(chart, PERIOD.from) + 2, 4);
        const plot = plotNow(chart);
        expect(text!.style.y ?? text!.y).toBeGreaterThanOrEqual(plot.y + plot.height);
    });

    it('has no words when they would touch the pill, nor when it is given none', async () => {
        const words = (chart: FakeChart) => drawn(chart, 'period').flatMap(({elements}) => wordsOf(elements));
        mount({lanes: EVERY_TONE, period: PERIOD, periodLabel: WORDS});
        expect(words(await firstDraw()), 'precondition: a long period has them').toContain(WORDS);
        cleanup();
        charts.length = 0;
        mount({lanes: EVERY_TONE, period: {from: '2026-12-01', to: PERIOD.to}, periodLabel: WORDS});
        expect(words(await firstDraw())).not.toContain(WORDS);
        cleanup();
        charts.length = 0;
        mount({lanes: EVERY_TONE, period: PERIOD});
        const nameless = words(await firstDraw());
        expect(nameless.filter((word) => word !== 'today (fixture)')).toEqual([]);
    });

    it.each([{theme: 'light'}, {theme: 'dark'}])('has a full pill on its last day: the word when it is today, $theme theme', async ({theme}) => {
        document.documentElement.classList.toggle('dark', theme === 'dark');
        mount({lanes: EVERY_TONE, period: PERIOD});
        const pill = pillOf(await firstDraw(), PERIOD.to);
        expect(pill.text).toBe('today (fixture)');
        expect(pill.colour).toBe(resolveTimelineColors(theme === 'dark').todayPillText);
        expect(pill.fill, 'the pill is full').toBeTruthy();
        expect(contrastRatio(pill.colour, pill.fill!)).toBeGreaterThanOrEqual(4.5);
    });

    it('and the date, never the word, when it is another day', async () => {
        mount({lanes: EVERY_TONE, period: {from: PERIOD.from, to: '2026-06-15'}});
        const pill = pillOf(await firstDraw(), '2026-06-15');
        expect(pill.text).not.toBe('today (fixture)');
        expect(pill.text).toMatch(/2026/);
    });
});

describe('TimelineLanesChart — wide or narrow, as the zoom goes', () => {
    /** A coupon a month, for six years: 11 px apart on the whole axis. */
    const monthly = [couponLane(Array.from({length: 72}, (_, month) => tickOf(new Date(Date.UTC(2022, month, 15)).toISOString().slice(0, 10), 'collected')))];

    it('says it on its root: wide, narrow on the whole axis, wide again when zoomed in', async () => {
        const {host} = mount({lanes: monthly, ...SIX_YEARS, open: {from: '2026-01-01', to: '2026-07-01'}});
        const chart = await firstDraw();
        const widths = () =>
            new Set(
                drawn(chart, 'ticks')
                    .filter(hasCapsule)
                    .map((tick) => Math.ceil(capsuleOf(tick).shape.width / 10) * 10),
            );
        expect(host).toHaveAttribute('data-capsules', 'wide');
        expect(widths(), 'and draws them so').toEqual(new Set([20]));

        await fireEvent.click(screen.getByTestId(`${TEST_ID}-zoom-all`));
        await waitFor(() => expect(host).toHaveAttribute('data-capsules', 'narrow'), WAIT);
        await waitFor(() => expect(widths()).toEqual(new Set([10])), WAIT);

        for (let press = 0; press < 3; press += 1) await fireEvent.click(screen.getByTestId(`${TEST_ID}-zoom-in`));
        await waitFor(() => expect(host).toHaveAttribute('data-capsules', 'wide'), WAIT);
        await waitFor(() => expect(widths()).toEqual(new Set([20])), WAIT);
    });

    it('says nothing on a chart without coupons', async () => {
        const {host} = mount({lanes: EVERY_TONE});
        await firstDraw();
        expect(host, 'precondition: a chart with coupons does').toHaveAttribute('data-capsules', 'wide');
        cleanup();
        charts.length = 0;
        const plain = mount({lanes: PLAIN});
        await firstDraw();
        expect(plain.host).not.toHaveAttribute('data-capsules');
    });
});

describe('TimelineLanesChart — wide or narrow, lane by lane (GR-D23)', () => {
    /** On this axis a month is about 21 px, half a year about 128. */
    const THREE_YEARS = {start: '2025-01-01', end: '2028-01-01'};
    const monthDay = (month: number) => new Date(Date.UTC(2025, month, 15)).toISOString().slice(0, 10);
    /** A coupon a month for three years, in every state in turn; the ids are the lane's own. */
    const monthly = couponLane(
        Array.from({length: 36}, (_, month) => tickOf(monthDay(month), TONES[month % TONES.length], {id: `monthly-${month}`})),
        {id: 'monthly', label: 'Monthly (fixture)'},
    );
    /** One every half a year, on the days of the monthly one, in every state. */
    const halfYearly = couponLane(
        TONES.map((tone, index) => tickOf(monthDay(index * 6), tone, {id: `half-${index}`})),
        {id: 'half', label: 'Half-yearly (fixture)'},
    );
    /** Lanes that hold no capsule: the bands of a plan, and a bond with only days not yours and its maturity. */
    const plan: TimelineLane = {id: 'plan', label: 'Plan (fixture)', segments: [{from: '2025-01-01', to: '2028-01-01', kind: 'text', text: 'rate'}]};
    const notYours = couponLane([tickOf('2025-03-15', 'pre'), tickOf('2025-09-15', 'pre'), tickOf('2027-12-15', 'end')], {id: 'gone', label: 'Not yours (fixture)'});

    const drawnOf = (chart: FakeChart, prefix: string) => drawn(chart, 'ticks').filter(({datum}) => datum.tick.id?.startsWith(prefix));
    /** Every width there is, to the 10 px above: an edge drawn inside a capsule takes up to 2 px. */
    const widthsOf = (ticks: DrawnDatum[]) => [...new Set(ticks.map((tick) => Math.ceil(capsuleOf(tick).shape.width / 10) * 10))];

    it('a crowded lane is narrow without its signs, a half-yearly one beside it keeps them', async () => {
        const {host} = mount({lanes: [monthly, halfYearly], ...THREE_YEARS});
        const chart = await firstDraw();
        expect(pixelOf(chart, monthDay(2)) - pixelOf(chart, monthDay(1)), 'precondition: a month is under 22 px').toBeLessThan(22);
        expect(pixelOf(chart, monthDay(6)) - pixelOf(chart, monthDay(0)), 'precondition: half a year is well over').toBeGreaterThan(44);

        const [crowded, sparse] = [drawnOf(chart, 'monthly-'), drawnOf(chart, 'half-')];
        expect(crowded).toHaveLength(36);
        expect(new Set(crowded.map((tick) => signOf(tick).sign))).toEqual(new Set(['none']));
        expect(widthsOf(crowded)).toEqual([10]);

        expect(sparse.map((tick) => [toneOf(tick), signOf(tick).sign])).toEqual([
            ['collected', 'check'],
            ['past', 'none'],
            ['notRecorded', '!'],
            ['expected', 'dot'],
            ['unknown', '?'],
        ]);
        expect(widthsOf(sparse)).toEqual([20]);
        expect(host).toHaveAttribute('data-capsules', 'mixed');
    });

    it.each([
        {look: 'wide', of: 'every lane wide', lanes: [halfYearly, {...halfYearly, id: 'other'}]},
        {look: 'narrow', of: 'every lane narrow', lanes: [monthly, {...monthly, id: 'other'}]},
        {look: 'mixed', of: 'one of each, the wide one first', lanes: [halfYearly, monthly]},
    ])('says «$look» with $of', async ({look, lanes}) => {
        const {host} = mount({lanes, ...THREE_YEARS});
        await firstDraw();
        expect(host).toHaveAttribute('data-capsules', look);
    });

    it.each([
        {beside: 'the bands of a plan', other: plan},
        {beside: 'a bond with only days not yours and its maturity', other: notYours},
    ])('does not count a lane without capsules: $beside', async ({other}) => {
        const {host} = mount({lanes: [other, monthly], ...THREE_YEARS});
        await firstDraw();
        expect(host).toHaveAttribute('data-capsules', 'narrow');
        cleanup();
        charts.length = 0;
        const sparse = mount({lanes: [other, halfYearly], ...THREE_YEARS});
        await firstDraw();
        expect(sparse.host).toHaveAttribute('data-capsules', 'wide');
    });

    it('goes from mixed to wide when the zoom gives every lane its room', async () => {
        const {host} = mount({lanes: [monthly, halfYearly], ...THREE_YEARS});
        await firstDraw();
        expect(host).toHaveAttribute('data-capsules', 'mixed');
        await fireEvent.click(screen.getByTestId(`${TEST_ID}-zoom-in`));
        await waitFor(() => expect(host).toHaveAttribute('data-capsules', 'wide'), WAIT);
    });
});

describe('GR-D31 — an expected coupon is tinted 28 %', () => {
    it.each([{theme: 'light'}, {theme: 'dark'}])('in its capsule too, $theme theme', async ({theme}) => {
        const dark = theme === 'dark';
        document.documentElement.classList.toggle('dark', dark);
        mount({lanes: EVERY_TONE});
        const roles = chartRoles(dark);
        expect(capsuleOf(byTone(drawn(await firstDraw(), 'ticks'), 'expected')).style.fill).toBe(mixOklab(roles.color('--lf-surface-card'), roles.color('--lf-cat-stock'), 0.28));
    });
});
