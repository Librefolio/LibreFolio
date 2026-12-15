/**
 * The WAC chart's tooltips (event markers, income markers, the pointed day) and the figures they write.
 *
 * ECharts calls these when the pointer moves, so the component builds the view at that moment, never before.
 *
 * @module brokers/lots/lotWacTooltips
 */

import {buildTooltipDivider, buildTooltipHeader, buildTooltipRow, buildTooltipTheme} from '$lib/components/charts/echartsTooltipHelpers';
import {safeDecimal, safeNumber} from '$lib/types';
import {uiLocale} from '$lib/stores/app/uiLocale';
import {themed} from '$lib/theme/themePair';
import {LOT_WAC_COLORS} from '$lib/theme/chartTheme';
import {formatAxisDate, formatDayWithWeekday} from '$lib/utils/core/formatAxisDate';
import {escapeHtml} from '$lib/utils/core/escapeHtml';
import {formatExactDecimal, priceFractionDigits} from '$lib/utils/core/formatFixed';
import {formatPercent as sharedFormatPercent} from '$lib/utils/core/formatPercent';
import type {Translate} from '$lib/utils/core/translateOr';
import {formatCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
import {maskableQuantity} from '$lib/utils/privacy/maskable';
import {dayOfAxisValue} from '$lib/utils/stepSeries';
import {eventLabelKind, normalizeZero, scopeBoundaryOf} from './lotChartShared';
import type {LotIncomeKind} from './lotComparisonChartHelpers';
import {formatLotQuantity} from './unifiedLotsTableHelpers';
import type {DisplayMode, EventMarkerDatum, EventStateSnapshot, LotTimelineEventSchema} from './lotWacChartData';
import {eventOpeningValue, LOT_BUBBLE_ZERO_EPS} from './lotWacPriceChartHelpers';
import type {LotWacLabels} from './lotWacLabels';

/** Local mirror of LotComparisonChart's LotIncomeEvent — shape matches the LotIncomeEventSchema DTO. */
export type LotIncomeEvent = {
    type: LotIncomeKind;
    date: string;
    broker_id: number | null;
    /** `null` when the income has no rate to the target currency. */
    amount: string | null;
    lot_ids: number[];
};

/** What a tooltip reads of the chart at the moment it is shown. */
export interface LotWacTooltipView {
    t: Translate;
    labels: LotWacLabels;
    currency: string;
    isDark: boolean;
    displayMode: DisplayMode;
    brokerName: (brokerId: number | null) => string;
    /** Lifts a price per single unit (as events and their snapshots carry it) to the asset's quote scale, the axis' one. */
    scaleUnitPrice: (value: number | null) => number | null;
    eventStateSnapshots: ReadonlyMap<string, EventStateSnapshot>;
}

/** The chart's date labels are exactly the shared axis formatter's with-year
 *  long form; delegating keeps its ~8 call sites untouched. */
export function formatLotDate(value: number | string): string {
    return formatAxisDate(uiLocale(), value, true);
}

/** This chart's numbers are already percentages, hence scale 1 (the default). */
export const formatPercent = (value: number): string => sharedFormatPercent(value);

/** Every quantity this chart renders goes through here; masked under privacy (D5′). The lots' shared formatter, up to
 *  10 decimals (C-97c): `formatExactDecimal` wrote a number through `String()`, so a 10-satoshi lot read `1e-7`. */
function formatQuantityValue(value: number): string {
    return maskableQuantity(formatLotQuantity(Math.abs(value)));
}

function formatSignedQuantityValue(value: number): string {
    const normalized = normalizeZero(value);
    const sign = normalized > 0 ? '+' : normalized < 0 ? '-' : '';
    return `${sign}${formatQuantityValue(normalized)}`;
}

function formatMaybeQuantity(value: number | null): string {
    return value == null ? '—' : formatQuantityValue(value);
}

function formatMaybeMoney(value: number | null, currency: string): string {
    return value == null ? '—' : formatCurrencyAmountPlain(value, currency);
}

/**
 * A price per unit — WAC, market, purchase, sale. Public: a price is not patrimony and the
 * WAC is admissible (product owner, 2026-09-22); the axis already shows these prices, and
 * with quantities masked (D5′) price × quantity rebuilds nothing. Totals keep `formatMaybeMoney`.
 */
function formatMaybePrice(value: number | null, currency: string): string {
    if (value == null) return '—';
    // C-97c: a price under a cent keeps 4 significant digits instead of reading 0.00.
    const {min, max} = priceFractionDigits(value);
    return formatCurrencyAmountPlain(value, currency, {minFraction: min, maxFraction: max, sensitivity: 'public'});
}

/** The label of an event's kind; a transfer leg read at the scope's edge gets its transfer label (J-48). */
function eventKindLabel(kind: LotTimelineEventSchema['kind'] | 'TRANSFER_IN' | 'TRANSFER_OUT', labels: LotWacLabels): string {
    return labels.eventType[kind];
}

function eventQuantityText(event: LotTimelineEventSchema): string | null {
    const quantity = safeDecimal(event.quantity);
    return quantity == null ? null : formatQuantityValue(quantity);
}

export function incomeMarkerColor(isDark: boolean): string {
    return themed(LOT_WAC_COLORS.incomeMarker, isDark);
}

function incomeEventTypeLabel(type: LotIncomeEvent['type'], t: Translate): string {
    return type === 'DIVIDEND' ? t('brokers.lots.incomeMarkerDividend') : type === 'REWARD' ? t('brokers.lots.incomeMarkerReward') : t('brokers.lots.incomeMarkerInterest');
}

export function buildIncomeEventTooltip(event: LotIncomeEvent | null, view: LotWacTooltipView): string {
    if (!event) return '';
    const {t, isDark, currency, brokerName} = view;
    const theme = buildTooltipTheme(isDark);
    const amount = safeDecimal(event.amount);
    const rows = [
        buildTooltipRow(escapeHtml(t('brokers.lots.incomeMarkerType')), escapeHtml(incomeEventTypeLabel(event.type, t)), incomeMarkerColor(isDark)),
        buildTooltipRow(escapeHtml(t('brokers.lots.incomeMarkerDate')), escapeHtml(formatAxisDate(uiLocale(), event.date))),
        buildTooltipRow(escapeHtml(t('brokers.lots.incomeMarkerBroker')), escapeHtml(brokerName(event.broker_id))),
        buildTooltipRow(escapeHtml(t('brokers.lots.incomeMarkerAmount')), escapeHtml(amount == null ? '—' : formatCurrencyAmountPlain(amount, currency))),
        buildTooltipRow(escapeHtml(t('brokers.lots.incomeMarkerLotCount')), escapeHtml(String(event.lot_ids?.length ?? 0))),
    ];
    return `<div style="font-size:11px;color:${theme.textColor}">${buildTooltipHeader(escapeHtml(incomeEventTypeLabel(event.type, t)), theme.textColor)}${buildTooltipDivider(theme.border)}${rows.join('')}</div>`;
}

function markerTooltipRow(label: string, value: string, color?: string): string {
    return buildTooltipRow(escapeHtml(label), escapeHtml(value), color);
}

function splitRatioText(event: LotTimelineEventSchema): string | null {
    const ratio = safeDecimal(event.ratio);
    return ratio == null ? null : `${formatExactDecimal(ratio, {minFrac: 0, maxFrac: 8})}:1`;
}

function saleHeaderLabel(snapshot: EventStateSnapshot | null, labels: LotWacLabels): string {
    if (snapshot?.quantityAfter == null) return labels.eventType.SELL;
    return Math.abs(snapshot.quantityAfter) <= LOT_BUBBLE_ZERO_EPS ? labels.completeSale : labels.partialSale;
}

function quantityEffectText(event: LotTimelineEventSchema, snapshot: EventStateSnapshot | null): string {
    if (snapshot?.quantityBefore != null && snapshot.quantityAfter != null) {
        const delta = snapshot.quantityAfter - snapshot.quantityBefore;
        return `${formatSignedQuantityValue(delta)} (${formatQuantityValue(snapshot.quantityBefore)} → ${formatQuantityValue(snapshot.quantityAfter)})`;
    }

    const quantity = safeDecimal(event.quantity);
    if (quantity == null) return '—';
    const sign = event.kind === 'ADJUSTMENT_OUT' ? -1 : 1;
    return formatSignedQuantityValue(sign * Math.abs(quantity));
}

function transferIntervalText(datum: EventMarkerDatum): string {
    const departDate = datum.event.kind === 'TRANSFER_ARRIVE' ? datum.transferDepartDate : datum.date;
    const arriveDate = datum.event.kind === 'TRANSFER_DEPART' ? datum.transferArriveDate : datum.date;
    if (departDate != null && arriveDate != null && departDate !== arriveDate) {
        return `${formatLotDate(departDate)} → ${formatLotDate(arriveDate)}`;
    }
    return formatLotDate(datum.date);
}

function markerHeaderLabel(event: LotTimelineEventSchema, snapshot: EventStateSnapshot | null, labels: LotWacLabels): string {
    if (event.kind === 'SELL') return saleHeaderLabel(snapshot, labels);
    if (event.kind === 'SPLIT') {
        const ratio = splitRatioText(event);
        return ratio == null ? eventKindLabel(event.kind, labels) : `${eventKindLabel(event.kind, labels)} ${ratio}`;
    }
    return eventKindLabel(eventLabelKind(event), labels);
}

export function buildMarkerTooltip(datum: EventMarkerDatum | null, view: LotWacTooltipView): string {
    if (!datum) return '';

    const {labels, currency, isDark, brokerName, scaleUnitPrice, eventStateSnapshots} = view;
    const theme = buildTooltipTheme(isDark);
    const event = datum.event;
    const snapshot = eventStateSnapshots.get(datum.id) ?? null;
    const rows: string[] = [];

    if (event.kind === 'BUY') {
        const quantity = safeDecimal(event.quantity);
        const unitPrice = safeDecimal(event.unit_price);
        // The backend's opening value, never quantity × price (V11).
        const openingValue = eventOpeningValue(event);
        rows.push(markerTooltipRow(labels.quantity, quantity == null ? '—' : formatQuantityValue(quantity)));
        rows.push(markerTooltipRow(labels.unitPrice, formatMaybePrice(scaleUnitPrice(unitPrice), currency)));
        rows.push(markerTooltipRow(labels.openingValue, formatMaybeMoney(openingValue, currency)));
        rows.push(markerTooltipRow(labels.broker, brokerName(safeNumber(event.broker_id))));
    } else if (event.kind === 'SELL') {
        const quantity = safeDecimal(event.quantity);
        const salePrice = safeDecimal(event.close_unit_price ?? event.unit_price);
        const proceeds = safeDecimal(event.proceeds);
        const realizedPnl = safeDecimal(event.realized_pnl);
        const residualQuantity = snapshot?.quantityAfter ?? null;
        rows.push(markerTooltipRow(labels.quantitySold, quantity == null ? '—' : formatQuantityValue(quantity)));
        if (residualQuantity != null && Math.abs(residualQuantity) > LOT_BUBBLE_ZERO_EPS) {
            rows.push(markerTooltipRow(labels.residualQuantity, formatQuantityValue(residualQuantity)));
        }
        rows.push(markerTooltipRow(labels.salePrice, formatMaybePrice(scaleUnitPrice(salePrice), currency)));
        rows.push(markerTooltipRow(labels.proceeds, formatMaybeMoney(proceeds, currency)));
        rows.push(markerTooltipRow(labels.realizedPnl, formatMaybeMoney(realizedPnl, currency)));
    } else if (event.kind === 'TRANSFER_DEPART' || event.kind === 'TRANSFER_ARRIVE') {
        const sourceBrokerId = safeNumber(event.source_broker_id);
        const destinationBrokerId = safeNumber(event.destination_broker_id);
        rows.push(markerTooltipRow(labels.from, brokerName(sourceBrokerId)));
        rows.push(markerTooltipRow(labels.to, brokerName(destinationBrokerId)));
        rows.push(markerTooltipRow(labels.quantity, eventQuantityText(event) ?? '—'));
        rows.push(markerTooltipRow(labels.transitInterval, transferIntervalText(datum)));
    } else if (event.kind === 'ADJUSTMENT_IN' || event.kind === 'ADJUSTMENT_OUT') {
        // A transfer leg read at the scope's edge is no adjustment: its header already names it (J-48).
        if (scopeBoundaryOf(event) == null) rows.push(markerTooltipRow(labels.adjustmentType, eventKindLabel(event.kind, labels)));
        rows.push(markerTooltipRow(labels.eventDate, formatLotDate(event.date)));
        rows.push(markerTooltipRow(labels.quantity, eventQuantityText(event) ?? '—'));
        rows.push(markerTooltipRow(labels.quantityEffect, quantityEffectText(event, snapshot)));
    } else if (event.kind === 'SPLIT') {
        const ratio = safeDecimal(event.ratio);
        const fallbackAfterQuantity = safeDecimal(event.quantity);
        const previousQuantity = snapshot?.quantityBefore ?? (ratio != null && ratio !== 0 && fallbackAfterQuantity != null ? Math.abs(fallbackAfterQuantity) / ratio : null);
        const nextQuantity = snapshot?.quantityAfter ?? (previousQuantity != null && ratio != null ? previousQuantity * ratio : fallbackAfterQuantity == null ? null : Math.abs(fallbackAfterQuantity));
        const previousPrice = snapshot?.unitPriceBefore ?? null;
        const nextPrice = snapshot?.unitPriceAfter ?? (previousPrice != null && ratio != null && ratio !== 0 ? previousPrice / ratio : null);
        rows.push(markerTooltipRow(labels.previousQuantity, formatMaybeQuantity(previousQuantity)));
        rows.push(markerTooltipRow(labels.nextQuantity, formatMaybeQuantity(nextQuantity)));
        rows.push(markerTooltipRow(labels.previousPrice, formatMaybePrice(scaleUnitPrice(previousPrice), currency)));
        rows.push(markerTooltipRow(labels.nextPrice, formatMaybePrice(scaleUnitPrice(nextPrice), currency)));
        rows.push(markerTooltipRow(labels.totalCost, labels.unchanged));
    }

    const header = `${markerHeaderLabel(event, snapshot, labels)} · ${formatDayWithWeekday(datum.date)}`;
    return `<div style="font-size:11px;color:${theme.textColor}">${buildTooltipHeader(escapeHtml(header), theme.textColor)}${buildTooltipDivider(theme.border)}${rows.join('')}</div>`;
}

export function buildAxisTooltip(params: any[], view: LotWacTooltipView): string {
    const {currency, isDark, displayMode} = view;
    const theme = buildTooltipTheme(isDark);
    const markerParams = params.filter((param) => param?.seriesType === 'scatter' && param?.data?.meta);
    if (markerParams.length === 1) {
        return buildMarkerTooltip((markerParams[0].data.meta as EventMarkerDatum | undefined) ?? null, view);
    }

    const rawDate: number | string = params[0]?.axisValue ?? params[0]?.value?.[0] ?? '';
    const rows = params
        .filter((param) => param?.seriesType !== 'scatter')
        .map((param) => {
            const rawValue = Array.isArray(param.value) ? param.value[1] : param.value;
            if (rawValue == null || rawValue === '') return null;
            const value = Number(rawValue);
            if (!Number.isFinite(value)) return null;
            // The line series are WAC and market price, both per unit: public, like the axis beside them.
            const formatted = displayMode === 'absolute' ? formatCurrencyAmountPlain(value, currency, {sensitivity: 'public'}) : formatPercent(value);
            return buildTooltipRow(escapeHtml(String(param.seriesName ?? '')), escapeHtml(formatted), typeof param.color === 'string' ? param.color : undefined);
        })
        .filter((row): row is string => row != null);

    if (rows.length === 0) return '';
    const day = typeof rawDate === 'number' ? dayOfAxisValue(rawDate) : String(rawDate).slice(0, 10);
    return `<div style="font-size:11px;color:${theme.textColor}">${buildTooltipHeader(escapeHtml(formatDayWithWeekday(rawDate)), theme.textColor, {from: day, to: day})}${buildTooltipDivider(theme.border)}${rows.join('')}</div>`;
}
