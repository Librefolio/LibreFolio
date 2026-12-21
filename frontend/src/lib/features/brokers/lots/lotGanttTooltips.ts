/**
 * The tooltips of the custody Gantt (a segment's, a marker point's) and the lot's name.
 *
 * @module brokers/lots/lotGanttTooltips
 */

import {buildTooltipDivider, buildTooltipHeader, buildTooltipRow, buildTooltipTheme} from '$lib/components/charts/echartsTooltipHelpers';
import {LOT_GANTT_COLORS} from '$lib/theme/chartTheme';
import {themed} from '$lib/theme/themePair';
import {escapeHtml} from '$lib/utils/core/escapeHtml';
import {formatAxisDate} from '$lib/utils/core/formatAxisDate';
import {formatPercent} from '$lib/utils/core/formatPercent';
import {translateOr} from '$lib/utils/core/translateOr';
import {formatCompactCurrencyAmountPlain, formatCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
import {maskableQuantity, shouldMaskAmount} from '$lib/utils/privacy/maskable';
import {isUnknownOrNonZero, lotNameLabel, type LotTranslate} from './lotChartShared';
import {floatDecimalText} from '$lib/utils/core/formatFixed';
import {firstPresentUnknown, ganttMarkerTooltipBlocks, lotQuantityLine, markerTooltipHtml, parseUnknownNumber, safeUnknownString, signedColorField} from './lotGanttChartHelpers';
import type {EventMarkerDatum, LotModel, RenderedLane, RenderedSegment, SegmentModel} from './lotGanttData';
import {formatLotQuantity} from './unifiedLotsTableHelpers';

/** What a tooltip reads of the chart at the moment it is shown. */
export interface LotGanttTooltipView {
    t: LotTranslate;
    currency: string;
    /** Lifts a price per single unit (as lots and segments carry it) to the asset's quote scale. */
    scaleUnitPrice: (value: number | null) => number | null;
    brokerName: (brokerId: number | null) => string;
    renderedLanes: RenderedLane[];
    segmentModelsByLot: Map<number, SegmentModel[]>;
}

function moneyField(value: unknown, currency: string): string {
    const parsed = parseUnknownNumber(value);
    return parsed == null ? '—' : formatCurrencyAmountPlain(parsed, currency);
}

/**
 * A price per unit — here the lot's opening price. Public, as the price chart, the lots table and the custody modal write
 * it: a price does not say what the user holds (product owner, 22/09/2026). The lot's value and cost stay in
 * `moneyField`, which masks. Written compact, as every table writes a price (DF-8): two decimals, or as many as its first
 * two significant digits need under 1, so a price under a cent never reads 0.00 (C-97c).
 */
function unitPriceField(value: unknown, currency: string): string {
    const parsed = parseUnknownNumber(value);
    const text = parsed == null ? null : floatDecimalText(parsed);
    return text == null ? '—' : formatCompactCurrencyAmountPlain(text, currency, {sensitivity: 'public'});
}

function signedMoneyField(value: unknown, currency: string): string {
    const parsed = parseUnknownNumber(value);
    return parsed == null ? '—' : formatCurrencyAmountPlain(parsed, currency, {showSign: parsed !== 0});
}

function formatSignedPercentField(value: unknown): string {
    const parsed = parseUnknownNumber(value);
    if (parsed == null) return '—';
    return formatPercent(parsed, {scale: 100});
}

function compactStateLabel(lot: LotModel | undefined, openQuantity: number, originalQuantity: number, t: LotTranslate): string {
    if (openQuantity <= 0) return translateOr(t, 'brokers.lots.modal.state.closed', 'Closed');
    if (lot?.states.includes('PARTIALLY_CLOSED') || openQuantity < originalQuantity) return translateOr(t, 'brokers.lots.modal.state.partially_closed', 'Partially closed');
    return translateOr(t, 'brokers.lots.modal.state.open', 'Open');
}

function latestLotEndDate(lotId: number, segmentModelsByLot: Map<number, SegmentModel[]>): string | null {
    const latest = (segmentModelsByLot.get(lotId) ?? []).filter((segment) => segment.endDate != null).sort((a, b) => b.endMs - a.endMs)[0];
    return latest?.endDate ?? null;
}

function segmentBrokerLabel(meta: RenderedSegment, lot: LotModel | undefined, brokerName: LotGanttTooltipView['brokerName']): string {
    if (meta.custodyType === 'IN_TRANSIT') return `${brokerName(meta.sourceBrokerId)} → ${brokerName(meta.destinationBrokerId)}`;
    return brokerName(meta.brokerId ?? lot?.openingBrokerId ?? null);
}

export function buildSegmentTooltip(meta: RenderedSegment, themeDark: boolean, view: LotGanttTooltipView): string {
    const {t, currency, scaleUnitPrice, brokerName, renderedLanes, segmentModelsByLot} = view;
    const formatMoneyField = (value: unknown): string => moneyField(value, currency);
    const formatSignedMoneyField = (value: unknown): string => signedMoneyField(value, currency);
    const theme = buildTooltipTheme(themeDark);
    const lot = renderedLanes.find((lane) => lane.lotId === meta.lotId)?.lot;
    const lotDto = lot?.lot;
    const openingDate = lot?.openingDate || meta.startDate;
    const openQuantity = lot?.openQuantity ?? Math.max(0, meta.isOpen ? meta.quantity : 0);
    const originalQuantity = lot?.originalQuantity ?? Math.max(openQuantity, meta.quantity);
    const isClosedLot = openQuantity <= 0;
    const stateLabel = compactStateLabel(lot, openQuantity, originalQuantity, t);
    const brokerLabel = segmentBrokerLabel(meta, lot, brokerName);
    const valueSource = safeUnknownString(lotDto?.value_source);
    const isEstimatedAtCost = valueSource === 'ESTIMATED_AT_COST';
    const currentValue = firstPresentUnknown(lotDto?.open_value, lotDto?.total_value);
    const valueField = isClosedLot ? lotDto?.original_cost : currentValue;
    const valueLabel = isClosedLot ? translateOr(t, 'brokers.lots.tooltip.initialValue', 'Initial value') : translateOr(t, 'brokers.lots.currentValue', 'Current value');
    const assetIncome = parseUnknownNumber(lotDto?.asset_income);
    const quantityLine = lotQuantityLine(t, {
        closed: isClosedLot,
        open: openQuantity,
        openText: maskableQuantity(formatLotQuantity(openQuantity, 'detail')),
        originalText: maskableQuantity(formatLotQuantity(originalQuantity, 'detail')),
        masked: shouldMaskAmount(),
    });
    const closeDate = isClosedLot ? (latestLotEndDate(meta.lotId, segmentModelsByLot) ?? meta.endDate) : null;
    const footer = isClosedLot ? `${formatAxisDate(undefined, openingDate, true)} → ${closeDate ? formatAxisDate(undefined, closeDate, true) : '…'}` : `${translateOr(t, 'brokers.lots.tooltip.since', 'Since')} ${formatAxisDate(undefined, openingDate, true)}`;
    let html = buildTooltipHeader(escapeHtml(lotNameLabel(openingDate, meta.direction, t)), theme.textColor);
    html += `<div style="margin-top:6px;font-weight:700;color:${theme.textColor}">${escapeHtml(brokerLabel)} · ${escapeHtml(meta.direction)} · ${escapeHtml(stateLabel)}</div>`;
    html += `<div style="margin-top:2px;color:${theme.mutedColor}">${escapeHtml(quantityLine)}</div>`;
    html += buildTooltipDivider(theme.border);
    html += buildTooltipRow(escapeHtml(translateOr(t, 'brokers.lots.openingPriceReference', 'Opening price')), escapeHtml(unitPriceField(scaleUnitPrice(parseUnknownNumber(firstPresentUnknown(lotDto?.opening_unit_price, meta.unitPrice))), currency)));
    if (isEstimatedAtCost && !isClosedLot) {
        const estimatedColor = themed(LOT_GANTT_COLORS.estimatedValue, themeDark);
        const estLabel = `<span style="color:${estimatedColor};font-weight:600">⚠ ${escapeHtml(translateOr(t, 'brokers.lots.estimatedCurrentValue', 'Estimated current value'))}</span>`;
        const estValue = `<span style="color:${estimatedColor}">${escapeHtml(formatMoneyField(valueField))}</span>`;
        html += buildTooltipRow(estLabel, estValue);
    } else {
        html += buildTooltipRow(escapeHtml(valueLabel), escapeHtml(formatMoneyField(valueField)));
    }
    // An amount the API could not value (null) is shown as «—», never hidden as if it were zero.
    if (lotDto != null && isUnknownOrNonZero(assetIncome)) {
        html += buildTooltipRow(escapeHtml(translateOr(t, 'brokers.lots.assetIncome', 'Income')), signedColorField(assetIncome, formatSignedMoneyField, themeDark));
    }
    html += buildTooltipRow(escapeHtml(translateOr(t, 'brokers.lots.totalPnl', 'Total P&L')), signedColorField(lotDto?.total_pnl, formatSignedMoneyField, themeDark));
    html += buildTooltipRow(escapeHtml(translateOr(t, 'brokers.lots.totalReturn', 'Total return')), signedColorField(lotDto?.total_return, formatSignedPercentField, themeDark));
    const allocatedFees = parseUnknownNumber(lotDto?.allocated_fees);
    const allocatedTaxes = parseUnknownNumber(lotDto?.allocated_taxes);
    const showFees = lotDto != null && isUnknownOrNonZero(allocatedFees);
    const showTaxes = lotDto != null && isUnknownOrNonZero(allocatedTaxes);
    if (showFees || showTaxes) {
        const costColor = themed(LOT_GANTT_COLORS.cost, themeDark);
        const costField = (amount: number | null): string => (amount == null ? escapeHtml('\u2014') : `<span style="color:${costColor}">\u2212${escapeHtml(formatMoneyField(amount))}</span>`);
        if (showFees) {
            html += buildTooltipRow(escapeHtml(translateOr(t, 'brokers.lots.allocatedFees', 'Fees')), costField(allocatedFees));
        }
        if (showTaxes) {
            html += buildTooltipRow(escapeHtml(translateOr(t, 'brokers.lots.allocatedTaxes', 'Taxes')), costField(allocatedTaxes));
        }
        const netUnavailable = safeUnknownString(lotDto?.net_metrics_status) === 'UNAVAILABLE';
        const netValue = netUnavailable ? escapeHtml('\u2014') : signedColorField(lotDto?.net_total_pnl, formatSignedMoneyField, themeDark);
        html += buildTooltipRow(escapeHtml(translateOr(t, 'brokers.lots.netTotalPnl', 'Net P&L')), netValue);
    }
    html += buildTooltipDivider(theme.border);
    html += `<div style="margin-top:4px;color:${theme.mutedColor}">${escapeHtml(footer)}</div>`;

    return `<div style="min-width:250px;font-size:11px;color:${theme.textColor}">${html}</div>`;
}

/** The English words of a marker tooltip, when a catalogue misses one. */
const MARKER_TEXT_FALLBACKS: Record<string, string> = {'common.date': 'Date', 'common.quantity': 'Quantity', 'common.broker': 'Broker', 'common.from': 'From', 'common.to': 'To'};

/** The blocks of a marker point's tooltip (Q-G29-1): one per event, its quantity masked in privacy mode. */
export function markerTooltipBlocks(meta: EventMarkerDatum['meta'], view: LotGanttTooltipView) {
    const {t, brokerName} = view;
    return ganttMarkerTooltipBlocks(meta.events, {
        t: (key) => translateOr(t, key, MARKER_TEXT_FALLBACKS[key] ?? key.split('.').at(-1) ?? key),
        brokerName,
        formatDate: (value: string) => formatAxisDate(undefined, value, true),
        formatQuantity: (value) => formatLotQuantity(value, 'detail'),
        maskQuantity: maskableQuantity,
    });
}

export function buildMarkerTooltip(meta: EventMarkerDatum['meta'], themeDark: boolean, view: LotGanttTooltipView): string {
    return markerTooltipHtml(markerTooltipBlocks(meta, view), buildTooltipTheme(themeDark));
}
