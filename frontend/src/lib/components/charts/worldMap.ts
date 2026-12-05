/**
 * The world map of the choropleths (`static/data/world.json`, about 1 MB): fetched, parsed and registered with ECharts once
 * per visit, however many maps ask and whenever they ask. The maps that ask while it is on its way share the one request.
 * A failure is not kept: the next map asks again. It is the same file for everyone, so a change of account keeps it.
 *
 * @module charts/worldMap
 */
import * as echarts from 'echarts';
import {buildGeoNameMaps, type GeoNameMaps} from './geographyMapHelpers';

/** The name the map is registered under: what a `map` series asks for. */
export const WORLD_MAP_NAME = 'world';

/** The server answered, and not with the map: the message is the one the map shows. */
export class WorldMapHttpError extends Error {
    constructor(status: number) {
        super(`Failed to load map data (HTTP ${status})`);
        this.name = 'WorldMapHttpError';
    }
}

/** The names of the registered map; null until it is registered. */
let registered: GeoNameMaps | null = null;
/** The load on its way, or done. */
let pending: Promise<GeoNameMaps> | null = null;

/** The names of the map when it is already registered, read at once: a map mounted later draws without waiting. */
export function registeredWorldMap(): GeoNameMaps | null {
    return registered;
}

async function fetchAndRegister(): Promise<GeoNameMaps> {
    const response = await fetch('/data/world.json');
    if (!response.ok) throw new WorldMapHttpError(response.status);
    const geoJson = await response.json();
    const names = buildGeoNameMaps(geoJson);
    echarts.registerMap(WORLD_MAP_NAME, geoJson);
    registered = names;
    return names;
}

/** Registers the world map, once, and resolves to its two name maps (ISO A3 ↔ feature name). */
export function loadWorldMap(): Promise<GeoNameMaps> {
    pending ??= fetchAndRegister().catch((error: unknown) => {
        pending = null;
        throw error;
    });
    return pending;
}
