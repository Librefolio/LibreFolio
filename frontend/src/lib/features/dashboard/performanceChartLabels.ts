/**
 * What the Performance chart writes: the money and percentages of its labels, the axis ticks, the captions, the colours of its
 * bars and of a signed amount, and the rich-text label of an axis row. Pure: the translator, the currency and the container
 * a colour is read in (`scope`) come in as arguments; `PerformanceChart.svelte` keeps the state.
 */
import {currencyParts} from '$lib/utils/currency/currencyFormat';
import {CHART_FONT_FAMILY} from '$lib/components/charts/chartFont';
import {CHART_GAIN_LOSS, chartNeutrals, PERFORMANCE_COLORS} from '$lib/theme/chartTheme';
import {themed} from '$lib/theme/themePair';
import {uiLocale} from '$lib/stores/app/uiLocale';
import {maskable} from '$lib/utils/privacy/maskable';
import {truncateName} from '$lib/utils/text';
import {escapeHtml} from '$lib/utils/core/escapeHtml';
import {translateOr, type Translate} from '$lib/utils/core/translateOr';
import {formatPercent} from '$lib/utils/core/formatPercent';
import {formatCompactNumber} from '$lib/utils/core/formatFixed';
import {cldrCurrencyDigits} from '$lib/utils/currency/currencyDigits';
import type {ChartRow, OtherPeriodEffect} from './performanceChartRows';

// Tunable: mobile label must stay before the status badge (~72% row width) and right-side net value.
export const MOBILE_ASSET_NAME_MAX = 26;
export const TEXT_WIDTH_ESTIMATE_EM = 0.6;
export const DESKTOP_NET_LABEL_GAP = 8;
export const DESKTOP_NET_LABEL_FONT_SIZE = 14;
export const MOBILE_NET_LABEL_FONT_SIZE = 11;
/** Where the status badge of a narrow row starts, as a share of the row, unless the net needs the room (`mobileRowLayout`). */
export const MOBILE_BADGE_START_RATIO = 0.72;
/** The least room between two parts of a narrow row. */
export const MOBILE_ROW_GAP = 8;
const BADGE_FONT_SIZE = 9;
const BADGE_PADDING_X = 6;
export const SECTION_FONT_SIZE = 10;

export function escapeRichText(value: string): string {
    return value.replace(/[{}]/g, '');
}

/** A sign at the start of a formatted number, with the invisible bidi marks some locales
 *  write around it. The same pattern `maskFormattedNumber` keeps outside the mask. */
const LEADING_SIGN = /^[\p{Cf}+\-\u2212]*/u;

export function shortMoney(amount: number, currency: string, showSign = true): string {
    const {symbol} = currencyParts(currency);
    const abs = Math.abs(amount);
    // D23: the sign comes from the same call as the digits, so it is the one the browser
    // locale writes (U+2212 in Swedish). `exceptZero` gives no sign to an amount that rounds
    // to zero; `-0 === 0`, so a negative zero becomes +0, which `auto` would print `-0`.
    const signDisplay = showSign ? 'exceptZero' : 'auto';
    const value = amount === 0 ? 0 : amount;
    const digits = cldrCurrencyDigits(currency);
    const formatted = abs >= 1000 ? formatCompactNumber(value, {fractionDigits: 1, signed: showSign}) : value.toLocaleString(uiLocale(), {minimumFractionDigits: abs % 1 === 0 ? 0 : digits, maximumFractionDigits: digits, signDisplay});
    const sign = LEADING_SIGN.exec(formatted)?.[0] ?? '';
    const compact = formatted.slice(sign.length);
    // D8: sign, symbol and currency stay readable. The compact suffix goes inside the
    // mask: `€•••K` would still disclose the order of magnitude.
    return symbol ? `${sign}${symbol}${maskable(compact)}` : `${sign}${maskable(compact)} ${currency}`;
}

function formatSignedPercent(fraction: number): string {
    return formatPercent(fraction, {scale: 100, digits: 1});
}

