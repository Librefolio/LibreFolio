/**
 * Broker Store — Session-level cache for broker info.
 *
 * Mirrors the [`assetStore`](./assetStore.ts) pattern: a unified, reactive
 * cache for broker entries (`{id, name, icon_url, portal_url, portal_icon_url,
 * default_import_plugin, ...}`) so any component (TransactionsTable cell,
 * BrokerSelect, header summary, etc.) can resolve a broker by id without
 * firing its own `GET /brokers` request.
 *
 * Loaded once via `GET /brokers` (the basic list: cash and positions are the
 * portfolio report's, never the broker's).
 *
 * **Implementation**: built on top of [`createEntityStore`](./entityStore.ts).
 * Same invariants as `assetStore`: `invalidateBroker(id)` resets `loaded` so
 * the next `ensureBrokersLoaded()` re-fetches, and `mergeBrokers` accepts
 * partial PATCH payloads.
 *
 * @module stores/brokerStore
 */

import {zodiosApi} from '$lib/api';
import {createEntityStore} from '../core/entityStore';
import {derived} from 'svelte/store';
import {canEditWithRole, getRoleRank, type PairedAccessLevel} from '$lib/utils/broker/brokerRoleHelpers';
import {ensurePluginIconsLoaded, normalizeBrokerIconField} from '$lib/utils/broker/brokerHelpers';
import {getClientSessionGeneration, isClientSessionCurrent, registerClientSessionReset} from '$lib/stores/app/clientSession';

// ============================================================================
// TYPES
// ============================================================================

/**
 * Subset of `BRReadItem` cached for cross-component lookup.
 * Optional fields may be missing or null on partial sources.
 */
export interface BrokerInfo {
    id: number;
    name: string;
    description?: string | null;
    icon_url?: string | null;
    portal_url?: string | null;
    portal_icon_url?: string | null;
    default_import_plugin?: string | null;
    allow_cash_overdraft?: boolean;
    allow_asset_shorting?: boolean;
    is_active?: boolean;
    opened_at?: string | null;
    user_role?: string | null;
    /** Current user's ownership share as a decimal string ("0".."1"); null = unset (treated as 100% for OWNER). */
    user_share_percentage?: string | null;
    /** Carried for compatibility with the wider `Broker` type (BRReadItem). */
    created_at?: string;
    /** Carried for compatibility with the wider `Broker` type (BRReadItem). */
    updated_at?: string;
}

// ============================================================================
// NORMALIZATION
// ============================================================================

/**
 * Coerce a raw API item into a clean BrokerInfo.
 * Defensive: when called via `mergeBrokers` with a partial PATCH payload, only
 * fields actually present on `raw` are emitted (others stay `undefined` so the
 * factory's merge step can preserve the existing cached value).
 */
function normalize(raw: Record<string, unknown>): BrokerInfo {
    const out: Record<string, unknown> = {id: raw.id as number};
    const copy = (key: string, fallback: unknown = null): void => {
        if (key in raw) out[key] = (raw[key] ?? fallback) as unknown;
    };
    copy('name', '');
    copy('description');
    copy('icon_url');
    copy('portal_url');
    copy('portal_icon_url');
    copy('default_import_plugin');
    copy('allow_cash_overdraft');
    copy('allow_asset_shorting');
    copy('is_active');
    copy('opened_at');
    copy('user_role');
    copy('user_share_percentage');
    copy('created_at');
    copy('updated_at');
    return out as unknown as BrokerInfo;
}

// ============================================================================
// STORE INSTANCE
// ============================================================================

/**
 * Loader — always requests `include_inaccessible=true` and merges both arrays
 * into a single cache, restoring the original LEFT-JOIN behavior (every broker
 * in the system is cached, `user_role=null` for ones the user cannot access).
 * This is required by `getBrokerInfo()` consumers that render inaccessible
 * partner-broker names/icons in paired-transaction placeholders (see
 * `TransactionFormModal.svelte`'s `inaccessiblePartnerBrokerId` handling) —
 * without this merge, those placeholders would silently lose the broker name.
 * The extra discovery query is cheap (id/name/icon_url only, no Portfolio
 * Engine involvement) so this does not reintroduce the "slow broker selector"
 * concern that `include_inaccessible` defaults to `false` for at the API
 * level — operable-broker selectors already filter via `getEditableBrokers()`/
 * `getAccessibleBrokers()`, not the raw cache.
 */
