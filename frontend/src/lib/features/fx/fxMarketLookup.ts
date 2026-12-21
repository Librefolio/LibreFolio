/**
 * Market rates asked for on demand, one per currency pair and day (H2-4): the import preview asks when a rate's tooltip
 * first opens. The bulk editor fills its own cache as its suggestions appear, under the same key.
 */
import {SvelteMap} from 'svelte/reactivity';
import {lookupFxRate, type FxDataPoint} from '$lib/features/fx/fxStoreRegistry';

export function fxMarketKey(base: string, quote: string, date: string): string {
    return `${base}-${quote}-${date}`;
}

export function createFxMarketLookup() {
    const answers = new SvelteMap<string, FxDataPoint | null>();
    const asked = new Set<string>();
    return {
        /** The rate under a key: undefined until its answer arrives, null when there is none. */
        point(key: string): FxDataPoint | null | undefined {
            return answers.get(key);
        },
        /** Asks for a pair's rate on a day, once. */
        request(base: string, quote: string, date: string): void {
            const key = fxMarketKey(base, quote, date);
            if (asked.has(key)) return;
            asked.add(key);
            void lookupFxRate(base, quote, date).then((point) => answers.set(key, point));
        },
        clear(): void {
            asked.clear();
            answers.clear();
        },
    };
}

export type FxMarketLookup = ReturnType<typeof createFxMarketLookup>;
