/**
 * The key of a currency pair (FE-B5): its two codes in alphabetical order, joined by `-`, as the server keeps it.
 * How a text is split into codes, and what it takes, stays with each reader.
 */

/** The codes in alphabetical order, joined by `-`; taken as they are. */
export function joinPairCodes(codes: readonly string[]): string {
    return [...codes].sort().join('-');
}

/**
 * The slug of two currencies, upper case and in alphabetical order.
 *
 * @example
 * createPairSlug('usd', 'EUR') → 'EUR-USD'
 */
export function createPairSlug(base: string, quote: string): string {
    return joinPairCodes([base.toUpperCase(), quote.toUpperCase()]);
}
