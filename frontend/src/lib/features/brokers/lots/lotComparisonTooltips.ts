/**
 * The comparison chart's tooltips: the shared one of each mode, the income marker's, and the header of a bucket.
 *
 * @module brokers/lots/lotComparisonTooltips
 */

import {bucketSpanUpTo, formatMonthLabel} from '$lib/components/charts/priceChartHelpers';
import {buildTooltipDivider, buildTooltipHeader, buildTooltipRow, buildTooltipTheme} from '$lib/components/charts/echartsTooltipHelpers';
import {safeDecimal} from '$lib/types';
import {CHART_GAIN_LOSS, LOT_COMPARISON_COLORS} from '$lib/theme/chartTheme';
import {themed} from '$lib/theme/themePair';
import {escapeHtml} from '$lib/utils/core/escapeHtml';
import {formatAxisDate, formatDayWithWeekday} from '$lib/utils/core/formatAxisDate';
import {formatPercent as sharedFormatPercent} from '$lib/utils/core/formatPercent';
import {formatCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
import {dayOfAxisValue} from '$lib/utils/stepSeries';
import {findPointAtOrBefore, incomeEventColor as sharedIncomeEventColor, lotColor as sharedLotColor, lotIdFromSeriesId, parseTimeMs, pointKey, seriesValue, tooltipBucketInfo, tooltipRawDate, tooltipTimestamp, tooltipXValue} from './lotComparisonChartHelpers';
import {returnValueForLotAt, type LotComparisonView, type LotIncomeEvent} from './lotComparisonData';
import type {Translate} from './lotComparisonLabels';
import {aggregateReturnColor, AXIS_TRIGGER_ANCHOR_ID, LOT_INCOME_MARKER_SERIES_ID, PER_LOT_HOVER_DOTS_ID, returnSeriesName} from './lotComparisonSeries';

/** This chart's numbers are already percentages, hence scale 1 (the default). */
const formatPercent = (value: number): string => sharedFormatPercent(value);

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

function buildTooltipBucketHeader(params: any[], fallbackDate: number | string, theme: ReturnType<typeof buildTooltipTheme>, t: Translate): string {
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

function incomeEventTypeLabel(type: LotIncomeEvent['type'], view: LotComparisonView): string {
    const {labels: modeLabels} = view;
    return type === 'DIVIDEND' ? modeLabels.incomeDividend : type === 'REWARD' ? modeLabels.incomeReward : modeLabels.incomeInterest;
}

/** A distribution's total; «—» when it has no rate to the target currency. */
function formatIncomeEventAmount(amount: string | null, currency: string): string {
    const parsed = safeDecimal(amount);
    return parsed == null ? '—' : formatCurrencyAmountPlain(parsed, currency, {showSign: true});
}

export function buildIncomeEventTooltip(event: LotIncomeEvent | null, view: LotComparisonView): string {
    const {labels: modeLabels, isDark, currency, brokerName} = view;
    const incomeEventColor = (type: LotIncomeEvent['type']): string => sharedIncomeEventColor(type, isDark);
    if (!event) return '';
    const theme = buildTooltipTheme(isDark);
    const rows = [
        buildTooltipRow(escapeHtml(modeLabels.incomeType), escapeHtml(incomeEventTypeLabel(event.type, view)), incomeEventColor(event.type)),
        buildTooltipRow(escapeHtml(modeLabels.incomeDate), escapeHtml(formatAxisDate(undefined, event.date, true))),
        buildTooltipRow(escapeHtml(modeLabels.incomeBroker), escapeHtml(brokerName(event.broker_id))),
        buildTooltipRow(escapeHtml(modeLabels.incomeAmount), escapeHtml(formatIncomeEventAmount(event.amount, currency))),
        buildTooltipRow(escapeHtml(modeLabels.incomeLotCount), escapeHtml(String(event.lot_ids?.length ?? 0))),
    ];
    return `<div style="font-size:11px;color:${theme.textColor}">${buildTooltipHeader(escapeHtml(incomeEventTypeLabel(event.type, view)), theme.textColor)}${buildTooltipDivider(theme.border)}${rows.join('')}</div>`;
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
            if (value == null) return null;
            return buildTooltipRow(escapeHtml(lot.label), escapeHtml(returnDisplayValue(value, view)), lotColor(lot.lotId));
        })
        .filter((row): row is string => row != null);

    if (returnUnit === 'pct') {
        for (const lot of returnPctUndefinedLots) {
            if (excludedLotIds.has(lot.lotId)) continue;
            rows.push(buildTooltipRow(escapeHtml(lot.label), escapeHtml(modeLabels.returnPctUndefined), themed(LOT_COMPARISON_COLORS.undefinedReturn, isDark)));
        }
    }

    return rows;
}

