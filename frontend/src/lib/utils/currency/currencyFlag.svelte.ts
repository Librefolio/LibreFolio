import {currencyStoreVersion, getCurrencyInfo} from '$lib/stores/reference/currencyStore';

/**
 * How many times the list of currencies has changed, as a state: a store read in a plain function is not tracked, a state is.
 * The subscription lasts as long as the app, like the list itself.
 */
let listVersion = $state(0);
currencyStoreVersion.subscribe((version) => {
    listVersion = version;
});

/**
 * The flag emoji of a currency (a white flag for a code the list does not know).
 *
 * The list may arrive after the component that asks, on a page opened directly. Read in a template, a `$derived` or an
 * `$effect`, the flag is asked again when it does, so a caller never watches `currencyStoreVersion` itself.
 */
export function currencyFlag(code: string): string {
    void listVersion;
    return getCurrencyInfo(code).flag_emoji;
}
