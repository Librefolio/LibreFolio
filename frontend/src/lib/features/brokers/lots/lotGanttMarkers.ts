/**
 * The event markers of the custody Gantt: from the lot events of the response, or inferred from the segments when the
 * response holds none.
 *
 * @module brokers/lots/lotGanttMarkers
 */

import {safeString} from '$lib/types';
import {translateOr} from '$lib/utils/core/translateOr';
import {eventMarkerLabelKey, ganttMarkerEvent, groupMarkerEvents, inferredTransitionKind, isTransferFragment, laneKeyForFragmentId, parseDateToUtcMs, type EventMarkerKind, type GanttMarkerEvent} from './lotGanttChartHelpers';
import type {EventMarkerDatum, EventMarkerEntry, LotTimelineEventSchema, RenderedLane, RenderedSegment} from './lotGanttData';
import type {LotTranslate} from './lotChartShared';

function eventMarkerLabel(kind: EventMarkerKind, labelKind: string | null, t: LotTranslate): string {
    const fallback =
        labelKind === 'TRANSFER_IN'
            ? 'Transfer In'
            : labelKind === 'TRANSFER_OUT'
              ? 'Transfer Out'
              : kind === 'REWARD'
                ? 'Reward'
                : kind === 'ADJUSTMENT_IN'
                  ? 'Adjustment In'
                  : kind === 'ADJUSTMENT_OUT'
                    ? 'Adjustment Out'
                    : kind === 'TRANSFER'
                      ? 'Transfer'
                      : kind === 'SELL'
                        ? 'Sale'
                        : kind === 'SPLIT'
                          ? 'Split'
                          : 'Buy';
    return translateOr(t, eventMarkerLabelKey(kind, labelKind), fallback);
}

function pushEventMarker(target: EventMarkerEntry[], kind: EventMarkerKind, segment: RenderedSegment, dateMs: number, date: string, quantity: number | null, event: GanttMarkerEvent) {
    target.push({kind, laneIndex: segment.laneIndex, dateMs, event, segment, date, quantity, labelKind: event.labelKind});
}

/** An event the response does not tie to a broker reads the broker its segment sits at. */
function withSegmentBroker(event: GanttMarkerEvent, segment: RenderedSegment): GanttMarkerEvent {
    if (event.brokerId != null || event.sourceBrokerId != null || event.destinationBrokerId != null) return event;
    return {...event, brokerId: segment.brokerId};
}

/** The event behind a marker inferred from the segments (no lot events in the response): the segment's broker, or its
 * two ends while in transit. */
function inferredMarkerEvent(kind: EventMarkerKind, segment: RenderedSegment, date: string, quantity: number | null, labelKind: string | null = null): GanttMarkerEvent {
    return {kind, labelKind, date, quantity, brokerId: segment.brokerId, sourceBrokerId: segment.sourceBrokerId, destinationBrokerId: segment.destinationBrokerId};
}

/** The markers to draw (one per kind, lane and day, the glyphs as before), each with every event of its point. */
function toMarkerData(entries: EventMarkerEntry[], t: LotTranslate): EventMarkerDatum[] {
    return groupMarkerEvents(entries)
        .map(({first, events}) => {
            const key = `${first.kind}:${first.segment.lotId}:${first.laneIndex}:${first.dateMs}`;
            return {
                name: key,
                value: [first.dateMs, first.laneIndex] as [number, number],
                meta: {
                    kind: first.kind,
                    lotId: first.segment.lotId,
                    laneIndex: first.laneIndex,
                    dateMs: first.dateMs,
                    date: first.date,
                    quantity: first.quantity,
                    label: eventMarkerLabel(first.kind, first.labelKind, t),
                    events,
                },
            };
        })
        .sort((a, b) => a.value[0] - b.value[0] || a.value[1] - b.value[1] || a.name.localeCompare(b.name));
}

