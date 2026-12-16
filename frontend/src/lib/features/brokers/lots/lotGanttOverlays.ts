/**
 * The invisible hit targets over the custody Gantt: one a segment, one a marker point, placed from the chart's own
 * pixel mapping.
 *
 * @module brokers/lots/lotGanttOverlays
 */

import type * as echarts from 'echarts';
import {formatAxisDate} from '$lib/utils/core/formatAxisDate';
import {LANE_ROW_HEIGHT, type EventMarkerDatum, type SegmentDatum} from './lotGanttData';

/** Side of a marker's hit target (px): the glyph is 15–18 px. */
const MARKER_HIT_SIZE = 18;

/** The invisible hit target over one marker point (Q-G29-1), like `OverlayRect` over a segment: the segment's own
 * target covers the markers on its edges, so the canvas never sees their hover. `dataIndex` is the point's first
 * datum in `eventMarkerData`; its tooltip lists every event of the point. */
export interface MarkerOverlayRect {
    key: string;
    lotId: number;
    dataIndex: number;
    date: string;
    kinds: string;
    label: string;
    left: number;
    top: number;
    size: number;
}

/** Invisible, focusable per-segment hit target absolutely positioned over the ECharts custom
 * series (recomputed on every 'rendered' event, so it stays in sync with pan/zoom/resize).
 * Gives keyboard/assistive-tech users and Playwright a real DOM element to interact with,
 * since canvas-rendered custom series have no native accessibility hooks. Sized per rendered
 * SEGMENT (not per lane) so hover can drive the native ECharts tooltip via dispatchAction
 * with a precise dataIndex — see showSegmentTooltip/hideSegmentTooltip. */
export interface OverlayRect {
    lotId: number;
    dataIndex: number;
    left: number;
    top: number;
    width: number;
    height: number;
}

/** Recomputes the invisible per-segment hit targets (see OverlayRect) from the chart's
 * current pixel mapping. `convertToPixel` coordinates are already relative to the chart DOM
 * node's own top-left, which is exactly the coordinate space our absolutely-positioned
 * overlay `<button>`s need — no extra offset math against ancestor elements required. */
export function computeOverlayRects(chart: echarts.ECharts | undefined, axisRangeMs: {minMs: number; maxMs: number} | null, segmentSeriesData: SegmentDatum[]): OverlayRect[] {
    if (!chart) return [];
    const minMs = axisRangeMs?.minMs ?? null;
    const maxMs = axisRangeMs?.maxMs ?? null;
    if (minMs == null || maxMs == null) return [];

    const rects: OverlayRect[] = [];
    segmentSeriesData.forEach((datum, dataIndex) => {
        const meta = datum.meta;
        const clippedStartMs = Math.max(meta.startMs, minMs);
        const clippedEndMs = Math.min(meta.endMs, maxMs);
        if (clippedEndMs <= clippedStartMs) return; // outside visible range (defensive — should already be filtered)

        try {
            const left = chart.convertToPixel({xAxisIndex: 0, yAxisIndex: 0}, [clippedStartMs, meta.laneIndex]);
            const right = chart.convertToPixel({xAxisIndex: 0, yAxisIndex: 0}, [clippedEndMs, meta.laneIndex]);
            if (!left || !right) return;
            rects.push({
                lotId: meta.lotId,
                dataIndex,
                left: Math.min(left[0], right[0]),
                top: left[1] - Math.min(LANE_ROW_HEIGHT, Math.max(24, meta.thickness + 8)) / 2,
                width: Math.max(4, Math.abs(right[0] - left[0])),
                height: Math.min(LANE_ROW_HEIGHT, Math.max(24, meta.thickness + 8)),
            });
        } catch {
            // Chart not fully laid out yet (e.g. mid-resize) — skip this segment for this
            // pass, the next 'rendered'/resize event will recompute it.
        }
    });
    return rects;
}

/** The hit targets over the marker points (see MarkerOverlayRect): one per lane and day, after the segments' in
 * the DOM so they sit above them. */
export function computeMarkerOverlayRects(chart: echarts.ECharts | undefined, axisRangeMs: {minMs: number; maxMs: number} | null, eventMarkerData: EventMarkerDatum[], titlesOf: (meta: EventMarkerDatum['meta']) => string[]): MarkerOverlayRect[] {
    if (!chart) return [];
    const minMs = axisRangeMs?.minMs ?? null;
    const maxMs = axisRangeMs?.maxMs ?? null;
    if (minMs == null || maxMs == null) return [];

    const rects: MarkerOverlayRect[] = [];
    const points = new Map<string, MarkerOverlayRect>();
    eventMarkerData.forEach((datum, dataIndex) => {
        const meta = datum.meta;
        if (meta.dateMs < minMs || meta.dateMs > maxMs) return;
        const key = `${meta.laneIndex}:${meta.dateMs}`;
        const known = points.get(key);
        if (known) {
            known.kinds = `${known.kinds},${meta.kind}`;
            return;
        }
        try {
            const center = chart.convertToPixel({xAxisIndex: 0, yAxisIndex: 0}, [meta.dateMs, meta.laneIndex]);
            if (!center) return;
            const titles = titlesOf(meta);
            const rect: MarkerOverlayRect = {
                key,
                lotId: meta.lotId,
                dataIndex,
                date: meta.date,
                kinds: meta.kind,
                label: `${titles.join(', ')} — ${formatAxisDate(undefined, meta.date, true)}`,
                left: center[0] - MARKER_HIT_SIZE / 2,
                top: center[1] - MARKER_HIT_SIZE / 2,
                size: MARKER_HIT_SIZE,
            };
            points.set(key, rect);
            rects.push(rect);
        } catch {
            // Chart not laid out yet: the next 'rendered' event recomputes it.
        }
    });
    return rects;
}
