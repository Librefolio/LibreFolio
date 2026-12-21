/**
 * FX Conversion Helper — the implied rate, the spread and the tooltip data of an FX_CONVERSION pair, on decimal text.
 *
 * @financial-math-exception DEC-4 of release 1.5, the FX_CONVERSION pair's info tooltip: the implied rate, one quotient
 * of the two amounts the user types, and its spread from the market rate already on the page, null without a usable
 * market rate. They change at once while the user types, so they stay in the browser — for the transaction form and the
 * bulk editor only. The import's preview reads the rate the backend's parse computed (`pair_rates`, DF-8h-8).
 * `FxImpliedRateBadge.svelte` draws the chip and this tooltip in all three (H2-4). Both are
 * exact: `|to| / |from|` at 15 significant digits half-even, as the backend's `fx_rates.implied_rate`, never a float.
 *
 * @module features/fx/fxConversionHelper
 */

import type {FxDataPoint} from '$lib/features/fx/fxStoreRegistry';
import {canonicalDecimal} from '$lib/utils/core/exactDecimal';
import {floatDecimalText} from '$lib/utils/core/formatFixed';
import {ratioToSignificantDigits, roundToDecimalPlaces} from '$lib/utils/core/parseDecimalInput';
import {formatExactQuantityPlain} from '$lib/utils/core/quantityHtml';

export interface FxConversionInfo {
    /** `|to| / |from|` as decimal text, 15 significant digits at most. */
    impliedRate: string;
    /** Currency being converted FROM */
    base: string;
    /** Currency being converted TO */
    quote: string;
}

export interface FxSpreadInfo {
    /** implied - market, exact decimal text */
    absolute: string;
    /** (implied - market) / market * 100, decimal text at 15 significant digits */
    percent: string;
}

export interface FxTooltipData {
    impliedRate: string;
    base: string;
    quote: string;
    marketRate: string | null;
    marketDate: string | null;
    staleDays: number | null;
    spread: FxSpreadInfo | null;
}

/** A decimal text as `coefficient × 10^-scale`, or null for a text that is no plain decimal. */
interface Scaled {
    coefficient: bigint;
    scale: number;
}

function scaled(text: string): Scaled | null {
    const canonical = canonicalDecimal(text);
    if (canonical === null) return null;
    const [integer, fraction = ''] = canonical.replace('-', '').split('.');
    const magnitude = BigInt(`${integer}${fraction}`);
    return {coefficient: canonical.startsWith('-') ? -magnitude : magnitude, scale: fraction.length};
}

const abs = (value: bigint): bigint => (value < 0n ? -value : value);

/** `numerator / denominator` at 15 significant digits half-even, signed; null for a zero denominator. */
function quotient(numerator: Scaled, denominator: Scaled): string | null {
    if (denominator.coefficient === 0n) return null;
    const magnitude = ratioToSignificantDigits(abs(numerator.coefficient) * 10n ** BigInt(denominator.scale), abs(denominator.coefficient) * 10n ** BigInt(numerator.scale));
    return magnitude !== '0' && numerator.coefficient < 0n !== denominator.coefficient < 0n ? `-${magnitude}` : magnitude;
}

/** `left - right`, exact. */
function difference(left: Scaled, right: Scaled): Scaled {
    const scale = Math.max(left.scale, right.scale);
    return {coefficient: left.coefficient * 10n ** BigInt(scale - left.scale) - right.coefficient * 10n ** BigInt(scale - right.scale), scale};
}

function decimalText({coefficient, scale}: Scaled): string {
    const digits = abs(coefficient)
        .toString()
        .padStart(scale + 1, '0');
    const text = scale === 0 ? digits : `${digits.slice(0, -scale)}.${digits.slice(-scale)}`;
    return canonicalDecimal(coefficient < 0n ? `-${text}` : text) ?? '0';
}

/**
 * The implied FX rate of two transaction amounts, given as the decimal text the form and the bulk editor hold: `|to| /
 * |from|` at 15 significant digits, half-even (DF-8h-8). Null when an amount is zero or no decimal text, or for one
 * currency.
 */
export function computeFxConversionInfo(amountFrom: string, currencyFrom: string, amountTo: string, currencyTo: string): FxConversionInfo | null {
    if (currencyFrom === currencyTo) return null;
    const from = scaled(amountFrom);
    const to = scaled(amountTo);
    if (from === null || to === null || from.coefficient === 0n || to.coefficient === 0n) return null;
    const impliedRate = quotient({...to, coefficient: abs(to.coefficient)}, {...from, coefficient: abs(from.coefficient)});
    return impliedRate === null ? null : {impliedRate, base: currencyFrom, quote: currencyTo};
}