const store = createEntityStore<BrokerInfo, number>({
    loader: async () => {
        const response = await zodiosApi.list_brokers_api_v1_brokers_get({queries: {include_inaccessible: true}});
        const inaccessible = (response.inaccessible ?? []).map((b) => ({...b, user_role: null}));
        return [...(response.items ?? []), ...inaccessible] as Array<Record<string, unknown>>;
    },
    getId: (b) => b.id,
    normalize,
    requiredFields: ['name'],
});

const iconFieldLoaders = new Map<number, Promise<void>>();
/**
 * Brokers whose icon fields the list has already answered for in this cache generation, with or without
 * them: a broker without icon, portal or plugin is a valid state, not missing data, and asking again
 * would only get the same answer. Emptied by the session reset and `refreshAllBrokers`;
 * `invalidateBroker` releases its ids.
 */
const settledIconFieldIds = new Set<number>();

function hasBrokerIconFields(info: BrokerInfo | null | undefined): boolean {
    if (!info) return false;
    return Boolean(normalizeBrokerIconField(info.icon_url) || normalizeBrokerIconField(info.portal_icon_url) || normalizeBrokerIconField(info.default_import_plugin));
}

// ============================================================================
// PUBLIC API
// ============================================================================

/** Reactive version counter — bumped on every cache mutation. */
export const brokerStoreVersion = derived(store.version, (v) => v);

/**
 * Ensure the full broker list is loaded once.
 * Concurrent calls share the same in-flight promise. After `invalidateBroker()`
 * removes entries, `loaded` is reset and the next call re-fetches.
 *
 * Also kicks off plugin icon cache loading (fire-and-forget) so that
 * `getBrokerIconUrl()` can resolve plugin-based icons without requiring
 * explicit `ensurePluginIconsLoaded()` calls in every consumer page.
 */
export const ensureBrokersLoaded = async (): Promise<void> => {
    await store.ensureLoaded();
    ensurePluginIconsLoaded(); // fire-and-forget — populates _pluginIconCache for getBrokerIconUrl
};

/** Whether the broker list was read. `ensureBrokersLoaded()` resolves also when the request fails: false after it means that. */
export const areBrokersLoaded = store.isLoaded;

/** Force reload — discards the cache and re-fetches.
 *  Also kicks off plugin icon cache loading (fire-and-forget). */
export const refreshAllBrokers = async (): Promise<void> => {
    settledIconFieldIds.clear();
    await store.refreshAll();
    ensurePluginIconsLoaded(); // fire-and-forget — keeps plugin icon cache fresh
};

/** Clear user-scoped broker data without starting another request. */
export const resetBrokerStore = (): void => {
    iconFieldLoaders.clear();
    settledIconFieldIds.clear();
    store.reset();
};

registerClientSessionReset('brokerStore', resetBrokerStore);

/** Sync lookup. Returns null if id is null/undefined or not cached. */
export const getBrokerInfo = store.get;

/** All cached brokers, in insertion order. */
export const getAllBrokers = store.getAll;

/**
 * Make sure a broker's icon fields are in the cache, for a consumer that only has a partial `{id, name}` shape.
 *
 * The broker list answers for every broker (testlist 02/12): an accessible one carries `icon_url`, `portal_icon_url` and
 * `default_import_plugin`, an inaccessible one its `icon_url`, and an id it lacks is deleted or not visible to the
 * user. So this never asks a broker by id: a by-id request added nothing for an accessible broker and was a 404 for an
 * inaccessible or deleted one (each with a console line). It waits for the list instead — the request in flight, or
 * one it starts — and settles the id: at most one list request, never one per broker.
 *
 * At most one wait per broker per cache generation: the id is settled once the list has answered, so an icon effect
 * that re-runs on every cache change cannot loop. `invalidateBroker`, `refreshAllBrokers` and the session reset open
 * the id again. It writes nothing to the console: the API client logs a failed list request.
 */
