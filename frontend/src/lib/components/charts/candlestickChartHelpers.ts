/**
 * Pure helpers extracted from CandlestickChart.svelte.
 *
 * CandlestickChart renders on a canvas, but the interesting part is arithmetic it
 * does *before* handing data to ECharts: synthesizing an OHLC quad from a sparse
 * point, applying the percentage transform, formatting prices and volumes, and
 * decoding the tooltip value ECharts hands back. That last one hides a genuine
 * trap (ECharts prepends the category ordinal), so it earns a regression test.
 * None of this needs a DOM, so it lives here and is unit-tested in node.
 *
 * The month label and the bucket span are shared with PriceChartFull — see
 * `./priceChartHelpers` — so they are not duplicated here.
 *
 * @module charts/candlestickChartHelpers
 */

import type {LineDataPoint} from './LineChart.svelte';
import {formatPrice} from '$lib/utils/core/formatFixed';
import {formatPercent} from '$lib/utils/core/formatPercent';
import {changePct} from '$lib/utils/core/changePct';
import {uiLocale} from '$lib/stores/app/uiLocale';

/**
 * Baseline for percentage mode: the first point's open (falling back to its
 * value). Returns 1 when percentage mode is off or the series is empty, so the
 * transform below becomes an identity.
 */
export function computePercentageBase(data: LineDataPoint[], isPercentage: boolean): number {
    return isPercentage && data.length > 0 ? (data[0].open ?? data[0].value) : 1;
}

/**
 * ECharts' empty-value sentinel. MUST be used instead of `null` for a gap in a candlestick series on a category
 * axis — a `null` item crashes `whiskerBoxCommon.getInitialData` during SeriesModel.init (see `toCandlestickPoint`
 * in the Growth chart's series module).
 */
export const ECHARTS_EMPTY_VALUE = '-';

/**
 * Transform a raw value into a percentage delta versus `baseValue` (`changePct`). Passes the value through
 * unchanged when percentage mode is off. `null` in percentage mode when the base is zero: the move from 0 is
 * unknown (N65), never the raw value on a % axis.
 */
export function toPercent(v: number, isPercentage: boolean, baseValue: number): number | null {
    return isPercentage ? changePct(baseValue, v) : v;
}

/**
 * A single ECharts candlestick quad `[open, close, low, high]` (note the
 * ordering — NOT open/high/low/close), with the percentage transform applied to
 * each leg. Generalized out of `buildCandleSeriesData` so any already-complete
 * OHLC source (no synthesis needed) can reuse the exact, tested quad-ordering
 * convention instead of re-deriving it — see GrowthChart.svelte's P&L candles
 * (G1b), which always has a full quad or nothing (never a lone close). `null`
 * when the percentage base is zero: the four legs share it, so none has a defined
 * change and no candle is drawn.
 */
export function buildOhlcQuad(open: number, close: number, low: number, high: number, isPercentage: boolean, baseValue: number): number[] | null {
    const quad = [toPercent(open, isPercentage, baseValue), toPercent(close, isPercentage, baseValue), toPercent(low, isPercentage, baseValue), toPercent(high, isPercentage, baseValue)];
    return quad.every((leg): leg is number => leg !== null) ? quad : null;
}

/**
 * ECharts candlestick data: one `[open, close, low, high]` quad per point, with
 * the percentage transform applied. DB values win; missing fields are
 * synthesized (open borrows the previous close — the first point opens at its own
 * close; high/low default to the open/close envelope). A point whose close and
 * value are both null, or whose percentage base is zero (N65), yields the empty-value
 * sentinel, which ECharts renders as a gap.
 */
export function buildCandleSeriesData(data: LineDataPoint[], isPercentage: boolean, baseValue: number): (number[] | typeof ECHARTS_EMPTY_VALUE)[] {
    return data.map((d, i) => {
        const c = d.close ?? d.value;
        if (c == null) return ECHARTS_EMPTY_VALUE;
        const prevClose = i > 0 ? (data[i - 1].close ?? data[i - 1].value) : c;
        const o = d.open ?? prevClose;
        const h = d.high ?? Math.max(o, c);
        const l = d.low ?? Math.min(o, c);
        return buildOhlcQuad(o, c, l, h, isPercentage, baseValue) ?? ECHARTS_EMPTY_VALUE;
    });
}

/** Whether any point carries a positive volume — gates the lower volume grid. */
export function hasRenderableVolume(data: LineDataPoint[]): boolean {
    return data.some((d) => d.volume != null && d.volume > 0);
}

/**
 * A bar is bullish when its close is at or above its open (open defaulting to the
 * close when absent). Drives the derived green/red bar color — the color is a
 * contract of this rule, not of any particular hex.
 */
export function isBullishBar(d: LineDataPoint): boolean {
    const c = d.close ?? d.value;
    const o = d.open ?? c;
    return c >= o;
}

/**
 * Format a price for the tooltip. Percentage mode → signed two-decimal percent (a
 * zero carries no sign). Absolute mode scales precision to magnitude: ≥100 → 2 dp,
 * ≥1 → 4 dp, otherwise up to 6 dp with trailing zeros trimmed, keeping at least one
 * (0 is "0.0"), and more when 4 significant digits need them, so a price under 0.001
 * does not read as zeros (`formatPrice`, C-97c). Written in the interface locale (M-18).
 */
export function formatCandlePrice(v: number, isPercentage: boolean): string {
    if (isPercentage) return formatPercent(v);
    if (Math.abs(v) >= 100) return formatPrice(v);
    if (Math.abs(v) >= 1) return formatPrice(v, {minDecimals: 4});
    return formatPrice(v, {minDecimals: 1, floorDecimals: 6});
}

/** A volume for the tooltip: the compact form of the interface language with at most two decimals; the axes keep every digit. */
export function formatVolume(vol: number): string {
    return new Intl.NumberFormat(uiLocale(), {notation: 'compact', maximumFractionDigits: 2}).format(vol);
}

/**
 * Decode an ECharts candlestick tooltip value. For a category x-axis ECharts
 * prepends the ordinal index, so the array is either `[index, open, close, low,
 * high]` (5 items) or `[open, close, low, high]` (4 items). Taking the last four
 * is robust to both. Bullish = close ≥ open.
 */
export function parseCandleTooltipValue(value: number[]): {open: number; close: number; low: number; high: number; bullish: boolean} {
    const [open, close, low, high] = value.slice(-4);
    return {open, close, low, high, bullish: close >= open};
}