/** A return beside an amount, from the backend's fraction (P4), written as a percentage; null shows none. */
export function returnSuffix(fraction: number | null): string {
    if (fraction == null || !Number.isFinite(fraction)) return '';
    return ` <span style="font-size:10px;opacity:0.75">(${escapeHtml(formatSignedPercent(fraction))})</span>`;
}

export function returnPlainSuffix(fraction: number | null): string {
    if (fraction == null || !Number.isFinite(fraction)) return '';
    return ` (${formatSignedPercent(fraction)})`;
}

function estimatedCanvasTextWidth(text: string, fontSize: number): number {
    return text.length * fontSize * TEXT_WIDTH_ESTIMATE_EM;
}

let netLabelMeasureCtx: CanvasRenderingContext2D | null = null;

/** Accurate proportional-font width (the 0.6em estimate above wildly over-counts digits,
 *  which kept the optional "(pct)" suffix from ever fitting). Falls back to the estimate
 *  when no canvas is available (SSR). Font mirrors the ECharts net-label style (bold, the font of the charts). */
export function measuredTextWidth(text: string, fontSize: number): number {
    if (typeof document === 'undefined') return estimatedCanvasTextWidth(text, fontSize);
    if (!netLabelMeasureCtx) netLabelMeasureCtx = document.createElement('canvas').getContext('2d');
    if (!netLabelMeasureCtx) return estimatedCanvasTextWidth(text, fontSize);
    netLabelMeasureCtx.font = `700 ${fontSize}px ${CHART_FONT_FAMILY}`;
    return netLabelMeasureCtx.measureText(text).width;
}

export function desktopNetValueAvailableWidth(coordSys: {x: number; width: number}, container: HTMLElement | undefined): number {
    const chartWidth = container?.clientWidth ?? 0;
    if (chartWidth > 0) return Math.max(0, chartWidth - (coordSys.x + coordSys.width + DESKTOP_NET_LABEL_GAP));
    return Math.max(0, 90 - DESKTOP_NET_LABEL_GAP);
}

export function netValueText(row: ChartRow, currency: string, fontSize: number, availableWidth: number): string {
    const absolute = shortMoney(row.net, currency, true);
    const suffix = row.kind === 'asset' ? returnPlainSuffix(row.netPct) : '';
    if (!suffix) return absolute;

    const combined = `${absolute}${suffix}`;
    return measuredTextWidth(combined, fontSize) <= availableWidth ? combined : absolute;
}

/**
 * The parts of a narrow row, left to right: the name, the badge, the net at the right edge. The badge stands at its fixed share of
 * the row and the return is written only if it fits after it; an amount too long for that room moves the badge left. So the
 * net never goes under the badge, nor the name.
 */
export function mobileRowLayout(row: ChartRow, currency: string, labels: PerformanceLabels, rowWidth: number): {net: string; badgeX: number; nameWidth: number} {
    const badge = badgeOf(row, labels);
    const badgeWidth = badge ? measuredTextWidth(badge.text, BADGE_FONT_SIZE) + 2 * BADGE_PADDING_X : 0;
    const badgeStart = rowWidth * MOBILE_BADGE_START_RATIO;
    const net = netValueText(row, currency, MOBILE_NET_LABEL_FONT_SIZE, rowWidth - badgeStart - badgeWidth - MOBILE_ROW_GAP);
    const netStart = rowWidth - measuredTextWidth(net, MOBILE_NET_LABEL_FONT_SIZE);
    const badgeX = Math.min(badgeStart, netStart - MOBILE_ROW_GAP - badgeWidth);
    return {net, badgeX, nameWidth: Math.max(0, (badge ? badgeX : netStart) - MOBILE_ROW_GAP)};
}

export function palette(themeDark: boolean) {
    return {
        unrealized: themed(PERFORMANCE_COLORS.unrealized, themeDark),
        realized: themed(PERFORMANCE_COLORS.realized, themeDark),
        income: themed(PERFORMANCE_COLORS.income, themeDark),
        costs: themed(PERFORMANCE_COLORS.costs, themeDark),
        other: themed(PERFORMANCE_COLORS.other, themeDark),
        positive: themed(CHART_GAIN_LOSS.portfolio.gain, themeDark),
        negative: themed(CHART_GAIN_LOSS.portfolio.loss, themeDark),
        neutral: themed(PERFORMANCE_COLORS.neutral, themeDark),
    };
}

