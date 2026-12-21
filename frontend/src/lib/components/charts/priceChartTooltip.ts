/**
 * The tooltips of the full price chart (`PriceChartFull`): the header that names the day or the period, the axis tooltip
 * (one row per series under the pointer, the delta from the first point, the stale warning) and the item tooltip of an
 * event marker. They are HTML that ECharts sets as `innerHTML`, so every text that comes from outside is escaped here.
 *
 * Pure: the component builds a view with what it knows at draw time and, in `chartWidth`, what only the hover can read;
 * it keeps the state, the caches, the observers and the translator.
 *
 * @module components/charts/priceChartTooltip
 */
import {escapeHtml} from '$lib/utils/core/escapeHtml';
import {dayOfAxisValue} from '$lib/utils/stepSeries';
import {truncateName} from '$lib/utils/text';
import {formatExactDecimal, formatFixed, formatPrice} from '$lib/utils/core/formatFixed';
import {formatPercent} from '$lib/utils/core/formatPercent';
import {CHART_TOOLTIP_COLORS} from '$lib/theme/chartTheme';
import {formatDay, formatDayWithWeekday} from '$lib/utils/core/formatAxisDate';
import {signalLabelToHtml, type SignalLabelInfo} from '$lib/components/charts/signalLabel';
import type {CalendarReturnPointContext, RenderedSignal} from '$lib/components/charts/chartSignalContract';
import type {EventMarker} from './PriceChartFull.svelte';
import type {LineDataPoint} from './LineChart.svelte';
import {buildFittedTooltipBlockRow, buildFittedTooltipRow, fitTooltipToWidth} from './echartsTooltipHelpers';
import {buildDeltaHtml, buildStaleTooltipHtml, bucketSpanUpTo, formatMonthLabel, formatTruncatedGhostLabel, splitGhostLabel, type BucketInfo, type StaleLabel} from './priceChartHelpers';
import type {ChartResolution} from './timeSeriesAggregation';

/** The translator of the component (`$t`): a key and its values. */
export type PriceTooltipTranslate = (key: string, options?: {values?: Record<string, string | number>}) => string;

/** The two colours of the tooltip's smaller print: the aside lines and the stale warning. */
export interface PriceTooltipColors {
    aside: string;
    staleWarning: string;
}

/** What the axis tooltip reads: values fixed at draw time, and `chartWidth`, read at each hover. */
export interface PriceAxisTooltipView {
    activeResolution: ChartResolution;
    bucketInfoByDate: ReadonlyMap<string, BucketInfo>;
    resolvedOverlaySignals: ReadonlyArray<Pick<RenderedSignal, 'label' | 'seriesType' | 'yAxisIndex' | 'axisLabel'>>;
    resolvedLineData: ReadonlyArray<LineDataPoint>;
    hasOriginalValues: boolean;
    ghostLabel: string;
    displayCurrencyProp: string | undefined;
    displayCurrencyFlag: string | undefined;
    mainCurrencyProp: string | undefined;
    mainCurrencyFlagProp: string | undefined;
    mainSeriesName: string;
    mainIconUrl: string | null | undefined;
    mainAssetType: string | null | undefined;
    overlaySignalInfoMap: ReadonlyMap<string, SignalLabelInfo> | undefined;
    mainPointContext: ReadonlyMap<string, CalendarReturnPointContext> | undefined;
    overlayPointMeta: ReadonlyMap<string, LineDataPoint>;
    isPercentage: boolean;
    showMainDelta: boolean;
    staleLookup: ReadonlyMap<string, number>;
    fxStaleLookup: ReadonlyMap<string, number>;
    staleLabel: StaleLabel | undefined;
    fxStaleLabel: StaleLabel | undefined;
    tooltipColors: PriceTooltipColors;
    t: PriceTooltipTranslate;
    /** The chart's width in px, read at each hover (0 when the chart is gone). */
    chartWidth: () => number;
}

/** The line the markers sit on, named under the events with the unit of its value. */
export interface EventTooltipLine {
    name: string;
    currency?: string;
    currencyFlag?: string;
    /** The line is drawn as a change from the start, so its value is a percentage. */
    isPercentage: boolean;
}