export async function ensureBrokerIconFieldsLoaded(brokerId: number | null | undefined): Promise<void> {
    if (brokerId == null) return;
    if (hasBrokerIconFields(store.get(brokerId))) return;
    if (settledIconFieldIds.has(brokerId)) return;
    const inFlight = iconFieldLoaders.get(brokerId);
    if (inFlight) return inFlight;

    const sessionGeneration = getClientSessionGeneration();
    const loader = (async () => {
        try {
            await store.ensureLoaded();
        } finally {
            if (isClientSessionCurrent(sessionGeneration)) {
                settledIconFieldIds.add(brokerId);
                iconFieldLoaders.delete(brokerId);
            }
        }
    })();

    iconFieldLoaders.set(brokerId, loader);
    return loader;
}

/**
 * Opportunistic ingress: upsert fresh broker data into the cache.
 * Accepts both full payloads (GET responses) and partial PATCH payloads.
 */
export const mergeBrokers = store.merge;

/**
 * Centralized eviction utility.
 * Call this from EVERY broker mutation callsite (BrokerModal save / delete).
 * Removes the entry **and resets `loaded=false`** so the next
 * `ensureBrokersLoaded()` re-fetches. The icon fields of those brokers may be asked for again.
 */
export const invalidateBroker = (idOrIds: number | ReadonlyArray<number>): void => {
    const ids: ReadonlyArray<number> = typeof idOrIds === 'number' ? [idOrIds] : idOrIds;
    for (const id of ids) settledIconFieldIds.delete(id);
    store.invalidate(idOrIds);
};

// ============================================================================
// ROLE / ACCESS HELPERS
// ============================================================================

/** Get the user's role on a specific broker. Returns null if not cached. */
export function getBrokerRole(brokerId: number): string | null {
    const info = store.get(brokerId);
    return info?.user_role ?? null;
}

/** True if the user has OWNER or EDITOR role on the broker. */
export function canEditBroker(brokerId: number): boolean {
    return canEditWithRole(getBrokerRole(brokerId));
}

/** True if the user has EDITOR+ on BOTH brokers of a paired transaction. */
export function canEditPaired(brokerIdA: number, brokerIdB: number): boolean {
    return canEditBroker(brokerIdA) && canEditBroker(brokerIdB);
}

/** All brokers the user has some access to (user_role != null). */
export function getAccessibleBrokers(): BrokerInfo[] {
    return store.getAll().filter((b) => b.user_role != null);
}

/**
 * Brokers the user actually OWNS with a positive share (F2 dashboard scope).
 * A 0% share is valid and behaves like EDITOR/VIEWER — excluded here.
 * Null share (legacy, never set) counts as 100% for an OWNER.
 */
export function getOwnedBrokers(): BrokerInfo[] {
    return store.getAll().filter((b) => {
        if (b.user_role !== 'OWNER') return false;
        const share = b.user_share_percentage;
        return share == null || parseFloat(share) > 0;
    });
}

/** Only brokers where user is OWNER or EDITOR. */
export function getEditableBrokers(): BrokerInfo[] {
    return store.getAll().filter((b) => canEditWithRole(b.user_role));
}

/**
 * Paired access level: min(roleA, roleB).
 * - `full`: both EDITOR+ → edit/delete/clone allowed
 * - `viewer`: at least one is VIEWER → view only
 * - `none`: partner broker not accessible → view only (locked)
 */
export function getPairedAccessLevel(brokerIdA: number, partnerBrokerId: number | null | undefined): PairedAccessLevel {
    const rankA = getRoleRank(getBrokerRole(brokerIdA));
    if (partnerBrokerId == null) {
        // Standalone
        return rankA >= 2 ? 'full' : rankA >= 1 ? 'viewer' : 'none';
    }
    const rankB = getRoleRank(getBrokerRole(partnerBrokerId));
    const minRank = Math.min(rankA, rankB);
    if (minRank >= 2) return 'full';
    if (minRank >= 1) return 'viewer';
    return 'none';
}
