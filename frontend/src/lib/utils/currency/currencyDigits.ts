/** One `Intl.NumberFormat` per code, not one per cell and per animation frame. */
const DIGITS = new Map<string, number>();

/**
 * The decimals of a currency: CLDR's, asked to the browser's `Intl`; two for a code `Intl` does not take. The one
 * place that gives them: every amount the app writes reads it.
 */
export function cldrCurrencyDigits(currencyCode: string): number {
    let digits = DIGITS.get(currencyCode);
    if (digits === undefined) {
        try {
            digits = new Intl.NumberFormat('en', {style: 'currency', currency: currencyCode}).resolvedOptions().maximumFractionDigits ?? 2;
        } catch {
            digits = 2;
        }
        DIGITS.set(currencyCode, digits);
    }
    return digits;
}
