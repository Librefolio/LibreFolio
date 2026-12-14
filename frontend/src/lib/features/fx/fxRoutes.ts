/**
 * fxRoutes.ts — how the FX pages and the pair dialog read the configured conversion routes
 * (`GET /fx/providers/routes`, held by `fxRoutesStore`).
 *
 * Pure: the caller passes in the routes it was answered.
 *
 * @module features/fx/fxRoutes
 */

import {createPairSlug, type FxPairConfig} from '$lib/features/fx/fxStoreRegistry';
import type {fetchFxRoutes} from '$lib/stores/reference/fxRoutesStore';

/** One configured route, as the server lists it. */
export type FxRouteItem = NonNullable<Awaited<ReturnType<typeof fetchFxRoutes>>['items']>[number];

/** One route of a pair, as the pages show it. */
export type FxPairProvider = FxPairConfig['providers'][number];

/** A route as one provider of its pair: a direct route is named by its provider, a chain `CHAIN:A+B`. */
export function fxRouteProvider(route: FxRouteItem): FxPairProvider {
    const steps = route.chain_steps ?? [];
    return {
        providerCode: route.is_chain ? 'CHAIN:' + steps.map((step) => step.provider).join('+') : steps[0].provider,
        priority: route.priority,
        chainSteps: steps,
    };
}

/** The routes a provider answers for this pair, listed either way round, best priority first. The MANUAL sentinel is no provider. */
export function fxRoutesOfPair(routes: readonly FxRouteItem[], base: string, quote: string): FxRouteItem[] {
    return routes.filter((route) => ((route.base === base && route.quote === quote) || (route.base === quote && route.quote === base)) && !(!route.is_chain && route.chain_steps[0]?.provider === 'MANUAL')).sort((a, b) => a.priority - b.priority);
}

/** Every configured pair once, its two currencies in alphabetical order, with all its routes (MANUAL too), best priority first. */
export function fxPairConfigs(routes: readonly FxRouteItem[]): FxPairConfig[] {
    const pairs = new Map<string, FxPairConfig>();
    for (const route of routes) {
        const slug = createPairSlug(route.base, route.quote);
        let pair = pairs.get(slug);
        if (!pair) {
            pair = {
                base: route.base < route.quote ? route.base : route.quote,
                quote: route.base < route.quote ? route.quote : route.base,
                slug,
                providers: [],
            };
            pairs.set(slug, pair);
        }
        pair.providers.push(fxRouteProvider(route));
    }
    for (const pair of pairs.values()) pair.providers.sort((a, b) => a.priority - b.priority);
    return Array.from(pairs.values());
}

/** The slug of every configured pair, once, sorted. */
export function fxConfiguredSlugs(routes: readonly FxRouteItem[]): string[] {
    return [...new Set(routes.map((route) => createPairSlug(route.base, route.quote)))].sort();
}

/** A pair whose only route is the MANUAL sentinel: there is nothing to sync it from. */
export function isManualOnlyPair(providers: readonly Pick<FxPairProvider, 'providerCode'>[]): boolean {
    return providers.length === 1 && providers[0].providerCode === 'MANUAL';
}
