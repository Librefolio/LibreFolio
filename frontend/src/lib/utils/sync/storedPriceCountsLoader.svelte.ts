/**
 * The stored prices a sync would replace, kept current for a sync dialog (X-R29).
 *
 * Counted when the dialog opens, again when its assets or its range change, and forgotten when it closes. While a new
 * count is on its way the previous one stays; a late answer to an earlier question is dropped; a count that cannot be
 * read leaves the dialog without a warning.
 *
 * Call it while a component initialises: it creates an `$effect`.
 *
 * @module utils/sync/storedPriceCountsLoader
 */

import {loadStoredPriceCounts, type StoredPriceCount} from './storedPriceCounts';
import {logLocalError} from '$lib/api/apiErrorConsole';

export interface StoredPriceCountsSource {
    open: () => boolean;
    /** The assets the sync will reach, as the section's target ids. */
    targetIds: () => readonly string[];
    /** The range the sync will ask for. */
    range: () => {start: string; end: string};
}

export function createStoredPriceCountsLoader({open, targetIds, range}: StoredPriceCountsSource): {readonly counts: ReadonlyMap<number, StoredPriceCount>} {
    let counts = $state<ReadonlyMap<number, StoredPriceCount>>(new Map());
    let generation = 0;

    $effect(() => {
        const ids = targetIds().map(Number);
        const period = range();
        const mine = ++generation;
        if (!open() || ids.length === 0) {
            counts = new Map();
            return;
        }
        loadStoredPriceCounts(ids, period)
            .then((answer) => {
                if (mine === generation) counts = answer;
            })
            .catch((error) => {
                logLocalError('Stored prices not counted before the sync', error);
                if (mine === generation) counts = new Map();
            });
    });

    return {
        get counts() {
            return counts;
        },
    };
}
