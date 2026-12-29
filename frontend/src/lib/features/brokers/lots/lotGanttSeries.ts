/**
 * The three custom series of the custody Gantt: the lane highlight, the segments and the event markers.
 *
 * ECharts calls `renderItem` again at every zoom and after a selection-only update, long after the series were built:
 * the view answers with what is on screen at that moment, so it is read inside `renderItem`, never copied.
 *
 * @module brokers/lots/lotGanttSeries
 */

import {echarts} from '$lib/components/charts/echarts';
import {LOT_GANTT_COLORS, type chartNeutrals} from '$lib/theme/chartTheme';
import {withAlpha} from '$lib/theme/colorAlpha';
import {readableOn} from '$lib/theme/contrast';
import {themed} from '$lib/theme/themePair';
import {drawnText} from '$lib/components/charts/drawnText';
import type {BrokerLike} from '$lib/utils/broker/brokerColors';
import {formatAxisDate} from '$lib/utils/core/formatAxisDate';
import {maskableQuantity} from '$lib/utils/privacy/maskable';
import {estimateTextWidthPx, eventMarkerSymbol, segmentBaseColor, segmentOpacity} from './lotGanttChartHelpers';
import {LANE_ROW_HEIGHT, type EventMarkerDatum, type LaneHighlightDatum, type RenderedSegment, type SegmentDatum, type SegmentModel} from './lotGanttData';
import type {LotTranslate} from './lotChartShared';
import {formatLotQuantity} from './unifiedLotsTableHelpers';

const LANE_GAP_PX = 4;

/** What the series read of the chart. */
export interface LotGanttRenderView {
    t: LotTranslate;
    brokers: ReadonlyArray<BrokerLike>;
    brokerName: (brokerId: number | null) => string;
    highlights: LaneHighlightDatum[];
    segments: SegmentDatum[];
    markers: EventMarkerDatum[];
    isSelected: (lotId: number) => boolean;
    isPulsing: (lotId: number) => boolean;
    neutrals: ReturnType<typeof chartNeutrals>;
}

function buildTransitLabel(segment: SegmentModel, view: LotGanttRenderView): string {
    const {t, brokerName} = view;
    const translated = t('brokers.lots.states.IN_TRANSIT');
    const from = brokerName(segment.sourceBrokerId);
    const to = brokerName(segment.destinationBrokerId);
    const prefix = !translated || translated === 'brokers.lots.states.IN_TRANSIT' ? 'In transit' : translated;
    return `${prefix} · ${from} → ${to}`;
}

function lotWordText(t: LotTranslate): string {
    const translated = t('brokers.lots.lotWord');
    return !translated || translated === 'brokers.lots.lotWord' ? 'Lot' : translated;
}

/** Rough Latin-glyph width estimate (no canvas measureText available inside renderItem) —
 * good enough to pick which label variant fits before ECharts' own char-level `overflow:
 * 'truncate'` kicks in as a final safety net. */
/** Segment label with graceful degradation. Priority (kept longest first, per plan §3.4):
 * 1) date, 2) broker, 3) quantity, 4) the word "Lot" — so variants are built by dropping
 * from the END of that list first. */
function buildSegmentLabel(meta: RenderedSegment, availableWidthPx: number, view: LotGanttRenderView): string {
    const {t, brokerName} = view;
    const dateText = formatAxisDate(undefined, meta.startDate, true);

    if (meta.custodyType === 'IN_TRANSIT') {
        const transit = buildTransitLabel(meta, view);
        const withDate = `${dateText} · ${transit}`;
        if (estimateTextWidthPx(withDate) <= availableWidthPx) return withDate;
        if (estimateTextWidthPx(transit) <= availableWidthPx) return transit;
        return dateText;
    }

    const brokerText = brokerName(meta.brokerId);
    // The segment's label is narrow: its quantity is compact, as a table's (DF-8h-4); the tooltip has every digit.
    const qtyText = maskableQuantity(formatLotQuantity(meta.quantity, 'table'));
    const variants = [`${lotWordText(t)} ${dateText} · ${brokerText} · ${qtyText}`, `${dateText} · ${brokerText} · ${qtyText}`, `${dateText} · ${brokerText}`, dateText];
    for (const variant of variants) {
        if (estimateTextWidthPx(variant) <= availableWidthPx) return variant;
    }
    return variants.at(-1) ?? dateText;
}

