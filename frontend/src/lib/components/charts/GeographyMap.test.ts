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

type Props = {data: Record<string, number>; pointed?: string | null; onCountryDoubleClick?: (iso3: string) => void};

/** Props a test changes one at a time: each is read through its own signal. */
function liveProps(initial: Props) {
    const values = new SvelteMap<string, unknown>(Object.entries({pointed: null, ...initial}));
    const props = {
        get data() {
            return values.get('data') as Props['data'];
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
