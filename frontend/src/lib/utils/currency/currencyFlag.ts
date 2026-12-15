import {getCurrencyInfo} from '$lib/stores/reference/currencyStore';

/** The flag emoji of a currency (a white flag for a code the catalogue does not know). */
export function currencyFlag(code: string): string {
    return getCurrencyInfo(code).flag_emoji;
}
