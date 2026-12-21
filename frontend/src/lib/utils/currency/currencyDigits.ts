/** CLDR fraction digits of a currency, two for a code `Intl` does not take. */
export function cldrCurrencyDigits(currencyCode: string): number {
    try {
        return new Intl.NumberFormat('en', {style: 'currency', currency: currencyCode}).resolvedOptions().maximumFractionDigits ?? 2;
    } catch {
        return 2;
    }
}
