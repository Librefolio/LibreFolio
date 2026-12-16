/**
 * FX Conversion Helper — compute implied rate, spread, and tooltip data
 * for FX_CONVERSION transaction pairs.
 *
 * @financial-math-exception DEC-4 of release 1.5, the FX_CONVERSION pair's info tooltip: the implied rate, one quotient
 * of the two amounts the user types, and its spread from the market rate already on the page, null without a usable
 * market rate. They change at once while the user types, so they stay in the browser.
 *
 * @module utils/fxConversionHelper
 */

import type {FxDataPoint} from '$lib/features/fx/fxStoreRegistry';
import {formatPrice} from '$lib/utils/core/formatFixed';
import {formatPercent} from '$lib/utils/core/formatPercent';

export interface FxConversionInfo {
    impliedRate: number;
    /** Currency being converted FROM */
    base: string;
    /** Currency being converted TO */
    quote: string;
}

export interface FxSpreadInfo {
    /** implied - market */
    absolute: number;
    /** (implied - market) / market * 100 */
    percent: number;
}

export interface FxTooltipData {
    impliedRate: number;
    base: string;
    quote: string;
    marketRate: number | null;
    marketDate: string | null;
    staleDays: number | null;
    spread: FxSpreadInfo | null;
}

/**
 * Compute implied FX rate from two transaction amounts.
 *
 * @param amountFrom - Amount leaving (pass absolute value or signed — abs is taken)
 * @param currencyFrom - Currency of the "from" side
 * @param amountTo - Amount arriving (pass absolute value or signed — abs is taken)
 * @param currencyTo - Currency of the "to" side
 * @returns FxConversionInfo or null if amounts are invalid (zero/missing)
 */
export function computeFxConversionInfo(amountFrom: number, currencyFrom: string, amountTo: number, currencyTo: string): FxConversionInfo | null {
    const absFrom = Math.abs(amountFrom);
    const absTo = Math.abs(amountTo);
    if (absFrom === 0 || absTo === 0) return null;
    if (currencyFrom === currencyTo) return null;
    return {
        impliedRate: absTo / absFrom,
        base: currencyFrom,
        quote: currencyTo,
    };
}

/** A market rate a spread can be measured against: a finite number above zero. */
function isUsableMarketRate(rate: number | null | undefined): rate is number {
    return typeof rate === 'number' && Number.isFinite(rate) && rate > 0;
}

/**
 * Compute spread between implied and market rate.
 *
 * Null without a usable market rate (zero, negative, not a number): there is nothing to measure against, and a spread
 * of 0 % would read as «converted at the market rate» (DF-6).
 */
export function computeSpread(impliedRate: number, marketRate: number): FxSpreadInfo | null {
    if (!isUsableMarketRate(marketRate)) return null;
    const absolute = impliedRate - marketRate;
    return {absolute, percent: (absolute / marketRate) * 100};
}

/**
 * Build structured tooltip data from FxDataPoint (or lack thereof).
 * Handles 3 cases: fresh rate, stale rate, no rate available.
 *
 * @param info - Implied rate info from computeFxConversionInfo
 * @param fxPoint - Result from lookupFxRate: FxDataPoint (has rate), null (pair not configured), undefined (pending/not fetched)
 */
export function buildFxTooltipData(info: FxConversionInfo, fxPoint: FxDataPoint | null | undefined): FxTooltipData {
    if (fxPoint === null || fxPoint === undefined) {
        return {
            impliedRate: info.impliedRate,
            base: info.base,
            quote: info.quote,
            marketRate: null,
            marketDate: null,
            staleDays: null,
            spread: null,
        };
    }
    if (!isUsableMarketRate(fxPoint.rate)) {
        return {
            impliedRate: info.impliedRate,
            base: info.base,
            quote: info.quote,
            marketRate: null,
            marketDate: null,
            staleDays: null,
            spread: null,
        };
    }
    const marketRate = fxPoint.rate;
    const staleDays = fxPoint.backwardFillInfo?.daysBack ?? null;
    const marketDate = fxPoint.backwardFillInfo?.actualRateDate ?? null;
    const spread = computeSpread(info.impliedRate, marketRate);
    return {
        impliedRate: info.impliedRate,
        base: info.base,
        quote: info.quote,
        marketRate,
        marketDate,
        staleDays,
        spread,
    };
}

/**
 * Build tooltip HTML for FX conversion info display, drawn by `FxImpliedRateBadge`. `loading`: the market rate is still
 * being asked for.
 */
export function buildFxTooltipHtml(data: FxTooltipData, t: (key: string, opts?: any) => string, loading = false): string {
    let html = `<div class="space-y-1">`;
    html += `<div><span class="text-lf-muted-on-inverse">${t('transactions.fxInfo.impliedRate')}:</span> <strong>${formatPrice(data.impliedRate, {minDecimals: 4})}</strong></div>`;
    if (data.marketRate != null) {
        html += `<div><span class="text-lf-muted-on-inverse">${t('transactions.fxInfo.marketRate')}:</span> ${formatPrice(data.marketRate, {minDecimals: 4})}`;
        if (data.staleDays != null && data.staleDays > 0) {
            html += ` <span class="text-lf-warning-on-inverse">⚠️ ${t('transactions.fxInfo.stale', {values: {days: data.staleDays}})}</span>`;
        }
        if (data.marketDate) html += ` <span class="text-lf-muted-on-inverse">(${data.marketDate})</span>`;
        html += `</div>`;
        const spreadText = data.spread ? `${formatPrice(data.spread.absolute, {minDecimals: 4, signed: true})} (${formatPercent(data.spread.percent)})` : '—';
        html += `<div><span class="text-lf-muted-on-inverse">${t('transactions.fxInfo.spread')}:</span> ${spreadText}</div>`;
    } else {
        html += `<div class="text-lf-muted-on-inverse italic">${t(loading ? 'transactions.fxInfo.loading' : 'transactions.fxInfo.marketNotAvailable')}</div>`;
    }
    html += `</div>`;
    return html;
}
