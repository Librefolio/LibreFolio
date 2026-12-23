/**
 * loadSignalCatalog.ts — the signal catalog of a domain, as the asset and FX pages read it.
 *
 * A catalog that cannot be read does not stop a page: it gets the signals the browser computes itself, and is told.
 *
 * @module features/signals/loadSignalCatalog
 */

import {getLocalSignalDefinitions} from './registry';
import {signalCatalogStore} from './signalCatalogStore.svelte';
import type {SignalDefinition, SignalDomain} from './ChartSignal';
import {logLocalError} from '$lib/api/apiErrorConsole';

export async function loadSignalCatalog(domain: SignalDomain, force = false): Promise<{definitions: SignalDefinition[]; failed: boolean}> {
    try {
        return {definitions: await signalCatalogStore.load(domain, force), failed: false};
    } catch (catalogError) {
        logLocalError(`Failed to load ${domain === 'fx' ? 'FX' : 'Asset'} signal catalog:`, catalogError);
        return {definitions: getLocalSignalDefinitions(), failed: true};
    }
}