/**
 * The spread between an implied and a market rate, both decimal text: the difference exact, the percentage at 15
 * significant digits. Null without a usable market rate (zero, negative, not a number): there is nothing to measure
 * against, and a spread of 0 % would read as «converted at the market rate» (DF-6).
 */
export function computeSpread(impliedRate: string, marketRate: string): FxSpreadInfo | null {
    const implied = scaled(impliedRate);
    const market = scaled(marketRate);
    if (implied === null || market === null || market.coefficient <= 0n) return null;
    const delta = difference(implied, market);
    const percent = quotient({coefficient: delta.coefficient * 100n, scale: delta.scale}, market);
    return percent === null ? null : {absolute: decimalText(delta), percent};
}

/** The market rate of an FX point as decimal text, or null when it is no usable rate (zero, negative, not finite). */
function marketRateText(point: FxDataPoint): string | null {
    const rate = point.rate;
    if (typeof rate !== 'number' || !Number.isFinite(rate) || rate <= 0) return null;
    return floatDecimalText(rate);
}

/**
 * Build structured tooltip data from an FX point.
 *
 * @param info - Implied rate info (`computeFxConversionInfo`, or the import's `pair_rates`)
 * @param fxPoint - The market rate of the day (`lookupFxRate`): a point, or null / undefined when there is none yet.
 *   Whether it is still on its way is the caller's to say (`buildFxTooltipHtml`'s `loading`).
 */
export function buildFxTooltipData(info: FxConversionInfo, fxPoint: FxDataPoint | null | undefined): FxTooltipData {
    const marketRate = fxPoint == null ? null : marketRateText(fxPoint);
    if (fxPoint == null || marketRate === null) {
        return {impliedRate: info.impliedRate, base: info.base, quote: info.quote, marketRate: null, marketDate: null, staleDays: null, spread: null};
    }
    return {
        impliedRate: info.impliedRate,
        base: info.base,
        quote: info.quote,
        marketRate,
        marketDate: fxPoint.backwardFillInfo?.actualRateDate ?? null,
        staleDays: fxPoint.backwardFillInfo?.daysBack ?? null,
        spread: computeSpread(info.impliedRate, marketRate),
    };
}

/** A rate or a spread of the tooltip: every digit, in the locale, four decimals at least. */
function rateText(text: string, showSign = false): string {
    return formatExactQuantityPlain(text, {minFraction: 4, showSign});
}

/** The spread's percentage, two decimals rounded on its text, signed. */
function percentText(text: string): string {
    return `${formatExactQuantityPlain(roundToDecimalPlaces(text, 2, 'halfExpand') ?? text, {minFraction: 2, showSign: true})}%`;
}

/**
 * Build tooltip HTML for FX conversion info display, drawn by `FxImpliedRateBadge`. `loading`: the market rate is still
 * being asked for.
 */
export function buildFxTooltipHtml(data: FxTooltipData, t: (key: string, opts?: any) => string, loading = false): string {
    let html = `<div class="space-y-1">`;
    html += `<div><span class="text-lf-muted-on-inverse">${t('transactions.fxInfo.impliedRate')}:</span> <strong>${rateText(data.impliedRate)}</strong></div>`;
    if (data.marketRate != null) {
        html += `<div><span class="text-lf-muted-on-inverse">${t('transactions.fxInfo.marketRate')}:</span> ${rateText(data.marketRate)}`;
        if (data.staleDays != null && data.staleDays > 0) {
            html += ` <span class="text-lf-warning-on-inverse">⚠️ ${t('transactions.fxInfo.stale', {values: {days: data.staleDays}})}</span>`;
        }
        if (data.marketDate) html += ` <span class="text-lf-muted-on-inverse">(${data.marketDate})</span>`;
        html += `</div>`;
        const spreadText = data.spread ? `${rateText(data.spread.absolute, true)} (${percentText(data.spread.percent)})` : '—';
        html += `<div><span class="text-lf-muted-on-inverse">${t('transactions.fxInfo.spread')}:</span> ${spreadText}</div>`;
    } else {
        html += `<div class="text-lf-muted-on-inverse italic">${t(loading ? 'transactions.fxInfo.loading' : 'transactions.fxInfo.marketNotAvailable')}</div>`;
    }
    html += `</div>`;
    return html;
}
