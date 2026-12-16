/**
 * The custody Gantt's data: the lots, their segments by lot, the days the axis spans and the lanes drawn.
 * Pure: the component's `$derived` calls it.
 *
 * @module brokers/lots/lotGanttData
 */

import {z} from 'zod';
import {schemas} from '$lib/api';
import {safeDecimal, safeNumber, safeString} from '$lib/types';
import {branchDepthForLaneKey, laneKeyForSegment, laneSortKey, parseDateToUtcMs, parseUnknownNumber, segmentIntersectsRange, thicknessForQuantity, type EventMarkerKind, type GanttMarkerEvent} from './lotGanttChartHelpers';

export type LotSummarySchema = z.infer<typeof schemas.LotSummarySchema>;
export type GanttSegmentSchema = z.infer<typeof schemas.GanttSegmentSchema>;
export type LotTimelineEventSchema = z.infer<typeof schemas.LotTimelineEventSchema>;

export interface LotModel {
    lotId: number;
    assetId: number;
    direction: 'LONG' | 'SHORT';
    openingBrokerId: number;
    openingDate: string;
    openingMs: number;
    originalQuantity: number;
    openQuantity: number;
    states: string[];
    lot: LotSummarySchema;
}

export interface SegmentModel {
    key: string;
    lotId: number;
    fragmentId: string;
    direction: 'LONG' | 'SHORT';
    custodyType: 'BROKER' | 'IN_TRANSIT';
    brokerId: number | null;
    sourceBrokerId: number | null;
    destinationBrokerId: number | null;
    quantity: number;
    /** `null` when the price has no rate to the target currency (shown as «—»). */
    unitPrice: number | null;
    startDate: string;
    endDate: string | null;
    startMs: number;
    endMs: number;
    sortEndMs: number;
    segment: GanttSegmentSchema;
}

export interface RenderedSegment extends SegmentModel {
    laneKey: string;
    laneIndex: number;
    parentLaneIndex: number | null;
    branchDepth: number;
    thickness: number;
    isOpen: boolean;
    isFirstInLane: boolean;
}

export interface RenderedLane {
    laneKey: string;
    laneIndex: number;
    parentLaneIndex: number | null;
    branchDepth: number;
    lotId: number;
    lot: LotModel;
    segments: RenderedSegment[];
    isOpen: boolean;
}

export interface SegmentDatum {
    name: string;
    value: [number, number, number, number];
    meta: RenderedSegment;
}

export interface LaneHighlightDatum {
    name: string;
    value: [number, number, number, number];
    meta: {segment: RenderedSegment; lotId: number; pulse: boolean; selected: boolean};
}

export interface EventMarkerDatum {
    name: string;
    value: [number, number];
    /** `events`: every event of the marker's point (same lane, same day), which its tooltip lists (Q-G29-1). */
    meta: {kind: EventMarkerKind; lotId: number; laneIndex: number; dateMs: number; date: string; quantity: number | null; label: string; events: GanttMarkerEvent[]};
}

/** One marker entry before the points are grouped: the glyph's kind and place, and the event behind it. */
export interface EventMarkerEntry {
    kind: EventMarkerKind;
    laneIndex: number;
    dateMs: number;
    event: GanttMarkerEvent;
    segment: RenderedSegment;
    date: string;
    quantity: number | null;
    labelKind: string | null;
}

export const DAY_MS = 24 * 60 * 60 * 1000;
export const LANE_ROW_HEIGHT = 30;

/** Local name for this chart's numeric unwrap, which treats "missing" as
 *  zero — a chart axis has no room for "unknown". The parsing itself is the
 *  shared `safeDecimal`; only the fallback is this file's own choice. */
const parseNumber = (value: unknown): number => safeDecimal(value) ?? 0;

export function buildGanttLotModels(lots: ReadonlyArray<LotSummarySchema>): LotModel[] {
    return lots
        .map((lot) => {
            const openingDate = safeString(lot.opening_date) ?? '';
            return {
                lotId: lot.lot_id,
                assetId: lot.asset_id,
                direction: lot.direction,
                openingBrokerId: lot.opening_broker_id,
                openingDate,
                openingMs: parseDateToUtcMs(openingDate) ?? 0,
                originalQuantity: Math.max(0, parseNumber(lot.original_quantity)),
                openQuantity: Math.max(0, parseNumber(lot.open_quantity)),
                states: lot.states ?? [],
                lot,
            };
        })
        .sort((a, b) => a.openingMs - b.openingMs || a.lotId - b.lotId);
}

