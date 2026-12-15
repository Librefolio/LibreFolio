import type {ECharts} from 'echarts';
import {chartFontLoaded, chartFontReady} from './chartFont';
import {escapeHtml} from '$lib/utils/core/escapeHtml';
import {formatPercent} from '$lib/utils/core/formatPercent';
import {chartNeutrals} from '$lib/theme/chartTheme';
import {overflowScrollTextClass} from '$lib/utils/overflowScroll';

/**
 * echartsTooltipHelpers.ts — Shared tooltip and lifecycle utilities for ALL ECharts charts.
 *
 * Used by: GrowthChart, AllocationHistoryChart, LineChart, CandlestickChart, AllocationPieChart.
 * Provides consistent tooltip styling, first-render stability guards, and top-N grouping across the app.
 */

// =============================================================================
// Tooltip Theme
// =============================================================================

export interface TooltipTheme {
    bg: string;
    border: string;
    textColor: string;
    mutedColor: string;
}

/**
 * Get tooltip colors for the current theme: the roles of the shared box (`chartNeutrals().tooltip.box`), read on
 * `scope`, the chart's own element (`<html>` when omitted).
 */
export function buildTooltipTheme(isDark: boolean, scope?: Element | null): TooltipTheme {
    const {box} = chartNeutrals(isDark, scope).tooltip;
    return {bg: box.background, border: box.border, textColor: box.text, mutedColor: box.muted};
}

// =============================================================================
// HTML Tooltip Builders
// =============================================================================

/**
 * Build a colored dot span (8×8px circle).
 */
export function buildDot(color: string): string {
    return `<span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:${color};margin-right:6px;flex-shrink:0"></span>`;
}

/** The days a tooltip header stands for, as ISO dates: one day (`from === to`) or a bucket (a week, a month). */
export interface TooltipDaySpan {
    from: string;
    to: string;
}

/**
 * Build the tooltip date header line.
 *
 * `span` publishes the days the header stands for as `data-tooltip-from` / `data-tooltip-to` (ISO): the text is written in the
 * interface language, so a test that asks which day a chart opened on reads these, never the text.
 */
export function buildTooltipHeader(date: string, textColor: string, span?: TooltipDaySpan): string {
    const days = span ? ` data-tooltip-from="${span.from}" data-tooltip-to="${span.to}"` : '';
    return `<div${days} style="font-size:11px;color:${textColor};margin-bottom:4px">${date}</div>`;
}

/**
 * Build a single key-value row in the tooltip.
 */
export function buildTooltipRow(label: string, valueHtml: string, dotColor?: string): string {
    const dot = dotColor ? buildDot(dotColor) : '';
    return `<div style="display:flex;justify-content:space-between;gap:16px"><span>${dot}${label}</span><b>${valueHtml}</b></div>`;
}

/**
 * A tooltip row whose label gives way first: inside a box narrower than the row, the label shrinks
 * and ends in an ellipsis while the value keeps its whole width. Inline-level, so rows can still be
 * joined with `<br/>` and followed by inline notes. Both arguments are HTML: the caller escapes.
 */
export function buildFittedTooltipRow(labelHtml: string, valueHtml: string): string {
    return `<span style="display:inline-flex;align-items:baseline;max-width:100%;min-width:0;vertical-align:bottom"><span style="min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${labelHtml}</span><span style="flex-shrink:0;white-space:nowrap">${valueHtml}</span></span>`;
}

/**
 * `buildFittedTooltipRow` as a line of its own, with an optional colour dot before the label: the label (and its dot) shrinks and ends in
 * an ellipsis, the value keeps its whole width and sits at the right edge. For a tooltip made of stacked rows (`fitTooltipToWidth` caps it).
 * Both arguments are HTML: the caller escapes.
 */
export function buildFittedTooltipBlockRow(labelHtml: string, valueHtml: string, dotColor?: string): string {
    const dot = dotColor ? buildDot(dotColor) : '';
    return `<div data-tooltip-row style="display:flex;align-items:baseline;max-width:100%;min-width:0;gap:16px"><span style="min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${dot}${labelHtml}</span><b style="flex-shrink:0;white-space:nowrap;margin-left:auto">${valueHtml}</b></div>`;
}