function buildAggregateReturnTooltipRows(timestampMs: number, view: LotComparisonView): string[] {
    const {labels: modeLabels, isDark, returnUnit, showAggregateReturn, aggregateReturnPoints} = view;
    if (!showAggregateReturn) return [];
    const point = findPointAtOrBefore(aggregateReturnPoints, timestampMs);
    if (!point) return [];
    const rawValue = returnUnit === 'pct' ? (point.totalReturn == null ? null : point.totalReturn * 100) : point.pnlWithIncome;
    if (rawValue == null) return [];
    const value = returnDisplayValue(rawValue, view);
    return [buildTooltipRow(escapeHtml(modeLabels.aggregateReturn), escapeHtml(value), aggregateReturnColor(isDark))];
}

export function buildValueTooltip(params: any[], view: LotComparisonView): string {
    const {t, isDark, currency} = view;
    if (params.length === 0) return '';
    const theme = buildTooltipTheme(isDark);
    const rawDate = tooltipRawDate(params);
    const realParams = params.filter((param) => !isInternalTooltipSeries(param));
    const axisRows = realParams
        .map((param) => {
            const value = seriesValue(param);
            if (value == null) return null;
            return buildTooltipRow(escapeHtml(String(param.seriesName ?? '')), escapeHtml(formatCurrencyAmountPlain(value, currency)), typeof param.color === 'string' ? param.color : undefined);
        })
        .filter((row): row is string => row != null);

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
            if (returnUnit === 'pct' && (!returnPoint || returnPoint.totalReturn == null)) return null;
            if (returnUnit === 'abs' && !valuePoint) return null;

            const pointDate = (returnUnit === 'pct' ? returnPoint?.date : valuePoint?.date) ?? String(tooltipXValue(param));
            const exactValuePoint = valuePointByLotDate.get(pointKey(lot.lotId, pointDate)) ?? valuePoint;
            const headlineLabel = returnUnit === 'pct' ? modeLabels.totalReturn : modeLabels.totalPnl;
            const headlineValue = returnDisplayValue(value, view);
            const rows: string[] = [buildTooltipRow(escapeHtml(headlineLabel), escapeHtml(headlineValue), color)];

            if (returnPoint?.relativeReturn != null) {
                rows.push(buildTooltipRow(escapeHtml(modeLabels.openReturn), escapeHtml(formatPercent(returnPoint.relativeReturn * 100))));
            }
            if (exactValuePoint) {
                rows.push(buildTooltipRow(escapeHtml(modeLabels.residualValue), escapeHtml(formatCurrencyAmountPlain(exactValuePoint.openValue, currency))));
                rows.push(buildTooltipRow(escapeHtml(modeLabels.saleProceeds), escapeHtml(formatCurrencyAmountPlain(exactValuePoint.proceeds, currency))));
                rows.push(
                    buildTooltipRow(
                        escapeHtml(modeLabels.fifoPnl),
                        `<span style="color:${exactValuePoint.pnl >= 0 ? themed(CHART_GAIN_LOSS.portfolio.gain, isDark) : themed(CHART_GAIN_LOSS.portfolio.loss, isDark)}">${escapeHtml(formatCurrencyAmountPlain(exactValuePoint.pnl, currency, {showSign: true}))}</span>`,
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
