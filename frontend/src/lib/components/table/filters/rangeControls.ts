/**
 * What the range editors of DataTableColumnFilter share: the linear scale of a 0–100 slider pair (the number
 * filter and each row of the currency stack), the snap threshold of every slider, and the caret that follows
 * a swapped bound.
 */
import {tick} from 'svelte';
import {uiLocale} from '$lib/stores/app/uiLocale';
import {formatCompactNumber} from '$lib/utils/core/formatFixed';

/**
 * Snap threshold: if the slider position is within this many units (out of 0–100) of an extreme, snap to the
 * exact boundary. This avoids rounding artifacts at the edges where the user clearly intends "min" or "max".
 */
export const SLIDER_SNAP = 3;

/** Position (0-100) of a value on a linear scale from `min` to `max`. */
export function linearSliderPos(value: number, min: number, max: number): number {
    if (max <= min) return 0;
    return Math.round(((value - min) / (max - min)) * 100);
}

/** Value at a position (0-100) of a linear scale, rounded to a precision that suits the size of the range. */
export function linearSliderValue(pos: number, min: number, max: number, integer = false): number {
    const raw = min + (pos / 100) * (max - min);
    // Integer columns always round to int
    if (integer) return Math.round(raw);
    // Round to reasonable precision based on range magnitude
    const range = max - min;
    if (range < 1) return Math.round(raw * 100000) / 100000;
    if (range < 10) return Math.round(raw * 1000) / 1000;
    if (range < 100) return Math.round(raw * 100) / 100;
    if (range < 1000) return Math.round(raw * 10) / 10;
    return Math.round(raw);
}

/**
 * A slider label, and the bounds a currency row of the filter shows. From a thousand on, the language's compact form
 * (FS-B9, «12.345K», «1,2 Mln») of the whole value with every digit: no decimals, as before, and as on the axes (D18)
 * two labels of a narrow range never read the same («1.01K», «1.02K»).
 */
export function formatSliderNumber(v: number): string {
    if (Math.abs(v) >= 1000) return formatCompactNumber(Math.round(v));
    if (Math.abs(v) >= 1) return v.toLocaleString(uiLocale(), {maximumFractionDigits: 2});
    return v.toLocaleString(uiLocale(), {minimumSignificantDigits: 3, maximumSignificantDigits: 3});
}

/**
 * Sends the caret after the value when a swap moved it to the other field, so the number the user is working
 * on stays under their cursor instead of being left behind in the box it just vacated.
 */
export async function followSwap(el: HTMLInputElement | null): Promise<void> {
    await tick();
    el?.focus();
    el?.select();
}