/**
 * `buildFittedTooltipBlockRow` whose label scrolls instead of ending in an ellipsis (F-1, B8): inside a box narrower than the row, the label
 * (and its dot) shrinks, the value keeps its whole width, and a name that does not fit is the project's marquee: it scrolls by itself, as the
 * names of the cards and the badges do. The marquee is attached by the chart (`attachOverflowMarqueeToDescendants` on its element, which the
 * ECharts tooltip lives in), through the class `overflowScrollTextClass` carries; the inline styles keep the label one line and clipped
 * without depending on a stylesheet reaching the tooltip's HTML. Both arguments are HTML: the caller escapes.
 */
export function buildMarqueeTooltipBlockRow(labelHtml: string, valueHtml: string, dotColor?: string): string {
    const dot = dotColor ? buildDot(dotColor) : '';
    const label = `<span class="${overflowScrollTextClass}" style="display:block;min-width:0;overflow:hidden;white-space:nowrap">${labelHtml}</span>`;
    return `<div data-tooltip-row style="display:flex;align-items:baseline;max-width:100%;min-width:0;gap:16px"><span style="display:flex;align-items:baseline;min-width:0;flex:1 1 auto">${dot}${label}</span><b style="flex-shrink:0;white-space:nowrap;margin-left:auto">${valueHtml}</b></div>`;
}

/**
 * Cap a tooltip's content at `maxWidthPx`, so a row wider than its chart shrinks (see
 * `buildFittedTooltipRow`) instead of leaving the screen. ECharts' box is `white-space:nowrap`:
 * the frame lets the notes between the rows wrap again.
 */
export function fitTooltipToWidth(html: string, maxWidthPx: number): string {
    return `<div style="max-width:${Math.max(0, Math.floor(maxWidthPx))}px;white-space:normal">${html}</div>`;
}

/**
 * Build a horizontal divider.
 */
export function buildTooltipDivider(borderColor: string): string {
    return `<hr style="border:none;border-top:1px solid ${borderColor};margin:4px 0"/>`;
}

/** The sum of `valueOf` over `items`, added in order: the one place a tooltip or a stacked area adds up its members. */
export function sumOf<T>(items: readonly T[], valueOf: (item: T) => number): number {
    let total = 0;
    for (const item of items) total += valueOf(item);
    return total;
}

/**
 * The row that groups what a tooltip does not list: «Remaining (3)» and the sum of the three. Empty when nothing is grouped.
 * The label is the muted colour's, as the grouped row of every allocation tooltip.
 */
export function buildRemainderRow(label: string, grouped: readonly {value: number}[], formatValue: (value: number) => string, theme: TooltipTheme): string {
    if (grouped.length === 0) return '';
    return buildTooltipRow(escapeHtml(`${label} (${grouped.length})`), formatValue(sumOf(grouped, (item) => item.value)), theme.mutedColor);
}

/**
 * Build a top-N + "Other" grouping from items.
 *
 * @param items - Sorted descending by value.
 * @param topN - How many to show individually.
 * @param theme - Tooltip theme for colors.
 * @param otherLabel - Label for the "Other" row (e.g. "Other (5)")
 * @param formatValue - Format a number into display string (default: a one-decimal percentage in the interface locale)
 */
export function buildTooltipTopN(items: {name: string; value: number; color: string}[], topN: number, theme: TooltipTheme, otherLabel: string, formatValue: (v: number) => string = (v) => formatPercent(v, {digits: 1, signed: false})): string {
    if (items.length === 0) return '';

    const sorted = [...items].sort((a, b) => b.value - a.value);
    const top = sorted.slice(0, topN);
    const rest = sorted.slice(topN);

    let html = '';
    for (const item of top) {
        html += buildTooltipRow(escapeHtml(item.name), formatValue(item.value), item.color);
    }

    html += buildRemainderRow(otherLabel, rest, formatValue, theme);

    return html;
}