export function buildLaneHighlightSeries(themeDark: boolean, view: LotGanttRenderView): any {
    return {
        name: '__lane-highlight',
        type: 'custom',
        silent: true,
        clip: false,
        tooltip: {show: false},
        z: 1,
        data: view.highlights,
        encode: {y: 0},
        renderItem: (params: any, api: any) => {
            const meta = view.highlights[params.dataIndex]?.meta as LaneHighlightDatum['meta'] | undefined;
            if (!meta) return null;
            const segment = meta.segment;
            const startCoord = api.coord([segment.startMs, segment.laneIndex]);
            const endCoord = api.coord([segment.endMs, segment.laneIndex]);
            const bandSize = (api.size?.([0, 1]) as number[] | undefined)?.[1] ?? LANE_ROW_HEIGHT;
            const barHeight = Math.min(segment.thickness + 6, Math.max(8, bandSize - 2));
            const coordSys = params.coordSys as {x: number; y: number; width: number; height: number};
            const rectShape = echarts.graphic.clipRectByRect(
                {
                    x: Math.min(startCoord[0], endCoord[0]) - 2,
                    y: startCoord[1] - barHeight / 2,
                    width: Math.max(5, Math.abs(endCoord[0] - startCoord[0]) + 4),
                    height: barHeight,
                },
                {
                    x: coordSys.x,
                    y: coordSys.y,
                    width: coordSys.width,
                    height: coordSys.height,
                },
            );
            if (!rectShape) return null;
            return {
                type: 'rect',
                silent: true,
                shape: {...rectShape, r: 8},
                style: {
                    fill: meta.pulse ? themed(LOT_GANTT_COLORS.pulseBand.fill, themeDark) : themed(LOT_GANTT_COLORS.highlightBand.fill, themeDark),
                    stroke: meta.pulse ? themed(LOT_GANTT_COLORS.pulseBand.stroke, themeDark) : themed(LOT_GANTT_COLORS.highlightBand.stroke, themeDark),
                    lineWidth: meta.pulse ? 2 : 1,
                    shadowBlur: meta.pulse ? 18 : 0,
                    shadowColor: meta.pulse ? LOT_GANTT_COLORS.pulseBand.glow : 'transparent',
                },
            };
        },
    };
}

export function buildSegmentSeries(themeDark: boolean, view: LotGanttRenderView): any {
    return {
        name: '__segments',
        type: 'custom',
        clip: false,
        z: 3,
        data: view.segments,
        renderItem: (params: any, api: any) => {
            const meta = view.segments[params.dataIndex]?.meta as RenderedSegment | undefined;
            if (!meta) return null;

            const startCoord = api.coord([meta.startMs, meta.laneIndex]);
            const endCoord = api.coord([meta.endMs, meta.laneIndex]);
            const coordSys = params.coordSys as {x: number; y: number; width: number; height: number};
            const laneBand = (api.size?.([0, 1]) as number[] | undefined)?.[1] ?? LANE_ROW_HEIGHT;
            const barHeight = Math.min(meta.thickness, Math.max(8, laneBand - LANE_GAP_PX));
            const rawX = Math.min(startCoord[0], endCoord[0]);
            const rawWidth = Math.max(3, Math.abs(endCoord[0] - startCoord[0]));

            // Keep partially out-of-range lots visible: ECharts still computes off-screen
            // coords (startCoord/endCoord are never clamped), then this clip trims the bar
            // to the plot rect instead of dropping it. Comparing the *unclamped* coords
            // against coordSys below is what lets us tell a truly clipped edge apart from
            // one that merely coincides with the plot boundary.
            const rectShape = echarts.graphic.clipRectByRect(
                {
                    x: rawX,
                    y: startCoord[1] - barHeight / 2,
                    width: rawWidth,
                    height: barHeight,
                },
                {
                    x: coordSys.x,
                    y: coordSys.y,
                    width: coordSys.width,
                    height: coordSys.height,
                },
            );
            if (!rectShape) return null;

            const isClippedLeft = rawX < coordSys.x - 0.5;
            const isClippedRight = rawX + rawWidth > coordSys.x + coordSys.width + 0.5;

            const {gantt} = view.neutrals.lots;
            const baseColor = segmentBaseColor(meta, themeDark, view.brokers);
            const selected = view.isSelected(meta.lotId);
            const pulsing = view.isPulsing(meta.lotId);
            const fill = meta.custodyType === 'IN_TRANSIT' ? withAlpha(baseColor, 0.35) : withAlpha(baseColor, segmentOpacity(meta));
            const borderColor = pulsing ? themed(LOT_GANTT_COLORS.pulseBand.stroke, themeDark) : selected ? view.neutrals.lots.gantt.selectedSegmentBorder : withAlpha(baseColor, themeDark ? 0.92 : 0.85);
            const label = buildSegmentLabel(meta, Math.max(0, rectShape.width - 24), view);
            const labelFits = rectShape.width >= 28;
            const edgeMarkerX = Math.max(coordSys.x + 4, Math.min(rectShape.x + 8, coordSys.x + coordSys.width - 6));
            const children: any[] = [
                {
                    type: 'rect',
                    shape: rectShape,
                    silent: false,
                    // ECharts custom-series limitation (confirmed against echarts 6 source,
                    // node_modules/echarts/lib/chart/custom/CustomSeries.js
                    // CustomSeriesModel.prototype.getDataParams): a renderItem group's CHILD
                    // shapes don't reliably resolve `params.dataIndex` for chart.on('click'),
                    // but ECharts explicitly reads `info` off the exact clicked element via
                    // customInnerStore(el).info and exposes it as `params.info` — this is the
                    // documented mechanism for per-child event metadata.
                    info: {lotId: meta.lotId},
                    cursor: 'pointer',
                    style: {
                        fill,
                        stroke: borderColor,
                        lineWidth: pulsing ? 3 : selected ? 2 : 1,
                        lineDash: meta.custodyType === 'IN_TRANSIT' ? [7, 4] : undefined,
                        shadowBlur: pulsing ? 22 : selected ? 10 : 0,
                        shadowColor: pulsing ? withAlpha(borderColor, 0.45) : withAlpha(baseColor, 0.18),
                    },
                },
            ];

            if (meta.isFirstInLane && meta.parentLaneIndex != null && !isClippedLeft) {
                const parentCoord = api.coord([meta.startMs, meta.parentLaneIndex]);
                const elbowX = Math.max(coordSys.x + 4, startCoord[0] - 12 - meta.branchDepth * 8);
                children.unshift({
                    type: 'polyline',
                    silent: true,
                    shape: {
                        points: [
                            [elbowX, parentCoord[1]],
                            [elbowX, startCoord[1]],
                            [Math.max(coordSys.x + 4, startCoord[0] - 2), startCoord[1]],
                        ],
                    },
                    style: {
                        stroke: view.neutrals.lots.gantt.lineageConnector,
                        lineWidth: 1.5,
                        fill: 'none',
                    },
                });
            }

            if (isClippedLeft) {
                // Segment starts before the visible range — a left-pointing chevron ("‹" arrow,
                // stroked not filled) replaces the usual opening dot to signal "this lot's story
                // continues off-screen" without reading as a heavy black triangle when selected.
                children.push({
                    type: 'polyline',
                    silent: true,
                    shape: {
                        points: [
                            [edgeMarkerX + 6, startCoord[1] - Math.min(7, barHeight / 2)],
                            [edgeMarkerX - 4, startCoord[1]],
                            [edgeMarkerX + 6, startCoord[1] + Math.min(7, barHeight / 2)],
                        ],
                    },
                    style: {stroke: borderColor, lineWidth: 2, fill: 'none', opacity: 0.9},
                });
            }

            if ((meta.isOpen || isClippedRight) && rectShape.width >= 24) {
                children.push({
                    type: 'polyline',
                    silent: true,
                    shape: {
                        points: [
                            [rectShape.x + rectShape.width - 10, startCoord[1] - Math.min(7, barHeight / 2)],
                            [rectShape.x + rectShape.width, startCoord[1]],
                            [rectShape.x + rectShape.width - 10, startCoord[1] + Math.min(7, barHeight / 2)],
                        ],
                    },
                    style: {stroke: borderColor, lineWidth: 2, fill: 'none', opacity: 0.9},
                });
            }

            if (labelFits) {
                children.push(
                    drawnText(
                        {
                            text: label,
                            fill: readableOn(fill, [gantt.segmentLabel, gantt.segmentLabelInverse], gantt.segmentGround),
                            fontSize: 11,
                            fontWeight: pulsing ? 700 : 600,
                            textAlign: 'left',
                            textVerticalAlign: 'middle',
                            overflow: 'truncate',
                            width: Math.max(0, rectShape.width - 24),
                        },
                        {silent: true, x: rectShape.x + 14, y: startCoord[1]},
                    ),
                );
            }

            return {type: 'group', children};
        },
    };
}

