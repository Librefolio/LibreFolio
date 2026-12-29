// @vitest-environment jsdom
/**
 * GeographyMap — what the choropleth does with the world file and with what a caller points at or presses (Vitest + jsdom).
 * ECharts is a recorder (jsdom has no canvas): it keeps every `setOption`, every `dispatchAction` and the handlers, so a
 * test presses a country as ECharts reports it (a `click` with the GeoJSON feature name). The world is synthetic, served by a
 * stand-in `fetch`. The pure helpers are pinned in `geographyMapHelpers.test.ts`, the loader on its own in `worldMap.test.ts`.
 *
 * The loader keeps its state in its module for a whole visit, so each test gets a fresh copy of it (`holder`).
 *
 * Props are changed one by one (`liveProps`), as the page changes them. The harness's `rerender` replaces them all at once,
 * which redraws the map whatever changed: it could not show that pointing alone does not.
 *
 * @module components/charts/GeographyMap.test
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

const {charts, echartsModule, registerMap} = vi.hoisted(() => {
    interface Entry {
        kind: 'setOption' | 'dispatch';
        payload: Record<string, unknown>;
    }
    interface FakeChart {
        log: Entry[];
        handlers: Map<string, Array<(params: unknown) => void>>;
    }
    const charts: FakeChart[] = [];
    const registerMap = vi.fn();
    function init(dom: unknown) {
        let disposed = false;
        const chart = {
            log: [] as Entry[],
            handlers: new Map<string, Array<(params: unknown) => void>>(),
            setOption: (option: Record<string, unknown>) => void chart.log.push({kind: 'setOption', payload: option}),
            dispatchAction: (action: Record<string, unknown>) => void chart.log.push({kind: 'dispatch', payload: action}),
            getOption: () => ({series: [{zoom: 1}]}),
            getDom: () => dom,
            on: (event: string, handler: (params: unknown) => void) => void chart.handlers.set(event, [...(chart.handlers.get(event) ?? []), handler]),
            off: () => {},
            resize: () => {},
            isDisposed: () => disposed,
            dispose: () => void (disposed = true),
        };
        charts.push(chart);
        return chart;
    }
    return {charts, echartsModule: {init, registerMap}, registerMap};
});
vi.mock('echarts', () => echartsModule);

const holder = vi.hoisted(() => ({world: null as unknown}));
vi.mock('$lib/components/charts/worldMap', () => {
    const world = () => holder.world as typeof import('./worldMap');
    return {
        WORLD_MAP_NAME: 'world',
        get WorldMapHttpError() {
            return world().WorldMapHttpError;
        },
        loadWorldMap: () => world().loadWorldMap(),
        registeredWorldMap: () => world().registeredWorldMap(),
    };
});

vi.mock('$lib/stores/reference/countryStore', () => ({ensureCountriesLoaded: async () => {}, getCountryInfo: () => null}));

import {SvelteMap} from 'svelte/reactivity';

import {cleanup, render, setupI18n, waitFor} from '$test/component';
import {recordHatchTiles, tileColours} from '$test/hatchCanvas';
import {chartRoles} from '$lib/theme/roleColors';
import {CHART_ANIMATION_CONFIG} from './echartsAnimationConfig';
import GeographyMap from './GeographyMap.svelte';

const GEO_JSON = {
    type: 'FeatureCollection',
    features: [{properties: {name: 'Testland', ISO_A3: 'TST'}}, {properties: {name: 'Otherland', ISO_A3: 'OTH'}}],
};
const DATA = {TST: 0.6, OTH: 0.4};
const fetchMap = vi.fn();

beforeAll(async () => {
    await setupI18n();
});
beforeEach(async () => {
    charts.length = 0;
    registerMap.mockReset();
    fetchMap.mockReset();
    fetchMap.mockResolvedValue({ok: true, status: 200, json: async () => GEO_JSON});
    vi.stubGlobal('fetch', fetchMap);
    vi.resetModules();
    holder.world = await vi.importActual('$lib/components/charts/worldMap');
});
afterEach(() => {
    cleanup();
    vi.unstubAllGlobals();
});

/** Lets every pending promise and effect run: a macrotask boundary, after which the component has nothing left queued. */
async function settle(): Promise<void> {
    for (let turn = 0; turn < 3; turn++) await new Promise((resolve) => setTimeout(resolve, 0));
}

