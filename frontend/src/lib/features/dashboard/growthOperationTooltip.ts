/**
 * What a mark of the user's operations says (CO-1): the operations behind it, each in its own currency, and what the line is
 * worth there. No total: the rows may be in several currencies, and the line already says what the portfolio is worth.
 *
 * The line's value is the one the chart's own tooltip writes for that day or that bucket, read from the same entry with the same
 * rules (`growthChartTooltip`); it is left out when the mark holds several days, which have several values.
 */
import {escapeHtml} from '$lib/utils/core/escapeHtml';
import {formatDay} from '$lib/utils/core/formatAxisDate';
import {formatPercent} from '$lib/utils/core/formatPercent';
import {formatExactQuantityPlain} from '$lib/utils/core/quantityHtml';
import {formatCompactCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
import {indexHoldingDay} from '$lib/utils/stepSeries';
import {buildTooltipDivider, type TooltipTheme} from '$lib/components/charts/echartsTooltipHelpers';
import {getTransactionTypeIconUrl} from '$lib/features/transactions/transactionTypeStore';
import {transactionTypeName} from '$lib/features/transactions/transactionTypeName';
import {formatGrowthAmount, type GrowthTooltipView, type Translate} from './growthChartTooltip';
import type {OperationMark, OperationRow, OperationType} from './growthOperationMarks';

/** The rows a mark lists; the others are counted. */
export const OPERATION_LIST_LIMIT = 5;

export interface OperationTooltipView {
    /** What the chart's own tooltip reads, at this moment. */
    chart: Omit<GrowthTooltipView, 'isDark' | 'theme'>;
    theme: TooltipTheme;
    /** The name of an asset or a broker; null when the page does not know it. */
    assetName: (id: number) => string | null;
    brokerName: (id: number) => string | null;
    /** The widest the box may be. */
    maxWidthPx: number;
}

/** «Purchase», or «3 purchases». Literal calls, never a key chosen at runtime: the project's i18n sweep only sees literals. */
function title(type: OperationType, count: number, t: Translate): string {
    if (count === 1) return transactionTypeName(t, type);
    const values = {values: {count}};
    switch (type) {
        case 'BUY':
            return t('dashboard.operations.many.BUY', values);
        case 'SELL':
            return t('dashboard.operations.many.SELL', values);
        case 'DIVIDEND':
            return t('dashboard.operations.many.DIVIDEND', values);
        case 'INTEREST':
            return t('dashboard.operations.many.INTEREST', values);
        case 'REWARD':
            return t('dashboard.operations.many.REWARD', values);
        case 'DEPOSIT':
            return t('dashboard.operations.many.DEPOSIT', values);
        case 'WITHDRAWAL':
            return t('dashboard.operations.many.WITHDRAWAL', values);
    }
}

/** The line's name and value where the mark stands, as the chart's own tooltip gives them; null: nothing to say. */
export function operationLineValue(mark: OperationMark, chart: OperationTooltipView['chart']): string | null {
    const {entry, viewMode, pnlSubmode, baseCurrency, eurLabels, pnlLabels, t} = chart;
    if (!entry || mark.slots !== 1) return null;
    const daily = !entry.ladder && entry.resolution === 'daily';
    const day = daily ? mark.from : entry.buckets[mark.index]?.date;
    const index = daily ? indexHoldingDay(entry.buckets, mark.from) : mark.index;
    if (!day) return null;
    if (viewMode === 'eur') {
        const value = entry.eur.nav.values[index];
        return value == null ? null : `${eurLabels.nav} ${formatGrowthAmount(value, baseCurrency)}`;
    }
    if (viewMode === 'pnl') {
        const value = pnlSubmode === 'candles' ? entry.pnl.candle.points[index]?.close : entry.pnl.total.values[index];
        return value == null ? null : `${pnlLabels.total} ${formatGrowthAmount(value, baseCurrency, true)}`;
    }
    for (const row of chart.pctRows ?? []) {
        if (row.key === 'mwrrCum' && daily) {
            const nearest = chart.mwrrAt?.(day);
            if (!nearest) continue;
            const at = nearest.date === day ? '' : ` (${t('chart.tooltip.valueAt', {values: {date: formatDay(nearest.date)}})})`;
            return `${row.name} ${formatPercent(nearest.value, {signed: false})}${at}`;
        }
        const value = entry.pct[row.key].values[index];
        if (value != null) return `${row.name} ${formatPercent(value, {signed: false})}`;
    }
    return null;
}

function rowHtml(row: OperationRow, mark: OperationMark, view: OperationTooltipView): string {
    const {theme, chart, assetName, brokerName} = view;
    const {t} = chart;
    const name = (row.asset_id != null ? assetName(row.asset_id) : null) ?? (row.asset_id != null ? `#${row.asset_id}` : transactionTypeName(t, row.type));
    const quantity = row.quantity == null || Number(row.quantity) === 0 ? null : `${t('dashboard.quantity')} ${formatExactQuantityPlain(row.quantity.replace(/^[-+]/, ''))}`;
    const details = [mark.from === mark.to ? null : formatDay(row.date), quantity, brokerName(row.broker_id) ?? `#${row.broker_id}`].filter((part) => part !== null).join(' · ');
    const amount = row.cash ? formatCompactCurrencyAmountPlain(row.cash.amount, row.cash.code, {showSign: true, sensitivity: 'personal'}) : '';
    return (
        `<div data-operation-row="${row.id}" style="display:flex;align-items:flex-start;gap:8px;margin-top:4px">` +
        `<img src="${escapeHtml(getTransactionTypeIconUrl(row.type))}" alt="" style="width:18px;height:18px;flex-shrink:0;object-fit:contain" />` +
        `<span style="min-width:0;flex:1 1 auto;overflow-wrap:anywhere">${escapeHtml(name)}<span style="display:block;font-size:11px;color:${theme.mutedColor}">${escapeHtml(details)}</span></span>` +
        `<b style="flex-shrink:0;white-space:nowrap;margin-left:8px">${escapeHtml(amount)}</b></div>`
    );
}

/** The box of one mark. */
export function buildOperationTooltip(mark: OperationMark, view: OperationTooltipView): string {
    const {theme, chart, maxWidthPx} = view;
    const {t} = chart;
    const days = mark.from === mark.to ? formatDay(mark.from) : `${formatDay(mark.from)} → ${formatDay(mark.to)}`;
    const value = operationLineValue(mark, chart);
    const rest = mark.rows.length - OPERATION_LIST_LIMIT;
    // The days are published as in every tooltip header: a test reads them, never the text.
    return (
        `<div data-operation-type="${mark.type}" style="max-width:${Math.max(0, Math.floor(maxWidthPx))}px;white-space:normal">` +
        `<div style="font-weight:600;color:${theme.textColor}">${escapeHtml(title(mark.type, mark.rows.length, t))}</div>` +
        `<div data-tooltip-from="${mark.from}" data-tooltip-to="${mark.to}" style="font-size:11px;color:${theme.mutedColor};margin-bottom:4px">${escapeHtml([days, value].filter((part) => part !== null).join(' · '))}</div>` +
        buildTooltipDivider(theme.border) +
        mark.rows
            .slice(0, OPERATION_LIST_LIMIT)
            .map((row) => rowHtml(row, mark, view))
            .join('') +
        (rest > 0 ? `<div data-operation-more="${rest}" style="font-size:11px;color:${theme.mutedColor};margin-top:4px">${escapeHtml(t('dashboard.operations.more', {values: {count: rest}}))}</div>` : '') +
        `</div>`
    );
}
