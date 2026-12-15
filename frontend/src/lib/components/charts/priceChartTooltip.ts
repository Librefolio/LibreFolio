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
import {formatFixed, formatPrice} from '$lib/utils/core/formatFixed';
import {formatDay, formatDayWithWeekday} from '$lib/utils/core/formatAxisDate';
import {signalLabelToHtml, type SignalLabelInfo} from '$lib/components/charts/signalLabel';
import type {CalendarReturnPointContext, RenderedSignal} from '$lib/components/charts/chartSignalContract';
import type {EventMarker} from './PriceChartFull.svelte';
import type {LineDataPoint} from './LineChart.svelte';
import {buildFittedTooltipRow, fitTooltipToWidth} from './echartsTooltipHelpers';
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

/** What the item tooltip of an event marker reads. */
export interface EventMarkerTooltipView {
    activeResolution: ChartResolution;
    eventColor: string;
    t: PriceTooltipTranslate;
}

/** The tooltip header, tagged with the ISO days it stands for (`data-tooltip-from` / `data-tooltip-to`, read by the specs: the text is translated). */
export function buildTooltipHeader(date: string, currentResolution: ChartResolution, t: PriceTooltipTranslate, bucketInfo?: BucketInfo): string {
    const asDay = (value: string): string => (/^\d+$/.test(value) ? dayOfAxisValue(Number(value)) : value.slice(0, 10));
    if (currentResolution === 'daily') {
        const day = asDay(date);
        return `<strong data-tooltip-from="${day}" data-tooltip-to="${day}">${formatDayWithWeekday(date)}</strong>`;
    }

    // The point stands for its bucket up to its own day, the last one with data: the period still running ends there.
    const info = bucketSpanUpTo(date, bucketInfo ?? {bucketStart: date, bucketEnd: date});
    const span = `data-tooltip-from="${info.bucketStart}" data-tooltip-to="${info.bucketEnd}"`;

    if (currentResolution === 'weekly') {
        return `<strong ${span}>${t('chart.tooltip.weekRange', {values: {start: formatDay(info.bucketStart), end: formatDay(info.bucketEnd)}})}</strong>`;
    }

    return `<strong ${span}>${t('chart.tooltip.monthLabel', {values: {month: formatMonthLabel(info.bucketEnd)}})}</strong><br/><span style="font-size:11px;opacity:0.8">${t('chart.tooltip.valueAt', {values: {date: formatDay(info.bucketEnd)}})}</span>`;
}

function formatEventEntry(marker: EventMarker, eventColor: string, includeDate: boolean, t: PriceTooltipTranslate): string {
    const dot = `<span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:${eventColor};margin-right:4px;"></span>`;
    let html = includeDate ? `<span style="font-size:11px;opacity:0.8">${formatDay(marker.date)}</span><br/>${dot}${escapeHtml(marker.type)}` : `${dot}${escapeHtml(marker.type)}`;

    if (marker.value !== undefined) {
        const isConverted = marker.originalValue !== undefined && marker.originalCurrency !== undefined;
        const currBadge = marker.currency ? ` <span style="font-size:10px;opacity:0.7">(${escapeHtml(marker.currencyFlag ?? '')} ${escapeHtml(marker.currency)})${isConverted ? ' 💱' : ''}</span>` : '';
        html += `<br/>💰 ${formatPrice(marker.value, {minDecimals: 4})}${currBadge}`;
        if (isConverted) {
            const origBadge = ` <span style="font-size:10px;opacity:0.7">(${escapeHtml(marker.originalCurrencyFlag ?? '')} ${escapeHtml(marker.originalCurrency ?? '')})</span>`;
            html += `<br/><span style="font-size:10px;opacity:0.7">${t('chart.tooltip.originalValue', {values: {value: formatPrice(marker.originalValue!, {minDecimals: 4})}})}${origBadge}</span>`;
            if (marker.fxRateDate) {
                const backfillHint = marker.fxDaysBack && marker.fxDaysBack > 0 ? ` ${t('chart.tooltip.fxDaysBack', {values: {days: formatFixed(marker.fxDaysBack, 0)}})}` : '';
                html += `<br/><span style="font-size:10px;opacity:0.6">${t('chart.tooltip.fxRateDate', {values: {date: formatDay(marker.fxRateDate)}})}${backfillHint}</span>`;
            }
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

/** The item tooltip of an event marker (its point at the daily resolution, its bucket on a coarser one); empty when the point carries none. */
export function buildEventMarkerTooltip(params: any, view: EventMarkerTooltipView): string {
    const {activeResolution, eventColor, t} = view;
    const marker = params.data?.marker as EventMarker | undefined;
    const bucketMarkers = (params.data?.markers as EventMarker[] | undefined) ?? (marker ? [marker] : []);
    if (bucketMarkers.length === 0) return '';

    const bucketDate = params.data?.value?.[0] ?? bucketMarkers[bucketMarkers.length - 1]?.date;
    const bucketInfo = params.data?.bucketInfo as BucketInfo | undefined;
    let html = buildTooltipHeader(bucketDate, activeResolution, t, bucketInfo);

    if (params.data?.bucketValue !== undefined) {
        html += `<br/>💰 ${formatPrice(Number(params.data.bucketValue), {minDecimals: 4})}`;
    }

    if (activeResolution === 'daily' && marker) {
        html += `<br/>${formatEventEntry(marker, eventColor, false, t)}`;
        return html;
    }

    html += `<br/><span style="font-size:11px;opacity:0.8">${t('chart.tooltip.eventsInPeriod')}</span>`;
    for (const bucketMarker of bucketMarkers) {
        html += `<br/>${formatEventEntry(bucketMarker, eventColor, true, t)}`;
    }
    return html;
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
    const bandHelperNames = new Set<string>();
    for (const sig of resolvedOverlaySignals) {
        if ((sig.seriesType ?? 'line') === 'band') {
            bandHelperNames.add(`${sig.label} Lower`);
            bandHelperNames.add(`${sig.label} Band`);
        }
    }
    const signalAxisMap = new Map<string, number>();
    const signalAxisLabelMap = new Map<number, string>();
    for (const sig of resolvedOverlaySignals) {
        const axisIndex = sig.yAxisIndex ?? 0;
        signalAxisMap.set(sig.label, axisIndex);
        if (axisIndex > 0 && !signalAxisLabelMap.has(axisIndex)) {
            signalAxisLabelMap.set(axisIndex, sig.axisLabel ?? `AXIS ${axisIndex}`);
        }
    }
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
        if (showMainDelta && axisIdx === 0 && firstValue !== null && !isGhost) {
            html += buildDeltaHtml(Number(value), firstValue, isPercentage);
        }
    }
    html += buildStaleTooltipHtml(staleLookup.get(date), fxStaleLookup.get(date), tooltipColors.staleWarning, staleLabel, fxStaleLabel);
    // No wider than the chart, minus ECharts' padding and tooltipPositionSide's 8 px
    // margins: on a phone a long name otherwise pushed the value off-screen.
    const chartWidth = view.chartWidth();
    return chartWidth > 0 ? fitTooltipToWidth(html, chartWidth - 32) : html;
}