type Props = {data: Record<string, number>; language?: string; pointed?: string | null; onCountryDoubleClick?: (iso3: string) => void};

/** Props a test changes one at a time: each is read through its own signal. */
function liveProps(initial: Props) {
    const values = new SvelteMap<string, unknown>(Object.entries({pointed: null, language: 'en', ...initial}));
    const props = {
        get data() {
            return values.get('data') as Props['data'];
        },
        get language() {
            return values.get('language') as Props['language'];
        },
        get pointed() {
            return values.get('pointed') as Props['pointed'];
        },
        get onCountryDoubleClick() {
            return values.get('onCountryDoubleClick') as Props['onCountryDoubleClick'];
        },
    };
    return {
        props,
        async set(name: keyof Props, value: unknown): Promise<void> {
            values.set(name, value);
            await settle();
        },
    };
}

/** A map that has drawn. */
async function mountMap(initial: Props = {data: DATA}) {
    const index = charts.length;
    const live = liveProps(initial);
    render(GeographyMap, {props: live.props});
    await waitFor(() => expect(draws(index)).toBeGreaterThan(0));
    await settle();
    return {chart: charts[index], set: live.set};
}

/** What a drawing handed ECharts: each country's value and the end of the colour scale. */
function painted(chart: (typeof charts)[number]): {values: Record<string, number>; max: number} {
    const option = chart.log.filter((entry) => entry.kind === 'setOption').at(-1)?.payload as {series: Array<{data: Array<{name: string; value: number}>}>; visualMap: {max: number}};
    return {values: Object.fromEntries(option.series[0].data.map((point) => [point.name, point.value])), max: option.visualMap.max};
}

const draws = (index: number) => charts[index]?.log.filter((entry) => entry.kind === 'setOption').length ?? 0;
const dispatched = (index = 0) => charts[index].log.filter((entry) => entry.kind === 'dispatch').map((entry) => entry.payload);

/** The id of the series the map handed ECharts: what its actions must name. */
function seriesId(): string {
    const option = charts[0].log.find((entry) => entry.kind === 'setOption')?.payload as {series: Array<{id: string}>} | undefined;
    const id = option?.series[0].id;
    expect(id, 'the map series carries an id').toBeTruthy();
    return id as string;
}

/** A press on the feature ECharts names `name`. */
function press(name: string): void {
    const handlers = charts[0].handlers.get('click') ?? [];
    expect(handlers, 'the map listens to clicks').toHaveLength(1);
    handlers[0]({name});
}

describe('GeographyMap — a country with no data (GR-5)', () => {
    let undo = () => {};
    beforeEach(() => {
        undo = recordHatchTiles();
    });
    afterEach(() => {
        undo();
        document.documentElement.classList.remove('dark');
    });

    it.each([false, true])('dark %s: is hatched, and has no value for the scale or a label to count', async (dark) => {
        document.documentElement.classList.toggle('dark', dark);
        // Otherland is on the map and not in the data; Unknown is what the portfolio cannot place.
        const {chart} = await mountMap({data: {TST: 0.6, Unknown: 0.4}});
        const option = chart.log.filter((entry) => entry.kind === 'setOption').at(-1)?.payload as {series: Array<{itemStyle: {areaColor: unknown; borderColor: string}}>};
        const roles = chartRoles(dark);

        // The series' own land colour: what ECharts draws under every country the scale does not colour.
        expect(tileColours(option.series[0].itemStyle.areaColor)).toEqual({line: roles.color('--lf-map-hatch'), ground: roles.color('--lf-map-empty')});
        expect(option.series[0].itemStyle.borderColor).toBe(roles.color('--lf-map-border'));
        expect(painted(chart)).toEqual({values: {Testland: 60}, max: 60});
    });
});

