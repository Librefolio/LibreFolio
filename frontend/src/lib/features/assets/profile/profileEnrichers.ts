/**
 * profileEnrichers.ts — which assets have enrichers, and the read of one asset's enrichers that its price sync starts
 * with it (87 B7: a sync the user asks from the Asset page reads the prices and the enrichers together).
 *
 * - `assetsWithEnrichers(ids)`: the ones whose binding lists at least one enricher, asked through `GET /assets` a hundred
 *   ids at a time (they travel in the address);
 * - `refreshIfEnriched(id, translate)`: «Riallinea» for that asset (`refreshProfile`, with its notice) when it has
 *   enrichers; nothing, and no notice, when it has none or when that cannot be told.
 */
import {zodiosApi} from '$lib/api';
import {refreshProfile, type ProfileRefreshOutcome} from './profileRefresh';

type Translate = (key: string, values?: Record<string, string | number>) => string;

/** The assets asked per `GET /assets`: its ids travel in the address. */
const ASSETS_PER_REQUEST = 100;

export async function assetsWithEnrichers(assetIds: number[]): Promise<number[]> {
    const ids = [...new Set(assetIds)];
    const found: number[] = [];
    for (let from = 0; from < ids.length; from += ASSETS_PER_REQUEST) {
        const rows = await zodiosApi.read_assets_bulk_api_v1_assets_get({queries: {asset_ids: ids.slice(from, from + ASSETS_PER_REQUEST)}});
        for (const row of rows) {
            const config = (row.enrichers as {config?: Record<string, unknown>} | null | undefined)?.config;
            if (config && Object.keys(config).length) found.push(row.asset_id);
        }
    }
    return found;
}

export async function refreshIfEnriched(assetId: number, translate: Translate): Promise<ProfileRefreshOutcome | null> {
    let enriched: number[];
    try {
        enriched = await assetsWithEnrichers([assetId]);
    } catch (error) {
        // The prices' own notice already told the user how the sync went: the enrichers are left for «Riallinea»
        console.warn('Enrichers not read after the price sync: which assets have some is unknown', {assetId}, error);
        return null;
    }
    if (!enriched.includes(assetId)) return null;
    return refreshProfile(assetId, translate);
}
