/**
 * Asset Store — Session-level cache for asset info.
 *
 * Provides a unified, reactive cache for `{id, display_name, currency, asset_type,
 * icon_url, provider_code, active, identifier_*}` so any component can resolve an
 * asset by id without firing its own request.
 *
 * Loads the FULL set of accessible assets via `GET /assets/query` (no filter),
 * matching the existing pattern used by `/assets/+page.svelte`.
 *
 * **The one reader of the catalogue**: pages and components ask here, so the same answer serves them all.
 * No time limit. It turns old — kept for the synchronous readers, asked again by the next load — on «Aggiorna»
 * and on the successful writes that change a row (`changesCatalogue`), and is forgotten on a session change.
 *
 * Cross-client edits are NOT proactively synced (no WS/SSE). Mitigations:
 * - `mergeAssets(items)`: opportunistic ingress called wherever fresh asset data
 *   naturally flows through the FE (e.g. AssetModal save response,
 *   `/assets` page reload). Partial PATCH payloads are also accepted — fields
 *   not present in the payload are preserved.
 * - `invalidateAfterMutation(ids)`: centralized eviction called from every
 *   mutation callsite (AssetModal save / delete / wipe). **Resets `loaded=false`**
 *   so the next access triggers a fresh fetch.
 * - `refreshAllAssets()`: manual reload (↻ button).
 * - Modal-open: callers (e.g. TransactionStagingModal) call `ensureAssetsLoaded()`
 *   to guarantee fresh data before showing an editable form.
 *
 * **Implementation**: built on top of [`createEntityStore`](./entityStore.ts) —
 * the generic factory that encodes the "list-bounded entity cache" pattern.
 *
 * @module stores/assetStore
 */

import {zodiosApi} from '$lib/api';
import {createEntityStore} from '../core/entityStore';
import {derived} from 'svelte/store';
import {registerClientSessionReset} from '$lib/stores/app/clientSession';
import {registerPortfolioMutationListener, type PortfolioMutation} from '$lib/stores/portfolio/portfolioMutation';

// ============================================================================
// TYPES
// ============================================================================

/**
 * Subset of `FAinfoResponse` used across the app.
 * Optional fields may be missing or null on partial sources.
 */
export interface AssetInfo {
    id: number;
    display_name: string;
    currency: string;
    asset_type?: string | null;
    /** How many units the raw market quote refers to (100 for a bond quoted per 100 nominal). A missing one is 1. */
    quote_base_quantity?: number | null;
    icon_url?: string | null;
    provider_code?: string | null;
    active: boolean;
    /** Eligible as a comparison benchmark. Backed by `assets.is_benchmark`. */
    is_benchmark?: boolean;
    user_url?: string | null;
    /** F15 usage counters — drive the "your/others/under analysis" panels. */
    tx_count?: number;
    /** F15 — transactions in brokers the current user owns (share > 0). */
    tx_count_own?: number;
    /** Seg.2 — transactions in the brokers the current user can see (any role): the number the detail badge, the Tx column and the card show. `tx_count` stays the total of everyone. */
    tx_count_visible?: number;
    /** A positive quantity is held now in a broker the current user owns; and by other users. The asset list's usage panels, and the asset picker's groups, read them. */
    held_by_me?: boolean;
    held_by_others?: boolean;
    identifier_isin?: string | null;
    identifier_ticker?: string | null;
    identifier_cusip?: string | null;
    identifier_sedol?: string | null;
    identifier_figi?: string | null;
    identifier_uuid?: string | null;
    identifier_other?: string[] | null;
    /** The price provider's identifier, as the list endpoint sends it: a cached row is the whole row. */
    identifier?: string | null;
    identifier_type?: string | null;
}

// ============================================================================
// NORMALIZATION
// ============================================================================

/**
 * Coerce a raw API item (which may use union-with-null types from generated.ts)
 * into a clean AssetInfo. Strips array-wrapped null variants if present.
 *
 * Defensive: when called via `mergeAssets` with a partial PATCH payload, only
 * fields actually present on `raw` are emitted (others stay `undefined` so the
 * factory's merge step can preserve the existing cached value).
 */
function normalize(raw: Record<string, unknown>): AssetInfo {
    const flat = (v: unknown): unknown => (Array.isArray(v) ? v[0] : v);
    const out: Record<string, unknown> = {id: raw.id as number};
    const copyFlat = (key: string): void => {
        if (key in raw) out[key] = flat(raw[key]) ?? null;
    };
    const copyDirect = (key: string, fallback: unknown = null): void => {
        if (key in raw) out[key] = (raw[key] ?? fallback) as unknown;
    };
    copyDirect('display_name', '');
    copyDirect('currency', '');
    copyFlat('asset_type');
    copyFlat('quote_base_quantity');
    copyFlat('icon_url');
    copyFlat('provider_code');
    copyDirect('active');
    copyDirect('is_benchmark', false);
    copyFlat('user_url');
    copyDirect('tx_count');
    copyDirect('tx_count_own');
    copyDirect('tx_count_visible');
    copyDirect('held_by_me');
    copyDirect('held_by_others');
    copyFlat('identifier_isin');
    copyFlat('identifier_ticker');
    copyFlat('identifier_cusip');
    copyFlat('identifier_sedol');
    copyFlat('identifier_figi');
    copyFlat('identifier_uuid');
    copyFlat('identifier');
    copyFlat('identifier_type');
    // identifier_other is a genuine JSON list — copy it as-is (never flatten to [0],
    // which would silently drop every soft identifier past the first).
    copyDirect('identifier_other');
    return out as unknown as AssetInfo;
}

