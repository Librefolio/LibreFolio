/**
 * oneSyncPerAsset.svelte.ts — one sync at a time for each compared asset of a detail page (asset, FX pair): a second press
 * on an asset whose sync is running does nothing, and the comparison rows read which ones are running.
 *
 * @module features/signals/oneSyncPerAsset
 */

export function createOneSyncPerAsset() {
    // The guard reads a plain set, so that a caller inside an effect does not come to depend on it; the rows read the state.
    const running = new Set<number>();
    let syncing = $state<Set<number>>(new Set());

    return {
        /** The assets whose sync is running. */
        get ids() {
            return syncing;
        },
        async run(assetId: number, sync: () => Promise<void>): Promise<void> {
            if (running.has(assetId)) return;
            running.add(assetId);
            syncing = new Set(running);
            try {
                await sync();
            } finally {
                running.delete(assetId);
                syncing = new Set(running);
            }
        },
    };
}
