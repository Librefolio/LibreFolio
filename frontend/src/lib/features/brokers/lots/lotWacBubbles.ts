/**
 * The per-lot performance bubbles of the WAC chart: the points out of the lot summaries, their place and size in each
 * mode, the ECharts series (connectors, bubbles, state centres) and the bubble's tooltip.
 *
 * The bubbles are the lots' opening markers (plan v3 round-2 §5/§6, migrated from the removed LotPerformanceBubbleChart).
 * The radius scales with the square root of a metric of the mode (absolute: open quantity; percentage: opening value);
 * the radius bounds and the zero dead band (`LOT_BUBBLE_ZERO_EPS`) live in `lotWacPriceChartHelpers.ts`.
 *
 * @module brokers/lots/lotWacBubbles
 */

import type * as echarts from 'echarts';
import {buildTooltipDivider, buildTooltipHeader, buildTooltipRow, buildTooltipTheme} from '$lib/components/charts/echartsTooltipHelpers';
import {safeDecimal, safeString} from '$lib/types';
import {ratioToPercent} from '$lib/utils/rangeChange';
import type {chartNeutrals} from '$lib/theme/chartTheme';
import {LOT_WAC_COLORS} from '$lib/theme/chartTheme';
import {themed} from '$lib/theme/themePair';
import {getBrokerColor, type BrokerLike} from '$lib/utils/broker/brokerColors';
import {escapeHtml} from '$lib/utils/core/escapeHtml';
import {formatCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
import {lotDisplayState, lotStateColor, lotStateSymbol, type LotDisplayState} from './lotStateVisual';
import type {DisplayMode, LotSummarySchema, MarketPriceLookupPoint} from './lotWacChartData';
import {lotBubbleRadius, lotBubbleSignColor, resolveMarketPriceAtOrBefore} from './lotWacPriceChartHelpers';
import type {LotWacLabels} from './lotWacLabels';
import {formatPercent} from '$lib/utils/core/formatPercent';
import {formatLotDate} from './lotWacTooltips';

export interface LotBubblePoint {
    lotId: number;
    openingDate: string;
    label: string;
    brokerId: number | null;
    brokerName: string;
    fillColor: string;
    priceAtOpening: number | null;
    openingUnitPrice: number | null;
    totalReturn: number | null;
    /** `totalReturn` in percent, moved on the backend's text (`ratioToPercent`): the % axis and the tooltip. */
    totalReturnPct: number | null;
    /** The backend's value per unit with all its P&L (`total_unit_value`): the height of the absolute bubble. */
    totalUnitValue: number | null;
    /** `null` when unknown (an FX rate is missing): shown as «—», never as 0. */
    totalPnl: number | null;
    openQuantity: number;
    originalQuantity: number;
    openingValue: number | null;
    assetIncome: number | null;
    estimatedAtCost: boolean;
    state: LotDisplayState;
    active: boolean;
}

export interface RenderableLotBubble {
    point: LotBubblePoint;
    baseY: number;
    /** Y of the connector's fixed vertex — the market price on the opening day ("prezzo di quel
     *  giorno"), so the segment starts on the price curve, not at the lot's cost basis. */
    connectorBaseY: number;
    yValue: number;
    metric: number;
    radius: number;
    offsetX: number;
}

/** What the bubble series and its tooltip read of the chart. */
export interface LotBubbleView {
    labels: LotWacLabels;
    currency: string;
    isDark: boolean;
    neutrals: ReturnType<typeof chartNeutrals>;
    /** A click on a bubble selects its lot: the pointer says so. */
    selectable: boolean;
    bubbleTooltip: (point: LotBubblePoint | null) => string;
}

function lotBubbleFillColor(brokerId: number | null, brokers: ReadonlyArray<BrokerLike>, isDark: boolean): string {
    if (brokerId == null) return themed(LOT_WAC_COLORS.noBrokerBubble, isDark);
    const colors = getBrokerColor(brokerId, brokers);
    return isDark ? colors.vivid : colors.vividLight;
}

export interface LotBubbleInput {
    lots: LotSummarySchema[];
    priceLookupPoints: MarketPriceLookupPoint[];
    selectedLotIds: ReadonlySet<number>;
    brokers: ReadonlyArray<BrokerLike>;
    brokerName: (brokerId: number | null) => string;
    isDark: boolean;
}

export function buildLotBubblePoints(input: LotBubbleInput): LotBubblePoint[] {
    const {lots, priceLookupPoints, selectedLotIds: lotSelectionSet, brokers, brokerName, isDark} = input;
    /** Clamp a known amount at 0 for the bubble metrics; an unknown one stays `null`. */
    const nonNegativeOrNull = (value: number | null): number | null => (value == null ? null : Math.max(0, value));
    const longLots = lots.filter((lot) => lot.direction === 'LONG');
    return longLots.map((lot) => {
        const priceAtOpening = resolveMarketPriceAtOrBefore(lot.opening_date, priceLookupPoints)?.absolute ?? null;
        const openQuantity = Math.max(0, safeDecimal(lot.open_quantity) ?? 0);
        const originalQuantity = Math.max(0, safeDecimal(lot.original_quantity) ?? 0);
        return {
            lotId: lot.lot_id,
            openingDate: lot.opening_date,
            label: formatLotDate(lot.opening_date),
            brokerId: lot.opening_broker_id,
            brokerName: brokerName(lot.opening_broker_id),
            fillColor: lotBubbleFillColor(lot.opening_broker_id, brokers, isDark),
            priceAtOpening,
            openingUnitPrice: safeDecimal(lot.opening_unit_price),
            totalReturn: safeDecimal(lot.total_return),
            totalReturnPct: ratioToPercent(safeString(lot.total_return)),
            totalUnitValue: safeDecimal(lot.total_unit_value),
            totalPnl: safeDecimal(lot.total_pnl),
            openQuantity,
            originalQuantity,
            openingValue: nonNegativeOrNull(safeDecimal(lot.original_cost)),
            assetIncome: safeDecimal(lot.asset_income),
            estimatedAtCost: safeString(lot.value_source) === 'ESTIMATED_AT_COST',
            state: lotDisplayState(openQuantity, originalQuantity),
            active: lotSelectionSet.size === 0 || lotSelectionSet.has(lot.lot_id),
        };
    });
}

function lotBubbleStateLabel(state: LotDisplayState, labels: LotWacLabels): string {
    if (state === 'OPEN') return labels.bubbleStateOpen;
    if (state === 'PARTIAL') return labels.bubbleStatePartial;
    return labels.bubbleStateClosed;
}

export function buildLotBubbleTooltip(point: LotBubblePoint | null, view: LotBubbleView): string {
    if (!point) return '';
    const {labels, currency, isDark} = view;
    const theme = buildTooltipTheme(isDark);
    const rows = [
        buildTooltipRow(escapeHtml(labels.bubbleOpeningDate), escapeHtml(formatLotDate(point.openingDate))),
        buildTooltipRow(escapeHtml(labels.broker), escapeHtml(point.brokerName), point.fillColor),
        buildTooltipRow(escapeHtml(labels.bubbleState), escapeHtml(lotBubbleStateLabel(point.state, labels)), lotStateColor(point.state, isDark)),
        buildTooltipRow(escapeHtml(labels.bubbleOpeningValue), escapeHtml(point.openingValue == null ? '—' : formatCurrencyAmountPlain(point.openingValue, currency))),
        buildTooltipRow(escapeHtml(labels.bubbleTotalPnl), point.totalPnl == null ? '—' : `<span style="color:${lotBubbleSignColor(point.totalPnl, isDark)}">${escapeHtml(formatCurrencyAmountPlain(point.totalPnl, currency))}</span>`),
        buildTooltipRow(escapeHtml(labels.bubbleTotalReturn), point.totalReturn == null ? '—' : `<span style="color:${lotBubbleSignColor(point.totalReturn, isDark)}">${escapeHtml(formatPercent(point.totalReturnPct))}</span>`),
    ];
    if (point.assetIncome == null || point.assetIncome > 0) {
        rows.push(buildTooltipRow(escapeHtml(labels.bubbleAssetIncome), escapeHtml(point.assetIncome == null ? '—' : formatCurrencyAmountPlain(point.assetIncome, currency))));
    }
    if (point.estimatedAtCost) {
        rows.push(buildTooltipRow(escapeHtml(labels.bubbleEstimatedAtCost), escapeHtml('•'), point.fillColor));
    }
    return `<div style="font-size:11px;color:${theme.textColor}">${buildTooltipHeader(escapeHtml(point.label), theme.textColor)}${buildTooltipDivider(theme.border)}${rows.join('')}</div>`;
}

export function buildRenderableLotBubbles(lotBubblePoints: LotBubblePoint[], displayMode: DisplayMode, scaleUnitPrice: (value: number | null) => number | null): RenderableLotBubble[] {
    const isAbsolute = displayMode === 'absolute';
    const renderable = lotBubblePoints
        .map((point) => {
            if (point.totalReturn == null || point.totalReturnPct == null) return null;
            if (isAbsolute) {
                // The bubble sits at the lot's value per unit with all its P&L, which the backend sends
                // (`total_unit_value`): cost per unit × (1 + total return), so same-asset lots with no distributions
                // land at the same height, and a price-less asset (transactions only) still gets a bubble. Both it
                // and the opening unit price are per single unit: rescale to the per-quote_base_quantity scale of the
                // price and WAC lines (×100 for a bond quoted at par). No-op for stocks (qbq=1).
                const baseY = scaleUnitPrice(point.openingUnitPrice);
                const yValue = scaleUnitPrice(point.totalUnitValue);
                if (baseY == null || yValue == null) return null;
                // Closed lots have no open quantity — size them by the original quantity instead so
                // they stay visible rather than collapsing to the minimum radius.
                const metric = point.openQuantity > 0 ? point.openQuantity : point.originalQuantity;
                // Connector's fixed vertex sits on the market price line at the opening day ("prezzo di
                // quel giorno") so the segment starts where the lot was created on the price curve, not
                // at its (often higher) cost basis. Same-day lots share this anchor → a single fan pivot.
                // Falls back to the cost basis when the asset has no market price on that date (e.g. a
                // matured / price-less instrument), preserving the old behaviour in that case.
                const connectorBaseY = point.priceAtOpening ?? baseY;
                return {point, baseY, connectorBaseY, yValue, metric};
            }
            return {point, baseY: 0, connectorBaseY: 0, yValue: point.totalReturnPct, metric: point.openingValue ?? 0};
        })
        .filter((entry): entry is {point: LotBubblePoint; baseY: number; connectorBaseY: number; yValue: number; metric: number} => entry != null);

    if (renderable.length === 0) return [];

    const metrics = renderable.map((entry) => entry.metric);
    const minMetric = Math.min(...metrics);
    const maxMetric = Math.max(...metrics);
    const withRadius: RenderableLotBubble[] = renderable.map((entry) => ({
        ...entry,
        radius: lotBubbleRadius(entry.metric, minMetric, maxMetric),
        offsetX: 0,
    }));

    // Fan out lots opened on the same day so N same-day lots render as N distinct bubbles
    // instead of a single overlapping blob. Offset is applied in pixels (symbolOffset) so the
    // logical [date, value] stays intact — tooltips, axis and connectors keep the true date.
    const byDate = new Map<string, RenderableLotBubble[]>();
    for (const entry of withRadius) {
        const bucket = byDate.get(entry.point.openingDate);
        if (bucket) bucket.push(entry);
        else byDate.set(entry.point.openingDate, [entry]);
    }
    // ISO 'YYYY-MM-DD' compares chronologically as plain strings → cheap min/max for edge detection.
    const minDate = withRadius.reduce((min, entry) => (entry.point.openingDate < min ? entry.point.openingDate : min), withRadius[0].point.openingDate);
    const maxDate = withRadius.reduce((max, entry) => (entry.point.openingDate > max ? entry.point.openingDate : max), withRadius[0].point.openingDate);
    for (const [date, bucket] of byDate) {
        if (bucket.length < 2) continue;
        // Step ≥ 2× the largest radius so adjacent same-day bubbles never overlap (2.1 leaves a thin gap;
        // 1.6 used to overlap because 1.6r < 2r).
        const step = Math.max(...bucket.map((entry) => entry.radius)) * 2.1;
        const count = bucket.length;
        // Anchor the fan so groups sitting on an axis edge grow INWARD instead of spilling past — and
        // getting clipped at (series use clip:true) — the plot edges: the earliest date grows rightwards
        // (offsets 0,1,2…), the latest grows leftwards (…-2,-1,0), interior dates stay centred. A lone
        // same-day group (min===max) matches the earliest-date branch → grows rightwards, so its bubbles
        // never fall left of the first x-value (fixes the reported "bubbles ending before the x-axis" clip).
        const anchor = date === minDate ? 'left' : date === maxDate ? 'right' : 'center';
        bucket.forEach((entry, index) => {
            const rel = anchor === 'left' ? index : anchor === 'right' ? index - (count - 1) : index - (count - 1) / 2;
            entry.offsetX = Math.round(rel * step);
        });
    }
    return withRadius;
}

/** Per-lot performance bubbles + dashed baseline→bubble connectors (ABS: from the lot's opening unit
 * price / cost basis; %: from the 0% baseline) + a small centre marker whose shape/colour encodes the
 * lot's open/partial/closed state. Empty selection = all visible lots highlighted; otherwise
 * non-selected bubbles are dimmed. */
export function buildLotBubbleSeries(renderable: RenderableLotBubble[], view: LotBubbleView): echarts.SeriesOption[] {
    const {labels, isDark, neutrals, selectable, bubbleTooltip} = view;
    if (renderable.length === 0) return [];

    const series: echarts.SeriesOption[] = [];

    // One connector per bubble. The base stays pinned to the true event x (opening date, no offset)
    // while the apex follows the bubble's fanned pixel position — the SAME +offsetX px applied to the
    // bubble's symbolOffset — so with N same-day lots you get N oblique lines spreading from the shared
    // event to each bubble instead of a single overlapping vertical. A `custom` renderItem is required
    // because the fan-out is a pixel offset, not a data-space shift: api.coord() re-resolves both
    // endpoints on every zoom/pan so each line stays glued to its bubble. Sign colour + baseY→yValue
    // height logic are unchanged. params.dataIndex is the original index, so renderable[…] stays aligned
    // even when dataZoom filters items out of the window.
    series.push({
        id: 'lot-bubble-connectors',
        name: 'lot-bubble-connectors',
        type: 'custom',
        silent: true,
        clip: true,
        z: 4,
        tooltip: {show: false},
        encode: {x: 0, y: 1},
        data: renderable.map((entry) => ({value: [entry.point.openingDate, entry.yValue]})),
        renderItem: (params: any, api: any) => {
            const entry = renderable[params.dataIndex];
            if (!entry) return null;
            const base = api.coord([entry.point.openingDate, entry.connectorBaseY]);
            const apex = api.coord([entry.point.openingDate, entry.yValue]);
            if (!base || !apex) return null;
            return {
                type: 'line',
                silent: true,
                shape: {x1: base[0], y1: base[1], x2: apex[0] + entry.offsetX, y2: apex[1]},
                style: {stroke: lotBubbleSignColor(entry.point.totalReturn ?? 0, isDark), lineWidth: 1.25, lineDash: [4, 4], opacity: entry.point.active ? 0.8 : 0.16},
            };
        },
    } as echarts.SeriesOption);

    series.push({
        id: 'lot-performance-bubbles',
        name: labels.bubbleSeriesName,
        type: 'scatter',
        symbol: 'circle',
        clip: true,
        z: 6,
        data: renderable.map((entry) => ({
            name: `lot-bubble-${entry.point.lotId}`,
            value: [entry.point.openingDate, entry.yValue],
            lotBubbleId: entry.point.lotId,
            point: entry.point,
            symbolSize: entry.radius * 2,
            symbolOffset: [entry.offsetX, 0],
            itemStyle: {
                color: entry.point.fillColor,
                borderColor: neutrals.lots.markerRing,
                borderWidth: entry.point.estimatedAtCost ? 2.5 : 1.5,
                borderType: entry.point.estimatedAtCost ? 'dashed' : 'solid',
                opacity: entry.point.active ? 0.9 : 0.22,
            },
            emphasis: {scale: true, itemStyle: {opacity: 1, borderColor: neutrals.lots.markerEmphasisRing, borderWidth: 2}},
        })),
        symbolSize: (_value: unknown, params: any) => params?.data?.symbolSize ?? 18,
        cursor: selectable ? 'pointer' : 'default',
        tooltip: {
            trigger: 'item',
            formatter: (param: any) => bubbleTooltip((param?.data?.point as LotBubblePoint | undefined) ?? null),
        },
    } as echarts.SeriesOption);

    // Centre marker: silent so hover/click fall through to the bubble beneath; shape + colour encode
    // the lot's open / partially-closed / closed state.
    series.push({
        id: 'lot-performance-bubble-centers',
        name: 'lot-performance-bubble-centers',
        type: 'scatter',
        clip: true,
        silent: true,
        z: 7,
        data: renderable.map((entry) => ({
            value: [entry.point.openingDate, entry.yValue],
            symbol: lotStateSymbol(entry.point.state),
            symbolOffset: [entry.offsetX, 0],
            itemStyle: {
                color: lotStateColor(entry.point.state, isDark),
                borderColor: neutrals.lots.markerRing,
                borderWidth: 1,
                opacity: entry.point.active ? 1 : 0.28,
            },
        })),
        symbolSize: 6,
        tooltip: {show: false},
    } as echarts.SeriesOption);

    // Legend-only keys explaining the bubble-centre state glyphs (open ● / partial ◆ / closed ▮).
    // Empty-data series so nothing is plotted; listed only for states actually present in the period.
    const presentStates = (['OPEN', 'PARTIAL', 'CLOSED'] as LotDisplayState[]).filter((state) => renderable.some((entry) => entry.point.state === state));
    for (const state of presentStates) {
        series.push({
            name: lotBubbleStateLabel(state, labels),
            type: 'scatter',
            data: [],
            symbol: lotStateSymbol(state),
            symbolSize: 10,
            silent: true,
            itemStyle: {color: lotStateColor(state, isDark)},
            tooltip: {show: false},
        } as echarts.SeriesOption);
    }

    return series;
}
