/**
 * Asset Price Store Registry — Global cache of TimeSeriesStore instances for asset prices.
 *
 * Provides a shared TimeSeriesStore<AssetPricePoint> for each (assetId, currency) pair.
 * The same instance is reused across range changes, so narrowing/expanding the date range
 * is instant when data is already cached (only gaps trigger API calls).
 *
 * Keys are "{assetId}:{currency}" (e.g. "42:EUR"). When target_currency conversion is
 * active, converted prices are cached separately from native-currency prices.
 *
 * After a price catch-up on the server (`{kind: 'prices'}` on the portfolio bus) every store is marked stale: the
 * next read of a range asks the server again, while the points stay readable (Z-14).
 *
 * @module stores/assetPriceStoreRegistry
 */

import {TimeSeriesStore} from './core/TimeSeriesStore';
import {registerPortfolioMutationListener} from './portfolio/portfolioMutation';
// AssetPricePoint/apiPricesToAssetPricePoints now live in assetPriceDerived.ts (a
// Zodios/SvelteKit-free module, importable from a Web Worker) — re-exported here so
// existing call sites of this file don't need to change their import path.
import {apiPricesToAssetPricePoints, type AssetPricePoint} from '$lib/features/assets/assetPriceDerived';
export {apiPricesToAssetPricePoints, type AssetPricePoint};

// ============================================================================
// TYPES
// ============================================================================

// ============================================================================
// REGISTRY
// ============================================================================

const stores: Map<string, TimeSeriesStore<AssetPricePoint>> = new Map();

// A catch-up may have filled or corrected any range a store holds (Z-14). The live poll's writes (`kind: 'mutation'`,
// every 30 s) and the portfolio's Refresh (`kind: 'refresh'`) leave the stores alone.
registerPortfolioMutationListener('assetPriceStoreRegistry', (signal) => {
    if (signal.kind !== 'prices') return;
    for (const store of stores.values()) store.markStale();
});

function storeKey(assetId: number, currency: string): string {
    return `${assetId}:${currency.toUpperCase()}`;
}

/**
 * Get or create a TimeSeriesStore for an asset in a specific currency.
 */
export function getAssetPriceStore(assetId: number, currency: string): TimeSeriesStore<AssetPricePoint> {
    const key = storeKey(assetId, currency);
    let store = stores.get(key);
    if (!store) {
        store = new TimeSeriesStore<AssetPricePoint>();
        stores.set(key, store);
    }
    return store;
}

/**
 * Invalidate ALL currency stores for a given asset (used after sync/refresh).
 */
export function invalidateAssetPriceStore(assetId: number): void {
    const prefix = `${assetId}:`;
    for (const [key, store] of stores) {
        if (key.startsWith(prefix)) {
            store.invalidateAll();
        }
    }
}
