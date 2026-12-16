/**
 * The ticks of a value axis (money, or a price): one way to write them for every chart.
 *
 * D18: a tick prints in the compact form of the interface language («1,25K», «2,5 Mln») with exact digits, so two
 * ticks never share a label. A whole amount has no decimals («2K»).
 *
 * D25: with exact digits, a bound a chart computes from its data is not readable (`118,987654321`), because ECharts
 * labels the edge it was given. `hideRawEdgeLabels` keeps the edge and blanks its label.
 *
 * `%` axes are outside both.
 */
import {uiLocale} from '$lib/stores/app/uiLocale';
import {formatFixed} from '$lib/utils/core/formatFixed';
import {maskFormattedNumber} from '$lib/utils/privacy/maskable';

/** A tick of a public figure, such as a unit price. A negative zero prints `0`. */
export function formatAxisNumber(value: number, locale: string | string[] = uiLocale()): string {
    return new Intl.NumberFormat(locale, {notation: 'compact', maximumSignificantDigits: 15}).format(value === 0 ? 0 : value);
}

/**
 * A tick of a price axis (asset price, exchange rate): from a thousand on, the compact form above; below it, two
 * decimals, and up to four under one.
 */
export function formatPriceAxisTick(value: number): string {
    if (Math.abs(value) >= 1000) return formatAxisNumber(value);
    if (Math.abs(value) >= 1) return formatFixed(value, 2);
    return formatFixed(value, 4, {trim: true});
}

/**
 * A tick of an amount the user owns, with no currency on it. Under privacy the sign stays outside the mask, as in D8,
 * and the compact suffix inside it: `•••K` would still say the order of magnitude.
 */
export function formatAxisAmount(value: number, locale: string = uiLocale()): string {
    return maskFormattedNumber(formatAxisNumber(value, locale));
}

export type AxisBound = number | null | ((extent: {min: number; max: number}) => number);

/**
 * The bounds and the label formatter of an axis whose `min` or `max` may be a computed value. Spread `bounds` into
 * the axis and give `formatter` to `axisLabel`: a tick that sits on a given bound gets a blank label, which
 * `containLabel` does not measure either. A bound of 0 is a round tick and keeps its label.
 *
 * Only the keys present in `bounds` come back, so an axis that sets no `min` still sets none.
 */
export function hideRawEdgeLabels<T extends {min?: AxisBound; max?: AxisBound}>(bounds: T, format: (value: number) => string): {bounds: T; formatter: (value: number) => string} {
    const edges: {min?: number | null; max?: number | null} = {};
    const tracked: T = {...bounds};
    for (const side of ['min', 'max'] as const) {
        const bound: AxisBound | undefined = bounds[side];
        if (typeof bound === 'function') tracked[side] = ((extent: {min: number; max: number}) => (edges[side] = bound(extent))) as T[typeof side];
        else edges[side] = bound;
    }
    const formatter = (value: number): string => (value !== 0 && (value === edges.min || value === edges.max) ? '' : format(value));
    return {bounds: tracked, formatter};
}