describe('GeographyMap — the world file', () => {
    it('is fetched and registered once, for two maps mounted together and for one mounted later', async () => {
        render(GeographyMap, {props: {data: DATA}});
        render(GeographyMap, {props: {data: DATA}});
        await waitFor(() => expect([draws(0), draws(1)].every((count) => count > 0)).toBe(true));
        await settle();

        await mountMap();

        expect(charts).toHaveLength(3);
        expect(fetchMap).toHaveBeenCalledTimes(1);
        expect(registerMap).toHaveBeenCalledTimes(1);
    });

    it('refused by the server: the map says so, with the status, and draws nothing; the next map asks again', async () => {
        const logged = vi.spyOn(console, 'error').mockImplementation(() => {});
        fetchMap.mockResolvedValueOnce({ok: false, status: 503, json: async () => ({})});

        const failed = render(GeographyMap, {props: {data: DATA}});
        await waitFor(() => expect(failed.container.textContent).toContain('503'));
        expect(charts).toHaveLength(0);

        await mountMap();
        expect(fetchMap).toHaveBeenCalledTimes(2);
        logged.mockRestore();
    });
});

describe('GeographyMap — two presses on a country', () => {
    it('report its ISO A3 code, read from the feature name the click gives', async () => {
        const onCountryDoubleClick = vi.fn();
        await mountMap({data: DATA, onCountryDoubleClick});

        press('Testland');
        expect(onCountryDoubleClick, 'a single press is no double click').not.toHaveBeenCalled();
        press('Testland');

        expect(onCountryDoubleClick.mock.calls).toEqual([['TST']]);
    });

    it('report nothing when they fall on two countries, or on a shape with no code', async () => {
        const onCountryDoubleClick = vi.fn();
        await mountMap({data: DATA, onCountryDoubleClick});

        press('Testland');
        press('Otherland');
        press('Nowhere');
        press('Nowhere');

        expect(onCountryDoubleClick).not.toHaveBeenCalled();
    });
});

describe('GeographyMap — the country the caller points at', () => {
    it('is highlighted, the one before it is put back, and nothing is left highlighted once the caller points nowhere; the map is not redrawn', async () => {
        const {set} = await mountMap({data: DATA, pointed: null});
        expect(dispatched(), 'a map nobody points at is asked nothing').toEqual([]);
        const id = seriesId();
        const drawn = draws(0);
        const after = async (pointed: string | null) => {
            const before = dispatched().length;
            await set('pointed', pointed);
            return dispatched().slice(before);
        };

        expect(await after('TST')).toEqual([{type: 'highlight', seriesId: id, name: 'Testland'}]);
        expect(await after('OTH')).toEqual([
            {type: 'downplay', seriesId: id, name: 'Testland'},
            {type: 'highlight', seriesId: id, name: 'Otherland'},
        ]);
        expect(await after(null)).toEqual([{type: 'downplay', seriesId: id, name: 'Otherland'}]);
        expect(draws(0), 'pointing handed ECharts a new option').toBe(drawn);
    });

    it('puts the country before back when the caller points at a code the map has no shape for', async () => {
        const {set} = await mountMap({data: DATA, pointed: 'TST'});
        const before = dispatched().length;

        await set('pointed', 'Unknown');

        expect(dispatched().slice(before)).toEqual([{type: 'downplay', seriesId: seriesId(), name: 'Testland'}]);
    });

    it('is highlighted on the first drawing, and again after a drawing with new data', async () => {
        const {chart, set} = await mountMap({data: DATA, pointed: 'OTH'});
        const highlight = {type: 'highlight', seriesId: seriesId(), name: 'Otherland'};
        /** What follows the last `setOption` the map made. */
        const sinceLastDraw = () => chart.log.slice(chart.log.map((entry) => entry.kind).lastIndexOf('setOption') + 1).map((entry) => entry.payload);
        expect(sinceLastDraw()).toContainEqual(highlight);
        const drawn = draws(0);

        await set('data', {TST: 0.2, OTH: 0.8});
        await waitFor(() => expect(draws(0)).toBeGreaterThan(drawn));
        await settle();

        expect(sinceLastDraw()).toContainEqual(highlight);
    });
});