export function buildSegmentModels(segments: ReadonlyArray<GanttSegmentSchema>): Map<number, SegmentModel[]> {
    const todayMs = Date.now();
    const grouped = new Map<number, SegmentModel[]>();

    for (const segment of segments) {
        const startDate = safeString(segment.start_date) ?? '';
        const endDate = safeString(segment.end_date);
        const startMs = parseDateToUtcMs(startDate);
        const endMs = endDate != null ? parseDateToUtcMs(endDate) : todayMs;
        if (startMs == null || endMs == null) continue;

        const lotSegments = grouped.get(segment.lot_id) ?? [];
        lotSegments.push({
            key: `${segment.fragment_id}:${startDate}:${endDate ?? 'open'}`,
            lotId: segment.lot_id,
            fragmentId: segment.fragment_id,
            direction: segment.direction,
            custodyType: segment.custody_type,
            brokerId: safeNumber(segment.broker_id),
            sourceBrokerId: safeNumber(segment.source_broker_id),
            destinationBrokerId: safeNumber(segment.destination_broker_id),
            quantity: Math.max(0, parseNumber(segment.quantity)),
            unitPrice: parseUnknownNumber(segment.unit_price),
            startDate,
            endDate,
            startMs,
            endMs,
            sortEndMs: endDate != null ? endMs : Number.MAX_SAFE_INTEGER,
            segment,
        });
        grouped.set(segment.lot_id, lotSegments);
    }

    for (const lotSegments of grouped.values()) {
        lotSegments.sort((a, b) => a.startMs - b.startMs || a.sortEndMs - b.sortEndMs || a.fragmentId.localeCompare(b.fragmentId));
    }

    return grouped;
}

export function computeAxisRange(segmentModelsByLot: Map<number, SegmentModel[]>, xAxisRange: {min: string; max: string} | null): {minMs: number; maxMs: number} | null {
    const fallbackMin =
        segmentModelsByLot.size > 0
            ? Math.min(
                  ...Array.from(segmentModelsByLot.values())
                      .flat()
                      .map((segment) => segment.startMs),
              )
            : null;
    const fallbackMax =
        segmentModelsByLot.size > 0
            ? Math.max(
                  ...Array.from(segmentModelsByLot.values())
                      .flat()
                      .map((segment) => segment.endMs),
              )
            : null;
    const minMs = xAxisRange?.min ? parseDateToUtcMs(xAxisRange.min) : fallbackMin;
    const maxMs = xAxisRange?.max ? parseDateToUtcMs(xAxisRange.max) : fallbackMax;

    if (minMs == null || maxMs == null) return null;
    if (maxMs > minMs) return {minMs, maxMs};
    return {minMs, maxMs: minMs + DAY_MS};
}

export function buildRenderedLanes(lotModels: LotModel[], segmentModelsByLot: Map<number, SegmentModel[]>, axisRangeMs: {minMs: number; maxMs: number} | null, openLotIdSet: ReadonlySet<number>): RenderedLane[] {
    // The incoming `lots` are already filtered by the shared Aperti|Chiusi toggle (LotsAnalysisPanel),
    // so render every lot model as-is; only range-intersection filtering happens below.
    const sourceLots = lotModels;
    const minMs = axisRangeMs?.minMs ?? null;
    const maxMs = axisRangeMs?.maxMs ?? null;
    const candidateLots = sourceLots.filter((lot) => (segmentModelsByLot.get(lot.lotId) ?? []).some((segment) => segmentIntersectsRange(segment, minMs, maxMs)));
    const qMax = Math.max(1, ...candidateLots.map((lot) => lot.originalQuantity), ...candidateLots.flatMap((lot) => (segmentModelsByLot.get(lot.lotId) ?? []).map((segment) => segment.quantity)));

    const lanes: RenderedLane[] = [];
    for (const lot of candidateLots) {
        const lotSegments = (segmentModelsByLot.get(lot.lotId) ?? []).filter((segment) => segmentIntersectsRange(segment, minMs, maxMs));
        const grouped = new Map<string, SegmentModel[]>();
        for (const segment of lotSegments) {
            const laneKey = laneKeyForSegment(segment);
            const laneSegments = grouped.get(laneKey) ?? [];
            laneSegments.push(segment);
            grouped.set(laneKey, laneSegments);
        }

        const sortedGroups = [...grouped.entries()]
            .map(([laneKey, laneSegments]) => [laneKey, laneSegments.sort((a, b) => a.startMs - b.startMs || a.sortEndMs - b.sortEndMs || a.fragmentId.localeCompare(b.fragmentId))] as const)
            .sort((a, b) => {
                const left = laneSortKey(a[1], a[0]);
                const right = laneSortKey(b[1], b[0]);
                return left[0] - right[0] || left[1] - right[1] || left[2].localeCompare(right[2]);
            });

        const originLaneIndex = sortedGroups.some(([laneKey]) => branchDepthForLaneKey(laneKey) === 0) ? lanes.length : null;
        for (const [laneKey, laneSegments] of sortedGroups) {
            const branchDepth = branchDepthForLaneKey(laneKey);
            const laneIndex = lanes.length;
            const segmentParentLaneIndex = branchDepth > 0 ? originLaneIndex : null;
            lanes.push({
                laneKey,
                laneIndex,
                parentLaneIndex: segmentParentLaneIndex,
                branchDepth,
                lotId: lot.lotId,
                lot,
                isOpen: openLotIdSet.has(lot.lotId),
                segments: laneSegments.map((segment, segmentIndex) => ({
                    ...segment,
                    laneKey,
                    laneIndex,
                    parentLaneIndex: segmentParentLaneIndex,
                    branchDepth,
                    thickness: thicknessForQuantity(segment.quantity, qMax, branchDepth > 0),
                    isOpen: segment.endDate == null,
                    isFirstInLane: segmentIndex === 0,
                })),
            });
        }
    }

    return lanes;
}