export function otherEffectColor(category: string, themeDark: boolean): string {
    const colors = palette(themeDark);
    if (category === 'Income') return colors.income;
    if (category === 'Cost') return colors.costs;
    return colors.other;
}

/** Backend sends the raw enum ("Income"/"Cost"/"Other") — translate it for
 *  tooltip display instead of leaking the untranslated value into the UI. */
export function categoryLabel(t: Translate, category: string): string {
    if (category === 'Income') return translateOr(t, 'dashboard.categoryIncome', category);
    if (category === 'Cost') return translateOr(t, 'dashboard.categoryCost', category);
    if (category === 'Other') return translateOr(t, 'dashboard.categoryOther', category);
    return category;
}

/** The backend's description of what is left once every other effect is taken from the period's P&L. */
const RESIDUAL_DESCRIPTION = 'Other / reconciliation residual';

/** Whether an amount is written as zero in its currency: under half of its last decimal (half a cent in EUR). */
function roundsToZero(amount: number, currency: string): boolean {
    return Math.abs(amount) < 0.5 * 10 ** -cldrCurrencyDigits(currency);
}

/**
 * The other effects of the period worth a row, in the table and in the chart: all of them but a residual that rounds to
 * zero, the rounding of the converted amounts and not a result. The answer keeps it, so its figures still add up.
 */
export function writtenEffects<T extends OtherPeriodEffect>(effects: readonly T[], currency: string): T[] {
    return effects.filter(({description, period_pnl}) => description !== RESIDUAL_DESCRIPTION || !roundsToZero(Number.parseFloat(period_pnl), currency));
}

/** Backend sends fixed English description strings for "other effect" rows
 *  (never localized) — translate the known ones instead of leaking raw English
 *  into other languages. Shared with OtherPeriodEffectsTable.svelte. */
export function otherEffectDescriptionLabel(t: Translate, description: string, code: string | null): string {
    // The exchange result on foreign cash is told by its code, never by its text (F-AI b).
    if (code === 'fx_on_cash') return translateOr(t, 'dashboard.fxOnCash', description);
    if (description === 'Unallocated income') return translateOr(t, 'dashboard.unallocatedIncome', description);
    if (description === 'Unallocated costs') return translateOr(t, 'dashboard.unallocatedCosts', description);
    if (description === 'Transfers at market value') return translateOr(t, 'dashboard.transfersAtMarketValue', description);
    if (description === RESIDUAL_DESCRIPTION) return translateOr(t, 'dashboard.otherReconciliationResidual', description);
    return description;
}

/** The colour of a signed amount as it is written: one that rounds to zero in its currency is neutral, neither gain nor loss. */
export function signValueColor(amount: number, currency: string, themeDark: boolean, scope: Element | null | undefined): string {
    const colors = palette(themeDark);
    if (roundsToZero(amount, currency)) return chartNeutrals(themeDark, scope).performance.zeroValue;
    return amount > 0 ? colors.positive : colors.negative;
}

/** Every caption the chart writes, translated, with its English fallback. */
export function buildPerformanceLabels(t: Translate) {
    return {
        periodPnl: translateOr(t, 'dashboard.periodPnl', 'Period P&L'),
        unrealized: translateOr(t, 'dashboard.unrealizedDelta', 'Unrealized Δ'),
        realized: translateOr(t, 'dashboard.realizedSales', 'Realized Sales'),
        income: translateOr(t, 'dashboard.income', 'Income'),
        costs: translateOr(t, 'dashboard.costs', 'Costs'),
        otherPeriodEffects: translateOr(t, 'dashboard.otherPeriodEffects', 'Other period effects'),
        status: translateOr(t, 'common.status', 'Status'),
        openShort: translateOr(t, 'dashboard.openPositions', 'Open'),
        closedShort: translateOr(t, 'dashboard.closedPositions', 'Closed'),
        openLong: translateOr(t, 'dashboard.openAtPeriodEnd', 'Open at period end'),
        closedLong: translateOr(t, 'dashboard.closedByPeriodEnd', 'Closed by period end'),
        startValue: translateOr(t, 'dashboard.startValue', 'Start Value'),
        endValue: translateOr(t, 'dashboard.endValue', 'End Value'),
        broker: translateOr(t, 'common.broker', 'Broker'),
        category: translateOr(t, 'common.category', 'Category'),
        noPeriodPnl: translateOr(t, 'dashboard.noPeriodPnl', 'No P&L in selected period'),
    };
}
export type PerformanceLabels = ReturnType<typeof buildPerformanceLabels>;

