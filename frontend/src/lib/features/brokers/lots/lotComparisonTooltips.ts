/**
 * The comparison chart's tooltips: the shared one of each mode, the income marker's, and the header of a bucket.
 *
 * @module brokers/lots/lotComparisonTooltips
 */

import {bucketSpanUpTo, formatMonthLabel} from '$lib/components/charts/priceChartHelpers';
import {buildTooltipDivider, buildTooltipHeader, buildTooltipRow, buildTooltipTheme} from '$lib/components/charts/echartsTooltipHelpers';
import {CHART_GAIN_LOSS, LOT_COMPARISON_COLORS} from '$lib/theme/chartTheme';
import {themed} from '$lib/theme/themePair';
import {escapeHtml} from '$lib/utils/core/escapeHtml';
import {formatAxisDate, formatDayWithWeekday} from '$lib/utils/core/formatAxisDate';
import {formatPercent} from '$lib/utils/core/formatPercent';
import {formatCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
import {dayOfAxisValue} from '$lib/utils/stepSeries';
import {findPointAtOrBefore, lotColor as sharedLotColor, lotIdFromSeriesId, parseTimeMs, pointKey, seriesValue, tooltipBucketInfo, tooltipRawDate, tooltipTimestamp, tooltipXValue, type AggregateNetPoint} from './lotComparisonChartHelpers';
import {drawnNetPoints, netLineValue, returnValueForLotAt, type LotComparisonView} from './lotComparisonData';
import {buildIncomeEventTooltip as buildSharedIncomeEventTooltip, LOT_INCOME_MARKER_SERIES_ID, type LotIncomeEvent} from './lotIncomeMarkers';
import type {LotTranslate} from './lotChartShared';
import {AGGREGATE_NET_VALUE_SERIES_ID, aggregateReturnColor, AXIS_TRIGGER_ANCHOR_ID, PER_LOT_HOVER_DOTS_ID, returnSeriesName} from './lotComparisonSeries';

function returnTooltipLotId(param: any, view: LotComparisonView): number | null {
    const {visibleLots} = view;
    const fromId = lotIdFromSeriesId(param, 'return-');
    if (fromId != null) return fromId;
    const name = String(param?.seriesName ?? '');
    return visibleLots.find((lot) => lot.label === name || name === returnSeriesName(lot.label, view))?.lotId ?? null;
}

function isInternalTooltipSeries(param: any): boolean {
    const id = String(param?.seriesId ?? '');
    return id === AXIS_TRIGGER_ANCHOR_ID || id === PER_LOT_HOVER_DOTS_ID || id === LOT_INCOME_MARKER_SERIES_ID;
}

function buildTooltipBucketHeader(params: any[], fallbackDate: number | string, theme: ReturnType<typeof buildTooltipTheme>, t: LotTranslate): string {
    const bucket = tooltipBucketInfo(params);
    if (!bucket || bucket.resolution === 'daily') {
        const day = typeof fallbackDate === 'number' ? dayOfAxisValue(fallbackDate) : fallbackDate.slice(0, 10);
        return buildTooltipHeader(escapeHtml(formatDayWithWeekday(fallbackDate)), theme.textColor, {from: day, to: day});
    }

    // The point stands for its bucket up to its own day, the last one with data: the period still running ends there.
    const span = bucketSpanUpTo(bucket.date, bucket);
    const contextLine = `<div style="font-size:10px;color:${theme.mutedColor};margin-bottom:4px">${escapeHtml(t('chart.tooltip.valueAt', {values: {date: formatAxisDate(undefined, span.bucketEnd, true)}}))}</div>`;
    if (bucket.resolution === 'weekly') {
        const label = t('chart.tooltip.weekRange', {values: {start: formatAxisDate(undefined, span.bucketStart, true), end: formatAxisDate(undefined, span.bucketEnd, true)}});
        return `${buildTooltipHeader(escapeHtml(label), theme.textColor, {from: span.bucketStart, to: span.bucketEnd})}${contextLine}`;
    }

    const month = formatMonthLabel(span.bucketEnd);
    const label = t('chart.tooltip.monthLabel', {values: {month}});
    return `${buildTooltipHeader(escapeHtml(label), theme.textColor, {from: span.bucketStart, to: span.bucketEnd})}${contextLine}`;
}

export function buildIncomeEventTooltip(event: LotIncomeEvent | null, view: LotComparisonView): string {
    const {labels, isDark, currency, brokerName} = view;
    return buildSharedIncomeEventTooltip(event, {
        labels: labels.income,
        isDark,
        currency,
        brokerName,
    });
}

function returnDisplayValue(value: number, view: LotComparisonView): string {
    const {returnUnit, currency} = view;
    return returnUnit === 'pct' ? formatPercent(value) : formatCurrencyAmountPlain(value, currency, {showSign: true});
}

function buildReturnIndividualTooltipRows(timestampMs: number, excludedLotIds: ReadonlySet<number>, view: LotComparisonView): string[] {
    const {labels: modeLabels, isDark, returnUnit, activeReturnLotsWithData, returnPctUndefinedLots} = view;
    const lotColor = (lotId: number): string => sharedLotColor(lotId, isDark);
    const rows = activeReturnLotsWithData
        .map((lot) => {
            if (excludedLotIds.has(lot.lotId)) return null;
            const value = returnValueForLotAt(lot.lotId, timestampMs, view);
            // A lot whose cost is not known has no gain to draw (EX-L1): its row says why, as in the table.
            if (value == null && lot.costBasis === 'UNKNOWN') return buildTooltipRow(escapeHtml(lot.label), escapeHtml(modeLabels.costUnknown), themed(LOT_COMPARISON_COLORS.undefinedReturn, isDark));
            if (value == null) return null;
            return buildTooltipRow(escapeHtml(lot.label), escapeHtml(returnDisplayValue(value, view)), lotColor(lot.lotId));
        })
        .filter((row): row is string => row != null);

    if (returnUnit === 'pct') {
        for (const lot of returnPctUndefinedLots) {
            if (excludedLotIds.has(lot.lotId)) continue;
            const reason = lot.costBasis === 'FREE_REWARD' ? modeLabels.freeRewardNoReturn : lot.costBasis === 'UNKNOWN' ? modeLabels.costUnknown : modeLabels.returnPctUndefined;
            rows.push(buildTooltipRow(escapeHtml(lot.label), escapeHtml(reason), themed(LOT_COMPARISON_COLORS.undefinedReturn, isDark)));
        }
    }

    return rows;
}

/** The fees and the taxes of a net point, taken off so with their sign, and never in percent; a cost there is not has no row. */
function buildCostTooltipRows(point: AggregateNetPoint, view: LotComparisonView): string[] {
    const {labels: modeLabels, currency} = view;
    return [
        {label: modeLabels.allocatedFees, amount: point.fees},
        {label: modeLabels.allocatedTaxes, amount: point.taxes},
    ]
        .filter(({amount}) => amount !== 0)
        .map(({label, amount}) => buildTooltipRow(escapeHtml(label), escapeHtml(amount == null ? '—' : formatCurrencyAmountPlain(-amount, currency, {showSign: true}))));
}

function buildAggregateReturnTooltipRows(timestampMs: number, view: LotComparisonView): string[] {
    const {labels: modeLabels, isDark, returnUnit, showAggregateReturn, aggregateReturnPoints} = view;
    if (!showAggregateReturn) return [];
    const point = findPointAtOrBefore(aggregateReturnPoints, timestampMs);
    if (!point) return [];
    const rawValue = returnUnit === 'pct' ? (point.totalReturn == null ? null : point.totalReturn * 100) : point.pnlWithIncome;
    if (rawValue == null) return [];
    const value = returnDisplayValue(rawValue, view);
    const rows = [buildTooltipRow(escapeHtml(modeLabels.aggregateReturn), escapeHtml(value), aggregateReturnColor(isDark))];
    // The free rewards are out of the percentage (EX-L1): their gain, in money, beside it.
    if (returnUnit === 'pct' && point.freeRewardGain != null) {
        rows.push(buildTooltipRow(escapeHtml(modeLabels.freeRewardGain), escapeHtml(formatCurrencyAmountPlain(point.freeRewardGain, view.currency, {showSign: true})), aggregateReturnColor(isDark)));
    }
    const netPoint = findPointAtOrBefore(drawnNetPoints(view), timestampMs);
    if (netPoint) {
        const net = netLineValue(netPoint, view);
        rows.push(...buildCostTooltipRows(netPoint, view), buildTooltipRow(escapeHtml(modeLabels.aggregateNetReturn), escapeHtml(net == null ? '—' : returnDisplayValue(net, view)), aggregateReturnColor(isDark)));
    }
    return rows;
}

/** The rows of the net line on values: what its day costs, then the net value in full; «—» on a day it is unknown. */
function buildNetValueTooltipRows(param: any, view: LotComparisonView): string[] {
    const day = parseTimeMs(Array.isArray(param?.value) ? param.value[0] : null);
    const point = day == null ? null : findPointAtOrBefore(drawnNetPoints(view), day);
    if (!point) return [];
    const net = point.netValue == null ? '—' : formatCurrencyAmountPlain(point.netValue, view.currency);
    return [...buildCostTooltipRows(point, view), buildTooltipRow(escapeHtml(view.labels.aggregateNetValue), escapeHtml(net), typeof param.color === 'string' ? param.color : undefined)];
}

export function buildValueTooltip(params: any[], view: LotComparisonView): string {
    const {t, isDark, currency} = view;
    if (params.length === 0) return '';
    const theme = buildTooltipTheme(isDark);
    const rawDate = tooltipRawDate(params);
    const realParams = params.filter((param) => !isInternalTooltipSeries(param));
    const axisRows = realParams.flatMap((param) => {
        if (param.seriesId === AGGREGATE_NET_VALUE_SERIES_ID) return buildNetValueTooltipRows(param, view);
        const value = seriesValue(param);
        if (value == null) return [];
        return buildTooltipRow(escapeHtml(String(param.seriesName ?? '')), escapeHtml(formatCurrencyAmountPlain(value, currency)), typeof param.color === 'string' ? param.color : undefined);
    });

    if (axisRows.length === 0) return '';
    return `<div style="font-size:11px;color:${theme.textColor}">${buildTooltipBucketHeader(params, rawDate, theme, t)}${buildTooltipDivider(theme.border)}${axisRows.join('')}</div>`;
}

export function buildReturnTooltip(params: any[], view: LotComparisonView): string {
    const {t, labels: modeLabels, isDark, currency, returnUnit, visibleLots, returnPointsByLotId, valuePointsByLotId, valuePointByLotDate} = view;
    const lotColor = (lotId: number): string => sharedLotColor(lotId, isDark);
    if (params.length === 0) return '';
    const theme = buildTooltipTheme(isDark);
    const rawDate = tooltipRawDate(params);
    const timestamp = tooltipTimestamp(params);
    const realParams = params.filter((param) => !isInternalTooltipSeries(param));
    const excludedLotIds = new Set(realParams.map((param) => returnTooltipLotId(param, view)).filter((lotId): lotId is number => lotId != null));
    const blocks = realParams
        .map((param) => {
            const lotId = returnTooltipLotId(param, view);
            const lot = lotId == null ? null : visibleLots.find((item) => item.lotId === lotId);
            if (!lot) return null;
            const value = seriesValue(param);
            if (value == null) return null;
            const paramTimestamp = parseTimeMs(tooltipXValue(param));
            if (paramTimestamp == null) return null;

            const color = typeof param.color === 'string' ? param.color : lotColor(lot.lotId);
            const returnPoint = findPointAtOrBefore(returnPointsByLotId.get(lot.lotId) ?? [], paramTimestamp);
            const valuePoint = findPointAtOrBefore(valuePointsByLotId.get(lot.lotId) ?? [], paramTimestamp);
            if (returnUnit === 'pct' && (!returnPoint || returnPoint.totalReturnPct == null)) return null;
            if (returnUnit === 'abs' && !valuePoint) return null;

            const pointDate = (returnUnit === 'pct' ? returnPoint?.date : valuePoint?.date) ?? String(tooltipXValue(param));
            const exactValuePoint = valuePointByLotDate.get(pointKey(lot.lotId, pointDate)) ?? valuePoint;
            const headlineLabel = returnUnit === 'pct' ? modeLabels.totalReturn : modeLabels.totalPnl;
            const headlineValue = returnDisplayValue(value, view);
            const rows: string[] = [buildTooltipRow(escapeHtml(headlineLabel), escapeHtml(headlineValue), color)];

            if (returnPoint?.relativeReturnPct != null) {
                rows.push(buildTooltipRow(escapeHtml(modeLabels.openReturn), escapeHtml(formatPercent(returnPoint.relativeReturnPct))));
            }
            if (exactValuePoint) {
                rows.push(buildTooltipRow(escapeHtml(modeLabels.residualValue), escapeHtml(formatCurrencyAmountPlain(exactValuePoint.openValue, currency))));
                rows.push(buildTooltipRow(escapeHtml(modeLabels.saleProceeds), escapeHtml(formatCurrencyAmountPlain(exactValuePoint.proceeds, currency))));
                const fifoPnl = exactValuePoint.pnl;
                // A lot whose cost is not known has no P&L (EX-L1): «—», never a 0.
                rows.push(
                    buildTooltipRow(
                        escapeHtml(modeLabels.fifoPnl),
                        fifoPnl == null ? escapeHtml('—') : `<span style="color:${fifoPnl >= 0 ? themed(CHART_GAIN_LOSS.portfolio.gain, isDark) : themed(CHART_GAIN_LOSS.portfolio.loss, isDark)}">${escapeHtml(formatCurrencyAmountPlain(fifoPnl, currency, {showSign: true}))}</span>`,
                    ),
                );
            }

            return `${buildTooltipHeader(escapeHtml(`${lot.label} · ${formatDayWithWeekday(pointDate)}`), theme.textColor)}${rows.join('')}`;
        })
        .filter((block): block is string => block != null);
    const aggregateRows = timestamp == null ? [] : buildAggregateReturnTooltipRows(timestamp, view);
    const individualRows = timestamp == null ? [] : buildReturnIndividualTooltipRows(timestamp, excludedLotIds, view);
    const tooltipBlocks = [...(aggregateRows.length > 0 ? [aggregateRows.join('')] : []), ...blocks, ...(individualRows.length > 0 ? [individualRows.join('')] : [])];

    if (tooltipBlocks.length === 0) return '';
    return `<div style="font-size:11px;color:${theme.textColor}">${buildTooltipBucketHeader(params, rawDate, theme, t)}${buildTooltipDivider(theme.border)}${tooltipBlocks.join(buildTooltipDivider(theme.border))}</div>`;
}