export function buildEventMarkerSeries(themeDark: boolean, view: LotGanttRenderView): any {
    return {
        name: '__event-markers',
        type: 'custom',
        clip: false,
        z: 6,
        // Q-G29-1: every marker has a tooltip; the chart's formatter tells the two series apart.
        tooltip: {show: true},
        data: view.markers,
        renderItem: (params: any, api: any) => {
            const meta = view.markers[params.dataIndex]?.meta as EventMarkerDatum['meta'] | undefined;
            if (!meta) return null;
            const coord = api.coord([meta.dateMs, meta.laneIndex]);
            const coordSys = params.coordSys as {x: number; width: number};
            if (coord[0] < coordSys.x - 10 || coord[0] > coordSys.x + coordSys.width + 10) return null;
            const color =
                meta.kind === 'SELL' || meta.kind === 'ADJUSTMENT_OUT'
                    ? themed(LOT_GANTT_COLORS.events.sell, themeDark)
                    : meta.kind === 'TRANSFER'
                      ? themed(LOT_GANTT_COLORS.events.transfer, themeDark)
                      : meta.kind === 'SPLIT'
                        ? themed(LOT_GANTT_COLORS.events.split, themeDark)
                        : meta.kind === 'REWARD'
                          ? themed(LOT_GANTT_COLORS.events.reward, themeDark)
                          : themed(LOT_GANTT_COLORS.events.buy, themeDark);
            return drawnText(
                {
                    text: eventMarkerSymbol(meta.kind),
                    fill: color,
                    stroke: view.neutrals.lots.markerRing,
                    lineWidth: 3,
                    fontSize: meta.kind === 'SPLIT' ? 18 : 15,
                    fontWeight: 800,
                    textAlign: 'center',
                    textVerticalAlign: 'middle',
                },
                {info: {lotId: meta.lotId}, cursor: 'pointer', x: coord[0], y: coord[1], silent: false},
            );
        },
    };
}
