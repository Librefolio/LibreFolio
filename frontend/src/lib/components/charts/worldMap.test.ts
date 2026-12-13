/**
 * worldMap — the world of the choropleths is fetched, parsed and registered once per visit (Vitest, node env; `fetch` and
 * ECharts' `registerMap` are stand-ins, the GeoJSON is synthetic). The loader keeps its state in the module, so every test
 * imports a fresh copy of it: one visit each.
 *
 * @module components/charts/worldMap.test
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';

const registerMap = vi.hoisted(() => vi.fn());
vi.mock('echarts', () => ({registerMap}));

const GEO_JSON = {
    type: 'FeatureCollection',
    features: [{properties: {name: 'Testland', ISO_A3: 'TST'}}, {properties: {name: 'Otherland', ISO_A3: 'OTH'}}],
};
const NAMES = {iso3ToGeoName: {TST: 'Testland', OTH: 'Otherland'}, geoNameToIso3: {Testland: 'TST', Otherland: 'OTH'}};

const answers = (body: unknown = GEO_JSON) => ({ok: true, status: 200, json: async () => body});
const refuses = (status: number) => ({
    ok: false,
    status,
    json: async () => {
        throw new Error('the body of a refusal is not the map');
    },
});

const fetchMap = vi.fn();
let world: typeof import('./worldMap');

beforeEach(async () => {
    registerMap.mockReset();
    fetchMap.mockReset();
    vi.stubGlobal('fetch', fetchMap);
    vi.resetModules();
    world = await import('./worldMap');
});
afterEach(() => vi.unstubAllGlobals());

describe('loadWorldMap', () => {
    it('knows no names before the map is registered, and both name maps after', async () => {
        let arrive: (value: unknown) => void = () => {};
        fetchMap.mockReturnValue(new Promise((resolve) => (arrive = resolve)));
        expect(world.registeredWorldMap()).toBeNull();

        const loading = world.loadWorldMap();
        expect(world.registeredWorldMap(), 'on its way is not registered').toBeNull();

        arrive(answers());
        await expect(loading).resolves.toEqual(NAMES);
        expect(world.registeredWorldMap()).toEqual(NAMES);
    });

    it('asks for the file and registers it once, under the name a map series asks for, for those that ask together and those that ask later', async () => {
        fetchMap.mockResolvedValue(answers());

        const together = await Promise.all([world.loadWorldMap(), world.loadWorldMap()]);
        const afterwards = await world.loadWorldMap();

        expect(fetchMap).toHaveBeenCalledTimes(1);
        expect(fetchMap).toHaveBeenCalledWith('/data/world.json');
        expect(registerMap).toHaveBeenCalledTimes(1);
        expect(registerMap).toHaveBeenCalledWith(world.WORLD_MAP_NAME, GEO_JSON);
        for (const names of [...together, afterwards]) expect(names).toEqual(NAMES);
    });

    it('rejects a refusal with WorldMapHttpError and keeps nothing of it: the next ask fetches again', async () => {
        fetchMap.mockResolvedValueOnce(refuses(503)).mockResolvedValue(answers());

        const failure = await world.loadWorldMap().then(
            () => null,
            (error: unknown) => error,
        );
        expect(failure).toBeInstanceOf(world.WorldMapHttpError);
        expect((failure as Error).message).toContain('503');
        expect(registerMap).not.toHaveBeenCalled();
        expect(world.registeredWorldMap()).toBeNull();

        await expect(world.loadWorldMap()).resolves.toEqual(NAMES);
        expect(fetchMap).toHaveBeenCalledTimes(2);
        expect(registerMap).toHaveBeenCalledTimes(1);
    });

    it('those waiting on a request that fails all hear of it, and a lost connection is asked again too', async () => {
        const offline = new TypeError('network');
        fetchMap.mockRejectedValueOnce(offline).mockResolvedValue(answers());

        const outcomes = await Promise.allSettled([world.loadWorldMap(), world.loadWorldMap()]);
        expect(outcomes).toEqual([
            {status: 'rejected', reason: offline},
            {status: 'rejected', reason: offline},
        ]);
        expect(fetchMap).toHaveBeenCalledTimes(1);

        await expect(world.loadWorldMap()).resolves.toEqual(NAMES);
        expect(fetchMap).toHaveBeenCalledTimes(2);
    });
});
