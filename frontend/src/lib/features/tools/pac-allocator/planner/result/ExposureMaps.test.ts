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
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

const {options, echartsModule, registerMap} = vi.hoisted(() => {
    const options: Array<Record<string, unknown>> = [];
    const registerMap = vi.fn();
    function init(dom: unknown) {
        let disposed = false;
        return {
            setOption: (option: Record<string, unknown>) => void options.push(option),
            dispatchAction: () => {},
            getOption: () => ({series: [{zoom: 1}]}),
            getDom: () => dom,
            on: () => {},
            off: () => {},
            resize: () => {},
            isDisposed: () => disposed,
            dispose: () => void (disposed = true),
        };
    }
    return {options, echartsModule: {init, registerMap}, registerMap};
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
