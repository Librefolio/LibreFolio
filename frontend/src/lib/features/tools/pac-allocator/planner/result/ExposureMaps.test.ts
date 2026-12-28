// @vitest-environment jsdom
/**
 * ExposureMaps — the planner's two world maps take the world from the shared loader (`charts/worldMap.ts`), as the
 * portfolio map does: one request and one registration per visit, whichever map asks first (Vitest + jsdom).
 *
 * ECharts is a recorder (jsdom has no canvas). The world is synthetic (the two countries of the rows), served by a stand-in
 * `fetch`. The loader keeps its state in its module for a whole visit, so each test gets a fresh copy of it (`holder`), as
 * in `GeographyMap.test.ts`. The rows are the geography rows of the Rebalancer's G5 answer (`rebalancer-browser.json`).
 * Nothing translated is asserted.
 *
 * @module features/tools/pac-allocator/planner/result/ExposureMaps.test
 */
import {flushSync} from 'svelte';
import {afterEach, beforeAll, beforeEach, describe, expect, it, onTestFinished, vi} from 'vitest';

const {options, instances, echartsModule, registerMap} = vi.hoisted(() => {
    const options: Array<Record<string, unknown>> = [];
    /** Every chart made, with what it was told: its handlers, the actions dispatched on it, its own options. */
    interface FakeMap {
        dom: unknown;
        handlers: Map<string, (params: Record<string, unknown>) => void>;
        actions: Array<Record<string, unknown>>;
        own: Array<Record<string, unknown>>;
        /** What `getOption()` reports as its first series: the zoom and centre a `georoam` reads. */
        view: Record<string, unknown>;
        isDisposed: () => boolean;
    }
    const instances: FakeMap[] = [];
    const registerMap = vi.fn();
    function init(dom: unknown) {
        let disposed = false;
        const record: FakeMap = {dom, handlers: new Map(), actions: [], own: [], view: {zoom: 1}, isDisposed: () => disposed};
        instances.push(record);
        return {
            setOption: (option: Record<string, unknown>) => {
                options.push(option);
                record.own.push(option);
            },
            dispatchAction: (action: Record<string, unknown>) => void record.actions.push(action),
            getOption: () => ({series: [record.view]}),
            getDom: () => dom,
            on: (event: string, handler: (params: Record<string, unknown>) => void) => void record.handlers.set(event, handler),
            off: () => {},
            resize: () => {},
            isDisposed: () => disposed,
            dispose: () => void (disposed = true),
        };
    }
    return {options, instances, echartsModule: {init, registerMap}, registerMap};
});
vi.mock('echarts', () => echartsModule);

