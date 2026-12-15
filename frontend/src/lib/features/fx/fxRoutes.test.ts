/**
 * The reading of the configured FX routes, shared by the FX list, the pair page and the pair dialog.
 */
import {describe, expect, it} from 'vitest';
import {fxConfiguredSlugs, fxPairConfigs, fxRouteProvider, fxRoutesOfPair, isManualOnlyPair, type FxRouteItem} from './fxRoutes';

/** A route from `base` to `quote` through the given providers (more than one makes it a chain). */
function route(base: string, quote: string, priority: number, ...providers: string[]): FxRouteItem {
    return {base, quote, priority, is_chain: providers.length > 1, chain_steps: providers.map((provider) => ({provider, from: base, to: quote}))} as FxRouteItem;
}

const ROUTES = [route('GBP', 'USD', 1, 'MANUAL'), route('USD', 'EUR', 2, 'FED'), route('EUR', 'USD', 1, 'ECB'), route('EUR', 'USD', 3, 'ECB', 'BOE'), route('EUR', 'USD', 4, 'MANUAL')];

describe('fxRouteProvider', () => {
    it('names a direct route by its provider and a chain by all of them, in order', () => {
        expect(fxRouteProvider(route('EUR', 'USD', 2, 'ECB')).providerCode).toBe('ECB');
        expect(fxRouteProvider(route('EUR', 'USD', 2, 'ECB', 'BOE')).providerCode).toBe('CHAIN:ECB+BOE');
    });

    it('keeps the priority and the steps', () => {
        const chain = route('EUR', 'USD', 7, 'ECB', 'BOE');

        expect(fxRouteProvider(chain)).toMatchObject({priority: 7, chainSteps: chain.chain_steps});
    });
});

describe('fxRoutesOfPair', () => {
    it('takes the routes listed either way round, best priority first, without the MANUAL sentinel', () => {
        const codes = fxRoutesOfPair(ROUTES, 'EUR', 'USD').map((item) => fxRouteProvider(item).providerCode);

        expect(codes).toEqual(['ECB', 'FED', 'CHAIN:ECB+BOE']);
    });

    it('gives nothing for a pair that is manual only, nor for one not configured', () => {
        expect(fxRoutesOfPair(ROUTES, 'GBP', 'USD')).toEqual([]);
        expect(fxRoutesOfPair(ROUTES, 'CHF', 'USD')).toEqual([]);
    });
});

describe('fxPairConfigs', () => {
    it('gives each pair once, alphabetically, in the order the pairs first appear', () => {
        const pairs = fxPairConfigs(ROUTES);

        expect(pairs.map((pair) => [pair.slug, pair.base, pair.quote])).toEqual([
            ['GBP-USD', 'GBP', 'USD'],
            ['EUR-USD', 'EUR', 'USD'],
        ]);
    });

    it('holds every route of the pair, the MANUAL one too, best priority first', () => {
        const eurUsd = fxPairConfigs(ROUTES).find((pair) => pair.slug === 'EUR-USD');

        expect(eurUsd?.providers.map((provider) => provider.providerCode)).toEqual(['ECB', 'FED', 'CHAIN:ECB+BOE', 'MANUAL']);
    });
});

describe('fxConfiguredSlugs', () => {
    it('gives every configured pair once, sorted, whichever way round its routes are listed', () => {
        expect(fxConfiguredSlugs(ROUTES)).toEqual(['EUR-USD', 'GBP-USD']);
    });
});

describe('isManualOnlyPair', () => {
    it('is true only when the MANUAL sentinel is the single route', () => {
        expect(isManualOnlyPair([{providerCode: 'MANUAL'}])).toBe(true);
        expect(isManualOnlyPair([{providerCode: 'ECB'}])).toBe(false);
        expect(isManualOnlyPair([{providerCode: 'ECB'}, {providerCode: 'MANUAL'}])).toBe(false);
        expect(isManualOnlyPair([])).toBe(false);
    });
});
