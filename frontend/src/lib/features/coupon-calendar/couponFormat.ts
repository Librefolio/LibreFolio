/**
 * couponFormat.ts — how the coupon calendar writes its figures (plan PF, PF-C4). Writing only: every figure is the route's.
 *
 * - An amount per 100 of nominal is a public figure (a bond's own term, the same for every holder): it is never masked.
 * - A rate is a fraction (0.035) written as a percentage (3.5 %).
 */
import {formatPercent} from '$lib/utils/core/formatPercent';
import {uiLocale} from '$lib/stores/app/uiLocale';

/** An amount per 100 of nominal, as the route sends it (`"0.3300"`): two to four decimals, in the interface's language. */
export function formatPer100(per100: string, locale: string = uiLocale()): string {
    const value = Number(per100);
    if (!Number.isFinite(value)) return per100;
    return value.toLocaleString(locale, {minimumFractionDigits: 2, maximumFractionDigits: 4});
}

/** An annual rate sent as a fraction (`"0.035"`), as a percentage: `3.5%`, `3,5 %`. */
export function formatRate(rate: string, locale: string = uiLocale()): string {
    return formatPercent(Number(rate), {scale: 100, signed: false, digits: 3, trim: true, locale});
}