/** What the item tooltip of an event marker reads. */
export interface EventMarkerTooltipView {
    activeResolution: ChartResolution;
    line: EventTooltipLine;
    t: PriceTooltipTranslate;
}

/** What the header of a tooltip stands for: the ISO days, its title and, for a month, the day its value is of. */
export function describeTooltipPeriod(date: string, currentResolution: ChartResolution, t: PriceTooltipTranslate, bucketInfo?: BucketInfo): {span: string; title: string; note: string | null} {
    const asDay = (value: string): string => (/^\d+$/.test(value) ? dayOfAxisValue(Number(value)) : value.slice(0, 10));
    // `data-tooltip-from` / `data-tooltip-to`: read by the specs, since the text is translated.
    const spanOf = (from: string, to: string): string => `data-tooltip-from="${from}" data-tooltip-to="${to}"`;
    if (currentResolution === 'daily') {
        const day = asDay(date);
        return {span: spanOf(day, day), title: formatDayWithWeekday(date), note: null};
    }

    // The point stands for its bucket up to its own day, the last one with data: the period still running ends there.
    const info = bucketSpanUpTo(date, bucketInfo ?? {bucketStart: date, bucketEnd: date});
    const span = spanOf(info.bucketStart, info.bucketEnd);

    if (currentResolution === 'weekly') {
        return {span, title: t('chart.tooltip.weekRange', {values: {start: formatDay(info.bucketStart), end: formatDay(info.bucketEnd)}}), note: null};
    }

    return {span, title: t('chart.tooltip.monthLabel', {values: {month: formatMonthLabel(info.bucketEnd)}}), note: t('chart.tooltip.valueAt', {values: {date: formatDay(info.bucketEnd)}})};
}

/** The tooltip header of the line charts. */
export function buildTooltipHeader(date: string, currentResolution: ChartResolution, t: PriceTooltipTranslate, bucketInfo?: BucketInfo): string {
    const {span, title, note} = describeTooltipPeriod(date, currentResolution, t, bucketInfo);
    return `<strong ${span}>${title}</strong>` + (note === null ? '' : `<br/><span style="font-size:11px;opacity:0.8">${escapeHtml(note)}</span>`);
}

/** What the rows of an axis tooltip need to know of the overlays: the helper series of the bands, which have no row, and each signal's axis with its name. */
export function overlayTooltipIndex(signals: ReadonlyArray<{label: string; seriesType?: string; yAxisIndex?: number; axisLabel?: string}>): {bandHelperNames: Set<string>; signalAxisMap: Map<string, number>; signalAxisLabelMap: Map<number, string>} {
    const bandHelperNames = new Set<string>();
    const signalAxisMap = new Map<string, number>();
    const signalAxisLabelMap = new Map<number, string>();
    for (const sig of signals) {
        if ((sig.seriesType ?? 'line') === 'band') {
            bandHelperNames.add(`${sig.label} Lower`);
            bandHelperNames.add(`${sig.label} Band`);
        }
        const axisIndex = sig.yAxisIndex ?? 0;
        signalAxisMap.set(sig.label, axisIndex);
        if (axisIndex > 0 && !signalAxisLabelMap.has(axisIndex)) signalAxisLabelMap.set(axisIndex, sig.axisLabel ?? `AXIS ${axisIndex}`);
    }
    return {bandHelperNames, signalAxisMap, signalAxisLabelMap};
}

const ASIDE_STYLE = 'font-size:10px;opacity:0.7';

/** The type's badge: the backend's emoji and the translated type (the raw type when the catalogue has no word for it), in the type's role colours. */
function eventBadge(marker: EventMarker, t: PriceTooltipTranslate): string {
    const key = `assetDetail.eventType.${marker.type}`;
    const translated = t(key);
    const label = translated && translated !== key ? translated : marker.type;
    const {text, background} = CHART_TOOLTIP_COLORS.eventBadge(marker.type);
    const emoji = marker.emoji ? `${escapeHtml(marker.emoji)} ` : '';
    return `<span style="display:inline-block;padding:0 6px;border-radius:9px;font-size:11px;color:${text};background:${background}">${emoji}${escapeHtml(label)}</span>`;
}