const holder = vi.hoisted(() => ({world: null as unknown}));
vi.mock('$lib/components/charts/worldMap', () => {
    const world = () => holder.world as typeof import('$lib/components/charts/worldMap');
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

import {cleanup, render, setupI18n} from '$test/component';
import {recordHatchTiles, tileColours} from '$test/hatchCanvas';
import {chartRoles} from '$lib/theme/roleColors';
import GeographyMap from '$lib/components/charts/GeographyMap.svelte';
import browser from './__fixtures__/rebalancer-browser.json';
import ExposureMaps from './ExposureMaps.svelte';
import type {MapWeightRow} from './model';
import type {PlannerExposureRow} from '../types';

type WireRow = PlannerExposureRow & {dimension: string; kind?: string};
/** The geography rows as `ExposureSection` hands them to the maps. */
const ROWS: MapWeightRow[] = (browser.result.primary_solution.exposure_rows as unknown as WireRow[])
    .filter((row) => row.dimension === 'geography' && row.kind !== 'cash' && (row.category_id === 'CHN' || row.category_id === 'DEU'))
    .map((row) => ({id: row.category_id as string, code: row.category_id as string, label: String(row.label), target: row.target_weight, final: row.final_weight}));
const GEO_JSON = {
    type: 'FeatureCollection',
    features: [{properties: {name: 'China', ISO_A3: 'CHN'}}, {properties: {name: 'Germany', ISO_A3: 'DEU'}}],
};
const fetchMap = vi.fn();

beforeAll(async () => {
    await setupI18n();
});
beforeEach(async () => {
    options.length = 0;
    instances.length = 0;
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

function mapsRoot(container: HTMLElement): HTMLElement {
    const root = container.querySelector<HTMLElement>('[data-testid$="exposures-maps"]');
    if (!root) throw new Error('the maps are not mounted');
    return root;
}

const world = () => holder.world as typeof import('$lib/components/charts/worldMap');

describe('the planner maps take the world from the shared loader', () => {
    it('a planner map and the portfolio map, mounted together, share one request and one registration', async () => {
        expect(ROWS.map((row) => row.code)).toEqual(['CHN', 'DEU']);
        const planner = render(ExposureMaps, {props: {rows: ROWS}});
        render(GeographyMap, {props: {data: {CHN: 0.5, DEU: 0.5}}});
        await settle();

        expect(fetchMap).toHaveBeenCalledTimes(1);
        expect(registerMap).toHaveBeenCalledTimes(1);
        expect(mapsRoot(planner.container).getAttribute('data-state')).toBe('ready');
        const mapNames = options.flatMap((option) => ((option.series as Array<{type?: string; map?: string}> | undefined) ?? []).filter((series) => series.type === 'map').map((series) => series.map));
        expect(mapNames.length, 'two planner maps and the portfolio map drew').toBeGreaterThanOrEqual(3);
        expect(new Set(mapNames)).toEqual(new Set([world().WORLD_MAP_NAME]));
    });

    it('mounted after the world is registered, draws at once, with no request of its own', async () => {
        await world().loadWorldMap();
        expect(fetchMap).toHaveBeenCalledTimes(1);

        const planner = render(ExposureMaps, {props: {rows: ROWS}});
        flushSync();
        expect(mapsRoot(planner.container).getAttribute('data-state')).toBe('ready');

        await settle();
        expect(fetchMap).toHaveBeenCalledTimes(1);
        expect(registerMap).toHaveBeenCalledTimes(1);
    });

    it('a failed load lists the weights, and the next map asks again', async () => {
        fetchMap.mockResolvedValueOnce({ok: false, status: 503, json: async () => ({})});
        const error = vi.spyOn(console, 'error').mockImplementation(() => {});
        const first = render(ExposureMaps, {props: {rows: ROWS}});
        await settle();
        const failed = mapsRoot(first.container);
        expect(failed.getAttribute('data-state')).toBe('failed');
        expect(failed.querySelector('[data-testid$="exposures-off-map"]'), 'every weight is listed').not.toBeNull();
        expect(error).toHaveBeenCalled();
        error.mockRestore();
        cleanup();

        const second = render(ExposureMaps, {props: {rows: ROWS}});
        await settle();
        expect(fetchMap).toHaveBeenCalledTimes(2);
        expect(mapsRoot(second.container).getAttribute('data-state')).toBe('ready');
    });
});

describe('the two planner maps, each on its own chart host (FS-C6)', () => {
    afterEach(() => {
        document.documentElement.classList.remove('dark');
    });

    /** The maps, drawn at once on a world already registered; each side's chart, found by its element. */
    async function drawnMaps() {
        await world().loadWorldMap();
        const view = render(ExposureMaps, {props: {rows: ROWS}});
        await settle();
        const elementOf = (side: string) => view.container.querySelector(`[data-testid$="exposures-map"][data-side="${side}"]`);
        const chartOf = (side: string) => {
            const live = instances.filter((chart) => chart.dom === elementOf(side) && !chart.isDisposed());
            expect(live, `one live chart on the ${side} map`).toHaveLength(1);
            return live[0];
        };
        return {view, target: chartOf('target'), final: chartOf('final')};
    }

    it.each([false, true])('dark %s: both maps hatch the countries outside the plan, as the portfolio map does (GR-5)', async (dark) => {
        onTestFinished(recordHatchTiles());
        document.documentElement.classList.toggle('dark', dark);
        const {target, final} = await drawnMaps();
        const roles = chartRoles(dark);
        for (const map of [target, final]) {
            const [series] = map.own.at(-1)?.series as Array<{itemStyle: {areaColor: unknown; borderColor: string}; data: Array<{name: string}>}>;
            expect(tileColours(series.itemStyle.areaColor)).toEqual({line: roles.color('--lf-map-hatch'), ground: roles.color('--lf-map-empty')});
            expect(series.itemStyle.borderColor).toBe(roles.color('--lf-map-border'));
            expect(series.data.map((point) => point.name)).toEqual(['China', 'Germany']);
        }
    });

    it('makes one chart per side, each on its own element', async () => {
        const {target, final} = await drawnMaps();
        expect(target).not.toBe(final);
        expect(target.own.length, 'the target map drew').toBeGreaterThan(0);
        expect(final.own.length, 'the map after the plan drew').toBeGreaterThan(0);
    });

    it('a country hovered on one map stands out on the other, and a zoom on one moves the other', async () => {
        const {target, final} = await drawnMaps();
        target.handlers.get('mouseover')?.({name: 'China'});
        expect(final.actions.at(-1), 'hover on the target lights the same country after the plan').toMatchObject({type: 'highlight', name: 'China'});
        expect(target.actions, 'and nothing on the map hovered itself').toHaveLength(0);
        final.handlers.get('mouseout')?.({name: 'China'});
        expect(target.actions.at(-1), 'leaving it on the other side puts it back on the target').toMatchObject({type: 'downplay', name: 'China'});

        final.view = {zoom: 3, center: [10, 50]};
        const before = target.own.length;
        final.handlers.get('georoam')?.({});
        expect(target.own.length, 'the target map took the zoom').toBe(before + 1);
        expect(JSON.stringify(target.own.at(-1)), 'with the zoom and centre of the other').toContain('"zoom":3');
    });

    it('both maps build their option again when the page turns dark, and at a colour edit, on the same charts', async () => {
        const {target, final} = await drawnMaps();
        const counts = [target.own.length, final.own.length];
        document.documentElement.classList.add('dark');
        await settle();
        expect(
            [target.own.length, final.own.length].map((count, index) => count > counts[index]),
            'a new option on each map',
        ).toEqual([true, true]);
        expect(
            instances.filter((chart) => !chart.isDisposed()),
            'no new chart for a theme switch',
        ).toHaveLength(2);

        // A Designer Lab colour edit (C4), with no theme switch: the options are rebuilt too.
        const {notifyChartColorsChange} = await import('$lib/theme/themeMode');
        const afterDark = [target.own.length, final.own.length];
        notifyChartColorsChange();
        await settle();
        expect(
            [target.own.length, final.own.length].map((count, index) => count > afterDark[index]),
            'a new option on each map after a colour edit',
        ).toEqual([true, true]);
    });

    it('unmounted before its first drawing, leaves no live chart behind', async () => {
        await world().loadWorldMap();
        const view = render(ExposureMaps, {props: {rows: ROWS}});
        flushSync();
        view.unmount();
        await settle();
        expect(
            instances.filter((chart) => !chart.isDisposed()),
            'no live chart',
        ).toHaveLength(0);
    });
});
