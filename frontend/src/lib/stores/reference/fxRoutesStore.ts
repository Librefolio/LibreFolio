/**
 * FX Routes Store — the configured FX conversion routes (`GET /fx/providers/routes`), read once per session (rule E1)
 * and shared by every page that needs them. Derives:
 *  - the set of currency pair slugs that are configured (backend truth)
 *  - the set of currencies that are "reachable" via a configured route, i.e. the two
 *    endpoints (base and quote) of every configured pair. The currency a chain passes
 *    through is not one of them: syncing a chain stores only the composed rate of its
 *    own pair, so nothing converts to that currency until it is an endpoint itself.
 *
 * This is the authoritative source of configured pairs/currencies — unlike
 * `fxStoreRegistry.getRegisteredPairs()`, which only reflects the in-memory
 * TimeSeriesStores lazily created during the current session.
 *
 * Used by target/display currency selectors (dashboard display currency,
 * asset-detail conversion currency) to restrict the list to currencies the user
 * can actually convert to.
 *
 * Asked again after a write of the routes (the bus), after `invalidateFxRoutes()`, after «Aggiorna» and after an
 * account change.
 *
 * @module stores/reference/fxRoutesStore
 */
import {zodiosApi} from '$lib/api';
import {logLocalError} from '$lib/api/apiErrorConsole';
import {createPairSlug} from '$lib/features/fx/fxStoreRegistry';
import {registerPortfolioMutationListener} from '$lib/stores/portfolio/portfolioMutation';

import {createReferenceCatalogue, isCatalogueSessionChange} from './referenceCatalogue';

const ROUTES_PATH = '/api/v1/fx/providers/routes';

const routes = createReferenceCatalogue('fxRoutes', () => zodiosApi.list_routes_api_v1_fx_providers_routes_get());

type RoutesResponse = Awaited<ReturnType<typeof routes.load>>;

registerPortfolioMutationListener('fxRoutesStore', (signal) => {
    if (signal.kind === 'mutation' && signal.path === ROUTES_PATH) routes.invalidate();
});

// ============================================================================
// DERIVED SETS
// ============================================================================

interface Configured {
    from: RoutesResponse | undefined;
    currencies: Set<string>;
    slugs: Set<string>;
}

let configured: Configured = {from: undefined, currencies: new Set(), slugs: new Set()};

/** The sets of the answer held now, built once per answer. */
function sets(): Configured {
    const response = routes.peek();
    if (response === configured.from) return configured;
    const currencies = new Set<string>();
    const slugs = new Set<string>();
    for (const item of response?.items ?? []) {
        if (item.base) currencies.add(item.base.toUpperCase());
        if (item.quote) currencies.add(item.quote.toUpperCase());
        if (item.base && item.quote) slugs.add(createPairSlug(item.base, item.quote));
    }
    configured = {from: response, currencies, slugs};
    return configured;
}

// ============================================================================
// PUBLIC API
// ============================================================================

/**
 * Reactive version counter — moves whenever the routes change or turn old.
 * Subscribe in components (`void $fxRoutesVersion`) to retrigger derived
 * computations that call `getConfiguredCurrencySet()`.
 */
export const fxRoutesVersion = routes.version;

/** The server's answer, shared by every reader; rejects when the read fails. `fresh`: ask again, for an edit's baseline. */
export function fetchFxRoutes(options?: {fresh?: boolean}): Promise<RoutesResponse> {
    return options?.fresh ? routes.refresh() : routes.load();
}

/**
 * Ensure configured FX routes are loaded (idempotent — safe to call from any component).
 * Never rejects: a selector can do without them.
 */
export async function ensureFxRoutesLoaded(): Promise<void> {
    try {
        await routes.load();
    } catch (error) {
        if (!isCatalogueSessionChange(error)) logLocalError('Failed to load FX routes:', error);
    }
}

/** Invalidate the cache so the next read refetches (e.g. after creating a pair). */
export function invalidateFxRoutes(): void {
    routes.invalidate();
}

/** Set of currencies reachable via a configured route: the endpoints of every configured pair. */
export function getConfiguredCurrencySet(): Set<string> {
    return sets().currencies;
}

/** Set of configured pair slugs (alphabetical "BASE-QUOTE"). */
export function getConfiguredPairSlugs(): Set<string> {
    return sets().slugs;
}