/** What an event is worth, in bold: a split is its ratio (one number, no currency), any other event its amount with its currency. */
function eventAmount(marker: EventMarker): string {
    if (marker.value === undefined) return '';
    if (marker.type === 'SPLIT') return `<strong>${formatExactDecimal(marker.value)}</strong>`;
    const isConverted = marker.originalValue !== undefined && marker.originalCurrency !== undefined;
    // Not bold when it stands in a compact row, whose value cell is bold as a whole.
    const currencyBadge = marker.currency ? ` <span style="${ASIDE_STYLE};font-weight:400">(${escapeHtml(marker.currencyFlag ?? '')} ${escapeHtml(marker.currency)})${isConverted ? ' 💱' : ''}</span>` : '';
    return `<strong>${formatPrice(marker.value, {minDecimals: 4})}</strong>${currencyBadge}`;
}

/** What follows an event's amount: «per N units» for a quote with a known base, «ratio» for a split. */
function eventAmountNote(marker: EventMarker, t: PriceTooltipTranslate): string {
    if (marker.value === undefined) return '';
    if (marker.type === 'SPLIT') return t('chart.tooltip.splitRatio');
    return marker.quoteBase !== undefined ? t('chart.tooltip.perUnits', {values: {base: marker.quoteBase}}) : '';
}

/** The lines an event may add under its amount: the original value and the exchange date of a converted one, the notes, the compared asset. */
function eventExtraLines(marker: EventMarker, t: PriceTooltipTranslate): string {
    let html = '';
    if (marker.value !== undefined && marker.originalValue !== undefined && marker.originalCurrency !== undefined) {
        const origBadge = ` <span style="${ASIDE_STYLE}">(${escapeHtml(marker.originalCurrencyFlag ?? '')} ${escapeHtml(marker.originalCurrency)})</span>`;
        html += `<br/><span style="${ASIDE_STYLE}">${t('chart.tooltip.originalValue', {values: {value: formatPrice(marker.originalValue, {minDecimals: 4})}})}${origBadge}</span>`;
        if (marker.fxRateDate) {
            const backfillHint = marker.fxDaysBack && marker.fxDaysBack > 0 ? ` ${t('chart.tooltip.fxDaysBack', {values: {days: formatFixed(marker.fxDaysBack, 0)}})}` : '';
            html += `<br/><span style="font-size:10px;opacity:0.6">${t('chart.tooltip.fxRateDate', {values: {date: formatDay(marker.fxRateDate)}})}${backfillHint}</span>`;
        }
    }
    if (marker.notes) {
        html += `<br/>📝 ${escapeHtml(marker.notes)}`;
    }
    if (marker.assetLabel) {
        const sigDot = marker.signalColor ? `<span style="display:inline-block;width:6px;height:6px;border-radius:50%;background:${marker.signalColor};margin-right:3px;"></span>` : '';
        html += `<br/>🔗 ${sigDot}${escapeHtml(truncateName(marker.assetLabel))}`;
    }
    return html;
}

/** One event on its own: the badge, then the amount in bold with its base, then the extra lines. */
function formatEventBlock(marker: EventMarker, includeDate: boolean, t: PriceTooltipTranslate): string {
    const day = includeDate ? `<span style="font-size:11px;opacity:0.8">${formatDay(marker.date)}</span><br/>` : '';
    const noteHtml = eventAmountNote(marker, t);
    const amount = eventAmount(marker);
    const amountLine = amount ? `<br/>${amount}${noteHtml ? ` <span style="${ASIDE_STYLE}">${noteHtml}</span>` : ''}` : '';
    return `${day}${eventBadge(marker, t)}${amountLine}${eventExtraLines(marker, t)}`;
}