export function buildAxisRich(themeDark: boolean, scope: Element | null | undefined, desktop = false) {
    const neutrals = chartNeutrals(themeDark, scope);
    return {
        name: {
            color: neutrals.performance.axisName,
            fontSize: desktop ? 14 : 11,
            fontWeight: 500,
        },
        secondary: {
            color: neutrals.performance.axisSecondary,
            fontSize: 10,
        },
        section: {
            color: neutrals.performance.axisSection,
            fontSize: SECTION_FONT_SIZE,
            fontWeight: 700,
            padding: [4, 0, 0, 0],
        },
        openBadge: {
            color: PERFORMANCE_COLORS.badgeText,
            backgroundColor: themed(PERFORMANCE_COLORS.openBadge, themeDark),
            borderRadius: 999,
            padding: [2, BADGE_PADDING_X],
            fontSize: BADGE_FONT_SIZE,
            fontWeight: 700,
        },
        closedBadge: {
            color: PERFORMANCE_COLORS.badgeText,
            backgroundColor: themed(PERFORMANCE_COLORS.closedBadge, themeDark),
            borderRadius: 999,
            padding: [2, BADGE_PADDING_X],
            fontSize: BADGE_FONT_SIZE,
            fontWeight: 700,
        },
    };
}

export function axisRowLabel(row: ChartRow, labels: PerformanceLabels, t: Translate): string {
    if (row.kind === 'section') {
        return `{section|${escapeRichText(row.label)}}`;
    }

    if (row.kind === 'asset') {
        return `{name|${escapeRichText(truncateName(row.label, 31))}} ${axisRowBadgeOnly(row, labels)}`;
    }

    return `{name|${escapeRichText(truncateName(otherEffectDescriptionLabel(t, row.label, row.code), 31))}}`;
}

/** Mobile row header renders name, status badge and net P&L as three
 *  independently-positioned elements (name left, badge center-right, net
 *  value far right) instead of one inline rich-text blob — needs the name
 *  and badge split apart, unlike the combined `axisRowLabel` used by the
 *  desktop axisLabel (single narrow gutter, no room to spread them out). */
export function axisRowNameOnly(row: ChartRow, t: Translate): string {
    if (row.kind === 'section') return `{section|${escapeRichText(row.label)}}`;
    // Full-width label row on mobile has much more room than the desktop 220px
    // gutter (axisRowLabel below stays at the default 28 for that narrower case).
    if (row.kind === 'asset') {
        const name = truncateName(row.label, MOBILE_ASSET_NAME_MAX);
        const label = row.assetTicker ? `${name} (${row.assetTicker})` : name;
        return `{name|${escapeRichText(label)}}`;
    }

    const name = otherEffectDescriptionLabel(t, row.label, row.code);
    return `{name|${escapeRichText(truncateName(name, 42))}}`;
}

export function axisRowBadgeOnly(row: ChartRow, labels: PerformanceLabels): string | null {
    const badge = badgeOf(row, labels);
    return badge && `{${badge.style}|${badge.text}}`;
}

/** The status badge of an asset's row: its rich style and its word; null for a row that has none. */
function badgeOf(row: ChartRow, labels: PerformanceLabels): {style: 'openBadge' | 'closedBadge'; text: string} | null {
    if (row.kind !== 'asset') return null;
    return row.isFullySold ? {style: 'closedBadge', text: escapeRichText(labels.closedShort)} : {style: 'openBadge', text: escapeRichText(labels.openShort)};
}
