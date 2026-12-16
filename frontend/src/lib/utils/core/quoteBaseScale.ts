/**
 * The scale an asset's `quote_base_quantity` puts on its unit prices: 1 for a share, 100 for a bond quoted per 100
 * nominal. A quote base is a finite number above zero; anything else (missing, zero, negative, `NaN`, `Infinity`, text
 * that is no number) reads as 1, so a caller can always multiply or divide by it. A numeric string is read as its number.
 */
export function quoteBaseScale(raw: unknown): number {
    const value = Number(raw);
    return Number.isFinite(value) && value > 0 ? value : 1;
}