/** Several events of one day, one row each: the badge on the left, the amount on the right; the base is said once under the list. */
function formatEventRows(markers: EventMarker[], t: PriceTooltipTranslate): string {
    const rows = markers.map((marker) => `${buildFittedTooltipBlockRow(eventBadge(marker, t), eventAmount(marker))}${eventExtraLines(marker, t).replace(/^<br\/>/, '')}`);
    // The events of one day are of one line, so one base serves all their amounts.
    const quoted = markers.find((marker) => marker.type !== 'SPLIT' && marker.value !== undefined && marker.quoteBase !== undefined);
    const footerParts = [quoted ? t('chart.tooltip.amountsPerUnits', {values: {base: quoted.quoteBase!}}) : '', markers.some((marker) => marker.type === 'SPLIT') ? t('chart.tooltip.splitRatio') : ''].filter(Boolean);
    const footer = footerParts.length ? `<div style="${ASIDE_STYLE};text-align:right">${footerParts.join(' · ')}</div>` : '';
    return `<div style="margin-top:3px">${rows.join('')}</div>${footer}`;
}

/** The line under the events: its name with its unit, and its value there (a percentage when the chart shows the change from the start). */
function formatEventLine(markers: EventMarker[], bucketValue: number | undefined, line: EventTooltipLine): string {
    if (bucketValue === undefined) return '';
    const compared = markers[0]?.assetLabel;
    const currencyBadge = !compared && line.currency ? ` <span style="${ASIDE_STYLE}">(${escapeHtml(line.currencyFlag ?? '')} ${escapeHtml(line.currency)})</span>` : '';
    const value = line.isPercentage ? formatPercent(bucketValue, {digits: 4, signed: false}) : formatPrice(bucketValue, {minDecimals: 4});
    return `<div style="margin:4px 0 2px;border-top:1px solid;opacity:0.2"></div>${buildFittedTooltipBlockRow(`${escapeHtml(truncateName(compared ?? line.name))}${currencyBadge}`, value)}`;
}

/**
 * The item tooltip of an event marker: the day (or period) in the header, then the events of that spot, then the line they sit on.
 * One event is written whole; two or more of one day are one compact row each; a period lists each event with its own day.
 * Every type of the spot is listed, not only the series under the pointer (`buildEventScatterGroups` puts them all on the point).
 * Empty when the point carries no marker.
 */
export function buildEventMarkerTooltip(params: any, view: EventMarkerTooltipView): string {
    const {activeResolution, line, t} = view;
    const marker = params.data?.marker as EventMarker | undefined;
    const markers = (params.data?.markers as EventMarker[] | undefined) ?? (marker ? [marker] : []);
    if (markers.length === 0) return '';

    const bucketDate = params.data?.value?.[0] ?? markers[markers.length - 1]?.date;
    const bucketInfo = params.data?.bucketInfo as BucketInfo | undefined;
    let html = buildTooltipHeader(bucketDate, activeResolution, t, bucketInfo);

    if (activeResolution === 'daily') {
        html += markers.length === 1 ? `<br/>${formatEventBlock(markers[0], false, t)}` : formatEventRows(markers, t);
    } else {
        html += `<br/><span style="font-size:11px;opacity:0.8">${t('chart.tooltip.eventsInPeriod')}</span>`;
        for (const bucketMarker of markers) {
            html += `<br/>${formatEventBlock(bucketMarker, true, t)}`;
        }
    }
    const bucketValue = params.data?.bucketValue;
    return html + formatEventLine(markers, bucketValue === undefined ? undefined : Number(bucketValue), line);
}