/**
 * Build tooltip rows by threshold: show items > threshold%, group rest as "Remaining".
 * The actual "Other" category (if present in data) is always shown individually.
 * The grouped "Remaining" row is always last.
 *
 * @param items - All items (unsorted).
 * @param threshold - Minimum % to show individually (e.g. 5).
 * @param theme - Tooltip theme.
 * @param remainingLabel - Label for the grouped row (e.g. "Remaining", "Resto").
 * @param formatValue - Value formatter.
 */
export function buildTooltipByThreshold(items: {name: string; value: number; color: string}[], threshold: number, theme: TooltipTheme, remainingLabel: string, formatValue: (v: number) => string = (v) => formatPercent(v, {digits: 1, signed: false})): string {
    if (items.length === 0) return '';

    const sorted = [...items].sort((a, b) => b.value - a.value);
    const visible = sorted.filter((i) => i.value >= threshold);
    const grouped = sorted.filter((i) => i.value < threshold);

    let html = '';
    for (const item of visible) {
        html += buildTooltipRow(escapeHtml(item.name), formatValue(item.value), item.color);
    }

    // Grouped small items — always at the very bottom
    html += buildRemainderRow(remainingLabel, grouped, formatValue, theme);

    return html;
}

// =============================================================================
// Chart grid colors (non-tooltip but commonly needed)
// =============================================================================

export interface ChartGridColors {
    textColor: string;
    gridColor: string;
}

/**
 * Standard grid colors for axes and split lines: the roles of the dashboard charts (`chartNeutrals().dashboard`), read
 * on `scope`, the chart's own element (`<html>` when omitted).
 */
export function buildGridColors(isDark: boolean, scope?: Element | null): ChartGridColors {
    const {dashboard} = chartNeutrals(isDark, scope);
    return {textColor: dashboard.text, gridColor: dashboard.gridLine};
}

// =============================================================================
// Mobile Tooltip Positioning & Auto-Hide
// =============================================================================

/**
 * ECharts tooltip `position` function that centers horizontally on the cursor
 * and places the tooltip ABOVE the finger on touch devices (with a larger gap).
 *
 * Use as: `tooltip: { position: tooltipPositionAboveFinger, ... }`
 */
export function tooltipPositionAboveFinger(point: [number, number], _params: unknown, _dom: unknown, _rect: unknown, size: {contentSize: [number, number]; viewSize: [number, number]}, opts?: {clampTop?: boolean}): [number, number] {
    const {clampTop = true} = opts ?? {};
    const tooltipW = size.contentSize[0];
    const tooltipH = size.contentSize[1];
    const viewW = size.viewSize[0];

    // Center horizontally on cursor
    let x = point[0] - tooltipW / 2;

    // On touch: larger gap above finger; on desktop: smaller gap
    const isTouch = 'ontouchstart' in window || navigator.maxTouchPoints > 0;
    const gap = isTouch ? 80 : 30;
    let y = point[1] - tooltipH - gap;
    if (clampTop && y < 0) y = 0;

    // Clamp horizontal to viewport
    if (x < 8) x = 8;
    if (x + tooltipW > viewW - 8) x = viewW - tooltipW - 8;

    return [x, y];
}

/**
 * ECharts tooltip `position` function that places the tooltip to the LEFT or RIGHT
 * of the cursor (whichever side has more space), pinned near the top.
 * This avoids covering area chart labels/emoji directly under the cursor.
 *
 * Use as: `tooltip: { position: tooltipPositionSide, ... }`
 */
export function tooltipPositionSide(point: [number, number], _params: unknown, _dom: unknown, _rect: unknown, size: {contentSize: [number, number]; viewSize: [number, number]}): [number, number] {
    const tooltipW = size.contentSize[0];
    const tooltipH = size.contentSize[1];
    const viewW = size.viewSize[0];
    const viewH = size.viewSize[1];

    const gapX = 36;

    // Place on the side with more space
    let x: number;
    if (point[0] > viewW / 2) {
        // Cursor on right half → tooltip on left
        x = point[0] - tooltipW - gapX;
    } else {
        // Cursor on left half → tooltip on right
        x = point[0] + gapX;
    }

    // Clamp horizontal
    if (x < 8) x = 8;
    if (x + tooltipW > viewW - 8) x = viewW - tooltipW - 8;

    // Vertically: pin near top of chart, but not above it
    let y = 8;
    if (y + tooltipH > viewH - 8) y = viewH - tooltipH - 8;
    if (y < 0) y = 0;

    return [x, y];
}