describe('GeographyMap — new values', () => {
    const DURATION = Number(CHART_ANIMATION_CONFIG.animationDurationUpdate);
    const OLD = {values: {Testland: 60, Otherland: 40}, max: 60};
    const NEW_DATA = {TST: 0.2, OTH: 0.8};
    const NEW = {values: {Testland: 20, Otherland: 80}, max: 80};

    /** The frames the map asks the browser for, run by hand, each at the time it is told. */
    let queue = new Map<number, FrameRequestCallback>();
    beforeEach(() => {
        let last = 0;
        queue = new Map();
        vi.stubGlobal('requestAnimationFrame', (callback: FrameRequestCallback) => {
            queue.set(++last, callback);
            return last;
        });
        vi.stubGlobal('cancelAnimationFrame', (handle: number) => void queue.delete(handle));
    });

    function frame(at: number): void {
        const due = [...queue.values()];
        queue.clear();
        for (const callback of due) callback(at);
    }

    /** Runs whatever is still asked for, far later than any movement lasts. */
    function drain(): void {
        for (let turn = 0; turn < 200 && queue.size > 0; turn++) frame(1_000_000 + turn * DURATION);
        expect(queue.size, 'the map stops asking for frames').toBe(0);
    }

    /** A map that has drawn and asks for nothing more. */
    async function mountStill(initial: Props = {data: DATA}) {
        const map = await mountMap(initial);
        drain();
        return map;
    }

    const strictlyBetween = (value: number, from: number, to: number) => {
        expect(value).toBeGreaterThan(Math.min(from, to));
        expect(value).toBeLessThan(Math.max(from, to));
    };

    it("move from the old ones to the new ones over the charts' update duration, the colour scale with them", async () => {
        const {chart, set} = await mountStill();
        expect(painted(chart)).toEqual(OLD);

        await set('data', NEW_DATA);
        frame(1000);
        expect(painted(chart), 'the first frame starts from what is drawn').toEqual(OLD);
        frame(1000 + DURATION / 2);
        const half = painted(chart);
        strictlyBetween(half.values.Testland, 60, 20);
        strictlyBetween(half.values.Otherland, 40, 80);
        strictlyBetween(half.max, 60, 80);
        frame(1000 + DURATION);

        expect(painted(chart)).toEqual(NEW);
        expect(queue.size, 'no frame is asked for after the last one').toBe(0);
    });

    it('grow a country that appears from nothing, and take one that leaves down to nothing', async () => {
        const {chart, set} = await mountStill({data: {TST: 1}});

        await set('data', {OTH: 1});
        frame(1000);
        frame(1000 + DURATION / 2);
        const half = painted(chart);
        strictlyBetween(half.values.Testland, 0, 100);
        strictlyBetween(half.values.Otherland, 0, 100);
        frame(1000 + DURATION);

        expect(painted(chart).values).toEqual({Otherland: 100});
    });

    it('are drawn at once when the reader asked for less motion', async () => {
        vi.stubGlobal('matchMedia', (query: string) => ({matches: query === '(prefers-reduced-motion: reduce)'}));
        const {chart, set} = await mountStill();

        await set('data', NEW_DATA);

        expect(painted(chart)).toEqual(NEW);
        expect(queue.size).toBe(0);
    });

    it('move nothing when they are the old ones in a new object', async () => {
        const {chart, set} = await mountStill();

        await set('data', {...DATA});

        expect(queue.size).toBe(0);
        expect(painted(chart)).toEqual(OLD);
    });

    it('start again from what is drawn when they change again half way', async () => {
        const {chart, set} = await mountStill();
        await set('data', NEW_DATA);
        frame(1000);
        frame(1000 + DURATION / 2);
        const half = painted(chart);

        await set('data', {TST: 0.9, OTH: 0.1});
        frame(3000);
        expect(painted(chart)).toEqual(half);
        frame(3000 + DURATION);

        expect(painted(chart)).toEqual({values: {Testland: 90, Otherland: 10}, max: 90});
    });

    it('keep moving, from where they are, through a drawing that brings nothing new (the language)', async () => {
        const {chart, set} = await mountStill();
        await set('data', NEW_DATA);
        frame(1000);
        frame(1000 + DURATION / 2);
        const half = painted(chart);
        const drawn = draws(0);

        await set('language', 'it');
        await waitFor(() => expect(draws(0)).toBeGreaterThan(drawn));
        expect(painted(chart)).toEqual(half);
        frame(1000 + DURATION);

        expect(painted(chart)).toEqual(NEW);
    });

    it('draw nothing more, and make no chart, once the map is gone', async () => {
        const {set} = await mountStill();
        await set('data', NEW_DATA);
        frame(1000);
        const drawn = draws(0);

        cleanup();
        drain();

        expect(draws(0)).toBe(drawn);
        expect(charts).toHaveLength(1);
    });
});