/** The axis tooltip: the header of the day or period under the pointer, one row per series, the delta from the first point and the stale warning, fitted to the chart's width. */
export function buildAxisTooltip(params: any, view: PriceAxisTooltipView): string {
    const {
        activeResolution,
        bucketInfoByDate,
        resolvedOverlaySignals,
        resolvedLineData,
        hasOriginalValues,
        ghostLabel,
        displayCurrencyProp,
        displayCurrencyFlag,
        mainCurrencyProp,
        mainCurrencyFlagProp,
        mainSeriesName,
        mainIconUrl,
        mainAssetType,
        overlaySignalInfoMap,
        mainPointContext,
        overlayPointMeta,
        isPercentage,
        showMainDelta,
        staleLookup,
        fxStaleLookup,
        staleLabel,
        fxStaleLabel,
        tooltipColors,
        t,
    } = view;
    const items = Array.isArray(params) ? params : [params];
    if (!items.length) return '';
    const date = String(items[0].axisValue || items[0].name || '');
    let html = buildTooltipHeader(date, activeResolution, t, bucketInfoByDate.get(date));
    const {bandHelperNames, signalAxisMap, signalAxisLabelMap} = overlayTooltipIndex(resolvedOverlaySignals);
    const shownNames = new Set<string>();
    const firstValue = resolvedLineData.find((point) => !point.missing)?.value ?? null;
    const conversionActive = hasOriginalValues && displayCurrencyProp && displayCurrencyFlag;
    for (const p of items) {
        if (p.seriesName === 'Pending' || p.seriesName === '__baseline__' || p.seriesName === '__overview__' || p.seriesType === 'scatter' || String(p.seriesName).startsWith('Events: ')) continue;
        if (bandHelperNames.has(p.seriesName)) continue;
        const rawVal = p.value;
        const value = typeof rawVal === 'object' && rawVal?.value !== undefined ? rawVal.value : rawVal;
        if (value === null || value === undefined) continue;
        if (shownNames.has(p.seriesName)) continue;
        shownNames.add(p.seriesName);
        const suffix = isPercentage ? '%' : '';
        const isGhost = hasOriginalValues && p.seriesName === ghostLabel;
        const axisIdx = isGhost ? 0 : (signalAxisMap.get(p.seriesName) ?? 0);
        const valueSuffix = axisIdx === 0 ? suffix : '';
        const axisLabel = signalAxisLabelMap.get(axisIdx);
        const axisNoteHtml = axisLabel ? ` <span style="font-size:10px;color:${tooltipColors.aside}">[${escapeHtml(axisLabel)}]</span>` : '';

        // Use signalLabelToHtml for proper icon rendering. The label (crown, icon, name)
        // gives way on a narrow chart, ending in an ellipsis; the currency travels with
        // the value and both stay whole (buildFittedTooltipRow). `&nbsp;`, not a space:
        // the value part starts its own flex item, where a leading space collapses.
        let labelHtml: string;
        let currencyHtml = '';
        let isGhostRow = false;
        if (isGhost) {
            // Ghost label: "💱 Name (flag CUR)" — the name may shrink, the currency stays.
            const ghostDot = `<span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:${p.color};margin-right:4px;"></span>`;
            const ghostParts = splitGhostLabel(formatTruncatedGhostLabel(ghostLabel));
            labelHtml = `${ghostDot}<span title="${escapeHtml(ghostLabel)}">${escapeHtml(ghostParts.name)}</span>`;
            if (ghostParts.currency) currencyHtml = `&nbsp;${escapeHtml(ghostParts.currency)}`;
            isGhostRow = true;
        } else {
            const sigInfo = overlaySignalInfoMap?.get(p.seriesName);
            if (sigInfo) {
                // Append (flag currency) to overlay signal labels. A ghost signal carries
                // its currency in its label: split it off, so it stays whole too.
                let overlayLabel = truncateName(sigInfo.label);
                if (sigInfo.isGhost) {
                    const ghostParts = splitGhostLabel(formatTruncatedGhostLabel(sigInfo.label));
                    overlayLabel = ghostParts.name;
                    if (ghostParts.currency) currencyHtml = `&nbsp;${escapeHtml(ghostParts.currency)}`;
                } else if (sigInfo.currency) {
                    currencyHtml = `&nbsp;<span style="font-size:10px;opacity:0.7">(${escapeHtml(sigInfo.currencyFlag || '')} ${escapeHtml(sigInfo.currency)})</span>`;
                }
                labelHtml = signalLabelToHtml({...sigInfo, label: overlayLabel}, undefined, {inline: true});
                if (sigInfo.isGhost) isGhostRow = true;
            } else if (p.seriesName === mainSeriesName) {
                // Main signal: 💱(flag currency) when conversion active, (flag currency) when not
                let mainLabel: string;
                if (conversionActive) {
                    mainLabel = mainSeriesName;
                    currencyHtml = `&nbsp;<span style="font-size:10px">(${escapeHtml(displayCurrencyFlag ?? '')} ${escapeHtml(displayCurrencyProp ?? '')}) 💱</span>`;
                } else if (mainCurrencyProp) {
                    mainLabel = mainSeriesName;
                    currencyHtml = `&nbsp;<span style="font-size:10px">(${escapeHtml(mainCurrencyFlagProp || '')} ${escapeHtml(mainCurrencyProp)})</span>`;
                } else {
                    mainLabel = mainSeriesName;
                }
                labelHtml = signalLabelToHtml(
                    {
                        label: truncateName(mainLabel),
                        iconUrl: mainIconUrl,
                        assetType: mainAssetType,
                        isCrown: true,
                    },
                    undefined,
                    {inline: true},
                );
            } else {
                const colorDot = `<span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:${p.color};margin-right:4px;"></span>`;
                labelHtml = `${colorDot}${escapeHtml(truncateName(String(p.seriesName ?? '')))}`;
            }
        }
        let rowHtml = buildFittedTooltipRow(labelHtml, `${currencyHtml}: ${formatPrice(Number(value), {minDecimals: 4})}${valueSuffix}${axisNoteHtml}`);
        if (p.seriesName === mainSeriesName) {
            const context = mainPointContext?.get(date);
            if (context) {
                const referenceObservation = context.referencePriceDate && context.referencePriceDate !== context.referenceTargetDate ? ` · ${t('chart.tooltip.valueAt', {values: {date: formatDay(context.referencePriceDate)}})}` : '';
                rowHtml += `<br/><span style="font-size:10px;color:${tooltipColors.aside}">↩ ${formatDay(context.referenceTargetDate)}${referenceObservation}</span>`;
                if (context.currentPriceDate !== date) {
                    rowHtml += `<br/><span style="font-size:10px;color:${tooltipColors.aside}">📅 ${t('chart.tooltip.valueAt', {values: {date: formatDay(context.currentPriceDate)}})}</span>`;
                }
                if (context.currentFxDate || context.referenceFxDate) {
                    rowHtml += `<br/><span style="font-size:10px;color:${tooltipColors.aside}">💱 ${context.currentFxDate ? formatDay(context.currentFxDate) : '—'} / ${context.referenceFxDate ? formatDay(context.referenceFxDate) : '—'}</span>`;
                }
            }
        }
        const representativePoint = overlayPointMeta.get(`${p.seriesName}|${date}`);
        if (representativePoint?.representativeDate && representativePoint.representativeDate !== date) {
            rowHtml += ` <span style="font-size:10px;color:${tooltipColors.aside}">(${t('chart.tooltip.valueAt', {values: {date: formatDay(representativePoint.representativeDate)}})})</span>`;
        }
        if (isGhostRow) {
            rowHtml = `<span style="opacity:0.7">${rowHtml}</span>`;
        }
        html += `<br/>${rowHtml}`;
        // Show delta from first visible point for the main axis (yAxisIndex 0)
        // In percentage view the row already is the change from the start: a delta would only repeat it.
        if (showMainDelta && !isPercentage && axisIdx === 0 && firstValue !== null && !isGhost) {
            html += buildDeltaHtml(Number(value), firstValue);
        }
    }
    html += buildStaleTooltipHtml(staleLookup.get(date), fxStaleLookup.get(date), tooltipColors.staleWarning, staleLabel, fxStaleLabel);
    // No wider than the chart, minus ECharts' padding and tooltipPositionSide's 8 px
    // margins: on a phone a long name otherwise pushed the value off-screen.
    const chartWidth = view.chartWidth();
    return chartWidth > 0 ? fitTooltipToWidth(html, chartWidth - 32) : html;
}
