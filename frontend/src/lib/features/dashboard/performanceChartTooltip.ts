/**
 * The Performance chart's tooltip, and where it sits. The tooltip is built from a row and the view the chart is in (the
 * theme, the currency, the container colours are read in, the translator and the captions); the position needs only the
 * visible bottom of the scrolling window, which the component measures from the DOM.
 */
import {buildTooltipDivider, buildTooltipHeader, buildTooltipRow, buildTooltipTheme} from '$lib/components/charts/echartsTooltipHelpers';
import {PERFORMANCE_COLORS} from '$lib/theme/chartTheme';
import {themed} from '$lib/theme/themePair';
import {formatCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
import {escapeHtml} from '$lib/utils/core/escapeHtml';
import type {Translate} from '$lib/utils/core/translateOr';
import {truncateName} from '$lib/utils/text';
import {categoryLabel, otherEffectColor, otherEffectDescriptionLabel, palette, returnSuffix, signValueColor, type PerformanceLabels} from './performanceChartLabels';
import type {ChartRow} from './performanceChartRows';

/** What the labels, the tooltip and the series read from the chart they are drawn in. */
export interface PerformanceView {
    t: Translate;
    labels: PerformanceLabels;
    currency: string;
    isDark: boolean;
    /** The chart's container: the element the colour roles are read in. */
    scope: HTMLElement | undefined;
}

function signedMoneyWithReturnHtml(value: number, fraction: number | null, view: PerformanceView): string {
    const color = signValueColor(value, view.currency, view.isDark, view.scope);
    return `<span style="color:${color}">${escapeHtml(formatCurrencyAmountPlain(value, view.currency, {showSign: true}))}${returnSuffix(fraction)}</span>`;
}

export function buildPerformanceTooltip(row: ChartRow, view: PerformanceView): string {
    const {isDark: themeDark, scope, currency, labels, t} = view;
    const theme = buildTooltipTheme(themeDark, scope);

    if (row.kind === 'other') {
        const pnlColor = signValueColor(row.net, currency, themeDark, scope);
        const pnlHtml = `<span style="color:${pnlColor}">${escapeHtml(formatCurrencyAmountPlain(row.net, currency, {showSign: true}))}</span>`;
        let html = buildTooltipHeader(escapeHtml(otherEffectDescriptionLabel(t, row.label, row.code)), theme.textColor);
        html += buildTooltipRow(labels.category, escapeHtml(categoryLabel(t, row.category)));
        html += buildTooltipRow(labels.periodPnl, pnlHtml, otherEffectColor(row.category, themeDark));
        html += buildTooltipRow(labels.broker, escapeHtml(row.brokerName ?? '—'));
        return `<div style="font-size:11px;color:${theme.textColor}">${html}</div>`;
    }

    if (row.kind === 'section') return '';

    const statusText = row.isFullySold ? labels.closedLong : labels.openLong;
    const statusBg = row.isFullySold ? themed(PERFORMANCE_COLORS.closedBadge, themeDark) : themed(PERFORMANCE_COLORS.openBadge, themeDark);
    const statusHtml = `<span style="display:inline-block;padding:2px 8px;border-radius:999px;background:${statusBg};color:${PERFORMANCE_COLORS.badgeText};font-weight:700">${escapeHtml(statusText)}</span>`;
    const titleName = truncateName(row.label);
    const title = row.assetTicker ? `${titleName} (${row.assetTicker})` : titleName;
    const colors = palette(themeDark);
    const componentRows: Array<{label: string; value: number; pct: number | null; color: string}> = [
        {label: labels.unrealized, value: row.components.unrealized, pct: row.componentPcts.unrealized, color: colors.unrealized},
        {label: labels.realized, value: row.components.realized, pct: row.componentPcts.realized, color: colors.realized},
        {label: labels.income, value: row.components.income, pct: row.componentPcts.income, color: colors.income},
        {label: labels.costs, value: row.components.costs, pct: row.componentPcts.costs, color: colors.costs},
    ];

    let html = buildTooltipHeader(escapeHtml(title), theme.textColor);
    html += buildTooltipRow(labels.status, statusHtml);
    html += buildTooltipRow(labels.periodPnl, signedMoneyWithReturnHtml(row.net, row.netPct, view));
    html += buildTooltipDivider(theme.border);
    for (const component of componentRows) {
        html += buildTooltipRow(component.label, signedMoneyWithReturnHtml(component.value, component.pct, view), component.color);
    }
    html += buildTooltipDivider(theme.border);
    html += buildTooltipRow(labels.startValue, escapeHtml(formatCurrencyAmountPlain(row.startValue, currency)));
    html += buildTooltipRow(labels.endValue, escapeHtml(formatCurrencyAmountPlain(row.endValue, currency)));
    html += buildTooltipRow(labels.broker, escapeHtml(row.brokerName || '—'));
    return `<div style="font-size:11px;color:${theme.textColor}">${html}</div>`;
}

/** Local variant of the shared `tooltipPositionSide` helper (echartsTooltipHelpers.ts,
 *  used by 5 other chart components — NOT modified there to avoid affecting them).
 *  Horizontal bars ⇒ tooltip is centered ABOVE the tap/click point (not offset to
 *  left/right like a side-positioned tooltip, which made sense for the OTHER charts'
 *  vertical bars/lines but not here) so the finger and the bar itself both stay clear.
 *  For rows near the top of the (possibly scrolled) visible area this can legitimately
 *  push the tooltip above the canvas/container edge entirely — acceptable per explicit
 *  request, prioritized over keeping it fully inside the chart bounds (see
 *  `confine: false` on the tooltip option below, which would otherwise clamp this
 *  back in). Horizontal position is still clamped to the viewport width so it never
 *  runs off the left/right edge. */
export function createPerformanceTooltipPosition(visibleBottomInChartCoords: () => number | null) {
    return function performanceTooltipPosition(point: [number, number], _params: unknown, _dom: unknown, _rect: unknown, size: {contentSize: [number, number]; viewSize: [number, number]}): [number, number] {
        const tooltipW = size.contentSize[0];
        const tooltipH = size.contentSize[1];
        const viewW = size.viewSize[0];

        let x = point[0] - tooltipW / 2;
        if (x < 8) x = 8;
        if (x + tooltipW > viewW - 8) x = viewW - tooltipW - 8;

        // Always above the tap/click point — clears both the finger and the bar
        // itself so nothing underneath stays hidden. For rows near the top of the
        // (possibly scrolled) visible area this can legitimately push the tooltip
        // above the canvas/container edge entirely — acceptable per explicit
        // request, prioritized over keeping it fully inside the chart bounds
        // (see `confine: false` on the tooltip option below, which would otherwise
        // clamp this back in).
        const gapAboveBar = 16;
        let y = point[1] - tooltipH - gapAboveBar;

        // Only clamp the BOTTOM edge — never pushed back down below the tap point.
        // Measure current DOM rects each time: appendTo(document.body) needs fresh
        // chart-vs-scroll-window geometry after internal scrolls.
        const visibleBottom = visibleBottomInChartCoords();
        if (visibleBottom != null) {
            if (y + tooltipH > visibleBottom - 8) y = visibleBottom - tooltipH - 8;
        }

        return [x, y];
    };
}
