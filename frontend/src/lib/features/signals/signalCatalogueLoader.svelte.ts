/**
 * signalCatalogueLoader.svelte.ts — the signal catalog a page holds, and its «retry».
 *
 * The Assets and FX pages, list and detail, keep the same three things: the definitions, those by type, and whether the
 * server could give them (`loadSignalCatalog` falls back to the local ones). The list pages create the loader
 * themselves; on the detail pages it lives in the module of the chart load (`assetDetailChartLoad`, `fxDetailChartLoad`),
 * which builds its signal requests on the definitions. «Retry» reads the catalog again, then lets the page ask its own
 * data again, the whole as one busy step.
 *
 * @module features/signals/signalCatalogueLoader
 */

import {pageBusy} from '$lib/stores/app/pageBusy.svelte';
import {loadSignalCatalog} from './loadSignalCatalog';
import type {SignalDefinition, SignalDomain} from './ChartSignal';

export interface SignalCatalogueLoader {
    readonly definitions: SignalDefinition[];
    readonly definitionsByType: Map<string, SignalDefinition>;
    /** The server could not give the catalog: `definitions` holds the local ones. */
    readonly failed: boolean;
    /** A catalog already there is not read again, unless `force`. It never throws. */
    load: (force?: boolean) => Promise<void>;
    /** Reads the catalog again, then `reload`s the page's data, all under `busyLabel`. */
    retry: (busyLabel: string, reload: () => Promise<unknown>) => Promise<void>;
}

export function createSignalCatalogueLoader(domain: SignalDomain): SignalCatalogueLoader {
    let definitions = $state<SignalDefinition[]>([]);
    let failed = $state(false);
    const definitionsByType = $derived(new Map(definitions.map((definition) => [definition.type, definition])));

    async function load(force = false): Promise<void> {
        ({definitions, failed} = await loadSignalCatalog(domain, force));
    }

    async function retry(busyLabel: string, reload: () => Promise<unknown>): Promise<void> {
        await pageBusy.track(busyLabel, async () => {
            await load(true);
            await reload();
        });
    }

    return {
        get definitions() {
            return definitions;
        },
        get definitionsByType() {
            return definitionsByType;
        },
        get failed() {
            return failed;
        },
        load,
        retry,
    };
}