export function buildExplicitEventMarkers(renderedLanes: RenderedLane[], events: ReadonlyArray<LotTimelineEventSchema>, t: LotTranslate): EventMarkerDatum[] {
    const byLaneKey = new Map(renderedLanes.map((lane) => [lane.laneKey, lane]));
    const firstByLot = new Map<number, RenderedLane>();
    for (const lane of renderedLanes) {
        if (!firstByLot.has(lane.lotId)) firstByLot.set(lane.lotId, lane);
    }

    const out: EventMarkerEntry[] = [];
    for (const event of events) {
        const date = safeString(event.date) ?? '';
        const dateMs = date ? parseDateToUtcMs(date) : null;
        if (dateMs == null) continue;
        const fragmentId = safeString(event.fragment_id);
        const lane = (fragmentId != null ? byLaneKey.get(laneKeyForFragmentId(event.lot_id, fragmentId)) : null) ?? firstByLot.get(event.lot_id);
        const segment = lane?.segments.find((entry) => entry.startMs <= dateMs && entry.endMs >= dateMs) ?? lane?.segments[0];
        if (!segment) continue;
        // A transfer leg read at the scope's edge is a transfer marker, labelled by its direction (J-48); an internal
        // leg by its own side, the arrival included (Q-G29-1).
        const markerEvent = withSegmentBroker(ganttMarkerEvent(event), segment);
        pushEventMarker(out, markerEvent.kind, segment, dateMs, date, markerEvent.quantity, markerEvent);
    }
    return toMarkerData(out, t);
}

export function buildInferredEventMarkers(renderedLanes: RenderedLane[], t: LotTranslate): EventMarkerDatum[] {
    const out: EventMarkerEntry[] = [];
    const transferStartsByLot = new Map<number, Set<number>>();
    for (const lane of renderedLanes) {
        if (lane.branchDepth === 0) continue;
        const first = lane.segments[0];
        if (!first) continue;
        const starts = transferStartsByLot.get(lane.lotId) ?? new Set<number>();
        starts.add(first.startMs);
        transferStartsByLot.set(lane.lotId, starts);
    }

    for (const lane of renderedLanes) {
        const transferStarts = transferStartsByLot.get(lane.lotId);
        const sorted = [...lane.segments].sort((a, b) => a.startMs - b.startMs || a.sortEndMs - b.sortEndMs);
        const first = sorted[0];
        if (!first) continue;
        const firstKind: EventMarkerKind = lane.branchDepth > 0 || isTransferFragment(first) ? 'TRANSFER' : 'BUY';
        pushEventMarker(out, firstKind, first, first.startMs, first.startDate, first.quantity, inferredMarkerEvent(firstKind, first, first.startDate, first.quantity));

        for (let index = 1; index < sorted.length; index += 1) {
            const prev = sorted[index - 1];
            const next = sorted[index];
            if (prev.endMs !== next.startMs) continue;
            const kind = inferredTransitionKind(prev, next, transferStarts);
            const quantity = Math.abs(prev.quantity - next.quantity) || next.quantity;
            pushEventMarker(out, kind, next, next.startMs, next.startDate, quantity, inferredMarkerEvent(kind, next, next.startDate, quantity));
        }

        for (const segment of sorted) {
            if (segment.custodyType === 'IN_TRANSIT' && segment.endDate != null) {
                pushEventMarker(out, 'TRANSFER', segment, segment.endMs, segment.endDate, segment.quantity, inferredMarkerEvent('TRANSFER', segment, segment.endDate, segment.quantity, 'TRANSFER_ARRIVE'));
            }
        }

        const last = sorted.at(-1);
        if (last?.endDate != null && !transferStarts?.has(last.endMs)) {
            pushEventMarker(out, 'SELL', last, last.endMs, last.endDate, last.quantity, inferredMarkerEvent('SELL', last, last.endDate, last.quantity));
        }
    }
    return toMarkerData(out, t);
}