// ============================================================================
// STORE INSTANCE
// ============================================================================

const store = createEntityStore<AssetInfo, number>({
    loader: async () => (await zodiosApi.list_assets_api_v1_assets_query_get()) as Array<Record<string, unknown>>,
    getId: (a) => a.id,
    normalize,
    // New entries must carry these (PATCH payloads upsert into existing rows).
    requiredFields: ['display_name', 'currency'],
});

// ============================================================================
// PUBLIC API (preserved for backward compatibility)
// ============================================================================

/** Reactive version counter — bumped on every cache mutation. */
export const assetStoreVersion = derived(store.version, (v) => v);

/**
 * Ensure the full asset list is loaded once.
 * Concurrent calls share the same in-flight promise. Subsequent calls after
 * a successful load resolve immediately. After `invalidateAfterMutation()`
 * removes entries, `loaded` is reset and the next call re-fetches.
 */
export const ensureAssetsLoaded = store.ensureLoaded;

/** Force reload — empties the cache and re-fetches. */
export const refreshAllAssets = store.refreshAll;

/** Clear the cached entity list when the authenticated account changes. */
export const resetAssetStore = store.reset;

registerClientSessionReset('assetStore', resetAssetStore);

/**
 * The catalogue's rows, in the API's order (by name). Asks the server only when none were read yet or they turned old;
 * rejects when that request fails — `ensureAssetsLoaded()` is the same load for a reader that can do without.
 */
export async function loadAssetCatalogue(): Promise<AssetInfo[]> {
    await store.load();
    return store.getAll();
}

/**
 * One asset's row, or null when the catalogue has none. An asset the cached answer lacks may have been created since
 * (another tab, another user): the server is asked once more before saying it is not there.
 */
export async function loadCatalogueAsset(id: number): Promise<AssetInfo | null> {
    const cached = store.isLoaded();
    await store.load();
    if (cached && !store.get(id)) {
        // Another miss may have marked it already: this one joins that request.
        if (store.isLoaded()) store.markStale();
        await store.load();
    }
    return store.get(id);
}

/** The rows turned old: the next load asks again. For «Aggiorna», and for a read that must be the server's own. */
export const markAssetCatalogueStale = store.markStale;

/**
 * Whether the next load answers from the cache.
 *
 * @readByTests Only the tests read it, in a way knip does not follow.
 */
export const isAssetCatalogueFresh = store.isLoaded;

const TRANSACTIONS_COMMIT = '/api/v1/transactions/commit';
const ASSET_WRITES = new Set(['/api/v1/assets', '/api/v1/assets/merge', '/api/v1/assets/provider']);

/**
 * Whether a signal of the portfolio bus can change a catalogue row: the assets themselves, their price provider, and
 * what counts for «mine» and «others'» (transactions, brokers and who may see them, a deleted account). Prices, events
 * and FX change none — the live price poll alone would otherwise throw the cache away every half minute.
 */
function changesCatalogue(signal: PortfolioMutation): boolean {
    if (signal.kind === 'refresh') return true;
    if (signal.kind !== 'mutation') return false;
    const {path} = signal;
    return path === TRANSACTIONS_COMMIT || ASSET_WRITES.has(path) || path === '/api/v1/brokers' || path.startsWith('/api/v1/brokers/') || path.startsWith('/api/v1/users/');
}

registerPortfolioMutationListener('assetStore', (signal) => {
    if (changesCatalogue(signal)) markAssetCatalogueStale();
});

/**
 * Sync lookup. Returns null if the cache hasn't loaded the id yet.
 * Components that need to react to load completion should subscribe to
 * `assetStoreVersion` (or call `ensureAssetsLoaded()` before render).
 */
export const getAssetInfo = store.get;

/** All cached assets, in insertion order. Re-derives on every call. */
export const getAllAssets = store.getAll;

/**
 * Opportunistic ingress: upsert fresh asset data into the cache.
 *
 * Accepts FULL asset payloads (e.g. GET response items) AND partial PATCH
 * payloads — fields not present in the partial are preserved on the cached
 * entry. New entries (id not already cached) are skipped if `display_name`
 * or `currency` are missing.
 */
export const mergeAssets = store.merge;

/**
 * Centralized eviction utility.
 * Call this from EVERY asset mutation callsite (AssetModal save / delete / wipe).
 * Removes the entry from the cache **and resets `loaded=false`** so the next
 * `ensureAssetsLoaded()` re-fetches.
 *
 * Pair with `mergeAssets([{id, ...patchPayload}])` when the mutation FE knows
 * the new field values (avoids the round-trip).
 */
export const invalidateAfterMutation = store.invalidate;
