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
import {formatAxisDate, formatDayWithWeekday} from '$lib/utils/core/formatAxisDate';
import {escapeHtml} from '$lib/utils/core/escapeHtml';
import {canonicalDecimal, subtractDecimal} from '$lib/utils/core/exactDecimal';
import {floatDecimalText, formatExactDecimal} from '$lib/utils/core/formatFixed';
import {NO_DECIMAL_CAP} from '$lib/utils/core/parseDecimalInput';
import {formatPercent} from '$lib/utils/core/formatPercent';
import type {Translate} from '$lib/utils/core/translateOr';
import {formatExactCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
import {maskableQuantity, type AmountSensitivity} from '$lib/utils/privacy/maskable';
import {dayOfAxisValue} from '$lib/utils/stepSeries';
import {eventLabelKind, normalizeZero, scopeBoundaryOf} from './lotChartShared';
import {buildIncomeEventTooltip as buildSharedIncomeEventTooltip, buildIncomeMarkerLabels, type LotIncomeEvent} from './lotIncomeMarkers';
import {formatLotQuantity} from './unifiedLotsTableHelpers';
import {eventStateOf, type DisplayMode, type EventMarkerDatum, type EventStateSnapshot, type LotTimelineEventSchema} from './lotWacChartData';
import {eventOpeningValue, LOT_BUBBLE_ZERO_EPS} from './lotWacPriceChartHelpers';
import type {LotWacLabels} from './lotWacLabels';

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
}

/** The chart's date labels are exactly the shared axis formatter's with-year
 *  long form; delegating keeps its ~8 call sites untouched. */
export function formatLotDate(value: number | string): string {
    return formatAxisDate(uiLocale(), value, true);
}

/** Every quantity this chart renders goes through here; masked under privacy (D5′). A tooltip is a detail: the lots'
 *  shared formatter with every digit (DF-8h-4), never `1e-7`. */
function formatQuantityValue(value: number): string {
    return maskableQuantity(formatLotQuantity(Math.abs(value), 'detail'));
}

/** An amount or a price of a tooltip, a detail: every digit of the double's decimal text (DF-8h-3, DF-8h-5). */
function exactAmount(value: number, currency: string, sensitivity: AmountSensitivity, showSign = false): string {
    const text = floatDecimalText(value);
    return text == null ? '—' : formatExactCurrencyAmountPlain(text, currency, {sensitivity, showSign});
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
    return value == null ? '—' : exactAmount(value, currency, 'personal');
}

/**
 * A price per unit — WAC, market, purchase, sale. Public: a price is not patrimony and the
 * WAC is admissible (product owner, 2026-09-22); the axis already shows these prices, and
 * with quantities masked (D5′) price × quantity rebuilds nothing. Totals keep `formatMaybeMoney`.
 */
function formatMaybePrice(value: number | null, currency: string): string {
    return value == null ? '—' : exactAmount(value, currency, 'public');
}

/** The label of an event's kind; a transfer leg read at the scope's edge gets its transfer label (J-48). */
function eventKindLabel(kind: LotTimelineEventSchema['kind'] | 'TRANSFER_IN' | 'TRANSFER_OUT', labels: LotWacLabels): string {
    return labels.eventType[kind];
}

function eventQuantityText(event: LotTimelineEventSchema): string | null {
    const quantity = safeDecimal(event.quantity);
    return quantity == null ? null : formatQuantityValue(quantity);
}

export function buildIncomeEventTooltip(event: LotIncomeEvent | null, view: LotWacTooltipView): string {
    const {t, isDark, currency, brokerName} = view;
    return buildSharedIncomeEventTooltip(event, {
        labels: buildIncomeMarkerLabels(t),
        isDark,
        currency,
        brokerName,
    });
}

function markerTooltipRow(label: string, value: string, color?: string): string {
    return buildTooltipRow(escapeHtml(label), escapeHtml(value), color);
}

/** The split ratio, with every digit the backend keeps (DF-8: a tooltip is a detail): the decimal text as it arrived. */
function splitRatioText(event: LotTimelineEventSchema): string | null {
    const ratio = safeDecimal(event.ratio);
    if (ratio == null) return null;
    const text = typeof event.ratio === 'string' ? event.ratio : floatDecimalText(ratio);
    return text == null ? null : `${formatExactDecimal(text, {minFrac: 0, maxFrac: NO_DECIMAL_CAP})}:1`;
}

function saleHeaderLabel(snapshot: EventStateSnapshot, labels: LotWacLabels): string {
    if (snapshot.quantityAfter == null) return labels.eventType.SELL;
    return Math.abs(snapshot.quantityAfter) <= LOT_BUBBLE_ZERO_EPS ? labels.completeSale : labels.partialSale;
}

/** A quantity as the backend wrote it; anything but a plain decimal string falls back to the double's own text. */
function quantityText(raw: unknown, value: number): string {
    return typeof raw === 'string' && canonicalDecimal(raw) != null ? raw : (floatDecimalText(value) ?? '');
}

/** After − before, subtracted on the decimal texts: on doubles 0.3 − 0.1 wrote 0.19999999999999998 (M2-5). */
function quantityDelta(event: LotTimelineEventSchema, before: number, after: number): number {
    const exact = subtractDecimal(quantityText(event.lot_quantity_after, after), quantityText(event.lot_quantity_before, before));
    return exact == null ? after - before : Number(exact);
}

function quantityEffectText(event: LotTimelineEventSchema, snapshot: EventStateSnapshot): string {
    if (snapshot.quantityBefore != null && snapshot.quantityAfter != null) {
        const delta = quantityDelta(event, snapshot.quantityBefore, snapshot.quantityAfter);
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

function markerHeaderLabel(event: LotTimelineEventSchema, snapshot: EventStateSnapshot, labels: LotWacLabels): string {
    if (event.kind === 'SELL') return saleHeaderLabel(snapshot, labels);
    if (event.kind === 'SPLIT') {
        const ratio = splitRatioText(event);
        return ratio == null ? eventKindLabel(event.kind, labels) : `${eventKindLabel(event.kind, labels)} ${ratio}`;
    }
    return eventKindLabel(eventLabelKind(event), labels);
}

export function buildMarkerTooltip(datum: EventMarkerDatum | null, view: LotWacTooltipView): string {
    if (!datum) return '';

    const {labels, currency, isDark, brokerName, scaleUnitPrice} = view;
    const theme = buildTooltipTheme(isDark);
    const event = datum.event;
    // The state of the lot around the event is the row's own (K7a L8): nothing is replayed here
    const snapshot = eventStateOf(event);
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
        const residualQuantity = snapshot.quantityAfter ?? null;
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
        const previousQuantity = snapshot.quantityBefore;
        const nextQuantity = snapshot.quantityAfter;
        const previousPrice = snapshot.unitPriceBefore;
        const nextPrice = snapshot.unitPriceAfter;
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
            const formatted = displayMode === 'absolute' ? exactAmount(value, currency, 'public') : formatPercent(value);
            return buildTooltipRow(escapeHtml(String(param.seriesName ?? '')), escapeHtml(formatted), typeof param.color === 'string' ? param.color : undefined);
        })
        .filter((row): row is string => row != null);

    if (rows.length === 0) return '';
    const day = typeof rawDate === 'number' ? dayOfAxisValue(rawDate) : String(rawDate).slice(0, 10);
    return `<div style="font-size:11px;color:${theme.textColor}">${buildTooltipHeader(escapeHtml(formatDayWithWeekday(rawDate)), theme.textColor, {from: day, to: day})}${buildTooltipDivider(theme.border)}${rows.join('')}</div>`;
}