/**
 * Poll an element's bounding rect (position AND size) until it stops moving.
 *
 * A plain ResizeObserver only sees size changes, so it misses pure reflow shifts
 * caused by content ABOVE the chart settling later.
 */
function pollStableRect(el: HTMLElement, onStable: () => void, maxFrames = 180): void {
    let lastRect: DOMRect | null = null;
    let stableFrames = 0;
    let frame = 0;

    function check() {
        frame++;
        const rect = el.getBoundingClientRect();
        const same = lastRect !== null && rect.top === lastRect.top && rect.left === lastRect.left && rect.width === lastRect.width && rect.height === lastRect.height;
        stableFrames = same ? stableFrames + 1 : 0;
        lastRect = rect;

        if (stableFrames >= 2 || frame >= maxFrames) {
            onStable();
            return;
        }
        requestAnimationFrame(check);
    }

    requestAnimationFrame(check);
}

/**
 * On cold/mobile page load, surrounding layout can still be settling when ECharts
 * performs its first render, so it caches stale internal dimensions. Position-aware
 * tooltip functions then compute wildly wrong coordinates until a later resize.
 *
 * Run this ONLY once, immediately after the first full `setOption()` following
 * `echarts.init()`. It deliberately avoids repeated intermediate `resize()` calls:
 * each one forces a full internal ECharts re-render and can interrupt an already
 * visible tap-triggered tooltip on mobile.
 *
 * Uses 4 non-magic-number signals:
 *  1) immediate corrective resize right after first paint,
 *  2) rect-stability polling via rAF for late reflows above the chart,
 *  3) browser `load` + `document.fonts.ready` for cold-load resource/font settling,
 *  4) the flag face (K-13), when the first paint came before it: `document.fonts.ready` waits only for the faces the
 *     page has asked for, and canvas text asks for none, so the request of `chartFontReady` is awaited instead.
 */
export function scheduleFirstRenderStabilityFix(chart: ECharts, container: HTMLElement, afterResize?: (chart: ECharts) => void): void {
    const resizeOnce = () => {
        if (chart.isDisposed()) return;
        chart.resize();
        afterResize?.(chart);
    };

    resizeOnce();

    pollStableRect(container, resizeOnce);

    if (document.readyState !== 'complete') {
        window.addEventListener('load', resizeOnce, {once: true});
    }

    document.fonts?.ready
        ?.then(() => {
            resizeOnce();
        })
        .catch(() => {});

    if (!chartFontLoaded()) void chartFontReady().then(resizeOnce);
}

/**
 * Set up touch event handlers on a chart container for mobile tooltip behavior:
 * - Auto-hide tooltip 3s after finger lift
 *
 * Returns a cleanup function to remove listeners.
 *
 * @param container - The chart container element
 * @param getInstance - Function to get the current ECharts instance
 */
export function setupTooltipAutoHide(container: HTMLElement, getInstance: () => any | undefined): () => void {
    let hideTimer: ReturnType<typeof setTimeout> | null = null;

    function clearHideTimer() {
        if (hideTimer) {
            clearTimeout(hideTimer);
            hideTimer = null;
        }
    }

    function onTouchStart() {
        clearHideTimer();
    }

    function onTouchEnd() {
        clearHideTimer();
        const instance = getInstance();
        if (instance) {
            hideTimer = setTimeout(() => {
                instance.dispatchAction({type: 'hideTip'});
            }, 3000);
        }
    }

    container.addEventListener('touchstart', onTouchStart, {passive: true});
    container.addEventListener('touchend', onTouchEnd);
    container.addEventListener('touchcancel', onTouchEnd);

    return () => {
        clearHideTimer();
        container.removeEventListener('touchstart', onTouchStart);
        container.removeEventListener('touchend', onTouchEnd);
        container.removeEventListener('touchcancel', onTouchEnd);
    };
}
