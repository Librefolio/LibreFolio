/**
 * The income markers of the lot charts: the short vertical «|» on the day a distribution was paid, and its tooltip.
 *
 * The WAC chart and the comparison chart each drew them; the event, the datum, the series and the tooltip's rows were
 * written twice. What they still do differently is an option here (where the marker sits, and when, stays with each
 * chart's data): the colour of a marker, the year in the tooltip's date, the sign of its amount, the series' own colour,
 * its layer.
 *
 * @module brokers/lots/lotIncomeMarkers
 */

import type * as echarts from 'echarts';
import {buildTooltipDivider, buildTooltipHeader, buildTooltipRow, buildTooltipTheme} from '$lib/components/charts/echartsTooltipHelpers';
import {safeDecimal} from '$lib/types';
import {escapeHtml} from '$lib/utils/core/escapeHtml';
import {formatAxisDate} from '$lib/utils/core/formatAxisDate';
import {translateOr, type Translate} from '$lib/utils/core/translateOr';
import {formatCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
import type {LotIncomeKind} from './lotComparisonChartHelpers';

/** One distribution: shape of the `LotIncomeEventSchema` DTO. */
export type LotIncomeEvent = {
    type: LotIncomeKind;
    date: string;
    broker_id: number | null;
    /** `null` when the income has no rate to the target currency. */
    amount: string | null;
    lot_ids: number[];
};

/** The series id the two charts give their income markers, so the ECharts series stays stable. */
export const LOT_INCOME_MARKER_SERIES_ID = 'lot-income-markers';

/** The texts of an income marker's tooltip, each with the English word a missing translation falls back to. */
export function buildIncomeMarkerLabels(t: Translate) {
    return {
        dividend: translateOr(t, 'brokers.lots.incomeMarkerDividend', 'Dividend'),
        interest: translateOr(t, 'brokers.lots.incomeMarkerInterest', 'Interest'),
        reward: translateOr(t, 'brokers.lots.incomeMarkerReward', 'Reward'),
        type: translateOr(t, 'brokers.lots.incomeMarkerType', 'Type'),
        date: translateOr(t, 'brokers.lots.incomeMarkerDate', 'Transaction date'),
        broker: translateOr(t, 'brokers.lots.incomeMarkerBroker', 'Broker'),
        amount: translateOr(t, 'brokers.lots.incomeMarkerAmount', 'Amount'),
        lotCount: translateOr(t, 'brokers.lots.incomeMarkerLotCount', 'Lots involved'),
    };
}

export type IncomeMarkerLabels = ReturnType<typeof buildIncomeMarkerLabels>;

function incomeTypeLabel(type: LotIncomeKind, labels: IncomeMarkerLabels): string {
    return type === 'DIVIDEND' ? labels.dividend : type === 'REWARD' ? labels.reward : labels.interest;
}

export interface IncomeTooltipView {
    labels: IncomeMarkerLabels;
    isDark: boolean;
    currency: string;
    brokerName: (brokerId: number | null) => string;
    /** The colour of the type's swatch. */
    colorOf: (type: LotIncomeKind) => string;
    /** The date with its year (the comparison chart) or as day and month (the WAC chart). */
    dateWithYear: boolean;
    /** The amount written with its sign (the comparison chart) or without (the WAC chart). */
    signedAmount: boolean;
}

/** The tooltip of one income marker; empty when the point carries no event. «—» for an amount with no rate to the target currency. */
export function buildIncomeEventTooltip(event: LotIncomeEvent | null, view: IncomeTooltipView): string {
    if (!event) return '';
    const {labels, isDark, currency, brokerName, colorOf, dateWithYear, signedAmount} = view;
    const theme = buildTooltipTheme(isDark);
    const amount = safeDecimal(event.amount);
    const rows = [
        buildTooltipRow(escapeHtml(labels.type), escapeHtml(incomeTypeLabel(event.type, labels)), colorOf(event.type)),
        buildTooltipRow(escapeHtml(labels.date), escapeHtml(formatAxisDate(undefined, event.date, dateWithYear))),
        buildTooltipRow(escapeHtml(labels.broker), escapeHtml(brokerName(event.broker_id))),
        buildTooltipRow(escapeHtml(labels.amount), escapeHtml(amount == null ? '—' : formatCurrencyAmountPlain(amount, currency, signedAmount ? {showSign: true} : {}))),
        buildTooltipRow(escapeHtml(labels.lotCount), escapeHtml(String(event.lot_ids?.length ?? 0))),
    ];
    return `<div style="font-size:11px;color:${theme.textColor}">${buildTooltipHeader(escapeHtml(incomeTypeLabel(event.type, labels)), theme.textColor)}${buildTooltipDivider(theme.border)}${rows.join('')}</div>`;
}

export interface IncomeMarkerDatum {
    value: [string, number];
    incomeEvent: LotIncomeEvent;
    itemStyle: {color: string; opacity: number};
}

/** One marker: on the event's day, at height `y`, in `color`. */
export function incomeMarkerDatum(event: LotIncomeEvent, y: number, color: string): IncomeMarkerDatum {
    return {value: [event.date, y], incomeEvent: event, itemStyle: {color, opacity: 0.95}};
}

export interface IncomeMarkerSeriesInput {
    /** The series name (the legend's entry). */
    name: string;
    data: IncomeMarkerDatum[];
    /** The tooltip of the event a marker carries. */
    incomeTooltip: (event: LotIncomeEvent | null) => string;
    /** Drawing order of the chart. */
    z: number;
    /** The series' own colour, when the chart gives it one beside each marker's. */
    seriesColor?: string;
    zlevel?: number;
}

/** The scatter series of «|» markers (2×16 px rects). */
export function buildIncomeMarkerScatter({name, data, incomeTooltip, z, seriesColor, zlevel}: IncomeMarkerSeriesInput): echarts.SeriesOption {
    return {
        id: LOT_INCOME_MARKER_SERIES_ID,
        name,
        type: 'scatter',
        symbol: 'rect',
        symbolSize: [2, 16],
        ...(seriesColor == null ? {} : {itemStyle: {color: seriesColor, opacity: 0.95}}),
        clip: true,
        z,
        ...(zlevel == null ? {} : {zlevel}),
        data,
        emphasis: {scale: 1.4},
        tooltip: {
            trigger: 'item',
            formatter: (param: any) => incomeTooltip((param?.data?.incomeEvent ?? null) as LotIncomeEvent | null),
        },
    } as echarts.SeriesOption;
}
