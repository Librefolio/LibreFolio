/**
 * assetListFilters.ts — the asset list's filters, as they are written in its address (K-19).
 *
 * The page keeps them in its own state and mirrors them into the address bar. The address is what the app's ← returns to
 * (`navigationStore` records it as the page is left), and what the browser's Back and a reload restore; a click on the
 * sidebar from another page opens the plain address, so the list starts clean. Only what differs from the default is
 * written.
 *
 * Pure: no Svelte, no history calls.
 *
 * @module features/assets/list/assetListFilters
 */

import {getCsvStringParam, getOptionalQueryParam, setCsvParam, setOptionalQueryParam} from '$lib/utils/url/queryParams';

export interface AssetListFilters {
    search: string;
    types: string[];
    currencies: string[];
    /** The two lifecycle toggles; by default only the active assets are on. */
    showActive: boolean;
    showInactive: boolean;
}

/** The address parameters of the filters. `tab`, `start` and `end` belong to others and are left alone. */
const PARAM = {search: 'q', types: 'type', currencies: 'currency', status: 'status'} as const;

/** The toggle pairs other than the default «active only», by the `status` word that writes them. */
const STATUS = {
    all: {showActive: true, showInactive: true},
    inactive: {showActive: false, showInactive: true},
    none: {showActive: false, showInactive: false},
} as const;

export function readAssetListFilters(params: URLSearchParams): AssetListFilters {
    const status = getOptionalQueryParam(params, PARAM.status);
    const toggles = status && Object.hasOwn(STATUS, status) ? STATUS[status as keyof typeof STATUS] : {showActive: true, showInactive: false};
    return {
        search: params.get(PARAM.search) ?? '',
        types: getCsvStringParam(params, PARAM.types) ?? [],
        currencies: getCsvStringParam(params, PARAM.currencies) ?? [],
        ...toggles,
    };
}

/** `currentHref` with the filters written into its query; every other parameter is kept. */
export function withAssetListFilters(currentHref: string, filters: AssetListFilters): URL {
    const url = new URL(currentHref);
    for (const name of Object.values(PARAM)) url.searchParams.delete(name);
    setOptionalQueryParam(url.searchParams, PARAM.search, filters.search);
    setCsvParam(url.searchParams, PARAM.types, filters.types);
    setCsvParam(url.searchParams, PARAM.currencies, filters.currencies);
    const status = Object.entries(STATUS).find(([, toggles]) => toggles.showActive === filters.showActive && toggles.showInactive === filters.showInactive)?.[0];
    setOptionalQueryParam(url.searchParams, PARAM.status, status);
    return url;
}
